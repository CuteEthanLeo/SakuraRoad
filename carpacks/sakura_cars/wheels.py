"""轮毂部件（按 Kuruma 轮毂量规建：外胎半径 0.45、轮辋宽 0.32、原点在轴心、外侧朝 +X、只建左轮）。"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

from lib import Mesh, Region, revolve

WHEEL_REG = {"barrel": Region(0, 0, 64, 64), "nut": Region(64, 0, 128, 64), "cap": Region(128, 0, 192, 64),
             "lip": Region(192, 0, 256, 64), "disc": Region(64, 64, 256, 256)}


def _disc_coords(rmax: float):
    cx = cy = 64 + 96
    pr = lambda rr: rr / rmax * 96  # noqa: E731
    return cx, cy, pr


# ------------------------------------------------------------------ 钢圈（轻卡）
def steel_mesh() -> Mesh:
    m = Mesh(WHEEL_REG, 256)
    m.tube((-0.16, 0, 0), (0.16, 0, 0), 0.232, "wheel", "barrel", seg=28, caps=False)
    disc_planar = (2, 1, -0.245, 0.245, -0.245, 0.245, False)
    revolve(m, [(0.162, 0.226), (0.162, 0.246)], "wheel", "barrel", seg=28)
    revolve(m, [(0.10, 0.075), (0.10, 0.19), (0.152, 0.226)], "wheel", "disc", seg=28, planar=disc_planar)
    revolve(m, [(0.135, 0.0), (0.135, 0.06), (0.10, 0.075)], "wheel", "cap", seg=16)
    for k in range(4):
        a = 2 * math.pi * k / 4
        p = (0.10, 0.105 * math.cos(a), 0.105 * math.sin(a))
        m.tube(p, (0.125, p[1], p[2]), 0.013, "wheel", "nut", seg=6)
    return m


def steel_tex(color=(220, 223, 226)) -> Image.Image:
    im = Image.new("RGB", (256, 256), (217, 220, 223))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 63, 63], fill=shade3(color, 0.94))
    d.rectangle([64, 0, 127, 63], fill=(40, 41, 44))
    d.rectangle([128, 0, 191, 63], fill=(226, 228, 230))
    cx, cy, pr = _disc_coords(0.245)
    d.rectangle([64, 64, 255, 255], fill=color)
    d.ellipse([cx - pr(0.20), cy - pr(0.20), cx + pr(0.20), cy + pr(0.20)], outline=(185, 189, 193), width=3)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        hx, hy = cx + pr(0.15) * math.cos(a), cy + pr(0.15) * math.sin(a)
        d.ellipse([hx - pr(0.035), hy - pr(0.035), hx + pr(0.035), hy + pr(0.035)], fill=(18, 18, 20))
    d.ellipse([cx - pr(0.075), cy - pr(0.075), cx + pr(0.075), cy + pr(0.075)], fill=(200, 204, 208))
    return im


# ------------------------------------------------------------------ 拉力轮毂（六辐，砂石路用的 15 寸小轮毂配厚胎）
def rally_mesh() -> Mesh:
    m = Mesh(WHEEL_REG, 256)
    m.tube((-0.16, 0, 0), (0.16, 0, 0), 0.262, "wheel", "barrel", seg=30, caps=False)
    disc_planar = (2, 1, -0.276, 0.276, -0.276, 0.276, False)
    revolve(m, [(0.162, 0.256), (0.162, 0.277)], "wheel", "barrel", seg=30)
    revolve(m, [(0.128, 0.07), (0.118, 0.215), (0.150, 0.258)], "wheel", "disc", seg=30, planar=disc_planar)
    revolve(m, [(0.142, 0.0), (0.142, 0.055), (0.128, 0.07)], "wheel", "cap", seg=16)
    for k in range(5):
        a = 2 * math.pi * k / 5
        p = (0.128, 0.042 * math.cos(a), 0.042 * math.sin(a))
        m.tube(p, (0.146, p[1], p[2]), 0.009, "wheel", "nut", seg=6)
    return m


def rally_tex(color) -> Image.Image:
    im = Image.new("RGB", (256, 256), (20, 20, 22))
    d = ImageDraw.Draw(im)
    lip = tuple(min(255, int(c * 1.05)) for c in color)
    d.rectangle([0, 0, 63, 63], fill=lip)
    d.rectangle([64, 0, 127, 63], fill=(60, 62, 66))
    d.rectangle([128, 0, 191, 63], fill=color)
    cx, cy, pr = _disc_coords(0.276)
    d.rectangle([64, 64, 255, 255], fill=(16, 16, 18))           # 辐条之间的空隙（看到里面的刹车）
    for k in range(6):                                           # 六根辐条
        a = math.radians(90 + 60 * k)
        x0, y0 = cx + pr(0.06) * math.cos(a), cy + pr(0.06) * math.sin(a)
        x1, y1 = cx + pr(0.235) * math.cos(a), cy + pr(0.235) * math.sin(a)
        d.line([(x0, y0), (x1, y1)], fill=color, width=int(pr(0.055)))
    d.ellipse([cx - pr(0.258), cy - pr(0.258), cx + pr(0.258), cy + pr(0.258)], outline=color, width=int(pr(0.04)))
    d.ellipse([cx - pr(0.08), cy - pr(0.08), cx + pr(0.08), cy + pr(0.08)], fill=color)
    return im


# ------------------------------------------------------------------ 全罩轮盖（出租车、商用车：钢圈外扣塑料银色轮罩）
def hubcap_mesh() -> Mesh:
    m = Mesh(WHEEL_REG, 256)
    m.tube((-0.16, 0, 0), (0.16, 0, 0), 0.262, "wheel", "barrel", seg=30, caps=False)
    revolve(m, [(0.162, 0.256), (0.162, 0.274)], "wheel", "barrel", seg=30)
    disc_planar = (2, 1, -0.274, 0.274, -0.274, 0.274, False)
    revolve(m, [(0.156, 0.0), (0.156, 0.05), (0.150, 0.15), (0.138, 0.235), (0.150, 0.262)], "wheel", "disc",
            seg=30, planar=disc_planar)
    return m


def hubcap_tex() -> Image.Image:
    im = Image.new("RGB", (256, 256), (196, 200, 206))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 63, 63], fill=(150, 154, 160))
    cx, cy, pr = _disc_coords(0.274)
    d.rectangle([64, 64, 255, 255], fill=(206, 210, 216))
    d.ellipse([cx - pr(0.25), cy - pr(0.25), cx + pr(0.25), cy + pr(0.25)], outline=(160, 164, 170), width=4)
    for k in range(12):                                          # 一圈散热槽
        a = math.radians(15 + 30 * k)
        x0, y0 = cx + pr(0.12) * math.cos(a), cy + pr(0.12) * math.sin(a)
        x1, y1 = cx + pr(0.21) * math.cos(a), cy + pr(0.21) * math.sin(a)
        d.line([(x0, y0), (x1, y1)], fill=(52, 54, 58), width=int(pr(0.03)))
    d.ellipse([cx - pr(0.06), cy - pr(0.06), cx + pr(0.06), cy + pr(0.06)], fill=(236, 150, 176), outline=(240, 240, 240), width=3)
    return im


# ------------------------------------------------------------------ 深碟八辐（改装跑车：大轮辋 + 薄胎，抛光外唇往里凹进去）
DISH_R = 0.318   # 轮辋外缘（Kuruma 按网格量轮辋半径，胎壁自动变薄）


def dish_mesh() -> Mesh:
    m = Mesh(WHEEL_REG, 256)
    m.tube((-0.16, 0, 0), (0.16, 0, 0), 0.300, "wheel", "barrel", seg=32, caps=False)
    revolve(m, [(0.162, 0.296), (0.162, DISH_R)], "wheel", "lip", seg=32)               # 外唇正面
    revolve(m, [(0.05, 0.286), (0.160, 0.297)], "wheel", "lip", seg=32)                 # 碟面（抛光，往里凹 11 cm）
    disc_planar = (2, 1, -0.29, 0.29, -0.29, 0.29, False)
    revolve(m, [(0.05, 0.065), (0.05, 0.287)], "wheel", "disc", seg=32, planar=disc_planar)  # 辐条面
    revolve(m, [(0.078, 0.0), (0.078, 0.042), (0.05, 0.066)], "wheel", "cap", seg=16)
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        p = (0.05, 0.052 * math.cos(a), 0.052 * math.sin(a))
        m.tube(p, (0.068, p[1], p[2]), 0.009, "wheel", "nut", seg=6)
    return m


def dish_tex(spoke, lip=(226, 228, 232)) -> Image.Image:
    im = Image.new("RGB", (256, 256), (14, 14, 16))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 63, 63], fill=shade3(lip, 0.92))
    d.rectangle([64, 0, 127, 63], fill=(46, 48, 52))
    d.rectangle([128, 0, 191, 63], fill=spoke)
    d.rectangle([192, 0, 255, 63], fill=lip)
    cx, cy, pr = _disc_coords(0.29)
    d.rectangle([64, 64, 255, 255], fill=(14, 14, 16))
    d.ellipse([cx - pr(0.20), cy - pr(0.20), cx + pr(0.20), cy + pr(0.20)], fill=(70, 30, 30))   # 透过辐条看到的红色卡钳/刹车盘
    d.ellipse([cx - pr(0.17), cy - pr(0.17), cx + pr(0.17), cy + pr(0.17)], fill=(40, 40, 44))
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        for off in (-0.022, 0.022):                                 # 每根辐条是两条细辐（Y 形）
            b = a + off * 2.2
            x0, y0 = cx + pr(0.06) * math.cos(a), cy + pr(0.06) * math.sin(a)
            x1, y1 = cx + pr(0.275) * math.cos(b), cy + pr(0.275) * math.sin(b)
            d.line([(x0, y0), (x1, y1)], fill=spoke, width=max(3, int(pr(0.024))))
    d.ellipse([cx - pr(0.287), cy - pr(0.287), cx + pr(0.287), cy + pr(0.287)], outline=spoke, width=int(pr(0.022)))
    d.ellipse([cx - pr(0.085), cy - pr(0.085), cx + pr(0.085), cy + pr(0.085)], fill=spoke)
    return im


def shade3(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


# ------------------------------------------------------------------ 五辐铝圈（旅行车）
def touring_mesh() -> Mesh:
    m = Mesh(WHEEL_REG, 256)
    m.tube((-0.16, 0, 0), (0.16, 0, 0), 0.278, "wheel", "barrel", seg=30, caps=False)
    revolve(m, [(0.162, 0.272), (0.162, 0.292)], "wheel", "barrel", seg=30)
    disc_planar = (2, 1, -0.29, 0.29, -0.29, 0.29, False)
    revolve(m, [(0.140, 0.075), (0.128, 0.20), (0.120, 0.245), (0.152, 0.274)], "wheel", "disc", seg=30, planar=disc_planar)
    revolve(m, [(0.152, 0.0), (0.152, 0.055), (0.140, 0.076)], "wheel", "cap", seg=16)
    for k in range(5):
        a = 2 * math.pi * k / 5
        p = (0.140, 0.05 * math.cos(a), 0.05 * math.sin(a))
        m.tube(p, (0.156, p[1], p[2]), 0.009, "wheel", "nut", seg=6)
    return m


def touring_tex(color=(200, 204, 210)) -> Image.Image:
    im = Image.new("RGB", (256, 256), (18, 18, 20))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 63, 63], fill=shade3(color, 1.05))
    d.rectangle([64, 0, 127, 63], fill=(70, 72, 76))
    d.rectangle([128, 0, 191, 63], fill=shade3(color, 0.85))
    cx, cy, pr = _disc_coords(0.29)
    d.rectangle([64, 64, 255, 255], fill=(18, 18, 20))
    for k in range(5):
        a = math.radians(-90 + 72 * k)
        pts = []
        for rr, half in ((0.07, 0.11), (0.25, 0.06)):
            for sgn in (-1, 1):
                b = a + sgn * half * (0.25 / max(rr, 0.07)) * 0.45
                pts.append((cx + pr(rr) * math.cos(b), cy + pr(rr) * math.sin(b)))
        d.polygon([pts[0], pts[2], pts[3], pts[1]], fill=color)
        d.line([pts[1], pts[3]], fill=shade3(color, 0.7), width=2)
    d.ellipse([cx - pr(0.275), cy - pr(0.275), cx + pr(0.275), cy + pr(0.275)], outline=color, width=int(pr(0.035)))
    d.ellipse([cx - pr(0.09), cy - pr(0.09), cx + pr(0.09), cy + pr(0.09)], fill=color)
    return im


WHEELS = [
    # (部件 id, 模型名, 贴图名 → 生成函数, 宽度倍率, 名称)
    ("steel_wheel", "steel_wheel", ("steel_wheel", steel_tex), 0.75,
     {"zh_cn": "钢圈（轻卡）", "en_us": "Steel Wheels (Kei)", "ja_jp": "スチールホイール（軽）"}),
    ("rally_wheel_white", "rally_wheel", ("rally_wheel_white", lambda: rally_tex((236, 238, 240))), 0.85,
     {"zh_cn": "拉力六辐（白）", "en_us": "Rally 6-Spoke (White)", "ja_jp": "ラリー6本スポーク（白）"}),
    ("rally_wheel_gold", "rally_wheel", ("rally_wheel_gold", lambda: rally_tex((206, 162, 64))), 0.85,
     {"zh_cn": "拉力六辐（金）", "en_us": "Rally 6-Spoke (Gold)", "ja_jp": "ラリー6本スポーク（金）"}),
]
WHEELS.append(("hubcap", "hubcap", ("hubcap", hubcap_tex), 0.80,
               {"zh_cn": "全罩轮盖（银）", "en_us": "Full Wheel Covers (Silver)", "ja_jp": "フルホイールキャップ（銀）"}))
WHEELS += [
    ("dish_wheel_bronze", "dish_wheel", ("dish_wheel_bronze", lambda: dish_tex((176, 128, 62))), 0.92,
     {"zh_cn": "深碟八辐（古铜）", "en_us": "Deep Dish 8-Spoke (Bronze)", "ja_jp": "深リム8本スポーク（ブロンズ）"}),
    ("dish_wheel_black", "dish_wheel", ("dish_wheel_black", lambda: dish_tex((30, 30, 33))), 0.92,
     {"zh_cn": "深碟八辐（黑）", "en_us": "Deep Dish 8-Spoke (Black)", "ja_jp": "深リム8本スポーク（ブラック）"}),
    ("touring_wheel", "touring_wheel", ("touring_wheel", touring_tex), 0.85,
     {"zh_cn": "五辐铝圈（银）", "en_us": "5-Spoke Alloy (Silver)", "ja_jp": "5本スポークアルミ（シルバー）"}),
    ("steel_wheel_white", "steel_wheel", ("steel_wheel_white", lambda: steel_tex((242, 242, 238))), 0.72,
     {"zh_cn": "白色钢圈", "en_us": "White Steel Wheels", "ja_jp": "ホワイトスチール"}),
]
MODELS = {"steel_wheel": steel_mesh, "rally_wheel": rally_mesh, "hubcap": hubcap_mesh, "dish_wheel": dish_mesh,
          "touring_wheel": touring_mesh}
