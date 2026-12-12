"""蜜柑 MIKAN 厢式轻自动车（樱途原创）：轻自动车规格的高顶厢式车——短车头、近乎竖直的尾门、大窗、
侧滑门、圆眼大灯和「微笑」格栅，双色车身（车顶白），货舱里堆着几箱蜜柑。660cc 三缸涡轮、前驱、4 挡自动。
按实车比例 ×1.2（与 Kuruma 自带车一致）。坐标：+Z 车头、+Y 上、+X 车左；原点在地面、前后轴中点。
"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

from lib import ATLAS, Mesh, Region, font, lerp, loft, mix, prism_x, shade, smooth, std_section, wheel_wells

# ------------------------------------------------------------------ 尺寸（米）
WB = 2.94                    # 实车 2.45 m × 1.2
ZA, ZB = WB / 2, -WB / 2
R = 0.336                    # 12 寸
TRACK = 1.56
Z_F, Z_R = 2.04, -2.04       # 车长 4.08（轻自动车上限 3.40 m × 1.2）
ARCH = 0.40
STROKE, SAG = 0.20, 0.45
RIDE = STROKE * (1 - SAG) + R
Z_WS0, Z_WS1 = 0.94, 1.60    # 风挡
WINS = ((0.30, 1.50), (-0.80, 0.20), (-1.88, -0.90))   # 前门、侧滑门、后侧窗
BELT = 1.32
Z_CABIN = (-2.04, 1.62)      # 车顶色范围（顶面贴图）

REG = {
    "paint": Region(0, 0, 64, 64), "roof": Region(64, 0, 128, 64), "accent": Region(128, 0, 192, 64),
    "black": Region(192, 0, 256, 64), "chrome": Region(256, 0, 320, 64), "steel": Region(320, 0, 384, 64),
    "white": Region(384, 0, 448, 64), "amber": Region(448, 0, 512, 64), "red": Region(512, 0, 576, 64),
    "glass": Region(576, 0, 640, 64), "interior": Region(640, 0, 704, 64), "seat": Region(704, 0, 768, 64),
    "carton": Region(768, 0, 832, 64), "orange": Region(832, 0, 896, 64), "rubber": Region(896, 0, 960, 64),
    "gray": Region(960, 0, 1024, 64),
    "top": Region(0, 128, 256, 1024), "side_l": Region(256, 128, 1024, 384), "side_r": Region(256, 384, 1024, 640),
    "front": Region(256, 640, 640, 1024), "rear": Region(640, 640, 1024, 1024),
}
TOP_X = 0.92
SIDE_Y = (0.24, 2.26)
FRONT_BOX = (-0.84, 0.84, 0.34, 0.92)
REAR_BOX = (-0.88, 0.88, 0.32, 2.14)

PAINTS = [  # (id, 中文, 英文, 日文, 车身色, 车顶色, 强调色, 风格)
    ("mikan", "蜜柑橙", "Mikan Orange", "みかんオレンジ", (238, 138, 36), (246, 244, 238), (62, 128, 60), "mikan"),
    ("hakka", "薄荷绿", "Mint Green", "ミントグリーン", (146, 210, 186), (246, 244, 238), (40, 96, 84), "plain"),
    ("cream", "奶油黄", "Cream Yellow", "クリームイエロー", (244, 226, 168), (122, 86, 58), (122, 86, 58), "plain"),
    ("express", "樱途快递", "Sakura Express", "さくら急便", (246, 246, 244), (246, 246, 244), (208, 30, 46), "express"),
    ("sora", "天空蓝", "Sky Blue", "スカイブルー", (118, 178, 226), (246, 246, 244), (250, 250, 250), "cloud"),
]


# ------------------------------------------------------------------ 车身轮廓（一个可爱的高箱子）
def y_top(z: float) -> float:
    if z >= 1.96:
        return 0.88 + 0.07 * (Z_F - z) / 0.08
    if z >= 1.62:                                   # 短车头
        t = (1.96 - z) / 0.34
        return 0.95 + 0.17 * (1 - max(0.0, 1 - t) ** 2)
    if z >= 0.92:                                   # 风挡
        t = (1.62 - z) / 0.70
        return 1.12 + 1.00 * (1 - max(0.0, 1 - t) ** 1.15)
    if z >= -1.94:                                  # 高车顶
        return 2.12 + 0.08 * smooth((0.92 - z) / 0.30)
    return 2.20 - 0.10 * (-1.94 - z) / 0.10


def y_bottom(z: float) -> float:
    y = 0.26
    if z > 1.90:
        y += 0.10 * (z - 1.90) / 0.14
    if z < -1.94:
        y += 0.08 * (-1.94 - z) / 0.10
    for a in (ZA, ZB):
        d = z - a
        if abs(d) < ARCH:
            y = max(y, R + math.sqrt(ARCH * ARCH - d * d))
    return y


def half_width(z: float) -> float:
    w = 0.88
    if z > 1.80:
        w -= 0.08 * ((z - 1.80) / 0.24) ** 2
    if z < -1.96:
        w -= 0.03 * ((-1.96 - z) / 0.08) ** 2
    return w


def roof_width(z: float, W: float) -> float:
    return W - 0.05 if z <= 1.62 else W - 0.04


def section(z: float):
    W = half_width(z)
    return std_section(y_top(z), y_bottom(z), W, roof_width(z, W), BELT, 0.70, 0.11, win_gap=0.05)


def z_samples() -> list[float]:
    zs = {Z_F, 1.96, 1.62, 1.80, 0.92, 0.62, -1.94, Z_R, Z_WS0, Z_WS1, 1.90, -1.96}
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
        return "body", "top", top_planar, "body"
    if tag == "side_win" and any(a <= zm <= b for a, b in WINS):
        return "glass_side", "glass", None, "glass"
    if tag == "bottom":
        return "body", "black", None, "body"
    if tag in ("corner", "side_hi"):
        return "body", "top", top_planar, "body"
    return "body", side, side_planar, "body"


# ------------------------------------------------------------------ 部件
def build_details(m: Mesh) -> None:
    # 圆眼大灯（带黑色灯圈）+ 下面的橙色转向灯
    for s in (1, -1):
        c = (s * 0.56, 0.72, Z_F - 0.02)
        m.tube(c, (c[0], c[1], Z_F + 0.012), 0.135, "body", "black", seg=20)
        m.disc((c[0], c[1], Z_F + 0.013), (0, 0, 1), 0.115, "light_head", "white", seg=20)
        xa, xb = sorted((s * 0.64, s * 0.80))
        m.box(xa, xb, 0.50, 0.56, Z_F - 0.04, Z_F + 0.005, "body", "amber")
    # 黑色前后保险杠
    m.box(-0.86, 0.86, 0.32, 0.46, Z_F - 0.12, Z_F + 0.05, "body", "black")
    m.box(-0.88, 0.88, 0.30, 0.46, Z_R - 0.05, Z_R + 0.10, "body", "black")
    # 尾灯（车尾两角竖条）+ 倒车灯；尾门玻璃（贴在车尾平面外一点）
    for s in (1, -1):
        xa, xb = sorted((s * 0.66, s * 0.86))
        m.face([(xb, 0.62, Z_R - 0.004), (xa, 0.62, Z_R - 0.004), (xa, 1.16, Z_R - 0.004), (xb, 1.16, Z_R - 0.004)],
               "light_tail", "white")
        xa, xb = sorted((s * 0.66, s * 0.86))
        m.face([(xb, 0.50, Z_R - 0.004), (xa, 0.50, Z_R - 0.004), (xa, 0.60, Z_R - 0.004), (xb, 0.60, Z_R - 0.004)],
               "light_reverse", "white")
    m.face([(0.70, 1.40, Z_R - 0.003), (-0.70, 1.40, Z_R - 0.003), (-0.70, 2.00, Z_R - 0.003), (0.70, 2.00, Z_R - 0.003)],
           "glass_rear", "glass", mat="glass")
    m.tube((0.0, 1.44, Z_R - 0.03), (0.42, 1.86, Z_R - 0.03), 0.008, "body", "black", seg=4)   # 后雨刮
    # 侧滑门导轨（后侧窗下沿）
    for s in (1, -1):
        xa, xb = sorted((s * 0.875, s * 0.895))
        m.box(xa, xb, 1.28, 1.31, -1.90, -0.40, "body", "black")
    # 后视镜（门上、方方的）
    for s, name in ((1, "mirror_left"), (-1, "mirror_right")):
        m.tube((s * 0.86, 1.30, 1.42), (s * 0.96, 1.34, 1.40), 0.014, "body", "black", seg=6)
        xa, xb = sorted((s * 0.94, s * 1.06))
        m.box(xa, xb, 1.26, 1.44, 1.32, 1.44, "body_mirror", {"*": "black"})
        xa2, xb2 = sorted((s * 0.946, s * 1.054))
        m.face([(xb2, 1.27, 1.317), (xa2, 1.27, 1.317), (xa2, 1.43, 1.317), (xb2, 1.43, 1.317)], name, "chrome")
    # 底盘、轮罩内衬
    m.box(-0.66, 0.66, 0.24, 0.30, -1.90, 1.90, "body", "black")
    wheel_wells(m, (ZA, ZB), R, ARCH, TRACK / 2 - 0.20, 0.84, y_floor=0.26, z_lim=(Z_R + 0.15, Z_F - 0.15))


def build_interior(m: Mesh) -> None:
    m.box(-0.84, 0.84, 0.46, 0.52, -1.98, 1.60, "body", "interior")
    for s in (1, -1):                                 # 前排座椅（高坐姿）
        x = s * 0.40
        m.box(x - 0.24, x + 0.24, 0.62, 0.80, 0.62, 1.05, "body", "seat")
        m.box(x - 0.24, x + 0.24, 0.80, 1.42, 0.50, 0.62, "body", "seat")
        m.box(x - 0.12, x + 0.12, 1.42, 1.56, 0.51, 0.61, "body", "seat")
        m.box(x - 0.20, x + 0.20, 0.52, 0.62, 0.66, 1.00, "body", "interior")
    m.box(-0.84, 0.84, 1.05, 1.25, 1.30, 1.58, "body", {"*": "interior", "+y": "black"})   # 仪表台
    m.box(-0.80, 0.80, 0.52, 0.72, -0.60, -0.20, "body", "seat")                           # 后排（折叠小座椅）
    m.box(-0.80, 0.80, 0.72, 1.20, -0.70, -0.60, "body", "seat")
    # 货舱：几箱蜜柑（纸箱 + 顶上一层橙色）
    for x0, z0, n in ((-0.78, -1.95, 3), (0.02, -1.95, 2), (-0.78, -1.40, 2), (0.10, -1.42, 1)):
        for k in range(n):
            y0 = 0.52 + k * 0.30
            m.box(x0, x0 + 0.62, y0, y0 + 0.28, z0, z0 + 0.46, "body", "carton")
        y1 = 0.52 + n * 0.30 - 0.02
        m.box(x0 + 0.05, x0 + 0.57, y1, y1 + 0.03, z0 + 0.05, z0 + 0.41, "body", "orange")
    # 方向盘（右舵 → −X），厢车的方向盘比较平
    cx, cy, cz = -0.40, 1.30, 1.22
    a = math.radians(40)
    axis = (0.0, math.sin(a), -math.cos(a))
    m.tube((cx, cy - 0.26 * axis[1], cz - 0.26 * axis[2]), (cx, cy - 0.03 * axis[1], cz - 0.03 * axis[2]),
           0.03, "body", "black", seg=8)
    m.torus((cx, cy, cz), axis, 0.18, 0.02, "steering_wheel", "rubber", seg=24, tseg=6)
    m.disc((cx, cy + 0.005 * axis[1], cz + 0.005 * axis[2]), axis, 0.06, "steering_wheel", "black", seg=12)
    u = (1.0, 0.0, 0.0)
    w = (0.0, axis[2], -axis[1])
    for ang in (0, 180, 270):
        t = math.radians(ang)
        d = tuple(math.cos(t) * u[i] + math.sin(t) * w[i] for i in range(3))
        m.tube((cx + 0.05 * d[0], cy + 0.05 * d[1], cz + 0.05 * d[2]),
               (cx + 0.17 * d[0], cy + 0.17 * d[1], cz + 0.17 * d[2]), 0.012, "steering_wheel", "rubber", seg=4, caps=False)


def build_body() -> Mesh:
    m = Mesh(REG, ATLAS)
    loft(m, z_samples(), section, classify,
         front_cap=("body", "front", (0, 1, FRONT_BOX[0], FRONT_BOX[1], FRONT_BOX[2], FRONT_BOX[3], False)),
         rear_cap=("body", "rear", (0, 1, REAR_BOX[0], REAR_BOX[1], REAR_BOX[2], REAR_BOX[3], True)))
    build_details(m)
    build_interior(m)
    return m


# ------------------------------------------------------------------ 贴图（涂装）
def _zx(z, w, front_left=True):
    u = (Z_F - z) / (Z_F - Z_R) * w
    return u if front_left else w - u


def _yy(y, h):
    return (SIDE_Y[1] - y) / (SIDE_Y[1] - SIDE_Y[0]) * h


def _cloud(d, cx, cy, s, fill):
    for dx, dy, r in ((0, 0, 1.0), (-1.1, 0.25, 0.75), (1.1, 0.25, 0.8), (-0.45, -0.45, 0.8), (0.55, -0.35, 0.7)):
        d.ellipse([cx + (dx - r) * s, cy + (dy - r) * s, cx + (dx + r) * s, cy + (dy + r) * s], fill=fill)
    d.rectangle([cx - 1.6 * s, cy + 0.2 * s, cx + 1.7 * s, cy + 1.0 * s], fill=fill)


def _mikan(d, cx, cy, r, leaf):
    d.ellipse([cx - r, cy - r * 0.92, cx + r, cy + r * 0.92], fill=(246, 150, 30), outline=(200, 104, 20), width=3)
    d.ellipse([cx - r * 0.45, cy - r * 0.6, cx - r * 0.1, cy - r * 0.3], fill=(252, 196, 110))
    d.polygon([(cx, cy - r * 0.85), (cx + r * 0.9, cy - r * 1.35), (cx + r * 0.25, cy - r * 0.8)], fill=leaf)
    d.ellipse([cx - 4, cy - r * 0.95, cx + 4, cy - r * 0.8], fill=(70, 90, 40))


def side_livery(body, roof, acc, style, w: int, h: int) -> Image.Image:
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    zx = lambda z: _zx(z, w)  # noqa: E731
    yy = lambda y: _yy(y, h)  # noqa: E731
    for i in range(h):
        d.line([(0, i), (w, i)], fill=shade(body, 1.04 - 0.08 * i / h))
    d.rectangle([0, 0, w, yy(BELT + 0.01)], fill=roof)                    # 窗线以上是车顶色
    if style == "express":                                                  # 红色腰带 + 公司名
        d.rectangle([0, yy(1.20), w, yy(1.08)], fill=acc)
        d.rectangle([0, yy(1.04), w, yy(1.02)], fill=acc)
    if style == "cloud":
        for z, y, s in ((0.78, 0.86, 15), (-1.05, 1.06, 12), (-1.62, 1.12, 10)):
            _cloud(d, zx(z), yy(y), s, (250, 250, 250))
    if style == "mikan":
        d.rectangle([0, yy(0.50), w, yy(0.46)], fill=shade(body, 0.8))
    seam = shade(body, 0.55)
    d.line([(zx(1.52), yy(BELT)), (zx(1.52), yy(0.36))], fill=seam, width=2)     # 前门前缝
    d.line([(zx(0.25), yy(BELT)), (zx(0.25), yy(0.36))], fill=seam, width=2)     # 前门后缝 / 滑门前缝
    d.line([(zx(-0.85), yy(BELT)), (zx(-0.85), yy(0.36))], fill=seam, width=2)   # 滑门后缝
    d.line([(zx(1.52), yy(0.36)), (zx(-0.85), yy(0.36))], fill=seam, width=2)
    for z in (0.40, -0.70):
        d.rounded_rectangle([zx(z), yy(1.08), zx(z - 0.14), yy(1.04)], radius=3, fill=(40, 40, 44))
    d.rectangle([0, yy(0.34), w, h], fill=(34, 34, 38))
    return im


def side_text(im: Image.Image, body, roof, acc, style, front_left: bool) -> None:
    w, h = im.size
    d = ImageDraw.Draw(im)
    zx = lambda z: _zx(z, w, front_left)  # noqa: E731
    yy = lambda y: _yy(y, h)  # noqa: E731
    if style == "express":
        d.text((zx(-0.30), yy(0.74)), "樱途快递", font=font(40, 900), fill=acc, anchor="mm")
        d.text((zx(-0.30), yy(0.58)), "SAKURA EXPRESS", font=font(16, 900), fill=acc, anchor="mm")
        _sakura(d, zx(-1.42), yy(1.02), 24, acc)
    elif style == "mikan":
        _mikan(d, zx(-1.40), yy(1.00), 22, acc)
        d.text((zx(-0.30), yy(0.72)), "MIKAN", font=font(34, 900), fill=(250, 250, 248), anchor="mm",
               stroke_width=2, stroke_fill=shade(body, 0.6))
    else:
        ink = shade(body, 0.45) if sum(body) > 450 else (250, 250, 248)
        d.text((zx(-0.30), yy(0.74)), "MIKAN", font=font(30, 900), fill=ink, anchor="mm")
    d.text((zx(0.62), yy(0.42)), "660 TURBO", font=font(12, 800), fill=(220, 222, 226), anchor="mm")


def _sakura(d, cx, cy, r, fill):
    for k in range(5):
        a = math.radians(-90 + 72 * k)
        px, py = cx + r * 0.55 * math.cos(a), cy + r * 0.55 * math.sin(a)
        d.ellipse([px - r * 0.45, py - r * 0.45, px + r * 0.45, py + r * 0.45], fill=fill)
    d.ellipse([cx - r * 0.22, cy - r * 0.22, cx + r * 0.22, cy + r * 0.22], fill=(250, 220, 120))


def draw_atlas(body, roof, acc, style) -> Image.Image:
    im = Image.new("RGB", (ATLAS, ATLAS), (255, 0, 255))
    d = ImageDraw.Draw(im)
    solid = {"paint": body, "roof": roof, "accent": acc, "black": (28, 28, 31), "chrome": (212, 216, 222),
             "steel": (110, 112, 118), "white": (255, 255, 255), "amber": (245, 160, 30), "red": (200, 32, 42),
             "glass": (32, 42, 54), "interior": (70, 70, 74), "seat": (92, 98, 110), "carton": (190, 150, 96),
             "orange": (246, 146, 32), "rubber": (22, 22, 24), "gray": (120, 122, 126)}
    for k, c in solid.items():
        r = REG[k]
        d.rectangle([r.x0, r.y0, r.x1 - 1, r.y1 - 1], fill=c)

    rl, rr = REG["side_l"], REG["side_r"]
    sw, sh = rl.x1 - rl.x0, rl.y1 - rl.y0
    base = side_livery(body, roof, acc, style, sw, sh)
    left = base.copy()
    side_text(left, body, roof, acc, style, True)
    right = base.transpose(Image.FLIP_LEFT_RIGHT)
    side_text(right, body, roof, acc, style, False)
    im.paste(left, (rl.x0, rl.y0))
    im.paste(right, (rr.x0, rr.y0))

    # 顶面：车头一小段是车身色，其余车顶色 + 车顶加强筋
    r = REG["top"]
    tw, th = r.x1 - r.x0, r.y1 - r.y0
    top = Image.new("RGB", (tw, th), body)
    td = ImageDraw.Draw(top)
    tz = lambda z: (Z_F - z) / (Z_F - Z_R) * th  # noqa: E731
    tx = lambda x: (x + TOP_X) / (2 * TOP_X) * tw  # noqa: E731
    td.rectangle([0, tz(Z_CABIN[1]), tw, th], fill=roof)
    for k in range(7):
        z = 0.60 - k * 0.38
        td.rectangle([tx(-0.70), tz(z), tx(0.70), tz(z - 0.03)], fill=shade(roof, 0.86))
    im.paste(top, (r.x0, r.y0))

    # 前脸：「微笑」格栅 + 樱花徽标
    r = REG["front"]
    fw, fh = r.x1 - r.x0, r.y1 - r.y0
    fr = Image.new("RGB", (fw, fh), body)
    fd = ImageDraw.Draw(fr)
    x0, x1, y0, y1 = FRONT_BOX
    fx = lambda x: (x - x0) / (x1 - x0) * fw  # noqa: E731
    fy = lambda y: (y1 - y) / (y1 - y0) * fh  # noqa: E731
    fd.chord([fx(-0.34), fy(0.86), fx(0.34), fy(0.52)], 15, 165, fill=(34, 34, 38))
    fd.chord([fx(-0.30), fy(0.84), fx(0.30), fy(0.56)], 15, 165, fill=(60, 62, 66))
    fd.ellipse([fx(-0.06), fy(0.86), fx(0.06), fy(0.74)], fill=(236, 150, 176), outline=(250, 250, 250), width=3)
    im.paste(fr, (r.x0, r.y0))

    # 车尾：上半是尾门玻璃（深色，外面还有一层玻璃面），下半车身色 + 车名
    r = REG["rear"]
    bw, bh = r.x1 - r.x0, r.y1 - r.y0
    br = Image.new("RGB", (bw, bh), body)
    bd = ImageDraw.Draw(br)
    x0, x1, y0, y1 = REAR_BOX
    bx = lambda x: (x1 - x) / (x1 - x0) * bw  # noqa: E731
    by = lambda y: (y1 - y) / (y1 - y0) * bh  # noqa: E731
    bd.rectangle([0, 0, bw, by(BELT + 0.12)], fill=roof)
    bd.rounded_rectangle([bx(0.72), by(2.02), bx(-0.72), by(1.38)], radius=14, fill=(30, 38, 50))
    for xa, xb in ((0.64, 0.88), (-0.88, -0.64)):
        bd.rectangle([bx(xb), by(1.18), bx(xa), by(0.48)], fill=(30, 30, 34))
    bd.rectangle([bx(0.28), by(0.98), bx(-0.28), by(0.76)], fill=shade(body, 0.8))
    ink = shade(body, 0.45) if sum(body) > 450 else (250, 250, 248)
    bd.text((bx(0.0), by(1.16)), "MIKAN", font=font(30, 900), fill=ink, anchor="mm")
    bd.rectangle([0, by(0.46), bw, bh], fill=(34, 34, 38))
    im.paste(br, (r.x0, r.y0))
    return im


# ------------------------------------------------------------------ 车型描述（build.py 读取）
CAR_ID = "mikan"
NAMES = {"zh_cn": "蜜柑 厢式轻自动车", "en_us": "Mikan Kei Van", "ja_jp": "蜜柑 軽バン"}
CATALOG = {"type": {"zh_cn": "厢式轻自动车", "en_us": "Kei van", "ja_jp": "軽バン"},
           "drive": "FF", "engine": {"zh_cn": "660cc 三缸涡轮", "en_us": "660 cc I3 turbo", "ja_jp": "660cc 3気筒ターボ"},
           "power_ps": 64, "class": "D", "price": 6000}


def looks(ns: str) -> dict:
    return {
        "_comment": "蜜柑 MIKAN 厢式轻自动车（樱途原创）。网格按实车 ×1.2 建，轴距与诸元一致。",
        "designRideHeight": round(RIDE, 4),
        "seat": [0.40, -0.14, -0.84],
        "shadowRadius": 1.3,
        "sounds": {"engine": {"type": "i4", "pitch": 1.36, "load": 0.95}, "turbo": {"pitch": 1.3}, "shift": {"pitch": 1.1}},
    }


def spec(ns: str) -> dict:
    return {
        "_comment": "660cc 三缸涡轮（64 PS）、前驱、4 挡自动、软悬挂、车身高，过弯会明显侧倾。转弯半径很小，窄路王者。",
        "order": 70,
        "values": {
            "wheel_base": WB, "track_width": TRACK, "wheel_radius": R,
            "mass": 920.0, "weight_distribution": 0.58,
            "stroke": STROKE, "static_sag": SAG, "body_clearance": 0.18,
            "front_anti_roll": 1400.0, "rear_anti_roll": 700.0,
            "front_bump_damping": 0.4, "front_rebound_damping": 0.75, "rear_bump_damping": 0.4, "rear_rebound_damping": 0.75,
            "friction": 0.92, "tire_falloff": 0.08,
            "peak_torque": 70.0, "peak_torque_rpm": 3000.0, "peak_power_rpm": 6000.0, "idle_rpm": 850.0, "redline_rpm": 7000.0,
            "engine_inertia": 0.08, "engine_brake": 30.0,
            "gear_count": 4, "first_gear": 3.6, "top_gear": 0.95, "shift_time": 0.40,
            "drive_layout": 0,
            "abs": 0.7, "traction_control": 0.7, "rolling_resistance": 0.17, "drag_area": 1.35,
            "_comment_steer": "最大转角 40° = 0.70 rad",
            "max_steer": 0.70, "steer_rate": 0.30,
        },
        "default_parts": {
            "wheel": f"{ns}:steel_wheel_white",
            "tire": {"part": "kurumamod:tire_normal", "removable": True},
            "turbo": {"part": "kurumamod:turbo_stock", "removable": True},
            "plate": {"part": "kurumamod:plate_jp_kei", "removable": True},
        },
    }


def paint_textures():
    return [(pid, {"zh_cn": zh, "en_us": en, "ja_jp": ja}, body, draw_atlas(body, roof, acc, style))
            for pid, zh, en, ja, body, roof, acc, style in PAINTS]


def preview_wheels() -> dict:
    return {"wheelbase": WB, "track": TRACK, "radius": R, "wheel": "steel_wheel", "wheel_tex": "steel_wheel_white"}
