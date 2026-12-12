"""车包：能生成、角色对象齐全、诸元在 Kuruma 允许范围内、jar 结构正确、车型目录 catalog.json 与车包一致。"""
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "carpacks" / "sakura_cars"))

import build  # noqa: E402

RANGES = {  # Kuruma 2.2.0 Car guide 附录 A
    "wheel_base": (2, 7), "track_width": (1.2, 4), "wheel_radius": (0.25, 1.1), "mass": (500, 2500),
    "weight_distribution": (0.35, 0.7), "stroke": (0.15, 1.0), "static_sag": (0.2, 0.7), "body_clearance": (0.1, 1.2),
    "peak_torque": (60, 700), "peak_torque_rpm": (1500, 8000), "peak_power_rpm": (2500, 12000),
    "redline_rpm": (4000, 12000), "engine_inertia": (0.05, 1), "engine_brake": (0, 200), "first_gear": (1.5, 5),
    "top_gear": (0.4, 1.5), "max_steer": (0.1745, 1.5708), "drag_area": (0.2, 5), "friction": (0.3, 1.5),
    "drive_layout": (0, 2),
}
ALL_CARS = {"hayate", "inaho", "miyako", "jinrai", "tabiji", "mikan"}
LANGS = ("zh_cn", "en_us", "ja_jp")


def _build():
    info = build.build()
    with zipfile.ZipFile(ROOT / info["jar"]) as z:
        names = set(z.namelist())
        langs = {c: json.loads(z.read(f"assets/sakura_cars/lang/{c}.json")) for c in LANGS}
    return info, names, langs


def test_build_and_ranges():
    info, names, langs = _build()
    assert info["jar"].endswith(f"sakura_cars-{build.VERSION}.jar") and build.VERSION == "1.0.0"
    assert [p.name for p in (ROOT / "dist" / "carpacks").glob("sakura_cars-*.jar")] == [f"sakura_cars-{build.VERSION}.jar"]
    assert "fabric.mod.json" in names and "META-INF/mods.toml" in names and "pack.mcmeta" in names
    assert set(info["cars"]) == ALL_CARS
    for cid, car in info["cars"].items():
        for role in ("light_head", "light_tail", "light_reverse", "glass_front", "glass_side", "steering_wheel",
                     "mirror_left", "mirror_right"):
            assert role in car["objects"], (cid, role)
        data = json.loads((build.OUT / "data" / "sakura_cars" / "cars" / f"{cid}.json").read_text(encoding="utf-8"))
        spec = data["values"]
        for k, (lo, hi) in RANGES.items():
            if k in spec:
                assert lo <= spec[k] <= hi, (cid, k)
        assert f"assets/sakura_cars/vehicles/{cid}.json" in names and f"data/sakura_cars/cars/{cid}.json" in names
        looks = json.loads((build.OUT / "assets" / "sakura_cars" / "vehicles" / f"{cid}.json").read_text(encoding="utf-8"))
        assert len(looks["paints"]) == 5
        for p in looks["paints"]:
            assert p["texture"].split(":")[1].replace("textures/", "assets/sakura_cars/textures/") in names
            for c in LANGS:
                assert p["name"] in langs[c], (cid, p["name"], c)
        for c in LANGS:
            assert f"car.sakura_cars.{cid}" in langs[c]
        # 车型自带部件的外观对象必须真在 OBJ 里，名字要以 part_ 开头（Kuruma 只认这个前缀）
        for part, rule in looks.get("parts", {}).items():
            for obj in rule["show"]:
                assert obj.startswith("part_") and obj in car["objects"], (cid, part, obj)
        # 默认部件里引用本包的部件都得存在
        for slot, ref in data["default_parts"].items():
            pid = ref if isinstance(ref, str) else ref["part"]
            if pid.startswith("sakura_cars:"):
                assert f"data/sakura_cars/car_parts/{pid.split(':')[1]}.json" in names, (cid, slot, pid)


def test_parts_and_wheels():
    info, names, langs = _build()
    for pid in ("steel_wheel", "rally_wheel_white", "rally_wheel_gold", "hubcap", "dish_wheel_bronze", "dish_wheel_black",
                "touring_wheel", "steel_wheel_white", "tsubame_wing"):
        assert f"data/sakura_cars/car_parts/{pid}.json" in names, pid
        for c in LANGS:
            assert f"part.sakura_cars.{pid}" in langs[c], (pid, c)
    wing = json.loads((build.OUT / "data" / "sakura_cars" / "car_parts" / "tsubame_wing.json").read_text(encoding="utf-8"))
    assert wing["slot"] == "rear_wing" and wing["cars"] == ["sakura_cars:jinrai"]


def test_catalog():
    _build()
    cat = json.loads((ROOT / "carpacks" / "sakura_cars" / "catalog.json").read_text(encoding="utf-8"))
    assert cat["version"] == build.VERSION
    ids = [c["id"] for c in cat["cars"]]
    assert sorted(ids) == sorted(f"sakura_cars:{c}" for c in ALL_CARS)
    starters = {c["id"] for c in cat["cars"] if c["starter"]}
    assert starters == {"sakura_cars:inaho", "sakura_cars:miyako"}
    for c in cat["cars"]:
        assert c["class"] in ("D", "C", "B", "A", "S")
        assert isinstance(c["price"], int) and c["price"] >= 0
        assert (c["price"] == 0) == c["starter"]
        assert c["drive"] in ("FF", "FR", "AWD", "4WD")
        for c2 in LANGS:
            assert c["names"][c2] and c["type"][c2] and c["engine"][c2]
        assert len(c["paints"]) == 5
