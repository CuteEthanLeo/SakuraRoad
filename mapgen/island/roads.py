"""道路：等级定义、中线（样条）、纵断面（按坡度上限拉平）、桥/隧道判定、A* 选线。

坐标：x 东、z 南；高程 e 一律用「可行走高度」（路面顶面，整数 = 整块，.5 = 下半砖）。
规则见 docs/design-roads.md：山路坡度 ≤ 10%，高速 ≤ 6%，半砖过渡；填方 > 10 格改桥、挖方 > 18 格改隧道。
"""
from __future__ import annotations

import heapq
import math
from dataclasses import dataclass, field

import numpy as np

from . import layout as L
from .terrain import TERRAIN


@dataclass(frozen=True)
class Cls:
    key: str
    W: int                       # 铺装半宽（格），总宽 2W+1
    grade: float                 # 最大坡度
    surface: str = "asphalt"     # asphalt | gravel | dirt
    center: str | None = None    # dash | yellow | barrier | double_yellow
    lanes: tuple = ()            # 车道虚线的横向位置（绝对值）
    edge: float | None = None    # 边线横向位置（绝对值）
    guard: str = "auto"          # always | auto | none
    light: int = 0               # 路灯间距（0 = 不设）
    window: int = 60             # 纵断面平滑窗口（格）
    band: float = 2.5            # 路缘带：护栏/路缘石/路灯判断用
    bridge_fill: float = 10.0
    tunnel_cut: float = 18.0
    min_radius: float = 20.0
    poles: int = 0               # 电线杆间距（乡村道路）


CLASSES = {
    "expressway": Cls("expressway", 9, 0.06, center="barrier", lanes=(5.0,), edge=8.0, guard="always", light=44,
                      window=220, min_radius=80),
    "viaduct": Cls("viaduct", 9, 0.06, center="barrier", lanes=(5.0,), edge=8.0, guard="always", light=36, window=120),
    "ramp": Cls("ramp", 4, 0.07, edge=3.0, guard="always", light=40, window=60, min_radius=40),
    "highway": Cls("highway", 5, 0.08, center="dash", edge=4.0, guard="auto", window=100, min_radius=45, poles=42),
    "arterial": Cls("arterial", 7, 0.06, center="double_yellow", lanes=(3.5,), edge=6.0, guard="none", light=32, window=80),
    "touge": Cls("touge", 4, 0.10, center="yellow", edge=3.0, guard="auto", window=36, min_radius=12),
    "rural": Cls("rural", 3, 0.10, center="dash", guard="auto", window=40, min_radius=12, poles=34),
    "gravel": Cls("gravel", 3, 0.10, surface="gravel", guard="none", window=30, min_radius=10, bridge_fill=8, tunnel_cut=99),
    "dirt": Cls("dirt", 2, 0.12, surface="dirt", guard="none", window=24, min_radius=8, bridge_fill=7, tunnel_cut=99),
    "circuit": Cls("circuit", 7, 0.06, edge=6.0, guard="none", window=80, band=10.5, min_radius=18),
    "plaza": Cls("plaza", 5, 0.06, guard="none", window=40),
}


# ---------------- 中线 ----------------
def catmull_rom(pts: list[tuple[float, float]], step: float = 1.0, closed: bool = False) -> np.ndarray:
    """向心 Catmull-Rom，按弧长每 step 格重采样。"""
    P = np.asarray(pts, dtype=np.float64)
    if closed:
        P = np.vstack([P[-1], P, P[0], P[1]])
    else:
        P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    dense = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        t0 = 0.0
        t1 = t0 + max(np.linalg.norm(p1 - p0), 1e-6) ** 0.5
        t2 = t1 + max(np.linalg.norm(p2 - p1), 1e-6) ** 0.5
        t3 = t2 + max(np.linalg.norm(p3 - p2), 1e-6) ** 0.5
        n = max(4, int(np.linalg.norm(p2 - p1) / step * 2))
        for t in np.linspace(t1, t2, n, endpoint=False):
            a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
            a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
            b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            dense.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    dense.append(P[-2] if not closed else P[1])
    return resample(np.array(dense), step)


def resample(line: np.ndarray, step: float) -> np.ndarray:
    seg = np.hypot(*np.diff(line, axis=0).T)
    cum = np.concatenate([[0], np.cumsum(seg)])
    n = max(2, int(cum[-1] / step) + 1)
    s = np.linspace(0, cum[-1], n)
    return np.column_stack([np.interp(s, cum, line[:, 0]), np.interp(s, cum, line[:, 1])])


