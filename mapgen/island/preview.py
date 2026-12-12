"""全岛离线预览：每 step 格采样一次，出带山体阴影的分区着色图。"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

from .terrain import TERRAIN


def render(path: Path, step: int = 8, extent: int = 5120) -> dict:
    xs = np.arange(-extent, extent, step) + step / 2
    X, Z = np.meshgrid(xs, xs)
    out = {"top": np.zeros(X.shape, np.int32), "water": np.zeros(X.shape, np.int32)}
    zones = {}
    for i in range(0, X.shape[0], 128):
        s = TERRAIN.sample(X[i:i + 128], Z[i:i + 128])
        out["top"][i:i + 128] = s["top"]
        out["water"][i:i + 128] = s["water"]
        for k in ("fuji", "hakone", "country", "hub", "city", "cliff"):
            zones.setdefault(k, np.zeros(X.shape))[i:i + 128] = s[k]
    top = out["top"].astype(np.float64)
    gz, gx = np.gradient(top, step)
    shade = np.clip(0.75 + 1.6 * (-gx * 0.7 - gz * 0.7) / np.sqrt(1 + gx ** 2 + gz ** 2), 0.35, 1.25)
    t = np.clip((top - 63) / 240, 0, 1)
    rgb = np.stack([0.33 + 0.5 * t, 0.55 + 0.25 * t - 0.2 * t * t, 0.25 + 0.35 * t], -1)
    snow = top > 255
    rgb[snow] = [0.95, 0.95, 0.97]
    rgb[zones["city"] > 0.9] = [0.55, 0.55, 0.6]
    rgb[zones["hub"] > 0.9] = [0.85, 0.55, 0.65]
    rgb[zones["country"] > 0.8] = rgb[zones["country"] > 0.8] * 0.7 + np.array([0.6, 0.7, 0.2]) * 0.3
    rgb = rgb * shade[..., None]
    wat = out["water"] > 0
    depth = np.clip((out["water"] - top) / 23, 0, 1)
    rgb[wat] = (np.array([0.35, 0.65, 0.8]) * (1 - depth[wat, None]) + np.array([0.08, 0.2, 0.45]) * depth[wat, None])
    img = Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8))
    img.save(path)
    land = (~wat) & (top >= 62)
    return {"land_km2": round(land.sum() * step * step / 1e6, 1), "max_top": int(top.max()),
            "chunks_nonflat": int(((top != 39) | wat & (out['water'] != 62)).sum() * step * step / 256)}


if __name__ == "__main__":
    t = time.time()
    print(render(Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 8), round(time.time() - t, 1), "s")
