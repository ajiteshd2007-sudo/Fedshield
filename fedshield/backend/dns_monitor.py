"""
Browser Tab Tracker for FedShield - tracks ALL open browser tabs
including background tabs, using netstat + window title polling.
No Administrator privileges required.
"""

import subprocess
import csv
import io
import threading
import time
import re
import socket
import ipaddress

BROWSER_EXES = ["chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe"]

# How many seconds before the same domain can be re-emitted
COOLDOWN_SEC = 20.0


def _is_public_ip(ip):
    try:
        obj = ipaddress.ip_address(ip)
        return not (obj.is_loopback or obj.is_private or obj.is_link_local
                    or obj.is_multicast or obj.is_unspecified)
    except ValueError:
        return False


def _safe_print(msg):
    """Print that won't crash on Windows charmap issues."""
    try:
        print(msg.encode("ascii", errors="replace").decode("ascii"))
    except Exception:
        pass


class DnsCacheMonitor:
    """Monitors all open browser connections + window titles.
    Reports every visited website, including background tabs."""

    def __init__(self, callback, poll_interval=1.0):
        self._callback = callback
        self._interval = poll_interval
        self._running = False
        self._thread = None
        # cooldown: domain -> last_emit_timestamp
        self._last_emit = {}
        self._ip_cache = {}
        self._rdns_cache = {}

    def start(self):
        self._last_emit = {}
        self._ip_cache = {}
        self._rdns_cache = {}
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()
        _safe_print("[BrowserMon] Started all-tabs tracker.")

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=3)

    # ── helpers ─────────────────────────────────────────────────────────────

    def _get_browser_pids(self):
        """Return set of PIDs for all running browser processes."""
        pids = set()
        for exe in BROWSER_EXES:
            try:
                result = subprocess.run(
                    ["tasklist", "/fo", "csv", "/fi", "IMAGENAME eq " + exe],
                    capture_output=True, timeout=3,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
                text = result.stdout.decode("utf-8", errors="replace")
                reader = csv.reader(io.StringIO(text.strip()))
                for row in reader:
                    if len(row) >= 2:
                        try:
                            name = row[0].strip('"')
                            pid  = int(row[1].strip('"'))
                            if name.lower() == exe.lower():
                                pids.add(pid)
                        except (ValueError, IndexError):
                            pass
            except Exception:
                pass
        return pids

    def _get_netstat_connections(self):
        """
        Run netstat -ano and return list of (local_ip, local_port,
        remote_ip, remote_port, state, pid).
        Only ESTABLISHED / CLOSE_WAIT TCP entries.
        """
        conns = []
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
                if parts[0].upper() != "TCP":
                    continue
                state = parts[3].upper()
                if state not in ("ESTABLISHED", "CLOSE_WAIT"):
                    continue
                try:
                    pid = int(parts[4])
                except ValueError:
                    continue
                local   = parts[1]
                remote  = parts[2]
                # parse ip:port
                ri = remote.rfind(":")
                li = local.rfind(":")
                if ri == -1 or li == -1:
                    continue
                r_ip   = remote[:ri]
                r_port = remote[ri+1:]
                l_ip   = local[:li]
                l_port = local[li+1:]
                try:
                    r_port = int(r_port)
                    l_port = int(l_port)
                except ValueError:
                    continue
                conns.append((l_ip, l_port, r_ip, r_port, pid))
        except Exception as e:
            _safe_print("[BrowserMon] netstat error: " + str(e))
        return conns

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

    def _resolve_ip(self, domain):
        if domain in self._ip_cache:
            return self._ip_cache[domain]
        try:
            base = domain.split(":")[0]
            ip = "127.0.0.1" if "localhost" in base else socket.gethostbyname(base)
        except Exception:
            ip = "0.0.0.0"
        self._ip_cache[domain] = ip
        return ip

    def _clean_domain(self, host):
        """Strip trailing dot, keep last 2 labels as effective domain."""
        host = host.rstrip(".")
        parts = host.split(".")
        if len(parts) > 2:
            return ".".join(parts[-2:])
        return host

    def _should_emit(self, domain):
        now = time.time()
        last = self._last_emit.get(domain, 0)
        if now - last >= COOLDOWN_SEC:
            self._last_emit[domain] = now
            return True
        return False

    # ── title helpers ────────────────────────────────────────────────────────

    def _get_all_browser_titles(self):
        """Get window titles from all running browser processes."""
        titles = []
        for exe in BROWSER_EXES:
            try:
                result = subprocess.run(
                    ["tasklist", "/v", "/fo", "csv", "/fi", "IMAGENAME eq " + exe],
                    capture_output=True, timeout=3,
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
                text = result.stdout.decode("utf-8", errors="replace")
                reader = csv.reader(io.StringIO(text.strip()))
                first = True
                for row in reader:
                    if first:
                        first = False
                        continue   # skip header
                    if len(row) >= 9:
                        title = row[8].strip()
                        if title and title not in ("N/A", "OleMainThreadWndName",
                                                   "OLEChannelWnd", "Window Title"):
                            titles.append(title)
            except Exception:
                pass
        return titles

    def _map_title_to_domain(self, title):
        t = title.lower()
        for suffix in [" - google chrome", " - microsoft edge", " - mozilla firefox",
                       " - brave", " - opera"]:
            if t.endswith(suffix):
                title = title[:-len(suffix)].strip()
                t = title.lower()
                break

        mappings = [
            ("youtube",        "youtube.com"),
            ("gmail",          "gmail.com"),
            ("google",         "google.com"),
            ("github",         "github.com"),
            ("wikipedia",      "wikipedia.org"),
            ("stackoverflow",  "stackoverflow.com"),
            ("stack overflow", "stackoverflow.com"),
            ("outlook",        "outlook.live.com"),
            ("netflix",        "netflix.com"),
            ("sih",            "sih-portal.gov.in"),
            ("smart india",    "sih-portal.gov.in"),
            ("linkedin",       "linkedin.com"),
            ("facebook",       "facebook.com"),
            ("instagram",      "instagram.com"),
            ("whatsapp",       "whatsapp.com"),
            ("amazon",         "amazon.in"),
            ("fedshield",      "localhost:5173"),
            ("vite + react",   "localhost:5173"),
            ("kaggle",         "kaggle.com"),
            ("chatgpt",        "chatgpt.com"),
            ("openai",         "openai.com"),
            ("microsoft",      "microsoft.com"),
            ("bing",           "bing.com"),
            ("reddit",         "reddit.com"),
            ("twitter",        "twitter.com"),
            ("discord",        "discord.com"),
            ("spotify",        "spotify.com"),
        ]
        for kw, domain in mappings:
            if kw in t:
                return domain

        words = re.findall(r"[a-zA-Z0-9]+", title)
        if words:
            return "-".join(words[:2]).lower() + ".com"
        return None

    # ── emit ─────────────────────────────────────────────────────────────────

    def _emit(self, domain, ip):
        if not domain or not self._should_emit(domain):
            return
        _safe_print("[BrowserMon] Domain: " + domain + " -> " + ip)
        try:
            self._callback(domain, ip, "A")
        except Exception as e:
            _safe_print("[BrowserMon] Callback error: " + str(e))

    # ── main loop ─────────────────────────────────────────────────────────────

    def _loop(self):
        while self._running:
            try:
                # 1. Network connection tracking (catches ALL background tabs)
                pids = self._get_browser_pids()
                if pids:
                    conns = self._get_netstat_connections()
                    for l_ip, l_port, r_ip, r_port, pid in conns:
                        if pid not in pids:
                            continue
                        if r_ip in ("0.0.0.0", "127.0.0.1", "::1", ""):
                            continue
                        host = self._rdns(r_ip) or r_ip
                        domain = self._clean_domain(host)
                        self._emit(domain, r_ip)

                # 2. Title-based sweep (catches pre-connect / cached tabs)
                for title in self._get_all_browser_titles():
                    domain = self._map_title_to_domain(title)
                    if domain:
                        ip = self._resolve_ip(domain)
                        self._emit(domain, ip)

            except Exception as e:
                _safe_print("[BrowserMon] Loop error: " + str(e))

            time.sleep(self._interval)
