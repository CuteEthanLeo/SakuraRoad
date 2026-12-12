"""原创建筑模板：和风民居、神社鸟居、五重塔、便利店、加油站、灯塔、节日中心设施等。

每个模板返回 Shape：局部坐标 (dx, dy, dz) → 方块，正面朝南（+Z），原点在占地中心、地面上一格（dy=0 是地面上第一格）。
放置时按 rot（0..3，每档顺时针 90°）旋转，方块的 facing/axis 一起转。
"""
from __future__ import annotations

import json
import math

import numpy as np

from .noise import hash01

FACINGS = ["south", "west", "north", "east"]


def rot_state(state: str, r: int) -> str:
    if r % 4 == 0 or "[" not in state:
        return state
    name, props = state[:-1].split("[", 1)
    out = []
    for kv in props.split(","):
        k, v = kv.split("=", 1)
        if k == "facing" and v in FACINGS:
            v = FACINGS[(FACINGS.index(v) + r) % 4]
        elif k == "axis" and v in ("x", "z") and r % 2 == 1:
            v = "z" if v == "x" else "x"
        elif k == "rotation":
            v = str((int(v) + 4 * r) % 16)
        elif k in ("north", "south", "east", "west"):
            pass
        out.append(f"{k}={v}")
    return f"{name}[{','.join(out)}]"


def rot_xz(dx: int, dz: int, r: int) -> tuple[int, int]:
    for _ in range(r % 4):
        dx, dz = -dz, dx
    return dx, dz


class Shape:
    def __init__(self):
        self.b: dict[tuple[int, int, int], str] = {}
        self.signs: list[tuple[int, int, int, list[str], str]] = []   # (dx,dy,dz,lines,color)

    def set(self, x, y, z, s):
        self.b[(int(x), int(y), int(z))] = s

    def fill(self, x1, y1, z1, x2, y2, z2, s, hollow=False):
        for x in range(min(x1, x2), max(x1, x2) + 1):
            for y in range(min(y1, y2), max(y1, y2) + 1):
                for z in range(min(z1, z2), max(z1, z2) + 1):
                    if hollow and min(x1, x2) < x < max(x1, x2) and min(z1, z2) < z < max(z1, z2):
                        continue
                    self.b[(x, y, z)] = s

    def clear(self, x1, y1, z1, x2, y2, z2):
        self.fill(x1, y1, z1, x2, y2, z2, "minecraft:air")

    def sign(self, x, y, z, lines, facing="south", color="black", glow=False, wood="spruce"):
        self.set(x, y, z, f"minecraft:{wood}_wall_sign[facing={facing},waterlogged=false]")
        self.signs.append((x, y, z, lines, color, glow))

    def bbox(self):
        xs = [k[0] for k in self.b]
        zs = [k[2] for k in self.b]
        return min(xs), min(zs), max(xs), max(zs)

    def compiled(self, r: int):
        """(off[n,3], states[n], signs) 旋转后。"""
        keys = list(self.b.keys())
        off = np.array([(*rot_xz(x, z, r)[:1], y, rot_xz(x, z, r)[1]) for x, y, z in keys], dtype=np.int64).reshape(-1, 3)
        st = [rot_state(self.b[k], r) for k in keys]
        signs = []
        for x, y, z, lines, color, glow in self.signs:
            rx, rz = rot_xz(x, z, r)
            signs.append((rx, y, rz, lines, color, glow))
        return off, st, signs


def sign_nbt(lines, color="black", glow=False):
    from nbtlib import Byte, Compound, List, String
    msgs = (list(lines) + ["", "", "", ""])[:4]
    side = lambda: Compound({"messages": List[String]([String(json.dumps(m, ensure_ascii=False)) for m in msgs]),  # noqa: E731
                             "color": String(color), "has_glowing_text": Byte(1 if glow else 0)})
    return Compound({"id": String("minecraft:sign"), "front_text": side(), "back_text": side(), "is_waxed": Byte(1)})


