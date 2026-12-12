"""稻穗 INAHO 轻卡（樱途原创）：驾驶室前置平头 + 三面翻板货斗 + 护窗架。按实车比例 ×1.2。"""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

from lib import ATLAS, Mesh, Region, font, shade, smooth, std_section  # noqa: F401

# ------------------------------------------------------------------ 尺寸（米，OBJ 坐标：+Z 车头、+Y 上、+X 车左）
S = 1.2
WB = 1.90 * S            # 轴距 2.28
ZF, ZR = WB / 2, -WB / 2  # 前轴 +1.14，后轴 −1.14
R = 0.28 * S             # 轮胎半径 ≈ 0.336
TRACK = 1.30 * S         # 轮距 1.56
HW = 0.885               # 车身半宽（全宽 1.77）
Z_FRONT, Z_CAB_BACK = 1.98, 0.48
Z_BED_FRONT, Z_REAR = 0.43, -2.10
BED_FLOOR = 0.80
GATE_TOP = 1.16
ROOF = 2.13
BELT = 1.28
ARCH_R = 0.42
STROKE, SAG = 0.22, 0.40
RIDE = STROKE * (1 - SAG) + R   # 静止时底盘基准面高度 → designRideHeight

REG = {  # 贴图集区域（像素）
    "paint": Region(0, 0, 64, 64), "black": Region(64, 0, 128, 64), "chrome": Region(128, 0, 192, 64),
    "steel": Region(192, 0, 256, 64), "white": Region(256, 0, 320, 64), "amber": Region(320, 0, 384, 64),
    "red": Region(384, 0, 448, 64), "glass": Region(448, 0, 512, 64), "interior": Region(512, 0, 576, 64),
    "seat": Region(576, 0, 640, 64), "paint_dark": Region(640, 0, 704, 64), "rubber": Region(704, 0, 768, 64),
    "bed": Region(0, 128, 512, 512), "gate": Region(512, 128, 1024, 384), "gate_in": Region(512, 384, 1024, 512),
    "side": Region(0, 512, 1024, 768), "front": Region(0, 768, 512, 1024), "rear_cab": Region(512, 768, 1024, 1024),
}

PAINTS = [  # (id, 中文名, 英文名, 日文名, 颜色)
    ("white", "雪白", "Snow White", "スノーホワイト", (238, 239, 235)),
    ("silver", "银灰", "Silver", "シルバー", (178, 184, 190)),
    ("sky", "天空蓝", "Sky Blue", "スカイブルー", (132, 190, 226)),
    ("sakura", "樱花粉", "Sakura Pink", "さくらピンク", (243, 176, 198)),
    ("matcha", "抹茶绿", "Matcha Green", "抹茶グリーン", (118, 150, 76)),
]


# ------------------------------------------------------------------ 驾驶室轮廓
def y_top(z: float) -> float:
    if z >= 1.955:
        return 1.18
    if z >= 1.68:
        return 1.20 + (2.02 - 1.20) * (1.955 - z) / (1.955 - 1.68)
    if z >= 1.45:
        return 2.02 + (ROOF - 2.02) * smooth((1.68 - z) / 0.23)
    if z >= 0.62:
        return ROOF
    return ROOF - 0.07 * ((0.62 - z) / 0.14) ** 2


def y_bottom(z: float) -> float:
    base = 0.44
    d = z - ZF
    if abs(d) < ARCH_R:
        return max(base, R + math.sqrt(ARCH_R ** 2 - d * d))
    return base


def half_width(z: float) -> float:
    if z > 1.90:
        return HW - 0.05 * ((z - 1.90) / 0.08) ** 2
    return HW


def section(z: float):
    """驾驶室横截面（通用截面，参数见 lib.std_section）。"""
    W = half_width(z)
    yt = y_top(z)
    return std_section(yt, y_bottom(z), W, W - 0.045, BELT, 0.80, min(0.085, max(0.02, (yt - BELT) * 0.5)))


