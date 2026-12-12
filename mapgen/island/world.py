"""全岛世界生成入口。

  .venv/Scripts/python -m mapgen.island.world [--out out/map] [--workers 12] [--regions rx,rz ...]

步骤：道路网 → 布点（建筑、玩法点）→ 各 region 并行体素化 → level.dat、festival.json、统计。
输出 1.21.8 格式（DataVersion 4440）的世界，再交给 tools/bake.py 升级到 26.3 并烘焙光照。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pickle
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from . import layout as L
from .canvas import N
from .network import build_network, summary
from .plan import Plan
from .region import build_region
from .sites import CityEdge, build_sites
from .terrain import TERRAIN

ROOT = Path(__file__).resolve().parents[2]
LEVEL_NAME = "樱途 SAKURA ROAD"
OCEAN_LAYERS = [("minecraft:bedrock", 1), ("minecraft:stone", 100), ("minecraft:sand", 3), ("minecraft:water", 23)]


def make_plan(log=print) -> tuple[Plan, dict, list]:
    t = time.monotonic()
    net = build_network()
    log(f"[1/4] 道路网 {len(net.roads)} 条，{sum(r.n for r in net.roads) / 1000:.1f} km（{time.monotonic() - t:.1f}s）")
    plan = Plan(roads=net.roads, junctions=net.junctions)
    fest = build_sites(net, plan)
    plan.junctions = net.junctions
    plan.builders.insert(0, CityEdge())
    plan.finalize()
    log(f"[2/4] 布点：场地 {len(plan.pads)}，构筑物 {len(plan.builders)}，路灯 {len(plan.lights)}，桥墩 {len(plan.piers)}；"
        f"赛事 {len(fest['races'])}，测速 {len(fest['speed_traps'])}，达摩 {len(fest['daruma'])}")
    return plan, fest, summary(net)


_PLAN = None


def _init(plan_path: str) -> None:
    global _PLAN
    with open(plan_path, "rb") as fh:
        _PLAN = pickle.load(fh)


def _work(args):
    rx, rz, out_dir = args
    return build_region(rx, rz, _PLAN, Path(out_dir))


def generate(out: Path, workers: int, only: list[tuple[int, int]] | None = None, log=print) -> dict:
    from ..level import level_dat
    t0 = time.monotonic()
    plan, fest, roads = make_plan(log)
    world = out / "SakuraRoad"
    if only is None and world.exists():
        if (ROOT / "out") not in world.resolve().parents:
            sys.exit(f"拒绝删除 out/ 之外的目录：{world}")
        shutil.rmtree(world)
    region_dir = world / "region"
    region_dir.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    plan_path = out / "plan.pkl"
    with open(plan_path, "wb") as fh:
        pickle.dump(plan, fh)
    regions = only or [(rx, rz) for rz in range(-10, 10) for rx in range(-10, 10)]
    t1 = time.monotonic()
    reps = []
    with ProcessPoolExecutor(max_workers=workers, initializer=_init, initargs=(str(plan_path),)) as pool:
        for k, rep in enumerate(pool.map(_work, [(rx, rz, str(region_dir)) for rx, rz in regions])):
            reps.append(rep)
            if (k + 1) % 25 == 0:
                log(f"  region {k + 1}/{len(regions)}  {time.monotonic() - t1:.0f}s")
    log(f"[3/4] 体素化 {len(regions)} 个 region，写出 {sum(1 for r in reps if r['chunks'])} 个（{time.monotonic() - t1:.0f}s）")
    sp = fest["world"]["spawn"]
    (world / "level.dat").write_bytes(level_dat(LEVEL_NAME, L.SEED, (sp[0], sp[1], sp[2]), game_type=2, day_time=1000,
                                                biome="minecraft:ocean", layers=OCEAN_LAYERS, spawn_angle=float(sp[3])))
    (out / "festival.json").write_text(json.dumps(fest, ensure_ascii=False, indent=1), encoding="utf-8")
    size = sum(p.stat().st_size for p in region_dir.glob("*.mca"))
    stats = {"regions": len([r for r in reps if r["chunks"]]), "chunks": sum(r["chunks"] for r in reps),
             "trees": sum(r["trees"] for r in reps), "city_chunks": sum(r["city_chunks"] for r in reps),
             "bytes": size, "seconds": round(time.monotonic() - t0, 1), "roads": roads,
             "festival": {k: len(v) for k, v in fest.items() if isinstance(v, list)}}
    (out / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"[4/4] 完成：{stats['chunks']} 区块，{size / 1e6:.0f} MB，总耗时 {stats['seconds']}s")
    return stats


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(ROOT / "out" / "map"))
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--regions", help="只生成这些 region，如 1,1;-5,-2")
    ap.add_argument("--plan-only", action="store_true", help="只重算规划（plan.pkl、festival.json），不动区块")
    a = ap.parse_args()
    only = [tuple(int(v) for v in s.split(",")) for s in a.regions.split(";")] if a.regions else None
    if a.plan_only:
        plan, fest, _ = make_plan()
        out = Path(a.out)
        with open(out / "plan.pkl", "wb") as fh:
            pickle.dump(plan, fh)
        (out / "festival.json").write_text(json.dumps(fest, ensure_ascii=False, indent=1), encoding="utf-8")
        return
    generate(Path(a.out), a.workers, only)


if __name__ == "__main__":
    main()
