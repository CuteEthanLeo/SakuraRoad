#!/usr/bin/env python3
"""把 festival.json 的环形赛写成 Kuruma 2.2.0 的赛道数据（race.dat），供 K 键比赛大厅 / 计时赛使用。

  .venv/Scripts/python -m festival.races out/map/festival.json <世界目录>   （服务端必须已停止）

Kuruma 2.2.0 的存档结构（javap 查证，见 docs/festival.md）：
  dimensions/minecraft/overworld/data/kurumamod/race.dat  = gzip NBT
  {DataVersion:int, data:{Courses:[{Name:str, Laps:int, Lines:[Line...]}], Best:[...]}}
  Line = {AX,AZ,BX,BZ,YMin,YMax,FX,FZ: double}；Lines[0] 是起终点线，其余是按顺序的检查点（最多 32 个）。
  一圈 = 越过起终点线 → 依次过全部检查点 → 再越过起终点线；只能沿 (FX,FZ) 方向通过才算。
所以 Kuruma 赛道天生是「绕圈」的：只写 type=circuit 的赛事；冲刺类赛事由数据包自己计时。
"""
from __future__ import annotations

import gzip
import io
import math
import sys
from pathlib import Path

from nbtlib import Compound, Double, File, Int, List, String

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from festival.model import Gate, load_festival  # noqa: E402

DATA_VERSION = 5023
MAX_CHECKPOINTS = 32
LINE_HEIGHT = 6.0
REL = Path("dimensions") / "minecraft" / "overworld" / "data" / "kurumamod" / "race.dat"


def course_line(g: Gate) -> Compound:
    """复刻 CourseLine.from(x, y, z, yaw, width, height)：线中心在路中心，A/B 为两端，Y 范围 [y-2, y+height]。"""
    x, y, z = g.pos[0] + 0.5, float(g.pos[1]), g.pos[2] + 0.5
    r = math.radians(g.yaw)
    fx, fz = -math.sin(r), math.cos(r)
    px, pz = fz, -fx
    half = g.width / 2 + 1.0
    return Compound({
        "AX": Double(x + px * half), "AZ": Double(z + pz * half),
        "BX": Double(x - px * half), "BZ": Double(z - pz * half),
        "YMin": Double(y - 2.0), "YMax": Double(y + LINE_HEIGHT),
        "FX": Double(fx), "FZ": Double(fz),
    })


def courses(festival: Path | str) -> list[Compound]:
    out = []
    for r in load_festival(festival).races:
        if not r.circuit and r.laps < 2:   # 绕圈的赛事（环形赛、多圈的街道/拉力）都写进 Kuruma 赛道表
            continue
        cps = r.gates[1:]
        if len(cps) > MAX_CHECKPOINTS:  # 均匀抽样到 32 个，保留最后一个
            step = len(cps) / MAX_CHECKPOINTS
            cps = [cps[min(len(cps) - 1, int(round((i + 1) * step)) - 1)] for i in range(MAX_CHECKPOINTS)]
        lines = [course_line(r.gates[0])] + [course_line(g) for g in cps]
        out.append(Compound({"Name": String(r.name), "Laps": Int(r.laps), "Lines": List[Compound](lines)}))
    return out


def read_dat(path: Path) -> Compound | None:
    if not path.is_file():
        return None
    return File.from_fileobj(io.BytesIO(gzip.decompress(path.read_bytes())))


def write_race_dat(festival: Path | str, world: Path | str) -> dict:
    world = Path(world)
    if not (world / "level.dat").is_file():
        raise SystemExit(f"{world} 不是世界目录")
    if (world / "session.lock").exists():
        try:
            (world / "session.lock").unlink()
        except OSError:
            raise SystemExit("世界正被服务端占用（session.lock），先停服")
    path = world / REL
    new = courses(festival)
    names = {str(c["Name"]) for c in new}
    old = read_dat(path)
    keep_courses, keep_best = [], []
    if old is not None and "data" in old:
        d = old["data"]
        keep_courses = [c for c in d.get("Courses", []) if str(c["Name"]) not in names]
        keep_best = [b for b in d.get("Best", []) if str(b.get("Course", "")) not in names]  # 线路变了，旧成绩作废
    root = Compound({"DataVersion": Int(DATA_VERSION), "data": Compound({
        "Courses": List[Compound](keep_courses + new),
        "Best": List[Compound](keep_best),
    })})
    buf = io.BytesIO()
    File(root).write(buf)
    path.parent.mkdir(parents=True, exist_ok=True)
    # mtime=0：同样的输入写出同样的字节
    out = io.BytesIO()
    with gzip.GzipFile(fileobj=out, mode="wb", mtime=0) as gz:
        gz.write(buf.getvalue())
    path.write_bytes(out.getvalue())
    return {"race_dat": str(path), "courses": [str(c["Name"]) for c in new], "kept": len(keep_courses)}


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print(write_race_dat(sys.argv[1], sys.argv[2]))


if __name__ == "__main__":
    main()