def z_samples() -> list[float]:
    zs = {Z_FRONT, 1.955, 1.68, 1.66, 1.45, 0.62, Z_CAB_BACK, ZF - ARCH_R, ZF + ARCH_R, 1.90, 1.94}
    z = Z_FRONT
    while z > Z_CAB_BACK:
        zs.add(round(z, 4))
        z -= 0.04
    for k in range(-10, 11):  # 轮拱处加密
        zs.add(round(ZF + ARCH_R * k / 10.0, 4))
    return sorted((z for z in zs if Z_CAB_BACK <= z <= Z_FRONT), reverse=True)


def side_planar():
    return (2, 1, Z_CAB_BACK, Z_FRONT, 0.44, ROOF, False)


def build_cab(m: Mesh) -> None:
    zs = z_samples()
    secs = [section(z) for z in zs]
    n = len(secs[0][0])
    for i in range(len(zs) - 1):
        za, zb = zs[i], zs[i + 1]
        zm = (za + zb) / 2
        (pa, tags), (pb, _) = secs[i], secs[i + 1]
        for k in range(n):
            k2 = (k + 1) % n
            quad = [(pa[k][0], pa[k][1], za), (pa[k2][0], pa[k2][1], za), (pb[k2][0], pb[k2][1], zb), (pb[k][0], pb[k][1], zb)]
            tag = tags[k]
            if tag == "top":
                if 1.68 <= zm <= 1.95:
                    m.face(quad, "glass_front", "glass", mat="glass")
                else:
                    m.face(quad, "body", "paint")
            elif tag == "side_win" and 0.62 <= zm <= 1.66:
                m.face(quad, "glass_side", "glass", mat="glass")
            elif tag == "bottom":
                m.face(quad, "body", "black")
            elif tag in ("side_mid", "side_low", "side_win", "side_hi"):
                m.face(quad, "body", "side", side_planar())
            else:
                m.face(quad, "body", "paint")
    # 前脸、后墙
    front = [(x, y, Z_FRONT) for x, y in secs[0][0]]
    m.fan(list(reversed(front)), "body", "front", (0, 1, -HW, HW, 0.44, 1.20, False))
    back = [(x, y, Z_CAB_BACK) for x, y in secs[-1][0]]
    m.fan(back, "body", "rear_cab", (0, 1, -HW, HW, 0.44, ROOF, True))


def build_front(m: Mesh) -> None:
    # 保险杠（树脂黑）
    m.box(-HW - 0.005, HW + 0.005, 0.26, 0.45, 1.88, 2.02, "body", {"*": "black"})
    for s in (1, -1):
        x = s * 0.60
        # 大灯：镀铬圈 + 灯罩（light_head，UV 塌缩到白点，颜色由游戏给）
        m.disc((x, 0.98, Z_FRONT + 0.004), (0, 0, 1), 0.128, "body", "chrome", seg=20)
        m.disc((x, 0.98, Z_FRONT + 0.008), (0, 0, 1), 0.100, "light_head", "white", seg=20)
        # 转向灯（琥珀色，普通车身件）
        m.box(x - 0.07, x + 0.07, 0.76, 0.82, Z_FRONT - 0.01, Z_FRONT + 0.012, "body", {"*": "amber"})


def build_mirrors(m: Mesh) -> None:
    for s, name in ((1, "mirror_left"), (-1, "mirror_right")):
        x0 = s * (HW - 0.02)
        m.tube((x0, 1.30, 1.86), (s * 1.02, 1.44, 1.90), 0.014, "body", "black", seg=6)
        xa, xb = sorted((s * 1.00, s * 1.075))
        m.box(xa, xb, 1.36, 1.60, 1.865, 1.95, "body_mirror", {"*": "black"})
        # 镜面：朝后（−Z），单独对象
        xa2, xb2 = sorted((s * 1.006, s * 1.069))
        m.face([(xb2, 1.37, 1.862), (xa2, 1.37, 1.862), (xa2, 1.59, 1.862), (xb2, 1.59, 1.862)][::1 if s > 0 else 1],
               name, "chrome")


