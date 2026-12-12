"""命令行入口。

  python -m osm2mc build   cities/nyc/sample-esb.yaml [--workers 4] [--check-repro]   一条命令重建世界文件夹
  python -m osm2mc preload cities/nyc/sample-esb.yaml [--proxy 127.0.0.1:7897]         Paper 预加载，烘焙光照
  python -m osm2mc install cities/nyc/sample-esb.yaml [--force]                        拷进客户端 saves/
"""
from __future__ import annotations

import argparse
import gzip
import importlib.util
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path

from .config import ROOT, load_city, load_paths


def _preload_module():
    spec = importlib.util.spec_from_file_location("osm2mc_preload", ROOT / "tools" / "paper" / "preload.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def cmd_build(args) -> None:
    from .build import build
    stats = build(args.config, workers=args.workers)
    if args.check_repro:
        with tempfile.TemporaryDirectory() as tmp:
            again = build(args.config, workers=args.workers, out_root=Path(tmp), log=lambda *_: None)
        same = again["world_sha256"] == stats["world_sha256"]
        print(f"可复现检查：两次构建 {len(stats['world_sha256'])} 个文件 sha256 {'全部相同' if same else '不同！'}")
        if not same:
            diff = [k for k in stats["world_sha256"] if again["world_sha256"].get(k) != stats["world_sha256"][k]]
            sys.exit(f"不一致的文件：{diff}")


def cmd_preload(args) -> None:
    city = load_city(args.config)
    stats = json.loads((ROOT / "out" / city["name"] / "stats.json").read_text(encoding="utf-8"))
    x0, z0, x1, z1 = stats["rect"]
    margin = int(city.get("preload_margin_m", 0))
    world = ROOT / "out" / city["name"] / city["level_name"]
    preload = _preload_module()
    ns = argparse.Namespace(
        world=str(world), out=str(world.with_name(world.name + "-preloaded")),
        center=((x0 + x1) // 2, (z0 + z1) // 2),
        radius=(x1 - x0) // 2 + 16 + margin, radius_z=(z1 - z0) // 2 + 16 + margin,
        probes=None, xmx=args.xmx, java=preload.DEFAULT_JAVA, proxy=args.proxy,
        start_timeout=1800, chunky_timeout=4 * 3600)
    report = preload.run(ns)
    print(json.dumps({k: v for k, v in report.items() if k != "cmd"}, ensure_ascii=False, indent=2))


def cmd_install(args) -> None:
    from nbtlib import File
    city = load_city(args.config)
    src = ROOT / "out" / city["name"] / (city["level_name"] + "-preloaded")
    if not (src / "level.dat").is_file():
        sys.exit(f"没有预加载后的世界 {src}，先跑 preload")
    dst = Path(load_paths()["client_saves"]) / city["level_name"]
    if dst.exists():
        with gzip.open(dst / "level.dat") as fh:
            name = str(File.from_fileobj(io.BytesIO(fh.read()))["Data"]["LevelName"])
        ours = name == city["level_name"] and (dst / "datapacks" / "osm2mc_height").is_dir()
        if not (args.force and ours):
            sys.exit(f"{dst} 已存在（{'是本项目生成的世界，加 --force 覆盖' if ours else '不是本项目生成的世界，不会覆盖'}）")
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    print(f"已拷到 {dst}")


def main() -> None:
    ap = argparse.ArgumentParser(prog="osm2mc", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="一条命令重建世界文件夹")
    b.add_argument("config")
    b.add_argument("--workers", type=int, default=4, help="并行进程数（本机 16 GB 内存，默认 4）")
    b.add_argument("--check-repro", action="store_true", help="再构建一次到临时目录，逐文件比对 sha256")
    p = sub.add_parser("preload", help="Paper 1.21.8 + Chunky 预加载（bbox 外再扩 preload_margin_m 的平地）")
    p.add_argument("config")
    p.add_argument("--proxy", help="Paper 首次启动下载 Mojang 原版服务端时用，如 127.0.0.1:7897")
    p.add_argument("--xmx", default="6G")
    i = sub.add_parser("install", help="把预加载后的世界拷进客户端 saves/")
    i.add_argument("config")
    i.add_argument("--force", action="store_true", help="覆盖本项目先前装过的同名世界")
    args = ap.parse_args()
    {"build": cmd_build, "preload": cmd_preload, "install": cmd_install}[args.cmd](args)


if __name__ == "__main__":
    main()
