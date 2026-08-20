"""Baseline 1: each organization trains and evaluates ONLY on its own data.
No collaboration at all -> shows the cost of not sharing knowledge."""
import glob
import json
import os

import numpy as np
import pandas as pd
import torch
import torch.nn as nn

from evaluation import evaluate_predictions
from model import IDSNet
from preprocessing import class_names, fit_scaler, num_classes, split, transform

MODE = "binary"
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")


def train_one_client(df, epochs=15, lr=0.01):
    train_df, test_df = split(df)
    scaler = fit_scaler(train_df)
    X_train, y_train = transform(train_df, scaler, MODE)
    X_test, y_test = transform(test_df, scaler, MODE)

    model = IDSNet(X_train.shape[1], num_classes(MODE))
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    loss_fn = nn.CrossEntropyLoss()
    Xt, yt = torch.tensor(X_train), torch.tensor(y_train)
    for _ in range(epochs):
        opt.zero_grad()
        loss = loss_fn(model(Xt), yt)
        loss.backward()
        opt.step()

    model.eval()
    with torch.no_grad():
        preds = model(torch.tensor(X_test)).argmax(dim=1).numpy()
    return evaluate_predictions(y_test, preds, class_names(MODE))


def main():
    results = {}
    for path in sorted(glob.glob(os.path.join(DATA_DIR, "client_*.csv"))):
        cid = os.path.basename(path).replace(".csv", "")
        df = pd.read_csv(path)
        metrics = train_one_client(df)
        results[cid] = metrics
        print(f"[local-only] {cid}: acc={metrics['accuracy']} f1={metrics['f1_macro']}")

    avg_acc = float(np.mean([r["accuracy"] for r in results.values()]))
    avg_f1 = float(np.mean([r["f1_macro"] for r in results.values()]))
    out = {"per_client": results, "average": {"accuracy": round(avg_acc, 4), "f1_macro": round(avg_f1, 4)}}

    os.makedirs(RESULTS_DIR, exist_ok=True)
    with open(os.path.join(RESULTS_DIR, "local_only.json"), "w") as f:
        json.dump(out, f, indent=2)
    print("Saved results/local_only.json")


if __name__ == "__main__":
    main()
