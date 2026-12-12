"""地面（SPEC「地面」「水系」）：类别栅格 + 地表那一层（y=63）和水体。

覆盖优先级从高到低：建筑 > 码头 > 水 > 道路 > 铁路 > 人行道 > 公园/绿地 > 地块默认铺装。
数值越大优先级越高，栅格化时取最大值即可。码头是第 0 步方案加的：码头面要盖在水面上方。
"""
from __future__ import annotations

import numpy as np

from . import GROUND_Y, WATER_TOP_Y
from .rng import pick_many, uniform
from .voxel import Y0, RegionVolume, window_mask

NONE, PAVING, GREEN, SIDEWALK, RAIL, ROAD, WATER, PIER, BUILDING = range(9)
CATEGORY_NAMES = ["none", "paving", "green", "sidewalk", "rail", "road", "water", "pier", "building"]


def categories(scene, x0: int, z0: int, w: int, d: int, rect) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """窗口内的类别栅格、水面掩码、公园/林地掩码（种树用）。"""
    cat = np.zeros((d, w), dtype=np.uint8)
    rx0, rz0, rx1, rz1 = rect
    xs = np.arange(x0, x0 + w)
    zs = np.arange(z0, z0 + d)
    inside = ((zs >= rz0) & (zs <= rz1))[:, None] & ((xs >= rx0) & (xs <= rx1))[None, :]
    cat[inside] = PAVING
    water = np.zeros((d, w), dtype=bool)
    park = np.zeros((d, w), dtype=bool)
    for code, geoms in scene.ground_layers(x0, z0, w, d):
        for g in geoms:
            m = window_mask(g, x0, z0, w, d) & inside
            np.maximum(cat, np.where(m, code, 0).astype(np.uint8), out=cat)
            if code == WATER:
                water |= m
    for g in scene.query("park", x0, z0, w, d):
        park |= window_mask(g, x0, z0, w, d) & inside
    return cat, water, park


def fill_ground(rv: RegionVolume, cat: np.ndarray, water: np.ndarray, blocks: dict, city: dict, seed: int) -> None:
    """写 y=48..63：石头打底，y=63 按类别铺地表，水体向下挖。cat/water 的形状与 rv 的窗口一致。"""
    g, wld = blocks["ground"], blocks["world"]
    rv.vol[0 : GROUND_Y - Y0] = rv.id(wld["stone"])
    surface = np.full(cat.shape, rv.id(wld["grass"]), dtype=np.uint16)  # bbox 外与超平坦生成器一致
    gx, gz = np.meshgrid(np.arange(rv.x0, rv.x0 + rv.w), np.arange(rv.z0, rv.z0 + rv.d))
    paving = pick_many(g["default_paving"], uniform(seed, gx, gz, "paving"))
    paving_ids = {name: rv.id(name) for name in sorted(set(paving.ravel()))}
    pave = cat == PAVING
    surface[pave] = np.vectorize(paving_ids.__getitem__, otypes=[np.uint16])(paving[pave])
    for code, state in ((GREEN, g["green"]), (SIDEWALK, g["sidewalk"]), (RAIL, g["rail_bed"]),
                        (ROAD, g["road"][city.get("road_material", "gray")]), (PIER, g["pier"]),
                        (BUILDING, g["under_building"])):
        surface[cat == code] = rv.id(state)
    surface[cat == WATER] = 0  # 水面上方（y=63）是空气
    rv.vol[GROUND_Y - Y0] = surface
    wet = (cat == WATER) | ((cat == PIER) & water)  # 码头下面的水保留
    depth = int(city.get("water_depth", 5))
    if not 4 <= depth <= 6:
        raise ValueError("SPEC：water_depth 必须在 4–6")
    water_id, floor_id = rv.id(blocks["water"]["block"]), rv.id(blocks["water"]["floor"])
    for k in range(depth):
        rv.vol[WATER_TOP_Y - k - Y0][wet] = water_id
    rv.vol[WATER_TOP_Y - depth - Y0][wet] = floor_id
