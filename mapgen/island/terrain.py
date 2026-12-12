"""全岛地形：任意坐标数组 → 地表顶层方块高度（浮点）、水面、各区域权重。纯函数，按区域分块调用结果一致。"""
from __future__ import annotations

from functools import cached_property

import numpy as np
from scipy.ndimage import map_coordinates, binary_erosion, binary_opening, label

from . import layout as L
from .dem import RADIUS as FUJI_R, fuji_raster
from .noise import fbm, ridged
from .sdf import SDF, smoothstep

FUJI_LAKES_M = (833.5, 900.5, 902.0, 900.0, 980.5)   # 河口湖、西湖、精進湖、本栖湖、山中湖的湖面（m）


def fuji_y(h_m):
    """海拔（米）→ 顶层方块 y：海平面 63，山顶 3776 m ≈ 300，指数 1.4 让山顶锥体更陡、山麓更缓。"""
    return 63.0 + 237.0 * (np.clip(h_m, 0, None) / 3776.0) ** 1.4


def _polyline_dist(px, pz, pts):
    """到折线的距离和归一化弧长位置 t∈[0,1]。"""
    pts = np.asarray(pts, dtype=np.float64)
    seg = pts[1:] - pts[:-1]
    lens = np.hypot(seg[:, 0], seg[:, 1])
    cum = np.concatenate([[0], np.cumsum(lens)])
    best = np.full(px.shape, np.inf)
    bt = np.zeros(px.shape)
    for i in range(len(seg)):
        ax, az = pts[i]
        vx, vz = seg[i]
        u = np.clip(((px - ax) * vx + (pz - az) * vz) / (lens[i] ** 2), 0, 1)
        d = np.hypot(px - ax - u * vx, pz - az - u * vz)
        m = d < best
        best = np.where(m, d, best)
        bt = np.where(m, (cum[i] + u * lens[i]) / cum[-1], bt)
    return best, bt