def build_interior(m: Mesh) -> None:
    m.box(-HW + 0.06, HW - 0.06, 0.80, 0.86, 0.52, 1.92, "body", {"*": "interior"})             # 地板
    m.box(-HW + 0.10, HW - 0.10, 0.86, 1.08, 0.60, 1.04, "body", {"*": "seat"})                # 坐垫
    m.box(-HW + 0.10, HW - 0.10, 1.08, 1.66, 0.52, 0.62, "body", {"*": "seat"})                # 靠背
    m.box(-HW + 0.06, HW - 0.06, 1.04, 1.26, 1.70, 1.93, "body", {"*": "interior", "+y": "black"})  # 仪表台
    # 方向盘（右舵 → OBJ 的 −X 侧）：管柱 + 轮圈 + 三根辐条
    cx, cy, cz = -0.40, 1.40, 1.46
    a = math.radians(42)                       # 管柱与水平的夹角
    axis = (0.0, math.sin(a), -math.cos(a))    # 从仪表台指向驾驶员
    m.tube((cx, cy - 0.30 * axis[1], cz - 0.30 * axis[2]), (cx, cy - 0.03 * axis[1], cz - 0.03 * axis[2]),
           0.03, "body", "black", seg=8)
    m.torus((cx, cy, cz), axis, 0.19, 0.022, "steering_wheel", "rubber", seg=24, tseg=6)
    m.disc((cx, cy + 0.005 * axis[1], cz + 0.005 * axis[2]), axis, 0.055, "steering_wheel", "black", seg=12)
    u = (1.0, 0.0, 0.0)
    w = (0.0, axis[2], -axis[1])  # 盘面内与 u 垂直的方向
    for ang in (90, 210, 330):
        t = math.radians(ang)
        d = tuple(math.cos(t) * u[i] + math.sin(t) * w[i] for i in range(3))
        p0 = (cx + 0.05 * d[0], cy + 0.05 * d[1], cz + 0.05 * d[2])
        p1 = (cx + 0.18 * d[0], cy + 0.18 * d[1], cz + 0.18 * d[2])
        m.tube(p0, p1, 0.012, "steering_wheel", "rubber", seg=4, caps=False)


def build_bed(m: Mesh) -> None:
    gate_side = (2, 1, Z_REAR, Z_BED_FRONT, BED_FLOOR, GATE_TOP, False)
    # 货斗底板
    m.box(-HW, HW, BED_FLOOR - 0.05, BED_FLOOR, Z_REAR, Z_BED_FRONT, "body",
          {"*": "steel", "+y": "bed"}, {"+y": (0, 2, -HW, HW, Z_REAR, Z_BED_FRONT, False)})
    t = 0.035
    for s in (1, -1):  # 两侧翻板
        xa, xb = sorted((s * HW, s * (HW - t)))
        m.box(xa, xb, BED_FLOOR, GATE_TOP, Z_REAR + t, Z_BED_FRONT, "body",
              {"*": "paint", "+x" if s > 0 else "-x": "gate", "-x" if s > 0 else "+x": "gate_in"},
              {"+x" if s > 0 else "-x": gate_side, "-x" if s > 0 else "+x": gate_side})
    # 后翻板
    m.box(-HW, HW, BED_FLOOR, GATE_TOP, Z_REAR, Z_REAR + t, "body",
          {"*": "paint", "-z": "gate", "+z": "gate_in"},
          {"-z": (0, 1, -HW, HW, BED_FLOOR, GATE_TOP, True), "+z": (0, 1, -HW, HW, BED_FLOOR, GATE_TOP, False)})
    # 前挡板 + 护窗架（「鸟居」）
    m.box(-HW, HW, BED_FLOOR, 1.22, Z_BED_FRONT - t, Z_BED_FRONT, "body", {"*": "paint", "-z": "gate_in"},
          {"-z": (0, 1, -HW, HW, BED_FLOOR, 1.22, True)})
    zf = Z_BED_FRONT - 0.02
    for s in (1, -1):
        m.box(s * 0.80 - 0.025, s * 0.80 + 0.025, 1.22, 2.06, zf - 0.025, zf + 0.025, "body", "black")
    m.box(-0.825, 0.825, 2.03, 2.08, zf - 0.03, zf + 0.03, "body", "black")
    m.box(-0.80, 0.80, 1.62, 1.66, zf - 0.02, zf + 0.02, "body", "black")
    for x in (-0.48, -0.16, 0.16, 0.48):
        m.box(x - 0.012, x + 0.012, 1.22, 2.03, zf - 0.012, zf + 0.012, "body", "black")


