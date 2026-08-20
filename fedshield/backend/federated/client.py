import numpy as np
import torch
import torch.nn as nn
from flwr.client import Client, ClientApp, NumPyClient

from model import IDSNet, get_weights, set_weights


class IDSClient(NumPyClient):
    """One simulated organization. Only model weights ever leave this object —
    X_train/X_test (raw traffic-derived features) never do."""

    def __init__(self, client_id, X_train, y_train, X_test, y_test, num_classes, local_epochs=2, lr=0.01):
        self.client_id = client_id
        self.X_train = torch.tensor(X_train)
        self.y_train = torch.tensor(y_train)
        self.X_test = torch.tensor(X_test)
        self.y_test = torch.tensor(y_test)
        self.model = IDSNet(X_train.shape[1], num_classes)
        self.local_epochs = local_epochs
        self.lr = lr

    def get_parameters(self, config):
        return get_weights(self.model)

    def fit(self, parameters, config):
        set_weights(self.model, parameters)
        self.model.train()
        opt = torch.optim.Adam(self.model.parameters(), lr=self.lr)
        loss_fn = nn.CrossEntropyLoss()
        ds = torch.utils.data.TensorDataset(self.X_train, self.y_train)
        loader = torch.utils.data.DataLoader(ds, batch_size=64, shuffle=True)
        for _ in range(self.local_epochs):
            for xb, yb in loader:
                opt.zero_grad()
                loss = loss_fn(self.model(xb), yb)
                loss.backward()
                opt.step()
        return get_weights(self.model), len(self.X_train), {"client_id": self.client_id}

    def evaluate(self, parameters, config):
        set_weights(self.model, parameters)
        self.model.eval()
        loss_fn = nn.CrossEntropyLoss()
        with torch.no_grad():
            logits = self.model(self.X_test)
            loss = loss_fn(logits, self.y_test).item()
            preds = logits.argmax(dim=1)
            acc = (preds == self.y_test).float().mean().item()
        return loss, len(self.X_test), {"accuracy": acc, "client_id": self.client_id}
