#!/usr/bin/env python3
"""烘焙：用 Fabric 26.3 服务端把生成器写的 1.21.8 世界升级成 26.3 原生存档，并把光照烘焙进去。

  .venv/Scripts/python tools/bake.py <世界目录> --out <输出目录> --area X0 Z0 X1 Z1
        [--labels labels.json] [--commands cmds.txt] [--xmx 6G]

流程（思路来自 E:/Projects/osm2mc/tools/paper/preload.py）：
1. 准备 tools/server/run：Fabric 服务端启动器 + 原版 26.3 server.jar + 锁文件里装在服务端的模组 + Chunky；
2. 把世界拷进 run/world，`--forceUpgrade` 启动：DFU 把所有区块从 DataVersion 4440 升到 26.3；
3. Chunky 按矩形加载全部区块（force-load-existing-chunks），让光照引擎算光并存盘；
4. 用 26.3 的命令设 gamerule、摆 text_display 标签、跑额外命令；save-all → stop；
5. 拷到 --out，并检查：区块 DataVersion、光照是否存在。
"""
from __future__ import annotations

import argparse
import json
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
SERVER = ROOT / "tools" / "server"
RUN = SERVER / "run"
JARS = SERVER / "jars"
LAUNCHER = "fabric-server-mc.26.3-loader.0.20.1-launcher.1.1.2.jar"
VANILLA = "minecraft-server-26.3.jar"   # sha1 33680f5f2ac32864d6d7cf5e56a705fdb3e05f4c（Mojang 官方，见 versions.md）
JAVA = r"C:\Program Files\Java\jdk-25.0.3\bin\java.exe"
PORT = 25598

PROPS = """\
server-ip=127.0.0.1
server-port={port}
online-mode=false
level-name=world
gamemode=creative
difficulty=peaceful
spawn-protection=0
max-players=1
view-distance=4
simulation-distance=4
motd=sakura-road bake
sync-chunk-writes=true
"""

GAMERULES_TEST = [  # 26.3 的 gamerule 名（见 tools/server/datagen/generated/reports/commands.json）
    "gamerule spawn_mobs false", "gamerule spawn_monsters false", "gamerule spawn_patrols false",
    "gamerule spawn_phantoms false", "gamerule spawn_wandering_traders false", "gamerule mob_griefing false",
    "gamerule advance_time false", "gamerule advance_weather false", "time set noon", "weather clear",
]


class Console:
    def __init__(self, cmd: list[str], log: Path):
        self.log = log.open("w", encoding="utf-8")
        self.q: queue.Queue[str | None] = queue.Queue()
        self.history: list[str] = []
        self.proc = subprocess.Popen(cmd, cwd=RUN, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     text=True, encoding="utf-8", errors="replace", bufsize=1)
        threading.Thread(target=self._pump, daemon=True).start()

    def _pump(self) -> None:
        for line in self.proc.stdout:
            line = line.rstrip("\r\n")
            self.log.write(line + "\n")
            self.log.flush()
            self.history.append(line)
            self.q.put(line)
        self.q.put(None)

    def send(self, cmd: str) -> None:
        self.log.write(f">>> {cmd}\n")
        self.proc.stdin.write(cmd + "\n")
        self.proc.stdin.flush()

    def wait_for(self, pattern: str, timeout: float, fail: str | None = None) -> list[str]:
        seen, deadline = [], time.monotonic() + timeout
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                raise TimeoutError(f"等 {pattern!r} 超时；最后几行：\n" + "\n".join(self.history[-30:]))
            try:
                line = self.q.get(timeout=min(left, 5))
            except queue.Empty:
                continue
            if line is None:
                raise RuntimeError("服务端提前退出；最后几行：\n" + "\n".join(self.history[-40:]))
            seen.append(line)
            if fail and re.search(fail, line):
                raise RuntimeError(f"失败标志 {fail!r}：{line}")
            if re.search(pattern, line):
                return seen

    def run_cmd(self, cmd: str, n: int) -> list[str]:
        """发一条命令，再发一个 say 标记，收集两者之间的输出。"""
        self.send(cmd)
        marker = f"bake-marker-{n}"
        self.send(f"say {marker}")
        got = self.wait_for(re.escape(marker), timeout=120)
        return [re.sub(r"^\[[^\]]*\] \[[^\]]*\]:\s*", "", l) for l in got if marker not in l]