def build_under(m: Mesh) -> None:
    for s in (1, -1):  # 大梁
        m.box(s * 0.42 - 0.04, s * 0.42 + 0.04, 0.56, 0.70, -2.02, 1.70, "body", "steel")
    m.tube((-0.80, R, ZR), (0.80, R, ZR), 0.05, "body", "steel", seg=8)         # 后桥
    m.tube((-0.80, R, ZF), (0.80, R, ZF), 0.04, "body", "steel", seg=8)         # 前悬挂横梁
    for s in (1, -1):
        m.box(s * 0.62 - 0.03, s * 0.62 + 0.03, R + 0.04, 0.58, ZR - 0.45, ZR + 0.45, "susp_leaf", "steel")  # 钢板弹簧
        m.box(s * 0.78 - 0.08, s * 0.78 + 0.08, 0.16, 0.56, -1.56, -1.54, "body", "rubber")                    # 挡泥板
    m.box(-0.30, 0.30, 0.42, 0.66, -0.55, 0.05, "body", "steel")                 # 油箱
    m.box(-0.86, 0.86, 0.40, 0.52, -2.13, -2.05, "body", "black")                # 后保险杠
    for s in (1, -1):  # 后组合灯：上红（尾灯）下白（倒车灯），灯罩朝后
        xa, xb = sorted((s * 0.64, s * 0.84))
        m.box(xa, xb, 0.52, 0.74, -2.14, -2.06, "body", "black")
        m.face([(xb, 0.63, -2.145), (xa, 0.63, -2.145), (xa, 0.73, -2.145), (xb, 0.73, -2.145)], "light_tail", "white")
        m.face([(xb, 0.53, -2.145), (xa, 0.53, -2.145), (xa, 0.61, -2.145), (xb, 0.61, -2.145)], "light_reverse", "white")


def build_body() -> Mesh:
    m = Mesh(REG, ATLAS)
    build_cab(m)
    build_front(m)
    build_mirrors(m)
    build_interior(m)
    build_bed(m)
    build_under(m)
    return m