def relax(line: np.ndarray, min_r: float, closed: bool = False, iters: int = 400) -> np.ndarray:
    """把半径小于 min_r 的弯慢慢拉开（局部拉普拉斯平滑），端点不动。"""
    P = line.copy()
    k = 3
    for _ in range(iters):
        if closed:
            a, b, c = np.roll(P, k, 0), P, np.roll(P, -k, 0)
        else:
            a, b, c = P[:-2 * k], P[k:-k], P[2 * k:]
        ab = np.hypot(*(b - a).T)
        bc = np.hypot(*(c - b).T)
        ca = np.hypot(*(a - c).T)
        cross = np.abs((b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0])
        R = ab * bc * ca / np.maximum(2 * cross, 1e-9)
        bad = R < min_r
        if not bad.any():
            break
        idx = np.nonzero(bad)[0] + (0 if closed else k)
        sel = np.zeros(len(P), dtype=bool)
        for d in range(-k, k + 1):
            sel[np.clip(idx + d, 0, len(P) - 1)] = True
        if not closed:
            sel[0] = sel[-1] = False
        nb = 0.5 * (np.roll(P, 1, 0) + np.roll(P, -1, 0))
        P[sel] = 0.5 * P[sel] + 0.5 * nb[sel]
    return P


def smooth_line(line: np.ndarray, window: int) -> np.ndarray:
    if window < 3 or len(line) < window:
        return line
    k = np.ones(window) / window
    pad = window // 2
    out = line.copy()
    for d in range(2):
        v = np.concatenate([np.full(pad, line[0, d]), line[:, d], np.full(pad, line[-1, d])])
        out[:, d] = np.convolve(v, k, mode="same")[pad: pad + len(line)]
    out[0], out[-1] = line[0], line[-1]
    return out


# ---------------- 纵断面 ----------------
def limit_grade(e: np.ndarray, g: float, fixed: dict[int, float]) -> np.ndarray:
    """在坡度 ≤ g 的约束下尽量贴近 e；fixed 里的样点高程固定。"""
    e = e.copy()
    for i, v in fixed.items():
        e[i] = v
    for _ in range(3):
        for i in range(1, len(e)):
            if i in fixed:
                continue
            e[i] = min(max(e[i], e[i - 1] - g), e[i - 1] + g)
        for i in range(len(e) - 2, -1, -1):
            if i in fixed:
                continue
            e[i] = min(max(e[i], e[i + 1] - g), e[i + 1] + g)
    return e


def box(v: np.ndarray, w: int) -> np.ndarray:
    if w < 3:
        return v
    pad = w // 2
    vv = np.concatenate([np.full(pad, v[0]), v, np.full(pad, v[-1])])
    return np.convolve(vv, np.ones(w) / w, mode="same")[pad: pad + len(v)]


@dataclass
class Road:
    name: str
    cls: Cls
    xz: np.ndarray                        # (n, 2) 每 1 格一个样点
    e: np.ndarray = None                  # 可行走高程
    kind: np.ndarray = None               # 0 地面 1 桥 2 隧道
    closed: bool = False
    tags: dict = field(default_factory=dict)

    @property
    def n(self) -> int:
        return len(self.xz)

    @property
    def tangent(self) -> np.ndarray:
        d = np.gradient(self.xz, axis=0)
        return d / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)[:, None]

    def curvature(self) -> np.ndarray:
        t = self.tangent
        ang = np.unwrap(np.arctan2(t[:, 1], t[:, 0]))
        return np.gradient(ang)

    def nearest(self, x: float, z: float) -> int:
        return int(np.argmin(np.hypot(self.xz[:, 0] - x, self.xz[:, 1] - z)))


