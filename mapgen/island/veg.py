"""树木与地被：预生成的树模板（偏移 + 方块），按全局确定性散点种进各 region。"""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from .noise import hash01

LEAF = lambda n: f"minecraft:{n}_leaves[distance=1,persistent=true,waterlogged=false]"  # noqa: E731
LOG = lambda n, a="y": f"minecraft:{n}_log[axis={a}]"  # noqa: E731


class Template:
    def __init__(self):
        self.off: list[tuple[int, int, int]] = []
        self.st: list[str] = []
        self.air: list[bool] = []

    def add(self, dx, dy, dz, state, only_air=True):
        self.off.append((dx, dy, dz))
        self.st.append(state)
        self.air.append(only_air)

    def done(self):
        self.off_a = np.array(self.off, dtype=np.int64).reshape(-1, 3)
        self.air_a = np.array(self.air, dtype=bool)
        return self


def _blob(t: Template, cx, cy, cz, rx, ry, rz, state, rnd, hollow=0.0):
    for dy in range(-math.ceil(ry), math.ceil(ry) + 1):
        for dz in range(-math.ceil(rz), math.ceil(rz) + 1):
            for dx in range(-math.ceil(rx), math.ceil(rx) + 1):
                d = (dx / rx) ** 2 + (dy / ry) ** 2 + (dz / rz) ** 2
                if d <= 1.0 and not (d > 0.75 and rnd(dx, dy, dz) < 0.45):
                    t.add(cx + dx, cy + dy, cz + dz, state)


