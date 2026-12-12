"""布点：节日中心、村落、神社、五重塔、五合目、灯塔、服务区……以及玩法点（测速、飞跃、达摩、赛事、快速旅行）。

产出：Plan.pads / Plan.builders（落地到各 region），以及 festival.json（见 docs/festival-schema.md）。
"""
from __future__ import annotations

import math

import numpy as np

from . import layout as L
from . import structures as S
from .canvas import N
from .noise import hash01
from .plan import Pad, Plan
from .roads import Road
from .terrain import TERRAIN
from .veg import tree


def ground_top(x: float, z: float) -> int:
    return int(TERRAIN.sample(np.array([float(x)]), np.array([float(z)]))["top"][0])


def yaw_of(tx: float, tz: float) -> float:
    return round(math.degrees(math.atan2(-tx, tz)), 1)


def rot_facing(tx: float, tz: float) -> int:
    """让模板正面（+Z）朝向 (tx, tz)。"""
    ang = math.atan2(tx, tz)  # 0 = 南
    k = round(-ang / (math.pi / 2)) % 4
    return k


class Placed:
    def __init__(self, shape: S.Shape, x: int, y: int, z: int, r: int = 0, mark: bool = True):
        self.off, self.st, self.signs = shape.compiled(r)
        self.x, self.y, self.z = int(x), int(y), int(z)
        self.bb = (self.x + self.off[:, 0].min(), self.z + self.off[:, 2].min(), self.x + self.off[:, 0].max(), self.z + self.off[:, 2].max())
        self.mark = mark

    def __call__(self, cv, c):
        x0, z0, x1, z1 = self.bb
        if x1 < c.x0 or x0 >= c.x0 + N or z1 < c.z0 or z0 >= c.z0 + N:
            return
        sid = cv.ids(self.st)
        cv.stamp(self.x, self.y, self.z, self.off, sid, None)
        for dx, dy, dz, lines, color, glow in self.signs:
            cv.add_block_entity(self.x + dx, self.y + dy, self.z + dz, S.sign_nbt(lines, color, glow))
        if self.mark:
            a0, a1 = max(z0 - c.z0, 0), min(z1 - c.z0 + 1, N)
            b0, b1 = max(x0 - c.x0, 0), min(x1 - c.x0 + 1, N)
            if a0 < a1 and b0 < b1:
                c.occupied[a0:a1, b0:b1] = True
                c.no_cover[a0:a1, b0:b1] = True