class Terrain:
    @cached_property
    def coast(self) -> SDF:
        return SDF([L.COAST], cell=8, smooth=3)

    @cached_property
    def country(self) -> SDF:
        return SDF([L.COUNTRY_ZONE], cell=8, smooth=2)

    @cached_property
    def hub(self) -> SDF:
        return SDF([L.HUB_ZONE], cell=8, smooth=2)

    @cached_property
    def fuji(self) -> tuple[np.ndarray, np.ndarray]:
        """(地表 y 栅格, 湖面 y 栅格(非湖为 -1))"""
        h = fuji_raster().astype(np.float64)
        y = fuji_y(h)
        lake = np.zeros(h.shape, dtype=bool)
        gy, gx = np.gradient(h)
        flat = np.hypot(gx, gy) < 0.02
        for lv in FUJI_LAKES_M:
            lake |= flat & (np.abs(h - lv) < 0.8)
        lake = binary_opening(lake, iterations=2)
        lab, n = label(lake)
        sizes = np.bincount(lab.ravel())
        keep = np.zeros(n + 1, dtype=bool)
        keep[1:] = sizes[1:] > 400          # 去掉小块平地（稻田、停车场被误判）
        lake = keep[lab]
        water = np.where(lake, np.round(y) , -1.0)
        # 湖底按离岸距离加深
        from scipy.ndimage import distance_transform_edt
        dd = distance_transform_edt(lake)
        y = np.where(lake, np.round(y) - 1 - np.minimum(dd * 0.35, 7), y)
        return y.astype(np.float32), water.astype(np.float32)

    def _fuji_sample(self, x, z):
        y, w = self.fuji
        gx = x - L.FUJI[0] + FUJI_R
        gz = z - L.FUJI[1] + FUJI_R
        coords = [np.clip(gz, 0, 2 * FUJI_R).ravel(), np.clip(gx, 0, 2 * FUJI_R).ravel()]
        ys = map_coordinates(y, coords, order=1).reshape(x.shape)
        ws = map_coordinates(w, coords, order=0).reshape(x.shape)
        return ys, ws

    def sample(self, x, z) -> dict:
        x = np.asarray(x, dtype=np.float64)
        z = np.asarray(z, dtype=np.float64)
        S = L.SEED
        # ---- 背景丘陵 ----
        hills = smoothstep(-0.15, 0.45, fbm(x, z, 1800, S + 22, 3))
        H = 67 + 7 * fbm(x, z, 1400, S + 21, 4) + 50 * hills * ridged(x, z, 560, S + 23, 5) + 2.0 * fbm(x, z, 90, S + 24, 3)
        water = np.full(x.shape, -1.0)
        # ---- 箱根式火山口 ----
        r = np.hypot(x - L.HAKONE[0], z - L.HAKONE[1])
        prof = np.interp(r, [0, 300, 470, 600, 690, 900, 1150, 1500], [118, 119, 133, 158, 164, 130, 94, 72])
        cone = 66 * np.exp(-(np.hypot(x - L.HAKONE[0] - 230, z - L.HAKONE[1] - 140) / 250) ** 2)
        tex = 24 * ridged(x, z, 300, S + 31, 4) * smoothstep(250, 600, r) * smoothstep(1500, 900, r) + 3 * fbm(x, z, 120, S + 32, 3)
        hk = prof + cone + tex
        dl = np.hypot(x - L.HAKONE[0] + 170, z - L.HAKONE[1] + 70)
        lake_r = 290 + 45 * fbm(x, z, 260, S + 33, 3)
        in_lake = dl < lake_r
        hk = np.where(in_lake, L.HAKONE_LAKE_TOP - 2 - 7 * smoothstep(0, 120, lake_r - dl), np.maximum(hk, np.where(dl < lake_r + 40, L.HAKONE_LAKE_TOP + 1 + (dl - lake_r) * 0.15, hk)))
        mh = smoothstep(1650, 1150, r + 80 * fbm(x, z, 500, S + 34, 2))
        H = H + (hk - H) * mh
        water = np.where(in_lake & (mh > 0.99), L.HAKONE_LAKE_TOP, water)
        # ---- 关东平原 ----
        mc = smoothstep(-80, 160, self.country(x, z))
        plain = 65 + 2.5 * fbm(x, z, 700, S + 41, 3) + 1.2 * fbm(x, z, 160, S + 42, 2)
        H = H + (plain - H) * mc
        # ---- 河流 ----
        from .noise import _unit_grid
        if _unit_grid(x, z):
            from scipy.ndimage import map_coordinates
            h_, w_ = x.shape
            gx = x[0, 0] + 4 * np.arange((w_ + 6) // 4 + 1)
            gz = z[0, 0] + 4 * np.arange((h_ + 6) // 4 + 1)
            GX, GZ = np.meshgrid(gx.astype(np.float64), gz.astype(np.float64))
            cd, ct = _polyline_dist(GX, GZ, L.RIVER)
            ii, jj = np.mgrid[0:h_, 0:w_]
            co = [ii.ravel() / 4.0, jj.ravel() / 4.0]
            dr = map_coordinates(cd, co, order=1, mode="nearest").reshape(h_, w_)
            t = map_coordinates(ct, co, order=1, mode="nearest").reshape(h_, w_)
        else:
            dr, t = _polyline_dist(x, z, L.RIVER)
        dr = dr + 6 * fbm(x, z, 140, S + 51, 2)
        w = 9 + 13 * t
        bank = 62.8 + np.maximum(dr - w, 0) * 0.22
        H = np.where(dr < w, np.minimum(H, 58.5 - 2.5 * (1 - dr / w)), np.minimum(H, np.maximum(bank, np.where(dr < w + 60, bank, H))))
        in_river = dr < w
        # ---- 富士山 ----
        rf = np.hypot(x - L.FUJI[0], z - L.FUJI[1]) + 110 * fbm(x, z, 700, S + 61, 2)
        mf = smoothstep(L.FUJI_FADE, L.FUJI_FULL, rf)
        near = mf > 0
        if near.any():
            fy = np.zeros(x.shape)
            fw = np.full(x.shape, -1.0)
            fy[near], fw[near] = self._fuji_sample(x[near], z[near])
            fy = fy + 1.2 * fbm(x, z, 50, S + 62, 2)
            H = H + (fy - H) * mf
            lake = (fw > 0) & (mf > 0.98)
            water = np.where(lake, fw, water)
        # ---- 节日中心 ----
        mhb = smoothstep(-90, 50, self.hub(x, z))
        H = H + (L.HUB_TOP + 0.4 - H) * mhb
        # ---- 新宿城区 ----
        cx0, cz0, cx1, cz1 = self.city_rect
        ddx = np.maximum(np.maximum(cx0 - x, x - cx1), 0)
        ddz = np.maximum(np.maximum(cz0 - z, z - cz1), 0)
        dcity = np.hypot(ddx, ddz)
        mct = smoothstep(260, 30, dcity)
        H = H + (L.CITY_GROUND_TOP + 0.4 - H) * mct
        # ---- 海岸 ----
        sd = self.coast(x, z) + 120 * fbm(x, z, 1100, S + 11, 3) + 38 * fbm(x, z, 260, S + 12, 3)
        di = np.hypot(x - L.ISLET[0], z - L.ISLET[1])
        sd = np.maximum(sd, L.ISLET_R - di + 14 * fbm(x, z, 120, S + 13, 2))
        sd = np.where(dcity < 60, np.maximum(sd, 200), sd)   # 城区外围保证是陆地
        cliff = np.clip(smoothstep(0.05, 0.35, fbm(x, z, 1600, S + 14, 2)) + smoothstep(1300, 700, r) + 0.7 * smoothstep(1900, 1400, np.hypot(x - L.FUJI[0], z - L.FUJI[1])), 0, 1)
        cliff = cliff * (1 - mct) * (1 - mhb)
        islet = di < L.ISLET_R + 60
        islet_h = 63 + 34 * smoothstep(L.ISLET_R, 30, di) + 4 * fbm(x, z, 50, S + 15, 2)
        H = np.where(islet & (sd > 0), np.maximum(H * 0 + islet_h, 63), H)
        wc = 150 + (18 - 150) * cliff
        tcoast = smoothstep(0, wc, sd)
        land = 62.6 + (H - 62.6) * tcoast
        slope = 0.085 + 0.4 * cliff
        sea = np.maximum(L.SEABED_TOP + 0.0, 61.2 - (-sd) * slope + 1.5 * fbm(x, z, 200, S + 16, 2) * smoothstep(-30, -200, sd))
        sea = np.where(sd < -300, L.SEABED_TOP + 0.0, sea)
        H = np.where(sd >= 0, land, sea)
        top = np.floor(H).astype(np.int32)
        top = np.where(sd < -300, L.SEABED_TOP, top)
        water = np.where((water < 0) & (top < L.SEA_TOP), L.SEA_TOP, water)
        water = np.where(water <= top, -1, water)
        return {"top": top, "H": H, "water": water.astype(np.int32), "sd": sd, "cliff": cliff, "fuji": mf,
                "hakone": mh, "country": mc, "hub": mhb, "city": mct, "river": in_river, "dcity": dcity}

    @cached_property
    def city_rect(self):
        ox, oz = L.CITY_OFFSET
        x0, z0, x1, z1 = L.CITY_LOCAL_RECT
        return (x0 + ox, z0 + oz, x1 + ox, z1 + oz)


TERRAIN = Terrain()
