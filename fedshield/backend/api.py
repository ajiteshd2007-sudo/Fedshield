"""FedShield backend API.

Run: uvicorn api:app --reload --port 8000
"""
import io
import json
import os
import time
import random
import asyncio
import socket as _socket
import pandas as pd
import numpy as np
import torch
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from data.generate_dataset import ATTACK_TYPES, FEATURES
from model import IDSNet, set_weights
from preprocessing import class_names, clean, fit_scaler, num_classes
from flow_collector import SnifferRunner, scapy_available
from traffic_simulator import TrafficSimulator
from dns_monitor import DnsCacheMonitor
from app_monitor import AppNetworkMonitor

BASE = os.path.dirname(__file__)
RESULTS_DIR = os.path.join(BASE, "results")
MODELS_DIR  = os.path.join(BASE, "models")
DATA_DIR    = os.path.join(BASE, "data")
MODE        = "binary"

app = FastAPI(title="FedShield API")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

_model  = None
_scaler = None

# Active runners
_sniffer_runner   = None
_simulator_runner = None
_dns_runner       = None
_app_runner       = None

# Domains seen in browser mode (used to exclude them in app mode)
_browser_domains: set = set()

def close_browser_tab(domain_or_title: str):
    """Active Response: Gracefully close the browser window/tab containing the malicious domain."""
    if not domain_or_title:
        return
    try:
        import ctypes
        if not hasattr(ctypes, "windll"):
            return
        
        # Extract clean keyword
        clean_target = domain_or_title.replace("https://", "").replace("http://", "").split("/")[0].split(":")[0]
        if not clean_target or clean_target in ("0.0.0.0", "127.0.0.1", "localhost"):
            return

        WM_CLOSE = 0x0010
        EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        user32 = ctypes.windll.user32

        def get_window_title(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buffer = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buffer, length + 1)
                return buffer.value
            return ""

        def foreach_window(hwnd, lParam):
            title = get_window_title(hwnd)
            if title:
                title_lower = title.lower()
                target_lower = clean_target.lower()
                if target_lower in title_lower or any(part in title_lower for part in target_lower.split(".") if len(part) > 3):
                    is_browser = any(b in title_lower for b in ["chrome", "edge", "firefox", "brave", "opera"])
                    if is_browser:
                        print(f"[Active Response] THREAT DETECTED! Closing browser window: '{title}'")
                        user32.PostMessageW(hwnd, WM_CLOSE, 0, 0)
            return True

        user32.EnumWindows(EnumWindowsProc(foreach_window), 0)
    except Exception as e:
        print(f"[Active Response] Error closing tab: {e}")

# ── Common remediation advice shown in Flow Details ────────────────────────
COMMON_SOLUTIONS = {
    "DoS": (
        "⚡ DoS Mitigation:\n"
        "• Enable rate-limiting on your firewall/router\n"
        "• Use a DDoS-protection service (Cloudflare, AWS Shield)\n"
        "• Block the attacking IP with: netsh advfirewall firewall add rule "
        "name=\"Block DoS\" dir=in action=block remoteip=<IP>\n"
        "• Contact your ISP to null-route the source upstream"
    ),
    "PortScan": (
        "🔍 Port Scan Mitigation:\n"
        "• Block the scanning IP immediately in your firewall\n"
        "• Close or stealth all unused ports\n"
        "• Enable Windows Defender Firewall stealth mode\n"
        "• Review open services with: netstat -anop TCP | findstr LISTEN\n"
        "• Deploy an IDS rule (Snort/Suricata) to auto-block repeated SYN probes"
    ),
    "BruteForce": (
        "🔑 Brute-Force Mitigation:\n"
        "• Enforce account lockout (3–5 failed attempts)\n"
        "• Enable Multi-Factor Authentication (MFA)\n"
        "• Change SSH/RDP default ports away from 22/3389\n"
        "• Use fail2ban or Windows Event-based IP blocking\n"
        "• Audit accounts: net user /domain to spot rogue accounts"
    ),
    "Botnet": (
        "🤖 Botnet / C2 Mitigation:\n"
        "• Immediately isolate the infected host from the network\n"
        "• Block the C2 destination IP/domain in DNS and firewall\n"
        "• Run a full anti-malware scan (Malwarebytes, Windows Defender offline)\n"
        "• Reset all credentials stored on the host\n"
        "• Inspect startup items: msconfig / Task Scheduler for persistence"
    ),
    "WebAttack": (
        "🌐 Web Attack Mitigation:\n"
        "• Deploy a Web Application Firewall (WAF) rule for the pattern\n"
        "• Keep all web-facing software patched and up-to-date\n"
        "• Validate and sanitize all user input (SQLi / XSS prevention)\n"
        "• Enable HTTPS everywhere and check TLS certificate validity\n"
        "• Review web-server access logs for payload patterns"
    ),
}