# ---------------- 常用件 ----------------
def stairs(mat, facing, half="bottom", shape="straight"):
    return f"minecraft:{mat}_stairs[facing={facing},half={half},shape={shape},waterlogged=false]"


def slab(mat, t="bottom"):
    return f"minecraft:{mat}_slab[type={t},waterlogged=false]"


def door(s: Shape, x, y, z, wood="spruce", facing="south"):
    s.set(x, y, z, f"minecraft:{wood}_door[facing={facing},half=lower,hinge=left,open=false,powered=false]")
    s.set(x, y + 1, z, f"minecraft:{wood}_door[facing={facing},half=upper,hinge=left,open=false,powered=false]")


def gable_roof(s: Shape, x0, x1, z0, z1, y, mat="deepslate_tile", overhang=1, ridge_axis="x"):
    """双坡屋顶：ridge_axis='x' 时屋脊沿 X，坡面朝南北。"""
    if ridge_axis == "x":
        za, zb = z0 - overhang, z1 + overhang
        xa, xb = x0 - overhang, x1 + overhang
        k = 0
        while za + k <= zb - k:
            yy = y + k
            for x in range(xa, xb + 1):
                if za + k == zb - k:
                    s.set(x, yy, za + k, slab(mat))
                else:
                    s.set(x, yy, za + k, stairs(mat, "south"))
                    s.set(x, yy, zb - k, stairs(mat, "north"))
            # 山墙
            if za + k + 1 <= zb - k - 1:
                for z in range(za + k + 1, zb - k):
                    s.set(x0, yy, z, "minecraft:white_terracotta")
                    s.set(x1, yy, z, "minecraft:white_terracotta")
            k += 1
    else:
        za, zb = z0 - overhang, z1 + overhang
        xa, xb = x0 - overhang, x1 + overhang
        k = 0
        while xa + k <= xb - k:
            yy = y + k
            for z in range(za, zb + 1):
                if xa + k == xb - k:
                    s.set(xa + k, yy, z, slab(mat))
                else:
                    s.set(xa + k, yy, z, stairs(mat, "east"))
                    s.set(xb - k, yy, z, stairs(mat, "west"))
            if xa + k + 1 <= xb - k - 1:
                for x in range(xa + k + 1, xb - k):
                    s.set(x, yy, z0, "minecraft:white_terracotta")
                    s.set(x, yy, z1, "minecraft:white_terracotta")
            k += 1


def hip_roof(s: Shape, x0, x1, z0, z1, y, mat="deepslate_tile", overhang=1):
    """四坡屋顶（用于塔和寺庙）。"""
    xa, xb, za, zb = x0 - overhang, x1 + overhang, z0 - overhang, z1 + overhang
    k = 0
    while xa + k <= xb - k and za + k <= zb - k:
        yy = y + k
        for x in range(xa + k, xb - k + 1):
            s.set(x, yy, za + k, stairs(mat, "south"))
            s.set(x, yy, zb - k, stairs(mat, "north"))
        for z in range(za + k + 1, zb - k):
            s.set(xa + k, yy, z, stairs(mat, "east"))
            s.set(xb - k, yy, z, stairs(mat, "west"))
        if xa + k + 1 > xb - k - 1 or za + k + 1 > zb - k - 1:
            for x in range(xa + k, xb - k + 1):
                for z in range(za + k, zb - k + 1):
                    s.set(x, yy, z, slab(mat))
            break
        k += 1


