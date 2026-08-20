import torch
import torch.nn as nn


class IDSNet(nn.Module):
    """Input -> Dense(64) -> ReLU -> Dense(32) -> ReLU -> Dense(16) -> Output"""

    def __init__(self, in_features: int, num_classes: int = 2):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_features, 64), nn.ReLU(), nn.Dropout(0.15),
            nn.Linear(64, 32), nn.ReLU(),
            nn.Linear(32, 16), nn.ReLU(),
            nn.Linear(16, num_classes),
        )

    def forward(self, x):
        return self.net(x)


def get_weights(model: nn.Module):
    return [v.cpu().numpy() for v in model.state_dict().values()]


def set_weights(model: nn.Module, weights):
    state_dict = model.state_dict()
    for k, w in zip(state_dict.keys(), weights):
        state_dict[k] = torch.tensor(w)
    model.load_state_dict(state_dict, strict=True)