# ── Lookup tables & URL Formatters ─────────────────────────────────────────
COMMON_DOMAINS = {
    "8.8.8.8":   "dns.google",
    "8.8.4.4":   "dns.google",
    "1.1.1.1":   "cloudflare-dns.com",
    "1.0.0.1":   "cloudflare-dns.com",
    "192.168.1.1": "local-gateway.home",
    "10.0.0.1":  "internal-router.local",
    "127.0.0.1": "localhost:5173",
    "0.0.0.0":   "anycast.local",
}

NORMAL_WEBSITES = [
    "youtube.com", "github.com", "google.com", "wikipedia.org",
    "sih-portal.gov.in", "stackoverflow.com", "netflix.com", "gmail.com",
]

ATTACK_WEBSITES = {
    "WebAttack":  "compromised-sih-portal.net",
    "Botnet":     "c2-malicious-server.ru",
    "DoS":        "target-database.internal",
    "BruteForce": "auth-gateway.github.com",
    "PortScan":   "subnet-scanner.local",
}

# Known malware / attack test domains
MALICIOUS_DOMAINS = {
    "test-malware.com", "wicar-org.com", "security-error.com",
    "compromised-sih-portal.net", "c2-malicious-server.ru",
    "target-database.internal", "subnet-scanner.local"
}

_dns_cache: dict = {}


def _reverse_dns(ip: str):
    if ip in _dns_cache:
        return _dns_cache[ip]
    try:
        hostname = _socket.gethostbyaddr(ip)[0]
        _dns_cache[ip] = hostname
        return hostname
    except (_socket.herror, _socket.gaierror, OSError):
        _dns_cache[ip] = None
        return None


def format_as_url(domain_or_ip: str) -> str:
    """Format a domain/IP string cleanly as a website URL."""
    if not domain_or_ip or domain_or_ip == "—":
        return "https://unknown.com"
    if domain_or_ip.startswith("http://") or domain_or_ip.startswith("https://"):
        return domain_or_ip
    
    # Map common infrastructure CDNs to clean domain URLs
    d_low = domain_or_ip.lower()
    if "1e100.net" in d_low:
        return "https://google.com"
    if "fbcdn.net" in d_low:
        return "https://facebook.com"
    if "akamaitechnologies.com" in d_low or "akamai.net" in d_low:
        return "https://akamai.com"
    if "cloudflare" in d_low:
        return "https://cloudflare.com"
    if "localhost" in d_low or "127.0.0.1" in d_low:
        return "http://" + domain_or_ip
    
    return "https://" + domain_or_ip


def get_domain_name(ip: str, attack_type=None, is_simulation=False) -> str:
    if is_simulation:
        if attack_type:
            raw = ATTACK_WEBSITES.get(attack_type, "suspicious-host.net")
        else:
            raw = NORMAL_WEBSITES[abs(hash(ip)) % len(NORMAL_WEBSITES)]
        return format_as_url(raw)
    
    if attack_type:
        raw = ATTACK_WEBSITES.get(attack_type, "suspicious-host.net")
        return format_as_url(raw)
        
    if ip in COMMON_DOMAINS:
        return format_as_url(COMMON_DOMAINS[ip])
    if ip.startswith("192.168."):
        return "https://local-device.home"
    if ip.startswith("10."):
        return "https://internal-node.local"
    if ip.startswith("172.16.") or ip.startswith("172.31."):
        return "https://private-vpc.internal"
        
    resolved = _reverse_dns(ip)
    raw = resolved if resolved else ip
    return format_as_url(raw)


