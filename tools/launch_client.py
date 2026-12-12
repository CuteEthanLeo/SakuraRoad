#!/usr/bin/env python3
"""离线启动一个 PCL 版本目录里的客户端，做冒烟测试（不登录、不联网验证）。

  .venv/Scripts/python tools/launch_client.py <版本名> [--world 存档文件夹名] [--xmx 6G]

按版本 json 拼命令行：规则只按 Windows x64 求值；类路径 = libraries 下各库 + 版本 jar；
--quickPlaySingleplayer 直接进存档。游戏目录 = 版本目录（PCL 版本隔离）。日志看 <版本目录>/logs/latest.log。
"""
from __future__ import annotations

import argparse
import json
import subprocess
import uuid
from pathlib import Path

MC = Path(r"D:\PCL\.minecraft")
JAVA = r"C:\Program Files\Java\jdk-25.0.3\bin\javaw.exe"


def allowed(rules: list[dict] | None, features: dict) -> bool:
    if not rules:
        return True
    ok = False
    for r in rules:
        match = True
        os_ = r.get("os", {})
        if os_.get("name") and os_["name"] != "windows":
            match = False
        if os_.get("arch") and os_["arch"] != "x86_64":
            match = False
        for k, v in r.get("features", {}).items():
            if features.get(k, False) != v:
                match = False
        if match:
            ok = r["action"] == "allow"
    return ok


def lib_path(lib: dict) -> Path | None:
    art = lib.get("downloads", {}).get("artifact")
    if art and art.get("path"):
        return MC / "libraries" / art["path"]
    parts = lib["name"].split(":")
    if len(parts) < 3:
        return None
    g, a, v = parts[:3]
    cls = f"-{parts[3]}" if len(parts) > 3 else ""
    return MC / "libraries" / Path(*g.split(".")) / a / v / f"{a}-{v}{cls}.jar"


def flatten(args: list, features: dict) -> list[str]:
    out: list[str] = []
    for a in args:
        if isinstance(a, str):
            out.append(a)
        elif allowed(a.get("rules"), features):
            v = a["value"]
            out += [v] if isinstance(v, str) else v
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("version")
    ap.add_argument("--world")
    ap.add_argument("--server", help="直接连服务器，如 127.0.0.1:25611")
    ap.add_argument("--xmx", default="6G")
    ap.add_argument("--name", default="SakuraTester")
    a = ap.parse_args()
    vdir = MC / "versions" / a.version
    d = json.loads((vdir / f"{a.version}.json").read_text(encoding="utf-8"))
    features = {"is_quick_play_singleplayer": bool(a.world), "is_quick_play_multiplayer": bool(a.server),
                "has_custom_resolution": True}
    cp, seen = [], set()
    for lib in d["libraries"]:
        if not allowed(lib.get("rules"), features):
            continue
        p = lib_path(lib)
        if p and p.is_file() and p not in seen:
            seen.add(p)
            cp.append(str(p))
    cp.append(str(vdir / f"{a.version}.jar"))
    natives = vdir / f"{a.version}-natives"
    natives.mkdir(exist_ok=True)
    offline_uuid = uuid.uuid3(uuid.NAMESPACE_OID, "OfflinePlayer:" + a.name).hex
    subst = {
        "${natives_directory}": str(natives), "${launcher_name}": "sakura-road-test", "${launcher_version}": "0.1",
        "${classpath}": ";".join(cp), "${auth_player_name}": a.name, "${version_name}": a.version,
        "${game_directory}": str(vdir), "${assets_root}": str(MC / "assets"), "${assets_index_name}": d["assetIndex"]["id"],
        "${auth_uuid}": offline_uuid, "${auth_access_token}": "0", "${clientid}": "0", "${auth_xuid}": "0",
        "${version_type}": "SakuraRoad-test", "${resolution_width}": "1600", "${resolution_height}": "900",
        "${quickPlaySingleplayer}": a.world or "", "${quickPlayMultiplayer}": a.server or "", "${quickPlayPath}": "",
    }

    def sub(s: str) -> str:
        for k, v in subst.items():
            s = s.replace(k, v)
        return s

    jvm = [sub(x) for x in flatten(d["arguments"]["jvm"], features)]
    jvm = [x for x in jvm if not x.startswith("-DFabricMcEmu")]
    game = [sub(x) for x in flatten(d["arguments"]["game"], features)]
    game = [x for x in game if x != "--quickPlayPath" and x != ""]
    cmd = [JAVA, f"-Xmx{a.xmx}", "-Xms2G", "-XX:+UseZGC", *jvm, d["mainClass"], *game]
    log = vdir / "logs"
    log.mkdir(exist_ok=True)
    p = subprocess.Popen(cmd, cwd=vdir, stdout=(log / "sakura-launch.out").open("w", encoding="utf-8"), stderr=subprocess.STDOUT)
    print(json.dumps({"pid": p.pid, "classpath_entries": len(cp), "log": str(log / "latest.log")}))


if __name__ == "__main__":
    main()
