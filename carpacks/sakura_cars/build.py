#!/usr/bin/env python3
"""樱途车包 sakura_cars：程序化生成 Kuruma 车包（只有模型、贴图和 JSON，不含代码），打成 jar。

  .venv/Scripts/python carpacks/sakura_cars/build.py

车型（每个一个模块，全部原创外形，不用真实品牌）：
- car_inaho：稻穗 INAHO 轻卡
- car_hayate：疾风 HAYATE 拉力掀背
- car_miyako：都 MIYAKO 出租车
- car_jinrai：迅雷 JINRAI 改装跑车（含原创「燕」鹅颈尾翼部件）
- car_tabiji：旅路 TABIJI 旅行车
- car_mikan：蜜柑 MIKAN 厢式轻自动车
轮毂部件在 wheels.py。产物：dist/carpacks/sakura_cars-<版本>.jar，源文件在 carpacks/sakura_cars/build/；
另写 carpacks/sakura_cars/catalog.json（车型目录：名字、等级、建议价格，给玩法数据包用，不进 jar）。
离线预览：preview.py <车 id>。
"""
from __future__ import annotations

import json
import shutil
import sys
import zipfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import car_hayate  # noqa: E402
import car_inaho  # noqa: E402
import car_jinrai  # noqa: E402
import car_mikan  # noqa: E402
import car_miyako  # noqa: E402
import car_tabiji  # noqa: E402
import wheels  # noqa: E402
from lib import ROOT, write_json  # noqa: E402

NS = "sakura_cars"
VERSION = "1.0.0"
OUT = HERE / "build"
CARS = [car_hayate, car_inaho, car_miyako, car_jinrai, car_tabiji, car_mikan]


def catalog() -> dict:
    """车型目录（给玩法数据包：车库菜单、解锁价格）。按 spec 的 order 排。"""
    cars = []
    for car in sorted(CARS, key=lambda c: c.spec(NS)["order"]):
        sp = car.spec(NS)
        v, parts = sp["values"], sp["default_parts"]
        cat = car.CATALOG
        cars.append({
            "id": f"{NS}:{car.CAR_ID}", "names": car.NAMES, "type": cat["type"], "drive": cat["drive"],
            "engine": cat["engine"], "power_ps": cat["power_ps"], "torque_nm": v["peak_torque"],
            "turbo": "turbo" in parts, "mass_kg": v["mass"], "class": cat["class"], "price": cat["price"],
            "starter": cat["price"] == 0,
            "paints": [{"id": p[0], "names": {"zh_cn": p[1], "en_us": p[2], "ja_jp": p[3]}} for p in car.PAINTS],
        })
    return {"_comment": "由 carpacks/sakura_cars/build.py 生成，别手改。price 是建议解锁积分，0 = 起步车。",
            "pack": NS, "version": VERSION, "cars": cars}


