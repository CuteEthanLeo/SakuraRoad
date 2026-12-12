"""道路横断面绘制：路面高度按半格量化（整块 + 下半砖），下方填方、两侧放坡。

阶段 0 只用直线道路（沿 X 方向）。全图阶段会在这上面加沿折线的版本。
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .canvas import Canvas

# 阶段 0 试驾后用户拍板的规则，见 docs/design-roads.md
MAX_GRADE = 0.10          # 山路坡度上限
MAX_GRADE_HIGHWAY = 0.06  # 高速公路、快速路
GUARDRAIL = "minecraft:diorite_wall"
STREET_LIGHT = "minecraft:lantern[hanging=true,waterlogged=false]"
LIGHT_POLE = "minecraft:andesite_wall[east=none,north=none,south=none,up=true,waterlogged=false,west=none]"


@dataclass
class RoadStyle:
    full: str = "minecraft:polished_blackstone"
    slab: str = "minecraft:polished_blackstone_slab[type=bottom,waterlogged=false]"
    white: str = "minecraft:white_concrete"
    white_slab: str = "minecraft:smooth_quartz_slab[type=bottom,waterlogged=false]"
    yellow: str = "minecraft:yellow_concrete"
    yellow_slab: str = "minecraft:smooth_sandstone_slab[type=bottom,waterlogged=false]"
    shoulder: str = "minecraft:polished_andesite"
    shoulder_slab: str = "minecraft:polished_andesite_slab[type=bottom,waterlogged=false]"
    fill: str = "minecraft:stone"
    slabs: bool = True          # False：只用整块（坡上每升 1 格一个台阶）
    center: str = "white_dash"  # white_dash | yellow_solid | none
    edge_lines: bool = True
    extra: dict = field(default_factory=dict)


def quantize(h: float, slabs: bool) -> float:
    return round(h * 2) / 2 if slabs else float(round(h))


def put_surface(c: Canvas, x: int, z: int, top: float, full: str, slab: str, fill: str, down_to: int,
                clear: int | None = None) -> None:
    """让 (x, z) 这一列的可行走表面高度等于 top（整数或 .5），下面填到 down_to，上面清空到 clear（默认清到画布顶）。"""
    n = math.floor(top)
    if top - n >= 0.5:
        c.fill(x, down_to, z, x, n - 2, z, fill)
        c.set(x, n - 1, z, full)
        c.set(x, n, z, slab)
    else:
        c.fill(x, down_to, z, x, n - 2, z, fill)
        c.set(x, n - 1, z, full)
    # 清掉表面以上的地形（隧道段传 clear=表面+净空，洞顶另画）
    c.fill(x, n + (1 if top - n >= 0.5 else 0), z, x, c.y_hi - 1 if clear is None else clear, z, "minecraft:air")


def ground_column(c: Canvas, x: int, z: int, top_y: int, grass: str = "minecraft:grass_block") -> None:
    """平地或土坡：top_y 是地表方块的 y。"""
    c.fill(x, c.y_lo, z, x, top_y - 4, z, "minecraft:stone")
    c.fill(x, top_y - 3, z, x, top_y - 1, z, "minecraft:dirt")
    c.set(x, top_y, z, grass)


def straight_road_x(c: Canvas, x_start: int, profile: list[float], z_center: int, half_width: int,
                    style: RoadStyle, ground_y: int = 63, shoulder: int = 1, embank: bool = True,
                    deck: bool = False, tunnel: bool = False) -> list[float]:
    """沿 +X 画一段直路。profile[i] 是 x_start+i 处的路面高度（未量化）。

    half_width：行车道半宽（格）；两侧再各加 shoulder 格路肩。返回量化后的高度。
    embank：路面高于地面时用土石填方、低于两侧地形时挖方，两侧都按 1:1 放坡；
    deck：改成桥面（只铺 2 层，下面留空，桥墩另画）；tunnel：只清出 8 格净空，不挖两侧（洞身另画）。
    """
    q = [quantize(h, style.slabs) for h in profile]
    hw = half_width + shoulder
    for i, top in enumerate(q):
        x = x_start + i
        for dz in range(-hw, hw + 1):
            z = z_center + dz
            on_shoulder = abs(dz) > half_width
            full, slab = (style.shoulder, style.shoulder_slab) if on_shoulder else (style.full, style.slab)
            # 标线
            if not on_shoulder:
                if style.edge_lines and abs(dz) == half_width:
                    full, slab = style.white, style.white_slab
                elif dz == 0 and style.center == "white_dash" and (x // 6) % 2 == 0:
                    full, slab = style.white, style.white_slab
                elif dz == 0 and style.center == "yellow_solid":
                    full, slab = style.yellow, style.yellow_slab
            n = math.floor(top)
            down = n - 3 if deck else c.y_lo
            put_surface(c, x, z, top, full, slab, style.fill if not deck else "minecraft:smooth_stone", down,
                        clear=n + 8 if tunnel else None)
        # 两侧放坡（高于地面才需要）；低于地面时两侧挖到路面高度
        if embank and not deck and not tunnel:
            surf = math.floor(top)
            for side in (-1, 1):
                for k in range(1, 48):
                    z = z_center + side * (hw + k)
                    cur = _top_solid(c, x, z)
                    fill_top = surf - k - 1      # 填方坡面（1:1 往下）
                    cut_top = surf + k - 1       # 挖方坡面（1:1 往上）
                    if cur < fill_top and fill_top >= ground_y:
                        ground_column(c, x, z, fill_top)
                    elif cur > cut_top:
                        c.fill(x, cut_top + 1, z, x, cur, z, "minecraft:air")
                        ground_column(c, x, z, cut_top)
                    elif fill_top < ground_y and cur <= cut_top:
                        break
    return q


def _top_solid(c: Canvas, x: int, z: int) -> int:
    lx, lz = x - c.x0, z - c.z0
    if not (0 <= lx < c.w and 0 <= lz < c.d):
        return 10 ** 6
    col = c.vol[:, lz, lx]
    nz = col.nonzero()[0]
    return int(nz[-1]) + c.y_lo if nz.size else c.y_lo - 1


def ramp_profile(base: float, rise: float, grade: float, approach: int = 30, plateau: int = 30, after: int = 30) -> list[float]:
    """平 → 上坡 → 平台 → 下坡 → 平。坡段两端各用 8 格做缓和（竖曲线），避免折角。"""
    run = int(round(rise / (grade * (1 - 0.08))))  # 中段坡度恰好等于 grade
    xs = []
    for i in range(approach):
        xs.append(base)
    for i in range(run):
        xs.append(base + rise * _ease(i / run))
    for i in range(plateau):
        xs.append(base + rise)
    for i in range(run):
        xs.append(base + rise * (1 - _ease(i / run)))
    for i in range(after):
        xs.append(base)
    return xs


def _ease(t: float) -> float:
    """坡度恒定、两端 8% 长度上做抛物线过渡。"""
    a = 0.08
    if t < a:
        return (t * t / (2 * a)) / (1 - a)
    if t > 1 - a:
        u = 1 - t
        return 1 - (u * u / (2 * a)) / (1 - a)
    return (t - a / 2) / (1 - a)
