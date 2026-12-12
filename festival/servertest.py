"""在真服务端上测数据包：Fabric 26.3 + Kuruma + 车包 + Carpet（假人，只用于测试，不随包分发）。

  .venv/Scripts/python -m festival.servertest <脚本.txt> [--world <已烘焙世界>] [--datapack <目录>] [--race-dat <festival.json>] [--keep]

脚本每行一条服务端控制台命令；特殊行：
  #wait <秒>          等待（游戏照常 tick）
  #include <文件>      插入另一个文件的全部行（相对路径按项目根目录）
  #expect <正则>      上一条命令的回复里必须匹配
  #reject <正则>      上一条命令的回复里不能匹配
  # 其他             注释
结束时检查服务端日志里有没有数据包 / 函数 / Dialog / 进度相关的报错。
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import tools.bake as bake  # noqa: E402

RUN_DIR = ROOT / "tools" / "server" / "run-festival"
TEST_MODS = ROOT / "tools" / "server" / "test-mods"
DEFAULT_WORLD = ROOT / "out" / "stage0" / "SakuraRoad-Stage0-baked"
PORT = 25601
BAD = re.compile(r"(?i)(couldn't|could not|failed to|unknown|error|exception|invalid|expected|incorrect|not loaded|unexpected)")
LOG_BAD = re.compile(r"(?i)(sakura|dialog|advancement|function|predicate|datapack|data pack|context_float|registry|parse)")
LOG_IGNORE = re.compile(r"Perflib|performance counters", re.I)  # Windows 性能计数器的无关报错


def _version_key(p: Path) -> tuple:
    m = re.search(r"-(\d+(?:\.\d+)*)\.jar$", p.name)
    return tuple(int(x) for x in m.group(1).split(".")) if m else (0,)


def start(world: Path, datapacks: list[Path], race_festival: Path | None, xmx: str = "3G") -> bake.Console:
    bake.RUN, bake.PORT = RUN_DIR, PORT
    bake.prepare(world, ("both", "server"), {"fabric-api", "kuruma"})
    mods = RUN_DIR / "mods"
    # 车包只留最新一个版本（dist/carpacks 里可能同时有旧版本，同 mod id 会冲突）
    cars = sorted(mods.glob("sakura_cars-*.jar"), key=_version_key)
    for old in cars[:-1]:
        old.unlink()
    for jar in sorted(TEST_MODS.glob("*.jar")):
        shutil.copy2(jar, mods / jar.name)
    w = RUN_DIR / "world"
    for dp in datapacks:
        dst = w / "datapacks" / dp.name
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(dp, dst)
    if race_festival:
        from festival.races import write_race_dat
        write_race_dat(race_festival, w)
    props = (RUN_DIR / "server.properties").read_text(encoding="ascii").replace("max-players=1", "max-players=4")
    (RUN_DIR / "server.properties").write_text(props, encoding="ascii")
    cmd = [bake.JAVA, "-Xms1G", f"-Xmx{xmx}", "-Dfile.encoding=UTF-8", "-Dstdout.encoding=UTF-8", "-Dstderr.encoding=UTF-8",
           "-jar", "fabric-server-launch.jar", "--nogui"]
    log = RUN_DIR.parent / "run-festival.console.log"
    con = bake.Console(cmd, log)
    con.wait_for(r"Done \(\d", timeout=900, fail=r"Failed to start the minecraft server|Incompatible mods found|Mixin apply failed")
    return con


def expand(lines: list[str], base: Path) -> list[str]:
    out = []
    for raw in lines:
        if raw.strip().startswith("#include"):
            p = Path(raw.split(None, 1)[1].strip())
            p = p if p.is_absolute() else (ROOT / p)
            out += expand(p.read_text(encoding="utf-8").splitlines(), p.parent)
        else:
            out.append(raw)
    return out


def run_script(con: bake.Console, lines: list[str]) -> dict:
    rep = {"steps": [], "failures": []}
    last: list[str] = []
    n = 0
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#wait"):
            time.sleep(float(line.split()[1]))
            continue
        if line.startswith("#expect") or line.startswith("#reject"):
            kind, pat = line.split(None, 1)
            hit = any(re.search(pat, l) for l in last)
            ok = hit if kind == "#expect" else not hit
            rep["steps"].append({"check": line, "ok": ok})
            if not ok:
                rep["failures"].append({"check": line, "reply": last[-6:]})
            continue
        if line.startswith("#"):
            continue
        last = con.run_cmd(line, n)
        n += 1
        rep["steps"].append({"cmd": line[:200], "reply": last[-4:]})
        if any(BAD.search(l) for l in last):
            rep["failures"].append({"cmd": line[:200], "reply": last[-6:]})
    return rep


def stop(con: bake.Console) -> list[str]:
    try:
        con.send("stop")
        con.proc.wait(timeout=300)
    except Exception:
        con.proc.kill()
    return [l for l in con.history if re.search(r"/(ERROR|WARN)\]", l) and LOG_BAD.search(l) and not LOG_IGNORE.search(l)]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("script")
    ap.add_argument("--world", default=str(DEFAULT_WORLD))
    ap.add_argument("--datapack", action="append", default=[])
    ap.add_argument("--race-dat", help="用这个 festival.json 写 Kuruma 赛道")
    ap.add_argument("--report")
    a = ap.parse_args()
    con = start(Path(a.world), [Path(d) for d in a.datapack], Path(a.race_dat) if a.race_dat else None)
    try:
        boot_issues = [l for l in con.history if re.search(r"/(ERROR|WARN)\]", l) and LOG_BAD.search(l) and not LOG_IGNORE.search(l)]
        rep = run_script(con, expand(Path(a.script).read_text(encoding="utf-8").splitlines(), Path(a.script).parent))
    finally:
        log_issues = stop(con)
    rep["boot_issues"] = boot_issues
    rep["log_issues"] = log_issues
    out = json.dumps(rep, ensure_ascii=False, indent=1)
    if a.report:
        Path(a.report).write_text(out, encoding="utf-8")
    print(out[-12000:])
    print(f"失败 {len(rep['failures'])} 处，日志问题 {len(log_issues)} 条")
    sys.exit(1 if rep["failures"] or log_issues else 0)


if __name__ == "__main__":
    main()