def build() -> dict:
    shutil.rmtree(OUT, ignore_errors=True)
    a = OUT / "assets" / NS
    dta = OUT / "data" / NS
    (a / "models" / "entity").mkdir(parents=True)
    (a / "textures" / "entity").mkdir(parents=True)
    langs: dict[str, dict] = {"zh_cn": {}, "en_us": {}, "ja_jp": {}}
    info: dict = {"cars": {}, "wheels": {}}

    for car in CARS:
        cid = car.CAR_ID
        st = car.build_body().write_obj(a / "models" / "entity" / f"{cid}.obj", f"{cid}.mtl", {"body": 1.0, "glass": 0.35})
        paints = car.paint_textures()
        for pid, _names, _sw, img in paints:
            img.save(a / "textures" / "entity" / f"{cid}_{pid}.png")
        looks = {"body": {"model": f"{NS}:models/entity/{cid}.obj",
                          "texture": f"{NS}:textures/entity/{cid}_{paints[0][0]}.png"}}
        looks.update(car.looks(NS))
        looks["paints"] = [{"id": pid, "name": f"paint.{NS}.{cid}.{pid}", "texture": f"{NS}:textures/entity/{cid}_{pid}.png",
                            "swatch": "#%02X%02X%02X" % tuple(sw)} for pid, _n, sw, _i in paints]
        write_json(a / "vehicles" / f"{cid}.json", looks)
        write_json(dta / "cars" / f"{cid}.json", car.spec(NS))
        for code in langs:
            langs[code][f"car.{NS}.{cid}"] = car.NAMES[code]
            for pid, names, _sw, _i in paints:
                langs[code][f"paint.{NS}.{cid}.{pid}"] = names[code]
        info["cars"][cid] = {"faces": st["faces"], "verts": st["verts"], "objects": st["objects"], "paints": len(paints)}
        for pid, data, names in getattr(car, "PARTS", []):     # 车型自带的原创部件（外观在车身 OBJ 的 part_* 里）
            write_json(dta / "car_parts" / f"{pid}.json", data)
            for code in langs:
                langs[code][f"part.{NS}.{pid}"] = names[code]

    for model, fn in wheels.MODELS.items():
        st = fn().write_obj(a / "models" / "entity" / f"{model}.obj", f"{model}.mtl", {"body": 1.0})
        info["wheels"][model] = st["faces"]
    for pid, model, (tex, tex_fn), width, names in wheels.WHEELS:
        tex_fn().save(a / "textures" / "entity" / f"{tex}.png")
        write_json(dta / "car_parts" / f"{pid}.json", {"slot": "wheel", "order": 15})
        write_json(a / "car_parts" / f"{pid}.json", {"wheel": {
            "model": f"{NS}:models/entity/{model}.obj", "texture": f"{NS}:textures/entity/{tex}.png",
            "scale": [width, 1.0, 1.0]}})
        for code in langs:
            langs[code][f"part.{NS}.{pid}"] = names[code]
    for code, d in langs.items():
        write_json(a / "lang" / f"{code}.json", d)
    write_json(HERE / "catalog.json", catalog())

    desc = ("SAKURA ROAD original car pack for KurumaMod: Hayate rally hatch, Inaho kei truck, Miyako taxi, Jinrai tuned coupe, "
            "Tabiji touring wagon, Mikan kei van, plus wheels and a swan-neck wing. No code.")
    write_json(OUT / "fabric.mod.json", {
        "schemaVersion": 1, "id": NS, "version": VERSION, "name": "樱途 SAKURA ROAD 车包",
        "description": desc, "license": "All Rights Reserved", "icon": f"{NS}.png", "environment": "*",
        "depends": {"kurumamod": ">=2.2.0", "minecraft": "~26.3"},
    })
    meta = OUT / "META-INF"
    meta.mkdir()
    for fname, loader, extra in (("mods.toml", "[47,)", f'logoFile = "{NS}.png"'),
                                 ("neoforge.mods.toml", "[4,)", f'bannerFile = "{NS}.png"')):
        req = 'mandatory = true' if fname == "mods.toml" else 'type = "required"'
        (meta / fname).write_text(
            f'modLoader = "lowcodefml"\nloaderVersion = "{loader}"\nlicense = "All Rights Reserved"\n\n'
            f'[[mods]]\nmodId = "{NS}"\nversion = "{VERSION}"\ndisplayName = "SAKURA ROAD Car Pack"\n{extra}\n'
            f"description = '''{desc}'''\n\n"
            f'[[dependencies.{NS}]]\nmodId = "kurumamod"\n{req}\nversionRange = "[2.2.0,)"\nordering = "NONE"\nside = "BOTH"\n',
            encoding="utf-8")
    write_json(OUT / "pack.mcmeta", {"pack": {"description": "SAKURA ROAD Car Pack", "pack_format": 15,
                                              "supported_formats": [15, 121], "min_format": 15, "max_format": 121}})
    Image.open(ROOT / "pack" / "resourcepacks" / "sakura_ui" / "pack.png").convert("RGBA").resize((128, 128)).save(OUT / f"{NS}.png")

    jar = ROOT / "dist" / "carpacks" / f"{NS}-{VERSION}.jar"
    jar.parent.mkdir(parents=True, exist_ok=True)
    for old in jar.parent.glob(f"{NS}-*.jar"):
        old.unlink()
    with zipfile.ZipFile(jar, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(p for p in OUT.rglob("*") if p.is_file()):
            zi = zipfile.ZipInfo(str(f.relative_to(OUT)).replace("\\", "/"), (2026, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, f.read_bytes())
    info["jar"] = str(jar.relative_to(ROOT))
    return info


if __name__ == "__main__":
    print(json.dumps(build(), ensure_ascii=False, indent=1))
