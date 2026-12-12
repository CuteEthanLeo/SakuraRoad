"""全岛生成器的检查：NBT 编码、可复现、方块状态合法、坡度上限、festival.json 结构。

需要先跑过 `python -m mapgen.island.world`（用 out/map 下的 plan.pkl、festival.json 和 region 文件）。
"""
from __future__ import annotations

import io
import json
import pickle
import random
from pathlib import Path

import numpy as np
import pytest
from nbtlib import File

ROOT = Path(__file__).resolve().parents[1]
MAP = ROOT / "out" / "map"
BLOCKS = ROOT / "tools" / "server" / "datagen" / "generated" / "reports" / "blocks.json"
need_map = pytest.mark.skipif(not (MAP / "plan.pkl").is_file(), reason="还没生成全岛（python -m mapgen.island.world）")


def test_fastnbt_roundtrip():
    from mapgen import anvil as A
    from mapgen.island import fastnbt as F
    pal = ["minecraft:air", "minecraft:stone", "minecraft:spruce_leaves[persistent=true]", "minecraft:diorite_wall[east=low,up=true,west=low]"]
    ids = np.random.RandomState(1).randint(0, 4, 4096)
    raw = F.chunk_bytes(5, -7, list(F.base_sections(2, "minecraft:plains")) + [F.section_bytes(3, ids, pal, "minecraft:plains")])
    f = File.from_fileobj(io.BytesIO(raw))
    sec = [s for s in f["sections"] if int(s["Y"]) == 3][0]
    pp = [A.state_key(p) for p in sec["block_states"]["palette"]]
    vals = A.unpack(sec["block_states"]["data"], A.bits_for(len(pp)))
    assert all(pp[v] == pal[i] for v, i in zip(vals, ids))
    assert A.block_at(f, 80, -64, -112) == "minecraft:bedrock"


@need_map
def test_region_reproducible():
    from mapgen.island.region import build_region
    from mapgen.island.fastnbt import region_file
    import mapgen.island.region as R
    plan = pickle.load(open(MAP / "plan.pkl", "rb"))
    a = build_region(1, 1, plan, None)
    b = build_region(1, 1, plan, None)
    assert a["chunks"] == b["chunks"] and a["trees"] == b["trees"] and a["palette"] == b["palette"]


@need_map
def test_road_grades_and_kinds():
    plan = pickle.load(open(MAP / "plan.pkl", "rb"))
    for r in plan.roads:
        g = np.abs(np.diff(r.e))
        assert g.max() <= r.cls.grade + 1e-6, (r.name, float(g.max()))
        assert set(np.unique(r.kind)) <= {0, 1, 2}


@need_map
def test_block_states_valid():
    from mapgen.anvil import read_region, state_key
    blocks = json.loads(BLOCKS.read_text(encoding="utf-8"))
    regs = sorted((MAP / "SakuraRoad" / "region").glob("*.mca"))
    random.Random(7).shuffle(regs)
    seen = set()
    for p in regs[:6]:
        for ch in list(read_region(p).values())[::37]:
            for sec in ch["sections"]:
                for st in sec["block_states"]["palette"]:
                    seen.add(state_key(st))
    bad = []
    renamed = {"minecraft:chain": "minecraft:iron_chain"}   # 1.21.9 改名，DFU 会升级
    for s in sorted(seen):
        name, _, props = s.partition("[")
        name = renamed.get(name, name)
        info = blocks.get(name)
        if info is None:
            bad.append(s)
            continue
        if props:
            allowed = info.get("properties", {})
            for kv in props.rstrip("]").split(","):
                k, v = kv.split("=")
                if k not in allowed or v not in allowed[k]:
                    bad.append(s)
    assert not bad, bad


@need_map
def test_festival_schema():
    f = json.loads((MAP / "festival.json").read_text(encoding="utf-8"))
    for key in ("world", "hub", "locations", "speed_traps", "speed_zones", "danger_signs", "daruma", "races", "labels"):
        assert key in f
    for key in ("locations", "speed_traps", "speed_zones", "danger_signs", "daruma", "races"):
        ids = [x["id"] for x in f[key]]
        assert len(ids) == len(set(ids)), key
        assert all(i.replace("_", "").isalnum() and i == i.lower() for i in ids)
    for r in f["races"]:
        assert len(r["gates"]) >= 2 and r["laps"] >= 1
        assert all(isinstance(v, int) for g in r["gates"] for v in g["pos"])
    assert len(f["daruma"]) >= 20 and len(f["races"]) >= 15
