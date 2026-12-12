"""全岛规划（道路、场地、建筑）在每个 region 里的落地：地形贴合（填挖方）、路面/标线/护栏/路灯/桥/隧道绘制。

Plan 在主进程里算好后 pickle 给各 worker；所有计算只依赖全局数据，跨 region 结果一致。
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import layout as L
from .canvas import M, N
from .roads import CLASSES, Road

REACH = 44          # 填挖方放坡最远影响距离（格）
PIECE = 40          # 每段样点数

ASPHALT = ("minecraft:polished_blackstone", "minecraft:polished_blackstone_slab[type=bottom,waterlogged=false]")
WHITE = ("minecraft:white_concrete", "minecraft:smooth_quartz_slab[type=bottom,waterlogged=false]")
YELLOW = ("minecraft:yellow_concrete", "minecraft:smooth_sandstone_slab[type=bottom,waterlogged=false]")
SHOULDER = ("minecraft:polished_andesite", "minecraft:polished_andesite_slab[type=bottom,waterlogged=false]")
GRAVEL = ("minecraft:gravel", "minecraft:tuff_slab[type=bottom,waterlogged=false]")
DIRT = ("minecraft:coarse_dirt", "minecraft:mud_brick_slab[type=bottom,waterlogged=false]")
DECK = "minecraft:smooth_stone"
CONCRETE = "minecraft:light_gray_concrete"
GUARD = "minecraft:diorite_wall"
POLE = "minecraft:andesite_wall"
LANTERN = "minecraft:lantern[hanging=true,waterlogged=false]"
TUNNEL_WALL = "minecraft:stone_bricks"
TUNNEL_CEIL = "minecraft:smooth_stone"
TUNNEL_LIGHT = "minecraft:ochre_froglight[axis=y]"


@dataclass
class Piece:
    road: int
    i0: int
    i1: int
    kind: int
    bbox: tuple


@dataclass
class Pad:
    """平整场地：多边形内地表顶层 = top，外面 1:1 放坡。surface 非空时铺装。"""
    poly: list
    top: int
    surface: str | None = None
    reach: int = 30


@dataclass
class Plan:
    roads: list[Road] = field(default_factory=list)
    junctions: list[tuple[float, float, float]] = field(default_factory=list)   # (x, z, r)：不画标线/护栏
    pads: list[Pad] = field(default_factory=list)
    builders: list = field(default_factory=list)        # 结构物：callable(cv, c) 或带 bbox 的对象
    pieces: list[Piece] = field(default_factory=list)
    lights: list = field(default_factory=list)          # (x, z, ax, az, layer_e or None)
    poles: list = field(default_factory=list)           # 电线杆 (x, z, tx, tz, transformer)
    piers: list = field(default_factory=list)           # (x, z, e_deck, half)

    # ---------------- 预处理 ----------------
    def finalize(self) -> None:
        self.pieces = []
        for ri, r in enumerate(self.roads):
            i = 0
            while i < r.n - 1:
                k = int(r.kind[i])
                j = i
                while j < r.n - 1 and int(r.kind[j]) == k and j - i < PIECE:
                    j += 1
                xs, zs = r.xz[i: j + 1, 0], r.xz[i: j + 1, 1]
                pad = r.cls.W + r.cls.band + (REACH if k == 0 else 2)
                self.pieces.append(Piece(ri, i, j, k, (xs.min() - pad, zs.min() - pad, xs.max() + pad, zs.max() + pad)))
                i = j
        self._lights()
        self._poles()
        self._piers()

    def _lights(self) -> None:
        self.lights = []
        for r in self.roads:
            sp = r.cls.light
            if not sp:
                continue
            t = r.tangent
            for k, i in enumerate(range(sp // 2, r.n, sp)):
                if r.kind[i] == 2:
                    continue
                side = 1 if k % 2 == 0 else -1
                nx, nz = -t[i, 1] * side, t[i, 0] * side
                off = r.cls.W + (1.0 if r.kind[i] == 1 else 2.0)
                x, z = r.xz[i, 0] + nx * off, r.xz[i, 1] + nz * off
                if self._near_junction(x, z, 4):
                    continue
                self.lights.append((x, z, -nx, -nz, float(r.e[i]), int(r.kind[i])))

    def _poles(self) -> None:
        from .noise import hash01
        self.poles = []
        for ri, r in enumerate(self.roads):
            sp = r.cls.poles
            if not sp or r.name.startswith(("hub", "city", "circuit", "pit")):
                continue
            t = r.tangent
            for k, i in enumerate(range(sp // 2, r.n, sp)):
                if r.kind[i] != 0:
                    continue
                x, z = r.xz[i, 0] - t[i, 1] * (r.cls.W + 3), r.xz[i, 1] + t[i, 0] * (r.cls.W + 3)
                if self._near_junction(x, z, 6):
                    continue
                self.poles.append((float(x), float(z), float(t[i, 0]), float(t[i, 1]), hash01(ri, k, 77) < 0.15))

    def _piers(self) -> None:
        self.piers = []
        for r in self.roads:
            run = None
            for i in range(r.n + 1):
                deck = i < r.n and r.kind[i] == 1
                if deck and run is None:
                    run = i
                if not deck and run is not None:
                    a, b = run, i - 1
                    if b - a > 16:
                        t = r.tangent
                        span = 26 if r.cls.W >= 7 else 20
                        n = max(1, round((b - a) / span))
                        for k in range(1, n):
                            j = a + (b - a) * k // n
                            self.piers.append((float(r.xz[j, 0]), float(r.xz[j, 1]), float(r.e[j]), r.cls.W,
                                               float(t[j, 0]), float(t[j, 1])))
                    run = None

    def _near_junction(self, x, z, extra=0.0) -> bool:
        return any((x - jx) ** 2 + (z - jz) ** 2 < (jr + extra) ** 2 for jx, jz, jr in self.junctions)

    # ---------------- 地形贴合 ----------------
    def conform(self, c) -> None:
        lo = np.full((N, N), -1e9)
        up = np.full((N, N), 1e9)
        INF = 1e9
        layers = []
        for _ in range(3):
            layers.append({"m": np.full((N, N), INF), "e": np.zeros((N, N)), "lat": np.zeros((N, N)),
                           "s": np.zeros((N, N)), "road": np.full((N, N), -1, dtype=np.int32),
                           "nx": np.zeros((N, N)), "nz": np.zeros((N, N))})
        x0, z0 = c.x0, c.z0
        for p in self.pieces:
            bx0, bz0, bx1, bz1 = p.bbox
            j0, j1 = max(int(bx0) - x0, 0), min(int(bx1) - x0 + 1, N)
            i0, i1 = max(int(bz0) - z0, 0), min(int(bz1) - z0 + 1, N)
            if j0 >= j1 or i0 >= i1:
                continue
            r = self.roads[p.road]
            W = r.cls.W
            px = np.arange(j0, j1) + x0 + 0.5
            pz = np.arange(i0, i1) + z0 + 0.5
            PX, PZ = np.meshgrid(px, pz)
            best = np.full(PX.shape, INF)
            bs = np.zeros(PX.shape)
            blat = np.zeros(PX.shape)
            bnx = np.zeros(PX.shape)
            bnz = np.zeros(PX.shape)
            for j in range(p.i0, p.i1):
                ax, az = r.xz[j]
                vx, vz = r.xz[j + 1] - r.xz[j]
                ll = vx * vx + vz * vz
                if ll < 1e-9:
                    continue
                u = np.clip(((PX - ax) * vx + (PZ - az) * vz) / ll, 0, 1)
                dx, dz = PX - ax - u * vx, PZ - az - u * vz
                d = np.hypot(dx, dz)
                m = d < best
                if not m.any():
                    continue
                best = np.where(m, d, best)
                bs = np.where(m, j + u, bs)
                inv = 1 / math.sqrt(ll)
                nx, nz = -vz * inv, vx * inv
                blat = np.where(m, dx * nx + dz * nz, blat)
                bnx = np.where(m, nx, bnx)
                bnz = np.where(m, nz, bnz)
            jj = np.clip(np.floor(bs).astype(int), 0, r.n - 2)
            fr = bs - jj
            e = r.e[jj] * (1 - fr) + r.e[jj + 1] * fr
            mm = best - W
            if p.kind == 0:
                k = np.maximum(mm - 0.5, 0)
                within = mm < REACH
                tb = np.floor(e) - 1          # 路面那一格（整块）的 y
                sl = lo[i0:i1, j0:j1]
                su = up[i0:i1, j0:j1]
                sl[...] = np.where(within, np.maximum(sl, tb - k), sl)
                su[...] = np.where(within, np.minimum(su, tb + k + (e - np.floor(e))), su)
            lay = layers[p.kind]
            band = r.cls.band
            claim = mm <= band
            cur = lay["m"][i0:i1, j0:j1]
            upd = claim & (mm < cur)
            for key, val in (("m", mm), ("e", e), ("lat", blat), ("s", bs), ("nx", bnx), ("nz", bnz)):
                lay[key][i0:i1, j0:j1] = np.where(upd, val, lay[key][i0:i1, j0:j1])
            lay["road"][i0:i1, j0:j1] = np.where(upd, p.road, lay["road"][i0:i1, j0:j1])
        # 场地平整
        for pad in self.pads:
            self._pad_envelope(c, pad, lo, up)
        top = c.top.astype(np.float64)
        new = np.where(lo <= up, np.clip(top, lo, up), lo)
        g = layers[0]
        paved = g["m"] <= 0.5
        new = np.where(paved, np.floor(g["e"]) - 1, new)
        c.top = np.round(new).astype(np.int32)
        c.water = np.where(c.water <= c.top, -1, c.water)
        c.roads = layers
        any_claim = (layers[0]["m"] <= 2.5) | (layers[1]["m"] <= 2.5) | (layers[2]["m"] <= 2.5)
        from scipy.ndimage import binary_dilation
        occ = binary_dilation(any_claim, iterations=2)
        c.occupied |= occ
        c.no_cover |= any_claim
        # 隧道上方不长树也行，但隧道口的挖方要清：已经由 lo/up 处理

    def _pad_envelope(self, c, pad: Pad, lo, up) -> None:
        from PIL import Image, ImageDraw
        from scipy.ndimage import distance_transform_edt
        xs = [p[0] for p in pad.poly]
        zs = [p[1] for p in pad.poly]
        if max(xs) + pad.reach < c.x0 or min(xs) - pad.reach > c.x0 + N or max(zs) + pad.reach < c.z0 or min(zs) - pad.reach > c.z0 + N:
            return
        img = Image.new("L", (N, N), 0)
        ImageDraw.Draw(img).polygon([(x - c.x0, z - c.z0) for x, z in pad.poly], fill=255)
        inside = np.asarray(img) > 127
        if not inside.any():
            # 多边形在画布外但放坡可能伸进来：画大一点再裁
            big = Image.new("L", (N + 2 * pad.reach, N + 2 * pad.reach), 0)
            ImageDraw.Draw(big).polygon([(x - c.x0 + pad.reach, z - c.z0 + pad.reach) for x, z in pad.poly], fill=255)
            ins = np.asarray(big) > 127
            if not ins.any():
                return
            d = distance_transform_edt(~ins)[pad.reach: pad.reach + N, pad.reach: pad.reach + N]
        else:
            big = Image.new("L", (N + 2 * pad.reach, N + 2 * pad.reach), 0)
            ImageDraw.Draw(big).polygon([(x - c.x0 + pad.reach, z - c.z0 + pad.reach) for x, z in pad.poly], fill=255)
            ins = np.asarray(big) > 127
            d = distance_transform_edt(~ins)[pad.reach: pad.reach + N, pad.reach: pad.reach + N]
        within = d < pad.reach
        lo[...] = np.where(within, np.maximum(lo, pad.top - d), lo)
        up[...] = np.where(within, np.minimum(up, pad.top + d), up)
        if pad.surface:
            ins_c = d <= 0
            c.pad_surface = getattr(c, "pad_surface", {})
            c.pad_surface.setdefault(pad.surface, np.zeros((N, N), dtype=bool))
            c.pad_surface[pad.surface] |= ins_c
            c.no_cover |= ins_c
            c.occupied |= ins_c

    def paint_ground(self, c) -> None:
        for state, mask in getattr(c, "pad_surface", {}).items():
            c.surface[mask] = state
            c.soil[mask] = "minecraft:dirt" if "grass" in state else "minecraft:stone"

    # ---------------- 绘制 ----------------
    def draw(self, cv, c) -> None:
        layers = c.roads
        y_lo = cv.y_lo
        H = cv.vol.shape[0]
        jmask = self._junction_mask(c)
        ids = {k: (cv.id(v[0]), cv.id(v[1])) for k, v in
               (("asphalt", ASPHALT), ("white", WHITE), ("yellow", YELLOW), ("shoulder", SHOULDER), ("gravel", GRAVEL), ("dirt", DIRT))}
        deck_id, conc_id = cv.id(DECK), cv.id(CONCRETE)
        for li, lay in enumerate(layers):
            m = lay["m"]
            pav = m <= 0.5
            if not pav.any() and not (m <= 2.5).any():
                continue
            ii, jj = np.nonzero(pav)
            road_idx = lay["road"][ii, jj]
            e = lay["e"][ii, jj]
            lat = lay["lat"][ii, jj]
            s = lay["s"][ii, jj]
            yb = np.floor(e).astype(int) - 1           # 整块路面
            half = (e - np.floor(e)) >= 0.5
            mat = np.zeros(len(ii), dtype=np.int64)    # 0 asphalt 1 white 2 yellow 3 shoulder 4 gravel 5 dirt
            jm = jmask[ii, jj]
            for ri in np.unique(road_idx):
                sel = road_idx == ri
                cl = self.roads[ri].cls
                a = np.abs(lat[sel])
                ss = s[sel]
                mk = np.zeros(sel.sum(), dtype=np.int64)
                if cl.surface == "gravel":
                    mk[:] = 4
                elif cl.surface == "dirt":
                    mk[:] = 5
                else:
                    W = cl.W
                    if cl.edge is not None:
                        mk[a > cl.edge + 0.5] = 3
                        mk[np.abs(a - cl.edge) < 0.5] = 1
                    dash = (ss % 12) < 6
                    for ln in cl.lanes:
                        mk[(np.abs(a - ln) < 0.5) & dash] = 1
                    if cl.center == "dash":
                        mk[(a < 0.5) & dash] = 1
                    elif cl.center == "yellow":
                        mk[a < 0.5] = 2
                    elif cl.center == "double_yellow":
                        mk[(a > 0.3) & (a < 1.3)] = 2
                    elif cl.center == "barrier":
                        mk[(np.abs(a - 1.5) < 0.5)] = 1
                    mk[jm[sel] & (mk != 3) & (mk != 4)] = 0
                mat[sel] = mk
            names = ["asphalt", "white", "yellow", "shoulder", "gravel", "dirt"]
            full = np.array([ids[n][0] for n in names])[mat]
            slab = np.array([ids[n][1] for n in names])[mat]
            ly = yb - y_lo
            ok = (ly >= 0) & (ly + 2 < H)
            ii, jj, ly, half, full, slab, e_ok, lat_ok, ri_ok = ii[ok], jj[ok], ly[ok], half[ok], full[ok], slab[ok], e[ok], lat[ok], road_idx[ok]
            cv.vol[ly, ii, jj] = full
            cv.vol[ly + 1, ii, jj] = np.where(half, slab, 0)
            for k in range(2, 7):
                lyk = ly + k
                okk = lyk < H
                cv.vol[lyk[okk], ii[okk], jj[okk]] = 0
            if li == 1:      # 桥面结构
                for k in (1, 2):
                    okk = ly - k >= 0
                    cv.vol[(ly - k)[okk], ii[okk], jj[okk]] = deck_id
            if li == 2:      # 隧道：清出净空（已清 6 格），再做衬砌
                pass
            # 地面路基：路面下垫石头，防止空洞
            if li == 0:
                below = ly - 1
                okk = below >= 0
                cur = cv.vol[below[okk], ii[okk], jj[okk]]
                cv.vol[below[okk], ii[okk], jj[okk]] = np.where(cur == 0, cv.id("minecraft:stone"), cur)
            # 中央隔离护栏（高速）
            for ri in np.unique(ri_ok):
                cl = self.roads[ri].cls
                if cl.center != "barrier":
                    continue
                sel = (ri_ok == ri) & (np.abs(lat_ok) < 0.5) & ~jmask[ii, jj]
                yy = ly[sel] + 1 + half[sel].astype(int)
                cv.vol[ly[sel] + 1, ii[sel], jj[sel]] = np.where(half[sel], cv.id("minecraft:polished_andesite"), cv.vol[ly[sel] + 1, ii[sel], jj[sel]])
                okk = yy < H
                cv.vol[yy[okk], ii[sel][okk], jj[sel][okk]] = cv.id(GUARD)
            self._edges(cv, c, li, lay, jmask)
            if li == 2:
                self._tunnel(cv, c, lay)
        self._draw_piers(cv, c)
        self._draw_lights(cv, c)
        self._draw_poles(cv, c)
        for b in self.builders:
            b(cv, c)

    def _junction_mask(self, c) -> np.ndarray:
        jm = np.zeros((N, N), dtype=bool)
        X = np.arange(N) + c.x0 + 0.5
        Z = np.arange(N) + c.z0 + 0.5
        for jx, jz, jr in self.junctions:
            if jx + jr < c.x0 or jx - jr > c.x0 + N or jz + jr < c.z0 or jz - jr > c.z0 + N:
                continue
            jm |= ((X[None, :] - jx) ** 2 + (Z[:, None] - jz) ** 2) < jr * jr
        return jm

    def _edges(self, cv, c, li, lay, jmask) -> None:
        """护栏（桥面两侧必有；地面按坡度/等级）、桥面外沿、环形赛道路缘石与缓冲区。"""
        m = lay["m"]
        band = (m > 0.5) & (m <= 1.5)
        if not band.any():
            return
        H = cv.vol.shape[0]
        # 让护栏带 4 连通：对角相邻时补一格
        b = band.copy()
        diag = b[:-1, :-1] & b[1:, 1:] & ~b[:-1, 1:] & ~b[1:, :-1]
        b[:-1, 1:] |= diag
        diag2 = b[:-1, 1:] & b[1:, :-1] & ~b[:-1, :-1] & ~b[1:, 1:]
        b[:-1, :-1] |= diag2
        band = b & (m <= 2.0)
        paved_any = np.zeros_like(band)
        for L2 in c.roads:
            paved_any |= L2["m"] <= 0.5
        ii, jj = np.nonzero(band & ~paved_any & ~jmask)
        guard = cv.id(GUARD)
        for i, j in zip(ii.tolist(), jj.tolist()):
            ri = int(lay["road"][i, j])
            if ri < 0:
                continue
            r = self.roads[ri]
            cl = r.cls
            e = lay["e"][i, j]
            yb = int(math.floor(e)) - 1
            if li == 1:
                # 桥面外沿：补桥面再立护栏
                for k in (0, -1, -2):
                    if 0 <= yb + k - cv.y_lo < H:
                        cv.vol[yb + k - cv.y_lo, i, j] = cv.id(DECK)
                y = yb + 1
                if (e - math.floor(e)) >= 0.5:
                    cv.vol[yb + 1 - cv.y_lo, i, j] = cv.id(DECK) if yb + 1 - cv.y_lo < H else 0
                    y = yb + 2
                if 0 <= y - cv.y_lo < H:
                    cv.vol[y - cv.y_lo, i, j] = guard
                continue
            if li == 2:
                continue
            if cl.key == "circuit":
                continue
            need = cl.guard == "always"
            if cl.guard == "auto":
                sgn = 1 if lay["lat"][i, j] > 0 else -1
                ox = int(round(j + lay["nx"][i, j] * sgn * 3))
                oz = int(round(i + lay["nz"][i, j] * sgn * 3))
                if 0 <= ox < N and 0 <= oz < N:
                    need = c.top[oz, ox] < e - 3.5 or c.water[oz, ox] > c.top[oz, ox]
            if not need:
                continue
            t = int(c.top[i, j])
            y = max(t + 1, yb + 1)
            if (e - math.floor(e)) >= 0.5 and y == yb + 1:
                if 0 <= yb + 1 - cv.y_lo < H:
                    cv.vol[yb + 1 - cv.y_lo, i, j] = cv.id("minecraft:polished_andesite")
                y = yb + 2
            if 0 <= y - cv.y_lo < H:
                cv.vol[y - cv.y_lo, i, j] = guard
        # 环形赛道：弯道路缘石 + 外侧缓冲砂石
        for ri in np.unique(lay["road"][(m > 0.5) & (m <= 10.5)]):
            if ri < 0 or self.roads[ri].cls.key != "circuit":
                continue
            r = self.roads[ri]
            curv = getattr(r, "_curv", None)
            if curv is None:
                curv = r._curv = np.abs(r.curvature())
                r._curv_sign = np.sign(r.curvature())
            sel = (lay["road"] == ri) & (m > 0.5) & (m <= 10.5) & ~paved_any
            ii, jj = np.nonzero(sel)
            for i, j in zip(ii.tolist(), jj.tolist()):
                si = int(lay["s"][i, j])
                k = curv[max(0, si - 6): si + 7].max() if r.n else 0
                if k < 1 / 90:
                    continue
                yb = int(math.floor(lay["e"][i, j])) - 1
                mm = m[i, j]
                ly = yb - cv.y_lo
                if not (0 <= ly + 1 < H):
                    continue
                if mm <= 2.5:
                    cv.vol[ly, i, j] = cv.id(ASPHALT[0])
                    cv.vol[ly + 1, i, j] = cv.id("minecraft:red_carpet" if (int(lay["s"][i, j]) // 2) % 2 else "minecraft:white_carpet")
                else:
                    outer = np.sign(lay["lat"][i, j]) == -r._curv_sign[si] if r._curv_sign[si] != 0 else False
                    if outer:
                        cv.vol[ly, i, j] = cv.id("minecraft:gravel")
                        cv.vol[ly + 1, i, j] = 0
                        c.top[i, j] = yb

    def _tunnel(self, cv, c, lay) -> None:
        m = lay["m"]
        H = cv.vol.shape[0]
        sel = m <= 2.5
        ii, jj = np.nonzero(sel)
        wall, ceil, light = cv.id(TUNNEL_WALL), cv.id(TUNNEL_CEIL), cv.id(TUNNEL_LIGHT)
        for i, j in zip(ii.tolist(), jj.tolist()):
            e = lay["e"][i, j]
            yb = int(math.floor(e)) - 1 - cv.y_lo
            mm = m[i, j]
            if yb + 9 >= H or yb < 0:
                continue
            if mm <= 0.5:
                cv.vol[yb + 2 + int((e - math.floor(e)) >= 0.5): yb + 9, i, j] = 0
                s = lay["s"][i, j]
                a = abs(lay["lat"][i, j])
                cv.vol[yb + 9, i, j] = light if (int(s) % 8 == 0 and (a < 0.5 or abs(a - 5) < 0.5)) else ceil
            elif mm <= 2.5:
                cv.vol[yb: yb + 10, i, j] = wall

    def _draw_piers(self, cv, c) -> None:
        H = cv.vol.shape[0]
        conc = cv.id(CONCRETE)
        for x, z, e, W, tx, tz in self.piers:
            if not (c.x0 - 12 <= x < c.x0 + N + 12 and c.z0 - 12 <= z < c.z0 + N + 12):
                continue
            nx, nz = -tz, tx
            yb = int(math.floor(e)) - 1
            offs = [-(W - 3), W - 3] if W >= 6 else [0]
            # 横梁
            for k in range(-(W - 1), W):
                bx, bz = int(math.floor(x + nx * k)), int(math.floor(z + nz * k))
                for dy in (3, 4):
                    cv.set(bx, yb - dy, bz, CONCRETE)
            for o in offs:
                px, pz = x + nx * o, z + nz * o
                for dx in (0, 1):
                    for dz in (0, 1):
                        bx, bz = int(math.floor(px)) + dx, int(math.floor(pz)) + dz
                        lx, lz = bx - c.x0, bz - c.z0
                        if not (0 <= lx < N and 0 <= lz < N):
                            continue
                        ground = int(c.top[lz, lx])
                        for y in range(max(ground - 2, cv.y_lo), yb - 4):
                            cur = cv.vol[y - cv.y_lo, lz, lx]
                            if y - cv.y_lo < H:
                                cv.vol[y - cv.y_lo, lz, lx] = conc
                        c.occupied[max(lz - 1, 0): lz + 2, max(lx - 1, 0): lx + 2] = True

    def _draw_poles(self, cv, c) -> None:
        for x, z, tx, tz, tr in self.poles:
            bx, bz = int(math.floor(x)), int(math.floor(z))
            lx, lz = bx - c.x0, bz - c.z0
            if not (0 <= lx < N and 0 <= lz < N):
                continue
            base = int(c.top[lz, lx]) + 1
            for y in range(base, base + 9):
                cv.set(bx, y, bz, "minecraft:spruce_fence")
            ax, az = (1, 0) if abs(tx) >= abs(tz) else (0, 1)
            for k in (-1, 0, 1):
                cv.set(bx + ax * k, base + 9, bz + az * k, "minecraft:spruce_slab[type=bottom,waterlogged=false]")
            if tr:
                cv.set(bx - az, base + 6, bz + ax, "minecraft:light_gray_concrete")
            c.occupied[lz, lx] = True

    def _draw_lights(self, cv, c) -> None:
        for x, z, ax, az, e, kind in self.lights:
            bx, bz = int(math.floor(x)), int(math.floor(z))
            lx, lz = bx - c.x0, bz - c.z0
            if not (-3 <= lx < N + 3 and -3 <= lz < N + 3):
                continue
            if kind == 1:
                base = int(math.floor(e)) + (1 if (e - math.floor(e)) >= 0.5 else 0)
            else:
                if not (0 <= lx < N and 0 <= lz < N):
                    continue
                base = int(c.top[lz, lx]) + 1
            for y in range(base, base + 7):
                cv.set(bx, y, bz, POLE)
            # 灯臂朝路面伸 2 格
            for k in (1, 2):
                cv.set(int(math.floor(x + ax * k)), base + 6, int(math.floor(z + az * k)), POLE)
            cv.set(int(math.floor(x + ax * 2)), base + 5, int(math.floor(z + az * 2)), LANTERN)
            if 0 <= lx < N and 0 <= lz < N:
                c.occupied[lz, lx] = True
