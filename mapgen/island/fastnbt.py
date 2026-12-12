"""快速区块序列化：直接拼 NBT 字节（1.21.8 区块格式，DataVersion 4440），比 nbtlib 快一个数量级。

格式与 mapgen/anvil.py 完全一致（那边已在 26.3 上实测通过），这里只是换成手写字节。
方块实体等少量复杂标签仍用 nbtlib 编码后拼进来。
"""
from __future__ import annotations

import io
import struct
import zlib
from functools import lru_cache

import numpy as np

from .. import DATA_VERSION, MIN_Y

MIN_SECTION = MIN_Y // 16
T_END, T_BYTE, T_INT, T_LONG, T_STRING, T_LIST, T_COMPOUND, T_LONGARRAY = 0, 1, 3, 4, 8, 9, 10, 12


def _s(text: str) -> bytes:
    b = text.encode("utf-8")
    return struct.pack(">H", len(b)) + b


def _named(t: int, name: str) -> bytes:
    return bytes([t]) + _s(name)


@lru_cache(maxsize=None)
def state_payload(state: str) -> bytes:
    """调色板里一个方块状态（Compound 载荷）。"""
    name, _, props = state.partition("[")
    out = _named(T_STRING, "Name") + _s(name)
    if props:
        pairs = sorted(p.split("=", 1) for p in props.rstrip("]").split(","))
        out += _named(T_COMPOUND, "Properties")
        for k, v in pairs:
            out += _named(T_STRING, k) + _s(v)
        out += b"\x00"
    return out + b"\x00"


def bits_for(n: int) -> int:
    return max(4, (n - 1).bit_length())


def pack(values: np.ndarray, bits: int) -> bytes:
    per_long = 64 // bits
    n_longs = -(-len(values) // per_long)
    cells = np.zeros(n_longs * per_long, dtype=np.uint64)
    cells[: len(values)] = values
    shifts = np.arange(per_long, dtype=np.uint64) * np.uint64(bits)
    longs = np.bitwise_or.reduce(cells.reshape(n_longs, per_long) << shifts, axis=1)
    return struct.pack(">i", n_longs) + longs.astype(">u8").tobytes()


@lru_cache(maxsize=None)
def _biome_payload(biome: str) -> bytes:
    return (_named(T_COMPOUND, "biomes") + _named(T_LIST, "palette") + bytes([T_STRING]) + struct.pack(">i", 1)
            + _s(biome) + b"\x00")


def section_bytes(sy: int, ids: np.ndarray, palette: list[str], biome: str) -> bytes | None:
    """ids：4096 个调色板下标（y, z, x 顺序），0 = 空气。全空气返回 None。"""
    used, local = np.unique(ids, return_inverse=True)
    if len(used) == 1 and used[0] == 0:
        return None
    out = bytearray(_named(T_BYTE, "Y") + struct.pack(">b", sy))
    out += _named(T_COMPOUND, "block_states") + _named(T_LIST, "palette") + bytes([T_COMPOUND]) + struct.pack(">i", len(used))
    for i in used:
        out += state_payload(palette[i])
    if len(used) > 1:
        out += _named(T_LONGARRAY, "data") + pack(local.astype(np.uint64), bits_for(len(used)))
    out += b"\x00"
    out += _biome_payload(biome)
    return bytes(out) + b"\x00"


@lru_cache(maxsize=64)
def base_sections(top_section: int, biome: str) -> tuple[bytes, ...]:
    """y = -64 … top_section*16-1：最底一层基岩，其余石头。"""
    out = []
    pal = ["minecraft:bedrock", "minecraft:stone"]
    for sy in range(MIN_SECTION, top_section):
        if sy == MIN_SECTION:
            ids = np.ones(4096, dtype=np.int64)
            ids[:256] = 0
            # 这里 0 指基岩，不是空气：单独拼
            out.append(_section_raw(sy, ids, pal, biome))
        else:
            out.append(_section_raw(sy, np.zeros(4096, dtype=np.int64), ["minecraft:stone"], biome))
    return tuple(out)


def _section_raw(sy, ids, palette, biome) -> bytes:
    used, local = np.unique(ids, return_inverse=True)
    out = bytearray(_named(T_BYTE, "Y") + struct.pack(">b", sy))
    out += _named(T_COMPOUND, "block_states") + _named(T_LIST, "palette") + bytes([T_COMPOUND]) + struct.pack(">i", len(used))
    for i in used:
        out += state_payload(palette[i])
    if len(used) > 1:
        out += _named(T_LONGARRAY, "data") + pack(local.astype(np.uint64), bits_for(len(used)))
    out += b"\x00" + _biome_payload(biome)
    return bytes(out) + b"\x00"


def chunk_bytes(cx: int, cz: int, sections: list[bytes], block_entities: list | None = None) -> bytes:
    """完整区块根标签（未压缩）。block_entities：nbtlib Compound 列表。"""
    out = bytearray(bytes([T_COMPOUND]) + _s(""))
    out += _named(T_INT, "DataVersion") + struct.pack(">i", DATA_VERSION)
    out += _named(T_INT, "xPos") + struct.pack(">i", cx)
    out += _named(T_INT, "zPos") + struct.pack(">i", cz)
    out += _named(T_INT, "yPos") + struct.pack(">i", MIN_SECTION)
    out += _named(T_STRING, "Status") + _s("minecraft:full")
    out += _named(T_LONG, "LastUpdate") + struct.pack(">q", 0)
    out += _named(T_LONG, "InhabitedTime") + struct.pack(">q", 0)
    out += _named(T_LIST, "sections") + bytes([T_COMPOUND]) + struct.pack(">i", len(sections))
    for s in sections:
        out += s
    be = block_entities or []
    out += _named(T_LIST, "block_entities") + bytes([T_COMPOUND]) + struct.pack(">i", len(be))
    for tag in be:
        buf = io.BytesIO()
        tag.write(buf, byteorder="big")
        out += buf.getvalue()
    out += _named(T_LIST, "block_ticks") + bytes([T_END]) + struct.pack(">i", 0)
    out += _named(T_LIST, "fluid_ticks") + bytes([T_END]) + struct.pack(">i", 0)
    out += _named(T_COMPOUND, "structures") + _named(T_COMPOUND, "References") + b"\x00" + _named(T_COMPOUND, "starts") + b"\x00" + b"\x00"
    out += b"\x00"
    return bytes(out)


def region_file(chunks: dict[tuple[int, int], bytes], level: int = 6) -> bytes:
    locations, body, sector = bytearray(4096), bytearray(), 2
    for cx, cz in sorted(chunks, key=lambda c: (c[1] & 31, c[0] & 31)):
        comp = zlib.compress(chunks[(cx, cz)], level)
        blob = struct.pack(">IB", len(comp) + 1, 2) + comp
        n = -(-len(blob) // 4096)
        if n > 255:
            raise ValueError(f"区块 {cx},{cz} 太大（{len(blob)} 字节）")
        idx = (cx & 31) + (cz & 31) * 32
        locations[idx * 4: idx * 4 + 4] = struct.pack(">I", (sector << 8) | n)
        body += blob + b"\0" * (n * 4096 - len(blob))
        sector += n
    return bytes(locations) + bytes(4096) + bytes(body)
