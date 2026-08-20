"""
FedShield - synthetic network-flow dataset generator.

IMPORTANT / HONESTY NOTE:
This sandbox has no network access to Kaggle/UNB servers, so the real
CIC-IDS2017 CSVs cannot be downloaded here. This script generates a
SYNTHETIC flow-based dataset that:
  - uses the same *feature schema* as CIC-IDS2017 (a reduced, practical
    subset of the 78 flow features: durations, packet counts, byte
    rates, IAT stats, flag counts, etc.)
  - injects class-conditional statistical shifts so NORMAL vs each
    ATTACK type is separable but not trivially so (some overlap/noise)
  - is split across N simulated "organizations" (clients) with a
    non-IID (Dirichlet-skewed) label distribution, i.e. each client
    sees a different mix of attack types, like real organizations would

To use REAL CIC-IDS2017 data instead: download the "MachineLearningCSV"
flow files from https://www.unb.ca/cic/datasets/ids-2017.html, place
them in backend/data/raw/, and set `--source real --raw-dir ...` when
that loader is implemented (see README "Swapping in the real dataset").
Everything downstream (preprocessing, model, FL loop, dashboard) is
schema-driven and does not need to change.
"""
import argparse
import os

import numpy as np
import pandas as pd

FEATURES = [
    "Flow Duration", "Total Fwd Packets", "Total Bwd Packets",
    "Total Length of Fwd Packets", "Total Length of Bwd Packets",
    "Fwd Packet Length Mean", "Bwd Packet Length Mean",
    "Flow Bytes/s", "Flow Packets/s",
    "Flow IAT Mean", "Flow IAT Std",
    "Fwd IAT Mean", "Bwd IAT Mean",
    "Fwd PSH Flags", "SYN Flag Count", "ACK Flag Count", "RST Flag Count",
    "Down/Up Ratio", "Average Packet Size",
    "Subflow Fwd Packets", "Subflow Bwd Packets",
    "Active Mean", "Idle Mean",
]

ATTACK_TYPES = ["DoS", "PortScan", "BruteForce", "Botnet", "WebAttack"]
LABELS = ["NORMAL"] + ATTACK_TYPES

rng_global = np.random.default_rng(42)


