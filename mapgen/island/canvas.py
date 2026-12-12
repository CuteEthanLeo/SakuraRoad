"""一个 region（512×512）外加 M 格边距的体素画布。边距里也画，便于墙/栅栏连接和跨界要素，但只写出中间 512×512。"""
from __future__ import annotations

from collections import defaultdict

import numpy as np

from . import fastnbt as F

M = 8
N = 512 + 2 * M

# 需要按邻居重算连接属性的方块族
WALL_SUFFIX = "_wall"
CONNECT_FENCE = ("_fence",)
PANE = ("glass_pane", "iron_bars")


class RCanvas:
    def __init__(self, rx: int, rz: int, y_lo: int, y_hi: int):
        assert y_lo % 16 == 0 and y_hi % 16 == 0
        self.rx, self.rz = rx, rz
        self.x0, self.z0 = rx * 512 - M, rz * 512 - M
        self.y_lo, self.y_hi = y_lo, y_hi
        self.vol = np.zeros((y_hi - y_lo, N, N), dtype=np.uint16)
        self.palette = ["minecraft:air"]
        self._ids = {"minecraft:air": 0}
        self.block_entities: dict[tuple[int, int], list] = defaultdict(list)

    def id(self, state: str) -> int:
        i = self._ids.get(state)
        if i is None:
            i = self._ids[state] = len(self.palette)
            self.palette.append(state)
        return i

    def ids(self, states) -> np.ndarray:
        return np.array([self.id(s) for s in states], dtype=np.uint16)

    # ---- 坐标 ----
    def inside(self, x, y, z) -> bool:
        return 0 <= x - self.x0 < N and 0 <= z - self.z0 < N and self.y_lo <= y < self.y_hi

    def set(self, x: int, y: int, z: int, state: str) -> None:
        lx, lz, ly = x - self.x0, z - self.z0, y - self.y_lo
        if 0 <= lx < N and 0 <= lz < N and 0 <= ly < self.vol.shape[0]:
            self.vol[ly, lz, lx] = self.id(state)

    def set_if_air(self, x: int, y: int, z: int, state: str) -> None:
        lx, lz, ly = x - self.x0, z - self.z0, y - self.y_lo
        if 0 <= lx < N and 0 <= lz < N and 0 <= ly < self.vol.shape[0] and self.vol[ly, lz, lx] == 0:
            self.vol[ly, lz, lx] = self.id(state)

    def get(self, x: int, y: int, z: int) -> str:
        lx, lz, ly = x - self.x0, z - self.z0, y - self.y_lo
        if 0 <= lx < N and 0 <= lz < N and 0 <= ly < self.vol.shape[0]:
            return self.palette[self.vol[ly, lz, lx]]
        return "minecraft:air"

    def get_id(self, x: int, y: int, z: int) -> int:
        lx, lz, ly = x - self.x0, z - self.z0, y - self.y_lo
        if 0 <= lx < N and 0 <= lz < N and 0 <= ly < self.vol.shape[0]:
            return int(self.vol[ly, lz, lx])
        return -1

    def fill(self, x1, y1, z1, x2, y2, z2, state: str, only_air: bool = False) -> None:
        xa, xb = sorted((int(x1), int(x2)))
        ya, yb = sorted((int(y1), int(y2)))
        za, zb = sorted((int(z1), int(z2)))
        xa, xb = max(xa - self.x0, 0), min(xb - self.x0, N - 1)
        za, zb = max(za - self.z0, 0), min(zb - self.z0, N - 1)
        ya, yb = max(ya - self.y_lo, 0), min(yb - self.y_lo, self.vol.shape[0] - 1)
        if xa > xb or za > zb or ya > yb:
            return
        sl = self.vol[ya: yb + 1, za: zb + 1, xa: xb + 1]
        i = self.id(state)
        if only_air:
            sl[sl == 0] = i
        else:
            sl[...] = i

    def stamp(self, x: int, y: int, z: int, off: np.ndarray, sid: np.ndarray, only_air: np.ndarray | None = None) -> None:
        """off: (n,3) 的 (dx,dy,dz)；sid: 对应调色板下标；only_air: 为真的只替换空气。"""
        lx = off[:, 0] + (x - self.x0)
        ly = off[:, 1] + (y - self.y_lo)
        lz = off[:, 2] + (z - self.z0)
        ok = (lx >= 0) & (lx < N) & (lz >= 0) & (lz < N) & (ly >= 0) & (ly < self.vol.shape[0])
        if not ok.any():
            return
        lx, ly, lz, s = lx[ok], ly[ok], lz[ok], sid[ok]
        if only_air is not None:
            oa = only_air[ok]
            cur = self.vol[ly, lz, lx]
            keep = ~oa | (cur == 0)
            lx, ly, lz, s = lx[keep], ly[keep], lz[keep], s[keep]
        self.vol[ly, lz, lx] = s

    def add_block_entity(self, x: int, y: int, z: int, tag) -> None:
        from nbtlib import Compound, Int
        if not (self.x0 + M <= x < self.x0 + M + 512 and self.z0 + M <= z < self.z0 + M + 512):
            return
        tag = Compound(tag)
        tag["x"], tag["y"], tag["z"] = Int(x), Int(y), Int(z)
        self.block_entities[(x >> 4, z >> 4)].append(tag)

    # ---- 连接属性后处理 ----
    def fix_connections(self) -> int:
        """墙、栅栏、玻璃板按四邻重算连接（区块加载时不会触发方块更新，必须写对）。"""
        fam = {}
        for i, s in enumerate(self.palette):
            name = s.split("[", 1)[0]
            if name.endswith(WALL_SUFFIX):
                fam[i] = ("wall", name)
            elif name.endswith("_fence") and "gate" not in name:
                fam[i] = ("fence", name)
            elif name.endswith(PANE):
                fam[i] = ("pane", name)
        if not fam:
            return 0
        conn_ids = np.zeros(len(self.palette) + 64, dtype=bool)
        for i in fam:
            conn_ids[i] = True
        solid = np.ones(len(self.palette) + 64, dtype=bool)
        for i, s in enumerate(self.palette):
            n = s.split("[", 1)[0]
            if (n == "minecraft:air" or "leaves" in n or "lantern" in n or "torch" in n or "slab" in n or "stairs" in n
                    or "carpet" in n or "water" in n or "grass" in n or "flower" in n or "petals" in n or "fern" in n
                    or "sign" in n or "banner" in n or "button" in n or "rail" in n or "snow" == n[-4:] or "chain" in n
                    or "bamboo" in n or "sapling" in n or "bush" in n or "litter" in n or "lily" in n or "seagrass" in n):
                solid[i] = False
        keys = np.isin(self.vol, np.array(list(fam.keys()), dtype=np.uint16))
        ys, zs, xs = np.nonzero(keys)
        cnt = 0
        H = self.vol.shape[0]
        for y, z, x in zip(ys.tolist(), zs.tolist(), xs.tolist()):
            kind, name = fam[int(self.vol[y, z, x])]
            dirs = {}
            for d, (dx, dz) in (("north", (0, -1)), ("south", (0, 1)), ("west", (-1, 0)), ("east", (1, 0))):
                nx, nz = x + dx, z + dz
                if 0 <= nx < N and 0 <= nz < N:
                    nid = int(self.vol[y, nz, nx])
                    c = bool(conn_ids[nid] or (solid[nid] and nid != 0))
                else:
                    c = False
                dirs[d] = c
            if kind == "wall":
                above = int(self.vol[y + 1, z, x]) if y + 1 < H else 0
                straight = (dirs["north"] and dirs["south"] and not dirs["east"] and not dirs["west"]) or \
                           (dirs["east"] and dirs["west"] and not dirs["north"] and not dirs["south"])
                up = (not straight) or (above != 0 and conn_ids[above])
                props = ",".join(f"{d}={'low' if dirs[d] else 'none'}" for d in ("east", "north", "south", "west"))
                state = f"{name}[{props},up={'true' if up else 'false'},waterlogged=false]"
            else:
                props = ",".join(f"{d}={'true' if dirs[d] else 'false'}" for d in ("east", "north", "south", "west"))
                state = f"{name}[{props},waterlogged=false]"
            self.vol[y, z, x] = self.id(state)
            # 新 id 也要算作同族（后面的邻居判断用）
            nid = self._ids[state]
            if nid >= len(conn_ids):
                conn_ids = np.concatenate([conn_ids, np.zeros(256, dtype=bool)])
                solid = np.concatenate([solid, np.ones(256, dtype=bool)])
            conn_ids[nid] = True
            fam[nid] = (kind, name)
            cnt += 1
        return cnt

    # ---- 写出 ----
    def chunks(self, biome_fn, skip_fn=None) -> dict[tuple[int, int], bytes]:
        """biome_fn(cx, cz, sy) → 生物群系；skip_fn(cx, cz) 为真的区块不写（交给超平坦海洋）。"""
        out = {}
        base_top = self.y_lo >> 4
        for lcz in range(32):
            for lcx in range(32):
                cx, cz = self.rx * 32 + lcx, self.rz * 32 + lcz
                if skip_fn and skip_fn(cx, cz):
                    continue
                ox, oz = M + lcx * 16, M + lcz * 16
                secs = list(F.base_sections(base_top, biome_fn(cx, cz, base_top - 1)))
                for sy in range(base_top, self.y_hi >> 4):
                    ly = sy * 16 - self.y_lo
                    blk = self.vol[ly: ly + 16, oz: oz + 16, ox: ox + 16]
                    b = F.section_bytes(sy, blk.reshape(-1).astype(np.int64), self.palette, biome_fn(cx, cz, sy))
                    if b is not None:
                        secs.append(b)
                out[(cx, cz)] = F.chunk_bytes(cx, cz, secs, self.block_entities.get((cx, cz)))
        return out
