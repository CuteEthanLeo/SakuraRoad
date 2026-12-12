"""都 MIYAKO 出租车（樱途原创）：方正的四门三厢轿车，日式出租车的标志性配置——车顶「行灯」顶灯、
翼子板后视镜、仪表台上的「空車」牌、白色蕾丝座套、电镀格栅和保险杠、绿色营运牌照。1.8 LPG + 后驱 + 4 挡自动。
按实车比例 ×1.2（与 Kuruma 自带车一致）。坐标：+Z 车头、+Y 上、+X 车左；原点在地面、前后轴中点。
"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

from lib import ATLAS, Mesh, Region, font, lerp, loft, mix, shade, smooth, std_section

# ------------------------------------------------------------------ 尺寸（米）
WB = 3.22                    # 实车 2.68 m × 1.2
ZA, ZB = WB / 2, -WB / 2
R = 0.38
TRACK = 1.74
Z_F, Z_R = 2.69, -2.95       # 车长 5.64
ARCH = 0.45
STROKE, SAG = 0.26, 0.42
RIDE = STROKE * (1 - SAG) + R
Z_WS0, Z_WS1 = 0.17, 1.03    # 风挡
Z_RG0, Z_RG1 = -1.93, -1.30  # 后窗
WIN_FRONT = (-0.30, 0.95)
WIN_REAR = (-1.20, -0.42)
Z_CABIN = (-1.98, 1.05)      # 驾驶舱（车顶色）范围
BELT = 1.13

REG = {
    "paint": Region(0, 0, 64, 64), "paint2": Region(64, 0, 128, 64), "stripe": Region(128, 0, 192, 64),
    "black": Region(192, 0, 256, 64), "chrome": Region(256, 0, 320, 64), "steel": Region(320, 0, 384, 64),
    "white": Region(384, 0, 448, 64), "amber": Region(448, 0, 512, 64), "red": Region(512, 0, 576, 64),
    "glass": Region(576, 0, 640, 64), "interior": Region(640, 0, 704, 64), "seat": Region(704, 0, 768, 64),
    "lace": Region(768, 0, 832, 64), "rubber": Region(832, 0, 896, 64), "meter": Region(896, 0, 960, 64),
    "top": Region(0, 128, 256, 1024), "side_l": Region(256, 128, 1024, 384), "side_r": Region(256, 384, 1024, 640),
    "front": Region(256, 640, 640, 896), "rear": Region(640, 640, 1024, 896),
    "sign": Region(256, 896, 640, 1024), "kusha": Region(640, 896, 832, 1024),
}
TOP_X = 1.04
SIDE_Y = (0.26, 1.80)
FRONT_BOX = (-0.98, 0.98, 0.30, 0.92)
REAR_BOX = (-0.98, 0.98, 0.30, 1.10)

PAINTS = [  # (id, 中文, 英文, 日文, 车身色, 车顶/上半色, 腰线条纹, 公司名)
    ("sakura_kotsu", "樱途交通·黄", "Sakura Kotsu (Yellow)", "さくら交通・黄", (238, 194, 42), (238, 194, 42), (34, 104, 66), "樱途交通"),
    ("miyako_green", "都交通·绿白", "Miyako Kotsu (Green/White)", "都交通・緑白", (34, 104, 72), (236, 236, 230), (214, 168, 60), "都交通"),
    ("hire_black", "黑色包车", "Black Hire", "黒塗りハイヤー", (20, 20, 24), (20, 20, 24), (190, 160, 90), "樱途包车"),
    ("sora_blue", "天空出租·蓝白", "Sora Taxi (Blue/White)", "そらタクシー・青白", (38, 88, 168), (236, 236, 232), (236, 236, 232), "天空出租"),
    ("sakura_pink", "樱花出租·粉白", "Sakura Taxi (Pink/White)", "さくらタクシー・桃白", (236, 150, 176), (240, 240, 236), (200, 40, 80), "樱花出租"),
]


# ------------------------------------------------------------------ 车身轮廓（方正三厢）
def y_top(z: float) -> float:
    if z >= 2.62:
        return 0.90 + 0.02 * (Z_F - z) / 0.07
    if z >= 1.05:
        t = (2.62 - z) / (2.62 - 1.05)
        return 0.92 + 0.12 * (1 - (1 - t) ** 2)
    if z >= 0.15:
        t = (1.05 - z) / 0.90
        return 1.04 + 0.66 * (1 - (1 - t) ** 1.2)
    if z >= -0.05:
        return 1.70 + 0.06 * smooth((0.15 - z) / 0.20)
    if z >= -1.25:
        return 1.76
    if z >= -1.30:
        return 1.76 - 0.01 * (-1.25 - z) / 0.05
    if z >= -1.95:
        t = (-1.30 - z) / 0.65
        return 1.75 - 0.59 * t ** 1.1
    if z >= -2.85:
        return 1.16 - 0.04 * (-1.95 - z) / 0.90
    return 1.12 - 0.04 * (-2.85 - z) / 0.10


def y_bottom(z: float) -> float:
    y = 0.30
    if z > 2.55:
        y += 0.06 * (z - 2.55) / 0.14
    if z < -2.80:
        y += 0.06 * (-2.80 - z) / 0.15
    for a in (ZA, ZB):
        d = z - a
        if abs(d) < ARCH:
            y = max(y, R + math.sqrt(ARCH * ARCH - d * d))
    return y


def half_width(z: float) -> float:
    w = 1.00
    if z > 2.45:
        w -= 0.07 * ((z - 2.45) / 0.24) ** 2
    if z < -2.70:
        w -= 0.05 * ((-2.70 - z) / 0.25) ** 2
    return w


def roof_width(z: float, W: float) -> float:
    cabin = 0.86
    if z > 1.05:
        return lerp(cabin, W - 0.04, smooth((z - 1.05) / 0.15))
    if z < -1.95:
        return lerp(cabin, W - 0.04, smooth((-1.95 - z) / 0.12))
    return cabin


def section(z: float):
    W = half_width(z)
    rc = 0.06 if (z > 1.05 or z < -1.95) else 0.08
    return std_section(y_top(z), y_bottom(z), W, roof_width(z, W), BELT, 0.80, rc, win_gap=0.06)


def z_samples() -> list[float]:
    zs = {Z_F, 2.62, 1.05, 1.20, 0.15, -0.05, -1.25, -1.30, -1.95, -2.07, -2.85, Z_R, Z_WS0, Z_WS1, Z_RG0, Z_RG1,
          WIN_FRONT[0], WIN_FRONT[1], WIN_REAR[0], WIN_REAR[1], 2.45, -2.70}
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
        if Z_RG0 <= zm <= Z_RG1:
            return "glass_rear", "glass", None, "glass"
        return "body", "top", top_planar, "body"
    if tag == "side_win" and (WIN_FRONT[0] <= zm <= WIN_FRONT[1] or WIN_REAR[0] <= zm <= WIN_REAR[1]):
        return "glass_side", "glass", None, "glass"
    if tag == "bottom":
        return "body", "black", None, "body"
    if tag in ("corner", "side_hi"):
        return "body", "top", top_planar, "body"   # 车顶双色按 z 走：驾驶舱段是车顶色
    return "body", side, side_planar, "body"


# ------------------------------------------------------------------ 部件
def build_details(m: Mesh) -> None:
    # 大灯（方形，light_head）、转向灯、电镀保险杠
    for s in (1, -1):
        xa, xb = sorted((s * 0.48, s * 0.90))
        m.face([(xb, 0.70, Z_F + 0.004), (xb, 0.86, Z_F + 0.004), (xa, 0.86, Z_F + 0.004), (xa, 0.70, Z_F + 0.004)],
               "light_head", "white")
        xa, xb = sorted((s * 0.74, s * 0.90))
        m.box(xa, xb, 0.62, 0.68, Z_F - 0.01, Z_F + 0.008, "body", "amber")
    m.box(-0.99, 0.99, 0.36, 0.50, Z_F - 0.06, Z_F + 0.06, "body", {"*": "chrome", "-y": "black"})
    m.box(-0.99, 0.99, 0.36, 0.50, Z_R - 0.06, Z_R + 0.06, "body", {"*": "chrome", "-y": "black"})
    # 尾灯（横长条）、倒车灯
    for s in (1, -1):
        xa, xb = sorted((s * 0.52, s * 0.92))
        m.face([(xb, 0.80, Z_R - 0.004), (xa, 0.80, Z_R - 0.004), (xa, 0.96, Z_R - 0.004), (xb, 0.96, Z_R - 0.004)],
               "light_tail", "white")
        xa, xb = sorted((s * 0.36, s * 0.50))
        m.face([(xb, 0.82, Z_R - 0.004), (xa, 0.82, Z_R - 0.004), (xa, 0.94, Z_R - 0.004), (xb, 0.94, Z_R - 0.004)],
               "light_reverse", "white")
    # 翼子板后视镜（日式出租车的标志）：支杆 + 镜壳 + 朝后的镜面
    for s, name in ((1, "mirror_left"), (-1, "mirror_right")):
        base_y = y_top(2.25)
        m.tube((s * 0.80, base_y - 0.01, 2.25), (s * 0.86, base_y + 0.15, 2.24), 0.012, "body", "black", seg=6)
        xa, xb = sorted((s * 0.80, s * 0.94))
        m.box(xa, xb, base_y + 0.13, base_y + 0.24, 2.18, 2.28, "body_mirror", {"*": "black"})
        xa2, xb2 = sorted((s * 0.806, s * 0.934))
        m.face([(xb2, base_y + 0.14, 2.178), (xa2, base_y + 0.14, 2.178), (xa2, base_y + 0.23, 2.178),
                (xb2, base_y + 0.23, 2.178)], name, "chrome")
    # 车顶行灯：底座 + 梯形灯箱。前后两面是会发光的灯面（material = light_tail，UV 展开 → 颜色取自贴图）
    m.box(-0.22, 0.22, 1.76, 1.80, -0.78, -0.36, "body", "black")
    zf, zb = -0.42, -0.72
    yb_, yt_ = 1.80, 2.01
    wb_, wt_ = 0.20, 0.15
    front = [(wb_, yb_, zf), (wt_, yt_, zf), (-wt_, yt_, zf), (-wb_, yb_, zf)]   # 从前看逆时针（+X 在观察者右边）
    back = [(-wb_, yb_, zb), (-wt_, yt_, zb), (wt_, yt_, zb), (wb_, yb_, zb)]
    sign_planar_f = (0, 1, -wb_, wb_, yb_, yt_, False)
    sign_planar_b = (0, 1, -wb_, wb_, yb_, yt_, True)
    m.face(front, "body", "sign", sign_planar_f, mat="light_tail")
    m.face(back, "body", "sign", sign_planar_b, mat="light_tail")
    m.face([(wt_, yt_, zf), (wt_, yt_, zb), (-wt_, yt_, zb), (-wt_, yt_, zf)], "body", "white")            # 顶
    m.face([(wb_, yb_, zf), (wb_, yb_, zb), (wt_, yt_, zb), (wt_, yt_, zf)], "body", "white")             # 左斜面
    m.face([(-wb_, yb_, zb), (-wb_, yb_, zf), (-wt_, yt_, zf), (-wt_, yt_, zb)], "body", "white")         # 右斜面
    # 侧面黑色防擦条
    for s in (1, -1):
        xa, xb = sorted((s * 1.00, s * 1.02))
        m.box(xa, xb, 0.50, 0.54, -1.36, 1.00, "body", "black")
    # 后天线
    m.tube((0.70, y_top(-2.6), -2.60), (0.70, y_top(-2.6) + 0.45, -2.62), 0.006, "body", "black", seg=4, caps=False)
    # 底盘轮廓
    m.box(-0.75, 0.75, 0.28, 0.34, -2.40, 2.30, "body", "black")


def build_interior(m: Mesh) -> None:
    m.box(-0.96, 0.96, 0.34, 0.40, -1.95, 1.05, "body", "interior")
    for s in (1, -1):  # 前排座椅（白色蕾丝座套盖在靠背上半和头枕）
        x = s * 0.44
        m.box(x - 0.26, x + 0.26, 0.40, 0.58, 0.05, 0.52, "body", "seat")
        m.box(x - 0.26, x + 0.26, 0.58, 1.02, -0.02, 0.08, "body", "seat")
        m.box(x - 0.27, x + 0.27, 1.02, 1.30, -0.03, 0.09, "body", "lace")
    m.box(-0.90, 0.90, 0.40, 0.58, -1.15, -0.60, "body", "seat")                 # 后排长座
    m.box(-0.90, 0.90, 0.58, 1.20, -1.30, -1.15, "body", {"*": "seat", "+z": "lace"})
    m.box(-0.96, 0.96, 0.88, 1.08, 0.92, 1.18, "body", {"*": "interior", "+y": "black"})  # 仪表台
    m.box(0.05, 0.25, 1.08, 1.16, 0.92, 1.02, "body", "meter")                           # 计价器
    # 「空車」牌：副驾驶一侧（+X）仪表台上，朝前
    xa, xb = 0.30, 0.62
    m.box(xa, xb, 1.08, 1.10, 1.02, 1.10, "body", "black")
    m.face([(xb, 1.10, 1.11), (xb, 1.24, 1.11), (xa, 1.24, 1.11), (xa, 1.10, 1.11)],
           "body", "kusha", (0, 1, xa, xb, 1.10, 1.24, False))
    # 方向盘（右舵）
    cx, cy, cz = -0.44, 1.06, 0.82
    a = math.radians(25)
    axis = (0.0, math.sin(a), -math.cos(a))
    m.tube((cx, cy - 0.28 * axis[1], cz - 0.28 * axis[2]), (cx, cy - 0.03 * axis[1], cz - 0.03 * axis[2]),
           0.03, "body", "black", seg=8)
    m.torus((cx, cy, cz), axis, 0.19, 0.02, "steering_wheel", "rubber", seg=24, tseg=6)
    m.disc((cx, cy + 0.005 * axis[1], cz + 0.005 * axis[2]), axis, 0.06, "steering_wheel", "black", seg=12)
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


# ------------------------------------------------------------------ 贴图（公司涂装）
def side_livery(body, top, stripe, w: int, h: int) -> Image.Image:
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    L = Z_F - Z_R
    zx = lambda z: (Z_F - z) / L * w  # noqa: E731
    yy = lambda y: (SIDE_Y[1] - y) / (SIDE_Y[1] - SIDE_Y[0]) * h  # noqa: E731
    for i in range(h):
        d.line([(0, i), (w, i)], fill=shade(body, 1.04 - 0.10 * i / h))
    # 窗框以上（柱子）用车顶色
    d.rectangle([zx(1.05), 0, zx(-1.98), yy(BELT + 0.005)], fill=top)
    d.rectangle([0, yy(0.94), w, yy(0.88)], fill=stripe)              # 腰线下的条纹
    seam = shade(body, 0.45)
    for z0, z1 in ((1.02, -0.36), (-0.36, -1.40)):                     # 前后门缝
        d.line([(zx(z0), yy(BELT)), (zx(z0), yy(0.36))], fill=seam, width=2)
        d.line([(zx(z1), yy(BELT)), (zx(z1), yy(0.36))], fill=seam, width=2)
        d.line([(zx(z0), yy(0.36)), (zx(z1), yy(0.36))], fill=seam, width=2)
    for z in (-0.18, -1.24):                                           # 门把手
        d.rounded_rectangle([zx(z), yy(1.06), zx(z - 0.12), yy(1.02)], radius=3, fill=(200, 204, 210))
    d.rectangle([0, yy(0.34), w, h], fill=shade(body, 0.6))
    return im


def side_text(im: Image.Image, company: str, front_left: bool, light_body: bool) -> None:
    w, h = im.size
    d = ImageDraw.Draw(im)
    L = Z_F - Z_R

    def zx(z):
        u = (Z_F - z) / L * w
        return u if front_left else w - u

    yy = lambda y: (SIDE_Y[1] - y) / (SIDE_Y[1] - SIDE_Y[0]) * h  # noqa: E731
    ink = (24, 24, 28) if light_body else (245, 245, 240)
    d.text((zx(0.33), yy(0.765)), company, font=font(44, 900), fill=ink, anchor="mm")
    d.text((zx(0.33), yy(0.625)), "SAKURA ROAD TAXI", font=font(18, 800), fill=ink, anchor="mm")
    d.text((zx(-0.88), yy(0.72)), "No.27", font=font(34, 900), fill=ink, anchor="mm")


def draw_atlas(body, top, stripe, company) -> Image.Image:
    im = Image.new("RGB", (ATLAS, ATLAS), (255, 0, 255))
    d = ImageDraw.Draw(im)
    light_body = sum(body) > 360
    solid = {"paint": body, "paint2": top, "stripe": stripe, "black": (24, 24, 27), "chrome": (214, 218, 224),
             "steel": (45, 47, 50), "white": (250, 250, 248), "amber": (245, 166, 35), "red": (200, 32, 42),
             "glass": (38, 48, 60), "interior": (70, 66, 62), "seat": (92, 84, 78), "lace": (246, 246, 242),
             "rubber": (22, 22, 24), "meter": (40, 42, 46)}
    for k, c in solid.items():
        r = REG[k]
        d.rectangle([r.x0, r.y0, r.x1 - 1, r.y1 - 1], fill=c)

    rl, rr = REG["side_l"], REG["side_r"]
    sw, sh = rl.x1 - rl.x0, rl.y1 - rl.y0
    base = side_livery(body, top, stripe, sw, sh)
    left = base.copy()
    side_text(left, company, True, light_body)
    right = base.transpose(Image.FLIP_LEFT_RIGHT)
    side_text(right, company, False, light_body)
    im.paste(left, (rl.x0, rl.y0))
    im.paste(right, (rr.x0, rr.y0))

    # 顶面：驾驶舱段（车顶、立柱）用车顶色，引擎盖和行李箱用车身色
    r = REG["top"]
    tw, th = r.x1 - r.x0, r.y1 - r.y0
    tp = Image.new("RGB", (tw, th), body)
    td = ImageDraw.Draw(tp)
    tz = lambda z: (Z_F - z) / (Z_F - Z_R) * th  # noqa: E731
    td.rectangle([0, tz(Z_CABIN[1]), tw, tz(Z_CABIN[0])], fill=top)
    td.line([(tw * 0.15, tz(-2.07)), (tw * 0.85, tz(-2.07))], fill=shade(body, 0.5), width=2)  # 行李箱盖缝
    im.paste(tp, (r.x0, r.y0))

    # 前脸：电镀横格栅 + 中间樱花徽标
    r = REG["front"]
    fw, fh = r.x1 - r.x0, r.y1 - r.y0
    fr = Image.new("RGB", (fw, fh), body)
    fd = ImageDraw.Draw(fr)
    x0, x1, y0, y1 = FRONT_BOX
    fx = lambda x: (x - x0) / (x1 - x0) * fw  # noqa: E731
    fy = lambda y: (y1 - y) / (y1 - y0) * fh  # noqa: E731
    fd.rectangle([fx(-0.46), fy(0.86), fx(0.46), fy(0.58)], fill=(30, 31, 34))
    for k in range(6):
        y = 0.84 - k * 0.05
        fd.rectangle([fx(-0.44), fy(y), fx(0.44), fy(y - 0.018)], fill=(206, 210, 216))
    fd.ellipse([fx(-0.06), fy(0.78), fx(0.06), fy(0.66)], fill=(236, 150, 176), outline=(240, 240, 240), width=3)
    for xa, xb in ((-0.92, -0.46), (0.46, 0.92)):
        fd.rectangle([fx(xa), fy(0.88), fx(xb), fy(0.68)], fill=(34, 34, 38))
    fd.rectangle([0, fy(0.52), fw, fh], fill=(28, 28, 31))
    im.paste(fr, (r.x0, r.y0))

    # 车尾
    r = REG["rear"]
    bw, bh = r.x1 - r.x0, r.y1 - r.y0
    br = Image.new("RGB", (bw, bh), body)
    bd = ImageDraw.Draw(br)
    x0, x1, y0, y1 = REAR_BOX
    bx = lambda x: (x1 - x) / (x1 - x0) * bw  # noqa: E731
    by = lambda y: (y1 - y) / (y1 - y0) * bh  # noqa: E731
    for xa, xb in ((0.34, 0.94), (-0.94, -0.34)):
        bd.rectangle([bx(xb), by(0.98), bx(xa), by(0.78)], fill=(30, 30, 34))
    bd.text((bx(0.0), by(0.90)), "MIYAKO", font=font(26, 900), fill=shade(body, 0.5) if light_body else (220, 220, 220),
            anchor="mm")
    bd.rectangle([0, by(0.52), bw, bh], fill=(28, 28, 31))
    im.paste(br, (r.x0, r.y0))

    # 行灯（会发光：底色亮白，中间公司标志）
    r = REG["sign"]
    gw, gh = r.x1 - r.x0, r.y1 - r.y0
    sg = Image.new("RGB", (gw, gh), (255, 250, 236))
    sd = ImageDraw.Draw(sg)
    sd.rectangle([0, 0, gw, int(gh * 0.16)], fill=stripe)
    sd.rectangle([0, int(gh * 0.84), gw, gh], fill=stripe)
    sd.text((gw / 2, gh / 2), company[:2] if len(company) > 3 else company, font=font(62, 900), fill=(30, 30, 34), anchor="mm")
    im.paste(sg, (r.x0, r.y0))

    # 「空車」牌（红底白字）
    r = REG["kusha"]
    kw, kh = r.x1 - r.x0, r.y1 - r.y0
    ks = Image.new("RGB", (kw, kh), (210, 28, 40))
    ImageDraw.Draw(ks).text((kw / 2, kh / 2), "空車", font=font(70, 900), fill=(255, 255, 255), anchor="mm")
    im.paste(ks, (r.x0, r.y0))
    return im


# ------------------------------------------------------------------ 车型描述（build.py 读取）
CAR_ID = "miyako"
NAMES = {"zh_cn": "都 出租车", "en_us": "Miyako Taxi", "ja_jp": "都 タクシー"}
CATALOG = {"type": {"zh_cn": "出租车", "en_us": "Taxi", "ja_jp": "タクシー"},
           "drive": "FR", "engine": {"zh_cn": "1.8 LPG 四缸", "en_us": "1.8 L I4 LPG", "ja_jp": "1.8L 直4 LPG"},
           "power_ps": 100, "class": "D", "price": 0}


def looks(ns: str) -> dict:
    return {
        "_comment": "都 MIYAKO 出租车（樱途原创）。网格按实车 ×1.2 建，轴距与诸元一致。车顶行灯的灯面用 light_tail 材质并展开 UV，颜色取贴图，常亮微光。",
        "designRideHeight": round(RIDE, 4),
        "seat": [0.44, -0.36, -0.23],
        "shadowRadius": 1.6,
        "sounds": {"engine": {"type": "i4", "pitch": 0.92, "load": 0.8}},
    }


def spec(ns: str) -> dict:
    return {
        "_comment": "1.8 LPG（约 100 PS）、后驱、4 挡自动、软悬挂、转弯半径小。老实可靠，但后驱也能漂。",
        "order": 40,
        "values": {
            "wheel_base": WB, "track_width": TRACK, "wheel_radius": R,
            "mass": 1300.0, "weight_distribution": 0.55,
            "stroke": STROKE, "static_sag": SAG, "body_clearance": 0.22,
            "front_anti_roll": 2200.0, "rear_anti_roll": 900.0,
            "front_bump_damping": 0.4, "front_rebound_damping": 0.8, "rear_bump_damping": 0.4, "rear_rebound_damping": 0.8,
            "friction": 0.95, "tire_falloff": 0.06,
            "peak_torque": 160.0, "peak_torque_rpm": 4000.0, "peak_power_rpm": 5600.0, "idle_rpm": 750.0, "redline_rpm": 6200.0,
            "engine_inertia": 0.20, "engine_brake": 60.0,
            "gear_count": 4, "first_gear": 3.0, "top_gear": 0.80, "shift_time": 0.45,
            "drive_layout": 1, "diff_lock_ratio": 0.0,
            "abs": 0.8, "traction_control": 0.8, "rolling_resistance": 0.15, "drag_area": 0.85,
            "_comment_steer": "最大转角 40° = 0.698 rad（出租车掉头灵活）",
            "max_steer": 0.698, "steer_rate": 0.28,
        },
        "default_parts": {
            "wheel": f"{ns}:hubcap",
            "plate": {"part": "kurumamod:plate_jp_commercial", "removable": True},
        },
    }


def paint_textures():
    return [(pid, {"zh_cn": zh, "en_us": en, "ja_jp": ja}, body, draw_atlas(body, top, stripe, company))
            for pid, zh, en, ja, body, top, stripe, company in PAINTS]
