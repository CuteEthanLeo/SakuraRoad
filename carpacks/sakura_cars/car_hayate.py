"""疾风 HAYATE 拉力掀背（樱途原创）：三门小型掀背、宽轮眉、引擎盖进气口、车顶扰流和进气、前置四灯拉力灯架、
铝护底、挡泥板、防滚架。2.0 涡轮四驱。按实车比例 ×1.2（与 Kuruma 自带车一致）。

坐标：+Z 车头、+Y 上、+X 车左；原点在地面、前后轴中点。
"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

from lib import ATLAS, Mesh, Region, font, lerp, loft, mix, shade, smooth, std_section

# ------------------------------------------------------------------ 尺寸（米）
WB = 3.06                    # 实车 2.55 m × 1.2
ZA, ZB = WB / 2, -WB / 2     # 前轴 +1.53，后轴 −1.53
R = 0.39                     # 砂石胎（15 寸轮毂 + 高胎壁）
TRACK = 1.84
Z_F, Z_R = 2.55, -2.37       # 车长 4.92
ARCH = 0.47
STROKE, SAG = 0.32, 0.46
RIDE = STROKE * (1 - SAG) + R
Z_WS0, Z_WS1 = -0.04, 0.80   # 风挡玻璃（顶面）
Z_HG0, Z_HG1 = -2.14, -1.62  # 尾门玻璃
WIN_FRONT = (-0.56, 0.70)    # 车门窗
WIN_REAR = (-1.40, -0.70)    # 后三角窗

REG = {  # 贴图集（1024²）：第一行是 64 px 的纯色块，下面是平面投影区
    "paint": Region(0, 0, 64, 64), "stripe": Region(64, 0, 128, 64), "stripe2": Region(128, 0, 192, 64),
    "black": Region(192, 0, 256, 64), "chrome": Region(256, 0, 320, 64), "steel": Region(320, 0, 384, 64),
    "white": Region(384, 0, 448, 64), "amber": Region(448, 0, 512, 64), "red": Region(512, 0, 576, 64),
    "glass": Region(576, 0, 640, 64), "interior": Region(640, 0, 704, 64), "seat": Region(704, 0, 768, 64),
    "cage": Region(768, 0, 832, 64), "mudflap": Region(832, 0, 896, 64), "rubber": Region(896, 0, 960, 64),
    "skid": Region(960, 0, 1024, 64),
    "top": Region(0, 128, 256, 1024), "side_l": Region(256, 128, 1024, 384), "side_r": Region(256, 384, 1024, 640),
    "front": Region(256, 640, 640, 1024), "rear": Region(640, 640, 1024, 1024),
}
TOP_X = 1.08
SIDE_Y = (0.24, 1.76)
FRONT_BOX = (-0.92, 0.92, 0.28, 0.88)
REAR_BOX = (-0.92, 0.92, 0.28, 1.12)

PAINTS = [  # (id, 中文, 英文, 日文, 车身色, 主条纹, 副条纹)
    ("sakura", "樱白", "Sakura White", "さくらホワイト", (240, 240, 236), (232, 96, 140), (200, 30, 50)),
    ("gunjo", "群青金", "Ultramarine & Gold", "群青ゴールド", (28, 60, 140), (214, 168, 60), (240, 240, 240)),
    ("kuro", "黑橙", "Black & Orange", "ブラックオレンジ", (26, 26, 30), (240, 120, 30), (250, 250, 250)),
    ("lemon", "柠檬黄", "Lemon Yellow", "レモンイエロー", (236, 206, 40), (25, 25, 28), (200, 30, 50)),
    ("matcha", "抹茶", "Matcha", "抹茶", (88, 124, 64), (240, 240, 236), (214, 168, 60)),
]


# ------------------------------------------------------------------ 车身轮廓
def y_top(z: float) -> float:
    if z >= 2.49:
        return 0.86 + 0.04 * (Z_F - z) / 0.06
    if z >= 0.82:
        t = (2.49 - z) / (2.49 - 0.82)
        return 0.90 + 0.16 * (1 - (1 - t) ** 2)
    if z >= -0.06:
        t = (0.82 - z) / 0.88
        return 1.06 + 0.60 * (1 - (1 - t) ** 1.3)
    if z >= -0.32:
        return 1.66 + 0.06 * smooth((-0.06 - z) / 0.26)
    if z >= -1.40:
        return 1.72
    if z >= -1.58:
        return 1.72 - 0.04 * smooth((-1.40 - z) / 0.18)
    if z >= -2.18:
        t = (-1.58 - z) / 0.60
        return 1.68 - 0.58 * t ** 1.15
    return 1.10 - 0.06 * (-2.18 - z) / 0.19


def y_bottom(z: float) -> float:
    y = 0.26
    if z > 2.40:
        y += 0.06 * (z - 2.40) / 0.15
    if z < -2.25:
        y += 0.06 * (-2.25 - z) / 0.12
    for a in (ZA, ZB):
        d = z - a
        if abs(d) < ARCH:
            y = max(y, R + math.sqrt(ARCH * ARCH - d * d))
    return y


def half_width(z: float) -> float:
    w = 0.99 + max(0.07 * smooth(1 - abs(z - a) / 0.75) for a in (ZA, ZB))
    if z > 2.30:
        w -= 0.10 * ((z - 2.30) / 0.25) ** 2
    if z < -2.20:
        w -= 0.05 * ((-2.20 - z) / 0.17) ** 2
    return w


def roof_width(z: float, W: float) -> float:
    cabin = 0.80
    if z > 0.82:
        return lerp(cabin, W - 0.05, smooth((z - 0.82) / 0.18))
    if z < -2.18:
        return lerp(cabin, W - 0.06, smooth((-2.18 - z) / 0.10))
    return cabin


def section(z: float):
    W = half_width(z)
    belt = 1.12 + 0.05 * smooth(-z / 2.2)
    rc = lerp(0.07, 0.10, smooth((1.0 - z) / 0.2))
    return std_section(y_top(z), y_bottom(z), W, roof_width(z, W), belt, 0.78, rc, win_gap=0.06)


def z_samples() -> list[float]:
    zs = {Z_F, 2.49, 0.82, 1.00, -0.04, -0.06, -0.32, -1.40, -1.58, -2.18, -2.14, -1.62, Z_R,
          WIN_FRONT[0], WIN_FRONT[1], WIN_REAR[0], WIN_REAR[1], 2.30, -2.20}
    z = Z_F
    while z > Z_R:
        zs.add(round(z, 4))
        z -= 0.06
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
        if Z_HG0 <= zm <= Z_HG1:
            return "glass_rear", "glass", None, "glass"
        return "body", "top", top_planar, "body"
    if tag == "side_win" and (WIN_FRONT[0] <= zm <= WIN_FRONT[1] or WIN_REAR[0] <= zm <= WIN_REAR[1]):
        return "glass_side", "glass", None, "glass"
    if tag == "bottom":
        return "body", "black", None, "body"
    if tag == "corner":
        return "body", "paint", None, "body"
    return "body", side, side_planar, "body"


# ------------------------------------------------------------------ 部件
def build_details(m: Mesh) -> None:
    # 主大灯（前脸上角，朝 +Z）
    for s in (1, -1):
        xa, xb = sorted((s * 0.40, s * 0.80))
        m.face([(xb, 0.68, Z_F + 0.004), (xb, 0.81, Z_F + 0.004), (xa, 0.81, Z_F + 0.004), (xa, 0.68, Z_F + 0.004)],
               "light_head", "white")
        m.box(xa, xb, 0.60, 0.64, Z_F - 0.01, Z_F + 0.008, "body", "amber")  # 转向灯
    # 拉力灯架：横梁 + 四个灯筒 + 灯罩（都算大灯）
    m.box(-0.64, 0.64, 0.53, 0.57, Z_F - 0.02, Z_F + 0.09, "body", "black")
    for x in (-0.52, -0.20, 0.20, 0.52):
        m.tube((x, 0.63, Z_F + 0.02), (x, 0.63, Z_F + 0.12), 0.088, "body", "black", seg=14)
        m.disc((x, 0.63, Z_F + 0.124), (0, 0, 1), 0.074, "light_head", "white", seg=14)
        m.box(x - 0.012, x + 0.012, 0.545, 0.60, Z_F + 0.04, Z_F + 0.07, "body", "black")
    # 铝护底
    m.box(-0.80, 0.80, 0.20, 0.25, 2.10, Z_F + 0.02, "body", "skid")
    # 引擎盖进气口（开口朝前）
    yh = y_top(1.30)
    m.box(-0.24, 0.24, yh - 0.04, y_top(1.78) + 0.07, 1.30, 1.78, "body", {"*": "paint", "+z": "black"})
    # 车顶进气、扰流
    m.box(-0.14, 0.14, 1.715, 1.755, -0.55, -0.30, "body", {"*": "black", "+y": "black"})
    m.box(-0.80, 0.80, 1.70, 1.77, -1.70, -1.44, "body", "paint")
    for s in (1, -1):
        xa, xb = sorted((s * 0.78, s * 0.81))
        m.box(xa, xb, 1.66, 1.80, -1.72, -1.42, "body", "black")
    # 挡泥板（每个轮子后面）
    for a in (ZA, ZB):
        for s in (1, -1):
            xa, xb = sorted((s * 0.84, s * 1.02))
            m.box(xa, xb, 0.14, 0.47, a - 0.575, a - 0.56, "body", "mudflap")
    # 后视镜
    for s, name in ((1, "mirror_left"), (-1, "mirror_right")):
        m.tube((s * 0.97, 1.15, 0.67), (s * 1.08, 1.20, 0.68), 0.014, "body", "black", seg=6)
        xa, xb = sorted((s * 1.06, s * 1.19))
        m.box(xa, xb, 1.13, 1.28, 0.62, 0.73, "body_mirror", {"*": "paint", "-z": "black"})
        xa2, xb2 = sorted((s * 1.067, s * 1.183))
        m.face([(xb2, 1.14, 0.617), (xa2, 1.14, 0.617), (xa2, 1.27, 0.617), (xb2, 1.27, 0.617)], name, "chrome")
    # 尾灯、倒车灯（尾部平面，朝 −Z）
    for s in (1, -1):
        xa, xb = sorted((s * 0.56, s * 0.84))
        m.face([(xb, 0.86, Z_R - 0.004), (xa, 0.86, Z_R - 0.004), (xa, 0.98, Z_R - 0.004), (xb, 0.98, Z_R - 0.004)],
               "light_tail", "white")
        xa, xb = sorted((s * 0.42, s * 0.54))
        m.face([(xb, 0.90, Z_R - 0.004), (xa, 0.90, Z_R - 0.004), (xa, 0.98, Z_R - 0.004), (xb, 0.98, Z_R - 0.004)],
               "light_reverse", "white")
    # 排气（右侧）
    m.tube((-0.55, 0.33, Z_R + 0.12), (-0.55, 0.33, Z_R - 0.09), 0.048, "body", "chrome", seg=12)
    m.disc((-0.55, 0.33, Z_R - 0.091), (0, 0, -1), 0.038, "body", "black", seg=12)
    # 底盘大致轮廓（从侧面能看到的部分）
    m.box(-0.70, 0.70, 0.24, 0.30, -2.00, 2.10, "body", "black")


def build_interior(m: Mesh) -> None:
    m.box(-0.92, 0.92, 0.30, 0.36, -1.95, 1.00, "body", "interior")
    for s in (1, -1):  # 赛车桶椅
        x = s * 0.42
        m.box(x - 0.24, x + 0.24, 0.36, 0.48, -0.20, 0.24, "body", "seat")
        m.box(x - 0.25, x + 0.25, 0.48, 1.22, -0.34, -0.20, "body", "seat")
        m.box(x - 0.25, x - 0.19, 0.42, 1.10, -0.34, 0.10, "body", "seat")
        m.box(x + 0.19, x + 0.25, 0.42, 1.10, -0.34, 0.10, "body", "seat")
    m.box(-0.92, 0.92, 0.86, 1.04, 0.70, 1.00, "body", {"*": "interior", "+y": "black"})  # 仪表台
    # 方向盘（右舵 → −X）：麂皮小径方向盘
    cx, cy, cz = -0.42, 0.98, 0.62
    a = math.radians(22)
    axis = (0.0, math.sin(a), -math.cos(a))
    m.tube((cx, cy - 0.28 * axis[1], cz - 0.28 * axis[2]), (cx, cy - 0.03 * axis[1], cz - 0.03 * axis[2]),
           0.03, "body", "black", seg=8)
    m.torus((cx, cy, cz), axis, 0.17, 0.02, "steering_wheel", "rubber", seg=24, tseg=6)
    m.disc((cx, cy + 0.005 * axis[1], cz + 0.005 * axis[2]), axis, 0.05, "steering_wheel", "black", seg=12)
    u = (1.0, 0.0, 0.0)
    w = (0.0, axis[2], -axis[1])
    for ang in (0, 180, 270):
        t = math.radians(ang)
        d = tuple(math.cos(t) * u[i] + math.sin(t) * w[i] for i in range(3))
        m.tube((cx + 0.045 * d[0], cy + 0.045 * d[1], cz + 0.045 * d[2]),
               (cx + 0.16 * d[0], cy + 0.16 * d[1], cz + 0.16 * d[2]), 0.012, "steering_wheel", "rubber", seg=4, caps=False)
    # 防滚架：主环、A 柱管、车顶纵管、斜撑、后撑
    r = 0.022
    zm = -0.42
    top = 1.62
    for s in (1, -1):
        m.tube((s * 0.74, 0.36, zm), (s * 0.70, top, zm), r, "body", "cage", seg=8)
        m.tube((s * 0.70, top, zm), (s * 0.66, 1.58, -0.02), r, "body", "cage", seg=8)
        m.tube((s * 0.66, 1.58, -0.02), (s * 0.78, 0.90, 0.70), r, "body", "cage", seg=8)
        m.tube((s * 0.70, top, zm), (s * 0.66, 1.08, -1.80), r, "body", "cage", seg=8)
    m.tube((-0.70, top, zm), (0.70, top, zm), r, "body", "cage", seg=8)
    m.tube((0.72, 0.40, zm), (-0.70, top - 0.02, zm), r, "body", "cage", seg=8)


def build_body() -> Mesh:
    m = Mesh(REG, ATLAS)
    loft(m, z_samples(), section, classify,
         front_cap=("body", "front", (0, 1, FRONT_BOX[0], FRONT_BOX[1], FRONT_BOX[2], FRONT_BOX[3], False)),
         rear_cap=("body", "rear", (0, 1, REAR_BOX[0], REAR_BOX[1], REAR_BOX[2], REAR_BOX[3], True)))
    build_details(m)
    build_interior(m)
    return m


# ------------------------------------------------------------------ 贴图（涂装）
def _band(d, pts, fill):
    d.polygon(pts, fill=fill)


def side_livery(body, st, st2, w: int, h: int) -> Image.Image:
    """车身侧面（车头在左）：基色、车门缝、上半部熏黑、斜向双色条纹。不画文字（文字分左右单独画）。"""
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    L = Z_F - Z_R
    zx = lambda z: (Z_F - z) / L * w  # noqa: E731
    yy = lambda y: (SIDE_Y[1] - y) / (SIDE_Y[1] - SIDE_Y[0]) * h  # noqa: E731
    for i in range(h):
        d.line([(0, i), (w, i)], fill=shade(body, 1.05 - 0.12 * i / h))
    # 条纹：从前轮眉下方斜扫到后侧窗下沿
    def band(off, thick, color):
        p = [(zx(2.35), yy(0.42 + off)), (zx(2.35), yy(0.42 + off + thick)),
             (zx(-1.75), yy(1.05 + off + thick)), (zx(-1.75), yy(1.05 + off))]
        d.polygon(p, fill=color)
    band(0.00, 0.12, st)
    band(0.15, 0.04, st2)
    band(-0.07, 0.03, st2)
    # 腰线以上熏黑（A/B/C 柱）
    d.rectangle([0, 0, w, yy(1.13)], fill=(22, 22, 25))
    seam = shade(body, 0.45)
    d.line([(zx(0.78), yy(1.12)), (zx(0.78), yy(0.36))], fill=seam, width=2)
    d.line([(zx(-0.62), yy(1.14)), (zx(-0.62), yy(0.36))], fill=seam, width=2)
    d.line([(zx(0.78), yy(0.36)), (zx(-0.62), yy(0.36))], fill=seam, width=2)
    d.rounded_rectangle([zx(-0.40), yy(1.05), zx(-0.52), yy(1.01)], radius=3, fill=(30, 30, 34))
    d.rectangle([0, yy(0.30), w, h], fill=(26, 26, 30))  # 侧裙
    # 车门号码牌底（白圆）
    cx, cy, r = zx(0.08), yy(0.76), (yy(0.60) - yy(0.76))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(250, 250, 248), outline=(20, 20, 22), width=4)
    return im


def side_text(im: Image.Image, front_left: bool) -> None:
    w, h = im.size
    d = ImageDraw.Draw(im)
    L = Z_F - Z_R

    def zx(z):
        u = (Z_F - z) / L * w
        return u if front_left else w - u

    yy = lambda y: (SIDE_Y[1] - y) / (SIDE_Y[1] - SIDE_Y[0]) * h  # noqa: E731
    d.text((zx(0.08), yy(0.76)), "07", font=font(56, 900), fill=(20, 20, 22), anchor="mm")
    # 车门下沿：赞助商式字样（都是樱途自己的名字）
    d.text((zx(0.08), yy(0.45)), "SAKURA ROAD", font=font(24, 900), fill=(250, 250, 248), anchor="mm",
           stroke_width=2, stroke_fill=(20, 20, 22))


def draw_atlas(body, st, st2) -> Image.Image:
    im = Image.new("RGB", (ATLAS, ATLAS), (255, 0, 255))
    d = ImageDraw.Draw(im)
    solid = {"paint": body, "stripe": st, "stripe2": st2, "black": (24, 24, 27), "chrome": (210, 214, 219),
             "steel": (45, 47, 50), "white": (255, 255, 255), "amber": (245, 166, 35), "red": (200, 32, 42),
             "glass": (36, 46, 58), "interior": (46, 47, 52), "seat": (34, 36, 44), "cage": (150, 156, 164),
             "mudflap": st if st != (25, 25, 28) else st2, "rubber": (22, 22, 24), "skid": (176, 180, 186)}
    for k, c in solid.items():
        r = REG[k]
        d.rectangle([r.x0, r.y0, r.x1 - 1, r.y1 - 1], fill=c)

    # 侧面：左（车头在左）与右（镜像，车头在右），文字分别正向画
    rl, rr = REG["side_l"], REG["side_r"]
    sw, sh = rl.x1 - rl.x0, rl.y1 - rl.y0
    base = side_livery(body, st, st2, sw, sh)
    left = base.copy()
    side_text(left, True)
    right = base.transpose(Image.FLIP_LEFT_RIGHT)
    side_text(right, False)
    im.paste(left, (rl.x0, rl.y0))
    im.paste(right, (rr.x0, rr.y0))

    # 顶面（u = x，v = z：车头在上）：中央双条纹贯穿引擎盖—车顶—尾门
    r = REG["top"]
    tw, th = r.x1 - r.x0, r.y1 - r.y0
    top = Image.new("RGB", (tw, th), body)
    td = ImageDraw.Draw(top)
    tx = lambda x: (x + TOP_X) / (2 * TOP_X) * tw  # noqa: E731
    for x0, x1, c in ((-0.30, -0.10, st), (0.10, 0.30, st), (-0.33, -0.30, st2), (0.30, 0.33, st2)):
        td.rectangle([tx(x0), 0, tx(x1), th], fill=c)
    im.paste(top, (r.x0, r.y0))

    # 前脸（u = x，v = y：0.88 在上）
    r = REG["front"]
    fw, fh = r.x1 - r.x0, r.y1 - r.y0
    fr = Image.new("RGB", (fw, fh), body)
    fd = ImageDraw.Draw(fr)
    x0, x1, y0, y1 = FRONT_BOX
    fx = lambda x: (x - x0) / (x1 - x0) * fw  # noqa: E731
    fy = lambda y: (y1 - y) / (y1 - y0) * fh  # noqa: E731
    for xa, xb, c in ((-0.30, -0.10, st), (0.10, 0.30, st)):
        fd.rectangle([fx(xa), 0, fx(xb), fy(0.80)], fill=c)
    fd.polygon([(fx(-0.40), fy(0.80)), (fx(0.40), fy(0.80)), (fx(0.32), fy(0.56)), (fx(-0.32), fy(0.56))], fill=(20, 20, 23))
    for k in range(6):
        y = 0.77 - k * 0.04
        fd.line([(fx(-0.36), fy(y)), (fx(0.36), fy(y))], fill=(52, 54, 60), width=3)
    fd.rounded_rectangle([fx(-0.66), fy(0.50), fx(0.66), fy(0.32)], radius=12, fill=(20, 20, 23))
    for xs in (-0.80, 0.80):
        fd.rectangle([fx(xs - 0.05), fy(0.84), fx(xs + 0.05), fy(0.66)], fill=(28, 28, 32))
    for xa, xb in ((-0.82, -0.38), (0.38, 0.82)):
        fd.rectangle([fx(xa), fy(0.83), fx(xb), fy(0.66)], fill=(30, 30, 34))
    fd.text((fx(0.0), fy(0.70)), "HAYATE", font=font(26, 900), fill=(232, 234, 238), anchor="mm")
    im.paste(fr, (r.x0, r.y0))

    # 车尾（翻转 u：从后面看车的左侧在右）
    r = REG["rear"]
    bw, bh = r.x1 - r.x0, r.y1 - r.y0
    br = Image.new("RGB", (bw, bh), body)
    bd = ImageDraw.Draw(br)
    x0, x1, y0, y1 = REAR_BOX
    bx = lambda x: (x1 - x) / (x1 - x0) * bw  # noqa: E731
    by = lambda y: (y1 - y) / (y1 - y0) * bh  # noqa: E731
    for xa, xb, c in ((-0.30, -0.10, st), (0.10, 0.30, st)):
        bd.rectangle([bx(xb), 0, bx(xa), by(0.84)], fill=c)
    for xa, xb in ((0.40, 0.88), (-0.88, -0.40)):
        bd.rectangle([bx(xb), by(1.02), bx(xa), by(0.84)], fill=(28, 28, 32))
    bd.text((bx(0.0), by(0.93)), "HAYATE", font=font(28, 900), fill=shade(body, 0.55) if sum(body) > 300 else (230, 230, 230),
            anchor="mm")
    bd.rectangle([0, by(0.40), bw, bh], fill=(22, 22, 25))
    for k in range(5):
        xx = -0.5 + k * 0.25
        bd.rectangle([bx(xx + 0.02), by(0.40), bx(xx - 0.02), by(0.30)], fill=(60, 62, 68))
    im.paste(br, (r.x0, r.y0))
    return im


# ------------------------------------------------------------------ 车型描述（build.py 读取）
CAR_ID = "hayate"
NAMES = {"zh_cn": "疾风 拉力掀背", "en_us": "Hayate Rally Hatch", "ja_jp": "疾風 ラリーハッチ"}
CATALOG = {"type": {"zh_cn": "拉力掀背", "en_us": "Rally hatchback", "ja_jp": "ラリーハッチバック"},
           "drive": "AWD", "engine": {"zh_cn": "2.0 四缸涡轮", "en_us": "2.0 L I4 turbo", "ja_jp": "2.0L 直4ターボ"},
           "power_ps": 260, "class": "A", "price": 38000}


def looks(ns: str) -> dict:
    return {
        "_comment": "疾风 HAYATE 拉力掀背（樱途原创）。网格按实车 ×1.2 建，轴距与诸元一致。",
        "designRideHeight": round(RIDE, 4),
        "seat": [0.42, -0.45, -0.05],
        "shadowRadius": 1.5,
        "sounds": {"engine": {"type": "i4_turbo", "pitch": 1.06, "load": 1.15}, "turbo": {"pitch": 1.1}},
    }


def spec(ns: str) -> dict:
    return {
        "_comment": "2.0 涡轮四驱拉力车：长行程软悬挂、前后限滑、近比 6 挡。默认装砂石胎，跑柏油请在改装里换普通胎。",
        "order": 20,
        "values": {
            "wheel_base": WB, "track_width": TRACK, "wheel_radius": R,
            "mass": 1250.0, "weight_distribution": 0.58,
            "stroke": STROKE, "static_sag": SAG, "body_clearance": 0.30,
            "front_anti_roll": 3500.0, "rear_anti_roll": 2500.0,
            "front_bump_damping": 0.55, "front_rebound_damping": 1.0, "rear_bump_damping": 0.55, "rear_rebound_damping": 1.0,
            "friction": 1.0, "tire_falloff": 0.05,
            "peak_torque": 260.0, "peak_torque_rpm": 4000.0, "peak_power_rpm": 6300.0, "idle_rpm": 900.0, "redline_rpm": 7600.0,
            "engine_inertia": 0.18, "engine_brake": 70.0,
            "gear_count": 6, "first_gear": 3.4, "top_gear": 0.82, "shift_time": 0.18,
            "drive_layout": 2, "torque_split": 0.55, "center_diff_lock": 0.35, "diff_lock_ratio": 0.35, "diff_preload": 60.0,
            "abs": 0.3, "traction_control": 0.5, "rolling_resistance": 0.15,
            "drag_area": 0.78, "front_downforce": 0.08, "rear_downforce": 0.18,
            "_comment_steer": "最大转角 38° = 0.663 rad",
            "max_steer": 0.663, "steer_rate": 0.18,
        },
        "default_parts": {
            "wheel": f"{ns}:rally_wheel_white",
            "tire": {"part": "kurumamod:tire_dirt", "removable": True},
            "turbo": {"part": "kurumamod:turbo_stock", "removable": True},
            "blowoff": {"part": "kurumamod:blowoff_atmospheric", "removable": True},
            "plate": {"part": "kurumamod:plate_jp_private", "removable": True},
        },
    }


def paint_textures():
    return [(pid, {"zh_cn": zh, "en_us": en, "ja_jp": ja}, body, draw_atlas(body, st, st2))
            for pid, zh, en, ja, body, st, st2 in PAINTS]


def preview_wheels() -> dict:
    return {"wheelbase": WB, "track": TRACK, "radius": R, "wheel": "rally_wheel", "wheel_tex": "rally_wheel_white"}