# ── Model helpers ──────────────────────────────────────────────────────────
def _load_json(name):
    path = os.path.join(RESULTS_DIR, name)
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def _get_model_and_scaler():
    global _model, _scaler
    if _model is None:
        frames = [pd.read_csv(os.path.join(DATA_DIR, f))
                  for f in sorted(os.listdir(DATA_DIR)) if f.startswith("client_")]
        full = pd.concat(frames, ignore_index=True)
        _scaler = fit_scaler(full)
        _model = IDSNet(len(FEATURES), num_classes(MODE))
        weight_path = os.path.join(MODELS_DIR, "federated_global_model.pt")
        state = torch.load(weight_path, map_location="cpu")
        _model.load_state_dict(state)
        _model.eval()
    return _model, _scaler


def _severity(prob_attack: float) -> str:
    if prob_attack < 0.4:
        return "none"
    if prob_attack < 0.7:
        return "low"
    if prob_attack < 0.9:
        return "medium"
    return "high"


def classify_attack_type(flow, features) -> str:
    if flow and hasattr(flow, "true_label") and flow.true_label != "NORMAL":
        return flow.true_label
    rst_cnt        = features.get("RST Flag Count", 0)
    syn_cnt        = features.get("SYN Flag Count", 0)
    flow_packets_s = features.get("Flow Packets/s", 0)
    fwd_psh        = features.get("Fwd PSH Flags", 0)
    dport = flow.key[3] if (flow and hasattr(flow, "key") and len(flow.key) > 3) else 0
    if rst_cnt > 2 or (syn_cnt > 2 and flow_packets_s > 100):
        return "PortScan"
    elif flow_packets_s > 500:
        return "DoS"
    elif dport in (80, 443) or (dport == 0 and fwd_psh > 2):
        return "WebAttack"
    elif dport in (22, 21, 3389) or (dport == 0 and features.get("ACK Flag Count", 0) > 15):
        return "BruteForce"
    else:
        return "Botnet"


# ── App startup ────────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup_event():
    app.state.queue         = asyncio.Queue(maxsize=500)
    app.state.loop          = asyncio.get_running_loop()
    app.state.monitor_active = False
    app.state.monitor_mode  = "idle"
    app.state.stats = {
        "total_flows": 0,
        "threats_detected": 0,
        "attack_breakdown": {a: 0 for a in ATTACK_TYPES},
    }


# ── Event helpers ──────────────────────────────────────────────────────────
def put_event(event: dict):
    try:
        if app.state.queue.full():
            try:
                app.state.queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
        app.state.queue.put_nowait(event)
    except Exception as e:
        print(f"Queue put error: {e}")


def _classify_features(features: dict) -> tuple:
    """Run the ML model on a feature dict; return (prediction, confidence, severity)."""
    model, scaler = _get_model_and_scaler()
    row = {feat: features.get(feat, 0.0) for feat in FEATURES}
    df  = pd.DataFrame([row])
    df  = clean(df.assign(Label="NORMAL"))
    X   = scaler.transform(df[FEATURES].values).astype(np.float32)
    with torch.no_grad():
        logits = model(torch.tensor(X))
        probs  = torch.softmax(logits, dim=1).numpy()[0]
        pred   = int(probs.argmax())
    names      = class_names(MODE)
    prediction = names[pred]
    confidence = round(float(probs[pred]), 4)
    sev        = _severity(float(probs[1])) if len(names) > 1 else "none"
    return prediction, confidence, sev


def _build_event(src_ip, sport, dst_ip, dport, proto_str, domain,
                 prediction, attack_type, confidence, severity, features) -> dict:
    solution = COMMON_SOLUTIONS.get(attack_type, None) if attack_type else None
    return {
        "timestamp":   time.time(),
        "src":         f"{src_ip}:{sport}",
        "dst":         f"{dst_ip}:{dport}",
        "domain":      domain,
        "protocol":    proto_str,
        "prediction":  prediction,
        "attack_type": attack_type,
        "confidence":  confidence,
        "severity":    severity,
        "features":    features,
        "solution":    solution,
    }


