"""全岛道路网设计：控制点（手写）+ 山路 A* 选线 + 纵断面 + 立交处理。"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from . import layout as L
from .roads import CLASSES, CostGrid, Road, astar, catmull_rom, grade_road, relax, resample, simplify, smooth_line
from .terrain import TERRAIN

ROOT = Path(__file__).resolve().parents[2]
VIADUCT_E = 76.0          # 首都高式高架桥面（可行走高度）


def city_xy(x, z):
    return x + L.CITY_OFFSET[0], z + L.CITY_OFFSET[1]


def route4_points() -> list[tuple[float, float]]:
    """首都高 4 号新宿线（OSM）→ 世界坐标的中线控制点（两条单向车道取平均）。"""
    data = json.loads((ROOT / "out" / "city" / "motorways.json").read_text(encoding="utf-8"))
    pts = []
    for w in data:
        if w["hw"] == "motorway" and w["ref"] == "4":
            line = resample(np.array(w["pts"], dtype=float), 4.0)
            pts.append(line)
    P = np.vstack(pts)
    bins = np.arange(-1260, 1200, 60)
    out = []
    for b in bins:
        m = (P[:, 0] >= b) & (P[:, 0] < b + 60)
        if m.any():
            out.append((float(P[m, 0].mean()), float(P[m, 1].mean())))
    line = smooth_line(np.array(out), 3)
    return [city_xy(x, z) for x, z in line]


class Net:
    def __init__(self):
        self.roads: list[Road] = []
        self.by_name: dict[str, Road] = {}
        self.junctions: list[tuple[float, float, float]] = []
        self.report: list[dict] = []

    def add(self, name, cls, pts, closed=False, fixed=None, force_deck=None, join_start=None, join_end=None,
            min_e=None, tags=None, step_smooth=0) -> Road:
        pts = list(pts)
        snaps = {}
        for end, tgt in (("start", join_start), ("end", join_end)):
            if tgt is None:
                continue
            other = self.by_name[tgt]
            k = other.nearest(*(pts[0] if end == "start" else pts[-1]))
            snaps[end] = (other, k)
            if end == "start":
                pts[0] = tuple(other.xz[k])
            else:
                pts[-1] = tuple(other.xz[k])
        xz = catmull_rom(pts, 1.0, closed=closed)
        if step_smooth:
            xz = resample(smooth_line(xz, step_smooth), 1.0)
        xz = resample(relax(xz, CLASSES[cls].min_radius, closed), 1.0)
        r = Road(name, CLASSES[cls], xz, closed=closed, tags=tags or {})
        fx = dict(fixed) if isinstance(fixed, dict) else {}
        for end, (other, k) in snaps.items():
            i_self = 0 if end == "start" else r.n - 1
            r.xz[i_self] = other.xz[k]
            fx[i_self] = float(other.e[k])
            self.junctions.append((float(other.xz[k, 0]), float(other.xz[k, 1]), other.cls.W + r.cls.W + 6.0))
        fd = None
        if force_deck is not None:
            fd = force_deck(r)
        if callable(fixed):
            fx.update(fixed(r))
        grade_road(r, fx, fd, min_e)
        self.roads.append(r)
        self.by_name[name] = r
        return r

    def astar_route(self, waypoints, gmax, bounds_pad=500, cell=6, tol=10.0, closed=False):
        pts = [waypoints[0]]
        for a, b in zip(waypoints[:-1], waypoints[1:]):
            x0 = min(a[0], b[0]) - bounds_pad
            z0 = min(a[1], b[1]) - bounds_pad
            x1 = max(a[0], b[0]) + bounds_pad
            z1 = max(a[1], b[1]) + bounds_pad
            grid = CostGrid((int(x0), int(z0), int(x1), int(z1)), cell)
            path = astar(grid, a, b, gmax)
            pts += path[1:-1] + [b]
        line = smooth_line(resample(np.array(pts), 2.0), 9)
        if closed:
            return simplify(line[:-6], tol)
        return simplify(line, tol)

    # ---- 立交：低等级路与高速平面相交时改成上跨/下穿 ----
    def separate(self, upper: str, lowers: list[str]) -> None:
        A = self.by_name[upper]
        for name in lowers:
            B = self.by_name[name]
            hits = crossings(A.xz, B.xz)
            for ia, ib in hits:
                if any((B.xz[ib, 0] - jx) ** 2 + (B.xz[ib, 1] - jz) ** 2 < (jr + 10) ** 2 for jx, jz, jr in self.junctions):
                    continue
                ea, eb = A.e[ia], B.e[ib]
                if A.kind[ia] == 2 or abs(ea - eb) >= 8 or (A.kind[ia] == 1 and eb < ea - 7.5):
                    continue
                over = ea + 8.0
                under = ea - 8.0
                walk = TERRAIN.sample(np.array([B.xz[ib, 0]]), np.array([B.xz[ib, 1]]))["H"][0] + 1
                if abs(under - walk) < abs(over - walk) and A.kind[ia] != 0 or (under > 63 and abs(under - walk) < 6):
                    # 下穿：高速在交点处架桥
                    lo, hi = max(0, ia - (B.cls.W + 8)), min(A.n, ia + B.cls.W + 9)
                    A.kind[lo:hi] = 1
                    fx = {ib: under}
                    grade_road(B, fx, None)
                else:
                    fx = {ib: over}
                    span = A.cls.W + 7
                    fd = np.zeros(B.n, dtype=bool)
                    fd[max(0, ib - span): ib + span + 1] = True
                    grade_road(B, fx, fd)
                self.report.append({"cross": [upper, name], "at": [round(float(B.xz[ib, 0])), round(float(B.xz[ib, 1]))]})


def crossings(P: np.ndarray, Q: np.ndarray, step: int = 4) -> list[tuple[int, int]]:
    """两条折线（每 step 个样点取一段）的交点样点下标。"""
    out = []
    p = P[::step]
    q = Q[::step]
    for i in range(len(p) - 1):
        a, b = p[i], p[i + 1]
        mnx, mxx = min(a[0], b[0]), max(a[0], b[0])
        mnz, mxz = min(a[1], b[1]), max(a[1], b[1])
        c0, c1 = q[:-1], q[1:]
        m = (np.maximum(c0[:, 0], c1[:, 0]) >= mnx) & (np.minimum(c0[:, 0], c1[:, 0]) <= mxx) & \
            (np.maximum(c0[:, 1], c1[:, 1]) >= mnz) & (np.minimum(c0[:, 1], c1[:, 1]) <= mxz)
        for j in np.nonzero(m)[0]:
            c, d = c0[j], c1[j]
            den = (b[0] - a[0]) * (d[1] - c[1]) - (b[1] - a[1]) * (d[0] - c[0])
            if abs(den) < 1e-9:
                continue
            t = ((c[0] - a[0]) * (d[1] - c[1]) - (c[1] - a[1]) * (d[0] - c[0])) / den
            u = ((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / den
            if 0 <= t <= 1 and 0 <= u <= 1:
                out.append((min(i * step + int(t * step), len(P) - 1), min(j * step + int(u * step), len(Q) - 1)))
    return out


def in_city(r: Road, margin: float = 30) -> np.ndarray:
    x0, z0, x1, z1 = TERRAIN.city_rect
    x, z = r.xz[:, 0], r.xz[:, 1]
    return (x > x0 - margin) & (x < x1 + margin) & (z > z0 - margin) & (z < z1 + margin)


def build_network() -> Net:
    net = Net()
    cx0, cz0, cx1, cz1 = TERRAIN.city_rect
    # ---------------- 高速环线（含首都高式高架） ----------------
    r4 = route4_points()
    loop = r4 + [
        (4330, -330), (4380, 120), (4180, 520), (3820, 820), (3430, 1260), (3260, 1780), (3230, 2250),
        (2880, 2440), (2200, 2400), (1500, 2440), (800, 2480), (120, 2450), (-450, 2500),
        (-850, 2660), (-1350, 2760), (-1850, 2700), (-2350, 2430), (-2850, 2120), (-3400, 1560),
        (-3900, 820), (-4130, -80), (-4040, -1000), (-3650, -1800), (-3000, -2380), (-2200, -2580),
        (-1500, -2380), (-850, -1930), (-150, -1380), (550, -980), (1150, -700), (1550, -520),
    ]

    def city_fixed(r):
        m = in_city(r, 40)
        return {int(i): VIADUCT_E for i in np.nonzero(m)[0]}

    net.add("expressway", "expressway", loop, closed=True, fixed=city_fixed,
            force_deck=lambda r: in_city(r, 40))
    # ---------------- 城区环路 ----------------
    o, rr = 16, 50
    ring = [(cx0 - o + rr, cz0 - o), (cx1 + o - rr, cz0 - o), (cx1 + o, cz0 - o + rr), (cx1 + o, cz1 + o - rr),
            (cx1 + o - rr, cz1 + o), (cx0 - o + rr, cz1 + o), (cx0 - o, cz1 + o - rr), (cx0 - o, cz0 - o + rr)]
    net.add("city_ring", "arterial", ring, closed=True)
    # 高速 ↔ 城区环路（城西）
    net.add("city_link_w", "ramp", [(1420, -560), (1600, -700), (cx0 - o, -820)], join_start="expressway", join_end="city_ring")
    # ---------------- 节日中心 ----------------
    hp = L.HUB_PLAZA
    pz0, pz1, px1 = hp[1] - 75, hp[1] + 75, hp[0] + 90
    net.add("hub_link", "highway", [(900, -845), (870, -400), (720, 0), (hp[0] + 40, 380), (hp[0] + 20, pz0 + 6)], join_start="expressway")
    net.add("hub_city", "arterial", [(hp[0] + 120, hp[1] - 400), (1000, 110), (1500, 70), (cx0 - o, 45)],
            join_start="hub_link", join_end="city_ring")
    net.add("hub_south", "highway", [(hp[0], pz1 - 6), (hp[0] + 10, 1200), (620, 1650), (760, 2100), (820, 2470)], join_end="expressway")
    net.add("circuit", "circuit", L.CIRCUIT, closed=True)
    net.add("pit_link", "plaza", [(px1 - 6, hp[1] - 60), (800, 690), (900, 660), (960, 640)], join_end="circuit")
    # ---------------- 海岸 ----------------
    net.add("coast134", "highway", [(2600, 2520), (2200, 2590), (1700, 2630), (1100, 2700), (500, 2690),
                                    (0, 2700), (-420, 2800), (-650, 2900)], join_start="expressway")
    net.add("enoshima_br", "rural", [(L.ISLET[0], 2690), (L.ISLET[0], 2850), (L.ISLET[0] + 10, 3000)], join_start="coast134")
    net.add("miura", "touge", net.astar_route([(3240, 2300), (3520, 2800), (3640, 3330)], 0.10, 300), join_start="expressway")
    # ---------------- 箱根 ----------------
    hk = L.HAKONE
    net.add("hakone_turnpike", "touge", net.astar_route([(-420, 2520), (-200, 1900), (-420, 1290)], 0.10, 400),
            join_start="expressway")
    net.add("hakone_skyline", "touge", net.astar_route([(-420, 1290), (-950, 1060), (-1500, 1250), (-1620, 1900)], 0.10, 300),
            join_start="hakone_turnpike")
    net.add("hakone_lake", "touge", net.astar_route([(-1620, 1900), (-1330, 2080), (-900, 2120), (-560, 2380), (-520, 2560)], 0.10, 260),
            join_start="hakone_skyline", join_end="expressway")
    net.add("hakone_fuji", "highway", net.astar_route([(-1450, 1160), (-1900, 800), (-2250, 420)], 0.08, 400),
            join_start="hakone_skyline")
    # ---------------- 富士山 ----------------
    fx, fz = L.FUJI
    net.add("fuji_south", "touge", net.astar_route([(-2250, 420), (-2330, 180), (L.FUJI5_S[0], L.FUJI5_S[1])], 0.10, 300),
            join_start="hakone_fuji")
    net.add("fuji_lakes", "highway", net.astar_route([(-3350, -1300), (-2900, -1550), (-2200, -1600), (-1500, -1150), (-850, -1000)], 0.08, 350))
    net.add("fuji_ic", "highway", net.astar_route([(-2200, -2560), (-2230, -2050), (-2200, -1600)], 0.08, 300),
            join_start="expressway", join_end="fuji_lakes")
    net.add("fuji_subaru", "touge", net.astar_route([(-2200, -1600), (-2150, -1150), (-2330, -930), (L.FUJI5_N[0], L.FUJI5_N[1])], 0.10, 300),
            join_start="fuji_lakes")
    ring_pts = [(fx + 400 * math.cos(a), fz + 400 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 11)[:-1]]
    ring_route = net.astar_route(ring_pts + [ring_pts[0]], 0.12, 160, cell=5, tol=6, closed=True)
    net.add("fuji_ochudo", "gravel", ring_route, closed=True)
    # ---------------- 关东平原 ----------------
    net.add("country_main", "highway", [(cx0 - o, -1350), (1150, -1520), (650, -2050), (320, -2800), (-250, -3150),
                                        (-950, -3000), (-1450, -2650)], join_start="city_ring", join_end="expressway")
    net.add("country_n", "rural", [(320, -2800), (900, -3200), (1600, -3150), (2300, -2850), (2700, -2400), (cx0 - o + 600, cz0 - o)],
            join_start="country_main", join_end="city_ring")
    net.add("farm_w", "gravel", [(-250, -3150), (-500, -2550), (-150, -2150), (450, -2250), (650, -2050)],
            join_start="country_main", join_end="country_main")
    net.add("farm_e", "gravel", [(900, -3200), (1050, -2650), (1500, -2400), (1650, -1900), (1150, -1520)],
            join_start="country_n", join_end="country_main")
    net.add("lake_link", "rural", [(-850, -1000), (-500, -1250), (-150, -1380)], join_start="fuji_lakes", join_end="expressway")
    net.add("forest_trail", "dirt", net.astar_route([(2300, -2850), (2900, -3050), (3300, -2650), (2900, -2420)], 0.12, 250),
            join_start="country_n")
    # ---------------- 立交 ----------------
    net.separate("expressway", ["country_main", "farm_w", "farm_e", "lake_link", "hub_south", "hakone_lake",
                                "fuji_lakes", "country_n", "fuji_ochudo", "hakone_fuji", "coast134", "miura"])
    net.separate("city_ring", [])
    return net


def summary(net: Net) -> list[dict]:
    out = []
    for r in net.roads:
        g = np.abs(np.diff(r.e))
        k = r.kind
        out.append({"name": r.name, "cls": r.cls.key, "len_m": r.n, "max_grade": round(float(g.max()), 3) if len(g) else 0,
                    "bridge_m": int((k == 1).sum()), "tunnel_m": int((k == 2).sum()),
                    "e_range": [round(float(r.e.min()), 1), round(float(r.e.max()), 1)],
                    "min_radius": round(float(1 / max(np.abs(r.curvature()).max(), 1e-6)), 1)})
    return out
