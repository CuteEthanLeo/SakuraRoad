"""多边形 → 有符号距离场（栅格化后双线性采样）。内部为正，单位：格。"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, map_coordinates

WORLD = 5120  # 世界范围 [-WORLD, WORLD)


class SDF:
    def __init__(self, polys: list[list[tuple[float, float]]], cell: int = 8, bounds: tuple[int, int, int, int] | None = None,
                 smooth: int = 0):
        x0, z0, x1, z1 = bounds or (-WORLD, -WORLD, WORLD, WORLD)
        self.x0, self.z0, self.cell = x0, z0, cell
        w, h = (x1 - x0) // cell, (z1 - z0) // cell
        img = Image.new("L", (w, h), 0)
        d = ImageDraw.Draw(img)
        for poly in polys:
            pts = [((x - x0) / cell, (z - z0) / cell) for x, z in _chaikin(poly, smooth)]
            d.polygon(pts, fill=255)
        inside = np.asarray(img) > 127
        din = distance_transform_edt(inside)
        dout = distance_transform_edt(~inside)
        self.grid = ((din - dout) * cell).astype(np.float32)

    def __call__(self, x, z) -> np.ndarray:
        gx = (np.asarray(x, dtype=np.float64) - self.x0) / self.cell - 0.5
        gz = (np.asarray(z, dtype=np.float64) - self.z0) / self.cell - 0.5
        shape = np.broadcast(gx, gz).shape
        gx, gz = np.broadcast_to(gx, shape), np.broadcast_to(gz, shape)
        return map_coordinates(self.grid, [gz.ravel(), gx.ravel()], order=1, mode="nearest").reshape(shape)


def _chaikin(poly, n: int):
    pts = list(poly)
    for _ in range(n):
        out = []
        for i in range(len(pts)):
            (ax, az), (bx, bz) = pts[i], pts[(i + 1) % len(pts)]
            out += [(0.75 * ax + 0.25 * bx, 0.75 * az + 0.25 * bz), (0.25 * ax + 0.75 * bx, 0.25 * az + 0.75 * bz)]
        pts = out
    return pts


def smoothstep(e0, e1, x):
    t = np.clip((np.asarray(x, dtype=np.float64) - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)
