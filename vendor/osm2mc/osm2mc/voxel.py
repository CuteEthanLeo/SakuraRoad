"""区域体素缓冲与栅格化工具。

RegionVolume 覆盖一个按区块对齐的矩形窗口，竖向只存 y ≥ 48（地基以下全是石头，写出时用常量 section）。
vol[y - 48, z - z0, x - x0] 是全局调色板下标，0 = 空气。
"""
from __future__ import annotations

import math

import numpy as np
import shapely

from . import MAX_Y

Y0 = 48  # 第 3 个 section 的底：地表 y=63 和水体都在 48..63 这个 section 里


class RegionVolume:
    def __init__(self, x0: int, z0: int, width: int, depth: int, top_y: int):
        assert x0 % 16 == 0 and z0 % 16 == 0 and width % 16 == 0 and depth % 16 == 0
        self.x0, self.z0, self.w, self.d = x0, z0, width, depth
        top_y = min(max(top_y, 63), MAX_Y)
        self.top_section = top_y // 16
        self.vol = np.zeros(((self.top_section + 1) * 16 - Y0, depth, width), dtype=np.uint16)
        self.palette = ["minecraft:air"]
        self._ids = {"minecraft:air": 0}

    def id(self, state: str) -> int:
        if state not in self._ids:
            self._ids[state] = len(self.palette)
            self.palette.append(state)
            if len(self.palette) > 65535:
                raise OverflowError("调色板超过 uint16")
        return self._ids[state]

    def _local(self, xs, zs):
        lx = np.asarray(xs, dtype=np.int64) - self.x0
        lz = np.asarray(zs, dtype=np.int64) - self.z0
        keep = (lx >= 0) & (lx < self.w) & (lz >= 0) & (lz < self.d)
        return lx[keep], lz[keep], keep

    def put_columns(self, xs, zs, ys, ids) -> None:
        """在 N 个柱子（xs, zs 同长）的 Y 个高度（ys）上写方块；ids 形如 (Y,)、(Y, N) 或标量。"""
        lx, lz, keep = self._local(xs, zs)
        if lx.size == 0:
            return
        ys = np.asarray(ys, dtype=np.int64)
        ok = (ys >= Y0) & (ys <= MAX_Y) & (ys - Y0 < self.vol.shape[0])
        ids = np.asarray(ids, dtype=np.uint16)
        if ids.ndim == 2:
            ids = ids[ok][:, keep]
        elif ids.ndim == 1:
            ids = ids[ok][:, None]
        yi = ys[ok] - Y0
        self.vol[yi[:, None], lz[None, :], lx[None, :]] = ids

    def put_points(self, xs, ys, zs, ids, only_air: bool = False) -> None:
        lx, lz, keep = self._local(xs, zs)
        ys = np.asarray(ys, dtype=np.int64)[keep]
        ids = np.broadcast_to(np.asarray(ids, dtype=np.uint16), keep.shape)[keep]
        ok = (ys >= Y0) & (ys - Y0 < self.vol.shape[0])
        lx, lz, ys, ids = lx[ok], lz[ok], ys[ok], ids[ok]
        if only_air:
            free = self.vol[ys - Y0, lz, lx] == 0
            lx, lz, ys, ids = lx[free], lz[free], ys[free], ids[free]
        self.vol[ys - Y0, lz, lx] = ids


def window_mask(geom, x0: int, z0: int, w: int, d: int) -> np.ndarray:
    """几何在窗口 [x0, x0+w) × [z0, z0+d) 上的栅格（格心落在面内为 True），形状 (d, w)。"""
    mask = np.zeros((d, w), dtype=bool)
    if geom is None or geom.is_empty:
        return mask
    minx, minz, maxx, maxz = geom.bounds
    i0 = max(math.ceil(minx - 0.5) - x0, 0)
    i1 = min(math.floor(maxx - 0.5) - x0 + 1, w)
    j0 = max(math.ceil(minz - 0.5) - z0, 0)
    j1 = min(math.floor(maxz - 0.5) - z0 + 1, d)
    if i0 >= i1 or j0 >= j1:
        return mask
    shapely.prepare(geom)
    xs = np.arange(x0 + i0, x0 + i1, dtype=np.float64) + 0.5
    zs = np.arange(z0 + j0, z0 + j1, dtype=np.float64) + 0.5
    gx, gz = np.meshgrid(xs, zs)
    mask[j0:j1, i0:i1] = shapely.contains_xy(geom, gx, gz)
    return mask


def own_mask(geom, pad: int = 1) -> tuple[np.ndarray, int, int]:
    """几何在自己外接框（四周各留 pad 格）上的栅格，返回 (mask, x0, z0)。"""
    minx, minz, maxx, maxz = geom.bounds
    x0, z0 = math.floor(minx) - pad, math.floor(minz) - pad
    w, d = math.ceil(maxx) + pad - x0, math.ceil(maxz) + pad - z0
    return window_mask(geom, x0, z0, w, d), x0, z0


def erode4(mask: np.ndarray) -> np.ndarray:
    """4 邻域腐蚀：自己和上下左右都在面内才保留（窗口外视为面外）。"""
    out = mask.copy()
    out[1:, :] &= mask[:-1, :]
    out[:-1, :] &= mask[1:, :]
    out[:, 1:] &= mask[:, :-1]
    out[:, :-1] &= mask[:, 1:]
    out[0, :] = out[-1, :] = False
    out[:, 0] = out[:, -1] = False
    return out


def supercover(line) -> set[tuple[int, int]]:
    """折线经过的所有方块（4 连通），用于铁轨中线。"""
    cells: set[tuple[int, int]] = set()
    coords = np.asarray(line.coords)
    for (ax, az), (bx, bz) in zip(coords[:-1], coords[1:]):
        steps = max(1, int(math.ceil(max(abs(bx - ax), abs(bz - az)) * 4)))
        prev = None
        for t in np.linspace(0.0, 1.0, steps + 1):
            cell = (math.floor(ax + (bx - ax) * t), math.floor(az + (bz - az) * t))
            if prev is not None and cell[0] != prev[0] and cell[1] != prev[1]:
                cells.add((cell[0], prev[1]))  # 斜着跨格时补一格，保持 4 连通
            cells.add(cell)
            prev = cell
    return cells