def _profile(rng, label, n):
    """Generate n rows for a given traffic class with class-specific stats."""
    d = {}
    if label == "NORMAL":
        d["Flow Duration"] = rng.lognormal(9, 1.2, n)
        d["Total Fwd Packets"] = rng.poisson(12, n) + 1
        d["Total Bwd Packets"] = rng.poisson(10, n) + 1
        d["Fwd Packet Length Mean"] = rng.normal(300, 80, n).clip(0)
        d["Bwd Packet Length Mean"] = rng.normal(280, 70, n).clip(0)
        d["Flow Bytes/s"] = rng.normal(5000, 2000, n).clip(0)
        d["Flow Packets/s"] = rng.normal(20, 8, n).clip(0)
        d["Flow IAT Mean"] = rng.normal(500, 150, n).clip(0)
        d["Flow IAT Std"] = rng.normal(200, 80, n).clip(0)
        d["Fwd PSH Flags"] = rng.poisson(1, n)
        d["SYN Flag Count"] = rng.poisson(1, n)
        d["ACK Flag Count"] = rng.poisson(6, n)
        d["RST Flag Count"] = rng.poisson(0.2, n)
        d["Down/Up Ratio"] = rng.normal(1.0, 0.3, n).clip(0)
    elif label == "DoS":
        d["Flow Duration"] = rng.lognormal(6, 1.0, n)
        d["Total Fwd Packets"] = rng.poisson(300, n) + 1
        d["Total Bwd Packets"] = rng.poisson(5, n)
        d["Fwd Packet Length Mean"] = rng.normal(60, 20, n).clip(0)
        d["Bwd Packet Length Mean"] = rng.normal(40, 15, n).clip(0)
        d["Flow Bytes/s"] = rng.normal(90000, 30000, n).clip(0)
        d["Flow Packets/s"] = rng.normal(800, 250, n).clip(0)
        d["Flow IAT Mean"] = rng.normal(5, 3, n).clip(0)
        d["Flow IAT Std"] = rng.normal(3, 2, n).clip(0)
        d["Fwd PSH Flags"] = rng.poisson(0.2, n)
        d["SYN Flag Count"] = rng.poisson(30, n)
        d["ACK Flag Count"] = rng.poisson(2, n)
        d["RST Flag Count"] = rng.poisson(5, n)
        d["Down/Up Ratio"] = rng.normal(0.1, 0.05, n).clip(0)
    elif label == "PortScan":
        d["Flow Duration"] = rng.lognormal(3, 1.0, n)
        d["Total Fwd Packets"] = rng.poisson(2, n) + 1
        d["Total Bwd Packets"] = rng.poisson(1, n)
        d["Fwd Packet Length Mean"] = rng.normal(40, 10, n).clip(0)
        d["Bwd Packet Length Mean"] = rng.normal(0, 2, n).clip(0)
        d["Flow Bytes/s"] = rng.normal(500, 300, n).clip(0)
        d["Flow Packets/s"] = rng.normal(150, 60, n).clip(0)
        d["Flow IAT Mean"] = rng.normal(10, 8, n).clip(0)
        d["Flow IAT Std"] = rng.normal(5, 4, n).clip(0)
        d["Fwd PSH Flags"] = rng.poisson(0, n)
        d["SYN Flag Count"] = rng.poisson(1, n)
        d["ACK Flag Count"] = rng.poisson(0.2, n)
        d["RST Flag Count"] = rng.poisson(4, n)
        d["Down/Up Ratio"] = rng.normal(0.05, 0.05, n).clip(0)
    elif label == "BruteForce":
        d["Flow Duration"] = rng.lognormal(8, 0.8, n)
        d["Total Fwd Packets"] = rng.poisson(25, n) + 1
        d["Total Bwd Packets"] = rng.poisson(25, n) + 1
        d["Fwd Packet Length Mean"] = rng.normal(90, 20, n).clip(0)
        d["Bwd Packet Length Mean"] = rng.normal(85, 20, n).clip(0)
        d["Flow Bytes/s"] = rng.normal(3000, 1000, n).clip(0)
        d["Flow Packets/s"] = rng.normal(60, 20, n).clip(0)
        d["Flow IAT Mean"] = rng.normal(150, 60, n).clip(0)
        d["Flow IAT Std"] = rng.normal(80, 30, n).clip(0)
        d["Fwd PSH Flags"] = rng.poisson(3, n)
        d["SYN Flag Count"] = rng.poisson(2, n)
        d["ACK Flag Count"] = rng.poisson(20, n)
        d["RST Flag Count"] = rng.poisson(1, n)
        d["Down/Up Ratio"] = rng.normal(1.0, 0.2, n).clip(0)
    elif label == "Botnet":
        d["Flow Duration"] = rng.lognormal(10, 1.0, n)
        d["Total Fwd Packets"] = rng.poisson(8, n) + 1
        d["Total Bwd Packets"] = rng.poisson(6, n) + 1
        d["Fwd Packet Length Mean"] = rng.normal(150, 60, n).clip(0)
        d["Bwd Packet Length Mean"] = rng.normal(140, 55, n).clip(0)
        d["Flow Bytes/s"] = rng.normal(1200, 500, n).clip(0)
        d["Flow Packets/s"] = rng.normal(6, 3, n).clip(0)
        d["Flow IAT Mean"] = rng.normal(3000, 1200, n).clip(0)
        d["Flow IAT Std"] = rng.normal(1500, 700, n).clip(0)
        d["Fwd PSH Flags"] = rng.poisson(1, n)
        d["SYN Flag Count"] = rng.poisson(1, n)
        d["ACK Flag Count"] = rng.poisson(4, n)
        d["RST Flag Count"] = rng.poisson(0.5, n)
        d["Down/Up Ratio"] = rng.normal(0.9, 0.3, n).clip(0)
    else:  # WebAttack
        d["Flow Duration"] = rng.lognormal(7, 1.1, n)
        d["Total Fwd Packets"] = rng.poisson(15, n) + 1
        d["Total Bwd Packets"] = rng.poisson(15, n) + 1
        d["Fwd Packet Length Mean"] = rng.normal(500, 150, n).clip(0)
        d["Bwd Packet Length Mean"] = rng.normal(600, 200, n).clip(0)
        d["Flow Bytes/s"] = rng.normal(15000, 6000, n).clip(0)
        d["Flow Packets/s"] = rng.normal(40, 15, n).clip(0)
        d["Flow IAT Mean"] = rng.normal(300, 120, n).clip(0)
        d["Flow IAT Std"] = rng.normal(150, 60, n).clip(0)
        d["Fwd PSH Flags"] = rng.poisson(4, n)
        d["SYN Flag Count"] = rng.poisson(1, n)
        d["ACK Flag Count"] = rng.poisson(10, n)
        d["RST Flag Count"] = rng.poisson(0.3, n)
        d["Down/Up Ratio"] = rng.normal(1.3, 0.4, n).clip(0)

    d["Total Length of Fwd Packets"] = d["Fwd Packet Length Mean"] * d["Total Fwd Packets"]
    d["Total Length of Bwd Packets"] = d["Bwd Packet Length Mean"] * d["Total Bwd Packets"]
    d["Fwd IAT Mean"] = d["Flow IAT Mean"] * rng.uniform(0.8, 1.2, n)
    d["Bwd IAT Mean"] = d["Flow IAT Mean"] * rng.uniform(0.8, 1.2, n)
    d["Average Packet Size"] = (d["Fwd Packet Length Mean"] + d["Bwd Packet Length Mean"]) / 2
    d["Subflow Fwd Packets"] = d["Total Fwd Packets"] * rng.uniform(0.8, 1.0, n)
    d["Subflow Bwd Packets"] = d["Total Bwd Packets"] * rng.uniform(0.8, 1.0, n)
    d["Active Mean"] = rng.normal(200, 80, n).clip(0)
    d["Idle Mean"] = rng.normal(400, 200, n).clip(0)

    df = pd.DataFrame(d)
    # inject a few missing / infinite values, as real flow exporters do
    mask = rng.random(n) < 0.01
    df.loc[mask, "Flow Bytes/s"] = np.inf
    mask2 = rng.random(n) < 0.01
    df.loc[mask2, "Flow Packets/s"] = np.nan
    df["Label"] = label
    return df


