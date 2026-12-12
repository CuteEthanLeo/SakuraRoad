"""旅路 TABIJI 旅行车（樱途原创）：五门旅行车，长车顶一直拉到车尾、尾门微斜，车顶行李架（纵杆 + 两根横杆），
D 柱竖长尾灯、尾翼上的高位刹车灯、灰色下护板、货舱里放着行李。3.0 水平对置六缸、全时四驱、5 挡自动。
按实车比例 ×1.2（与 Kuruma 自带车一致）。坐标：+Z 车头、+Y 上、+X 车左；原点在地面、前后轴中点。
"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

from lib import ATLAS, Mesh, Region, font, lerp, loft, mix, prism_x, shade, smooth, std_section, wheel_wells

# ------------------------------------------------------------------ 尺寸（米）
WB = 3.20                    # 实车 2.67 m × 1.2
ZA, ZB = WB / 2, -WB / 2
R = 0.38
TRACK = 1.80
Z_F, Z_R = 2.72, -2.92       # 车长 5.64
ARCH = 0.45
STROKE, SAG = 0.24, 0.42
RIDE = STROKE * (1 - SAG) + R
Z_WS0, Z_WS1 = 0.22, 1.02    # 风挡
Z_TG0, Z_TG1 = -2.78, -2.55  # 尾门玻璃
WINS = ((-0.42, 0.97), (-1.52, -0.50), (-2.50, -1.62))   # 前门、后门、货舱侧窗
BELT = 1.10

REG = {
    "paint": Region(0, 0, 64, 64), "accent": Region(64, 0, 128, 64), "clad": Region(128, 0, 192, 64),
    "black": Region(192, 0, 256, 64), "chrome": Region(256, 0, 320, 64), "steel": Region(320, 0, 384, 64),
    "white": Region(384, 0, 448, 64), "amber": Region(448, 0, 512, 64), "red": Region(512, 0, 576, 64),
    "glass": Region(576, 0, 640, 64), "interior": Region(640, 0, 704, 64), "seat": Region(704, 0, 768, 64),
    "lug1": Region(768, 0, 832, 64), "lug2": Region(832, 0, 896, 64), "rubber": Region(896, 0, 960, 64),
    "rail": Region(960, 0, 1024, 64),
    "top": Region(0, 128, 256, 1024), "side_l": Region(256, 128, 1024, 384), "side_r": Region(256, 384, 1024, 640),
    "front": Region(256, 640, 640, 1024), "rear": Region(640, 640, 1024, 1024),
}
TOP_X = 1.08
SIDE_Y = (0.24, 1.80)
FRONT_BOX = (-0.96, 0.96, 0.30, 0.94)
REAR_BOX = (-0.98, 0.98, 0.32, 1.18)

PAINTS = [  # (id, 中文, 英文, 日文, 车身色, 强调色, 风格)
    ("shirakaba", "白桦白", "Birch White", "白樺ホワイト", (238, 238, 232), (90, 94, 100), "plain"),
    ("shinrin", "深林绿", "Forest Green", "深緑", (34, 74, 54), (206, 168, 84), "pin"),
    ("kon", "藏青", "Deep Navy", "紺", (28, 40, 78), (196, 200, 208), "pin"),
    ("yuugure", "暮色银", "Dusk Silver", "夕暮れシルバー", (156, 160, 166), (60, 64, 70), "plain"),
    ("mokume", "复古木纹", "Retro Woodgrain", "木目レトロ", (232, 222, 196), (120, 74, 40), "wood"),
]


# ------------------------------------------------------------------ 车身轮廓
def y_top(z: float) -> float:
    if z >= 2.64:
        return 0.86 + 0.06 * (Z_F - z) / 0.08
    if z >= 1.05:
        t = (2.64 - z) / 1.59
        return 0.92 + 0.14 * (1 - max(0.0, 1 - t) ** 2)
    if z >= 0.20:
        t = (1.05 - z) / 0.85
        return 1.06 + 0.64 * (1 - max(0.0, 1 - t) ** 1.25)
    if z >= -2.52:
        return 1.70 + 0.04 * smooth((0.20 - z) / 0.35) - 0.03 * smooth((-1.50 - z) / 1.0)
    if z >= -2.80:
        t = (-2.52 - z) / 0.28
        return 1.71 - 0.49 * t
    return 1.22 - 0.08 * (-2.80 - z) / 0.12


def y_bottom(z: float) -> float:
    y = 0.27
    if z > 2.55:
        y += 0.07 * (z - 2.55) / 0.17
    if z < -2.78:
        y += 0.08 * (-2.78 - z) / 0.14
    for a in (ZA, ZB):
        d = z - a
        if abs(d) < ARCH:
            y = max(y, R + math.sqrt(ARCH * ARCH - d * d))
    return y


def half_width(z: float) -> float:
    w = 1.01 + max(0.03 * smooth(1 - abs(z - a) / 0.70) for a in (ZA, ZB))
    if z > 2.45:
        w -= 0.10 * ((z - 2.45) / 0.27) ** 2
    if z < -2.70:
        w -= 0.05 * ((-2.70 - z) / 0.22) ** 2
    return w


def roof_width(z: float, W: float) -> float:
    cabin = 0.88
    if z > 1.05:
        return lerp(cabin, W - 0.05, smooth((z - 1.05) / 0.15))
    if z < -2.80:
        return lerp(cabin, W - 0.06, smooth((-2.80 - z) / 0.08))
    return cabin


def section(z: float):
    W = half_width(z)
    return std_section(y_top(z), y_bottom(z), W, roof_width(z, W), BELT, 0.62, 0.08, win_gap=0.05)


def z_samples() -> list[float]:
    zs = {Z_F, 2.64, 1.05, 1.20, 0.20, -2.52, -2.80, Z_R, Z_WS0, Z_WS1, Z_TG0, Z_TG1, 2.45, 2.55, -2.70, -2.78}
    for a, b in WINS:
        zs |= {a, b}
    z = Z_F
    while z > Z_R:
        zs.add(round(z, 4))
        z -= 0.07
    for a in (ZA, ZB):
        for k in range(-12, 13):
            zs.add(round(a + ARCH * k / 12.0, 4))
    return sorted((z for z in zs if Z_R <= z <= Z_F), reverse=True)


def classify(tag: str, zm: float, xm: float):
    side = "side_l" if xm > 0 else "side_r"
    side_planar = (2, 1, Z_R, Z_F, SIDE_Y[0], SIDE_Y[1], xm > 0)
    top_planar = (0, 2, -TOP_X, TOP_X, Z_R, Z_F, False)
    if tag == "top":
        if Z_WS0 <= zm <= Z_WS1:
            return "glass_front", "glass", None, "glass"
        if Z_TG0 <= zm <= Z_TG1:
            return "glass_rear", "glass", None, "glass"
        return "body", "top", top_planar, "body"
    if tag == "side_win" and any(a <= zm <= b for a, b in WINS):
        return "glass_side", "glass", None, "glass"
    if tag == "bottom":
        return "body", "black", None, "body"
    if tag == "corner":
        return "body", "top", top_planar, "body"
    return "body", side, side_planar, "body"


# ------------------------------------------------------------------ 部件
def build_details(m: Mesh) -> None:
    # 大灯（宽梯形）、雾灯（圆，也算大灯）、转向灯
    for s in (1, -1):
        xa, xb = sorted((s * 0.44, s * 0.92))
        m.face([(xb, 0.72, Z_F + 0.004), (xb, 0.84, Z_F + 0.004), (xa, 0.86, Z_F + 0.004), (xa, 0.72, Z_F + 0.004)],
               "light_head", "white")
        m.tube((s * 0.74, 0.47, Z_F - 0.02), (s * 0.74, 0.47, Z_F + 0.012), 0.06, "body", "black", seg=14)
        m.disc((s * 0.74, 0.47, Z_F + 0.013), (0, 0, 1), 0.05, "light_head", "white", seg=14)
        xa, xb = sorted((s * 0.86, s * 0.94))
        m.box(xa, xb, 0.60, 0.68, Z_F - 0.04, Z_F + 0.006, "body", "amber")
    # 前后保险杠下沿灰色护板
    m.box(-0.96, 0.96, 0.30, 0.40, Z_F - 0.10, Z_F + 0.03, "body", "clad")
    m.box(-0.97, 0.97, 0.34, 0.48, Z_R - 0.04, Z_R + 0.14, "body", {"*": "clad", "+y": "clad"})
    # 尾灯：车尾两角竖长条 + 倒车灯；尾门顶端小扰流板 + 高位刹车灯
    for s in (1, -1):
        xa, xb = sorted((s * 0.70, s * 0.95))
        m.face([(xb, 0.80, Z_R - 0.004), (xa, 0.80, Z_R - 0.004), (xa, 1.12, Z_R - 0.004), (xb, 1.12, Z_R - 0.004)],
               "light_tail", "white")
        xa, xb = sorted((s * 0.56, s * 0.68))
        m.face([(xb, 0.86, Z_R - 0.004), (xa, 0.86, Z_R - 0.004), (xa, 1.02, Z_R - 0.004), (xb, 1.02, Z_R - 0.004)],
               "light_reverse", "white")
    prism_x(m, -0.78, 0.78, [(-2.44, y_top(-2.44) - 0.01), (-2.62, 1.66), (-2.64, 1.70), (-2.44, y_top(-2.44) + 0.03)],
            "body", {"side": "paint", "cap": "paint"})
    m.face([(0.24, 1.665, -2.625), (-0.24, 1.665, -2.625), (-0.24, 1.695, -2.638), (0.24, 1.695, -2.638)],
           "light_tail", "white")
    # 后雨刮
    m.tube((0.0, 1.32, -2.70), (0.38, 1.52, -2.635), 0.008, "body", "black", seg=4)
    # 车顶行李架：两根纵杆 + 三个支脚 + 两根横杆
    yr = y_top(-1.0)
    for s in (1, -1):
        xa, xb = sorted((s * 0.70, s * 0.75))
        m.box(xa, xb, yr + 0.06, yr + 0.09, -2.40, 0.02, "body", "rail")
        for z in (0.0, -1.20, -2.38):
            m.box(xa, xb, yr - 0.01, yr + 0.07, z - 0.06, z + 0.04, "body", "black")
    for z in (-0.55, -1.75):
        m.box(-0.75, 0.75, yr + 0.09, yr + 0.115, z - 0.035, z + 0.035, "body", "black")
    # 后视镜
    for s, name in ((1, "mirror_left"), (-1, "mirror_right")):
        m.tube((s * 0.96, 1.13, 0.86), (s * 1.06, 1.17, 0.84), 0.014, "body", "black", seg=6)
        xa, xb = sorted((s * 1.04, s * 1.18))
        m.box(xa, xb, 1.10, 1.25, 0.76, 0.88, "body_mirror", {"*": "paint", "-z": "black"})
        xa2, xb2 = sorted((s * 1.046, s * 1.174))
        m.face([(xb2, 1.11, 0.757), (xa2, 1.11, 0.757), (xa2, 1.24, 0.757), (xb2, 1.24, 0.757)], name, "chrome")
    # 双排气（右侧）
    for x in (-0.50, -0.64):
        m.tube((x, 0.36, Z_R + 0.12), (x, 0.36, Z_R - 0.07), 0.042, "body", "chrome", seg=12)
        m.disc((x, 0.36, Z_R - 0.071), (0, 0, -1), 0.034, "body", "black", seg=12)
    # 底盘、轮罩内衬
    m.box(-0.75, 0.75, 0.26, 0.32, -2.50, 2.40, "body", "black")
    wheel_wells(m, (ZA, ZB), R, ARCH, TRACK / 2 - 0.22, 0.97, y_floor=0.27)


def build_interior(m: Mesh) -> None:
    m.box(-0.96, 0.96, 0.36, 0.42, -2.75, 1.05, "body", "interior")
    for s in (1, -1):
        x = s * 0.44
        m.box(x - 0.26, x + 0.26, 0.42, 0.62, 0.02, 0.50, "body", "seat")
        m.box(x - 0.26, x + 0.26, 0.62, 1.30, -0.08, 0.04, "body", "seat")
        m.box(x - 0.13, x + 0.13, 1.30, 1.44, -0.07, 0.03, "body", "seat")
    m.box(-0.92, 0.92, 0.42, 0.62, -1.30, -0.80, "body", "seat")                   # 后排长座
    m.box(-0.92, 0.92, 0.62, 1.22, -1.44, -1.30, "body", "seat")
    m.box(-0.96, 0.96, 0.90, 1.10, 0.86, 1.10, "body", {"*": "interior", "+y": "black"})   # 仪表台
    # 货舱里的行李：两只硬箱 + 一个软包
    m.box(-0.66, -0.10, 0.42, 0.86, -2.60, -2.10, "body", "lug1")
    m.box(0.05, 0.64, 0.42, 0.74, -2.55, -2.10, "body", "lug2")
    m.box(-0.70, 0.10, 0.86, 1.00, -2.42, -1.98, "body", "lug2")
    for x0 in (-0.80, 0.05):                                                         # 提手
        m.box(x0 + 0.25, x0 + 0.45, 0.86 if x0 < 0 else 0.74, (0.86 if x0 < 0 else 0.74) + 0.03, -2.32, -2.28,
              "body", "black")
    # 方向盘（右舵 → −X）
    cx, cy, cz = -0.44, 1.08, 0.72
    a = math.radians(25)
    axis = (0.0, math.sin(a), -math.cos(a))
    m.tube((cx, cy - 0.28 * axis[1], cz - 0.28 * axis[2]), (cx, cy - 0.03 * axis[1], cz - 0.03 * axis[2]),
           0.03, "body", "black", seg=8)
    m.torus((cx, cy, cz), axis, 0.19, 0.02, "steering_wheel", "rubber", seg=24, tseg=6)
    m.disc((cx, cy + 0.005 * axis[1], cz + 0.005 * axis[2]), axis, 0.065, "steering_wheel", "black", seg=12)
    u = (1.0, 0.0, 0.0)
    w = (0.0, axis[2], -axis[1])
    for ang in (0, 180, 270):
        t = math.radians(ang)
        d = tuple(math.cos(t) * u[i] + math.sin(t) * w[i] for i in range(3))
        m.tube((cx + 0.05 * d[0], cy + 0.05 * d[1], cz + 0.05 * d[2]),
               (cx + 0.18 * d[0], cy + 0.18 * d[1], cz + 0.18 * d[2]), 0.012, "steering_wheel", "rubber", seg=4, caps=False)


def build_body() -> Mesh:
    m = Mesh(REG, ATLAS)
    loft(m, z_samples(), section, classify,
         front_cap=("body", "front", (0, 1, FRONT_BOX[0], FRONT_BOX[1], FRONT_BOX[2], FRONT_BOX[3], False)),
         rear_cap=("body", "rear", (0, 1, REAR_BOX[0], REAR_BOX[1], REAR_BOX[2], REAR_BOX[3], True)))
    build_details(m)
    build_interior(m)
    return m


# ------------------------------------------------------------------ 贴图（涂装）
CLAD = (88, 90, 94)


def _zx(z, w, front_left=True):
    u = (Z_F - z) / (Z_F - Z_R) * w
    return u if front_left else w - u


def _yy(y, h):
    return (SIDE_Y[1] - y) / (SIDE_Y[1] - SIDE_Y[0]) * h


def _wood(d, box, base, rnd_seed=3):
    import random
    rnd = random.Random(rnd_seed)
    x0, y0, x1, y1 = (int(v) for v in box)
    d.rectangle([x0, y0, x1, y1], fill=base)
    for k in range(y0, y1, 3):
        c = shade(base, rnd.uniform(0.80, 1.10))
        wob = rnd.uniform(0, 6.28)
        pts = [(x, k + 1.6 * math.sin(x / rnd.uniform(30, 60) + wob)) for x in range(x0, x1 + 1, 12)]
        d.line(pts, fill=c, width=2)


def side_livery(body, acc, style, w: int, h: int) -> Image.Image:
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    zx = lambda z: _zx(z, w)  # noqa: E731
    yy = lambda y: _yy(y, h)  # noqa: E731
    for i in range(h):
        d.line([(0, i), (w, i)], fill=shade(body, 1.05 - 0.12 * i / h))
    if style == "wood":                                     # 复古木纹侧板 + 浅色边框
        _wood(d, (zx(2.30), yy(1.02), zx(-2.80), yy(0.52)), (138, 86, 46))
        d.rectangle([zx(2.30), yy(1.04), zx(-2.80), yy(1.00)], fill=(236, 226, 200))
        d.rectangle([zx(2.30), yy(0.54), zx(-2.80), yy(0.50)], fill=(236, 226, 200))
    if style == "pin":                                      # 腰线细线
        d.rectangle([zx(2.50), yy(1.025), zx(-2.85), yy(1.012)], fill=acc)
    # 腰线以上（立柱）黑
    d.rectangle([zx(1.05), 0, zx(-2.80), yy(BELT + 0.01)], fill=(20, 20, 23))
    seam = shade(body, 0.5) if sum(body) > 150 else (70, 72, 78)
    for z0, z1 in ((1.00, -0.45), (-0.47, -1.55)):        # 前后门缝
        d.line([(zx(z0), yy(BELT)), (zx(z0), yy(0.46))], fill=seam, width=2)
        d.line([(zx(z1), yy(BELT)), (zx(z1), yy(0.46))], fill=seam, width=2)
    for z in (-0.24, -1.30):
        d.rounded_rectangle([zx(z), yy(1.04), zx(z - 0.13), yy(1.00)], radius=3, fill=(205, 208, 214))
    cx, cy = zx(-1.90), yy(0.99)
    d.rectangle([cx - 10, cy - 8, cx + 10, cy + 8], outline=seam, width=2)       # 油箱盖
    # 灰色下护板（含轮眉）
    d.rectangle([0, yy(0.46), w, h], fill=CLAD)
    for a in (ZA, ZB):
        rr = ARCH + 0.05
        bbox = [zx(a + rr), yy(R + rr), zx(a - rr), yy(R - rr)]
        d.ellipse(bbox, fill=CLAD)
    d.rectangle([0, yy(0.33), w, h], fill=shade(CLAD, 0.8))
    return im


def side_text(im: Image.Image, body, style, front_left: bool) -> None:
    w, h = im.size
    d = ImageDraw.Draw(im)
    zx = lambda z: _zx(z, w, front_left)  # noqa: E731
    yy = lambda y: _yy(y, h)  # noqa: E731
    light = sum(body) > 400
    ink = (236, 226, 200) if style == "wood" else ((60, 62, 68) if light else (226, 228, 232))
    d.text((zx(-2.48), yy(0.94)), "TABIJI", font=font(20, 900), fill=ink, anchor="mm")
    d.text((zx(-2.48), yy(0.86)), "3.0 AWD", font=font(13, 800), fill=ink, anchor="mm")
    d.text((zx(-0.45), yy(0.40)), "SAKURA ROAD", font=font(14, 800), fill=(220, 222, 226), anchor="mm")


def draw_atlas(body, acc, style) -> Image.Image:
    im = Image.new("RGB", (ATLAS, ATLAS), (255, 0, 255))
    d = ImageDraw.Draw(im)
    solid = {"paint": body, "accent": acc, "clad": CLAD, "black": (22, 22, 25), "chrome": (212, 216, 222),
             "steel": (110, 112, 118), "white": (255, 255, 255), "amber": (245, 160, 30), "red": (200, 32, 42),
             "glass": (32, 42, 54), "interior": (56, 54, 52), "seat": (78, 74, 70), "lug1": (170, 70, 52),
             "lug2": (58, 86, 128), "rubber": (22, 22, 24), "rail": (186, 190, 196)}
    for k, c in solid.items():
        r = REG[k]
        d.rectangle([r.x0, r.y0, r.x1 - 1, r.y1 - 1], fill=c)

    rl, rr = REG["side_l"], REG["side_r"]
    sw, sh = rl.x1 - rl.x0, rl.y1 - rl.y0
    base = side_livery(body, acc, style, sw, sh)
    left = base.copy()
    side_text(left, body, style, True)
    right = base.transpose(Image.FLIP_LEFT_RIGHT)
    side_text(right, body, style, False)
    im.paste(left, (rl.x0, rl.y0))
    im.paste(right, (rr.x0, rr.y0))

    # 顶面
    r = REG["top"]
    tw, th = r.x1 - r.x0, r.y1 - r.y0
    top = Image.new("RGB", (tw, th), body)
    td = ImageDraw.Draw(top)
    tz = lambda z: (Z_F - z) / (Z_F - Z_R) * th  # noqa: E731
    tx = lambda x: (x + TOP_X) / (2 * TOP_X) * tw  # noqa: E731
    td.line([(tx(-0.90), tz(2.58)), (tx(0.90), tz(2.58))], fill=shade(body, 0.6), width=2)     # 引擎盖前缝
    td.rectangle([tx(-0.86), tz(-2.80), tx(0.86), tz(-2.86)], fill=shade(body, 0.5))           # 尾门缝
    im.paste(top, (r.x0, r.y0))

    # 前脸：横格栅（电镀边框）+ 樱花徽标 + 下进气口
    r = REG["front"]
    fw, fh = r.x1 - r.x0, r.y1 - r.y0
    fr = Image.new("RGB", (fw, fh), body)
    fd = ImageDraw.Draw(fr)
    x0, x1, y0, y1 = FRONT_BOX
    fx = lambda x: (x - x0) / (x1 - x0) * fw  # noqa: E731
    fy = lambda y: (y1 - y) / (y1 - y0) * fh  # noqa: E731
    fd.rounded_rectangle([fx(-0.42), fy(0.86), fx(0.42), fy(0.66)], radius=10, fill=(26, 26, 30),
                         outline=(210, 214, 220), width=4)
    for k in range(4):
        y = 0.82 - k * 0.045
        fd.line([(fx(-0.38), fy(y)), (fx(0.38), fy(y))], fill=(150, 154, 160), width=3)
    fd.ellipse([fx(-0.06), fy(0.82), fx(0.06), fy(0.70)], fill=(236, 150, 176), outline=(240, 240, 240), width=3)
    for xa, xb in ((-0.94, -0.42), (0.42, 0.94)):
        fd.rectangle([fx(xa), fy(0.88), fx(xb), fy(0.70)], fill=(30, 30, 34))
    fd.rounded_rectangle([fx(-0.52), fy(0.56), fx(0.52), fy(0.40)], radius=12, fill=(22, 22, 25))
    fd.rectangle([0, fy(0.40), fw, fh], fill=CLAD)
    im.paste(fr, (r.x0, r.y0))

    # 车尾：牌照凹槽、车名
    r = REG["rear"]
    bw, bh = r.x1 - r.x0, r.y1 - r.y0
    br = Image.new("RGB", (bw, bh), body)
    bd = ImageDraw.Draw(br)
    x0, x1, y0, y1 = REAR_BOX
    bx = lambda x: (x1 - x) / (x1 - x0) * bw  # noqa: E731
    by = lambda y: (y1 - y) / (y1 - y0) * bh  # noqa: E731
    for xa, xb in ((0.68, 0.97), (-0.97, -0.68)):
        bd.rectangle([bx(xb), by(1.14), bx(xa), by(0.78)], fill=(30, 30, 34))
    bd.rectangle([bx(0.30), by(0.86), bx(-0.30), by(0.66)], fill=shade(body, 0.75))
    ink = shade(body, 0.45) if sum(body) > 400 else (226, 228, 232)
    bd.text((bx(0.0), by(1.06)), "TABIJI", font=font(30, 900), fill=ink, anchor="mm")
    bd.text((bx(-0.38), by(0.97)), "AWD", font=font(18, 800), fill=ink, anchor="mm")
    bd.rectangle([0, by(0.50), bw, bh], fill=CLAD)
    im.paste(br, (r.x0, r.y0))
    return im


# ------------------------------------------------------------------ 车型描述（build.py 读取）
CAR_ID = "tabiji"
NAMES = {"zh_cn": "旅路 旅行车", "en_us": "Tabiji Touring Wagon", "ja_jp": "旅路 ツーリングワゴン"}
CATALOG = {"type": {"zh_cn": "旅行车", "en_us": "Touring wagon", "ja_jp": "ステーションワゴン"},
           "drive": "AWD", "engine": {"zh_cn": "3.0 水平对置六缸", "en_us": "3.0 L flat-six", "ja_jp": "3.0L 水平対向6気筒"},
           "power_ps": 245, "class": "B", "price": 26000}


def looks(ns: str) -> dict:
    return {
        "_comment": "旅路 TABIJI 旅行车（樱途原创）。网格按实车 ×1.2 建，轴距与诸元一致。",
        "designRideHeight": round(RIDE, 4),
        "seat": [0.44, -0.30, -0.19],
        "shadowRadius": 1.6,
        "sounds": {"engine": {"type": "flat6", "pitch": 0.96, "load": 1.0}},
    }


def spec(ns: str) -> dict:
    return {
        "_comment": "3.0 水平对置六缸（约 245 PS）、全时四驱 50:50、5 挡自动、舒适悬挂。什么路都能稳稳地跑。",
        "order": 60,
        "values": {
            "wheel_base": WB, "track_width": TRACK, "wheel_radius": R,
            "mass": 1500.0, "weight_distribution": 0.56,
            "stroke": STROKE, "static_sag": SAG, "body_clearance": 0.20,
            "front_anti_roll": 3200.0, "rear_anti_roll": 2000.0,
            "front_bump_damping": 0.5, "front_rebound_damping": 0.95, "rear_bump_damping": 0.5, "rear_rebound_damping": 0.95,
            "friction": 1.0, "tire_falloff": 0.06,
            "peak_torque": 300.0, "peak_torque_rpm": 4400.0, "peak_power_rpm": 6600.0, "idle_rpm": 750.0, "redline_rpm": 7200.0,
            "engine_inertia": 0.22, "engine_brake": 60.0,
            "gear_count": 5, "first_gear": 3.5, "top_gear": 0.75, "shift_time": 0.30,
            "drive_layout": 2, "torque_split": 0.5, "center_diff_lock": 0.25, "diff_lock_ratio": 0.2,
            "abs": 0.8, "traction_control": 0.6, "rolling_resistance": 0.15, "drag_area": 0.82,
            "_comment_steer": "最大转角 35.5° = 0.62 rad",
            "max_steer": 0.62, "steer_rate": 0.22,
        },
        "default_parts": {
            "wheel": f"{ns}:touring_wheel",
            "tire": {"part": "kurumamod:tire_normal", "removable": True},
            "plate": {"part": "kurumamod:plate_jp_private", "removable": True},
        },
    }


def paint_textures():
    return [(pid, {"zh_cn": zh, "en_us": en, "ja_jp": ja}, body, draw_atlas(body, acc, style))
            for pid, zh, en, ja, body, acc, style in PAINTS]


def preview_wheels() -> dict:
    return {"wheelbase": WB, "track": TRACK, "radius": R, "wheel": "touring_wheel"}
