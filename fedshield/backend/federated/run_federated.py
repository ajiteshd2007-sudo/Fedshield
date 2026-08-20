"""FedShield federated training loop: Flower + FedAvg.

Global Model -> Send to Clients -> Local Training -> Model Updates Only
-> FedAvg Aggregation -> New Global Model -> Repeat for N rounds.

Raw traffic (X_train/X_test) is created and consumed only inside each
IDSClient instance/process; only NumPy weight arrays and scalar metrics
cross the simulated "network" boundary via Flower.
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # backend/

from flwr.client import Client, ClientApp
from flwr.common import Context, Parameters, ndarrays_to_parameters, parameters_to_ndarrays
from flwr.server import ServerApp, ServerAppComponents, ServerConfig
from flwr.server.strategy import FedAvg
from flwr.simulation import run_simulation

from evaluation import evaluate_predictions
from federated.client import IDSClient
from model import IDSNet, set_weights
from preprocessing import class_names, fit_scaler, num_classes, split, transform

MODE = "binary"
DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
RESULTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "results")
MODELS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "models")
N_ROUNDS = 8
LOCAL_EPOCHS = 2

client_datasets = {}   # cid -> (X_train, y_train, X_test, y_test), filled in main()
client_ids_ordered = []
round_history = []     # [{round, global_accuracy, per_client:[{client_id, accuracy, n_samples}]}]


def load_client_data():
    paths = sorted(glob.glob(os.path.join(DATA_DIR, "client_*.csv")))
    frames = {os.path.basename(p).replace(".csv", ""): pd.read_csv(p) for p in paths}
    train_frames, test_frames = {}, {}
    for cid, df in frames.items():
        tr, te = split(df)
        train_frames[cid], test_frames[cid] = tr, te
    # Shared preprocessing contract fit on the union of TRAIN splits (feature
    # ranges only -- no raw records ever leave a client in the real workflow).
    scaler = fit_scaler(pd.concat(train_frames.values(), ignore_index=True))

    data = {}
    for cid in frames:
        X_train, y_train = transform(train_frames[cid], scaler, MODE)
        X_test, y_test = transform(test_frames[cid], scaler, MODE)
        data[cid] = (X_train, y_train, X_test, y_test)
    return data, scaler


def client_fn(context: Context) -> Client:
    cid = client_ids_ordered[context.node_config["partition-id"]]
    X_train, y_train, X_test, y_test = client_datasets[cid]
    return IDSClient(cid, X_train, y_train, X_test, y_test, num_classes(MODE),
                      local_epochs=LOCAL_EPOCHS).to_client()


class SavingFedAvg(FedAvg):
    """FedAvg that records round-by-round accuracy and keeps the latest
    aggregated global weights so we can rebuild the final global model."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.latest_parameters = None

    def aggregate_fit(self, server_round, results, failures):
        aggregated_parameters, metrics = super().aggregate_fit(server_round, results, failures)
        if aggregated_parameters is not None:
            self.latest_parameters = aggregated_parameters
        return aggregated_parameters, metrics

    def aggregate_evaluate(self, server_round, results, failures):
        loss, metrics = super().aggregate_evaluate(server_round, results, failures)
        per_client = []
        total = 0
        weighted_acc = 0.0
        for _, evaluate_res in results:
            n = evaluate_res.num_examples
            acc = evaluate_res.metrics.get("accuracy", 0.0)
            cid = evaluate_res.metrics.get("client_id", "?")
            per_client.append({"client_id": cid, "accuracy": round(acc, 4), "n_samples": n})
            total += n
            weighted_acc += n * acc
        global_acc = round(weighted_acc / total, 4) if total else 0.0
        round_history.append({"round": server_round, "global_accuracy": global_acc, "per_client": per_client})
        print(f"  round {server_round}: federated global accuracy = {global_acc}")
        return loss, metrics


def main():
    global client_datasets, client_ids_ordered
    client_datasets, scaler = load_client_data()
    client_ids_ordered = list(client_datasets.keys())
    n_clients = len(client_ids_ordered)
    in_features = client_datasets[client_ids_ordered[0]][0].shape[1]
    n_classes = num_classes(MODE)

    init_model = IDSNet(in_features, n_classes)
    init_params = ndarrays_to_parameters([v.cpu().numpy() for v in init_model.state_dict().values()])

    strategy = SavingFedAvg(
        fraction_fit=1.0,
        fraction_evaluate=1.0,
        min_fit_clients=n_clients,
        min_evaluate_clients=n_clients,
        min_available_clients=n_clients,
        initial_parameters=init_params,
    )

    def server_fn(context: Context):
        return ServerAppComponents(strategy=strategy, config=ServerConfig(num_rounds=N_ROUNDS))

    server_app = ServerApp(server_fn=server_fn)
    client_app = ClientApp(client_fn=client_fn)

    print(f"Starting federated simulation: {n_clients} clients, {N_ROUNDS} rounds, FedAvg")
    run_simulation(
        server_app=server_app,
        client_app=client_app,
        num_supernodes=n_clients,
        backend_config={"client_resources": {"num_cpus": 1, "num_gpus": 0}},
    )

    # ---- Rebuild the final global model from the last aggregated round ----
    final_model = IDSNet(in_features, n_classes)
    if strategy.latest_parameters is not None:
        weights = parameters_to_ndarrays(strategy.latest_parameters)
        set_weights(final_model, weights)

    # Evaluate the final global model on the UNION of all clients' held-out
    # test sets -> comparable to the centralized/local-only evaluation.
    final_model.eval()
    X_all, y_all = [], []
    for cid in client_ids_ordered:
        _, _, X_test, y_test = client_datasets[cid]
        X_all.append(X_test)
        y_all.append(y_test)
    X_all = np.concatenate(X_all)
    y_all = np.concatenate(y_all)
    with torch.no_grad():
        preds = final_model(torch.tensor(X_all)).argmax(dim=1).numpy()
    metrics = evaluate_predictions(y_all, preds, class_names(MODE))
    metrics["rounds"] = N_ROUNDS
    metrics["clients"] = client_ids_ordered
    metrics["round_history"] = round_history
    print(f"[federated] final acc={metrics['accuracy']} f1={metrics['f1_macro']}")

    os.makedirs(RESULTS_DIR, exist_ok=True)
    os.makedirs(MODELS_DIR, exist_ok=True)
    with open(os.path.join(RESULTS_DIR, "federated.json"), "w") as f:
        json.dump(metrics, f, indent=2)
    torch.save(final_model.state_dict(), os.path.join(MODELS_DIR, "federated_global_model.pt"))
    print("Saved results/federated.json and models/federated_global_model.pt")


if __name__ == "__main__":
    main()
