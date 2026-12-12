"""【复用自 E:/Projects/osm2mc/osm2mc/anvil.py（用户自己的项目），只改了文件头说明。】

区块 NBT 与 Anvil 区域文件（由第 0 步 spike 整理而来，格式已在 Paper 1.21.8 上实测）。

- section 打包：每个值的位数 = max(4, ⌈log₂ 调色板大小⌉)，值不跨 long，下标 = y·256 + z·16 + x；调色板只有 1 项时不写 data。
- 按 SPEC 不写 isLightOn、不写 Heightmaps，交给 Paper 预加载时重算。
- 写入器：时间戳固定为 0、按头部下标顺序排、zlib 级别固定，结果逐字节可复现。
"""
from __future__ import annotations

import gzip
import io
import math
import struct
import zlib
from functools import lru_cache
from pathlib import Path

import numpy as np
from nbtlib import Byte, Compound, File, Int, List, Long, LongArray, String

from . import DATA_VERSION, MIN_Y

MIN_SECTION = MIN_Y // 16
MAX_CHUNK_SECTORS = 255  # 超过要写外置 .mcc，Voxy 导入会跳过，所以直接报错


def parse_state(state: str) -> Compound:
    name, _, props = state.partition("[")
    tag = Compound({"Name": String(name)})
    if props:
        pairs = dict(p.split("=", 1) for p in props.rstrip("]").split(","))
        tag["Properties"] = Compound({k: String(v) for k, v in sorted(pairs.items())})
    return tag


def state_key(tag: Compound) -> str:
    if isinstance(tag, str):  # 26.x 的调色板：无属性（或全默认）的方块直接存字符串
        return str(tag)
    if "" in tag and "Name" not in tag:  # 26.x 混合列表里被包成 {"": "..."} 的字符串
        return str(tag[""])
    if "id" in tag and "Name" not in tag:  # 26.x：{id, properties}
        name, props = tag["id"], tag.get("properties")
    else:
        name, props = tag["Name"], tag.get("Properties")
    if not props:
        return str(name)
    return f"{name}[" + ",".join(f"{k}={props[k]}" for k in sorted(props)) + "]"


def bits_for(palette_len: int) -> int:
    return max(4, math.ceil(math.log2(palette_len)))