@lru_cache(maxsize=None)
def tree(kind: str, var: int) -> Template:
    r = lambda *k: hash01(var, hash(kind) & 0xFFFF, *k)  # noqa: E731
    t = Template()
    if kind == "sugi":           # 日本柳杉：高、细、锥形
        h = 10 + int(r(1) * 7)
        for y in range(h):
            t.add(0, y, 0, LOG("spruce"), only_air=False)
        top = h + 1
        for y in range(int(h * 0.35), top + 1):
            rad = max(0.6, (top - y) * 0.32 + 0.4)
            rad = min(rad, 3.2)
            ir = math.ceil(rad)
            for dz in range(-ir, ir + 1):
                for dx in range(-ir, ir + 1):
                    if dx * dx + dz * dz <= rad * rad and not (dx == 0 and dz == 0 and y < h):
                        if (y + var) % 3 == 0 and dx * dx + dz * dz > (rad - 1) ** 2 and r(dx, y, dz) < 0.5:
                            continue
                        t.add(dx, y, dz, LEAF("spruce"))
        t.add(0, top + 1, 0, LEAF("spruce"))
    elif kind == "small_spruce":  # 高山矮云杉
        h = 4 + int(r(1) * 3)
        for y in range(h):
            t.add(0, y, 0, LOG("spruce"), only_air=False)
        for y in range(1, h + 2):
            rad = max(0.5, (h + 1 - y) * 0.45)
            ir = math.ceil(rad)
            for dz in range(-ir, ir + 1):
                for dx in range(-ir, ir + 1):
                    if dx * dx + dz * dz <= rad * rad and (dx or dz or y >= h):
                        t.add(dx, y, dz, LEAF("spruce"))
    elif kind in ("oak", "birch", "dark_oak"):
        h = (4 if kind != "birch" else 6) + int(r(1) * 3)
        wood = kind
        for y in range(h):
            t.add(0, y, 0, LOG(wood), only_air=False)
        rx = 2.6 + r(2) * 1.2
        _blob(t, 0, h, 0, rx, 2.2 + r(3), rx * (0.85 + r(4) * 0.3), LEAF(wood), lambda *k: r(*k, 9))
        # 两根侧枝
        for i in range(2):
            a = r(10 + i) * 6.283
            bx, bz = round(math.cos(a) * 2), round(math.sin(a) * 2)
            t.add(bx // 2, h - 1, bz // 2, LOG(wood, "x" if abs(bx) > abs(bz) else "z"), only_air=False)
            _blob(t, bx, h - 1, bz, 1.8, 1.4, 1.8, LEAF(wood), lambda *k: r(*k, 20 + i))
    elif kind == "cherry":       # 樱花：矮干、宽伞形树冠
        h = 4 + int(r(1) * 2)
        for y in range(h):
            t.add(0, y, 0, LOG("cherry"), only_air=False)
        for i in range(3):
            a = r(30 + i) * 6.283 + i * 2.1
            bx, bz = round(math.cos(a) * 3), round(math.sin(a) * 3)
            for s in range(1, 3):
                t.add(round(bx * s / 3), h - 1 + s // 2, round(bz * s / 3), "minecraft:cherry_wood[axis=y]", only_air=False)
            _blob(t, bx, h + 1, bz, 2.8, 1.6, 2.8, LEAF("cherry"), lambda *k: r(*k, 40 + i))
        _blob(t, 0, h + 1, 0, 3.6, 2.0, 3.6, LEAF("cherry"), lambda *k: r(*k, 50))
    elif kind == "pine":         # 黑松：斜干、平顶云片
        h = 6 + int(r(1) * 4)
        lean = (1 if r(2) < 0.5 else -1, 1 if r(3) < 0.5 else -1)
        x = z = 0
        for y in range(h):
            if y in (h // 3, 2 * h // 3):
                x += lean[0] if r(4, y) < 0.6 else 0
                z += lean[1] if r(5, y) < 0.6 else 0
            t.add(x, y, z, LOG("spruce"), only_air=False)
        for i, (oy, rad) in enumerate(((h, 2.8), (h - 2, 2.2), (h + 1, 1.6))):
            ox, oz = x + round((r(60 + i) - 0.5) * 3), z + round((r(70 + i) - 0.5) * 3)
            _blob(t, ox, oy, oz, rad, 0.9, rad, LEAF("spruce"), lambda *k: r(*k, 80 + i))
    elif kind == "bush":
        _blob(t, 0, 0, 0, 1.3 + r(1), 1.0, 1.3 + r(2), LEAF("oak" if r(3) < 0.6 else "azalea"), lambda *k: r(*k, 5))
    elif kind == "azalea":
        _blob(t, 0, 0, 0, 1.2, 0.9, 1.2, "minecraft:flowering_azalea_leaves[distance=1,persistent=true,waterlogged=false]", lambda *k: r(*k, 6))
    return t.done()


def bamboo(height: int) -> Template:
    t = Template()
    for y in range(height):
        leaves = "large" if y >= height - 2 else ("small" if y == height - 3 else "none")
        t.add(0, y, 0, f"minecraft:bamboo[age=1,leaves={leaves},stage=0]", only_air=True)
    return t.done()


GROUND_COVER = {
    "meadow": [("minecraft:short_grass", 0.16), ("minecraft:tall_grass", 0.025), ("minecraft:oxeye_daisy", 0.004),
               ("minecraft:dandelion", 0.004), ("minecraft:azure_bluet", 0.004), ("minecraft:cornflower", 0.002)],
    "forest": [("minecraft:fern", 0.06), ("minecraft:short_grass", 0.05), ("minecraft:leaf_litter[facing=north,segment_amount=3]", 0.05),
               ("minecraft:bush", 0.01)],
    "taiga": [("minecraft:fern", 0.08), ("minecraft:large_fern", 0.01), ("minecraft:short_grass", 0.03)],
    "cherry": [("minecraft:pink_petals[facing=north,flower_amount=4]", 0.18), ("minecraft:pink_petals[facing=east,flower_amount=2]", 0.1),
               ("minecraft:short_grass", 0.06)],
    "coast": [("minecraft:short_grass", 0.05), ("minecraft:short_dry_grass", 0.03)],
    "alpine": [("minecraft:short_grass", 0.03)],
}