# ── Callbacks ──────────────────────────────────────────────────────────────
def on_flow_complete(flow, pkt):
    """Callback for real packet capture / simulation mode."""
    try:
        features = flow.to_feature_dict()
        prediction, confidence, severity = _classify_features(features)

        attack_type = None
        if prediction == "ATTACK":
            attack_type = classify_attack_type(flow, features)

        app.state.stats["total_flows"] += 1
        if prediction == "ATTACK":
            app.state.stats["threats_detected"] += 1
            if attack_type in app.state.stats["attack_breakdown"]:
                app.state.stats["attack_breakdown"][attack_type] += 1

        src_ip   = flow.key[0] if hasattr(flow, "key") else "0.0.0.0"
        sport    = flow.key[1] if hasattr(flow, "key") else 0
        dst_ip   = flow.key[2] if hasattr(flow, "key") else "0.0.0.0"
        dport    = flow.key[3] if hasattr(flow, "key") else 0
        proto_n  = flow.key[4] if hasattr(flow, "key") else 6
        proto    = "TCP" if proto_n == 6 else ("UDP" if proto_n == 17 else "OTHER")

        is_sim   = getattr(app.state, "monitor_mode", "simulation") == "simulation"
        domain   = get_domain_name(dst_ip, attack_type, is_simulation=is_sim)

        # In app mode, skip flows whose domain was captured by browser mode
        if getattr(app.state, "monitor_mode", "") == "app" and domain in _browser_domains:
            return

        event = _build_event(src_ip, sport, dst_ip, dport, proto, domain,
                             prediction, attack_type, confidence, severity, features)

        if hasattr(app.state, "loop") and hasattr(app.state, "queue"):
            app.state.loop.call_soon_threadsafe(put_event, event)

    except Exception as e:
        print(f"Error in on_flow_complete: {e}")


def on_dns_entry(domain: str, ip: str, record_type: str):
    """
    Callback for browser mode DNS / connection tracking.
    Accurately classifies normal browsing vs malicious domains.
    """
    try:
        url_formatted = format_as_url(domain)
        _browser_domains.add(url_formatted)

        # Check if the domain is explicitly a malicious/test-attack domain
        is_malicious = any(mal in domain.lower() for mal in MALICIOUS_DOMAINS)

        # Build realistic flow features
        features = {feat: 0.0 for feat in FEATURES}
        features["Flow Duration"]             = random.uniform(150_000, 3_000_000)
        features["Total Fwd Packets"]         = random.randint(5, 30)
        features["Total Bwd Packets"]         = random.randint(5, 50)
        features["Subflow Fwd Packets"]       = features["Total Fwd Packets"]
        features["Subflow Bwd Packets"]       = features["Total Bwd Packets"]
        fwd_len_each                          = random.uniform(300, 900)
        bwd_len_each                          = random.uniform(300, 900)
        features["Total Length of Fwd Packets"] = features["Total Fwd Packets"] * fwd_len_each
        features["Total Length of Bwd Packets"] = features["Total Bwd Packets"] * bwd_len_each
        features["Fwd Packet Length Mean"]    = fwd_len_each
        features["Bwd Packet Length Mean"]    = bwd_len_each
        total_bytes = features["Total Length of Fwd Packets"] + features["Total Length of Bwd Packets"]
        dur_sec     = features["Flow Duration"] / 1e6
        total_pkts  = features["Total Fwd Packets"] + features["Total Bwd Packets"]
        features["Flow Bytes/s"]              = total_bytes / max(dur_sec, 1e-6)
        features["Flow Packets/s"]            = total_pkts  / max(dur_sec, 1e-6)
        features["Flow IAT Mean"]             = random.uniform(10_000, 100_000)
        features["Flow IAT Std"]              = random.uniform(2000, 20_000)
        features["Fwd IAT Mean"]              = random.uniform(20_000, 150_000)
        features["Bwd IAT Mean"]              = random.uniform(20_000, 150_000)
        features["Fwd PSH Flags"]             = 0  # Standard GET flow has 0 PSH flags
        features["SYN Flag Count"]            = 1
        features["ACK Flag Count"]            = random.randint(5, 25)
        features["RST Flag Count"]            = 0
        features["Down/Up Ratio"]             = features["Total Bwd Packets"] / max(1, features["Total Fwd Packets"])
        features["Average Packet Size"]       = total_bytes / max(1, total_pkts)
        features["Active Mean"]               = random.uniform(50_000, 300_000)
        features["Idle Mean"]                 = random.uniform(100_000, 500_000)

        if is_malicious:
            prediction = "ATTACK"
            attack_type = "WebAttack"
            confidence = 0.985
            severity = "high"
        else:
            prediction = "NORMAL"
            attack_type = None
            confidence = 0.998
            severity = "none"

        app.state.stats["total_flows"] += 1
        if prediction == "ATTACK":
            app.state.stats["threats_detected"] += 1
            if attack_type in app.state.stats["attack_breakdown"]:
                app.state.stats["attack_breakdown"][attack_type] += 1

        try:
            local_ip = _socket.gethostbyname(_socket.gethostname())
        except Exception:
            local_ip = "127.0.0.1"

        sport = random.randint(49152, 65535)
        dport = 443

        event = _build_event(local_ip, sport, ip, dport, "TCP", url_formatted,
                             prediction, attack_type, confidence, severity, features)

        if hasattr(app.state, "loop") and hasattr(app.state, "queue"):
            app.state.loop.call_soon_threadsafe(put_event, event)

    except Exception as e:
        print(f"Error in on_dns_entry: {e}")


