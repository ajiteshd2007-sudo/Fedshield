import time
import threading
import traceback
import struct
import socket
import numpy as np

# Sentinel classes for mock scapy compatibility
class IPClass: pass
class TCPClass: pass
class UDPClass: pass

scapy_available = False
try:
    from scapy.all import AsyncSniffer, IP, TCP, UDP, conf
    if conf.use_pcap:
        scapy_available = True
    else:
        print("Scapy detected but no pcap provider (Npcap/WinPcap) is available.")
except Exception:
    IP = IPClass
    TCP = TCPClass
    UDP = UDPClass

IDLE_THRESHOLD_SEC = 1.0
INACTIVE_TIMEOUT_SEC = 10.0
SNAPSHOT_INTERVAL_SEC = 5.0

class RawSocketPacket:
    def __init__(self, raw_data, time_received, proto, src_ip, sport, dst_ip, dport, tcp_flags=0):
        self.time = time_received
        self.proto = proto
        self.src_ip = src_ip
        self.sport = sport
        self.dst_ip = dst_ip
        self.dport = dport
        self.tcp_flags = tcp_flags
        self.size = len(raw_data)

    def __len__(self):
        return self.size

    def __contains__(self, item):
        global IP, TCP, UDP
        if item == IP or item == IPClass:
            return True
        if (item == TCP or item == TCPClass) and self.proto == 6:
            return True
        if (item == UDP or item == UDPClass) and self.proto == 17:
            return True
        return False

    def __getitem__(self, item):
        global IP, TCP, UDP
        if item == IP or item == IPClass:
            class DummyIP:
                src = self.src_ip
                dst = self.dst_ip
                proto = self.proto
            return DummyIP()
        if (item == TCP or item == TCPClass) and self.proto == 6:
            class DummyTCP:
                flags = self.tcp_flags
            return DummyTCP()
        raise KeyError


def parse_raw_packet(data, time_received):
    try:
        if len(data) < 20:
            return None
        iph = struct.unpack('!BBHHHBBH4s4s', data[0:20])
        version_ihl = iph[0]
        ihl = (version_ihl & 0xF) * 4
        if len(data) < ihl:
            return None
            
        protocol = iph[6]
        src_ip = socket.inet_ntoa(iph[8])
        dst_ip = socket.inet_ntoa(iph[9])
        
        sport = 0
        dport = 0
        tcp_flags = 0
        
        if protocol == 6:  # TCP
            if len(data) < ihl + 20:
                return None
            tcph = struct.unpack('!HHLLBBHHH', data[ihl:ihl+20])
            sport = tcph[0]
            dport = tcph[1]
            tcp_flags = tcph[5]
        elif protocol == 17:  # UDP
            if len(data) < ihl + 8:
                return None
            udph = struct.unpack('!HHHH', data[ihl:ihl+8])
            sport = udph[0]
            dport = udph[1]
        else:
            return None
            
        return RawSocketPacket(data, time_received, protocol, src_ip, sport, dst_ip, dport, tcp_flags)
    except Exception:
        return None