# ------------------------------------------------------------------ 贴图
def draw_atlas(paint) -> Image.Image:
    im = Image.new("RGB", (ATLAS, ATLAS), (255, 0, 255))
    d = ImageDraw.Draw(im)
    solid = {"paint": paint, "black": (30, 31, 34), "chrome": (205, 209, 214), "steel": (43, 45, 48),
             "white": (255, 255, 255), "amber": (245, 166, 35), "red": (200, 32, 42), "glass": (40, 52, 64),
             "interior": (58, 60, 64), "seat": (74, 78, 92), "paint_dark": shade(paint, 0.7), "rubber": (24, 24, 26)}
    for k, c in solid.items():
        r = REG[k]
        d.rectangle([r.x0, r.y0, r.x1 - 1, r.y1 - 1], fill=c)

    # 驾驶室侧面：u = z（0.48 → 1.98），v = y（2.13 在上 → 0.44 在下）
    r = REG["side"]
    W, H = r.x1 - r.x0, r.y1 - r.y0
    zx = lambda z: r.x0 + (z - Z_CAB_BACK) / (Z_FRONT - Z_CAB_BACK) * W  # noqa: E731
    yy = lambda y: r.y0 + (ROOF - y) / (ROOF - 0.44) * H  # noqa: E731
    for i in range(H):
        d.line([(r.x0, r.y0 + i), (r.x1 - 1, r.y0 + i)], fill=shade(paint, 1.04 - 0.10 * i / H))
    seam = shade(paint, 0.55)
    d.line([(zx(0.64), yy(1.95)), (zx(0.64), yy(0.84))], fill=seam, width=3)        # 车门后缝
    d.line([(zx(1.78), yy(1.30)), (zx(1.78), yy(0.84))], fill=seam, width=3)        # 车门前缝
    d.line([(zx(0.64), yy(0.84)), (zx(1.78), yy(0.84))], fill=seam, width=3)        # 车门下缝
    d.rectangle([zx(0.62), yy(1.315), zx(1.70), yy(1.27)], fill=(26, 27, 30))        # 腰线黑胶条
    d.rounded_rectangle([zx(0.70), yy(1.21), zx(0.80), yy(1.17)], radius=4, fill=(35, 36, 40))  # 门把手
    d.line([(zx(0.48), yy(0.81)), (zx(1.98), yy(0.81))], fill=shade(paint, 1.12), width=2)      # 下腰线高光

    # 前脸：u = x（−0.885 → +0.885），v = y（1.20 在上 → 0.44 在下）
    r = REG["front"]
    W, H = r.x1 - r.x0, r.y1 - r.y0
    fx = lambda x: r.x0 + (x + HW) / (2 * HW) * W  # noqa: E731
    fy = lambda y: r.y0 + (1.20 - y) / (1.20 - 0.44) * H  # noqa: E731
    for i in range(H):
        d.line([(r.x0, r.y0 + i), (r.x1 - 1, r.y0 + i)], fill=shade(paint, 1.03 - 0.08 * i / H))
    d.rounded_rectangle([fx(-0.46), fy(0.76), fx(0.46), fy(0.60)], radius=10, fill=(28, 29, 32))  # 进气格栅
    for k in range(4):
        y = 0.735 - k * 0.04
        d.line([(fx(-0.43), fy(y)), (fx(0.43), fy(y))], fill=(70, 72, 78), width=3)
    for x in (-0.60, 0.60):  # 大灯后面的凹槽
        d.ellipse([fx(x - 0.14), fy(0.98 + 0.14), fx(x + 0.14), fy(0.98 - 0.14)], fill=(40, 41, 45))
    d.rounded_rectangle([fx(-0.20), fy(1.04), fx(0.20), fy(0.92)], radius=14, fill=(205, 209, 214))  # 铭牌
    f = font(40, 800)
    d.text(((fx(-0.20) + fx(0.20)) / 2, (fy(1.04) + fy(0.92)) / 2), "INAHO", font=f, fill=(40, 42, 48), anchor="mm")
    d.rectangle([fx(-HW), fy(0.52), fx(HW), fy(0.44)], fill=(30, 31, 34))  # 下护板

    # 驾驶室后墙：u = x（翻转），v = y（2.13 → 0.44）
    r = REG["rear_cab"]
    W, H = r.x1 - r.x0, r.y1 - r.y0
    bx = lambda x: r.x0 + (HW - x) / (2 * HW) * W  # noqa: E731
    by = lambda y: r.y0 + (ROOF - y) / (ROOF - 0.44) * H  # noqa: E731
    d.rectangle([r.x0, r.y0, r.x1 - 1, r.y1 - 1], fill=shade(paint, 0.96))
    d.rounded_rectangle([bx(0.60), by(2.00), bx(-0.60), by(1.46)], radius=22, fill=(22, 22, 24))
    d.rounded_rectangle([bx(0.57), by(1.97), bx(-0.57), by(1.49)], radius=18, fill=(46, 58, 70))
    d.line([(bx(0.50), by(1.93)), (bx(0.20), by(1.55))], fill=(90, 104, 118), width=6)  # 玻璃反光

    # 翻板外侧：油漆 + 三道压筋
    r = REG["gate"]
    W, H = r.x1 - r.x0, r.y1 - r.y0
    d.rectangle([r.x0, r.y0, r.x1 - 1, r.y1 - 1], fill=paint)
    for k in (0.28, 0.52, 0.76):
        y = r.y0 + k * H
        d.rectangle([r.x0, y - 7, r.x1 - 1, y - 1], fill=shade(paint, 1.12))
        d.rectangle([r.x0, y, r.x1 - 1, y + 6], fill=shade(paint, 0.78))
    d.rectangle([r.x0, r.y0, r.x1 - 1, r.y0 + 10], fill=shade(paint, 0.85))   # 上沿
    d.rectangle([r.x0, r.y1 - 12, r.x1 - 1, r.y1 - 1], fill=shade(paint, 0.7))  # 下沿/铰链
    r = REG["gate_in"]
    d.rectangle([r.x0, r.y0, r.x1 - 1, r.y1 - 1], fill=shade(paint, 0.86))

    # 货斗底板：顺车身方向的压筋（u = x，v = z）
    r = REG["bed"]
    W, H = r.x1 - r.x0, r.y1 - r.y0
    d.rectangle([r.x0, r.y0, r.x1 - 1, r.y1 - 1], fill=shade(paint, 0.82))
    for k in range(1, 12):
        x = r.x0 + k * W / 12
        d.rectangle([x - 4, r.y0, x - 1, r.y1 - 1], fill=shade(paint, 0.95))
        d.rectangle([x, r.y0, x + 3, r.y1 - 1], fill=shade(paint, 0.62))
    return im