# ---------------- 和风民居 ----------------
def house(w: int, d: int, floors: int, var: int) -> Shape:
    s = Shape()
    rnd = lambda *k: hash01(var, *k)  # noqa: E731
    hx, hz = w // 2, d // 2
    x0, x1, z0, z1 = -hx, -hx + w - 1, -hz, -hz + d - 1
    wall = ["minecraft:white_terracotta", "minecraft:calcite", "minecraft:smooth_sandstone", "minecraft:white_concrete"][var % 4]
    wood = ["spruce", "dark_oak", "spruce", "mangrove"][(var // 4) % 4]
    roof = ["deepslate_tile", "deepslate_tile", "blackstone", "deepslate_brick"][(var // 2) % 4]
    fh = 4
    s.fill(x0, -1, z0, x1, -1, z1, f"minecraft:{wood}_planks")
    for f in range(floors):
        y0 = f * fh
        s.fill(x0, y0, z0, x1, y0 + fh - 1, z1, wall, hollow=True)
        s.fill(x0 + 1, y0, z0 + 1, x1 - 1, y0 + fh - 1, z1 - 1, "minecraft:air")
        for x, z in ((x0, z0), (x1, z0), (x0, z1), (x1, z1)):
            s.fill(x, y0, z, x, y0 + fh - 1, z, f"minecraft:{wood}_log[axis=y]")
        s.fill(x0, y0 + fh - 1, z0, x1, y0 + fh - 1, z0, f"minecraft:{wood}_log[axis=x]")
        s.fill(x0, y0 + fh - 1, z1, x1, y0 + fh - 1, z1, f"minecraft:{wood}_log[axis=x]")
        s.fill(x0, y0 + fh - 1, z0, x0, y0 + fh - 1, z1, f"minecraft:{wood}_log[axis=z]")
        s.fill(x1, y0 + fh - 1, z0, x1, y0 + fh - 1, z1, f"minecraft:{wood}_log[axis=z]")
        if f > 0:
            s.fill(x0 + 1, y0 - 1, z0 + 1, x1 - 1, y0 - 1, z1 - 1, f"minecraft:{wood}_planks")
        # 窗（障子：白色玻璃板）
        for x in range(x0 + 2, x1 - 1, 3):
            for z in (z0, z1):
                s.set(x, y0 + 1, z, "minecraft:white_stained_glass_pane")
                s.set(x, y0 + 2, z, "minecraft:white_stained_glass_pane")
        for z in range(z0 + 2, z1 - 1, 3):
            for x in (x0, x1):
                s.set(x, y0 + 1, z, "minecraft:white_stained_glass_pane")
        # 室内暖光
        s.set(0, y0 + fh - 2, 0, "minecraft:lantern[hanging=true,waterlogged=false]")
        s.set(0, y0 + fh - 1, 0, f"minecraft:{wood}_planks")
    door(s, 0, 0, z1, wood, "south")
    # 缘侧（木板走廊）+ 小檐
    s.fill(x0, -1, z1 + 1, x1, -1, z1 + 1, slab(wood, "top"))
    s.fill(x0 - 1, fh - 1, z1 + 1, x1 + 1, fh - 1, z1 + 1, stairs(roof, "south"))
    top = floors * fh
    gable_roof(s, x0, x1, z0, z1, top, roof, 1, "x" if w >= d else "z")
    return s


def shrine(var: int) -> Shape:
    """小神社：参道、鸟居、拝殿、石灯笼。正面朝南，鸟居在南端。"""
    s = Shape()
    # 拝殿
    s.fill(-4, -1, -8, 4, -1, -2, "minecraft:stone_bricks")
    s.fill(-3, 0, -7, 3, 3, -3, "minecraft:dark_oak_planks", hollow=True)
    s.fill(-2, 0, -6, 2, 3, -4, "minecraft:air")
    for x, z in ((-3, -7), (3, -7), (-3, -3), (3, -3)):
        s.fill(x, 0, z, x, 3, z, "minecraft:stripped_dark_oak_log[axis=y]")
    s.clear(-1, 0, -3, 1, 2, -3)
    s.set(0, 3, -3, "minecraft:gold_block")
    s.set(0, 2, -4, "minecraft:lantern[hanging=true,waterlogged=false]")
    gable_roof(s, -3, 3, -7, -3, 4, "dark_prismarine", 2, "x")
    # 参道
    s.fill(-1, -1, -1, 1, -1, 9, "minecraft:gravel")
    s.fill(0, -1, -1, 0, -1, 9, "minecraft:polished_andesite")
    # 石灯笼
    for x in (-3, 3):
        for z in (1, 6):
            s.set(x, 0, z, "minecraft:stone_brick_wall")
            s.set(x, 1, z, "minecraft:stone_brick_wall")
            s.set(x, 2, z, "minecraft:lantern[hanging=false,waterlogged=false]")
            s.set(x, 3, z, slab("stone_brick"))
    for k, v in torii(5, 6).b.items():
        s.b[(k[0], k[1], k[2] + 9)] = v
    return s


def torii(half_w: int = 4, h: int = 6, color: str = "red_concrete", top: str = "black_concrete") -> Shape:
    s = Shape()
    for x in (-half_w + 1, half_w - 1):
        s.fill(x, 0, 0, x, h - 1, 0, f"minecraft:{color}")
    s.fill(-half_w + 1, h - 2, 0, half_w - 1, h - 2, 0, f"minecraft:{color}")     # 贯
    s.fill(-half_w, h, 0, half_w, h, 0, f"minecraft:{top}")                       # 笠木
    s.fill(-half_w - 1, h, 0, -half_w - 1, h, 0, slab("blackstone", "top"))
    s.fill(half_w + 1, h, 0, half_w + 1, h, 0, slab("blackstone", "top"))
    s.fill(-half_w + 1, h - 1, 0, half_w - 1, h - 1, 0, f"minecraft:{color}")     # 岛木
    s.set(0, h - 3, 0, f"minecraft:{color}")
    return s


def pagoda(levels: int = 5) -> Shape:
    s = Shape()
    y = 0
    half = 4
    s.fill(-half - 1, -1, -half - 1, half + 1, -1, half + 1, "minecraft:stone_bricks")
    for lv in range(levels):
        hh = 4 if lv == 0 else 3
        s.fill(-half, y, -half, half, y + hh - 1, half, "minecraft:red_terracotta", hollow=True)
        s.fill(-half + 1, y, -half + 1, half - 1, y + hh - 1, half - 1, "minecraft:air")
        for x, z in ((-half, -half), (half, -half), (-half, half), (half, half)):
            s.fill(x, y, z, x, y + hh - 1, z, "minecraft:stripped_spruce_log[axis=y]")
        for d in (-half, half):
            s.set(0, y + 1, d, "minecraft:white_stained_glass_pane")
            s.set(d, y + 1, 0, "minecraft:white_stained_glass_pane")
        s.set(0, y + hh - 1, 0, "minecraft:glowstone")
        hip_roof(s, -half, half, -half, half, y + hh, "deepslate_tile", 2)
        # 把屋顶中间压平到下一层
        y += hh + 1
        half = max(2, half - (1 if lv % 2 == 0 else 0))
        s.fill(-half, y - 1, -half, half, y - 1, half, "minecraft:spruce_planks")
    s.fill(0, y, 0, 0, y + 6, 0, "minecraft:chain[axis=y,waterlogged=false]")   # 相轮
    for k in range(1, 6, 2):
        s.set(0, y + k, 0, "minecraft:gold_block")
    return s


def konbini(var: int) -> Shape:
    s = Shape()
    w, d = 12, 9
    x0, x1, z0, z1 = -6, 5, -4, 4
    s.fill(x0, -1, z0, x1, -1, z1 + 4, "minecraft:smooth_stone")
    s.fill(x0, 0, z0, x1, 4, z1, "minecraft:white_concrete", hollow=True)
    s.fill(x0 + 1, 0, z0 + 1, x1 - 1, 3, z1 - 1, "minecraft:air")
    s.fill(x0 + 1, 0, z1, x1 - 1, 2, z1, "minecraft:glass_pane")
    s.clear(-1, 0, z1, 0, 1, z1)
    stripe = [("lime_concrete", "light_blue_concrete"), ("orange_concrete", "red_concrete"), ("light_blue_concrete", "blue_concrete")][var % 3]
    s.fill(x0, 3, z1, x1, 3, z1, f"minecraft:{stripe[0]}")
    s.fill(x0, 4, z1, x1, 4, z1, f"minecraft:{stripe[1]}")
    s.fill(x0, 5, z0, x1, 5, z1, "minecraft:smooth_stone_slab[type=bottom,waterlogged=false]")
    for x in range(x0 + 2, x1 - 1, 3):
        s.set(x, 3, z0 + 3, "minecraft:sea_lantern")
    for x in (x0 + 2, x0 + 4, x1 - 3, x1 - 1):
        s.fill(x, 0, z0 + 2, x, 1, z0 + 2, "minecraft:white_concrete")
        s.fill(x, 0, z0 + 4, x, 1, z0 + 4, "minecraft:smooth_quartz")
    s.sign(x1 - 1, 2, z1 + 1, ["", "24 时间营业", "樱途商店", ""], facing="south", color="white", glow=True)
    # 停车位
    for x in range(x0, x1 + 1, 3):
        s.set(x, -1, z1 + 3, "minecraft:white_concrete")
        s.set(x, -1, z1 + 4, "minecraft:white_concrete")
    return s


def gas_station(var: int) -> Shape:
    s = Shape()
    s.fill(-9, -1, -6, 9, -1, 8, "minecraft:smooth_stone")
    # 雨棚
    for x in (-6, 6):
        for z in (-1, 5):
            s.fill(x, 0, z, x, 5, z, "minecraft:white_concrete")
    s.fill(-8, 6, -2, 8, 6, 6, "minecraft:white_concrete")
    col = ["red_concrete", "green_concrete", "orange_concrete"][var % 3]
    s.fill(-8, 7, -2, 8, 7, 6, f"minecraft:{col}", hollow=True)
    s.fill(-7, 7, -1, 7, 7, 5, "minecraft:white_concrete")
    for x in range(-6, 7, 4):
        s.set(x, 5, 2, "minecraft:sea_lantern")
    for x in (-3, 3):
        s.fill(x, 0, 2, x, 1, 2, "minecraft:light_gray_concrete")
        s.set(x, 2, 2, f"minecraft:{col}")
    # 小屋
    s.fill(-5, 0, -6, 5, 3, -3, "minecraft:white_concrete", hollow=True)
    s.fill(-4, 0, -5, 4, 2, -4, "minecraft:air")
    s.fill(-4, 0, -3, 4, 2, -3, "minecraft:glass_pane")
    s.fill(-5, 4, -6, 5, 4, -3, f"minecraft:{col}")
    # 立柱招牌
    s.fill(9, 0, 8, 9, 8, 8, "minecraft:light_gray_concrete")
    s.fill(8, 9, 8, 10, 11, 8, f"minecraft:{col}")
    s.sign(9, 10, 9, ["樱途石油", "", "", ""], facing="south", color="white", glow=True)
    return s


def lighthouse() -> Shape:
    s = Shape()
    for y in range(0, 22):
        r = 3.2 - y * 0.06
        ir = math.ceil(r)
        for x in range(-ir, ir + 1):
            for z in range(-ir, ir + 1):
                dd = x * x + z * z
                if dd <= r * r and dd > (r - 1.2) ** 2:
                    s.set(x, y, z, "minecraft:white_concrete" if (y // 5) % 2 == 0 else "minecraft:red_concrete")
    s.fill(-2, 22, -2, 2, 22, 2, "minecraft:white_concrete")
    s.fill(-1, 23, -1, 1, 24, 1, "minecraft:glass")
    s.set(0, 23, 0, "minecraft:sea_lantern")
    s.set(0, 24, 0, "minecraft:sea_lantern")
    s.fill(-1, 25, -1, 1, 25, 1, "minecraft:red_concrete")
    s.fill(-2, 23, -2, 2, 23, 2, "minecraft:iron_bars", hollow=True)
    door(s, 0, 0, 3, "spruce", "south")
    return s


def stone_lantern() -> Shape:
    s = Shape()
    s.set(0, 0, 0, "minecraft:stone_brick_wall")
    s.set(0, 1, 0, "minecraft:stone_brick_wall")
    s.set(0, 2, 0, "minecraft:lantern[hanging=false,waterlogged=false]")
    s.set(0, 3, 0, slab("stone_brick"))
    return s


def speed_camera() -> Shape:
    """测速点龙门：两根立柱 + 横梁 + 「摄像头」。原点在路中心，横梁沿 X 跨路。"""
    s = Shape()
    return s


def gantry(half: int, h: int = 8, text: list[str] | None = None, color: str = "lime_concrete") -> Shape:
    """跨路龙门架（起点/测速/终点），沿 X 跨越 [-half, half]。"""
    s = Shape()
    for x in (-half, half):
        s.fill(x, 0, 0, x, h, 0, "minecraft:light_gray_concrete")
    s.fill(-half, h + 1, 0, half, h + 2, 0, "minecraft:white_concrete")
    s.fill(-half + 2, h + 1, 1, half - 2, h + 2, 1, f"minecraft:{color}")
    s.fill(-half + 2, h + 1, -1, half - 2, h + 2, -1, f"minecraft:{color}")
    for x in range(-half + 2, half - 1, 3):
        s.set(x, h, 0, "minecraft:sea_lantern")
    if text:
        s.sign(0, h + 1, 2, text, facing="south", color="white", glow=True)
        s.sign(0, h + 1, -2, text, facing="north", color="white", glow=True)
    return s


def tent(w: int, d: int, color: str) -> Shape:
    """节日摊位：四根柱 + 彩色布顶 + 灯笼。"""
    s = Shape()
    hx, hz = w // 2, d // 2
    for x in (-hx, hx):
        for z in (-hz, hz):
            s.fill(x, 0, z, x, 2, z, "minecraft:spruce_fence")
    s.fill(-hx, 3, -hz, hx, 3, hz, f"minecraft:{color}_wool")
    s.fill(-hx + 1, 4, -hz + 1, hx - 1, 4, hz - 1, f"minecraft:{color}_carpet")
    s.fill(-hx + 1, 0, hz, hx - 1, 0, hz, "minecraft:spruce_planks")
    s.set(0, 2, hz, "minecraft:lantern[hanging=true,waterlogged=false]")
    return s


def big_torii_gate(text: list[str]) -> Shape:
    """节日中心大门：大鸟居 + 牌匾。"""
    s = torii(9, 14)
    s.fill(-2, 9, 0, 2, 11, 0, "minecraft:black_concrete")
    s.sign(0, 10, 1, text, facing="south", color="yellow", glow=True, wood="dark_oak")
    s.sign(0, 10, -1, text, facing="north", color="yellow", glow=True, wood="dark_oak")
    return s


def grandstand(length: int, rows: int = 7) -> Shape:
    """看台：沿 X，座位朝南（-Z 在后）。"""
    s = Shape()
    hl = length // 2
    for r in range(rows):
        z = -r
        y = r
        s.fill(-hl, 0, z, hl, y - 1, z, "minecraft:light_gray_concrete") if y > 0 else None
        s.fill(-hl, y, z, hl, y, z, stairs("stone_brick", "north") if r % 2 == 0 else stairs("polished_andesite", "north"))
    s.fill(-hl, 0, -rows, hl, rows + 4, -rows, "minecraft:white_concrete")
    for x in range(-hl, hl + 1, 8):
        s.fill(x, rows + 1, 1, x, rows + 4, 1, "minecraft:white_concrete")
    s.fill(-hl - 1, rows + 5, -rows, hl + 1, rows + 5, 1, "minecraft:white_stained_glass")
    s.fill(-hl - 1, rows + 5, 2, hl + 1, rows + 5, 2, "minecraft:pink_concrete")
    for x in range(-hl + 2, hl, 6):
        s.set(x, rows + 4, 0, "minecraft:sea_lantern")
    return s


def pavilion(w: int, d: int, text: list[str], color: str = "pink_concrete") -> Shape:
    """现代展馆（车库 / 展厅）：白色框架 + 大玻璃 + 平屋顶 + 招牌。"""
    s = Shape()
    hx, hz = w // 2, d // 2
    s.fill(-hx, -1, -hz, hx, -1, hz, "minecraft:polished_diorite")
    s.fill(-hx, 0, -hz, hx, 6, hz, "minecraft:white_concrete", hollow=True)
    s.fill(-hx + 1, 0, -hz + 1, hx - 1, 5, hz - 1, "minecraft:air")
    for x in range(-hx + 1, hx):
        for y in range(0, 6):
            if x % 4:
                s.set(x, y, hz, "minecraft:light_blue_stained_glass_pane")
                s.set(x, y, -hz, "minecraft:white_stained_glass_pane")
    s.clear(-3, 0, hz, 3, 4, hz)
    s.fill(-hx - 1, 7, -hz - 1, hx + 1, 7, hz + 2, "minecraft:white_concrete")
    s.fill(-hx - 1, 8, hz + 2, hx + 1, 8, hz + 2, f"minecraft:{color}")
    for x in range(-hx + 2, hx - 1, 4):
        for z in range(-hz + 2, hz - 1, 4):
            s.set(x, 6, z, "minecraft:sea_lantern")
    s.fill(-hx + 1, -1, -hz + 1, hx - 1, -1, hz - 1, "minecraft:polished_andesite")
    s.sign(0, 5, hz + 1, text, facing="south", color="white", glow=True, wood="birch")
    return s


def turntable(r: int = 4) -> Shape:
    s = Shape()
    for x in range(-r - 1, r + 2):
        for z in range(-r - 1, r + 2):
            d = x * x + z * z
            if d <= (r + 0.5) ** 2:
                s.set(x, -1, z, "minecraft:polished_diorite" if d < (r - 0.5) ** 2 else "minecraft:pink_concrete")
            elif d <= (r + 1.5) ** 2:
                s.set(x, -1, z, "minecraft:smooth_stone")
    s.set(0, -1, 0, "minecraft:sea_lantern")
    return s


def stage() -> Shape:
    s = Shape()
    s.fill(-10, 0, -6, 10, 1, 4, "minecraft:dark_oak_planks")
    s.fill(-10, 2, -6, 10, 12, -6, "minecraft:black_concrete")
    s.fill(-10, 2, -6, -10, 12, 4, "minecraft:red_concrete")
    s.fill(10, 2, -6, 10, 12, 4, "minecraft:red_concrete")
    s.fill(-11, 13, -7, 11, 13, 5, "minecraft:red_concrete")
    s.fill(-9, 12, 4, 9, 12, 4, "minecraft:pink_concrete")
    for x in range(-8, 9, 4):
        s.set(x, 11, 3, "minecraft:lantern[hanging=true,waterlogged=false]")
        s.set(x, 12, 3, "minecraft:red_concrete")
    # 樱花屏风：粉色玻璃点缀
    for x in range(-9, 10):
        for y in range(3, 12):
            if hash01(x, y, 99) < 0.25:
                s.set(x, y, -5, "minecraft:pink_stained_glass")
    return s


def pit_garages(n: int) -> Shape:
    s = Shape()
    w = n * 6
    s.fill(0, 0, -8, w, 5, 0, "minecraft:white_concrete", hollow=True)
    s.fill(1, 0, -7, w - 1, 4, -1, "minecraft:air")
    for k in range(n):
        x = k * 6
        s.fill(x, 0, -8, x, 4, 0, "minecraft:light_gray_concrete")
        s.clear(x + 1, 0, 0, x + 5, 3, 0)
        s.set(x + 3, 4, 0, ["minecraft:red_concrete", "minecraft:pink_concrete", "minecraft:light_blue_concrete"][k % 3])
        s.set(x + 3, 4, -4, "minecraft:sea_lantern")
    s.fill(-1, 6, -9, w + 1, 6, 1, "minecraft:smooth_stone_slab[type=bottom,waterlogged=false]")
    return s


def rest_house() -> Shape:
    """服务区（PA）休息楼：木结构 + 大屋檐 + 自动售货机。"""
    s = house(15, 9, 1, 7)
    for x in (-8, -7):
        s.fill(x, 0, 6, x, 1, 6, "minecraft:light_blue_concrete" if x == -8 else "minecraft:red_concrete")
    s.sign(0, 3, 6, ["", "樱途 PA", "休息站", ""], facing="south", color="black")
    return s


def fifth_station() -> Shape:
    s = house(19, 9, 2, 5)
    s.sign(0, 5, 6, ["富士山", "五合目", "", ""], facing="south", color="black")
    return s


def observation_tower() -> Shape:
    """江之岛式海边观景塔。"""
    s = Shape()
    for y in range(0, 26):
        for x, z in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
            s.set(x, y, z, "minecraft:white_concrete")
        if y % 6 == 5:
            s.fill(-2, y, -2, 2, y, 2, "minecraft:white_concrete", hollow=True)
    s.fill(-4, 26, -4, 4, 26, 4, "minecraft:white_concrete")
    s.fill(-4, 27, -4, 4, 29, 4, "minecraft:light_blue_stained_glass", hollow=True)
    s.fill(-4, 30, -4, 4, 30, 4, "minecraft:white_concrete")
    s.fill(0, 31, 0, 0, 34, 0, "minecraft:white_concrete")
    s.set(0, 35, 0, "minecraft:sea_lantern")
    return s


def fountain(r: int = 6) -> Shape:
    s = Shape()
    for x in range(-r - 1, r + 2):
        for z in range(-r - 1, r + 2):
            d = math.hypot(x, z)
            if d <= r - 0.5:
                s.set(x, -1, z, "minecraft:water[level=0]")
                s.set(x, -2, z, "minecraft:prismarine_bricks")
            elif d <= r + 0.7:
                s.set(x, -1, z, "minecraft:stone_bricks")
                s.set(x, 0, z, "minecraft:stone_brick_slab[type=bottom,waterlogged=false]")
    s.fill(0, -1, 0, 0, 2, 0, "minecraft:polished_diorite")
    s.set(0, 3, 0, "minecraft:sea_lantern")
    for x, z in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        s.set(x, 0, z, "minecraft:water[level=0]")
    return s


def lantern_string(length: int, h: int = 6) -> Shape:
    """节日灯笼串：两端立柱，中间铁链挂灯笼（沿 X）。"""
    s = Shape()
    hl = length // 2
    for x in (-hl, hl):
        s.fill(x, 0, 0, x, h, 0, "minecraft:dark_oak_fence")
        s.set(x, h + 1, 0, "minecraft:red_concrete")
    for x in range(-hl + 1, hl):
        s.set(x, h, 0, "minecraft:chain[axis=x,waterlogged=false]")
        if x % 3 == 0:
            s.set(x, h - 1, 0, "minecraft:lantern[hanging=true,waterlogged=false]")
    return s


def flower_bed(w: int, d: int, var: int) -> Shape:
    s = Shape()
    flowers = ["minecraft:pink_tulip", "minecraft:white_tulip", "minecraft:red_tulip", "minecraft:allium",
               "minecraft:azure_bluet", "minecraft:oxeye_daisy", "minecraft:lily_of_the_valley"]
    hx, hz = w // 2, d // 2
    for x in range(-hx, hx + 1):
        for z in range(-hz, hz + 1):
            edge = abs(x) == hx or abs(z) == hz
            s.set(x, -1, z, "minecraft:mud_bricks" if edge else "minecraft:grass_block[snowy=false]")
            if not edge:
                s.set(x, 0, z, flowers[int(hash01(var, x, z) * len(flowers))])
    return s