class Flow:
    def __init__(self, key, first_pkt_time):
        self.key = key  # (src_ip, src_port, dst_ip, dst_port, proto)
        self.start_time = first_pkt_time
        self.last_time = first_pkt_time
        self.last_fwd_time = first_pkt_time
        self.last_bwd_time = None

        self.fwd_lengths = []
        self.bwd_lengths = []
        self.flow_iats = []
        self.fwd_iats = []
        self.bwd_iats = []

        self.fwd_psh_cnt = 0
        self.syn_cnt = 0
        self.ack_cnt = 0
        self.rst_cnt = 0

        # Active / Idle tracking
        self.active_times = []
        self.idle_times = []
        self.current_active_start = first_pkt_time

    def add_packet(self, pkt, is_fwd: bool):
        pkt_time = float(pkt.time)
        pkt_len = len(pkt)
        iat = pkt_time - self.last_time

        # Flow IAT & Active/Idle
        if len(self.flow_iats) > 0 or iat > 0:
            if iat > IDLE_THRESHOLD_SEC:
                self.idle_times.append(iat)
                self.active_times.append(self.last_time - self.current_active_start)
                self.current_active_start = pkt_time
            self.flow_iats.append(iat)

        if is_fwd:
            self.fwd_lengths.append(pkt_len)
            if len(self.fwd_lengths) > 1:
                self.fwd_iats.append(pkt_time - self.last_fwd_time)
            self.last_fwd_time = pkt_time
        else:
            self.bwd_lengths.append(pkt_len)
            if self.last_bwd_time is not None:
                self.bwd_iats.append(pkt_time - self.last_bwd_time)
            self.last_bwd_time = pkt_time

        # TCP Flags
        global TCP, TCPClass
        tcp_present = False
        try:
            tcp_present = (TCP in pkt or TCPClass in pkt)
        except Exception:
            pass

        if tcp_present:
            flags = 0
            if hasattr(pkt, 'tcp_flags'):
                flags = pkt.tcp_flags
            else:
                try:
                    flags = int(pkt[TCP].flags)
                except Exception:
                    pass
            
            if is_fwd and (flags & 0x08):  # PSH flag
                self.fwd_psh_cnt += 1
            if flags & 0x02:  # SYN
                self.syn_cnt += 1
            if flags & 0x10:  # ACK
                self.ack_cnt += 1
            if flags & 0x04:  # RST
                self.rst_cnt += 1

        self.last_time = pkt_time

    def to_feature_dict(self) -> dict:
        duration_sec = max(self.last_time - self.start_time, 1e-6)
        duration_us = duration_sec * 1e6  # microsecond format
        
        tot_fwd = len(self.fwd_lengths)
        tot_bwd = len(self.bwd_lengths)
        tot_fwd_len = sum(self.fwd_lengths)
        tot_bwd_len = sum(self.bwd_lengths)
        tot_len = tot_fwd_len + tot_bwd_len
        tot_pkts = tot_fwd + tot_bwd

        fwd_mean_len = float(np.mean(self.fwd_lengths)) if tot_fwd > 0 else 0.0
        bwd_mean_len = float(np.mean(self.bwd_lengths)) if tot_bwd > 0 else 0.0

        flow_iat_mean = float(np.mean(self.flow_iats)) if self.flow_iats else 0.0
        flow_iat_std = float(np.std(self.flow_iats)) if len(self.flow_iats) > 1 else 0.0
        fwd_iat_mean = float(np.mean(self.fwd_iats)) if self.fwd_iats else 0.0
        bwd_iat_mean = float(np.mean(self.bwd_iats)) if self.bwd_iats else 0.0

        # final active time
        final_active = self.last_time - self.current_active_start
        active_times = self.active_times + [final_active] if final_active > 0 else self.active_times
        active_mean = float(np.mean(active_times)) if active_times else 0.0
        idle_mean = float(np.mean(self.idle_times)) if self.idle_times else 0.0

        return {
            "Flow Duration": duration_us,
            "Total Fwd Packets": tot_fwd,
            "Total Bwd Packets": tot_bwd,
            "Total Length of Fwd Packets": tot_fwd_len,
            "Total Length of Bwd Packets": tot_bwd_len,
            "Fwd Packet Length Mean": fwd_mean_len,
            "Bwd Packet Length Mean": bwd_mean_len,
            "Flow Bytes/s": tot_len / duration_sec,
            "Flow Packets/s": tot_pkts / duration_sec,
            "Flow IAT Mean": flow_iat_mean,
            "Flow IAT Std": flow_iat_std,
            "Fwd IAT Mean": fwd_iat_mean,
            "Bwd IAT Mean": bwd_iat_mean,
            "Fwd PSH Flags": self.fwd_psh_cnt,
            "SYN Flag Count": self.syn_cnt,
            "ACK Flag Count": self.ack_cnt,
            "RST Flag Count": self.rst_cnt,
            "Down/Up Ratio": tot_bwd / max(1, tot_fwd),
            "Average Packet Size": tot_len / max(1, tot_pkts),
            "Subflow Fwd Packets": tot_fwd,
            "Subflow Bwd Packets": tot_bwd,
            "Active Mean": active_mean,
            "Idle Mean": idle_mean,
        }

