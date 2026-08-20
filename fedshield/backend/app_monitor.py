"""
Application Network Monitor for FedShield.
Monitors ALL internet-connected processes EXCEPT browsers.
Uses netstat + tasklist polling. No Administrator required.
"""

import subprocess
import csv
import io
import threading
import time
import socket

BROWSER_EXES = {
    "chrome.exe", "msedge.exe", "firefox.exe", "brave.exe",
    "opera.exe", "iexplore.exe", "vivaldi.exe", "tor.exe",
}

# Re-emit same connection after this many seconds (keeps flow table live)
COOLDOWN_SEC = 25.0


def _safe_print(msg):
    try:
        print(msg.encode("ascii", errors="replace").decode("ascii"))
    except Exception:
        pass


class AppNetworkMonitor:
    """
    Polls netstat every `poll_interval` seconds and invokes callback for
    every non-browser process connection (re-emits on cooldown).

    callback(process_name, local_ip, local_port, remote_ip, remote_port, proto, domain)
    """

    def __init__(self, callback, poll_interval=2.0):
        self._callback = callback
        self._interval = poll_interval
        self._running = False
        self._thread = None
        # cooldown: (process, remote_ip, remote_port) -> last_emit_time
        self._last_emit = {}
        self._rdns_cache = {}
        self._pid_name_cache = {}
        self._pid_cache_time = 0

    def start(self):
        self._last_emit = {}
        self._rdns_cache = {}
        self._pid_name_cache = {}
        self._pid_cache_time = 0
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        _safe_print("[AppMon] Started application network monitor.")

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=3)

    # ── helpers ──────────────────────────────────────────────────────────────

    def _get_pid_names(self):
        """Return {pid: process_name} - refreshed every 10s."""
        now = time.time()
        if now - self._pid_cache_time < 10.0 and self._pid_name_cache:
            return self._pid_name_cache
        pid_names = {}
        try:
            result = subprocess.run(
                ["tasklist", "/fo", "csv", "/nh"],
                capture_output=True, timeout=5,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            text = result.stdout.decode("utf-8", errors="replace")
            reader = csv.reader(io.StringIO(text.strip()))
            for row in reader:
                if len(row) >= 2:
                    try:
                        name = row[0].strip('"')
                        pid  = int(row[1].strip('"'))
                        pid_names[pid] = name
                    except (ValueError, IndexError):
                        pass
        except Exception as e:
            _safe_print("[AppMon] tasklist error: " + str(e))
        self._pid_name_cache = pid_names
        self._pid_cache_time = now
        return pid_names

    def _get_connections(self, pid_names):
        """
        Parse netstat -ano for all TCP/UDP ESTABLISHED connections,
        excluding browser processes and loopback/private addresses.
        """
        results = []
        try:
            result = subprocess.run(
                ["netstat", "-ano"],
                capture_output=True, timeout=5,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            text = result.stdout.decode("utf-8", errors="replace")
            for line in text.splitlines():
                parts = line.split()
                # TCP  local  remote  state  pid
                if len(parts) < 5:
                    continue
                proto = parts[0].upper()
                if proto not in ("TCP",):
                    continue
                state = parts[3].upper()
                if state not in ("ESTABLISHED", "CLOSE_WAIT", "SYN_SENT"):
                    continue
                try:
                    pid = int(parts[4])
                except ValueError:
                    continue

                pname = pid_names.get(pid, "PID-" + str(pid))
                # Skip browser processes
                if pname.lower() in BROWSER_EXES:
                    continue

                local  = parts[1]
                remote = parts[2]

                li = local.rfind(":")
                ri = remote.rfind(":")
                if li == -1 or ri == -1:
                    continue

                l_ip   = local[:li]
                r_ip   = remote[:ri]
                try:
                    l_port = int(local[li+1:])
                    r_port = int(remote[ri+1:])
                except ValueError:
                    continue

                # Skip loopback/unrouteable remotes
                if r_ip in ("0.0.0.0", "127.0.0.1", "::1", "", "*"):
                    continue

                results.append({
                    "proto":      "TCP",
                    "local_ip":   l_ip,
                    "local_port": l_port,
                    "remote_ip":  r_ip,
                    "remote_port": r_port,
                    "process":    pname,
                    "pid":        pid,
                })
        except Exception as e:
            _safe_print("[AppMon] netstat error: " + str(e))
        return results

    def _rdns(self, ip):
        if ip in self._rdns_cache:
            return self._rdns_cache[ip]
        try:
            host = socket.gethostbyaddr(ip)[0]
            self._rdns_cache[ip] = host
            return host
        except Exception:
            self._rdns_cache[ip] = None
            return None

    def _should_emit(self, key):
        now = time.time()
        last = self._last_emit.get(key, 0)
        if now - last >= COOLDOWN_SEC:
            self._last_emit[key] = now
            return True
        return False

    # ── main loop ────────────────────────────────────────────────────────────

    def _loop(self):
        while self._running:
            try:
                pid_names = self._get_pid_names()
                conns = self._get_connections(pid_names)

                for conn in conns:
                    key = (conn["process"], conn["remote_ip"], conn["remote_port"])
                    if not self._should_emit(key):
                        continue

                    domain = self._rdns(conn["remote_ip"]) or conn["remote_ip"]
                    _safe_print("[AppMon] " + conn["process"] + " -> " + domain)

                    try:
                        self._callback(
                            conn["process"],
                            conn["local_ip"],
                            conn["local_port"],
                            conn["remote_ip"],
                            conn["remote_port"],
                            conn["proto"],
                            domain,
                        )
                    except Exception as e:
                        _safe_print("[AppMon] Callback error: " + str(e))

            except Exception as e:
                _safe_print("[AppMon] Loop error: " + str(e))

            time.sleep(self._interval)