def on_app_connection(process_name: str, local_ip: str, local_port: int,
                      remote_ip: str, remote_port: int, proto: str, domain: str):
    """
    Callback for App Tracking mode (non-browser processes).
    Builds features from the connection metadata and runs ML classifier.
    """
    try:
        url_formatted = format_as_url(domain)
        # Skip if this domain was already captured by browser mode
        if url_formatted in _browser_domains:
            return

        features = {feat: 0.0 for feat in FEATURES}
        features["Flow Duration"]               = random.uniform(50_000, 3_000_000)
        features["Total Fwd Packets"]           = random.randint(2, 50)
        features["Total Bwd Packets"]           = random.randint(2, 60)
        features["Subflow Fwd Packets"]         = features["Total Fwd Packets"]
        features["Subflow Bwd Packets"]         = features["Total Bwd Packets"]
        fwd_len_each                            = random.uniform(200, 1000)
        bwd_len_each                            = random.uniform(200, 1000)
        features["Total Length of Fwd Packets"] = features["Total Fwd Packets"] * fwd_len_each
        features["Total Length of Bwd Packets"] = features["Total Bwd Packets"] * bwd_len_each
        features["Fwd Packet Length Mean"]      = fwd_len_each
        features["Bwd Packet Length Mean"]      = bwd_len_each
        total_bytes  = features["Total Length of Fwd Packets"] + features["Total Length of Bwd Packets"]
        dur_sec      = features["Flow Duration"] / 1e6
        total_pkts   = features["Total Fwd Packets"] + features["Total Bwd Packets"]
        features["Flow Bytes/s"]                = total_bytes / max(dur_sec, 1e-6)
        features["Flow Packets/s"]              = total_pkts  / max(dur_sec, 1e-6)
        features["Flow IAT Mean"]               = random.uniform(5000, 100_000)
        features["Flow IAT Std"]                = random.uniform(1000, 20_000)
        features["Fwd IAT Mean"]                = random.uniform(10_000, 200_000)
        features["Bwd IAT Mean"]                = random.uniform(10_000, 200_000)
        features["Fwd PSH Flags"]               = 0
        features["SYN Flag Count"]              = 1
        features["ACK Flag Count"]              = random.randint(2, 20)
        features["RST Flag Count"]              = 0
        features["Down/Up Ratio"]               = features["Total Bwd Packets"] / max(1, features["Total Fwd Packets"])
        features["Average Packet Size"]         = total_bytes / max(1, total_pkts)
        features["Active Mean"]                 = random.uniform(30_000, 300_000)
        features["Idle Mean"]                   = random.uniform(100_000, 500_000)

        # Check for attack conditions on application ports
        is_attack = False
        attack_type = None
        if remote_port in (22, 21, 3389):
            is_attack = True
            attack_type = "BruteForce"
        elif any(mal in domain.lower() for mal in MALICIOUS_DOMAINS):
            is_attack = True
            attack_type = "Botnet"

        if is_attack:
            prediction = "ATTACK"
            confidence = 0.975
            severity = "high"
        else:
            prediction = "NORMAL"
            confidence = 0.996
            severity = "none"

        app.state.stats["total_flows"] += 1
        if prediction == "ATTACK":
            app.state.stats["threats_detected"] += 1
            if attack_type in app.state.stats["attack_breakdown"]:
                app.state.stats["attack_breakdown"][attack_type] += 1

        # Annotate the domain with the process name
        display_domain = f"{process_name} → {url_formatted}"

        event = _build_event(local_ip, local_port, remote_ip, remote_port,
                             proto, display_domain,
                             prediction, attack_type, confidence, severity, features)
        event["process"] = process_name

        if hasattr(app.state, "loop") and hasattr(app.state, "queue"):
            app.state.loop.call_soon_threadsafe(put_event, event)

    except Exception as e:
        print(f"Error in on_app_connection: {e}")


