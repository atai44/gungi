"""Policy/value network: a small residual CNN over the 9x9 board."""
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F

import gungi_engine as ge

N_PLANES = ge.N_PLANES
N_ACTIONS = ge.N_ACTIONS
N_POLICY_PLANES = (N_ACTIONS - 1) // 81


class Block(nn.Module):
    def __init__(self, ch: int):
        super().__init__()
        self.c1 = nn.Conv2d(ch, ch, 3, padding=1, bias=False)
        self.b1 = nn.BatchNorm2d(ch)
        self.c2 = nn.Conv2d(ch, ch, 3, padding=1, bias=False)
        self.b2 = nn.BatchNorm2d(ch)

    def forward(self, x):
        y = F.relu(self.b1(self.c1(x)))
        y = self.b2(self.c2(y))
        return F.relu(x + y)


class GungiNet(nn.Module):
    """Input [B, N_PLANES, 9, 9] -> (policy logits [B, N_ACTIONS], value [B] in [-1, 1])."""

    def __init__(self, channels: int = 64, blocks: int = 6):
        super().__init__()
        self.channels, self.blocks = channels, blocks
        self.stem = nn.Sequential(
            nn.Conv2d(N_PLANES, channels, 3, padding=1, bias=False),
            nn.BatchNorm2d(channels),
            nn.ReLU(),
        )
        self.tower = nn.Sequential(*[Block(channels) for _ in range(blocks)])
        # Policy: one logit per (plane, square), plus a pooled logit for "done".
        self.p_conv = nn.Sequential(
            nn.Conv2d(channels, channels, 1, bias=False), nn.BatchNorm2d(channels), nn.ReLU()
        )
        self.p_out = nn.Conv2d(channels, N_POLICY_PLANES, 1)
        self.p_done = nn.Linear(channels, 1)
        # Value.
        self.v_conv = nn.Sequential(nn.Conv2d(channels, 8, 1, bias=False), nn.BatchNorm2d(8), nn.ReLU())
        self.v_fc1 = nn.Linear(8 * 81, 128)
        self.v_fc2 = nn.Linear(128, 1)

    def forward(self, x):
        x = x.view(-1, N_PLANES, 9, 9)
        h = self.tower(self.stem(x))
        p = self.p_conv(h)
        planes = self.p_out(p).flatten(1)
        done = self.p_done(p.mean(dim=(2, 3)))
        logits = torch.cat([planes, done], dim=1)
        v = self.v_conv(h).flatten(1)
        v = torch.tanh(self.v_fc2(F.relu(self.v_fc1(v)))).squeeze(1)
        return logits, v

    def config(self) -> dict:
        return {"channels": self.channels, "blocks": self.blocks}


def save(model: GungiNet, path: str, **extra) -> None:
    torch.save({"config": model.config(), "state": model.state_dict(), **extra}, path)


def load(path: str) -> tuple[GungiNet, dict]:
    ckpt = torch.load(path, map_location="cpu", weights_only=False)
    model = GungiNet(**ckpt["config"])
    model.load_state_dict(ckpt["state"])
    return model, ckpt