def ground_profile(xz: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    s = TERRAIN.sample(xz[:, 0], xz[:, 1])
    walk = s["H"] + 1.0
    wet = s["water"] > s["top"]
    return walk, wet


def grade_road(r: Road, fixed: dict[int, float] | None = None, force_deck: np.ndarray | None = None,
               min_e: float | None = None) -> None:
    """算纵断面和每个样点的形式（地面/桥/隧道）。"""
    fixed = dict(fixed or {})
    walk, wet = ground_profile(r.xz)
    # 水面上的路至少高出水面 2 格
    target = np.where(wet, np.maximum(walk, L.SEA_TOP + 3.0), walk)
    if min_e is not None:
        target = np.maximum(target, min_e)
    tgt = box(target, r.cls.window)
    # 平滑后再取一点「贴地」：避免长距离大填大挖
    tgt = 0.7 * tgt + 0.3 * box(target, max(3, r.cls.window // 4))
    e = limit_grade(tgt, r.cls.grade, fixed)
    e = box(e, 9)
    e = limit_grade(e, r.cls.grade, fixed)
    r.e = e
    fill = e - walk
    cut = walk - e
    kind = np.zeros(r.n, dtype=np.int8)
    kind[(fill > r.cls.bridge_fill) | (wet & (e > walk + 0.5))] = 1
    kind[cut > r.cls.tunnel_cut] = 2
    if force_deck is not None:
        kind[force_deck] = 1
    r.kind = clean_runs(kind, {1: 14, 2: 40})


def clean_runs(kind: np.ndarray, min_len: dict[int, int]) -> np.ndarray:
    """合并短间隔、去掉太短的桥/隧道段。"""
    k = kind.copy()
    for val, mn in min_len.items():
        # 填补同类之间 < 24 格的空隙
        idx = np.nonzero(k == val)[0]
        for a, b in zip(idx[:-1], idx[1:]):
            if 1 < b - a < 24 and (k[a + 1: b] == 0).all():
                k[a + 1: b] = val
        # 去掉过短的段
        i = 0
        while i < len(k):
            if k[i] == val:
                j = i
                while j < len(k) and k[j] == val:
                    j += 1
                if j - i < mn:
                    k[i:j] = 0
                i = j
            else:
                i += 1
    return k


# ---------------- A* 选线（山路） ----------------
class CostGrid:
    def __init__(self, bounds, cell: int = 6):
        x0, z0, x1, z1 = bounds
        self.x0, self.z0, self.cell = x0, z0, cell
        xs = np.arange(x0, x1, cell) + cell / 2
        zs = np.arange(z0, z1, cell) + cell / 2
        X, Z = np.meshgrid(xs, zs)
        s = TERRAIN.sample(X, Z)
        self.h = s["H"]
        self.bad = (s["water"] > s["top"]) | (s["city"] > 0.3) | (s["hub"] > 0.6)
        self.shape = X.shape


def astar(grid: CostGrid, a: tuple[float, float], b: tuple[float, float], gmax: float, avoid: np.ndarray | None = None) -> list[tuple[float, float]]:
    c = grid.cell
    H, W = grid.shape
    def ij(p):
        return (min(max(int((p[1] - grid.z0) // c), 0), H - 1), min(max(int((p[0] - grid.x0) // c), 0), W - 1))
    s, t = ij(a), ij(b)
    moves = [(di, dj) for di in (-2, -1, 0, 1, 2) for dj in (-2, -1, 0, 1, 2)
             if (di, dj) != (0, 0) and math.gcd(abs(di), abs(dj)) == 1]
    h = grid.h
    bad = grid.bad if avoid is None else (grid.bad | avoid)
    dist = {s: 0.0}
    prev = {}
    pq = [(0.0, s)]
    ti, tj = t
    while pq:
        f, u = heapq.heappop(pq)
        if u == t:
            break
        du = dist[u]
        if f - math.hypot(u[0] - ti, u[1] - tj) * c > du + 1e-6:
            continue
        ui, uj = u
        for di, dj in moves:
            vi, vj = ui + di, uj + dj
            if not (0 <= vi < H and 0 <= vj < W):
                continue
            if bad[vi, vj] and (vi, vj) != t:
                continue
            L_ = math.hypot(di, dj) * c
            g = abs(h[vi, vj] - h[ui, uj]) / L_
            if g > gmax * 1.6:
                continue
            cost = L_ * (1 + 40 * max(0.0, g - gmax * 0.6) ** 1 + (300 * (g - gmax) if g > gmax else 0))
            nd = du + cost
            v = (vi, vj)
            if nd < dist.get(v, 1e18):
                dist[v] = nd
                prev[v] = u
                heapq.heappush(pq, (nd + math.hypot(vi - ti, vj - tj) * c, v))
    if t not in prev and t != s:
        raise RuntimeError(f"A* 找不到路：{a} → {b}")
    path = [t]
    while path[-1] != s:
        path.append(prev[path[-1]])
    path.reverse()
    return [(grid.x0 + (j + 0.5) * c, grid.z0 + (i + 0.5) * c) for i, j in path]


def simplify(pts, tol: float) -> list[tuple[float, float]]:
    """Douglas–Peucker。"""
    P = np.asarray(pts, dtype=np.float64)
    if len(P) < 3:
        return [tuple(p) for p in P]
    keep = np.zeros(len(P), dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(P) - 1)]
    while stack:
        i, j = stack.pop()
        a, b = P[i], P[j]
        v = b - a
        n = np.hypot(*v)
        if j <= i + 1:
            continue
        seg = P[i + 1: j]
        d = np.abs(v[0] * (seg[:, 1] - a[1]) - v[1] * (seg[:, 0] - a[0])) / max(n, 1e-9)
        k = int(np.argmax(d))
        if d[k] > tol:
            m = i + 1 + k
            keep[m] = True
            stack += [(i, m), (m, j)]
    return [tuple(p) for p in P[keep]]
