"""单个 region 的生成：地形 → 地表材质 → 水 → 规划要素（道路、建筑）→ 植被 → 城区移植 → 写出。"""
from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import layout as L
from .canvas import M, N, RCanvas
from .noise import fbm, hash01, hash_grid
from .terrain import TERRAIN
from .veg import GROUND_COVER, bamboo, tree

ROOT = Path(__file__).resolve().parents[2]
CITY_WORLD = ROOT / "out" / "city" / "Sakura-Shinjuku"

S_GRASS = "minecraft:grass_block[snowy=false]"
S_DIRT = "minecraft:dirt"
S_STONE = "minecraft:stone"
S_SAND = "minecraft:sand"
S_WATER = "minecraft:water[level=0]"


class Ctx:
    """一个 region 的所有逐列数组（N×N，含边距）。"""

    def __init__(self, rx: int, rz: int, plan=None):
        self.rx, self.rz, self.plan = rx, rz, plan
        self.x0, self.z0 = rx * 512 - M, rz * 512 - M
        xs = np.arange(N) + self.x0
        zs = np.arange(N) + self.z0
        self.X, self.Z = np.meshgrid(xs.astype(np.float64), zs.astype(np.float64))
        self.s = TERRAIN.sample(self.X, self.Z)
        self.top = self.s["top"].copy()
        self.water = self.s["water"].copy()
        self.occupied = np.zeros((N, N), dtype=bool)   # 道路、建筑占用：不种树
        self.no_cover = np.zeros((N, N), dtype=bool)
        self.surface = np.empty((N, N), dtype=object)
        self.soil = np.empty((N, N), dtype=object)

    def lx(self, x):
        return x - self.x0

    def lz(self, z):
        return z - self.z0


def slope_of(top: np.ndarray) -> np.ndarray:
    t = top.astype(np.float64)
    gz, gx = np.gradient(t)
    return np.maximum(np.abs(gx), np.abs(gz))


def materials(c: Ctx) -> None:
    s, top = c.s, c.top
    X, Z = c.X, c.Z
    sl = slope_of(top)
    n1 = fbm(X, Z, 40, L.SEED + 101, 3)
    n2 = fbm(X, Z, 13, L.SEED + 102, 2)
    surf = np.full((N, N), S_GRASS, dtype=object)
    soil = np.full((N, N), S_DIRT, dtype=object)
    forest = (s["fuji"] > 0.3) | (s["hakone"] > 0.3)
    surf[forest & (n1 > 0.3)] = "minecraft:podzol[snowy=false]"
    surf[(n1 < -0.5) & (s["country"] < 0.5)] = "minecraft:coarse_dirt"
    surf[(s["hakone"] > 0.5) & (n2 > 0.55)] = "minecraft:moss_block"
    # 陡坡
    steep = sl >= 2
    mid = (sl >= 1.4) & ~steep
    rock = np.where(n2 > 0.25, "minecraft:andesite", np.where(n2 < -0.3, "minecraft:tuff", S_STONE))
    surf[steep] = rock[steep]
    soil[steep] = S_STONE
    surf[mid] = np.where(n1 > 0, "minecraft:coarse_dirt", "minecraft:gravel")[mid]
    # 富士山上部：火山砂砾、雪
    fj = s["fuji"] > 0.5
    scoria = fj & (top > 178 + 6 * n1)
    surf[scoria] = np.where(n2 > 0.35, "minecraft:gravel", np.where(n2 < -0.35, "minecraft:tuff", "minecraft:coarse_dirt"))[scoria]
    soil[scoria] = "minecraft:coarse_dirt"
    alpine = fj & (top > 163 + 6 * n1) & ~scoria
    surf[alpine & (n2 > 0.1)] = "minecraft:coarse_dirt"
    snow = fj & (top > 258 + 5 * n1)
    surf[snow] = "minecraft:snow_block"
    soil[snow] = "minecraft:snow_block"
    # 沙滩 / 水下
    beach = (s["sd"] < 34 + 18 * n1) & (top <= 64) & (s["cliff"] < 0.55) & (s["city"] < 0.5) & (s["hub"] < 0.5)
    surf[beach] = S_SAND
    soil[beach] = S_SAND
    wet = c.water > top
    bed = np.where(n2 > 0.35, "minecraft:gravel", np.where((n2 < -0.45) & (c.water - top < 5), "minecraft:clay", S_SAND))
    surf[wet] = bed[wet]
    soil[wet] = np.where(bed[wet] == "minecraft:clay", "minecraft:clay", S_SAND)
    river = s["river"] & wet
    surf[river] = np.where(n2 > 0, "minecraft:gravel", "minecraft:mud")[river]
    soil[river] = S_DIRT
    c.surface, c.soil, c.slope = surf, soil, sl