class FlowTracker:
    def __init__(self, on_flow_complete_cb):
        self.flows = {}  # key -> Flow
        self.on_flow_complete_cb = on_flow_complete_cb
        self.lock = threading.Lock()

    def process_packet(self, pkt):
        global IP, IPClass
        ip_present = False
        try:
            ip_present = (IP in pkt or IPClass in pkt)
        except Exception:
            pass

        if not ip_present:
            return

        proto = 6
        try:
            if hasattr(pkt, 'proto'):
                proto = pkt.proto
            else:
                proto = pkt[IP].proto
        except Exception:
            pass

        if proto not in (6, 17):  # TCP or UDP only
            return

        try:
            if hasattr(pkt, 'src_ip'):
                src_ip = pkt.src_ip
                dst_ip = pkt.dst_ip
                sport = pkt.sport
                dport = pkt.dport
            else:
                src_ip = pkt[IP].src
                dst_ip = pkt[IP].dst
                sport = pkt.sport
                dport = pkt.dport
        except Exception:
            return

        key = (src_ip, sport, dst_ip, dport, proto)
        rev_key = (dst_ip, dport, src_ip, sport, proto)

        pkt_time = float(pkt.time)

        with self.lock:
            if key in self.flows:
                flow = self.flows[key]
                flow.add_packet(pkt, is_fwd=True)
            elif rev_key in self.flows:
                flow = self.flows[rev_key]
                flow.add_packet(pkt, is_fwd=False)
            else:
                flow = Flow(key, pkt_time)
                flow.add_packet(pkt, is_fwd=True)
                self.flows[key] = flow

            # Check for immediate expiry (TCP FIN or RST)
            is_expired = False
            global TCP, TCPClass
            tcp_present = False
            try:
                tcp_present = (TCP in pkt or TCPClass in pkt)
            except Exception:
                pass

            if tcp_present:
                flags = 0
                if hasattr(pkt, 'tcp_flags'):
                    flags = pkt.tcp_flags
                else:
                    try:
                        flags = int(pkt[TCP].flags)
                    except Exception:
                        pass
                if flags & 0x01 or flags & 0x04:  # FIN or RST
                    is_expired = True

            if is_expired:
                flow_key = key if key in self.flows else rev_key
                self.flows.pop(flow_key, None)
                threading.Thread(target=self.on_flow_complete_cb, args=(flow, pkt), daemon=True).start()

    def sweep_expired_flows(self):
        now = time.time()
        expired = []
        with self.lock:
            for key, flow in list(self.flows.items()):
                if now - flow.last_time > INACTIVE_TIMEOUT_SEC:
                    expired.append((key, flow, "timeout"))
                elif now - flow.start_time > SNAPSHOT_INTERVAL_SEC:
                    expired.append((None, flow, "snapshot"))
                    flow.start_time = now

            for key, flow, reason in expired:
                if key:
                    self.flows.pop(key, None)

        for key, flow, reason in expired:
            class DummyPkt:
                pass
            dummy = DummyPkt()
            dummy.time = flow.last_time
            dummy.src_ip = flow.key[0]
            dummy.sport = flow.key[1]
            dummy.dst_ip = flow.key[2]
            dummy.dport = flow.key[3]
            dummy.proto = flow.key[4]
            dummy.tcp_flags = 0
            
            dummy.__contains__ = lambda self_obj, x: x == IPClass or (x == TCPClass if flow.key[4] == 6 else (x == UDPClass if flow.key[4] == 17 else False))
            
            threading.Thread(target=self.on_flow_complete_cb, args=(flow, dummy), daemon=True).start()


class SnifferRunner:
    def __init__(self, on_flow_complete_cb):
        self.on_flow_complete_cb = on_flow_complete_cb
        self.tracker = FlowTracker(self.on_flow_complete_cb)
        self.sniffer = None
        self.raw_sock = None
        self.running = False
        self.thread = None
        self.sweep_thread = None

    def start(self):
        self.running = True
        self.tracker = FlowTracker(self.on_flow_complete_cb)
        
        # Start background packet sniffer
        if scapy_available:
            try:
                print("Starting Scapy AsyncSniffer...")
                self.sniffer = AsyncSniffer(prn=self.tracker.process_packet, filter="ip and (tcp or udp)", store=False)
                self.sniffer.start()
                
                # Start sweep thread
                self.sweep_thread = threading.Thread(target=self._sweep_loop, daemon=True)
                self.sweep_thread.start()
                return
            except Exception as e:
                print(f"Scapy sniffer start failed: {e}. Falling back to native Windows raw socket...")
        
        # Fallback to Windows native raw sockets
        try:
            self.start_windows_raw_socket()
        except Exception as w_err:
            self.running = False
            raise RuntimeError(
                f"Failed to start packet capture. Scapy failed and Windows Raw Socket failed: {w_err}. "
                f"Please ensure you run as Administrator!"
            )

        # Start sweep thread
        self.sweep_thread = threading.Thread(target=self._sweep_loop, daemon=True)
        self.sweep_thread.start()

    def start_windows_raw_socket(self):
        hostname = socket.gethostname()
        local_ip = socket.gethostbyname(hostname)
        print(f"Using native Windows raw socket fallback on IP: {local_ip}")
        
        self.raw_sock = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_IP)
        self.raw_sock.bind((local_ip, 0))
        self.raw_sock.setsockopt(socket.IPPROTO_IP, socket.IP_HDRINCL, 1)
        self.raw_sock.ioctl(socket.SIO_RCVALL, socket.RCVALL_ON)
        
        self.thread = threading.Thread(target=self._raw_socket_loop, daemon=True)
        self.thread.start()

    def _raw_socket_loop(self):
        while self.running:
            try:
                self.raw_sock.settimeout(1.0)
                try:
                    data, addr = self.raw_sock.recvfrom(65565)
                except socket.timeout:
                    continue
                
                pkt = parse_raw_packet(data, time.time())
                if pkt:
                    self.tracker.process_packet(pkt)
            except Exception as e:
                if not self.running:
                    break
                print(f"Error in raw socket loop: {e}")
                time.sleep(0.1)

    def _sweep_loop(self):
        while self.running:
            time.sleep(1.0)
            try:
                self.tracker.sweep_expired_flows()
            except Exception:
                traceback.print_exc()

    def stop(self):
        self.running = False
        if self.sniffer:
            try:
                self.sniffer.stop()
            except Exception:
                pass
            self.sniffer = None
            
        if self.raw_sock:
            try:
                self.raw_sock.ioctl(socket.SIO_RCVALL, socket.RCVALL_OFF)
                self.raw_sock.close()
            except Exception:
                pass
            self.raw_sock = None
