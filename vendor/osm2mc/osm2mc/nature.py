"""树、铁轨、墙（SPEC「地面」「水系」里除地表以外的部分）。"""
from __future__ import annotations

import numpy as np

from . import GROUND_Y
from .ground import GREEN, PAVING, RAIL, SIDEWALK
from .rng import uniform
from .voxel import RegionVolume, own_mask

TREE_OK = (GREEN, SIDEWALK, PAVING)  # 行道树和公园树只种在这些地面上


def _leaf_offsets() -> list[tuple[int, int, int]]:
    """相对树干顶端的叶子位置：下两层 5×5 去角，顶层 3×3，再上一层十字。"""
    out = []
    for dy in (-2, -1):
        out += [(dx, dy, dz) for dx in range(-2, 3) for dz in range(-2, 3) if not (abs(dx) == 2 and abs(dz) == 2)]
    out += [(dx, 0, dz) for dx in range(-1, 2) for dz in range(-1, 2)]
    out += [(0, 1, 0), (1, 1, 0), (-1, 1, 0), (0, 1, 1), (0, 1, -1)]
    return out


LEAVES = np.array(_leaf_offsets())


def park_tree_points(park: np.ndarray, cat: np.ndarray, x0: int, z0: int, blocks: dict, seed: int):
    """公园 / 林地里按密度抽样：全局网格每格最多一棵、格内位置抖动，跨窗口结果一致。"""
    t = blocks["trees"]
    g = int(t["park_spacing"])
    p = min(1.0, float(t["park_density"]) * g * g)
    d, w = park.shape
    gx = np.arange((x0 // g) * g, x0 + w, g)
    gz = np.arange((z0 // g) * g, z0 + d, g)
    GX, GZ = np.meshgrid(gx, gz)
    keep = uniform(seed, GX, GZ, "park_tree") < p
    px = GX + (uniform(seed, GX, GZ, "jx") * g).astype(np.int64)
    pz = GZ + (uniform(seed, GX, GZ, "jz") * g).astype(np.int64)
    li, lj = px - x0, pz - z0
    inside = keep & (li >= 0) & (li < w) & (lj >= 0) & (lj < d)
    li, lj, px, pz = li[inside], lj[inside], px[inside], pz[inside]
    ok = park[lj, li] & (cat[lj, li] == GREEN)
    return list(zip(px[ok].tolist(), pz[ok].tolist()))


def place_trees(rv: RegionVolume, points, cat: np.ndarray, cx0: int, cz0: int, blocks: dict, seed: int) -> list:
    """points：[(x, z)] 全局坐标。cat 是以 (cx0, cz0) 为原点的类别栅格（比 rv 窗口大一圈）。返回实际种下的位置。"""
    t = blocks["trees"]
    log, leaves = rv.id(t["log"]), rv.id(t["leaves"])
    lo, hi = t["trunk_height"]
    placed = []
    for x, z in sorted(set(points)):
        j, i = z - cz0, x - cx0
        if not (0 <= j < cat.shape[0] and 0 <= i < cat.shape[1]) or cat[j, i] not in TREE_OK:
            continue
        h = lo + int(uniform(seed, x, z, "trunk") * (hi - lo + 1))
        top = GROUND_Y + h
        rv.put_columns([x], [z], np.arange(GROUND_Y + 1, top + 1), log)
        rv.put_points(x + LEAVES[:, 0], top + LEAVES[:, 1], z + LEAVES[:, 2], leaves, only_air=True)
        placed.append((x, z))
    return placed


RAIL_SHAPES = {  # (北, 南, 东, 西) 是否有相邻铁轨 → shape
    (True, False, True, False): "north_east", (True, False, False, True): "north_west",
    (False, True, True, False): "south_east", (False, True, False, True): "south_west",
}


def rail_shape(n: bool, s: bool, e: bool, w: bool) -> str:
    if (n, s, e, w) in RAIL_SHAPES:
        return RAIL_SHAPES[(n, s, e, w)]
    if n or s:
        return "north_south"
    return "east_west" if e or w else "north_south"


def place_rails(rv: RegionVolume, cells: set, cat: np.ndarray, cx0: int, cz0: int, blocks: dict) -> int:
    """cells：铁轨中线经过的方块（全局）。只在类别仍是铁路的格子上放轨道，形状按 4 邻接计算。"""
    def on_rail(x, z):
        j, i = z - cz0, x - cx0
        return (x, z) in cells and 0 <= j < cat.shape[0] and 0 <= i < cat.shape[1] and cat[j, i] == RAIL

    base = blocks["ground"]["rail"]
    placed = 0
    for x, z in sorted(cells):
        if not on_rail(x, z):
            continue
        shape = rail_shape(on_rail(x, z - 1), on_rail(x, z + 1), on_rail(x + 1, z), on_rail(x - 1, z))
        rv.put_points([x], [GROUND_Y + 1], [z], rv.id(f"{base}[shape={shape},waterlogged=false]"))
        placed += 1
    return placed


def place_wall(rv: RegionVolume, geom, height: int, block: str, top: str | None) -> None:
    mask, x0, z0 = own_mask(geom, pad=0)
    mj, mi = np.nonzero(mask)
    if mj.size == 0:
        return
    xs, zs = mi + x0, mj + z0
    rv.put_columns(xs, zs, np.arange(GROUND_Y + 1, GROUND_Y + 1 + height), rv.id(block))
    if top:
        rv.put_columns(xs, zs, [GROUND_Y + 1 + height], rv.id(top))

