#!/usr/bin/env python3
"""离线俯视图：按每列最高的非空气方块上色，再按高度做明暗（不用开游戏）。

  .venv/Scripts/python tools/render_map.py <世界目录> <输出.png> [--area X0 Z0 X1 Z1] [--scale 1]

颜色表复用自 E:/Projects/osm2mc/tools/arnis_eval/render_topdown.py。只用来快速看结构，观感以游戏内为准。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mapgen.anvil import bits_for, read_region, state_key, unpack  # noqa: E402

AIR = {"minecraft:air", "minecraft:cave_air", "minecraft:void_air", "minecraft:light", "minecraft:structure_void"}
COLORS = {  # 常见方块的近似颜色；其余按名字里的关键词猜
    "grass_block": (95, 140, 60), "dirt": (120, 85, 60), "stone": (125, 125, 125), "smooth_stone": (160, 160, 160),
    "andesite": (135, 135, 135), "polished_andesite": (140, 142, 140), "gravel": (130, 125, 120), "water": (50, 90, 180),
    "sand": (215, 205, 150), "bricks": (150, 80, 65), "stone_bricks": (120, 120, 120), "quartz_block": (235, 230, 225),
    "mushroom_stem": (205, 200, 190), "calcite": (225, 225, 220), "smooth_sandstone": (215, 205, 160), "rail": (110, 95, 80),
    "bedrock": (60, 60, 60), "glass": (185, 215, 225), "sea_lantern": (210, 230, 225), "smooth_stone_slab": (165, 165, 165),
    # 陶瓦、玄武岩等颜色和染料名对不上的
    "cyan_terracotta": (87, 91, 91), "brown_terracotta": (77, 51, 36), "white_terracotta": (210, 178, 161),
    "gray_terracotta": (58, 42, 36), "light_gray_terracotta": (135, 107, 98), "smooth_basalt": (72, 72, 78),
    "cracked_stone_bricks": (118, 117, 118), "cobblestone": (122, 122, 122), "diorite": (188, 188, 188),
    "iron_trapdoor": (200, 200, 200), "daylight_detector": (180, 165, 140), "quartz_slab": (235, 230, 225),
    "polished_blackstone_slab": (53, 49, 57), "cut_sandstone_slab": (215, 205, 160), "polished_diorite_slab": (190, 190, 190),
    # 北京 osm_style：琉璃瓦、汉白玉、青灰瓦、红墙
    "bamboo_mosaic": (215, 180, 70), "bamboo_mosaic_stairs": (215, 180, 70), "bamboo_mosaic_slab": (215, 180, 70),
    "smooth_quartz": (235, 230, 225), "smooth_quartz_slab": (235, 230, 225), "red_terracotta": (143, 61, 46),
    "polished_blackstone": (48, 44, 52), "coarse_dirt": (105, 75, 52), "snow_block": (240, 248, 250), "packed_ice": (140, 175, 230),
    "polished_deepslate": (72, 72, 74), "polished_deepslate_slab": (72, 72, 74), "ochre_froglight": (240, 220, 160),
    "deepslate_tiles": (55, 55, 58), "deepslate_tile_stairs": (55, 55, 58), "deepslate_tile_slab": (55, 55, 58),
}
DYES = {"white": (225, 225, 225), "light_gray": (160, 160, 155), "gray": (75, 80, 85), "black": (25, 25, 30),
        "brown": (110, 75, 50), "red": (150, 50, 45), "orange": (220, 120, 40), "yellow": (230, 200, 60),
        "lime": (110, 180, 50), "green": (85, 110, 45), "cyan": (40, 130, 140), "light_blue": (100, 160, 210),
        "blue": (50, 60, 160), "purple": (110, 50, 160), "magenta": (170, 70, 160), "pink": (215, 130, 160)}


def color_of(name: str) -> tuple[int, int, int]:
    base = name.split("[")[0].removeprefix("minecraft:")
    if base in COLORS:
        return COLORS[base]
    for dye in sorted(DYES, key=len, reverse=True):
        if base.startswith(dye + "_"):
            return DYES[dye]
    for key, rgb in (("leaves", (55, 100, 40)), ("log", (95, 75, 50)), ("glass", (185, 215, 225)), ("slab", (150, 150, 150)),
                     ("stairs", (140, 140, 140)), ("planks", (160, 130, 90)), ("terracotta", (150, 100, 80)),
                     ("concrete", (130, 130, 130)), ("deepslate", (70, 70, 75)), ("sandstone", (215, 205, 160))):
        if key in base:
            return rgb
    return (190, 120, 190)  # 没认出来的方块用紫色，方便发现



WATERISH = {"minecraft:water"}


def render(world: Path, out: Path, area: tuple[int, int, int, int] | None, scale: int) -> dict:
    rdir = world / "region" if (world / "region").is_dir() else world / "dimensions" / "minecraft" / "overworld" / "region"
    regions = sorted(rdir.glob("r.*.mca"))
    if area is None:
        rx = [int(p.stem.split(".")[1]) for p in regions]
        rz = [int(p.stem.split(".")[2]) for p in regions]
        area = (min(rx) * 512, min(rz) * 512, (max(rx) + 1) * 512, (max(rz) + 1) * 512)
    x0, z0, x1, z1 = area
    w, h = x1 - x0, z1 - z0
    top = np.full((h, w), -10_000, dtype=np.int32)
    rgb = np.zeros((h, w, 3), dtype=np.float32)
    water = np.zeros((h, w), dtype=bool)
    cache: dict[str, tuple] = {}
    for path in regions:
        rx, rz = (int(v) for v in path.stem.split(".")[1:3])
        if rx * 512 >= x1 or (rx + 1) * 512 <= x0 or rz * 512 >= z1 or (rz + 1) * 512 <= z0:
            continue
        for (cx, cz), chunk in read_region(path).items():
            bx, bz = cx * 16 - x0, cz * 16 - z0
            if bx + 16 <= 0 or bz + 16 <= 0 or bx >= w or bz >= h:
                continue
            for sec in sorted(chunk["sections"], key=lambda s: int(s["Y"])):
                bs = sec.get("block_states")
                if bs is None:
                    continue
                pal = [state_key(p) for p in bs["palette"]]
                if len(pal) == 1:
                    ids = np.zeros(4096, dtype=np.int64)
                else:
                    ids = unpack(bs["data"], bits_for(len(pal)))
                ids = ids.reshape(16, 16, 16)
                solid = np.array([p.split("[")[0] not in AIR for p in pal])
                if not solid.any():
                    continue
                sy = int(sec["Y"]) * 16
                for ly in range(16):
                    layer = ids[ly]
                    m = solid[layer]
                    if not m.any():
                        continue
                    zs, xs = np.nonzero(m)
                    gz, gx = zs + bz, xs + bx
                    ok = (gz >= 0) & (gz < h) & (gx >= 0) & (gx < w)
                    gz, gx, zs, xs = gz[ok], gx[ok], zs[ok], xs[ok]
                    if not len(gz):
                        continue
                    top[gz, gx] = sy + ly
                    names = [pal[i] for i in layer[zs, xs]]
                    cols = []
                    for n in names:
                        if n not in cache:
                            cache[n] = color_of(n)
                        cols.append(cache[n])
                    rgb[gz, gx] = np.asarray(cols, dtype=np.float32)
                    water[gz, gx] = np.array([n.split("[")[0] in WATERISH for n in names])
    # 高度明暗：与西北邻格的高差
    shade = np.zeros_like(top, dtype=np.float32)
    shade[1:, 1:] = (top[1:, 1:] - top[:-1, :-1]).clip(-4, 4) * 0.06
    lum = 1.0 + shade + (top.clip(0, 320) - 63) * 0.0015
    img = (rgb * lum[..., None]).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(img)
    if scale != 1:
        im = im.resize((w // scale, h // scale), Image.LANCZOS) if scale > 1 else im.resize((w * -scale, h * -scale), Image.NEAREST)
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    return {"area": area, "size": im.size, "max_y": int(top.max()), "min_y": int(top[top > -10_000].min())}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("world")
    ap.add_argument("out")
    ap.add_argument("--area", nargs=4, type=int)
    ap.add_argument("--scale", type=int, default=1, help="1 = 1 像素 1 格；2 = 缩小一半；-2 = 放大两倍")
    a = ap.parse_args()
    print(render(Path(a.world), Path(a.out), tuple(a.area) if a.area else None, a.scale))


if __name__ == "__main__":
    main()