def fill(cv: RCanvas, c: Ctx) -> None:
    """按列填地形：石头 / 3 层表土 / 表层 / 水。逐 16 层处理，省内存。"""
    top, water = c.top, c.water
    sid = cv.ids(list(c.surface.ravel())).reshape(N, N)
    oid = cv.ids(list(c.soil.ravel())).reshape(N, N)
    stone = np.uint16(cv.id(S_STONE))
    wid = np.uint16(cv.id(S_WATER))
    air = np.uint16(0)
    for y0 in range(cv.y_lo, cv.y_hi, 16):
        ys = np.arange(y0, y0 + 16, dtype=np.int32)[:, None, None]
        t = top[None]
        blk = np.where(ys == t, sid[None], np.where((ys < t) & (ys >= t - 3), oid[None], np.where(ys < t - 3, stone, air)))
        blk = np.where((ys > t) & (ys <= water[None]), wid, blk)
        cv.vol[y0 - cv.y_lo: y0 - cv.y_lo + 16] = blk


# ---------------- 植被 ----------------
CELL = 5


def _tree_kind(c: Ctx, i: int, j: int, r: float, r2: float) -> str | None:
    s = c.s
    t = c.top[i, j]
    if s["fuji"][i, j] > 0.5:
        if t > 178:
            return None
        if t > 163:
            return "small_spruce" if r < 0.5 else None
        return "sugi" if r < 0.62 else ("birch" if r < 0.75 else "oak")
    if s["hakone"][i, j] > 0.4:
        return "sugi" if r < 0.3 else ("oak" if r < 0.6 else ("dark_oak" if r < 0.75 else ("birch" if r < 0.85 else ("cherry" if r < 0.92 else "bush"))))
    if s["hub"][i, j] > 0.5:
        return "cherry" if r < 0.5 else ("oak" if r < 0.8 else "birch")
    if s["sd"][i, j] < 140 and t < 72:
        return "pine" if r < 0.8 else "bush"
    if s["country"][i, j] > 0.5:
        return "cherry" if r < 0.25 else ("oak" if r < 0.55 else ("sugi" if r < 0.8 else "bush"))
    return "oak" if r < 0.35 else ("sugi" if r < 0.6 else ("birch" if r < 0.7 else ("cherry" if r < 0.8 else ("dark_oak" if r < 0.9 else "bush"))))


def density(c: Ctx) -> np.ndarray:
    s = c.s
    X, Z = c.X, c.Z
    patch = np.clip(0.5 + 1.2 * fbm(X, Z, 380, L.SEED + 201, 3), 0, 1)
    d = 0.42 * patch
    d = np.where(s["fuji"] > 0.5, np.clip(0.75 * np.clip(0.4 + fbm(X, Z, 300, L.SEED + 202, 2), 0.25, 1), 0, 0.85), d)
    d = np.where(s["hakone"] > 0.5, 0.55 * np.clip(0.55 + fbm(X, Z, 250, L.SEED + 203, 2), 0.2, 1), d)
    d = d * (1 - np.clip(s["country"], 0, 1) * 0.88)
    d = np.where((s["sd"] < 140) & (c.top < 72), 0.12 * patch + 0.03, d)
    d = d * (1 - s["city"]) * (1 - 0.7 * s["hub"])
    d = np.where(c.slope > 1.6, 0, d)
    return d


