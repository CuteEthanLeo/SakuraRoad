#!/usr/bin/env python3
"""发布流水线：玩法数据包 → 烘焙全岛 → 写 Kuruma 赛道 → 打完整版 / 轻量版 mrpack 和服务端包。

  .venv/Scripts/python tools/release.py bake      # 需要先跑 python -m mapgen.island.world
  .venv/Scripts/python tools/release.py pack      # 打 dist/ 下的三个产物
  .venv/Scripts/python tools/release.py all

产物：
  dist/SakuraRoad-<版本>-full.mrpack     含烘焙好的存档「樱途 SAKURA ROAD」
  dist/SakuraRoad-<版本>-lite.mrpack     不含存档（已有存档的玩家更新模组/配置用）
  dist/SakuraRoad-<版本>-server.zip      联机服务端：存档 + 配置 + 本包车包 + 一键下载模组脚本（模组不转载）
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
PY = sys.executable
MAP = ROOT / "out" / "map"
REL = ROOT / "out" / "release"
WORLD_NAME = "樱途 SAKURA ROAD"
AREA = ("-4864", "-4096", "4864", "4608")   # 全岛外接矩形（含近海）
ZIP_TIME = (2026, 12, 11, 0, 0, 0)

GAMERULES = [
    "gamerule spawn_mobs false", "gamerule spawn_monsters false", "gamerule spawn_patrols false",
    "gamerule spawn_phantoms false", "gamerule spawn_wandering_traders false", "gamerule spawn_wardens false",
    "gamerule mob_griefing false", "gamerule fire_spread_radius_around_player 0", "gamerule tnt_explodes false",
    "gamerule keep_inventory true", "gamerule immediate_respawn true", "gamerule respawn_radius 0",
    "gamerule advance_time true", "gamerule advance_weather true", "gamerule spread_vines false",
    "time set 1000", "weather clear 6000",
]


def run(cmd: list[str]) -> None:
    print(">>", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=ROOT, check=True)


def bake(a) -> None:
    fest = MAP / "festival.json"
    if not fest.is_file():
        sys.exit("先跑 python -m mapgen.island.world")
    run([PY, "-m", "festival.build", "--festival", str(fest)])
    src = REL / "SakuraRoad-src"
    shutil.rmtree(src, ignore_errors=True)
    shutil.copytree(MAP / "SakuraRoad", src)
    shutil.copytree(ROOT / "pack" / "datapacks" / "sakura_festival", src / "datapacks" / "sakura_festival")
    cmds = REL / "bake_commands.txt"
    extra = (ROOT / "out" / "festival" / "bake_commands.txt").read_text(encoding="utf-8")
    cmds.write_text("\n".join(GAMERULES) + "\n" + extra, encoding="utf-8")
    out = REL / "SakuraRoad-baked"
    run([PY, "tools/bake.py", str(src), "--out", str(out), "--existing-only", "--commands", str(cmds), "--xmx", a.xmx,
         "--only", "fabric-api,kuruma,chunky,lithium,ferrite-core"])
    run([PY, "-m", "festival.races", str(fest), str(out)])
    # 存档名
    import gzip, io
    from nbtlib import File, String
    lvl = out / "level.dat"
    data = File.from_fileobj(io.BytesIO(gzip.decompress(lvl.read_bytes())))
    data["Data"]["LevelName"] = String(WORLD_NAME)
    buf = io.BytesIO()
    data.write(buf)
    lvl.write_bytes(gzip.compress(buf.getvalue(), mtime=0))
    for junk in ("session.lock", "level.dat_old"):
        (out / junk).unlink(missing_ok=True)
    print("烘焙完成：", out)


def _zip_tree(z: zipfile.ZipFile, src: Path, prefix: str) -> None:
    for f in sorted(p for p in src.rglob("*") if p.is_file()):
        info = zipfile.ZipInfo(prefix + str(f.relative_to(src)).replace("\\", "/"), ZIP_TIME)
        info.compress_type = zipfile.ZIP_STORED if f.suffix in (".mca", ".mcc", ".jar", ".zip", ".png") else zipfile.ZIP_DEFLATED
        with f.open("rb") as fh, z.open(info, "w", force_zip64=True) as out:
            shutil.copyfileobj(fh, out, 1 << 20)


def pack(a) -> None:
    from tools.pack import read_lock
    baked = REL / "SakuraRoad-baked"
    if not (baked / "level.dat").is_file():
        sys.exit("先跑 release.py bake")
    run([PY, "tools/pack.py", "mrpack", "--tag", "lite"])
    run([PY, "tools/pack.py", "mrpack", "--world", str(baked), "--world-name", WORLD_NAME, "--tag", "full"])
    server_pack(baked, read_lock())


def server_pack(baked: Path, lk: dict) -> None:
    p = lk["pack"]
    out = ROOT / "dist" / f"SakuraRoad-{p['version']}-server.zip"
    mods = [e for e in lk["files"] if e["kind"] == "mod" and e["side"] in ("both", "server")]
    jars = sorted((ROOT / "dist" / "carpacks").glob("*.jar"))
    launcher = ROOT / "tools" / "server" / "jars" / "fabric-server-mc.26.3-loader.0.20.1-launcher.1.1.2.jar"
    props = (ROOT / "pack" / "server" / "server.properties").read_text(encoding="utf-8")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9, allowZip64=True) as z:
        def put(name, data: bytes | str):
            info = zipfile.ZipInfo(name, ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data.encode("utf-8") if isinstance(data, str) else data)
        put("server.properties", props)
        put("eula.txt", "# 运行前请阅读 https://aka.ms/MinecraftEULA ，同意后把下面改成 true\neula=false\n")
        put("fabric-server-launcher.properties", "serverJarPath=server.jar\n")
        z.write(launcher, "fabric-server-launch.jar")
        for j in jars:
            z.write(j, f"mods/{j.name}")
        lines = [f"{e['filename']}\t{e['url']}\t{e['sha512']}" for e in mods]
        put("mods.tsv", "\n".join(lines) + "\n")
        for name in ("install-mods.ps1", "install-mods.sh", "start.bat", "start.sh", "README-服务端.txt"):
            text = (ROOT / "pack" / "server" / name).read_text(encoding="utf-8")
            if name.endswith((".bat", ".ps1", ".txt")):
                text = text.replace("\r\n", "\n").replace("\n", "\r\n")
            put(name, text)
        cfg = ROOT / "pack" / "server" / "config"
        if cfg.is_dir():
            _zip_tree(z, cfg, "config/")
        _zip_tree(z, baked, "world/")
    print(f"写入 {out.relative_to(ROOT)}：{out.stat().st_size / 1e6:.0f} MB，服务端模组 {len(mods)} 个（脚本下载）")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("step", choices=["bake", "pack", "all"])
    ap.add_argument("--xmx", default="8G")
    a = ap.parse_args()
    if a.step in ("bake", "all"):
        bake(a)
    if a.step in ("pack", "all"):
        pack(a)


if __name__ == "__main__":
    main()
