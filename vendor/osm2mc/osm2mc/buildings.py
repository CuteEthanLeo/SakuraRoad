"""建筑（SPEC「建筑生成规则」）：空心外壳、窗带、楼层线、平顶、夜景灯。

一个体块（outline 或 part）在自己的外接框上栅格化：
- 外层 = 足迹最外一圈（4 邻域有格子在面外）；内层 = 再往里一圈。屋顶半砖铺满整个足迹，天井保持打开。
- ≥60 m：外层玻璃，每 FLOOR_H 一条混凝土楼层线；内层整面深色。
- 15–60 m 与 <15 m：外层是墙，窗带那几格换成玻璃，后面一格深色内层。
- 窗位 = 外层一格 × 一层。按「种子 + 楼 + 窗位」点亮其中 30–40%：光源放在内层、窗位正后方；
  亮窗中约一半把外层玻璃换成暖色或冷色玻璃。
- 城市开了 osm_style 时（见 roofs.py）：有 roof 的体块墙只到檐口，上面起坡；有 look 的体块按 OSM 颜色 / 材质
  用整面单色墙，不开窗，可选檐下一圈暖光。
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import GROUND_Y, MAX_Y
from .rng import pick, pick_many, uniform
from .roofs import Roof, draw as draw_roof
from .voxel import RegionVolume, erode4, own_mask


@dataclass(frozen=True)
class Volume:
    key: int        # osm_key
    group: int      # 同一栋楼的 part 共用一套配色
    geom: object    # MC 坐标的面
    bottom: int     # 离地的方块层数（part 的 min_height）
    top: int
    cls: str        # tall / mid / low
    roof: Roof | None = None        # 坡屋顶（只在 osm_style 开启时有）
    look: str | None = None         # osm_style.looks 的键；None 走通用规则
    roof_block: str | None = None   # 平顶换成的方块（按 roof:colour 或 look）；None 用 buildings.roof


def classify(top_m: float, blocks: dict) -> str:
    b = blocks["buildings"]
    if top_m >= b["tall"]["min_height"]:
        return "tall"
    return "mid" if top_m >= b["mid"]["min_height"] else "low"


def _inner_neighbors(outer: np.ndarray, inner: np.ndarray):
    """每个外层格在 4 邻域里找一个内层格（顺序：东、西、南、北）；角上的找不到。"""
    oj, oi = np.nonzero(outer)
    nj = np.full(oj.shape, -1)
    ni = np.full(oi.shape, -1)
    h, w = outer.shape
    for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        jj, ii = oj + dj, oi + di
        ok = (nj < 0) & (jj >= 0) & (jj < h) & (ii >= 0) & (ii < w)
        ok[ok] = inner[jj[ok], ii[ok]]
        nj[ok], ni[ok] = jj[ok], ii[ok]
    return oj, oi, nj, ni


def render(rv: RegionVolume, vol: Volume, blocks: dict, seed: int) -> dict:
    """把一个体块写进 rv（只写落在 rv 窗口里的部分）。返回窗位/亮窗计数。"""
    floor_h = blocks["floor_height"]
    cfg = blocks["buildings"][vol.cls]
    mask, bx0, bz0 = own_mask(vol.geom)
    if not mask.any():
        return {"windows": 0, "lit": 0}
    interior = erode4(mask)
    outer = mask & ~interior
    inner = interior & ~erode4(interior)
    yb, yt = GROUND_Y + 1 + vol.bottom, GROUND_Y + vol.top
    ye = yt - vol.roof.height if vol.roof else yt  # 墙顶（檐口）
    ys = np.arange(yb, ye + 1)
    rows = (ys - yb) % floor_h
    g = vol.group
    oj, oi, nj, ni = _inner_neighbors(outer, inner)
    ox, oz = oi + bx0, oj + bz0
    ij, ii = np.nonzero(inner)
    ix, iz = ii + bx0, ij + bz0

    look = blocks["osm_style"]["looks"][vol.look] if vol.look else None
    if look:
        inner_id = rv.id(look["wall"])
        rv.put_columns(ox, oz, ys, inner_id)
    elif vol.cls == "tall":
        glass = rv.id(pick(cfg["outer_glass"], seed, g, "glass"))
        inner_id = rv.id(pick(cfg["inner"], seed, g, "inner"))
        band = rv.id(pick(cfg["floor_band"], seed, g, "band"))
        window_rows = list(range(1, floor_h))
        rv.put_columns(ox, oz, ys, np.where(rows == 0, band, glass))
        rv.put_columns(ix, iz, ys, inner_id)
    else:
        wall = rv.id(pick(cfg["wall"], seed, g, "wall"))
        glass = rv.id(pick(cfg["window_glass"], seed, g, "glass"))
        inner_id = rv.id(pick(cfg["window_inner"], seed, g, "inner"))
        window_rows = list(cfg["window_rows"])
        is_window = np.isin(rows, window_rows)
        rv.put_columns(ox, oz, ys, np.where(is_window, glass, wall))
        rv.put_columns(ix, iz, ys[is_window], inner_id)

    if vol.roof:
        style = blocks["osm_style"]
        draw_roof(rv, vol.roof, vol.geom, mask, bx0, bz0, ye, style["roofs"][vol.roof.family],
                  closed_bottom=vol.bottom > 0 and ye < yb)
    elif yt + 1 <= MAX_Y:
        mj, mi = np.nonzero(mask)
        rv.put_columns(mi + bx0, mj + bz0, [yt + 1], rv.id(vol.roof_block or blocks["buildings"]["roof"]))
    if vol.bottom > 0 and ye >= yb:  # 悬空 part：底面封住，避免从下方看进空腔
        cj, ci = np.nonzero(interior & ~inner)
        rv.put_columns(ci + bx0, cj + bz0, [yb], inner_id)
    if look:
        if look.get("eave_lights") and ye >= yb:
            _eave_lights(rv, ox, oz, ye, blocks["osm_style"]["eave_lights"], seed, g)
        return {"windows": 0, "lit": 0}

    # 夜景灯
    n_floors = (ye - yb + 1) // floor_h
    has = nj >= 0
    if n_floors == 0 or not has.any():
        return {"windows": 0, "lit": 0}
    lights = blocks["lights"]
    fx, fz = ox[has], oz[has]                       # 窗位所在的外层格
    nx, nz = ni[has] + bx0, nj[has] + bz0           # 它正后方的内层格
    floors = np.arange(n_floors)[:, None]
    lo, hi = lights["lit_ratio"]
    ratio = lo + (hi - lo) * uniform(seed, g, "lit_ratio")
    lit = uniform(seed, g, fx[None, :], fz[None, :], floors, "lit") < ratio
    fi, ci = np.nonzero(lit)
    if fi.size:
        px, pz = fx[ci], fz[ci]
        sources = pick_many(lights["sources"], uniform(seed, g, px, pz, fi, "source"))
        rv.put_points(nx[ci], yb + fi * floor_h + cfg["light_row"], nz[ci],
                      np.array([rv.id(s) for s in sources], dtype=np.uint16))
        tinted = uniform(seed, g, px, pz, fi, "tint") < lights["tinted_ratio"]
        if tinted.any():
            tints = pick_many(lights["tints"], uniform(seed, g, px[tinted], pz[tinted], fi[tinted], "tint_color"))
            tint_ids = np.array([rv.id(t) for t in tints], dtype=np.uint16)
            for r in window_rows:
                rv.put_points(px[tinted], yb + fi[tinted] * floor_h + r, pz[tinted], tint_ids)
    inwin = (fx >= rv.x0) & (fx < rv.x0 + rv.w) & (fz >= rv.z0) & (fz < rv.z0 + rv.d)  # 跨窗口的楼只算本窗口的窗
    return {"windows": int(inwin.sum() * n_floors), "lit": int(inwin[ci].sum())}


def _eave_lights(rv: RegionVolume, ox, oz, y: int, cfg: dict, seed: int, g: int) -> None:
    """檐下一圈暖光：外层墙的最上一层，每 spacing 格嵌一个光源（2026-11-01 用户确认）。"""
    on = (ox + oz) % cfg["spacing"] == 0
    if on.any():
        sources = pick_many(cfg["sources"], uniform(seed, g, ox[on], oz[on], "eave"))
        rv.put_points(ox[on], np.full(int(on.sum()), y), oz[on], np.array([rv.id(s) for s in sources], dtype=np.uint16))