def plant(cv: RCanvas, c: Ctx) -> int:
    d = density(c)
    # 全局网格：格子 (gx, gz) 里一个候选点
    gx0, gz0 = (c.x0 - 6) // CELL, (c.z0 - 6) // CELL
    gx1, gz1 = (c.x0 + N + 6) // CELL, (c.z0 + N + 6) // CELL
    gx, gz = np.meshgrid(np.arange(gx0, gx1 + 1), np.arange(gz0, gz1 + 1))
    jx = (hash_grid(gx, gz, 11) * CELL).astype(int)
    jz = (hash_grid(gx, gz, 12) * CELL).astype(int)
    px, pz = gx * CELL + jx, gz * CELL + jz
    pr = hash_grid(gx, gz, 13)
    kr = hash_grid(gx, gz, 14)
    vr = (hash_grid(gx, gz, 15) * 6).astype(int)
    li, lj = pz - c.z0, px - c.x0
    ok = (li >= 0) & (li < N) & (lj >= 0) & (lj < N)
    n = 0
    grass_ids = {cv.id(S_GRASS), cv.id("minecraft:podzol[snowy=false]"), cv.id("minecraft:coarse_dirt"),
                 cv.id(S_DIRT), cv.id("minecraft:moss_block")}
    for a, b, p, k, v, x, z in zip(li[ok], lj[ok], pr[ok], kr[ok], vr[ok], px[ok], pz[ok]):
        if p >= d[a, b] or c.occupied[a, b] or c.water[a, b] > c.top[a, b]:
            continue
        t = int(c.top[a, b])
        if cv.get_id(x, t, z) not in grass_ids or cv.get_id(x, t + 1, z) != 0:
            continue
        kind = _tree_kind(c, a, b, k, p)
        if kind is None:
            continue
        tp = tree(kind, int(v))
        sid = cv.ids(tp.st)
        cv.stamp(int(x), t + 1, int(z), tp.off_a, sid, tp.air_a)
        if kind in ("sugi", "dark_oak", "small_spruce"):
            cv.set(int(x), t, int(z), S_DIRT)
        n += 1
    # 竹林：箱根与乡村边缘的斑块
    bam = (fbm(c.X, c.Z, 160, L.SEED + 210, 2) > 0.42) & ((c.s["hakone"] > 0.3) | (c.s["country"] > 0.3)) & (c.slope < 1.2)
    bam &= ~c.occupied & (c.water <= c.top) & (c.s["fuji"] < 0.3)
    hb = hash_grid(c.X.astype(np.int64), c.Z.astype(np.int64), 220)
    for a, b in zip(*np.nonzero(bam & (hb < 0.22))):
        x, z, t = int(c.X[a, b]), int(c.Z[a, b]), int(c.top[a, b])
        if cv.get_id(x, t + 1, z) == 0 and cv.get(x, t, z) in (S_GRASS, "minecraft:podzol[snowy=false]", S_DIRT, "minecraft:coarse_dirt"):
            tp = bamboo(9 + int(hb[a, b] * 40) % 7)
            cv.stamp(x, t + 1, z, tp.off_a, cv.ids(tp.st), tp.air_a)
    return n