def prepare(world: Path, mods_sides: tuple[str, ...], only: set[str] | None = None) -> None:
    from tools.pack import fetch_one, read_lock
    RUN.mkdir(parents=True, exist_ok=True)
    shutil.copy2(JARS / LAUNCHER, RUN / "fabric-server-launch.jar")
    shutil.copy2(JARS / VANILLA, RUN / "server.jar")
    (RUN / "fabric-server-launcher.properties").write_text("serverJarPath=server.jar\n", encoding="ascii")
    (RUN / "eula.txt").write_text("eula=true\n", encoding="ascii")  # 本地烘焙用服务端，用户已在 osm2mc 项目同意过 Minecraft EULA
    (RUN / "server.properties").write_text(PROPS.format(port=PORT), encoding="ascii")
    mods = RUN / "mods"
    shutil.rmtree(mods, ignore_errors=True)
    mods.mkdir()
    for e in read_lock()["files"]:
        if e["kind"] == "mod" and e["side"] in mods_sides and (not only or e["slug"] in only):
            shutil.copy2(fetch_one(e), mods / e["filename"])
    for jar in sorted((ROOT / "dist" / "carpacks").glob("*.jar")):
        shutil.copy2(jar, mods / jar.name)
    cfg = RUN / "config"
    cfg.mkdir(exist_ok=True)
    (cfg / "chunky" ).mkdir(exist_ok=True)
    (cfg / "chunky" / "config.json").write_text(json.dumps({
        "version": 2, "language": "en", "continueOnRestart": False, "forceLoadExistingChunks": True,
        "silent": False, "updateInterval": 5}, indent=2), encoding="ascii")
    for old in ("world",):
        shutil.rmtree(RUN / old, ignore_errors=True)
    shutil.copytree(world, RUN / "world")
    (RUN / "world" / "session.lock").unlink(missing_ok=True)


def snbt_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def label_cmd(lb: dict) -> str:
    x, y, z = lb["pos"]
    s = float(lb.get("scale", 1.5))
    bg = lb.get("background", 0xCC1B2A41)
    bg = bg - (1 << 32) if bg >= 1 << 31 else bg
    return (f"summon minecraft:text_display {x + 0.5} {y} {z + 0.5} "
            f"{{text:{{text:{snbt_str(lb['text'])},color:\"white\"}},billboard:\"center\",background:{bg},"
            f"line_width:400,shadow:1b,view_range:4f,"
            f"transformation:{{left_rotation:[0f,0f,0f,1f],right_rotation:[0f,0f,0f,1f],translation:[0f,0f,0f],scale:[{s}f,{s}f,{s}f]}},"
            f"Tags:[\"sakura_label\"]}}")


def areas(a: argparse.Namespace, world: Path) -> list[tuple[int, int, int, int]]:
    """--area 给一个矩形；--existing-only 时按已有 region 文件逐行合并成若干矩形（不去生成远海的空区块）。"""
    if not a.existing_only:
        return [tuple(a.area)]
    rdir = world / "region" if (world / "region").is_dir() else world / "dimensions" / "minecraft" / "overworld" / "region"
    rows: dict[int, list[int]] = {}
    for f in rdir.glob("r.*.mca"):
        rx, rz = (int(v) for v in f.stem.split(".")[1:3])
        rows.setdefault(rz, []).append(rx)
    out = []
    for rz in sorted(rows):
        xs = sorted(rows[rz])
        start = prev = xs[0]
        for x in xs[1:] + [None]:
            if x is not None and x == prev + 1:
                prev = x
                continue
            out.append((start * 512, rz * 512, (prev + 1) * 512 - 1, rz * 512 + 511))
            if x is not None:
                start = prev = x
    return out


