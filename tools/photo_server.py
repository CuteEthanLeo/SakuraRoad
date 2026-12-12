#!/usr/bin/env python3
"""验收用本地服务端：开一个烘焙好的世界（副本），客户端用 --server 直连，然后从控制台遥控取景。

  .venv/Scripts/python tools/photo_server.py <烘焙好的世界> [--port 25611]
  之后往 out/photo/cmd.txt 追加控制台命令（一行一条），本工具会依次发给服务端；
  输出写到 out/photo/server.log。写入 "stop" 关服。

世界会先拷到 tools/server/run-photo/world，原世界不改。离线模式，只监听 127.0.0.1。
"""
from __future__ import annotations

import argparse
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import tools.bake as B  # noqa: E402

PROPS = """\
server-ip=127.0.0.1
server-port={port}
online-mode=false
level-name=world
gamemode=adventure
difficulty=peaceful
spawn-protection=0
max-players=2
view-distance=16
simulation-distance=8
allow-flight=true
motd=sakura-road photo
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("world")
    ap.add_argument("--port", type=int, default=25611)
    ap.add_argument("--xmx", default="5G")
    a = ap.parse_args()
    B.RUN = ROOT / "tools" / "server" / "run-photo"
    B.prepare(Path(a.world).resolve(), ("both", "server"))
    (B.RUN / "server.properties").write_text(PROPS.format(port=a.port), encoding="ascii")
    out = ROOT / "out" / "photo"
    out.mkdir(parents=True, exist_ok=True)
    cmdf = out / "cmd.txt"
    cmdf.write_text("", encoding="utf-8")
    con = B.Console([B.JAVA, "-Xms1G", f"-Xmx{a.xmx}", "-Dfile.encoding=UTF-8", "-Dstdout.encoding=UTF-8",
                     "-jar", "fabric-server-launch.jar", "--nogui"], out / "server.log")
    con.wait_for(r"Done \(\d", timeout=1800)
    print("READY", flush=True)
    done = 0
    while con.proc.poll() is None:
        lines = cmdf.read_text(encoding="utf-8").splitlines()
        for line in lines[done:]:
            if line.strip():
                con.send(line.strip())
        done = len(lines)
        if lines and lines[-1].strip() == "stop":
            con.proc.wait(timeout=600)
            break
        time.sleep(0.5)
    print("STOPPED", flush=True)


if __name__ == "__main__":
    main()
