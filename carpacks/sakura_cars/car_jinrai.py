"""迅雷 JINRAI 改装跑车（樱途原创）：两门 FR 轿跑，长车头、短车尾、溜背，日系街头改装风——
螺丝固定的宽体轮眉、前唇、侧裙、拖车钩、鹅颈尾翼、四圆尾灯、深碟轮毂。2.5 直六涡轮、后驱、6 挡、大转角。
按实车比例 ×1.2（与 Kuruma 自带车一致）。坐标：+Z 车头、+Y 上、+X 车左；原点在地面、前后轴中点。

可换的外观件都做在车身 OBJ 里（part_* 对象，装上对应部件才显示）：
- 尾翼：樱途原创「燕」鹅颈尾翼（默认）、Kuruma 的 GT 尾翼 / 低位 GT 尾翼 / 鸭尾；
- 前保险杠：前唇（默认）、带风刀的扰流板；
- 排气：原厂单出、运动单出（默认）、双出、直通。
"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

from lib import ATLAS, Mesh, Region, font, lerp, loft, mix, prism_x, shade, smooth, std_section, wheel_wells

# ------------------------------------------------------------------ 尺寸（米）
WB = 3.03                    # 实车 2.525 m × 1.2
ZA, ZB = WB / 2, -WB / 2
R = 0.38                     # 18 寸低扁平胎
TRACK = 1.86
Z_F, Z_R = 2.62, -2.72       # 车长 5.34
ARCH = 0.44
STROKE, SAG = 0.18, 0.35     # 绞牙避震：短行程、硬
RIDE = STROKE * (1 - SAG) + R
Z_WS0, Z_WS1 = -0.26, 0.53   # 风挡
Z_RG0, Z_RG1 = -1.82, -1.05  # 溜背后窗
WIN_FRONT = (-0.66, 0.48)    # 车门窗（两门车，门长）
WIN_REAR = (-1.52, -0.74)    # 后三角窗
BELT_F, BELT_R = 1.00, 1.07  # 腰线前低后高（楔形）

REG = {
    "paint": Region(0, 0, 64, 64), "accent": Region(64, 0, 128, 64), "accent2": Region(128, 0, 192, 64),
    "black": Region(192, 0, 256, 64), "chrome": Region(256, 0, 320, 64), "steel": Region(320, 0, 384, 64),
    "white": Region(384, 0, 448, 64), "amber": Region(448, 0, 512, 64), "red": Region(512, 0, 576, 64),
    "glass": Region(576, 0, 640, 64), "interior": Region(640, 0, 704, 64), "seat": Region(704, 0, 768, 64),
    "harness": Region(768, 0, 832, 64), "rubber": Region(832, 0, 896, 64), "carbon": Region(896, 0, 960, 64),
    "titanium": Region(960, 0, 1024, 64), "cage": Region(0, 64, 64, 128), "lens": Region(64, 64, 128, 128),
    "top": Region(0, 128, 256, 1024), "side_l": Region(256, 128, 1024, 384), "side_r": Region(256, 384, 1024, 640),
    "front": Region(256, 640, 640, 1024), "rear": Region(640, 640, 1024, 1024),
}
TOP_X = 1.10
SIDE_Y = (0.16, 1.56)
FRONT_BOX = (-0.86, 0.86, 0.26, 0.76)
REAR_BOX = (-0.92, 0.92, 0.28, 1.04)

PAINTS = [  # (id, 中文, 英文, 日文, 车身色, 强调色, 第二强调色, 风格)
    ("yozakura", "夜樱黑", "Yozakura Black", "夜桜ブラック", (20, 20, 24), (236, 140, 172), (250, 250, 250), "sakura"),
    ("shiden", "紫电", "Shiden Purple", "紫電パープル", (58, 30, 92), (220, 176, 70), (250, 250, 250), "bolt"),
    ("akane", "茜红", "Akane Red", "茜レッド", (192, 24, 34), (250, 250, 248), (24, 24, 28), "stripes"),
    ("shinju", "珍珠白", "Pearl White", "パールホワイト", (238, 238, 232), (24, 24, 28), (210, 30, 44), "carbon"),
    ("ruri", "瑠璃蓝", "Ruri Blue", "瑠璃ブルー", (26, 92, 178), (240, 240, 240), (24, 24, 28), "fade"),
]


# ------------------------------------------------------------------ 车身轮廓（长车头、溜背）
def y_top(z: float) -> float:
    if z >= 2.56:
        return 0.70 + 0.05 * (Z_F - z) / 0.06
    if z >= 0.55:                                    # 引擎盖：微微隆起
        t = (2.56 - z) / (2.56 - 0.55)
        return 0.75 + 0.25 * (1 - max(0.0, 1 - t) ** 1.8)
    if z >= -0.28:                                   # 风挡（大倾角）
        t = (0.55 - z) / 0.83
        return 1.00 + 0.47 * (1 - max(0.0, 1 - t) ** 1.4)
    if z >= -1.02:                                   # 车顶
        return 1.47 + 0.04 * smooth((-0.28 - z) / 0.30) - 0.03 * smooth((-0.70 - z) / 0.32)
    if z >= -1.86:                                   # 溜背
        t = (-1.02 - z) / 0.84
        return 1.48 - 0.38 * max(0.0, t) ** 1.05
    if z >= -2.62:                                   # 尾箱盖
        return 1.10 - 0.02 * (-1.86 - z) / 0.76
    return 1.08 - 0.08 * (-2.62 - z) / 0.10


def y_bottom(z: float) -> float:
    y = 0.22
    if z > 2.45:
        y += 0.08 * (z - 2.45) / 0.17
    if z < -2.55:
        y += 0.10 * (-2.55 - z) / 0.17
    for a in (ZA, ZB):
        d = z - a
        if abs(d) < ARCH:
            y = max(y, R + math.sqrt(ARCH * ARCH - d * d))
    return y


def flare(z: float) -> float:
    """宽体轮眉的外扩量。"""
    return max(0.12 * smooth(1 - abs(z - a) / 0.80) for a in (ZA, ZB))


def half_width(z: float) -> float:
    w = 0.96 + flare(z)
    if z > 2.30:
        w -= 0.12 * ((z - 2.30) / 0.32) ** 2
    if z < -2.50:
        w -= 0.06 * ((-2.50 - z) / 0.22) ** 2
    return w


def roof_width(z: float, W: float) -> float:
    cabin = 0.74
    if z > 0.55:
        return lerp(cabin, W - 0.05, smooth((z - 0.55) / 0.20))
    if z < -1.86:
        return lerp(cabin, W - 0.06, smooth((-1.86 - z) / 0.14))
    return cabin


def belt(z: float) -> float:
    return lerp(BELT_F, BELT_R, smooth((0.5 - z) / 2.3))


def section(z: float):
    W = half_width(z)
    return std_section(y_top(z), y_bottom(z), W, roof_width(z, W), belt(z), 0.68, 0.08, win_gap=0.05)


def z_samples() -> list[float]:
    zs = {Z_F, 2.56, 0.55, 0.70, -0.28, -1.02, -1.86, -2.62, Z_R, Z_WS0, Z_WS1, Z_RG0, Z_RG1,
          WIN_FRONT[0], WIN_FRONT[1], WIN_REAR[0], WIN_REAR[1], 2.30, 2.45, -2.50, -2.55}
    z = Z_F
    while z > Z_R:
        zs.add(round(z, 4))
        z -= 0.06
    for a in (ZA, ZB):
        for k in range(-12, 13):
            zs.add(round(a + ARCH * k / 12.0, 4))
        for k in range(-8, 9):
            zs.add(round(a + 0.80 * k / 8.0, 4))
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
    if tag == "corner":
        return "body", "top", top_planar, "body"
    return "body", side, side_planar, "body"


# ------------------------------------------------------------------ 可换外观件
def _wing_plane(m: Mesh, obj: str, y_le: float, z_le: float, chord: float, span: float, aoa_deg: float,
                thick: float = 0.035) -> tuple[float, float]:
    a = math.radians(aoa_deg)
    z_te, y_te = z_le - chord * math.cos(a), y_le + chord * math.sin(a)
    prism_x(m, -span, span, [(z_le, y_le), (z_le - 0.02, y_le + thick), (z_te, y_te + 0.012), (z_te, y_te)], obj,
            {"side": "carbon", "cap": "carbon"})
    for s in (1, -1):                                 # 端板
        xa, xb = sorted((s * span, s * (span + 0.018)))
        prism_x(m, xa, xb, [(z_le + 0.05, y_le - 0.10), (z_le + 0.05, y_le + 0.07), (z_te - 0.05, y_te + 0.09),
                            (z_te - 0.05, y_te - 0.12)], obj, "carbon")
    return z_te, y_te


def build_wings(m: Mesh) -> None:
    deck = lambda z: y_top(z)  # noqa: E731
    # 樱途原创「燕」鹅颈尾翼：支架从翼面上方吊住
    obj = "part_tsubame_wing"
    _wing_plane(m, obj, 1.42, -2.30, 0.32, 0.84, 8)
    for s in (1, -1):
        xa, xb = sorted((s * 0.40, s * 0.425))
        prism_x(m, xa, xb, [(-2.06, deck(-2.06) - 0.01), (-2.15, deck(-2.15) - 0.01), (-2.47, 1.47), (-2.38, 1.52)],
                obj, "carbon")
        xa, xb = sorted((s * 0.37, s * 0.455))
        prism_x(m, xa, xb, [(-2.04, deck(-2.04) - 0.005), (-2.20, deck(-2.20) - 0.005), (-2.20, deck(-2.20) + 0.02),
                            (-2.04, deck(-2.04) + 0.02)], obj, "black")
    # Kuruma 的 GT 尾翼（高支架）与低位版
    for obj, y in (("part_gt_wing", 1.40), ("part_gt_wing_low", 1.25)):
        _wing_plane(m, obj, y, -2.34, 0.30, 0.86, 10)
        for s in (1, -1):
            xa, xb = sorted((s * 0.44, s * 0.465))
            prism_x(m, xa, xb, [(-2.36, deck(-2.36) - 0.01), (-2.50, deck(-2.50) - 0.01), (-2.52, y + 0.01),
                                (-2.38, y - 0.005)], obj, "black")
    # 鸭尾：尾箱盖末端翘起
    obj = "part_ducktail"
    prism_x(m, -0.82, 0.82, [(-2.40, deck(-2.40) - 0.005), (-2.63, deck(-2.63) - 0.005), (-2.66, 1.17), (-2.58, 1.17)],
            obj, {"side": "paint", "cap": "paint"})


def build_bumper_parts(m: Mesh) -> None:
    obj = "part_front_lip"
    prism_x(m, -0.80, 0.80, [(2.46, 0.265), (Z_F + 0.07, 0.235), (Z_F + 0.07, 0.255), (2.46, 0.295)], obj, "carbon")
    obj = "part_front_splitter"
    prism_x(m, -0.86, 0.86, [(2.40, 0.235), (Z_F + 0.13, 0.205), (Z_F + 0.13, 0.225), (2.40, 0.265)], obj, "carbon")
    for s in (1, -1):                                 # 风刀（侧面小翼片）
        xa, xb = sorted((s * 0.70, s * 0.86))
        prism_x(m, xa, xb, [(Z_F - 0.04, 0.42), (Z_F + 0.03, 0.40), (Z_F + 0.03, 0.415), (Z_F - 0.04, 0.44)], obj,
                "carbon")
        xa, xb = sorted((s * 0.86, s * 0.875))
        prism_x(m, xa, xb, [(2.40, 0.20), (Z_F + 0.13, 0.20), (Z_F + 0.10, 0.33), (2.40, 0.36)], obj, "carbon")


def build_exhausts(m: Mesh) -> None:
    z0, z1 = Z_R + 0.15, Z_R - 0.07
    m.tube((-0.52, 0.30, z0), (-0.52, 0.30, z1 + 0.03), 0.035, "part_exhaust-stock", "steel", seg=12)
    m.disc((-0.52, 0.30, z1 + 0.029), (0, 0, -1), 0.028, "part_exhaust-stock", "black", seg=12)
    m.tube((-0.55, 0.30, z0), (-0.55, 0.30, z1), 0.058, "part_exhaust-sport", "chrome", seg=16)
    m.disc((-0.55, 0.30, z1 - 0.001), (0, 0, -1), 0.050, "part_exhaust-sport", "black", seg=16)
    for x in (-0.55, 0.55):
        m.tube((x, 0.30, z0), (x, 0.30, z1), 0.045, "part_exhaust-twin", "chrome", seg=14)
        m.disc((x, 0.30, z1 - 0.001), (0, 0, -1), 0.038, "part_exhaust-twin", "black", seg=14)
    m.tube((-0.50, 0.29, z0), (-0.50, 0.29, z1 - 0.06), 0.072, "part_exhaust-straight", "titanium", seg=18)
    m.disc((-0.50, 0.29, z1 - 0.061), (0, 0, -1), 0.064, "part_exhaust-straight", "black", seg=18)


# ------------------------------------------------------------------ 固定部件
def build_details(m: Mesh) -> None:
    # 大灯：细长楔形，嵌在黑色灯腔里（灯腔画在前脸贴图上）
    for s in (1, -1):
        xa, xb = sorted((s * 0.44, s * 0.80))
        m.face([(xb, 0.58, Z_F + 0.004), (xb, 0.66, Z_F + 0.004), (xa, 0.68, Z_F + 0.004), (xa, 0.60, Z_F + 0.004)],
               "light_head", "white")
        xa, xb = sorted((s * 0.66, s * 0.80))
        m.box(xa, xb, 0.40, 0.45, Z_F - 0.02, Z_F + 0.006, "body", "amber")      # 保险杠角上的转向/雾灯
    # 拖车钩（红色布带）
    m.box(0.50, 0.58, 0.31, 0.37, Z_F - 0.02, Z_F + 0.05, "body", "red")
    # 侧裙
    for s in (1, -1):
        xa, xb = sorted((s * 0.94, s * 1.01))
        m.box(xa, xb, 0.17, 0.27, -0.72, 0.72, "body", "carbon")
    # 后扩散器
    m.box(-0.70, 0.70, 0.20, 0.27, Z_R - 0.02, Z_R + 0.30, "body", "carbon")
    for x in (-0.36, -0.12, 0.12, 0.36):
        m.box(x - 0.008, x + 0.008, 0.20, 0.30, Z_R - 0.03, Z_R + 0.25, "body", "carbon")
    # 四圆尾灯 + 中间倒车灯
    for s in (1, -1):
        for x in (0.46, 0.72):
            m.tube((s * x, 0.82, Z_R + 0.03), (s * x, 0.82, Z_R - 0.012), 0.098, "body", "black", seg=18)
            m.disc((s * x, 0.82, Z_R - 0.013), (0, 0, -1), 0.082, "light_tail", "white", seg=18)
        xa, xb = sorted((s * 0.12, s * 0.30))
        m.face([(xb, 0.70, Z_R - 0.004), (xa, 0.70, Z_R - 0.004), (xa, 0.75, Z_R - 0.004), (xb, 0.75, Z_R - 0.004)],
               "light_reverse", "white")
    # 后视镜（空力造型）
    for s, name in ((1, "mirror_left"), (-1, "mirror_right")):
        m.tube((s * 0.92, 1.02, 0.40), (s * 1.02, 1.06, 0.38), 0.014, "body", "black", seg=6)
        xa, xb = sorted((s * 1.00, s * 1.13))
        m.box(xa, xb, 1.02, 1.13, 0.30, 0.42, "body_mirror", {"*": "paint", "-z": "black"})
        xa2, xb2 = sorted((s * 1.006, s * 1.124))
        m.face([(xb2, 1.03, 0.297), (xa2, 1.03, 0.297), (xa2, 1.12, 0.297), (xb2, 1.12, 0.297)], name, "chrome")
    # 车顶天线（短鲨鱼鳍）
    m.box(-0.03, 0.03, y_top(-0.95), y_top(-0.95) + 0.05, -1.02, -0.88, "body", "black")
    # 底盘、轮罩内衬
    m.box(-0.72, 0.72, 0.20, 0.26, -2.30, 2.30, "body", "black")
    wheel_wells(m, (ZA, ZB), R, ARCH, TRACK / 2 - 0.24, 0.94)


def build_interior(m: Mesh) -> None:
    m.box(-0.90, 0.90, 0.24, 0.30, -1.10, 0.70, "body", "interior")
    for s in (1, -1):                                 # 桶椅 + 红色四点安全带
        x = s * 0.40
        m.box(x - 0.23, x + 0.23, 0.30, 0.40, -0.48, 0.02, "body", "seat")
        m.box(x - 0.24, x + 0.24, 0.40, 1.06, -0.60, -0.46, "body", "seat")
        for xs in (x - 0.24, x + 0.18):
            m.box(xs, xs + 0.06, 0.34, 0.95, -0.62, -0.20, "body", "seat")
        for dx in (-0.09, 0.07):
            m.box(x + dx, x + dx + 0.03, 0.55, 1.04, -0.459, -0.452, "body", "harness")
    m.box(-0.90, 0.90, 0.76, 0.94, 0.42, 0.72, "body", {"*": "interior", "+y": "black"})  # 仪表台
    m.box(-0.62, -0.22, 0.94, 1.00, 0.48, 0.62, "body", "black")                          # 仪表罩
    m.tube((0.0, 0.30, 0.12), (0.0, 0.62, 0.10), 0.012, "body", "black", seg=6)           # 换挡杆
    m.box(-0.025, 0.025, 0.62, 0.67, 0.075, 0.125, "body", "chrome")
    m.tube((0.40, 0.36, 0.20), (0.40, 0.36, 0.48), 0.05, "body", "red", seg=10)            # 灭火器
    # 后半笼
    r = 0.02
    zm = -0.70
    for s in (1, -1):
        m.tube((s * 0.72, 0.30, zm), (s * 0.66, 1.36, zm), r, "body", "cage", seg=8)
        m.tube((s * 0.66, 1.36, zm), (s * 0.70, 0.96, -1.85), r, "body", "cage", seg=8)
    m.tube((-0.66, 1.36, zm), (0.66, 1.36, zm), r, "body", "cage", seg=8)
    m.tube((0.70, 0.34, zm), (-0.66, 1.34, zm), r, "body", "cage", seg=8)
    # 方向盘（右舵 → −X）：小径深碟麂皮
    cx, cy, cz = -0.40, 0.86, 0.30
    a = math.radians(24)
    axis = (0.0, math.sin(a), -math.cos(a))
    m.tube((cx, cy - 0.30 * axis[1], cz - 0.30 * axis[2]), (cx, cy - 0.06 * axis[1], cz - 0.06 * axis[2]),
           0.03, "body", "black", seg=8)
    m.torus((cx, cy, cz), axis, 0.16, 0.019, "steering_wheel", "rubber", seg=24, tseg=6)
    m.disc((cx, cy - 0.05 * axis[1], cz - 0.05 * axis[2]), axis, 0.045, "steering_wheel", "black", seg=12)
    u = (1.0, 0.0, 0.0)
    w = (0.0, axis[2], -axis[1])
    for ang in (0, 180, 270):
        t = math.radians(ang)
        d = tuple(math.cos(t) * u[i] + math.sin(t) * w[i] for i in range(3))
        p0 = tuple((cx, cy, cz)[i] - 0.05 * axis[i] + 0.04 * d[i] for i in range(3))
        p1 = tuple((cx, cy, cz)[i] + 0.15 * d[i] for i in range(3))
        m.tube(p0, p1, 0.011, "steering_wheel", "rubber", seg=4, caps=False)


def build_body() -> Mesh:
    m = Mesh(REG, ATLAS)
    loft(m, z_samples(), section, classify,
         front_cap=("body", "front", (0, 1, FRONT_BOX[0], FRONT_BOX[1], FRONT_BOX[2], FRONT_BOX[3], False)),
         rear_cap=("body", "rear", (0, 1, REAR_BOX[0], REAR_BOX[1], REAR_BOX[2], REAR_BOX[3], True)))
    build_details(m)
    build_wings(m)
    build_bumper_parts(m)
    build_exhausts(m)
    build_interior(m)
    return m


# ------------------------------------------------------------------ 贴图（涂装）
def _zx(z, w, front_left=True):
    u = (Z_F - z) / (Z_F - Z_R) * w
    return u if front_left else w - u


def _yy(y, h):
    return (SIDE_Y[1] - y) / (SIDE_Y[1] - SIDE_Y[0]) * h


def _petal(d, cx, cy, r, ang, fill):
    pts = []
    for k in range(24):
        t = 2 * math.pi * k / 24
        rr = r * (0.55 + 0.45 * abs(math.cos(t / 2))) * (0.86 if abs(math.sin(t / 2)) < 0.12 else 1.0)
        x, y = rr * math.cos(t) * 0.62, rr * math.sin(t)
        pts.append((cx + x * math.cos(ang) - y * math.sin(ang), cy + x * math.sin(ang) + y * math.cos(ang)))
    d.polygon(pts, fill=fill)


def side_livery(body, acc, acc2, style, w: int, h: int) -> Image.Image:
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    zx = lambda z: _zx(z, w)  # noqa: E731
    yy = lambda y: _yy(y, h)  # noqa: E731
    for i in range(h):
        d.line([(0, i), (w, i)], fill=shade(body, 1.08 - 0.16 * i / h))
    if style == "fade":                                     # 车尾渐变到黑
        for k in range(w):
            t = smooth((k / w - 0.45) / 0.55)
            if t > 0:
                d.line([(k, 0), (k, h)], fill=mix(shade(body, 1.0 - 0.1 * 0), (18, 18, 22), t * 0.85))
        for i in range(h):
            pass
    if style == "bolt":                                     # 金色闪电从前轮眉劈到后轮眉
        pts = [(2.05, 0.62), (0.90, 0.72), (0.60, 0.56), (-0.40, 0.84), (-0.55, 0.66), (-1.70, 0.92),
               (-0.70, 0.60), (-0.52, 0.76), (0.45, 0.46), (0.72, 0.62)]
        d.polygon([(zx(z), yy(y)) for z, y in pts], fill=acc)
        pts2 = [(z, y - 0.035) for z, y in pts[:6]]
        d.line([(zx(z), yy(y)) for z, y in pts2], fill=acc2, width=3)
    if style == "stripes":                                  # 下腰线白色双细线
        for y0, t in ((0.66, 0.045), (0.60, 0.02)):
            d.rectangle([zx(2.50), yy(y0 + t), zx(-2.65), yy(y0)], fill=acc)
    if style == "carbon":                                   # 红色细腰线
        d.rectangle([zx(2.45), yy(0.905), zx(-2.60), yy(0.885)], fill=acc2)
    if style == "sakura":                                   # 后翼子板飘落的樱花瓣
        import random
        rnd = random.Random(7)
        for k in range(26):
            z = rnd.uniform(-2.55, -0.25)
            y = rnd.uniform(0.45, 1.00) + 0.18 * (z + 0.25) / -2.3
            r = rnd.uniform(9, 22) * (0.5 + 0.5 * (-z / 2.55))
            _petal(d, zx(z), yy(min(y, 1.02)), r, rnd.uniform(0, 6.28), mix(acc, (255, 255, 255), rnd.uniform(0, 0.35)))
    # 腰线以上全黑（立柱熏黑），门缝、把手、油箱盖
    d.rectangle([zx(0.60), 0, zx(-1.95), yy(BELT_F + 0.02)], fill=(18, 18, 22))
    seam = shade(body, 0.4) if sum(body) > 120 else (60, 60, 66)
    d.line([(zx(0.50), yy(1.00)), (zx(0.50), yy(0.26))], fill=seam, width=2)
    d.line([(zx(-0.98), yy(1.05)), (zx(-0.98), yy(0.26))], fill=seam, width=2)
    d.rounded_rectangle([zx(-0.70), yy(0.98), zx(-0.82), yy(0.945)], radius=3, fill=(30, 30, 34))
    cx, cy = zx(-1.85), yy(0.98)
    d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], outline=seam, width=2)
    # 宽体轮眉：边缘线 + 一圈铆钉
    for a in (ZA, ZB):
        rr = ARCH + 0.035
        pts = [(zx(a + rr * math.cos(math.radians(t))), yy(R + rr * math.sin(math.radians(t)))) for t in range(8, 173, 4)]
        d.line(pts, fill=shade(body, 0.55) if sum(body) > 120 else (70, 70, 78), width=3)
        for t in range(18, 165, 18):
            px, py = zx(a + (rr - 0.02) * math.cos(math.radians(t))), yy(R + (rr - 0.02) * math.sin(math.radians(t)))
            d.ellipse([px - 3, py - 3, px + 3, py + 3], fill=(190, 192, 198))
    d.rectangle([0, yy(0.24), w, h], fill=(22, 22, 25))
    return im


def side_text(im: Image.Image, style, acc, acc2, body, front_left: bool) -> None:
    w, h = im.size
    d = ImageDraw.Draw(im)
    zx = lambda z: _zx(z, w, front_left)  # noqa: E731
    yy = lambda y: _yy(y, h)  # noqa: E731
    ink = acc if style in ("sakura", "stripes") else (acc2 if style in ("bolt", "fade") else acc)
    d.text((zx(-0.25), yy(0.42)), "SAKURA ROAD", font=font(22, 900), fill=ink, anchor="mm")
    if style == "stripes":
        d.text((zx(-1.70), yy(0.74)), "JINRAI", font=font(46, 900), fill=acc, anchor="mm")
    elif style == "sakura":
        d.text((zx(-0.20), yy(0.74)), "迅雷", font=font(54, 900), fill=acc, anchor="mm",
               stroke_width=2, stroke_fill=(250, 250, 250))
    elif style == "fade":
        d.text((zx(-0.30), yy(0.72)), "JINRAI", font=font(52, 900), fill=acc, anchor="mm",
               stroke_width=2, stroke_fill=(20, 20, 24))
    elif style == "carbon":
        d.text((zx(-1.72), yy(0.70)), "迅雷", font=font(40, 900), fill=acc, anchor="mm")


def _carbon(img: Image.Image, box) -> None:
    d = ImageDraw.Draw(img)
    x0, y0, x1, y1 = (int(v) for v in box)
    for y in range(y0, y1, 6):
        for x in range(x0, x1, 6):
            c = (34, 34, 38) if ((x // 6 + y // 6) % 2) else (22, 22, 25)
            d.rectangle([x, y, min(x + 5, x1), min(y + 5, y1)], fill=c)


def draw_atlas(body, acc, acc2, style) -> Image.Image:
    im = Image.new("RGB", (ATLAS, ATLAS), (255, 0, 255))
    d = ImageDraw.Draw(im)
    solid = {"paint": body, "accent": acc, "accent2": acc2, "black": (22, 22, 25), "chrome": (214, 218, 224),
             "steel": (120, 122, 128), "white": (255, 255, 255), "amber": (245, 160, 30), "red": (205, 30, 40),
             "glass": (30, 38, 50), "interior": (36, 36, 40), "seat": (30, 30, 34), "harness": (200, 28, 36),
             "rubber": (20, 20, 22), "carbon": (32, 32, 36), "titanium": (120, 110, 170), "cage": (60, 62, 68),
             "lens": (120, 20, 26)}
    for k, c in solid.items():
        r = REG[k]
        d.rectangle([r.x0, r.y0, r.x1 - 1, r.y1 - 1], fill=c)

    rl, rr = REG["side_l"], REG["side_r"]
    sw, sh = rl.x1 - rl.x0, rl.y1 - rl.y0
    base = side_livery(body, acc, acc2, style, sw, sh)
    left = base.copy()
    side_text(left, style, acc, acc2, body, True)
    right = base.transpose(Image.FLIP_LEFT_RIGHT)
    side_text(right, style, acc, acc2, body, False)
    im.paste(left, (rl.x0, rl.y0))
    im.paste(right, (rr.x0, rr.y0))

    # 顶面（u = x，v = z：车头在上）
    r = REG["top"]
    tw, th = r.x1 - r.x0, r.y1 - r.y0
    top = Image.new("RGB", (tw, th), body)
    td = ImageDraw.Draw(top)
    tx = lambda x: (x + TOP_X) / (2 * TOP_X) * tw  # noqa: E731
    tz = lambda z: (Z_F - z) / (Z_F - Z_R) * th  # noqa: E731
    if style == "carbon":                                   # 碳纤维引擎盖 + 黑车顶
        _carbon(top, (tx(-0.80), tz(2.55), tx(0.80), tz(0.58)))
        td.rectangle([tx(-0.78), tz(-0.26), tx(0.78), tz(-1.06)], fill=(20, 20, 24))
    if style == "stripes":                                  # 白色双赛车条纹贯穿全车
        for x0, x1 in ((-0.34, -0.12), (0.12, 0.34)):
            td.rectangle([tx(x0), 0, tx(x1), th], fill=acc)
    if style == "fade":
        for k in range(th):
            t = smooth((k / th - 0.45) / 0.55)
            if t > 0:
                td.line([(0, k), (tw, k)], fill=mix(body, (18, 18, 22), t * 0.85))
    if style == "sakura":
        # 顶面贴图里车的左侧（+X）在右边，所以字要上下翻转后贴，站在车头前看才是正的
        layer = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
        ImageDraw.Draw(layer).text((tx(0.0), th - tz(2.02)), "迅雷", font=font(44, 900), fill=acc + (255,), anchor="mm")
        top.paste(layer.transpose(Image.FLIP_TOP_BOTTOM), (0, 0), layer.transpose(Image.FLIP_TOP_BOTTOM))
    # 引擎盖散热口（两道黑色百叶）
    for s in (1, -1):
        xa, xb = sorted((s * 0.18, s * 0.46))
        for k in range(4):
            z = 1.55 - k * 0.07
            td.rectangle([tx(xa), tz(z), tx(xb), tz(z - 0.035)], fill=(16, 16, 18))
    td.line([(tx(-0.85), tz(-1.90)), (tx(0.85), tz(-1.90))], fill=shade(body, 0.45), width=2)   # 尾箱盖缝
    im.paste(top, (r.x0, r.y0))

    # 前脸（u = x，v = y）：大嘴 + 灯腔 + 樱花徽标
    r = REG["front"]
    fw, fh = r.x1 - r.x0, r.y1 - r.y0
    fr = Image.new("RGB", (fw, fh), body)
    fd = ImageDraw.Draw(fr)
    x0, x1, y0, y1 = FRONT_BOX
    fx = lambda x: (x - x0) / (x1 - x0) * fw  # noqa: E731
    fy = lambda y: (y1 - y) / (y1 - y0) * fh  # noqa: E731
    if style == "stripes":
        for xa, xb in ((-0.34, -0.12), (0.12, 0.34)):
            fd.rectangle([fx(xa), 0, fx(xb), fy(0.52)], fill=acc)
    fd.rounded_rectangle([fx(-0.64), fy(0.50), fx(0.64), fy(0.30)], radius=18, fill=(16, 16, 18))
    for k in range(9):
        for j in range(3):
            cx, cy = fx(-0.56 + k * 0.14), fy(0.46 - j * 0.06)
            fd.polygon([(cx, cy - 6), (cx + 9, cy), (cx, cy + 6), (cx - 9, cy)], fill=(40, 40, 44))
    for xa, xb in ((-0.84, -0.40), (0.40, 0.84)):
        fd.polygon([(fx(xa), fy(0.70)), (fx(xb), fy(0.72)), (fx(xb), fy(0.56)), (fx(xa), fy(0.54))], fill=(24, 24, 28))
    fd.ellipse([fx(-0.05), fy(0.66), fx(0.05), fy(0.56)], fill=(236, 140, 172), outline=(240, 240, 240), width=2)
    im.paste(fr, (r.x0, r.y0))

    # 车尾（翻转 u：从后面看车的左侧在右）
    r = REG["rear"]
    bw, bh = r.x1 - r.x0, r.y1 - r.y0
    br = Image.new("RGB", (bw, bh), body)
    bd = ImageDraw.Draw(br)
    x0, x1, y0, y1 = REAR_BOX
    bx = lambda x: (x1 - x) / (x1 - x0) * bw  # noqa: E731
    by = lambda y: (y1 - y) / (y1 - y0) * bh  # noqa: E731
    if style == "stripes":
        for xa, xb in ((-0.34, -0.12), (0.12, 0.34)):
            bd.rectangle([bx(xb), 0, bx(xa), by(0.94)], fill=acc)
    if style == "fade":
        bd.rectangle([0, 0, bw, bh], fill=mix(body, (18, 18, 22), 0.85))
    bd.rounded_rectangle([bx(0.92), by(0.94), bx(-0.92), by(0.68)], radius=10, fill=(20, 20, 24))   # 尾灯黑色饰板
    bd.text((bx(0.0), by(0.81)), "JINRAI", font=font(30, 900), fill=(236, 236, 236), anchor="mm")
    bd.rectangle([0, by(0.36), bw, bh], fill=(20, 20, 23))
    im.paste(br, (r.x0, r.y0))
    return im


# ------------------------------------------------------------------ 车型描述（build.py 读取）
CAR_ID = "jinrai"
NAMES = {"zh_cn": "迅雷 改装跑车", "en_us": "Jinrai Tuned Coupe", "ja_jp": "迅雷 チューンドクーペ"}
CATALOG = {"type": {"zh_cn": "改装跑车", "en_us": "Tuned coupe", "ja_jp": "チューンドクーペ"},
           "drive": "FR", "engine": {"zh_cn": "2.5 直六双涡轮", "en_us": "2.5 L I6 twin-turbo", "ja_jp": "2.5L 直6ツインターボ"},
           "power_ps": 280, "class": "S", "price": 45000}

# 原创部件（数据：槽位与空力；外观就是车身 OBJ 里的 part_tsubame_wing）
PARTS = [
    ("tsubame_wing", {"_comment": "樱途原创「燕」鹅颈尾翼，只装得上迅雷。角度可调 0.5〜1.3 m²", "slot": "rear_wing",
                      "order": 30, "cars": ["sakura_cars:jinrai"], "aero": {"rear": [0.5, 1.3], "angle": 0.4}},
     {"zh_cn": "「燕」鹅颈尾翼", "en_us": "Tsubame Swan-Neck Wing", "ja_jp": "「燕」スワンネックウイング"}),
]


def looks(ns: str) -> dict:
    show = lambda *o: {"show": list(o)}  # noqa: E731
    return {
        "_comment": "迅雷 JINRAI 改装跑车（樱途原创）。网格按实车 ×1.2 建，轴距与诸元一致。尾翼、前唇、排气的外观都在车身 OBJ 的 part_* 对象里。",
        "designRideHeight": round(RIDE, 4),
        "seat": [0.40, -0.54, 0.25],
        "shadowRadius": 1.5,
        "sounds": {"engine": {"type": "i6", "pitch": 1.04, "load": 1.2}, "turbo": {"pitch": 0.95}},
        "parts": {
            f"{ns}:tsubame_wing": show("part_tsubame_wing"),
            "kurumamod:gt_wing": show("part_gt_wing"),
            "kurumamod:gt_wing_low": show("part_gt_wing_low"),
            "kurumamod:ducktail": show("part_ducktail"),
            "kurumamod:front_lip": show("part_front_lip"),
            "kurumamod:front_splitter": show("part_front_splitter"),
            "kurumamod:stock_muffler": show("part_exhaust-stock"),
            "kurumamod:sport_muffler": show("part_exhaust-sport"),
            "kurumamod:twin_muffler": show("part_exhaust-twin"),
            "kurumamod:straight_pipe": show("part_exhaust-straight"),
        },
    }


def spec(ns: str) -> dict:
    return {
        "_comment": "2.5 直六双涡轮后驱：绞牙短行程硬悬挂、高锁止限滑、45° 大转角、辅助几乎全关。漂移和山路用。",
        "order": 50,
        "values": {
            "wheel_base": WB, "track_width": TRACK, "wheel_radius": R,
            "mass": 1280.0, "weight_distribution": 0.53,
            "stroke": STROKE, "static_sag": SAG, "body_clearance": 0.12,
            "front_anti_roll": 6000.0, "rear_anti_roll": 3800.0,
            "front_bump_damping": 0.7, "front_rebound_damping": 1.3, "rear_bump_damping": 0.65, "rear_rebound_damping": 1.2,
            "friction": 1.05, "tire_falloff": 0.05,
            "peak_torque": 320.0, "peak_torque_rpm": 4400.0, "peak_power_rpm": 6800.0, "idle_rpm": 950.0, "redline_rpm": 7800.0,
            "engine_inertia": 0.14, "engine_brake": 75.0,
            "gear_count": 6, "first_gear": 3.3, "top_gear": 0.80, "shift_time": 0.14,
            "drive_layout": 1, "diff_lock_ratio": 0.6, "diff_preload": 80.0,
            "abs": 0.15, "traction_control": 0.1, "rolling_resistance": 0.13,
            "drag_area": 0.68, "front_downforce": 0.06, "rear_downforce": 0.10,
            "_comment_steer": "最大转角 45° = 0.785 rad（漂移角度套件）",
            "max_steer": 0.785, "steer_rate": 0.16,
        },
        "default_parts": {
            "wheel": f"{ns}:dish_wheel_bronze",
            "tire": {"part": "kurumamod:tire_normal", "removable": True},
            "turbo": {"part": "kurumamod:turbo_stock", "removable": True},
            "blowoff": {"part": "kurumamod:blowoff_atmospheric", "removable": True},
            "exhaust": {"part": "kurumamod:sport_muffler", "removable": True},
            "rear_wing": {"part": f"{ns}:tsubame_wing", "removable": True},
            "front_bumper": {"part": "kurumamod:front_lip", "removable": True},
            "plate": {"part": "kurumamod:plate_jp_private", "removable": True},
        },
    }


def paint_textures():
    return [(pid, {"zh_cn": zh, "en_us": en, "ja_jp": ja}, body, draw_atlas(body, acc, acc2, style))
            for pid, zh, en, ja, body, acc, acc2, style in PAINTS]


def preview_wheels() -> dict:
    return {"wheelbase": WB, "track": TRACK, "radius": R, "wheel": "dish_wheel", "wheel_tex": "dish_wheel_bronze",
            "show_parts": ["part_tsubame_wing", "part_front_lip", "part_exhaust-sport"]}
