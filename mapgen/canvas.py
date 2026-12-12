"""体素画布与世界写出。

Canvas 覆盖按区块对齐的矩形 [x0, x0+w) × [z0, z0+d)，竖向存 [y_lo, y_hi)：
- y_lo 以下写成常量 section（基岩 + 石头），不占内存；
- y_hi 以上全是空气，不写。
vol[y - y_lo, z - z0, x - x0] 是调色板下标，0 = 空气。
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Callable

import numpy as np
from nbtlib import Byte, Compound, Int, List, String

from . import MAX_Y, MIN_Y
from .anvil import base_sections, chunk_nbt, nbt_bytes, parse_state, region_bytes, section_nbt


class Canvas:
    def __init__(self, x0: int, z0: int, w: int, d: int, y_lo: int, y_hi: int):
        assert x0 % 16 == 0 and z0 % 16 == 0 and w % 16 == 0 and d % 16 == 0
        assert y_lo % 16 == 0 and y_hi % 16 == 0 and MIN_Y < y_lo < y_hi <= MAX_Y + 1
        self.x0, self.z0, self.w, self.d, self.y_lo, self.y_hi = x0, z0, w, d, y_lo, y_hi
        self.vol = np.zeros((y_hi - y_lo, d, w), dtype=np.uint16)
        self.palette = ["minecraft:air"]
        self._ids = {"minecraft:air": 0}
        self.block_entities: dict[tuple[int, int], list[Compound]] = defaultdict(list)

    # ---- 调色板 ----
    def id(self, state: str) -> int:
        if state not in self._ids:
            self._ids[state] = len(self.palette)
            self.palette.append(state)
        return self._ids[state]

    # ---- 写方块 ----
    def set(self, x: int, y: int, z: int, state: str) -> None:
        lx, ly, lz = x - self.x0, y - self.y_lo, z - self.z0
        if 0 <= lx < self.w and 0 <= lz < self.d and 0 <= ly < self.vol.shape[0]:
            self.vol[ly, lz, lx] = self.id(state)

    def get(self, x: int, y: int, z: int) -> str:
        lx, ly, lz = x - self.x0, y - self.y_lo, z - self.z0
        if 0 <= lx < self.w and 0 <= lz < self.d and 0 <= ly < self.vol.shape[0]:
            return self.palette[self.vol[ly, lz, lx]]
        return "minecraft:air"

    def fill(self, x1: int, y1: int, z1: int, x2: int, y2: int, z2: int, state: str) -> None:
        """闭区间长方体。"""
        xa, xb = sorted((x1, x2))
        ya, yb = sorted((y1, y2))
        za, zb = sorted((z1, z2))
        xa, xb = max(xa, self.x0), min(xb, self.x0 + self.w - 1)
        za, zb = max(za, self.z0), min(zb, self.z0 + self.d - 1)
        ya, yb = max(ya, self.y_lo), min(yb, self.y_hi - 1)
        if xa > xb or za > zb or ya > yb:
            return
        self.vol[ya - self.y_lo : yb - self.y_lo + 1, za - self.z0 : zb - self.z0 + 1, xa - self.x0 : xb - self.x0 + 1] = self.id(state)

    def column(self, x: int, z: int, y_top: int, layers: list[tuple[int, str]]) -> None:
        """从 y_top 往下按 (厚度, 方块) 铺，剩下的直到 y_lo 用最后一层。"""
        y = y_top
        for i, (n, state) in enumerate(layers):
            last = i == len(layers) - 1
            bottom = self.y_lo if last else y - n + 1
            self.fill(x, bottom, z, x, y, z, state)
            y = bottom - 1

    def add_block_entity(self, x: int, y: int, z: int, tag: Compound) -> None:
        tag = Compound(tag)
        tag["x"], tag["y"], tag["z"] = Int(x), Int(y), Int(z)
        self.block_entities[(x >> 4, z >> 4)].append(tag)

    # ---- 写出 ----
    def write(self, world: Path, biome: Callable[[int, int], str] | str = "minecraft:plains",
              bedrock: str = "minecraft:bedrock", stone: str = "minecraft:stone") -> dict:
        region_dir = world / "region"
        region_dir.mkdir(parents=True, exist_ok=True)
        pal = self.palette
        by_region: dict[tuple[int, int], dict[tuple[int, int], bytes]] = defaultdict(dict)
        n_chunks = n_sections = 0
        for cz in range(self.z0 >> 4, (self.z0 + self.d) >> 4):
            for cx in range(self.x0 >> 4, (self.x0 + self.w) >> 4):
                b = biome(cx, cz) if callable(biome) else biome
                secs = list(base_sections(bedrock, stone, b, self.y_lo >> 4))
                lx, lz = cx * 16 - self.x0, cz * 16 - self.z0
                for sy in range(self.y_lo >> 4, self.y_hi >> 4):
                    ly = sy * 16 - self.y_lo
                    block = self.vol[ly : ly + 16, lz : lz + 16, lx : lx + 16]
                    sec = section_nbt(sy, block.reshape(-1).astype(np.int64), pal, b)
                    if sec is not None:
                        secs.append(sec)
                root = chunk_nbt(cx, cz, secs)
                if (cx, cz) in self.block_entities:
                    root["block_entities"] = List[Compound](self.block_entities[(cx, cz)])
                by_region[(cx >> 5, cz >> 5)][(cx, cz)] = nbt_bytes(root)
                n_chunks += 1
                n_sections += len(secs)
        for (rx, rz), chunks in sorted(by_region.items()):
            (region_dir / f"r.{rx}.{rz}.mca").write_bytes(region_bytes(chunks))
        return {"chunks": n_chunks, "sections": n_sections, "regions": len(by_region), "palette": len(pal)}


def sign_tag(lines: list[str], color: str = "black", glowing: bool = False, wall: bool = True) -> Compound:
    """1.21.8 格式的告示牌方块实体（文本组件用 NBT 字符串，DFU 会升级）。"""
    msgs = (lines + ["", "", "", ""])[:4]
    side = lambda: Compound({  # noqa: E731
        "messages": List[String]([String(m) for m in msgs]),
        "color": String(color), "has_glowing_text": Byte(1 if glowing else 0),
    })
    return Compound({"id": String("minecraft:sign"), "front_text": side(), "back_text": side(),
                     "is_waxed": Byte(1)})


__all__ = ["Canvas", "sign_tag", "parse_state"]