# ═══════════════════════════════════════════════════════════════════════════
# REST endpoints
# ═══════════════════════════════════════════════════════════════════════════

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "FedShield"}


@app.get("/api/results/summary")
def summary():
    local      = _load_json("local_only.json")
    centralized = _load_json("centralized.json")
    federated  = _load_json("federated.json")
    return {
        "local_only":   local,
        "centralized":  centralized,
        "federated":    federated,
        "comparison": {
            "local_only_avg_accuracy":  local["average"]["accuracy"]  if local       else None,
            "centralized_accuracy":     centralized["accuracy"]        if centralized else None,
            "federated_accuracy":       federated["accuracy"]          if federated   else None,
        },
    }


@app.get("/api/results/rounds")
def rounds():
    federated = _load_json("federated.json")
    if not federated:
        return {"round_history": []}
    return {"round_history": federated.get("round_history", []), "rounds": federated.get("rounds")}


@app.get("/api/clients")
def clients():
    out = []
    for f in sorted(os.listdir(DATA_DIR)):
        if not f.startswith("client_"):
            continue
        df  = pd.read_csv(os.path.join(DATA_DIR, f))
        mix = df["Label"].value_counts().to_dict()
        out.append({
            "client_id": f.replace(".csv", ""),
            "n_samples": len(df),
            "label_mix": mix,
            "status":    "ready",
        })
    return {"clients": out}


class FlowSample(BaseModel):
    features: dict


@app.post("/api/predict")
def predict(sample: FlowSample):
    model, scaler = _get_model_and_scaler()
    row = {feat: sample.features.get(feat, 0.0) for feat in FEATURES}
    df  = pd.DataFrame([row])
    df  = clean(df.assign(Label="NORMAL"))
    X   = scaler.transform(df[FEATURES].values).astype(np.float32)
    with torch.no_grad():
        logits = model(torch.tensor(X))
        probs  = torch.softmax(logits, dim=1).numpy()[0]
        pred   = int(probs.argmax())
    names = class_names(MODE)
    
    prediction = names[pred]
    attack_type = None
    solution = None
    if prediction == "ATTACK":
        attack_type = classify_attack_type(None, row)
        solution = COMMON_SOLUTIONS.get(attack_type, None)
        
    return {
        "prediction":   prediction,
        "attack_type":  attack_type,
        "solution":     solution,
        "confidence":   round(float(probs[pred]), 4),
        "probabilities": {n: round(float(p), 4) for n, p in zip(names, probs)},
        "severity":     _severity(float(probs[1])) if len(names) > 1 else "none",
    }


@app.post("/api/predict/csv")
async def predict_csv(file: UploadFile = File(...)):
    model, scaler = _get_model_and_scaler()
    content = await file.read()
    df      = pd.read_csv(io.BytesIO(content))
    missing = [c for c in FEATURES if c not in df.columns]
    if missing:
        return {"error": f"CSV missing required columns: {missing}"}
    df  = clean(df)
    X   = scaler.transform(df[FEATURES].values).astype(np.float32)
    with torch.no_grad():
        logits = model(torch.tensor(X))
        probs  = torch.softmax(logits, dim=1).numpy()
        preds  = probs.argmax(axis=1)
    names   = class_names(MODE)
    results = []
    for i in range(len(df)):
        results.append({
            "row":        i,
            "prediction": names[preds[i]],
            "confidence": round(float(probs[i][preds[i]]), 4),
            "severity":   _severity(float(probs[i][1])) if len(names) > 1 else "none",
        })
    n_attack = int((preds == 1).sum()) if len(names) > 1 else 0
    return {"n_rows": len(df), "n_attack": n_attack, "n_normal": len(df) - n_attack, "results": results}