def pack(values: np.ndarray, bits: int) -> np.ndarray:
    per_long = 64 // bits
    n_longs = -(-len(values) // per_long)
    cells = np.zeros(n_longs * per_long, dtype=np.uint64)
    cells[: len(values)] = values
    shifts = np.arange(per_long, dtype=np.uint64) * np.uint64(bits)
    return np.bitwise_or.reduce(cells.reshape(n_longs, per_long) << shifts, axis=1).view(np.int64)


def unpack(longs, bits: int, count: int = 4096) -> np.ndarray:
    per_long = 64 // bits
    words = np.asarray(longs, dtype=np.int64).view(np.uint64)
    shifts = np.arange(per_long, dtype=np.uint64) * np.uint64(bits)
    vals = (words[:, None] >> shifts) & np.uint64((1 << bits) - 1)
    return vals.reshape(-1)[:count].astype(np.int64)


def section_nbt(sy: int, flat_ids: np.ndarray, palette: list[str], biome: str, skip_air: bool = True) -> Compound | None:
    """flat_ids：4096 个调色板下标（y, z, x 顺序）。skip_air 时下标 0 视为空气，全是空气就返回 None。"""
    used, local = np.unique(flat_ids, return_inverse=True)
    if skip_air and len(used) == 1 and used[0] == 0:
        return None
    block_states = Compound({"palette": List[Compound]([parse_state(palette[i]) for i in used])})
    if len(used) > 1:
        block_states["data"] = LongArray(pack(local.astype(np.uint64), bits_for(len(used))))
    return Compound({
        "Y": Byte(sy),
        "block_states": block_states,
        "biomes": Compound({"palette": List[String]([String(biome)])}),
    })


@lru_cache(maxsize=8)
def base_sections(bedrock: str, stone: str, biome: str, top_section: int) -> tuple[Compound, ...]:
    """y = -64 .. top_section*16-1 的地基：最底一层基岩，其余石头。各区块共用同一组 NBT。"""
    out = []
    for sy in range(MIN_SECTION, top_section):
        if sy == MIN_SECTION:
            ids = np.ones(4096, dtype=np.int64)
            ids[:256] = 0  # y=-64 那一层
            out.append(section_nbt(sy, ids, [bedrock, stone], biome, skip_air=False))
        else:
            out.append(section_nbt(sy, np.zeros(4096, dtype=np.int64), [stone], biome, skip_air=False))
    return tuple(out)


def chunk_nbt(cx: int, cz: int, sections: list[Compound]) -> Compound:
    return Compound({
        "DataVersion": Int(DATA_VERSION),
        "xPos": Int(cx), "zPos": Int(cz), "yPos": Int(MIN_SECTION),
        "Status": String("minecraft:full"),
        "LastUpdate": Long(0), "InhabitedTime": Long(0),
        "sections": List[Compound](sections),
        "block_entities": List[Compound]([]),
        "block_ticks": List[Compound]([]),
        "fluid_ticks": List[Compound]([]),
        "structures": Compound({"References": Compound(), "starts": Compound()}),
    })


def nbt_bytes(root: Compound) -> bytes:
    buf = io.BytesIO()
    File(root).write(buf)  # 根标签名为空串
    return buf.getvalue()


def region_bytes(chunks: dict[tuple[int, int], bytes]) -> bytes:
    """chunks：(cx, cz) → 未压缩 NBT。同一 region 内的区块。"""
    locations, body, sector = bytearray(4096), bytearray(), 2
    for cx, cz in sorted(chunks, key=lambda c: (c[1] & 31, c[0] & 31)):
        comp = zlib.compress(chunks[(cx, cz)], 6)
        blob = struct.pack(">IB", len(comp) + 1, 2) + comp  # 2 = zlib
        n = -(-len(blob) // 4096)
        if n > MAX_CHUNK_SECTORS:
            raise ValueError(f"区块 {cx},{cz} 压缩后 {len(blob)} 字节，超出 region 上限（需要 .mcc）")
        idx = (cx & 31) + (cz & 31) * 32
        locations[idx * 4 : idx * 4 + 4] = struct.pack(">I", (sector << 8) | n)
        body += blob + b"\0" * (n * 4096 - len(blob))
        sector += n
    return bytes(locations) + bytes(4096) + bytes(body)


def read_region(path: Path) -> dict[tuple[int, int], Compound]:
    data = Path(path).read_bytes()
    rx, rz = (int(v) for v in Path(path).stem.split(".")[1:3])
    out = {}
    for idx in range(1024):
        loc = struct.unpack(">I", data[idx * 4 : idx * 4 + 4])[0]
        if loc == 0:
            continue
        off = (loc >> 8) * 4096
        length, ctype = struct.unpack(">IB", data[off : off + 5])
        raw = data[off + 5 : off + 4 + length]
        raw = zlib.decompress(raw) if ctype == 2 else gzip.decompress(raw) if ctype == 1 else raw
        out[(rx * 32 + (idx & 31), rz * 32 + (idx >> 5))] = File.from_fileobj(io.BytesIO(raw))
    return out


def block_at(chunk: Compound, x: int, y: int, z: int) -> str:
    for sec in chunk["sections"]:
        if int(sec["Y"]) == y >> 4 and "block_states" in sec:
            bs = sec["block_states"]
            pal = bs["palette"]
            if "data" not in bs:
                return state_key(pal[0])
            i = ((y & 15) * 16 + (z & 15)) * 16 + (x & 15)
            return state_key(pal[int(unpack(bs["data"], bits_for(len(pal)))[i])])
    return "minecraft:air"
