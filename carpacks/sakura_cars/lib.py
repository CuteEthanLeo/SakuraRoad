"""车包生成器的公用部分：路径、字体、颜色工具、截面放样、旋转体、JSON。"""
from __future__ import annotations

import json
import math
from pathlib import Path

from PIL import ImageFont

from mesh import Mesh, Region  # noqa: F401  （给各车型模块转出）

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FONT = ROOT / ".cache" / "fonts" / "NotoSansSC[wght].ttf"
ATLAS = 1024


def smooth(t: float) -> float:
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3])


def mix(a, b, t):
    return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


def font(size: int, weight: int = 800) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(FONT), size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:  # noqa: BLE001
        pass
    return f


def std_section(yt: float, yb: float, W: float, Wt: float, belt: float, crease: float, rc: float, win_gap: float = 0.07):
    """通用车身横截面（从车头往后看前一个截面时的绕序，见 car_inaho.build_cab 的推导）。

    yt 顶高、yb 底高、W 腰线以下半宽、Wt 车顶处半宽、belt 腰线、crease 下腰线、rc 车顶圆角。
    当顶高低于腰线（发动机盖、车尾平台）时自动把腰线压到顶下，侧窗段退化为 0 长度（不出面）。
    返回 (点列表 [(x, y)], 每条边的标签)。
    """
    rc = max(0.015, min(rc, (yt - yb) * 0.45))
    belt_eff = min(belt, yt - rc - 0.015)
    ywt = max(yt - rc - win_gap, belt_eff)
    crease = min(max(crease, yb + 0.01), belt_eff - 0.01)
    T = Wt - rc
    pts, tags = [], []

    def add(p, tag):
        pts.append(p)
        tags.append(tag)

    for x in (-T, -T / 2, 0.0, T / 2):
        add((x, yt), "top")
    add((T, yt), "corner")
    for th in (30, 60):
        a = math.radians(th)
        add((T + rc * math.sin(a), yt - rc + rc * math.cos(a)), "corner")
    add((Wt, yt - rc), "side_hi")
    add((Wt, ywt), "side_win")
    add((W, belt_eff), "side_mid")
    add((W, crease), "side_low")
    add((W, yb), "bottom")
    add((-W, yb), "side_low")
    add((-W, crease), "side_mid")
    add((-W, belt_eff), "side_win")
    add((-Wt, ywt), "side_hi")
    add((-Wt, yt - rc), "corner")
    for th in (60, 30):
        a = math.radians(th)
        add((-T - rc * math.sin(a), yt - rc + rc * math.cos(a)), "corner")
    return pts, tags


def loft(m: Mesh, zs: list[float], section, classify, front_cap=None, rear_cap=None) -> None:
    """沿 Z 放样：zs 从车头往车尾递减。classify(tag, z_mid, x_mid) → (对象名, 区域名, planar 或 None, 材质)。

    front_cap / rear_cap = (对象名, 区域名, planar) 或 None。
    """
    secs = [section(z) for z in zs]
    n = len(secs[0][0])
    for i in range(len(zs) - 1):
        za, zb = zs[i], zs[i + 1]
        (pa, tags), (pb, _) = secs[i], secs[i + 1]
        for k in range(n):
            k2 = (k + 1) % n
            quad = [(pa[k][0], pa[k][1], za), (pa[k2][0], pa[k2][1], za),
                    (pb[k2][0], pb[k2][1], zb), (pb[k][0], pb[k][1], zb)]
            xm = sum(p[0] for p in quad) / 4
            obj, reg, planar, mat = classify(tags[k], (za + zb) / 2, xm)
            m.face(quad, obj, reg, planar, mat=mat)
    if front_cap:
        ring = [(x, y, zs[0]) for x, y in secs[0][0]]
        m.fan(list(reversed(ring)), front_cap[0], front_cap[1], front_cap[2])
    if rear_cap:
        ring = [(x, y, zs[-1]) for x, y in secs[-1][0]]
        m.fan(ring, rear_cap[0], rear_cap[1], rear_cap[2])


def revolve(m: Mesh, profile, obj, paint, seg=24, planar=None):
    """绕 X 轴的旋转面。profile = [(x, r)] 由内向外排，朝 +X 的一面是正面。"""
    rings = []
    for x, r in profile:
        rings.append([(x, r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg)) for k in range(seg)])
    for i in range(len(rings) - 1):
        for k in range(seg):
            k2 = (k + 1) % seg
            m.face([rings[i][k], rings[i + 1][k], rings[i + 1][k2], rings[i][k2]], obj, paint, planar)


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def oriented_face(m: Mesh, pts, center, obj: str, paint: str, planar=None, mat: str = "body") -> None:
    """按「法线背离 center」自动定绕序再出面（凸体零件用，省得手推绕序）。"""
    n = [0.0, 0.0, 0.0]
    for i in range(1, len(pts) - 1):
        a = [pts[i][k] - pts[0][k] for k in range(3)]
        b = [pts[i + 1][k] - pts[0][k] for k in range(3)]
        n = [n[0] + a[1] * b[2] - a[2] * b[1], n[1] + a[2] * b[0] - a[0] * b[2], n[2] + a[0] * b[1] - a[1] * b[0]]
    c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
    if sum(n[k] * (c[k] - center[k]) for k in range(3)) < 0:
        pts = list(reversed(pts))
    m.face(pts, obj, paint, planar, mat=mat)


def prism_x(m: Mesh, x0: float, x1: float, poly_zy, obj: str, paint, center=None) -> None:
    """把 (z, y) 平面里的凸多边形沿 X 从 x0 拉到 x1，成一个凸棱柱（尾翼、侧板、楔形件）。

    paint 可以是区域名，或 {"side": .., "cap": ..}。"""
    P = (lambda k: paint) if isinstance(paint, str) else (lambda k: paint.get(k, paint.get("*")))  # noqa: E731
    n = len(poly_zy)
    cz = sum(p[0] for p in poly_zy) / n
    cy = sum(p[1] for p in poly_zy) / n
    c = center or ((x0 + x1) / 2, cy, cz)
    for i in range(n):
        (za, ya), (zb, yb) = poly_zy[i], poly_zy[(i + 1) % n]
        oriented_face(m, [(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)], c, obj, P("side"))
    oriented_face(m, [(x0, y, z) for z, y in poly_zy], c, obj, P("cap"))
    oriented_face(m, [(x1, y, z) for z, y in poly_zy], c, obj, P("cap"))


def wheel_wells(m: Mesh, axles, R: float, arch: float, x_in: float, x_out: float, y_floor: float = 0.22,
                z_lim: tuple[float, float] = (-9.0, 9.0)) -> None:
    """轮罩内衬：轮胎内侧一道黑墙 + 拱顶一块黑板，挡住从轮拱看进车厢（行李、座椅会穿帮）。

    黑墙前后各多伸 0.18 m（斜着看也挡得住），但不超出 z_lim（车头车尾很短的车要夹住，免得穿出车身）。"""
    for a in axles:
        for s in (1, -1):
            xa, xb = sorted((s * x_in, s * (x_in - 0.03)))
            m.box(xa, xb, y_floor, R + arch, max(a - arch - 0.18, z_lim[0]), min(a + arch + 0.18, z_lim[1]), "body", "black")
            xa, xb = sorted((s * (x_in - 0.03), s * x_out))
            m.box(xa, xb, R + arch - 0.02, R + arch, a - arch, a + arch, "body", "black")