def make_client_data(n_clients=5, rows_per_client=4000, seed=42, non_iid_alpha=0.4):
    """Dirichlet-skewed non-IID split: each client gets a different attack mix."""
    rng = np.random.default_rng(seed)
    client_frames = []
    for c in range(n_clients):
        crng = np.random.default_rng(seed * 100 + c)
        # Dirichlet draw over attack types -> each org sees mostly 1-2 attack kinds
        attack_props = crng.dirichlet(alpha=[non_iid_alpha] * len(ATTACK_TYPES))
        normal_frac = crng.uniform(0.55, 0.75)  # majority normal traffic, as in real IDS logs
        attack_frac = 1 - normal_frac

        n_normal = int(rows_per_client * normal_frac)
        parts = [_profile(crng, "NORMAL", n_normal)]
        remaining = rows_per_client - n_normal
        counts = (attack_props * remaining).astype(int)
        counts[-1] += remaining - counts.sum()
        for atk, cnt in zip(ATTACK_TYPES, counts):
            if cnt > 0:
                parts.append(_profile(crng, atk, cnt))
        cdf = pd.concat(parts, ignore_index=True).sample(frac=1, random_state=seed * 100 + c).reset_index(drop=True)
        cdf["client_id"] = f"org_{c+1}"
        client_frames.append(cdf)
    return client_frames


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-clients", type=int, default=5)
    ap.add_argument("--rows-per-client", type=int, default=4000)
    ap.add_argument("--out-dir", default=os.path.dirname(__file__))
    args = ap.parse_args()

    frames = make_client_data(args.n_clients, args.rows_per_client)
    os.makedirs(args.out_dir, exist_ok=True)
    all_rows = []
    for i, df in enumerate(frames):
        path = os.path.join(args.out_dir, f"client_{i+1}.csv")
        df.to_csv(path, index=False)
        all_rows.append(df)
        print(f"client_{i+1}.csv -> {len(df)} rows | label mix:\n{df['Label'].value_counts()}\n")
    full = pd.concat(all_rows, ignore_index=True)
    full.to_csv(os.path.join(args.out_dir, "full_dataset.csv"), index=False)
    print(f"Total rows: {len(full)} -> full_dataset.csv")


if __name__ == "__main__":
    main()
