"""阶段 0：Kuruma 坡道与路面测试图。

  .venv/Scripts/python -m mapgen.testtrack out/stage0/SakuraRoad-Stage0

内容（X 向东、Z 向南；所有车道都从 x=0 起向 +X）：
- 8 条坡道（升 12 格再降回）：3/6/10/15/20% 半砖、10% 纯整块、8% 灰沥青、8% 深板岩 + 黄色中线；
- 路面条：柏油 / 砂石 / 粗泥土 / 沙 / 雪块 / 浮冰，各 105 格；
- 绕圈场：半径 50 的柏油圆盘，外圈红白地毯路缘；
- 隧道 + 高架：山体隧道（墙灯），8% 匝道上 14 格高架，三种护栏、两种路灯。
文字标签由烘焙脚本用 text_display 放（labels.json）。
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

from .canvas import Canvas
from .level import level_dat, write_level
from .road import RoadStyle, put_surface, ramp_profile, straight_road_x

X0, Z0, W, D = -96, -48, 1120, 528
Y_LO, Y_HI = 48, 128
G = 63  # 地表方块 y


def wall_x(name: str, up: bool = False) -> str:
    return f"minecraft:{name}[east=low,north=none,south=none,up={'true' if up else 'false'},waterlogged=false,west=low]"


def build(out: Path) -> dict:
    t0 = time.time()
    c = Canvas(X0, Z0, W, D, Y_LO, Y_HI)
    x1, z1 = X0 + W - 1, Z0 + D - 1
    c.fill(X0, Y_LO, Z0, x1, G - 4, z1, "minecraft:stone")
    c.fill(X0, G - 3, Z0, x1, G - 1, z1, "minecraft:dirt")
    c.fill(X0, G, Z0, x1, G, z1, "minecraft:grass_block[snowy=false]")
    labels: list[dict] = []

    # ---- 起点停车坪：所有车道的起点都接在这里 ----
    c.fill(-60, G, -12, -1, G, 440, "minecraft:polished_andesite")
    labels.append({"pos": [-30, 67, -16], "text": "樱途 · 阶段 0 驾驶测试场\n在这里放车，向东（+X）开", "scale": 2.0})

    # ---- 8 条坡道 ----
    dark = RoadStyle()
    lanes = [
        (0, "3% 坡 · 半砖过渡", 0.03, dark),
        (24, "6% 坡 · 半砖过渡", 0.06, dark),
        (48, "10% 坡 · 半砖过渡", 0.10, dark),
        (72, "15% 坡 · 半砖过渡", 0.15, dark),
        (96, "20% 坡 · 半砖过渡", 0.20, dark),
        (120, "10% 坡 · 只用整块（对照）", 0.10, RoadStyle(slabs=False)),
        (144, "8% 坡 · 灰色沥青方案", 0.08, RoadStyle(
            full="minecraft:polished_andesite", slab="minecraft:polished_andesite_slab[type=bottom,waterlogged=false]",
            shoulder="minecraft:smooth_stone", shoulder_slab="minecraft:smooth_stone_slab[type=bottom,waterlogged=false]")),
        (168, "8% 坡 · 深板岩沥青 + 黄色中线（山路）", 0.08, RoadStyle(
            full="minecraft:polished_deepslate", slab="minecraft:polished_deepslate_slab[type=bottom,waterlogged=false]",
            center="yellow_solid")),
    ]
    for z, text, grade, style in lanes:
        prof = ramp_profile(G + 1, 12, grade)
        straight_road_x(c, 0, prof, z, 3, style)
        labels.append({"pos": [-4, 66, z], "text": text, "scale": 1.5})

    # ---- 路面条 ----
    zs = 210
    surfaces = [("柏油", "minecraft:polished_blackstone"), ("砂石", "minecraft:gravel"), ("土路（粗泥土）", "minecraft:coarse_dirt"),
                ("沙地", "minecraft:sand"), ("雪地", "minecraft:snow_block"), ("冰面", "minecraft:packed_ice")]
    for k, (name, block) in enumerate(surfaces):
        for x in range(k * 105, (k + 1) * 105):
            for z in range(zs - 7, zs + 8):
                put_surface(c, x, z, G + 1, block, block, "minecraft:stone", Y_LO)
        labels.append({"pos": [k * 105 + 4, 67, zs - 9], "text": f"路面：{name}", "scale": 1.5})

    # ---- 绕圈场 ----
    cx, cz, r = 150, 310, 50
    for x in range(cx - r - 2, cx + r + 3):
        for z in range(cz - r - 2, cz + r + 3):
            d = math.hypot(x - cx, z - cz)
            if d <= r + 1.5:
                block = "minecraft:polished_blackstone"
                if abs(d - 20) < 0.5 or abs(d - 35) < 0.5:
                    block = "minecraft:white_concrete"
                put_surface(c, x, z, G + 1, block, block, "minecraft:stone", Y_LO)
            if r - 0.5 <= d <= r + 1.5:
                ang = math.atan2(z - cz, x - cx)
                color = "red" if int((ang + math.pi) / (2 * math.pi) * 120) % 2 == 0 else "white"
                c.set(x, G + 1, z, f"minecraft:{color}_carpet")
    labels.append({"pos": [cx, 67, cz], "text": "绕圈场 R50\n外圈红白地毯 = 路缘石", "scale": 2.0})
    # 一条从停车坪接过来的连接路
    straight_road_x(c, -1, [G + 1] * (cx - r), cz, 3, dark)

    # ---- 隧道 + 高架 ----
    zt = 430
    # 山体：x 160..380，高 36
    for x in range(140, 400):
        for z in range(zt - 60, zt + 61):
            h = 36 * math.exp(-(((x - 270) / 75) ** 2) - (((z - zt) / 45) ** 2))
            top = G + int(h)
            if top > G:
                c.fill(x, G - 3, z, x, top - 4, z, "minecraft:stone")
                c.fill(x, top - 3, z, x, top - 1, z, "minecraft:dirt")
                c.set(x, top, z, "minecraft:grass_block[snowy=false]")
    # 道路剖面：平路 → 隧道 → 平路 → 8% 上高架 14 格 → 桥面 100 → 下来
    flat = [G + 1.0] * 500
    ramp = ramp_profile(G + 1, 14, 0.08, approach=0, plateau=100, after=0)
    prof = (flat + ramp)[: 1000]
    q = []
    for i, h in enumerate(prof):
        x = i
        elevated = h > G + 1 + 3
        q += straight_road_x(c, x, [h], zt, 3, dark, embank=not elevated, deck=elevated, tunnel=185 <= x <= 355)
    # 隧道：x 190..350 的山体里开洞（宽 11、拱高 7），两侧墙灯
    for x in range(185, 356):
        for dz in range(-5, 6):
            arch = 7 - (2 if abs(dz) >= 5 else 1 if abs(dz) >= 4 else 0)
            c.fill(x, G + 1, zt + dz, x, G + arch, zt + dz, "minecraft:air")
            c.set(x, G + arch + 1, zt + dz, "minecraft:smooth_stone")
        for side in (-6, 6):
            c.fill(x, G + 1, zt + side, x, G + 6, zt + side, "minecraft:smooth_stone")
            if x % 10 == 0:
                c.set(x, G + 4, zt + side, "minecraft:ochre_froglight[axis=y]")
    for x in (185, 355):  # 洞门
        for dz in range(-7, 8):
            for y in range(G + 1, G + 10):
                if abs(dz) >= 6 or y >= G + 8:
                    c.set(x, y, zt + dz, "minecraft:stone_bricks")
    labels.append({"pos": [175, 74, zt], "text": "隧道（下雨时隧道里路面保持干燥）", "scale": 1.5})
    # 高架：桥墩、护栏、路灯
    rails = [(600, 760, "diorite", "护栏 A：闪长岩墙"), (760, 880, "iron_bars", "护栏 B：铁栏杆"), (880, 1000, "andesite", "护栏 C：安山岩墙")]
    for i, top in enumerate(q):
        x = i
        n = math.floor(top)
        if top <= G + 1 + 3:
            continue
        rail_y = n + (1 if top - n >= 0.5 else 0)
        for side in (-5, 5):
            z = zt + side
            c.fill(x, n - 2, z, x, rail_y - 1, z, "minecraft:smooth_stone")
            for name_x0, name_x1, kind, _ in rails:
                if name_x0 <= x < name_x1:
                    if kind == "iron_bars":
                        c.set(x, rail_y, z, "minecraft:iron_bars[east=true,north=false,south=false,waterlogged=false,west=true]")
                    else:
                        c.set(x, rail_y, z, wall_x(f"{kind}_wall"))
        if x % 24 == 0:  # 桥墩
            for z in (zt - 3, zt + 3):
                c.fill(x - 1, G - 2, z - 1, x + 1, n - 3, z + 1, "minecraft:stone_bricks")
        if x % 30 == 0:  # 路灯（北侧）：两种灯头交替
            z = zt - 5
            c.fill(x, rail_y, z, x, rail_y + 5, z, "minecraft:andesite_wall[east=none,north=none,south=none,up=true,waterlogged=false,west=none]")
            c.set(x, rail_y + 6, z, "minecraft:smooth_stone_slab[type=bottom,waterlogged=false]")
            c.set(x, rail_y + 6, z + 1, "minecraft:smooth_stone_slab[type=top,waterlogged=false]")
            c.set(x, rail_y + 6, z + 2, "minecraft:smooth_stone_slab[type=top,waterlogged=false]")
            if (x // 30) % 2 == 0:
                c.set(x, rail_y + 5, z + 2, "minecraft:sea_lantern")
            else:
                c.set(x, rail_y + 5, z + 2, "minecraft:lantern[hanging=true,waterlogged=false]")
    for x0_, _, _, text in rails:
        labels.append({"pos": [x0_ + 4, 84, zt - 8], "text": text, "scale": 1.5})
    labels.append({"pos": [505, 68, zt - 8], "text": "8% 匝道 → 14 格高架\n路灯：白光海晶灯 / 暖光灯笼交替", "scale": 1.5})

    world = out
    if world.exists():
        import shutil
        shutil.rmtree(world)
    stats = c.write(world, biome="minecraft:plains")
    write_level(world, level_dat("樱途 阶段0 驾驶测试", 20261211, (-30, 64, 200)))
    (world.parent / "labels.json").write_text(json.dumps(labels, ensure_ascii=False, indent=1), encoding="utf-8")
    stats.update({"seconds": round(time.time() - t0, 1), "labels": len(labels), "rect": [X0, Z0, X0 + W - 1, Z0 + D - 1]})
    (world.parent / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")
    return stats


if __name__ == "__main__":
    print(build(Path(sys.argv[1] if len(sys.argv) > 1 else "out/stage0/SakuraRoad-Stage0")))