# ------------------------------------------------------------------ 车型描述（build.py 读取）
CAR_ID = "inaho"
NAMES = {"zh_cn": "稻穗 轻卡", "en_us": "Inaho Kei Truck", "ja_jp": "稲穂 軽トラ"}
CATALOG = {"type": {"zh_cn": "轻卡", "en_us": "Kei truck", "ja_jp": "軽トラ"},
           "drive": "4WD", "engine": {"zh_cn": "660cc 三缸自然吸气", "en_us": "660 cc I3", "ja_jp": "660cc 3気筒"},
           "power_ps": 46, "class": "D", "price": 0}


def looks(ns: str) -> dict:
    return {
        "_comment": "稻穗 INAHO 轻卡（樱途原创）。网格按实车 ×1.2 建，轴距与诸元 wheel_base 一致，所以不写 designWheelBase。",
        "_designRideHeight": "静止时底盘基准面高度 = 剩余行程 stroke×(1−static_sag) + 轮胎半径",
        "designRideHeight": round(RIDE, 4),
        "seat": [0.40, 0.0, -0.86],
        "shadowRadius": 1.3,
        "sounds": {"engine": {"type": "i4", "pitch": 1.32, "load": 1.1}, "shift": {"pitch": 1.1}},
    }


def spec(ns: str) -> dict:
    return {
        "_comment": "轻卡：660cc 自然吸气 3 缸（约 46 PS）、分时四驱（后驱为主）、前独立后钢板弹簧。慢，但轻、好玩、能下田。",
        "order": 30,
        "values": {
            "wheel_base": round(WB, 3), "track_width": round(TRACK, 3), "wheel_radius": round(R, 3),
            "mass": 780.0, "weight_distribution": 0.52,
            "stroke": STROKE, "static_sag": SAG, "body_clearance": 0.20,
            "rear_solid_axle": 1, "front_anti_roll": 1800.0, "rear_anti_roll": 600.0,
            "front_bump_damping": 0.5, "front_rebound_damping": 0.9, "rear_bump_damping": 0.5, "rear_rebound_damping": 0.9,
            "friction": 0.92, "tire_falloff": 0.08,
            "peak_torque": 64.0, "peak_torque_rpm": 3800.0, "peak_power_rpm": 5800.0, "idle_rpm": 850.0, "redline_rpm": 6600.0,
            "engine_inertia": 0.08, "engine_brake": 35.0,
            "gear_count": 5, "first_gear": 5.0, "top_gear": 0.95, "shift_time": 0.4,
            "drive_layout": 2, "torque_split": 0.7, "center_diff_lock": 0.6,
            "abs": 0.5, "rolling_resistance": 0.18, "drag_area": 1.25,
            "_comment_steer": "轻卡转弯半径很小：最大转角 40° = 0.698 rad",
            "max_steer": 0.698, "steer_rate": 0.3,
        },
        "default_parts": {
            "wheel": f"{ns}:steel_wheel",
            "plate": {"part": "kurumamod:plate_jp_kei", "removable": True},
        },
    }


def preview_wheels() -> dict:
    """离线预览用：轴距、轮距、轮胎半径、默认轮毂。"""
    return {"wheelbase": WB, "track": TRACK, "radius": R, "wheel": "steel_wheel"}


def paint_textures():
    """[(配色 id, {语言: 名称}, 色样 RGB, 贴图)]，第一个是出厂色。"""
    return [(pid, {"zh_cn": zh, "en_us": en, "ja_jp": ja}, color, draw_atlas(color)) for pid, zh, en, ja, color in PAINTS]
