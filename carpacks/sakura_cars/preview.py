#!/usr/bin/env python3
"""离线预览一台车：4 个视角 + 涂装网格（先跑 build.py 生成 build/ 目录）。

  .venv/Scripts/python carpacks/sakura_cars/preview.py <车 id>     →  docs/img/<id>-{front34,rear34,side,front,paints}.png

part_* 外观件只显示该车 preview_wheels()["show_parts"] 里列的（即默认装的部件），其余隐藏，和游戏里新车一样。
"""
from __future__ import annotations

import importlib
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from lib import ROOT, font  # noqa: E402

NS = "sakura_cars"
ASSETS = HERE / "build" / "assets" / NS
PY = sys.executable
RENDER = ROOT / "tools" / "render_obj.py"


def filtered_obj(src: Path, dst: Path, show: set[str]) -> None:
    out, skip = [], False
    for line in src.read_text(encoding="utf-8").splitlines():
        if line.startswith("o "):
            name = line[2:].strip()
            skip = name.startswith("part_") and name not in show
        if skip and (line.startswith("f ") or line.startswith("usemtl")):
            continue
        out.append(line)
    dst.write_text("\n".join(out) + "\n", encoding="utf-8")


def render(cid: str, tex: Path, out_stem: Path) -> None:
    car = importlib.import_module(f"car_{cid}")
    pw = car.preview_wheels()
    tmp = Path(tempfile.mkdtemp()) / f"{cid}.obj"
    filtered_obj(ASSETS / "models" / "entity" / f"{cid}.obj", tmp, set(pw.get("show_parts", [])))
    wheel = pw["wheel"]
    wtex = pw.get("wheel_tex", wheel)
    subprocess.run([PY, str(RENDER), str(tmp), str(tex), str(out_stem.with_suffix(".png")),
                    "--wheel", str(ASSETS / "models" / "entity" / f"{wheel}.obj"),
                    str(ASSETS / "textures" / "entity" / f"{wtex}.png"),
                    "--wheelbase", str(pw["wheelbase"]), "--track", str(pw["track"]), "--radius", str(pw["radius"])],
                   check=True, capture_output=True)


def main(cid: str) -> None:
    car = importlib.import_module(f"car_{cid}")
    img = ROOT / "docs" / "img"
    paints = car.PAINTS
    texdir = ASSETS / "textures" / "entity"
    render(cid, texdir / f"{cid}_{paints[0][0]}.png", img / cid)
    tmpd = Path(tempfile.mkdtemp())
    grid = Image.new("RGB", (1440, 720), (196, 214, 232))
    d = ImageDraw.Draw(grid)
    for i, p in enumerate(paints):
        render(cid, texdir / f"{cid}_{p[0]}.png", tmpd / f"p{i}")
        cell = Image.open(tmpd / f"p{i}-front34.png").resize((480, 320), Image.LANCZOS)
        x, y = (i % 3) * 480, (i // 3) * 360
        grid.paste(cell, (x, y))
        d.text((x + 240, y + 337), p[1], font=font(22, 800), fill=(30, 40, 56), anchor="mm")
    grid.save(img / f"{cid}-paints.png")
    print("ok", cid)


if __name__ == "__main__":
    main(sys.argv[1])