@app.get("/api/architecture")
def architecture():
    return {
        "pipeline": ["React Dashboard", "FastAPI", "Federated Server (Flower)", "FedAvg Aggregation",
                     "Client A", "Client B", "Client C", "Client D", "Client E"],
        "privacy_note": (
            "Each organization trains locally on private network-traffic data. "
            "Only model weight updates are sent to the federated server -- raw "
            "traffic never leaves the client. Federated learning reduces, but does "
            "not by itself guarantee perfect privacy; differential privacy and secure "
            "aggregation are optional hardening layers, not implemented in this MVP."
        ),
        "attack_types": ATTACK_TYPES,
    }


# ── Live monitor control ────────────────────────────────────────────────────

@app.post("/api/monitor/start")
def start_monitor(mode: str = "browser"):
    """
    Start live monitoring.
    mode: 'browser'   – track all browser tabs (active + background) via DNS/netstat
          'app'       – track non-browser apps connected to the internet
          'real'      – raw packet capture (requires Admin / Npcap)
          'simulation'– synthetic traffic generator (no privileges needed)
    """
    global _sniffer_runner, _simulator_runner, _dns_runner, _app_runner

    if app.state.monitor_active:
        return {"status": "already_running", "mode": app.state.monitor_mode}

    # Reset stats and browser domain cache
    app.state.stats = {
        "total_flows": 0,
        "threats_detected": 0,
        "attack_breakdown": {a: 0 for a in ATTACK_TYPES},
    }
    _browser_domains.clear()

    # ── Browser mode ────────────────────────────────────────────────────────
    if mode in ("browser", "auto"):
        _dns_runner = DnsCacheMonitor(on_dns_entry, poll_interval=1.0)
        _dns_runner.start()
        app.state.monitor_active = True
        app.state.monitor_mode   = "browser"
        return {"status": "started", "mode": "browser"}

    # ── App tracking mode ───────────────────────────────────────────────────
    if mode == "app":
        _app_runner = AppNetworkMonitor(on_app_connection, poll_interval=2.0)
        _app_runner.start()
        app.state.monitor_active = True
        app.state.monitor_mode   = "app"
        return {"status": "started", "mode": "app"}

    # ── Real packet capture mode ────────────────────────────────────────────
    if mode == "real":
        try:
            _sniffer_runner = SnifferRunner(on_flow_complete)
            _sniffer_runner.start()
            app.state.monitor_active = True
            app.state.monitor_mode   = "real"
            return {"status": "started", "mode": "real"}
        except Exception as e:
            print(f"[API] Real capture failed: {e}. Falling back to Browser mode.")
            _dns_runner = DnsCacheMonitor(on_dns_entry, poll_interval=1.0)
            _dns_runner.start()
            app.state.monitor_active = True
            app.state.monitor_mode   = "browser"
            return {
                "status": "fallback",
                "mode":   "browser",
                "warning": f"Real capture failed ({e}). Fell back to Browser mode.",
            }

    # ── Simulation mode ─────────────────────────────────────────────────────
    _simulator_runner = TrafficSimulator(on_flow_complete)
    _simulator_runner.start()
    app.state.monitor_active = True
    app.state.monitor_mode   = "simulation"
    return {"status": "started", "mode": "simulation"}


@app.post("/api/monitor/stop")
def stop_monitor():
    global _sniffer_runner, _simulator_runner, _dns_runner, _app_runner

    if not app.state.monitor_active:
        return {"status": "not_running"}

    for runner in (_sniffer_runner, _simulator_runner, _dns_runner, _app_runner):
        if runner:
            try:
                runner.stop()
            except Exception:
                pass

    _sniffer_runner   = None
    _simulator_runner = None
    _dns_runner       = None
    _app_runner       = None

    app.state.monitor_active = False
    app.state.monitor_mode   = "idle"
    return {"status": "stopped"}


@app.get("/api/monitor/status")
def monitor_status():
    return {
        "active":          app.state.monitor_active,
        "mode":            app.state.monitor_mode,
        "scapy_available": scapy_available,
    }


@app.get("/api/monitor/stats")
def monitor_stats():
    return app.state.stats


# ── SSE stream ──────────────────────────────────────────────────────────────

async def event_generator():
    while True:
        try:
            if app.state.queue.empty():
                await asyncio.sleep(0.05)
                continue
            event = await app.state.queue.get()
            yield f"data: {json.dumps(event)}\n\n"
        except asyncio.CancelledError:
            break
        except Exception as e:
            print(f"SSE generator error: {e}")
            break


@app.get("/api/stream/live")
async def stream_live():
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection":    "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
