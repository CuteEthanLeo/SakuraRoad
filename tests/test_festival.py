"""樱途节日数据包生成器的静态检查（服务端实测见 festival/servertest.py 与 docs/festival.md）。"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from festival.build import Pack, build, entity_commands
from festival.model import FestivalError, gate_box, load_catalog, load_festival
from festival.races import courses, read_dat, write_race_dat

ROOT = Path(__file__).resolve().parents[1]
TEST_FEST = ROOT / "festival" / "test_festival.json"
FALLBACK = ROOT / "festival" / "catalog_fallback.json"


@pytest.fixture(scope="module")
def files() -> dict[str, str]:
    return Pack(load_festival(TEST_FEST), load_catalog(FALLBACK)).build()


def test_reproducible(tmp_path):
    a = build(TEST_FEST, FALLBACK, tmp_path / "a" / "sakura_festival", tmp_path / "a.txt")
    b = build(TEST_FEST, FALLBACK, tmp_path / "b" / "sakura_festival", tmp_path / "b.txt")
    assert a["sha256"] == b["sha256"]
    assert (tmp_path / "a.txt").read_bytes() == (tmp_path / "b.txt").read_bytes()


def test_json_valid(files):
    for path, text in files.items():
        if path.endswith(".json") or path.endswith(".mcmeta"):
            json.loads(text)
    meta = json.loads(files["pack.mcmeta"])["pack"]
    assert meta["min_format"] == meta["max_format"] == 121


def _strip_strings(line: str) -> str:
    out, i, q = [], 0, None
    while i < len(line):
        c = line[i]
        if q:
            if c == "\\":
                i += 2
                continue
            if c == q:
                q = None
            i += 1
            continue
        if c in "\"'":
            q = c
        else:
            out.append(c)
        i += 1
    assert q is None, f"引号没闭合：{line[:120]}"
    return "".join(out)


def test_functions_lint(files):
    fns = {p[len("data/sakura/function/"):-len(".mcfunction")]: t for p, t in files.items() if p.endswith(".mcfunction")}
    load = fns["load"]
    objectives = set(re.findall(r"scoreboard objectives add (\S+)", load))
    advs = {p.split("/")[-1][:-5] for p in files if p.startswith("data/sakura/advancement/")}
    dialogs = {p.split("/")[-1][:-5] for p in files if p.startswith("data/sakura/dialog/")}
    for name, text in fns.items():
        for line in text.splitlines():
            if not line.strip() or line.startswith("#"):
                continue
            assert len(line) < 30000
            if line.startswith("$"):
                assert "$(" in line, f"{name}: 宏行没有参数：{line[:80]}"
            else:
                assert "$(" not in line, f"{name}: 非宏行里有 $(...)：{line[:80]}"
            bare = _strip_strings(line)
            for o, c in ("{}", "[]", "()"):
                assert bare.count(o) == bare.count(c), f"{name}: 括号不配对：{line[:120]}"
            for ref in re.findall(r"function sakura:([a-z0-9_/.]+)", line):
                assert ref in fns, f"{name}: 引用了不存在的函数 sakura:{ref}"
            for ref in re.findall(r"advancement grant @s only sakura:([a-z0-9_]+)", line):
                assert ref in advs, f"{name}: 进度不存在 sakura:{ref}"
            for ref in re.findall(r"dialog show @s sakura:([a-z0-9_]+)", line):
                assert ref in dialogs, f"{name}: Dialog 不存在 sakura:{ref}"
            for ref, macro in re.findall(r"(?:players (?:set|add|remove|get|enable|operation)|score) \S+ (sk\.[a-z0-9_.]+)(\$\()?", line):
                if not macro:
                    assert ref in objectives, f"{name}: 计分项没注册 {ref}"


def test_tags_and_dialogs(files):
    assert json.loads(files["data/minecraft/tags/dialog/pause_screen_additions.json"])["values"] == ["sakura:menu"]
    menu = json.loads(files["data/sakura/dialog/menu.json"])
    assert menu["type"] == "minecraft:multi_action" and menu["actions"]
    for a in menu["actions"]:
        assert a["action"]["command"].startswith("/trigger sk.")


def test_gate_box_covers_road():
    b = gate_box([100, 64, 50], -90, 14)   # 向东：门线沿 Z
    assert b.z <= 50 - 7 and b.z + b.dz + 1 >= 50 + 8
    assert b.dx + 1 >= 6
    b = gate_box([0, 64, 0], 45, 10)        # 斜向：轴对齐包围盒够大
    assert b.dx >= 8 and b.dz >= 8


def test_catalog_and_commands():
    cars = load_catalog(FALLBACK)
    assert any(c["id"] == "kurumamod:car" for c in cars)
    assert [c["price"] for c in cars] == sorted(c["price"] for c in cars)
    cmds = entity_commands(load_festival(TEST_FEST), cars)
    assert cmds[-1] == "forceload remove all"
    assert any(c.startswith("summon minecraft:interaction -39.5 64 5.5") for c in cmds)   # 负坐标取方块中心


def test_bad_festival(tmp_path):
    raw = json.loads(TEST_FEST.read_text(encoding="utf-8"))
    raw["daruma"].append(dict(raw["daruma"][0]))
    p = tmp_path / "f.json"
    p.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(FestivalError):
        load_festival(p)


def test_race_dat(tmp_path):
    w = tmp_path / "world"
    w.mkdir()
    (w / "level.dat").write_bytes(b"")
    rep = write_race_dat(TEST_FEST, w)
    assert rep["courses"] == ["绕圈赛"]
    root = read_dat(w / "dimensions/minecraft/overworld/data/kurumamod/race.dat")
    c = root["data"]["Courses"][0]
    assert int(c["Laps"]) == 2 and len(c["Lines"]) == 4
    line = c["Lines"][0]
    assert abs(float(line["FX"]) - 1.0) < 1e-9 and abs(float(line["FZ"])) < 1e-9   # yaw -90 = 向东
    first = (w / "dimensions/minecraft/overworld/data/kurumamod/race.dat").read_bytes()
    write_race_dat(TEST_FEST, w)
    assert (w / "dimensions/minecraft/overworld/data/kurumamod/race.dat").read_bytes() == first
    assert len(courses(TEST_FEST)) == 1