class PaintRect:
    """把一块区域的地表顶层换成铺装（广场、停车场），可选画停车线。"""
    def __init__(self, x0, z0, x1, z1, top, state, pattern=None, lines=None):
        self.bb = (x0, z0, x1, z1)
        self.top, self.state, self.pattern, self.lines = top, state, pattern, lines

    def __call__(self, cv, c):
        x0, z0, x1, z1 = self.bb
        a0, a1 = max(z0 - c.z0, 0), min(z1 - c.z0 + 1, N)
        b0, b1 = max(x0 - c.x0, 0), min(x1 - c.x0 + 1, N)
        if a0 >= a1 or b0 >= b1:
            return
        ly = self.top - cv.y_lo
        main = cv.id(self.state)
        alt = cv.id(self.pattern) if self.pattern else main
        Z, X = np.mgrid[a0:a1, b0:b1]
        wx, wz = X + c.x0, Z + c.z0
        sel = np.where(((wx // 6 + wz // 6) % 2) == 0, main, alt)
        # 只铺没被道路占用的格子
        road = np.zeros((a1 - a0, b1 - b0), dtype=bool)
        for lay in c.roads:
            road |= lay["m"][a0:a1, b0:b1] <= 2.5
        cur = cv.vol[ly, a0:a1, b0:b1]
        cv.vol[ly, a0:a1, b0:b1] = np.where(road, cur, sel)
        cv.vol[ly + 1: ly + 4, a0:a1, b0:b1] = np.where(road[None], cv.vol[ly + 1: ly + 4, a0:a1, b0:b1], 0)
        if self.lines:
            step, axis = self.lines
            wl = cv.id("minecraft:white_concrete")
            if axis == "x":
                m = (wx % step == 0) & ~road & (((wz - z0) % 14) < 6)
            else:
                m = (wz % step == 0) & ~road & (((wx - x0) % 14) < 6)
            cv.vol[ly, a0:a1, b0:b1] = np.where(m, wl, cv.vol[ly, a0:a1, b0:b1])
        c.occupied[a0:a1, b0:b1] = True
        c.no_cover[a0:a1, b0:b1] = True


class TreeAt:
    def __init__(self, kind, x, y, z, var):
        self.t = tree(kind, var)
        self.x, self.y, self.z = int(x), int(y), int(z)
        self.bb = (self.x - 6, self.z - 6, self.x + 6, self.z + 6)

    def __call__(self, cv, c):
        x0, z0, x1, z1 = self.bb
        if x1 < c.x0 or x0 >= c.x0 + N or z1 < c.z0 or z0 >= c.z0 + N:
            return
        cv.stamp(self.x, self.y, self.z, self.t.off_a, cv.ids(self.t.st), self.t.air_a)


class CityEdge:
    """把 OSM 街道在城区边界处断开的路面接到城区环路上（osm2mc 只生成到 bbox 为止）。"""
    ROADISH = ("black_concrete", "smooth_stone", "gray_concrete", "andesite", "light_gray_concrete", "stone_bricks")

    def __init__(self):
        self.rect = TERRAIN.city_rect

    def __call__(self, cv, c):
        x0, z0, x1, z1 = self.rect
        if x1 + 40 < c.x0 or x0 - 40 >= c.x0 + N or z1 + 40 < c.z0 or z0 - 40 >= c.z0 + N:
            return
        g = c.roads[0]
        y = L.CITY_GROUND_TOP
        ly = y - cv.y_lo
        sides = [((x0, None), (-1, 0)), ((x1, None), (1, 0)), ((None, z0), (0, -1)), ((None, z1), (0, 1))]
        for (fx, fz), (dx, dz) in sides:
            rng = range(z0, z1 + 1) if fx is not None else range(x0, x1 + 1)
            for t in rng:
                ex, ez = (fx, t) if fx is not None else (t, fz)
                li, lj = ez - c.z0, ex - c.x0
                if not (0 <= li < N and 0 <= lj < N):
                    continue
                st = cv.palette[cv.vol[ly, li, lj]]
                if not any(k in st for k in self.ROADISH) or cv.vol[ly + 1, li, lj] != 0:
                    continue
                sid = cv.vol[ly, li, lj]
                for k in range(1, 40):
                    px, pz = ex + dx * k, ez + dz * k
                    i, j = pz - c.z0, px - c.x0
                    if not (0 <= i < N and 0 <= j < N):
                        break
                    if g["m"][i, j] <= 0.5:
                        break
                    cv.vol[ly, i, j] = sid
                    cv.vol[ly - 1, i, j] = cv.id("minecraft:stone")
                    cv.vol[ly + 1: ly + 6, i, j] = 0
                    c.occupied[i, j] = True
                    c.no_cover[i, j] = True


class Festival:
    def __init__(self):
        self.data = {"version": 1, "world": {}, "hub": {}, "locations": [], "speed_traps": [], "speed_zones": [],
                     "danger_signs": [], "daruma": [], "races": [], "labels": []}

    def gate(self, r: Road, i: int, extra: int = 5) -> dict:
        t = r.tangent[i]
        return {"pos": [int(math.floor(r.xz[i, 0])), int(math.floor(r.e[i])), int(math.floor(r.xz[i, 1]))],
                "yaw": yaw_of(*t), "width": 2 * r.cls.W + extra}


def road_point(r: Road, i: int) -> list:
    t = r.tangent[i]
    return [int(math.floor(r.xz[i, 0])), int(math.floor(r.e[i])), int(math.floor(r.xz[i, 1])), yaw_of(*t)]


def straight_spots(r: Road, span: int = 140, max_turn: float = 0.06, gap: int = 1400, skip_ends: int = 200) -> list[int]:
    curv = np.abs(r.curvature())
    cs = np.concatenate([[0], np.cumsum(curv)])
    out = []
    for i in range(skip_ends, r.n - skip_ends, 20):
        a, b = max(0, i - span), min(r.n, i + span)
        if cs[b] - cs[a] < max_turn and all(abs(i - j) > gap for j in out) and r.kind[i] != 2:
            out.append(i)
    return out


def build_sites(net, plan: Plan) -> dict:
    fest = Festival()
    R = net.by_name
    hp = L.HUB_PLAZA
    HT = L.HUB_TOP
    # ======== 节日中心 ========
    # 广场 180×150：北面大鸟居入口 → 车库 → 出生点 → 喷泉 → 展台；西侧舞台和摊位，东侧摊位街
    px0, pz0, px1, pz1 = hp[0] - 90, hp[1] - 75, hp[0] + 90, hp[1] + 75
    cx = hp[0] + 20
    plan.pads.append(Pad([(px0, pz0), (px1, pz0), (px1, pz1), (px0, pz1)], HT, reach=30))
    plan.builders.append(PaintRect(px0, pz0, px1, pz1, HT, "minecraft:polished_andesite", "minecraft:smooth_stone"))
    plan.builders.append(PaintRect(px0 + 3, pz0 + 3, px0 + 66, pz0 + 44, HT, "minecraft:polished_blackstone", None, (5, "x")))
    y = HT + 1
    plan.builders.append(Placed(S.big_torii_gate(["樱途节日", "SAKURA ROAD", "FESTIVAL", ""]), cx, y, pz0 + 2, 0))
    plan.builders.append(Placed(S.pavilion(28, 18, ["", "樱途车库", "GARAGE", ""]), cx, y, hp[1] - 45, 0))
    plan.builders.append(Placed(S.stage(), px0 + 25, y, hp[1] + 20, 3))
    show = []
    for k in range(6):
        sx, sz = hp[0] - 55 + k * 26, hp[1] + 57
        plan.builders.append(Placed(S.turntable(5), sx, y, sz, 0))
        show.append([sx, y, sz, 180.0])
    colors = ["red", "pink", "orange", "white", "light_blue", "yellow", "magenta", "lime"]
    for k in range(9):      # 东侧摊位街（两排对开）
        plan.builders.append(Placed(S.tent(6, 4, colors[k % 8]), px1 - 8, y, pz0 + 30 + k * 11, 1))
        plan.builders.append(Placed(S.tent(6, 4, colors[(k + 3) % 8]), px1 - 24, y, pz0 + 30 + k * 11, 3))
    for k in range(3):      # 西侧小摊
        plan.builders.append(Placed(S.tent(6, 4, colors[(k + 5) % 8]), px0 + 10, y, pz0 + 56 + k * 11, 1))
    plan.builders.append(Placed(S.fountain(6), cx, y, hp[1] + 25, 0))
    for (dx, dz) in ((-11, 14), (11, 14), (-11, 36), (11, 36)):
        plan.builders.append(Placed(S.stone_lantern(), cx + dx, y, hp[1] + dz, 0))
    for k in range(3):      # 灯笼串横跨广场
        plan.builders.append(Placed(S.lantern_string(40), cx - 38, y, hp[1] - 20 + k * 22, 0))
        plan.builders.append(Placed(S.lantern_string(40), cx + 30, y, hp[1] - 20 + k * 22, 0))
    for k, (fx_, fz_) in enumerate(((-30, 25), (40, 25), (-30, -10), (40, -10))):
        plan.builders.append(Placed(S.flower_bed(9, 5, k), cx + fx_, y, hp[1] + fz_, 0))
    # 樱花：广场四周一圈 + 喷泉两侧
    for k in range(30):
        a = k / 30 * 2 * math.pi
        tx, tz = hp[0] + math.cos(a) * 108, hp[1] + math.sin(a) * 92
        plan.builders.append(TreeAt("cherry", tx, ground_top(tx, tz) + 1 if (abs(tz - hp[1]) > 90 or abs(tx - hp[0]) > 105) else y, tz, k % 6))
    for k in range(6):
        plan.builders.append(TreeAt("cherry", cx - 52 + k * 10 + (40 if k > 2 else 0), y, hp[1] + 40, k % 6))
    # 赛道内场的樱花林
    for k in range(40):
        a = hash01(k, 501) * 2 * math.pi
        rr = 40 + hash01(k, 502) * 60
        for (gx, gz) in ((1300, 600), (1350, 1150)):
            tx, tz = gx + math.cos(a) * rr, gz + math.sin(a) * rr * 0.7
            plan.builders.append(TreeAt("cherry" if k % 3 else "oak", tx, ground_top(tx, tz) + 1, tz, k % 6))
    fest.data["world"] = {"spawn": [cx, y, hp[1] + 5, 180.0], "border": {"center": [0, 0], "size": 10200}}
    fest.data["hub"] = {"name": "樱途节日中心", "spawn": [cx, y, hp[1] + 5, 180.0],
                        "garage": [cx, y, hp[1] - 35], "car_spawn": [px1 + 45, y, hp[1] - 60, -90.0],
                        "showroom": show}
    # 赛道看台、维修区、起终点
    circ = R["circuit"]
    i_sf = circ.nearest(1300, 260)
    g = fest.gate(circ, i_sf)
    plan.builders.append(Placed(S.grandstand(90, 8), 1320, ground_top(1320, 238) + 1, 238, 0))
    plan.builders.append(Placed(S.pit_garages(12), 1040, HT + 1, 290, 2))
    plan.builders.append(Placed(S.gantry(circ.cls.W + 3, 8, ["起点 / 终点", "START", "", ""], "pink_concrete"),
                                g["pos"][0], g["pos"][1], g["pos"][2], 1))
    # ======== 村落 ========
    villages = [("稻穗村", "country_main", (330, -2830), 14, "inaho_mura"), ("樱川町", "farm_w", (-420, -2400), 10, "sakuragawa"),
                ("东乡", "country_main", (1150, -1560), 10, "togo"), ("芦之湖町", "hakone_lake", (-1250, 2080), 10, "ashinoko"),
                ("富士五湖", "fuji_lakes", (-2300, -1640), 12, "goko"), ("湘南町", "coast134", (300, 2690), 14, "shonan")]
    for vi, (vname, road, (vx, vz), nh, vid) in enumerate(villages):
        r = R[road]
        i0 = r.nearest(vx, vz)
        placed = 0
        t = r.tangent
        for k, i in enumerate(range(max(10, i0 - 230), min(r.n - 10, i0 + 230), 22)):
            if placed >= nh:
                break
            side = 1 if k % 2 == 0 else -1
            nx, nz = -t[i, 1] * side, t[i, 0] * side
            w, d = 9 + int(hash01(vi, k, 1) * 4), 7 + int(hash01(vi, k, 2) * 3)
            off = r.cls.W + 7 + d / 2
            hx, hz = r.xz[i, 0] + nx * off, r.xz[i, 1] + nz * off
            if any((hx - jx) ** 2 + (hz - jz) ** 2 < (jr + 12) ** 2 for jx, jz, jr in net.junctions):
                continue
            # 不压别的路
            if any(np.min(np.hypot(o.xz[::4, 0] - hx, o.xz[::4, 1] - hz)) < o.cls.W + 10 for o in net.roads if o is not r):
                continue
            top = ground_top(hx, hz)
            if abs(top - r.e[i]) > 6:
                continue
            rr = rot_facing(-nx, -nz)
            hw = max(w, d) // 2 + 3
            plan.pads.append(Pad([(hx - hw, hz - hw), (hx + hw, hz - hw), (hx + hw, hz + hw), (hx - hw, hz + hw)], top, reach=16))
            kind = k % 9
            if kind == 4 and placed > 2:
                shape = S.konbini(vi)
            elif kind == 7:
                shape = S.gas_station(vi)
            else:
                shape = S.house(w, d, 1 + (hash01(vi, k, 3) < 0.45), vi * 31 + k)
            plan.builders.append(Placed(shape, hx, top + 1, hz, rr))
            placed += 1
        # 村社：离路远一点
        i = i0
        nx, nz = -t[i, 1], t[i, 0]
        sx, sz = r.xz[i, 0] - nx * (r.cls.W + 26), r.xz[i, 1] - nz * (r.cls.W + 26)
        top = ground_top(sx, sz)
        plan.pads.append(Pad([(sx - 9, sz - 12), (sx + 9, sz - 12), (sx + 9, sz + 14), (sx - 9, sz + 14)], top, reach=18))
        plan.builders.append(Placed(S.shrine(vi), sx, top + 1, sz, rot_facing(nx, nz)))
        fest.data["daruma"].append({"id": f"d_{vid}", "pos": [int(sx), top + 2, int(sz)], "hint": f"{vname}的神社"})
        ci = min(i0 + 60, r.n - 5)
        fest.data["locations"].append({"id": vid, "name": vname, "pos": [int(r.xz[i0, 0]), int(math.floor(r.e[i0])), int(r.xz[i0, 1])],
                                       "yaw": road_point(r, i0)[3], "radius": 90, "car_spawn": road_point(r, ci)})
        fest.data["labels"].append({"pos": [int(r.xz[i0, 0]), int(math.floor(r.e[i0])) + 14, int(r.xz[i0, 1])], "text": vname, "scale": 4.0})
    # ======== 五重塔（富士见） ========
    ptx, ptz = -1720, -1820
    top = ground_top(ptx, ptz)
    plan.pads.append(Pad([(ptx - 12, ptz - 12), (ptx + 12, ptz - 12), (ptx + 12, ptz + 12), (ptx - 12, ptz + 12)], top, reach=24))
    plan.builders.append(Placed(S.pagoda(5), ptx, top + 1, ptz, 0))
    for k in range(16):
        a = k / 16 * 2 * math.pi
        tx, tz = ptx + math.cos(a) * 22, ptz + math.sin(a) * 22
        plan.builders.append(TreeAt("cherry", tx, ground_top(tx, tz) + 1, tz, k % 6))
    fest.data["daruma"].append({"id": "d_pagoda", "pos": [ptx, top + 2, ptz + 9], "hint": "五重塔前"})
    fest.data["labels"].append({"pos": [ptx, top + 45, ptz], "text": "忠灵塔", "scale": 3.0})
    # ======== 富士山五合目 ========
    for key, (fx, fz), rn in (("fuji5n", L.FUJI5_N, "fuji_subaru"), ("fuji5s", L.FUJI5_S, "fuji_south")):
        r = R[rn]
        i = r.n - 1
        ex, ez, ee = r.xz[i, 0], r.xz[i, 1], r.e[i]
        t = r.tangent[i]
        cx, cz = ex + t[0] * 30, ez + t[1] * 30
        top = int(math.floor(ee)) - 1
        plan.pads.append(Pad([(cx - 30, cz - 30), (cx + 30, cz - 30), (cx + 30, cz + 30), (cx - 30, cz + 30)], top, reach=26))
        plan.builders.append(PaintRect(int(cx - 28), int(cz - 28), int(cx + 28), int(cz - 5), top, "minecraft:polished_blackstone", None, (5, "x")))
        plan.builders.append(Placed(S.fifth_station(), cx, top + 1, cz + 14, 0))
        plan.builders.append(Placed(S.torii(4, 6), cx + 22, top + 1, cz + 26, 0))
        name = "富士山五合目（北）" if key == "fuji5n" else "富士山五合目（南）"
        fest.data["locations"].append({"id": key, "name": name, "pos": [int(cx), top + 1, int(cz)], "yaw": yaw_of(*t), "radius": 60,
                                       "car_spawn": [int(cx - 15), top + 1, int(cz - 15), yaw_of(-t[0], -t[1])]})
        fest.data["daruma"].append({"id": f"d_{key}", "pos": [int(cx + 22), top + 2, int(cz + 26)], "hint": f"{name}的鸟居下"})
        fest.data["labels"].append({"pos": [int(cx), top + 18, int(cz)], "text": name, "scale": 3.0})
    # 富士山顶（步行）
    fest.data["daruma"].append({"id": "d_fuji_top", "pos": [L.FUJI[0] + 25, 0, L.FUJI[1] + 25], "hint": "富士山顶火口边"})
    # ======== 箱根湖中鸟居 ========
    lx, lz = L.HAKONE[0] - 170 + 300, L.HAKONE[1] - 70 + 30
    plan.builders.append(Placed(S.torii(4, 7), lx - 12, L.HAKONE_LAKE_TOP - 1, lz, 3, mark=False))
    fest.data["daruma"].append({"id": "d_lake_torii", "pos": [lx - 12, L.HAKONE_LAKE_TOP + 1, lz], "hint": "芦之湖的湖中鸟居"})
    fest.data["labels"].append({"pos": [L.HAKONE[0] - 170, L.HAKONE_LAKE_TOP + 25, L.HAKONE[1] - 70], "text": "芦之湖", "scale": 5.0})
    # ======== 灯塔（三浦岬） ========
    r = R["miura"]
    i = r.n - 1
    t = r.tangent[i]
    lhx, lhz = r.xz[i, 0] + t[0] * 26, r.xz[i, 1] + t[1] * 26
    top = int(math.floor(r.e[i])) - 1
    plan.pads.append(Pad([(lhx - 24, lhz - 24), (lhx + 24, lhz - 24), (lhx + 24, lhz + 24), (lhx - 24, lhz + 24)], top, reach=20))
    plan.builders.append(Placed(S.lighthouse(), lhx + 8, top + 1, lhz + 8, 0))
    fest.data["locations"].append({"id": "miura", "name": "三浦岬灯塔", "pos": [int(lhx), top + 1, int(lhz)], "yaw": yaw_of(*t), "radius": 60,
                                   "car_spawn": road_point(r, max(0, i - 20))})
    fest.data["daruma"].append({"id": "d_lighthouse", "pos": [int(lhx + 8), top + 2, int(lhz + 12)], "hint": "灯塔门口"})
    # ======== 江之岛 ========
    r = R["enoshima_br"]
    i = r.n - 1
    ix, iz = L.ISLET
    top = ground_top(ix, iz + 20)
    plan.builders.append(Placed(S.observation_tower(), ix, ground_top(ix, iz) + 1, iz, 0))
    sx, sz = ix - 20, iz + 30
    st = ground_top(sx, sz)
    plan.pads.append(Pad([(sx - 9, sz - 12), (sx + 9, sz - 12), (sx + 9, sz + 14), (sx - 9, sz + 14)], st, reach=10))
    plan.builders.append(Placed(S.shrine(9), sx, st + 1, sz, 0))
    fest.data["locations"].append({"id": "enoshima", "name": "江之岛", "pos": [int(r.xz[i, 0]), int(math.floor(r.e[i])), int(r.xz[i, 1])],
                                   "yaw": road_point(r, i)[3], "radius": 70, "car_spawn": road_point(r, i)})
    fest.data["daruma"].append({"id": "d_enoshima", "pos": [ix, ground_top(ix, iz) + 37, iz], "hint": "江之岛观景塔顶"})
    fest.data["labels"].append({"pos": [ix, ground_top(ix, iz) + 50, iz], "text": "江之岛", "scale": 4.0})
    # ======== 服务区（富士北麓） ========
    r = R["expressway"]
    i = r.nearest(-2700, -2480)
    t = r.tangent[i]
    nx, nz = -t[1], t[0]
    side = 1 if ground_top(r.xz[i, 0] + nx * 40, r.xz[i, 1] + nz * 40) < ground_top(r.xz[i, 0] - nx * 40, r.xz[i, 1] - nz * 40) + 50 else -1
    nx, nz = nx * side, nz * side
    pcx, pcz = r.xz[i, 0] + nx * (r.cls.W + 26), r.xz[i, 1] + nz * (r.cls.W + 26)
    top = int(math.floor(r.e[i])) - 1
    plan.pads.append(Pad([(pcx - 40 * abs(t[0]) - 18 * abs(nx) - 4, pcz - 40 * abs(t[1]) - 18 * abs(nz) - 4),
                          (pcx + 40 * abs(t[0]) + 18 * abs(nx) + 4, pcz - 40 * abs(t[1]) - 18 * abs(nz) - 4),
                          (pcx + 40 * abs(t[0]) + 18 * abs(nx) + 4, pcz + 40 * abs(t[1]) + 18 * abs(nz) + 4),
                          (pcx - 40 * abs(t[0]) - 18 * abs(nx) - 4, pcz + 40 * abs(t[1]) + 18 * abs(nz) + 4)], top, reach=24))
    plan.builders.append(PaintRect(int(pcx - 34), int(pcz - 20), int(pcx + 34), int(pcz + 20), top, "minecraft:polished_blackstone", None,
                                   (5, "x" if abs(t[0]) > abs(t[1]) else "z")))
    hxp, hzp = pcx + nx * 22, pcz + nz * 22
    plan.builders.append(Placed(S.rest_house(), hxp, top + 1, hzp, rot_facing(-nx, -nz)))
    for k in (-1, 1):
        net.junctions.append((float(r.xz[i, 0] + t[0] * 26 * k), float(r.xz[i, 1] + t[1] * 26 * k), r.cls.W + 8.0))
    net.junctions.append((float(r.xz[i, 0]), float(r.xz[i, 1]), r.cls.W + 8.0))
    fest.data["locations"].append({"id": "fuji_pa", "name": "富士北麓 PA", "pos": [int(pcx), top + 1, int(pcz)], "yaw": yaw_of(*t), "radius": 60,
                                   "car_spawn": [int(pcx), top + 1, int(pcz), yaw_of(*t)]})
    fest.data["daruma"].append({"id": "d_pa", "pos": [int(hxp), top + 2, int(hzp + 2)], "hint": "服务区的自动售货机旁"})
    # ======== 其他快速旅行点 ========
    cx0, cz0, cx1, cz1 = TERRAIN.city_rect
    ring = R["city_ring"]
    i = ring.nearest(cx0 - 16, (cz0 + cz1) / 2)
    fest.data["locations"].append({"id": "shinjuku", "name": "新宿", "pos": road_point(ring, i)[:3], "yaw": road_point(ring, i)[3],
                                   "radius": 120, "car_spawn": road_point(ring, i)})
    fest.data["labels"].append({"pos": [(cx0 + cx1) // 2, 330 - 20, (cz0 + cz1) // 2], "text": "新宿", "scale": 12.0})
    r = R["hakone_skyline"]
    i = r.n // 2
    fest.data["locations"].append({"id": "hakone_pass", "name": "箱根山顶", "pos": road_point(r, i)[:3], "yaw": road_point(r, i)[3],
                                   "radius": 80, "car_spawn": road_point(r, i)})
    r = R["coast134"]
    i = r.nearest(1600, 2640)
    fest.data["locations"].append({"id": "shonan_beach", "name": "湘南海滩", "pos": road_point(r, i)[:3], "yaw": road_point(r, i)[3],
                                   "radius": 90, "car_spawn": road_point(r, i)})
    fest.data["labels"].append({"pos": [int(L.FUJI[0]), 320 - 5, int(L.FUJI[1])], "text": "富士山", "scale": 10.0})
    fest.data["labels"].append({"pos": [L.HUB_PLAZA[0] + 20, HT + 30, L.HUB_PLAZA[1] - 80], "text": "樱途节日中心", "scale": 6.0})
    fest.data["locations"].insert(0, {"id": "hub", "name": "樱途节日中心", "pos": fest.data["hub"]["spawn"][:3], "yaw": 180.0,
                                      "radius": 160, "car_spawn": fest.data["hub"]["car_spawn"]})
    # ======== 测速、区间测速、飞跃 ========
    names = {"expressway": "樱途环线", "coast134": "湘南海岸", "country_main": "平原大道", "fuji_lakes": "五湖公路",
             "hub_south": "中心南路", "city_ring": "新宿环状", "hakone_fuji": "富士箱根线"}
    n = 0
    for rn, label in names.items():
        r = R[rn]
        spots = straight_spots(r, 120, 0.08, 1800 if rn == "expressway" else 900)
        for k, i in enumerate(spots[: (5 if rn == "expressway" else 1)]):
            n += 1
            g = fest.gate(r, i)
            stars = [140, 190, 240] if rn == "expressway" else [110, 150, 190]
            fest.data["speed_traps"].append({"id": f"st{n:02d}", "name": f"{label}测速 {k + 1}" if rn == "expressway" else f"{label}测速",
                                             **g, "stars_kmh": stars})
            plan.builders.append(Placed(camera_pole(), *side_pos(r, i, 3.5), 0))
    zones = [("expressway", 0.55, 900, "环线区间"), ("expressway", 0.15, 900, "富士北麓区间"), ("coast134", 0.3, 700, "海岸区间"),
             ("hakone_skyline", 0.2, 700, "箱根山脊区间"), ("fuji_ochudo", 0.1, 700, "御中道区间")]
    for k, (rn, frac, length, label) in enumerate(zones):
        r = R[rn]
        a = int(r.n * frac)
        b = min(r.n - 2, a + length)
        stars = [150, 190, 230] if rn == "expressway" else ([110, 140, 170] if rn == "coast134" else [70, 90, 110])
        fest.data["speed_zones"].append({"id": f"sz{k + 1:02d}", "name": label, "a": fest.gate(r, a), "b": fest.gate(r, b), "stars_kmh": stars})
    jumps = [("farm_w", 0.35, "稻田飞跃"), ("farm_e", 0.55, "水渠飞跃"), ("fuji_ochudo", 0.62, "火山砂飞跃"),
             ("forest_trail", 0.5, "林道飞跃"), ("farm_w", 0.75, "樱川飞跃")]
    for k, (rn, frac, label) in enumerate(jumps):
        r = R[rn]
        i = int(r.n * frac)
        best = min(range(max(30, i - 150), min(r.n - 60, i + 150)), key=lambda j: abs(r.curvature()[j - 20: j + 40]).sum())
        i = best
        ramp = Ramp(r, i)
        plan.builders.append(ramp)
        g = fest.gate(r, i + ramp.length)
        g["pos"][1] = int(math.floor(r.e[i + ramp.length])) + 3
        fest.data["danger_signs"].append({"id": f"ds{k + 1:02d}", "name": label, **g, "stars_m": [25, 40, 55]})
        plan.builders.append(Placed(danger_board(), *side_pos(r, max(0, i - 25), 2.5), 0))
    # ======== 达摩（更多） ========
    extra_daruma = [("hub_stage", [px0 + 25, y + 3, hp[1] + 20], "节日舞台上"),
                    ("hub_grand", [1320, ground_top(1320, 238) + 10, 232], "赛道看台最高排"),
                    ("hakone_view", road_point(R["hakone_skyline"], R["hakone_skyline"].n // 3)[:3], "箱根山脊的观景点"),
                    ("ochudo", road_point(R["fuji_ochudo"], R["fuji_ochudo"].n // 4)[:3], "御中道的砂石路边"),
                    ("subaru_mid", road_point(R["fuji_subaru"], R["fuji_subaru"].n // 2)[:3], "斯巴鲁线半山腰"),
                    ("turnpike", road_point(R["hakone_turnpike"], R["hakone_turnpike"].n // 2)[:3], "箱根收费道中段"),
                    ("beach", [1700, 64, 2700], "湘南海滩的沙滩上"),
                    ("city_w", road_point(ring, ring.nearest(cx0, cz1))[:3], "新宿西南角"),
                    ("city_e", road_point(ring, ring.nearest(cx1, cz0))[:3], "新宿东北角"),
                    ("viaduct", road_point(R["expressway"], int(np.nonzero(np.abs(R['expressway'].xz[:, 0] - (cx0 + cx1) / 2) < 3)[0][0]))[:3], "首都高高架正中"),
                    ("river", [900, 64, -2420], "河边的樱花下"),
                    ("forest", road_point(R["forest_trail"], R["forest_trail"].n * 2 // 3)[:3], "东北林道深处"),
                    ("miura_mid", road_point(R["miura"], R["miura"].n // 2)[:3], "三浦半岛山路"),
                    ("lake_road", road_point(R["fuji_lakes"], R["fuji_lakes"].n // 2)[:3], "五湖公路边")]
    for did, pos, hint in extra_daruma:
        p = list(pos)
        if p[1] < 70 and did in ("beach", "river"):
            p[1] = ground_top(p[0], p[2]) + 2
        else:
            p[1] = p[1] + 2
        fest.data["daruma"].append({"id": f"d_{did}", "pos": [int(v) for v in p], "hint": hint})
    # 富士山顶达摩的高度
    for d in fest.data["daruma"]:
        if d["id"] == "d_fuji_top":
            d["pos"][1] = ground_top(d["pos"][0], d["pos"][2]) + 2
    # ======== 赛事 ========
    fest.data["races"] = races(net, fest)
    return fest.data


def side_pos(r: Road, i: int, extra: float) -> tuple[int, int, int]:
    t = r.tangent[i]
    nx, nz = -t[1], t[0]
    x, z = r.xz[i, 0] + nx * (r.cls.W + extra), r.xz[i, 1] + nz * (r.cls.W + extra)
    return int(x), int(math.floor(r.e[i])), int(z)


def camera_pole() -> S.Shape:
    s = S.Shape()
    s.fill(0, 0, 0, 0, 5, 0, "minecraft:light_gray_concrete")
    s.set(0, 6, 0, "minecraft:observer[facing=up,powered=false]")
    s.set(0, 7, 0, "minecraft:redstone_lamp[lit=true]")
    s.set(0, 8, 0, "minecraft:daylight_detector[inverted=false,power=0]")
    s.sign(0, 3, 1, ["测速点", "SPEED TRAP", "", ""], facing="south", color="white", glow=True, wood="crimson")
    return s


def danger_board() -> S.Shape:
    s = S.Shape()
    s.fill(0, 0, 0, 0, 3, 0, "minecraft:spruce_fence")
    s.fill(-1, 4, 0, 1, 6, 0, "minecraft:yellow_concrete")
    s.set(0, 5, 0, "minecraft:black_concrete")
    s.sign(0, 5, 1, ["危险标志", "DANGER", "飞跃", ""], facing="south", color="black", glow=True, wood="birch")
    return s


class Ramp:
    """砂石/土路上的飞跃坡：沿路 length 格升到 2.5 格，之后断崖落回路面。"""
    def __init__(self, r: Road, i: int, length: int = 11, rise: float = 2.5):
        self.r, self.i, self.length, self.rise = r, i, length, rise
        xs, zs = r.xz[i: i + length + 1, 0], r.xz[i: i + length + 1, 1]
        W = r.cls.W + 1
        self.bb = (int(xs.min()) - W - 2, int(zs.min()) - W - 2, int(xs.max()) + W + 2, int(zs.max()) + W + 2)

    def __call__(self, cv, c):
        x0, z0, x1, z1 = self.bb
        if x1 < c.x0 or x0 >= c.x0 + N or z1 < c.z0 or z0 >= c.z0 + N:
            return
        r = self.r
        t = r.tangent
        full = "minecraft:packed_mud"
        half = "minecraft:mud_brick_slab[type=bottom,waterlogged=false]"
        for k in range(self.length + 1):
            i = self.i + k
            h = self.rise * (k / self.length) ** 1.3
            base = r.e[i]
            nx, nz = -t[i, 1], t[i, 0]
            for w in np.arange(-(r.cls.W), r.cls.W + 0.5, 0.5):
                bx = int(math.floor(r.xz[i, 0] + nx * w))
                bz = int(math.floor(r.xz[i, 1] + nz * w))
                top = base + h
                q = round(top * 2) / 2
                n = math.floor(q)
                for y in range(int(math.floor(base)) - 1, n):
                    cv.set(bx, y, bz, full)
                if q - n >= 0.5:
                    cv.set(bx, n, bz, half)


def races(net, fest: Festival) -> list[dict]:
    R = net.by_name
    out = []

    def seg(name, a, b):
        r = R[name]
        ia, ib = r.nearest(*a), r.nearest(*b)
        idx = list(range(ia, ib + 1)) if ib >= ia else list(range(ia, ib - 1, -1))
        return r, idx

    def make(rid, name, typ, parts, laps=1, reward=3000, spacing=240):
        gates, start = [], None
        for pi, (r, idx) in enumerate(parts):
            if start is None:
                i0 = idx[0]
                d = 1 if len(idx) < 2 or idx[1] > idx[0] else -1
                p = road_point(r, i0)
                if d < 0:
                    p[3] = round((p[3] + 180) % 360 - 180, 1) if p[3] != 0 else 180.0
                start = p
            sel = idx[spacing // 2:: spacing] if pi == 0 else idx[spacing // 2:: spacing]
            for i in sel:
                g = fest.gate(r, i)
                if len(idx) > 1 and idx[1] < idx[0]:
                    g["yaw"] = round((g["yaw"] + 180) % 360 - 180, 1)
                gates.append(g)
        last_r, last_idx = parts[-1]
        g = fest.gate(last_r, last_idx[-1] if laps == 1 else last_idx[0])
        if len(last_idx) > 1 and last_idx[1] < last_idx[0]:
            g["yaw"] = round((g["yaw"] + 180) % 360 - 180, 1)
        if laps == 1:
            gates.append(g)
        else:
            gates.insert(0, g)
        out.append({"id": rid, "name": name, "type": typ, "laps": laps, "reward": reward, "start": start, "gates": gates})

    ex = R["expressway"]
    full = list(range(ex.n))
    make("r_grand_loop", "樱途大环线", "road", [(ex, full)], 1, 12000, 600)
    circ = R["circuit"]
    i_sf = circ.nearest(1300, 260)
    circ_idx = list(range(i_sf, circ.n)) + list(range(0, i_sf))
    make("r_circuit_gp", "樱途赛道 GP", "circuit", [(circ, circ_idx)], 3, 6000, 300)
    make("r_drag", "樱途直线加速", "drag", [seg("circuit", (1000, 260), (1700, 260))], 1, 1500, 350)
    ring = R["city_ring"]
    make("r_shinjuku_ring", "新宿环状", "street", [(ring, list(range(ring.n)))], 2, 5000, 400)
    make("r_shuto", "首都高夜行", "street", [seg("expressway", (1500, -520), (4380, 120))], 1, 4000, 300)
    make("r_hakone_up", "箱根收费道爬坡", "touge", [seg("hakone_turnpike", (-420, 2520), (-420, 1290))], 1, 4000, 200)
    make("r_skyline", "芦之湖山脊线", "touge", [seg("hakone_skyline", (-420, 1290), (-1620, 1900)), seg("hakone_lake", (-1620, 1900), (-520, 2560))], 1, 5000, 250)
    make("r_subaru", "富士斯巴鲁登山赛", "touge", [seg("fuji_subaru", (-2200, -1600), L.FUJI5_N)], 1, 4000, 200)
    och = R["fuji_ochudo"]
    make("r_ochudo", "富士御中道拉力", "rally", [(och, list(range(och.n)))], 2, 6000, 300)
    make("r_rice", "稻田拉力", "rally", [seg("farm_w", (-250, -3150), (650, -2050)), seg("country_main", (650, -2050), (1150, -1520)),
                                         seg("farm_e", (1150, -1520), (900, -3200))], 1, 5000, 250)
    make("r_forest", "东北林道越野", "offroad", [seg("forest_trail", (2300, -2850), (2900, -2420))], 1, 3500, 200)
    make("r_lakes", "富士五湖巡游", "road", [seg("fuji_lakes", (-3350, -1300), (-850, -1000))], 1, 4000, 300)
    make("r_plains", "关东平原大道", "road", [seg("country_main", (-1450, -2650), (1848, -1350))], 1, 4000, 300)
    make("r_country_n", "北部乡道", "road", [seg("country_n", (320, -2800), (2700, -2400))], 1, 3000, 260)
    make("r_shonan", "湘南海岸冲刺", "street", [seg("coast134", (2600, 2520), (-650, 2900))], 1, 4000, 300)
    make("r_miura", "三浦岬山路", "touge", [seg("miura", (3240, 2300), (3640, 3330))], 1, 3000, 200)
    make("r_hub_coast", "中心—海岸冲刺", "road", [seg("hub_south", (520, 885), (820, 2470)), seg("expressway", (820, 2470), (2200, 2400))], 1, 3000, 300)
    make("r_fuji_hakone", "富士箱根峠", "touge", [seg("fuji_south", L.FUJI5_S, (-2250, 420)), seg("hakone_fuji", (-2250, 420), (-1450, 1160))], 1, 5000, 250)
    return out