def run(a: argparse.Namespace) -> dict:
    global RUN, PORT
    RUN, PORT = (ROOT / a.run_dir).resolve(), a.port
    world, out = Path(a.world).resolve(), Path(a.out).resolve()
    if not (world / "level.dat").is_file():
        sys.exit(f"{world} 不是世界目录")
    if out.exists():
        if (ROOT / "out") not in out.parents:
            sys.exit(f"拒绝覆盖 out/ 之外的目录：{out}")
        shutil.rmtree(out)
    prepare(world, tuple(a.sides.split(",")), set(a.only.split(",")) if a.only else None)
    cmd = [JAVA, "-Xms1G", f"-Xmx{a.xmx}", "-Dfile.encoding=UTF-8", "-Dstdout.encoding=UTF-8", "-Dstderr.encoding=UTF-8",
           "-jar", "fabric-server-launch.jar", "--nogui", "--forceUpgrade"]
    log = out.with_name(out.name + ".bake.log")
    log.parent.mkdir(parents=True, exist_ok=True)
    rep: dict = {"world": str(world), "out": str(out), "replies": []}
    t0 = time.monotonic()
    con = Console(cmd, log)
    try:
        con.wait_for(r"Done \(\d", timeout=a.start_timeout, fail=r"Failed to start the minecraft server|Incompatible mods found|Mixin apply failed")
        rep["startup_s"] = round(time.monotonic() - t0, 1)
        t1 = time.monotonic()
        for k, (x0, z0, x1, z1) in enumerate(areas(a, world)):
            cx, cz = (x0 + x1) // 2, (z0 + z1) // 2
            rx, rz = (x1 - x0) // 2, (z1 - z0) // 2
            for c in ("chunky world minecraft:overworld", "chunky shape rectangle", f"chunky center {cx} {cz}",
                      f"chunky radius {rx} {rz}", "chunky start"):
                con.send(c)
            con.wait_for(r"Task finished for", timeout=a.chunky_timeout, fail=r"Task (stopped|cancelled) for")
            print(f"  Chunky 第 {k + 1} 块 {x0},{z0}..{x1},{z1} 完成（{time.monotonic() - t1:.0f}s）", flush=True)
        rep["chunky_s"] = round(time.monotonic() - t1, 1)
        cmds = list(GAMERULES_TEST) if a.test_rules else []
        if a.labels:
            for lb in json.loads(Path(a.labels).read_text(encoding="utf-8")):
                x, _, z = lb["pos"]
                cmds += [f"forceload add {x} {z}", label_cmd(lb)]
            cmds.append("forceload remove all")
        if a.commands:
            cmds += [l.strip() for l in Path(a.commands).read_text(encoding="utf-8").splitlines() if l.strip() and not l.startswith("#")]
        for n, c in enumerate(cmds):
            reply = con.run_cmd(c, n)
            rep["replies"].append({"cmd": c[:160], "reply": reply[-3:]})
        con.send("save-all flush")
        con.wait_for(r"Saved the game|saved the game", timeout=900)
        con.send("stop")
        con.proc.wait(timeout=900)
    except BaseException:
        if con.proc.poll() is None:
            con.proc.kill()
        raise
    rep["total_s"] = round(time.monotonic() - t0, 1)
    rep["errors"] = [l for l in con.history if re.search(r"/(ERROR|FATAL)\]", l)][:40]
    rep["warns"] = [l for l in con.history if re.search(r"/WARN\]", l)][:40]
    shutil.copytree(RUN / "world", out)
    (out / "session.lock").unlink(missing_ok=True)
    out.with_name(out.name + ".bake.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    return rep


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("world")
    ap.add_argument("--out", required=True)
    ap.add_argument("--area", nargs=4, type=int, metavar=("X0", "Z0", "X1", "Z1"))
    ap.add_argument("--existing-only", action="store_true", help="只烘焙已有 region 文件覆盖的范围（按行合并成矩形）")
    ap.add_argument("--labels")
    ap.add_argument("--commands")
    ap.add_argument("--test-rules", action="store_true", help="测试图用的 gamerule（固定正午、关怪）")
    ap.add_argument("--sides", default="both,server,bake", help="装进服务端的模组（按锁文件 side）")
    ap.add_argument("--only", help="只装这些 slug（逗号分隔），如 fabric-api,kuruma,chunky")
    ap.add_argument("--xmx", default="6G")
    ap.add_argument("--run-dir", default="tools/server/run", help="服务端工作目录（并行跑多个烘焙时各用各的）")
    ap.add_argument("--port", type=int, default=25598)
    ap.add_argument("--start-timeout", type=float, default=3600)
    ap.add_argument("--chunky-timeout", type=float, default=6 * 3600)
    rep = run(ap.parse_args())
    print(json.dumps({k: v for k, v in rep.items() if k != "replies"}, ensure_ascii=False, indent=1))
    bad = [r for r in rep["replies"] if any(re.search(r"(?i)unknown|incorrect|error|expected|invalid|not loaded", x) for x in r["reply"])]
    if bad:
        print("命令有报错：")
        for r in bad:
            print(" ", r["cmd"], "→", r["reply"])


if __name__ == "__main__":
    main()