def ground_cover(cv: RCanvas, c: Ctx) -> None:
    s = c.s
    kind = np.full((N, N), "meadow", dtype=object)
    kind[(s["fuji"] > 0.5) | (s["hakone"] > 0.5)] = "forest"
    kind[(s["fuji"] > 0.5) & (c.top > 140)] = "taiga"
    kind[(s["fuji"] > 0.5) & (c.top > 163)] = "alpine"
    kind[(s["sd"] < 120) & (c.top < 70)] = "coast"
    r = hash_grid(c.X.astype(np.int64), c.Z.astype(np.int64), 301)
    grass = cv.id(S_GRASS)
    pod = cv.id("minecraft:podzol[snowy=false]")
    li = np.arange(N)
    tops = c.top
    ly = tops - cv.y_lo
    valid = (ly >= 0) & (ly + 1 < cv.vol.shape[0]) & ~c.no_cover & (c.water <= tops)
    ii, jj = np.nonzero(valid)
    ground = cv.vol[ly[ii, jj], ii, jj]
    above = cv.vol[ly[ii, jj] + 1, ii, jj]
    ok = ((ground == grass) | (ground == pod)) & (above == 0)
    ii, jj = ii[ok], jj[ok]
    # 樱花树下铺花瓣
    cherry_leaf = cv._ids.get("minecraft:cherry_leaves[distance=1,persistent=true,waterlogged=false]")
    for k in ("meadow", "forest", "taiga", "coast", "alpine"):
        sel = kind[ii, jj] == k
        a, b = ii[sel], jj[sel]
        rr = r[a, b]
        acc = 0.0
        for state, p in GROUND_COVER[k]:
            m = (rr >= acc) & (rr < acc + p)
            acc += p
            if not m.any():
                continue
            if state == "minecraft:tall_grass":
                cv.vol[ly[a[m], b[m]] + 1, a[m], b[m]] = cv.id("minecraft:tall_grass[half=lower]")
                up = ly[a[m], b[m]] + 2
                okk = up < cv.vol.shape[0]
                cv.vol[up[okk], a[m][okk], b[m][okk]] = cv.id("minecraft:tall_grass[half=upper]")
            elif state == "minecraft:large_fern":
                cv.vol[ly[a[m], b[m]] + 1, a[m], b[m]] = cv.id("minecraft:large_fern[half=lower]")
                up = ly[a[m], b[m]] + 2
                okk = up < cv.vol.shape[0]
                cv.vol[up[okk], a[m][okk], b[m][okk]] = cv.id("minecraft:large_fern[half=upper]")
            else:
                cv.vol[ly[a[m], b[m]] + 1, a[m], b[m]] = cv.id(state)
    if cherry_leaf is not None:
        # 列里有樱花叶的草地 → 花瓣
        has = (cv.vol == cherry_leaf).any(axis=0)
        sel = has[ii, jj] & (r[ii, jj] < 0.45)
        a, b = ii[sel], jj[sel]
        cur = cv.vol[ly[a, b] + 1, a, b]
        a, b = a[cur == 0], b[cur == 0]
        cv.vol[ly[a, b] + 1, a, b] = cv.id("minecraft:pink_petals[facing=north,flower_amount=4]")


# ---------------- 稻田、麦田、茶园 ----------------
FW, FD = 26, 17          # 田块大小（全局对齐的网格）


_FIELD_CACHE: dict = {}


def field_info(gx: int, gz: int, plan) -> tuple[int, float] | None:
    """这块田画不画、地面高度多少——只用全局数据判断（地形、分区、道路和构筑物的位置），各 region 结论一致。"""
    key = (gx, gz)
    if key in _FIELD_CACHE:
        return _FIELD_CACHE[key]
    from .terrain import TERRAIN
    wx0, wz0 = gx * FW, gz * FD
    cxw, czw = wx0 + FW / 2, wz0 + FD / 2
    res = None
    xs = np.array([wx0, wx0 + FW, wx0, wx0 + FW, cxw], dtype=float)
    zs = np.array([wz0, wz0, wz0 + FD, wz0 + FD, czw], dtype=float)
    corners = TERRAIN.sample(xs, zs)
    tops = corners["top"]
    ok = (corners["country"].min() >= 0.8 and not (corners["water"] > corners["top"]).any() and not corners["river"].any()
          and tops.max() - tops.min() <= 2 and fbm(np.array([cxw]), np.array([czw]), 260, L.SEED + 4243, 2)[0] >= -0.25)
    if ok and plan is not None:
        rad = math.hypot(FW, FD) / 2 + 4
        for p in plan.pieces:
            bx0, bz0, bx1, bz1 = p.bbox
            if bx0 - 60 > cxw or bx1 + 60 < cxw or bz0 - 60 > czw or bz1 + 60 < czw:
                continue
            r_ = plan.roads[p.road]
            seg = r_.xz[p.i0: p.i1 + 1]
            if np.min(np.hypot(seg[:, 0] - cxw, seg[:, 1] - czw)) < rad + r_.cls.W + 3:
                ok = False
                break
        if ok:
            for b in plan.builders:
                bb = getattr(b, "bb", None)
                if bb and bb[0] - 4 <= wx0 + FW and bb[2] + 4 >= wx0 and bb[1] - 4 <= wz0 + FD and bb[3] + 4 >= wz0:
                    ok = False
                    break
        if ok:
            for pad in plan.pads:
                xs_ = [q[0] for q in pad.poly]
                zs_ = [q[1] for q in pad.poly]
                if min(xs_) - pad.reach <= wx0 + FW and max(xs_) + pad.reach >= wx0 and min(zs_) - pad.reach <= wz0 + FD and max(zs_) + pad.reach >= wz0:
                    ok = False
                    break
    if ok:
        res = (int(round(float(np.median(tops)))), hash01(gx, gz, 4242))
    _FIELD_CACHE[key] = res
    return res


