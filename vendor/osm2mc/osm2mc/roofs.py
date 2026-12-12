"""斜顶与按 OSM 颜色 / 材质上色。只在城市 config 写了 osm_style: true 时启用（2026-11-01 用户确认只用于北京）。

OSM Simple 3D Buildings 的约定：height 含屋顶，roof:height 是屋顶那一段。所以墙从底到 height − roof:height，
屋顶在其上按 roof:shape 起坡。

屋顶几何在体块的最小外接矩形上算：长边方向为 u、短边为 v，roof:orientation=across 时屋脊转 90°。
skillion 按 roof:direction 起坡（罗盘方位，从高处指向低处）。

坡面每格先算一个 0..R 的高度 h，再取 n = ⌊h⌋ 层：
- 顶块：上坡方向的邻格更高就放朝上坡的楼梯，否则按小数部分放台阶或整块。
- 顶块下面补整块，一直补到四邻里最低的那层，屋顶外壳不漏缝。
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .heights import parse_length, parse_levels
from .voxel import RegionVolume

COMPASS = {"N": 0, "NNE": 22.5, "NE": 45, "ENE": 67.5, "E": 90, "ESE": 112.5, "SE": 135, "SSE": 157.5,
           "S": 180, "SSW": 202.5, "SW": 225, "WSW": 247.5, "W": 270, "WNW": 292.5, "NW": 315, "NNW": 337.5}
FACINGS = (("east", 1, 0), ("west", -1, 0), ("south", 0, 1), ("north", 0, -1))  # MC：东 +X，南 +Z


@dataclass(frozen=True)
class Roof:
    shape: str                # gabled / hipped / pyramidal / skillion / dome
    height: int               # 屋顶段的方块层数 R
    direction: float | None   # skillion：从高到低的罗盘方位（度）
    across: bool              # roof:orientation=across：屋脊垂直于长边
    family: str               # blocks.yaml osm_style.roofs 里的材质组


def _text(tags: dict, key: str) -> str:
    return str(tags.get(key, "")).strip().lower()


def _direction(text) -> float | None:
    if text is None:
        return None
    t = str(text).strip().upper()
    if t in COMPASS:
        return float(COMPASS[t])
    try:
        return float(t) % 360
    except ValueError:
        return None


def _axes(geom):
    """最小外接矩形：(中心, 长边单位向量, 短边单位向量, 半长, 半宽)。"""
    pts = np.asarray(geom.minimum_rotated_rectangle.exterior.coords)[:4]
    a, b = pts[1] - pts[0], pts[2] - pts[1]
    la, lb = float(np.hypot(*a)), float(np.hypot(*b))
    if la < lb:
        a, b, la, lb = b, a, lb, la
    return pts.mean(axis=0), a / max(la, 1e-9), b / max(lb, 1e-9), max(la / 2, 0.5), max(lb / 2, 0.5)


def look_of(tags: dict, style: dict) -> str | None:
    """外观键（osm_style.looks）：先看 building:colour，再看 building:material；都对不上走通用规则。"""
    return style["wall_colours"].get(_text(tags, "building:colour")) or style["wall_materials"].get(_text(tags, "building:material"))


def roof_family(tags: dict, style: dict) -> str | None:
    """屋顶材质组：先看 roof:colour，再看 roof:material。"""
    return style["roof_colours"].get(_text(tags, "roof:colour")) or style["roof_materials"].get(_text(tags, "roof:material"))


def parse_roof(tags: dict, geom, bottom: int, top: int, style: dict, floor_h: int) -> Roof | None:
    shape = style["roof_shapes"].get(_text(tags, "roof:shape"))
    if shape is None:
        return None
    r = parse_length(tags.get("roof:height"))
    if r is None:
        levels = parse_levels(tags.get("roof:levels"))
        r = levels * floor_h if levels else style["roof_default_pitch"] * _axes(geom)[4]
    r = min(max(1, round(r)), top - bottom)
    return Roof(shape, r, _direction(tags.get("roof:direction")), _text(tags, "roof:orientation") == "across",
                roof_family(tags, style) or "default")


def surface(roof: Roof, geom, mask: np.ndarray, bx0: int, bz0: int):
    """每格的屋顶高度 h（0..R）和上坡方向 (ux, uz)，形状同 mask。"""
    j, i = np.indices(mask.shape)
    px, pz = bx0 + i + 0.5, bz0 + j + 0.5
    c, eu, ev, hl, hw = _axes(geom)
    u = (px - c[0]) * eu[0] + (pz - c[1]) * eu[1]
    v = (px - c[0]) * ev[0] + (pz - c[1]) * ev[1]
    su, sv = np.sign(u)[..., None], np.sign(v)[..., None]
    up_u, up_v = -su * eu, -sv * ev                     # 朝屋脊（上坡）的方向
    if roof.shape == "gabled":
        t, up = (1 - np.abs(u) / hl, up_u) if roof.across else (1 - np.abs(v) / hw, up_v)
    elif roof.shape in ("hipped", "pyramidal"):
        t1 = 1 - np.abs(v) / hw
        t2 = (hl - np.abs(u)) / hw if roof.shape == "hipped" else 1 - np.abs(u) / hl
        t, up = np.minimum(t1, t2), np.where((t1 <= t2)[..., None], up_v, up_u)
    elif roof.shape == "skillion":
        if roof.direction is None:
            d = ev
        else:
            rad = np.radians(roof.direction)
            d = np.array([np.sin(rad), -np.cos(rad)])   # 罗盘方位 → MC（北为 −Z）
        p = px * d[0] + pz * d[1]
        lo, hi = p[mask].min(), p[mask].max()
        t = (hi - p) / (hi - lo) if hi > lo else np.ones_like(p)
        up = np.broadcast_to(-d, u.shape + (2,))
    else:  # dome
        t = np.sqrt(np.clip(1 - (u / hl) ** 2 - (v / hw) ** 2, 0, 1))
        up = -(u / hl ** 2)[..., None] * eu - (v / hw ** 2)[..., None] * ev
    return roof.height * np.clip(t, 0, 1), up[..., 0], up[..., 1]


def draw(rv: RegionVolume, roof: Roof, geom, mask: np.ndarray, bx0: int, bz0: int, eave_y: int,
         family: dict, closed_bottom: bool) -> None:
    """把坡屋顶写在 eave_y 之上（第 0 层 = eave_y + 1）。closed_bottom：悬空且没有墙的体块，底层整片封住。"""
    h, ux, uz = surface(roof, geom, mask, bx0, bz0)
    n = np.where(mask, np.minimum(np.floor(h).astype(np.int64), roof.height), -1)
    pad = np.pad(n, 1, constant_values=-1)
    low = np.minimum.reduce([pad[:-2, 1:-1], pad[2:, 1:-1], pad[1:-1, :-2], pad[1:-1, 2:]])  # 四邻最低层（面外 = −1）
    start = np.zeros_like(n) if closed_bottom else np.clip(low, 0, None)
    full = rv.id(family["full"])
    for level in range(roof.height):
        jj, ii = np.nonzero(mask & (start <= level) & (level < n))
        rv.put_points(ii + bx0, np.full(ii.size, eave_y + 1 + level), jj + bz0, full)

    jj, ii = np.nonzero(mask)
    ids = np.where(h[jj, ii] - n[jj, ii] >= 0.5, full, rv.id(f"{family['slab']}[type=bottom,waterlogged=false]"))
    horizontal = np.abs(ux[jj, ii]) >= np.abs(uz[jj, ii])
    for name, dx, dz in FACINGS:
        pick = (horizontal & (np.sign(ux[jj, ii]) == dx)) if dx else (~horizontal & (np.sign(uz[jj, ii]) == dz))
        nj, ni = jj + dz, ii + dx
        inside = (nj >= 0) & (nj < n.shape[0]) & (ni >= 0) & (ni < n.shape[1])
        higher = np.zeros_like(pick)
        higher[inside] = n[nj[inside], ni[inside]] > n[jj[inside], ii[inside]]
        ids = np.where(pick & higher, rv.id(stairs_state(family["stairs"], name)), ids)
    rv.put_points(ii + bx0, eave_y + 1 + n[jj, ii], jj + bz0, ids.astype(np.uint16))


def stairs_state(base: str, facing: str) -> str:
    return f"{base}[facing={facing},half=bottom,shape=straight,waterlogged=false]"


def generated_states(blocks: dict) -> list[str]:
    """代码拼出来的方块状态（楼梯朝向、台阶），启动时和 blocks.yaml 一起对照 jar 校验。"""
    out = []
    for fam in blocks["osm_style"]["roofs"].values():
        out.append(f"{fam['slab']}[type=bottom,waterlogged=false]")
        out += [stairs_state(fam["stairs"], name) for name, _, _ in FACINGS]
    return out
