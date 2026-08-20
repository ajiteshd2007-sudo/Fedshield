import time
import random
import threading
import numpy as np
import pandas as pd
from data.generate_dataset import _profile, ATTACK_TYPES

class TrafficSimulator:
    def __init__(self, on_flow_complete_cb):
        self.on_flow_complete_cb = on_flow_complete_cb
        self.running = False
        self.thread = None
        self.rng = np.random.default_rng()

    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.running = False

    def _run_loop(self):
        protocols = [6, 17] # TCP, UDP
        common_ips = ["192.168.1.10", "192.168.1.15", "10.0.0.4", "10.0.0.8", "172.16.0.2"]
        target_ips = ["192.168.1.1", "8.8.8.8", "1.1.1.1", "10.0.0.1", "203.0.113.5"]
        
        while self.running:
            time.sleep(random.uniform(0.8, 2.5))
            if not self.running:
                break
                
            try:
                if random.random() < 0.75:
                    label = "NORMAL"
                else:
                    label = random.choice(ATTACK_TYPES)
                
                df = _profile(self.rng, label, 1)
                
                cols_to_keep = [c for c in df.columns if c not in ("Label", "client_id")]
                features = df[cols_to_keep].iloc[0].to_dict()
                
                for k, v in list(features.items()):
                    if not np.isfinite(v) or pd.isna(v):
                        features[k] = 0.0
                    else:
                        features[k] = float(v)

                # Generate dummy packet info
                src_ip = random.choice(common_ips)
                dst_ip = random.choice(target_ips)
                sport = random.randint(1024, 65535)
                dport = 80 if label == "WebAttack" else (random.choice([80, 443, 22, 21]) if label == "NORMAL" else random.randint(20, 1024))
                proto_val = 6 if label in ("BruteForce", "WebAttack") else random.choice(protocols)
                
                class MockIP:
                    def __init__(self, s, d, p):
                        self.src = s
                        self.dst = d
                        self.proto = p
                    
                class MockPkt:
                    def __init__(self, t, ip_obj, sp, dp):
                        self.time = t
                        self.IP = ip_obj
                        self.sport = sp
                        self.dport = dp
                    
                    def __contains__(self, item):
                        from scapy.all import IP as ScapyIP, TCP as ScapyTCP, UDP as ScapyUDP
                        if item == ScapyIP:
                            return True
                        if item == ScapyTCP and self.IP.proto == 6:
                            return True
                        if item == ScapyUDP and self.IP.proto == 17:
                            return True
                        return False

                class MockFlow:
                    def __init__(self, key):
                        self.key = key
                    def to_feature_dict(self):
                        return features
                        
                mock_ip = MockIP(src_ip, dst_ip, proto_val)
                mock_pkt = MockPkt(time.time(), mock_ip, sport, dport)
                mock_flow = MockFlow((src_ip, sport, dst_ip, dport, proto_val))
                mock_flow.true_label = label
                self.on_flow_complete_cb(mock_flow, mock_pkt)
                
            except Exception as e:
                import traceback
                print("Error in simulation loop:")
                traceback.print_exc()