def fields(cv: RCanvas, c: Ctx) -> int:
    """关东平原上铺稻田（浅水 + 海草当秧苗）、金色麦田，丘陵边缘种茶垄。地块按全局网格对齐，跨 region 一致。"""
    s = c.s
    if (s["country"] < 0.6).all():
        return 0
    n = 0
    ids = {k: cv.id(v) for k, v in {
        "water": S_WATER, "mud": "minecraft:mud", "dirt": S_DIRT, "grass": S_GRASS, "rice": "minecraft:seagrass",
        "farm": "minecraft:farmland[moisture=7]", "wheat": "minecraft:wheat[age=7]", "young": "minecraft:wheat[age=4]",
        "path": "minecraft:dirt_path", "hay": "minecraft:hay_block[axis=y]"}.items()}
    gx0, gz0 = (c.x0 // FW) - 1, (c.z0 // FD) - 1
    gx1, gz1 = (c.x0 + N) // FW + 1, (c.z0 + N) // FD + 1
    for gz in range(gz0, gz1 + 1):
        for gx in range(gx0, gx1 + 1):
            wx0, wz0 = gx * FW, gz * FD
            i0, j0 = wz0 - c.z0, wx0 - c.x0
            a0, a1, b0, b1 = max(i0, 0), min(i0 + FD, N), max(j0, 0), min(j0 + FW, N)
            if a0 >= a1 or b0 >= b1:
                continue
            info = field_info(gx, gz, c.plan)
            if info is None:
                continue
            level, r = info
            kind = "rice" if r < 0.68 else ("wheat" if r < 0.86 else ("young" if r < 0.94 else "fallow"))
            for i in range(a0, a1):
                for j in range(b0, b1):
                    li, lj = i - i0, j - j0
                    edge = li == 0 or lj == 0 or li == FD - 1 or lj == FW - 1
                    t = int(c.top[i, j])
                    ly = level - cv.y_lo
                    if t > level:
                        cv.vol[ly + 1: t - cv.y_lo + 1, i, j] = 0
                    elif t < level:
                        cv.vol[t - cv.y_lo + 1: ly, i, j] = ids["dirt"]
                    cv.vol[ly + 1: ly + 4, i, j] = 0
                    c.top[i, j] = level
                    c.occupied[i, j] = True
                    if edge:
                        cv.vol[ly, i, j] = ids["path"] if (li == 0 and gx % 3 == 0) else ids["grass"]
                        c.no_cover[i, j] = (li == 0 and gx % 3 == 0)
                        continue
                    c.no_cover[i, j] = True
                    if kind == "rice":
                        cv.vol[ly - 1, i, j] = ids["mud"]
                        plant_row = lj % 2 == 1 and hash01(gx, gz, i, j) < 0.9
                        cv.vol[ly, i, j] = ids["rice"] if plant_row else ids["water"]
                    elif kind in ("wheat", "young"):
                        if li == FD // 2:
                            cv.vol[ly, i, j] = ids["water"]
                        else:
                            cv.vol[ly, i, j] = ids["farm"]
                            cv.vol[ly + 1, i, j] = ids["wheat"] if kind == "wheat" else ids["young"]
                    else:
                        cv.vol[ly, i, j] = ids["farm"] if lj % 3 else ids["dirt"]
                        if kind == "fallow" and hash01(gx, gz, 7) < 0.5 and li == 3 and lj == 4:
                            cv.vol[ly + 1, i, j] = ids["hay"]
            n += 1
    return n


def tea(cv: RCanvas, c: Ctx) -> int:
    """茶园：平原边缘的缓坡上，一垄一垄的修剪灌木（杜鹃叶），垄间留土路。"""
    s = c.s
    zone = (s["country"] > 0.15) & (s["country"] < 0.75) & (c.slope < 0.9) & ~c.occupied & (c.water <= c.top)
    zone &= fbm(c.X, c.Z, 220, L.SEED + 4300, 2) > 0.18
    if not zone.any():
        return 0
    leaf = cv.id("minecraft:azalea_leaves[distance=1,persistent=true,waterlogged=false]")
    ii, jj = np.nonzero(zone & ((c.Z.astype(np.int64) % 3) != 0))
    ly = c.top[ii, jj] - cv.y_lo + 1
    ok = (ly >= 0) & (ly < cv.vol.shape[0])
    ii, jj, ly = ii[ok], jj[ok], ly[ok]
    free = cv.vol[ly, ii, jj] == 0
    cv.vol[ly[free], ii[free], jj[free]] = leaf
    c.occupied[zone] = True
    c.no_cover[zone] = True
    return int(free.sum())


# ---------------- 城区移植 ----------------
@lru_cache(maxsize=8)
def _city_region(rx: int, rz: int):
    from ..anvil import read_region
    p = CITY_WORLD / "region" / f"r.{rx}.{rz}.mca"
    return read_region(p) if p.is_file() else {}


def city_chunks(cx: int, cz: int):
    ox, oz = L.CITY_OFFSET[0] // 16, L.CITY_OFFSET[1] // 16
    lcx, lcz = cx - ox, cz - oz
    return _city_region(lcx >> 5, lcz >> 5).get((lcx, lcz))


def import_city(cv: RCanvas, c: Ctx) -> int:
    from ..anvil import bits_for, state_key, unpack
    n = 0
    x0, z0, x1, z1 = TERRAIN.city_rect
    for lcz in range(-1, 33):
        for lcx in range(-1, 33):
            cx, cz = cv.rx * 32 + lcx, cv.rz * 32 + lcz
            if cx * 16 + 15 < x0 - 16 or cx * 16 > x1 + 16 or cz * 16 + 15 < z0 - 16 or cz * 16 > z1 + 16:
                continue
            ch = city_chunks(cx, cz)
            if ch is None:
                continue
            bx, bz = cx * 16 - cv.x0, cz * 16 - cv.z0
            for sec in ch["sections"]:
                sy = int(sec["Y"])
                ly = sy * 16 - cv.y_lo
                if ly < 0 or ly + 16 > cv.vol.shape[0] or "block_states" not in sec:
                    continue
                pal = sec["block_states"]["palette"]
                ids = cv.ids([state_key(p) for p in pal])
                if "data" in sec["block_states"]:
                    vals = unpack(sec["block_states"]["data"], bits_for(len(pal)))
                    blk = ids[vals].reshape(16, 16, 16)
                else:
                    blk = np.full((16, 16, 16), ids[0], dtype=np.uint16)
                zs0, xs0 = max(bz, 0), max(bx, 0)
                zs1, xs1 = min(bz + 16, N), min(bx + 16, N)
                if zs0 >= zs1 or xs0 >= xs1:
                    continue
                cv.vol[ly: ly + 16, zs0:zs1, xs0:xs1] = blk[:, zs0 - bz: zs1 - bz, xs0 - bx: xs1 - bx]
            # 城区地块：不再种树、不铺地被
            a0, a1 = max(bz, 0), min(bz + 16, N)
            b0, b1 = max(bx, 0), min(bx + 16, N)
            c.occupied[a0:a1, b0:b1] = True
            c.no_cover[a0:a1, b0:b1] = True
            n += 1
    return n


# ---------------- 生物群系 ----------------
def biome_fn(c: Ctx):
    s = c.s
    cache = {}

    def fn(cx: int, cz: int, sy: int) -> str:
        key = (cx, cz)
        if key not in cache:
            i = min(max(cz * 16 + 8 - c.z0, 0), N - 1)
            j = min(max(cx * 16 + 8 - c.x0, 0), N - 1)
            t = int(c.top[i, j])
            if c.water[i, j] > t and s["river"][i, j]:
                b = "minecraft:river"
            elif c.water[i, j] > t and c.water[i, j] == L.SEA_TOP and s["sd"][i, j] < 0:
                b = "minecraft:deep_ocean" if t < 46 else "minecraft:ocean"
            elif s["city"][i, j] > 0.5:
                b = "minecraft:plains"
            elif s["hub"][i, j] > 0.5:
                b = "minecraft:cherry_grove"
            elif s["sd"][i, j] < 45 and t <= 65:
                b = "minecraft:beach"
            elif s["fuji"][i, j] > 0.5:
                b = "minecraft:old_growth_spruce_taiga" if t < 140 else ("minecraft:taiga" if t < 175 else "minecraft:windswept_gravelly_hills")
            elif s["hakone"][i, j] > 0.5:
                b = "minecraft:forest"
            elif s["country"][i, j] > 0.5:
                b = "minecraft:plains"
            else:
                b = "minecraft:forest" if fbm(np.array([cx * 16.0]), np.array([cz * 16.0]), 600, 77, 2)[0] > 0 else "minecraft:plains"
            cache[key] = (b, t)
        b, t = cache[key]
        if b.startswith("minecraft:windswept") or (s["fuji"][min(max(cz * 16 + 8 - c.z0, 0), N - 1), min(max(cx * 16 + 8 - c.x0, 0), N - 1)] > 0.5 and sy * 16 >= 240):
            return "minecraft:snowy_slopes" if sy * 16 >= 240 else b
        return b
    return fn


def is_flat_ocean(c: Ctx):
    def fn(cx: int, cz: int) -> bool:
        a, b = cz * 16 - c.z0, cx * 16 - c.x0
        t = c.top[a:a + 16, b:b + 16]
        w = c.water[a:a + 16, b:b + 16]
        return bool((t == L.SEABED_TOP).all() and (w == L.SEA_TOP).all() and not c.occupied[a:a + 16, b:b + 16].any())
    return fn


def build_region(rx: int, rz: int, plan=None, out_dir: Path | None = None) -> dict:
    import time
    t0 = time.monotonic()
    c = Ctx(rx, rz, plan)
    if plan is not None:
        plan.conform(c)          # 道路 / 场地平整改地形
    materials(c)
    if plan is not None:
        plan.paint_ground(c)     # 场地铺装等改地表材质
    hi = int(max(c.top.max(), c.water.max())) + 60
    city = (TERRAIN.city_rect[0] - 16 < c.x0 + N and TERRAIN.city_rect[2] + 16 > c.x0
            and TERRAIN.city_rect[1] - 16 < c.z0 + N and TERRAIN.city_rect[3] + 16 > c.z0)
    if city:
        hi = 320
    y_hi = min(320, (hi + 15) // 16 * 16)
    cv = RCanvas(rx, rz, 32, y_hi)
    fill(cv, c)
    nc = import_city(cv, c) if city else 0
    if plan is not None:
        plan.draw(cv, c)          # 道路、桥、隧道、建筑
    nf = fields(cv, c)
    tea(cv, c)
    nt = plant(cv, c)
    ground_cover(cv, c)
    nconn = cv.fix_connections()
    chunks = cv.chunks(biome_fn(c), is_flat_ocean(c))
    rep = {"region": [rx, rz], "chunks": len(chunks), "trees": nt, "fields": nf, "city_chunks": nc, "connections": nconn,
           "palette": len(cv.palette), "seconds": round(time.monotonic() - t0, 1)}
    if chunks and out_dir is not None:
        from .fastnbt import region_file
        out_dir.mkdir(parents=True, exist_ok=True)
        data = region_file(chunks)
        (out_dir / f"r.{rx}.{rz}.mca").write_bytes(data)
        rep["bytes"] = len(data)
    return rep
