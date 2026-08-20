"""Baseline 2: all organizations' RAW data is pooled centrally (the thing
federated learning exists to avoid) and one model is trained on the union.
This is the "upper bound" comparison point -> best possible accuracy but
zero data privacy."""
import glob
import json
import os

import pandas as pd
import torch
import torch.nn as nn

from evaluation import evaluate_predictions
from model import IDSNet
from preprocessing import class_names, fit_scaler, num_classes, split, transform

MODE = "binary"
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")
MODELS_DIR = os.path.join(os.path.dirname(__file__), "models")


def main(epochs=40, lr=0.01):
    frames = [pd.read_csv(p) for p in sorted(glob.glob(os.path.join(DATA_DIR, "client_*.csv")))]
    full = pd.concat(frames, ignore_index=True)
    train_df, test_df = split(full)

    scaler = fit_scaler(train_df)
    X_train, y_train = transform(train_df, scaler, MODE)
    X_test, y_test = transform(test_df, scaler, MODE)

    model = IDSNet(X_train.shape[1], num_classes(MODE))
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    loss_fn = nn.CrossEntropyLoss()
    Xt, yt = torch.tensor(X_train), torch.tensor(y_train)
    ds = torch.utils.data.TensorDataset(Xt, yt)
    loader = torch.utils.data.DataLoader(ds, batch_size=128, shuffle=True)

    for epoch in range(epochs):
        model.train()
        for xb, yb in loader:
            opt.zero_grad()
            loss = loss_fn(model(xb), yb)
            loss.backward()
            opt.step()

    model.eval()
    with torch.no_grad():
        preds = model(torch.tensor(X_test)).argmax(dim=1).numpy()
    metrics = evaluate_predictions(y_test, preds, class_names(MODE))
    print(f"[centralized] acc={metrics['accuracy']} f1={metrics['f1_macro']}")

    os.makedirs(RESULTS_DIR, exist_ok=True)
    os.makedirs(MODELS_DIR, exist_ok=True)
    with open(os.path.join(RESULTS_DIR, "centralized.json"), "w") as f:
        json.dump(metrics, f, indent=2)
    torch.save(model.state_dict(), os.path.join(MODELS_DIR, "centralized_model.pt"))
    print("Saved results/centralized.json and models/centralized_model.pt")


if __name__ == "__main__":
    main()
