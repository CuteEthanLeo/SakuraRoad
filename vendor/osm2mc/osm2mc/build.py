"""一条命令重建整个世界文件夹：读配置 → 抽取要素 → 组装场景 → 按 region 并行体素化 → 写出。

同一快照 + 同一种子 → 世界文件逐字节相同：要素按 (类型, id) 排序，随机全走 rng 哈希，
各 region 独立计算、按坐标顺序落盘，与并行度无关。耗时等不可复现的信息只写进世界文件夹外的 stats.json。
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import pickle
import shutil
import tempfile
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import shapely

from . import GROUND_Y
from .anvil import base_sections, chunk_nbt, nbt_bytes, region_bytes, section_nbt
from .buildings import Volume, classify, render as render_volume
from .config import ROOT, iter_states, load_blocks, load_city, load_paths, validate_biome, validate_states
from .extract import load_features
from .geometry import Projector, osm_key, polygonal, resolve_outlines
from .ground import BUILDING, GREEN, PIER, RAIL, ROAD, SIDEWALK, WATER, categories, fill_ground
from .heights import Height, building_height, parse_length, parse_levels
from .level import level_dat, write_skeleton
from .nature import park_tree_points, place_rails, place_trees, place_wall
from .roofs import generated_states, look_of, parse_roof, roof_family
from .voxel import RegionVolume, supercover

MARGIN = 4      # 类别栅格每边比渲染窗口多算几格：跨窗口的树冠、铁轨形状要看到邻格
SPAWN_Y = 70    # SPEC：出生点在主地标旁，y=70
TYPE_PREFIX = {"node": "n", "way": "w", "relation": "r"}
OSM_TYPE_NAME = {v: k for k, v in TYPE_PREFIX.items()}


class Scene:
    """渲染要用的全部要素（MC 坐标）。STRtree 不进 pickle，各进程自己按需建。"""

    def __init__(self):
        self.layers: dict = defaultdict(list)   # 地面类别码 / "park" → [面]
        self.volumes: list[Volume] = []
        self.walls: list[tuple] = []            # (面, 高度, 方块, 顶面方块或 None)
        self.tree_points: list[tuple[int, int]] = []
        self.rail_cells: set[tuple[int, int]] = set()
        self._index: dict = {}

    def __getstate__(self):
        state = self.__dict__.copy()
        state["_index"] = {}
        return state

    def _query(self, name: str, items: list, geom_of, x0, z0, w, d) -> list:
        if name not in self._index:
            self._index[name] = shapely.STRtree([geom_of(it) for it in items])
        idx = self._index[name].query(shapely.box(x0, z0, x0 + w, z0 + d))
        return [items[i] for i in sorted(idx)]  # 保持原顺序，写入顺序才确定

    def query(self, layer, x0, z0, w, d) -> list:
        return self._query(f"layer:{layer}", self.layers[layer], lambda g: g, x0, z0, w, d) if self.layers[layer] else []

    def ground_layers(self, x0, z0, w, d):
        return [(code, self.query(code, x0, z0, w, d)) for code in sorted(k for k in self.layers if isinstance(k, int))]

    def volumes_in(self, x0, z0, w, d) -> list[Volume]:
        return self._query("volumes", self.volumes, lambda v: v.geom, x0, z0, w, d) if self.volumes else []

    def walls_in(self, x0, z0, w, d) -> list[tuple]:
        return self._query("walls", self.walls, lambda t: t[0], x0, z0, w, d) if self.walls else []


def _road_width(tags: dict, rcfg: dict) -> float:
    width = parse_length(tags.get("width"))
    if width and width > 0:
        return width
    lanes = parse_levels(tags.get("lanes"))
    if lanes:
        return lanes * rcfg["lane_width"]
    base = tags["highway"].removesuffix("_link")
    return float(rcfg["default_width"].get(base, rcfg["default_width"]["road"]))


def prepare_scene(gdf, members, blocks: dict, city: dict, proj: Projector, coast: list) -> tuple[Scene, dict]:
    min_area = blocks["min_area_m2"]
    rcfg = blocks["roads"]
    scene = Scene()
    mc = proj.geoms(gdf.geometry.values)
    outlines, parts = [], []
    outline_info: dict[int, dict] = {}
    part_info: dict[int, dict] = {}
    stations = []   # (名称, OSM id, MC x, MC z, 备注)：只进 landmarks.csv
    counts = Counter()
    for kind, otype, oid, tags_json, geom in zip(gdf["kind"], gdf["osm_type"], gdf["osm_id"], gdf["tags"], mc):
        tags = json.loads(tags_json)
        key = osm_key(otype, oid)
        if kind in ("building", "part"):
            poly = polygonal(geom, min_area)
            if poly is None:
                continue
            info = {"tags": tags, "geom": poly, "height": building_height(tags, blocks), "id": f"{OSM_TYPE_NAME[otype]}/{oid}"}
            (outlines if kind == "building" else parts).append((key, poly))
            (outline_info if kind == "building" else part_info)[key] = info
        elif kind == "road":
            hw = tags["highway"]
            r = _road_width(tags, rcfg) / 2
            if hw.removesuffix("_link") in rcfg["pedestrian"]:
                scene.layers[SIDEWALK].append(geom.buffer(r, quad_segs=4))
            else:
                scene.layers[ROAD].append(geom.buffer(r, quad_segs=4))
                if hw not in rcfg["no_sidewalk"]:
                    scene.layers[SIDEWALK].append(geom.buffer(r + rcfg["sidewalk_width"], quad_segs=4))
            counts["roads"] += 1
        elif kind == "road_area":
            poly = polygonal(geom, min_area)
            if poly is not None:
                ped = tags.get("highway", "").removesuffix("_link") in rcfg["pedestrian"]
                scene.layers[SIDEWALK if ped else ROAD].append(poly)
        elif kind == "rail":
            scene.layers[RAIL].append(geom.buffer(1.5, quad_segs=4))  # 3 格宽道床
            scene.rail_cells |= supercover(geom)
            counts["rails"] += 1
        elif kind == "water":
            poly = polygonal(geom, min_area)
            if poly is not None:
                scene.layers[WATER].append(poly)
        elif kind == "green":
            poly = polygonal(geom, min_area)
            if poly is not None:
                scene.layers[GREEN].append(poly)
                if tags.get("leisure") == "park" or tags.get("natural") == "wood" or tags.get("landuse") == "forest":
                    scene.layers["park"].append(poly)
        elif kind == "pier":
            poly = polygonal(geom, min_area)
            if poly is not None:
                scene.layers[PIER].append(poly)
        elif kind == "pier_line":
            width = parse_length(tags.get("width")) or 4.0
            scene.layers[PIER].append(geom.buffer(width / 2, quad_segs=4))
        elif kind == "wall":
            spec = blocks["walls"]["city_wall" if tags.get("barrier") == "city_wall" else "wall"]
            height = parse_length(tags.get("height")) or float(spec["height"])
            width = parse_length(tags.get("width")) or float(spec["width"])
            poly = geom.buffer(max(width, 1.0) / 2, quad_segs=4)
            scene.walls.append((poly, max(1, round(height)), spec["block"], spec.get("top")))
            scene.layers[BUILDING].append(poly)
        elif kind == "tree":
            scene.tree_points.append((math.floor(geom.x), math.floor(geom.y)))
        elif kind == "station":
            pt = geom if geom.geom_type == "Point" else geom.representative_point()
            notes = ["railway=station"]
            if tags.get("station") == "subway":
                notes.append("station=subway")
            if tags.get("location") == "underground":
                notes.append("地下")
            stations.append((osm_name(tags), f"{OSM_TYPE_NAME[otype]}/{oid}", pt.x, pt.y, "；".join(notes)))
        # paving（地块、停车场）就是 bbox 内的默认类别，不用单独栅格化
    for poly in coast:
        scene.layers[WATER].append(poly)

    drop, group = resolve_outlines(outlines, parts, members)
    style = blocks["osm_style"] if city.get("osm_style") else None  # 斜顶 + 按 OSM 颜色 / 材质上色（只有北京开）
    volumes = []
    for key, info in list(outline_info.items()) + list(part_info.items()):
        if key in drop:
            continue
        h: Height = info["height"]
        bottom, top = h.blocks()
        extra_style = {}
        if style:
            tags = info["tags"]
            look = look_of(tags, style)
            family = roof_family(tags, style)
            roof_block = style["looks"][look].get("roof") if look else None
            if roof_block is None and family:  # 平顶也按 roof:colour 换成同色台阶
                roof_block = f"{style['roofs'][family]['slab']}[type=bottom,waterlogged=false]"
            extra_style = {"roof": parse_roof(tags, info["geom"], bottom, top, style, blocks["floor_height"]),
                           "look": look, "roof_block": roof_block}
        volumes.append(Volume(key, group.get(key, key), info["geom"], bottom, top, classify(h.top, blocks), **extra_style))
        if bottom == 0:
            scene.layers[BUILDING].append(info["geom"])
    volumes.sort(key=lambda v: (v.bottom, v.top, v.key))  # 低的先写，上层 part 盖住下层屋顶
    scene.volumes = volumes
    counts.update({"outlines": len(outline_info), "parts": len(part_info), "outlines_dropped": len(drop & set(outline_info)),
                   "volumes": len(volumes), "tall": sum(v.cls == "tall" for v in volumes),
                   "mid": sum(v.cls == "mid" for v in volumes), "low": sum(v.cls == "low" for v in volumes),
                   "tree_nodes": len(scene.tree_points), "walls": len(scene.walls), "stations": len(stations)})
    if style:
        counts.update(Counter(f"roof_{v.roof.shape}" for v in volumes if v.roof))
        counts.update(Counter(f"look_{v.look}" for v in volumes if v.look))
    extra = {"outline_info": outline_info, "part_info": part_info, "drop": drop, "group": group, "counts": counts,
             "stations": stations}
    return scene, extra


def find_spawn(city: dict, extra: dict, scene: Scene, rect) -> tuple[int, int, int]:
    """主地标旁离它最近的空地格（不在任何落地的建筑足迹里），y=70。"""
    spec = city.get("spawn") or {}
    x0, z0, x1, z1 = rect
    target = spec.get("osm")
    info = None
    if target:
        t, i = target.split("/")
        info = extra["outline_info"].get(osm_key(TYPE_PREFIX.get(t, t), int(i)))
    if info is None:
        return ((x0 + x1) // 2, SPAWN_Y, (z0 + z1) // 2)
    geom = info["geom"]
    footprints = scene.layers[BUILDING]
    tree = shapely.STRtree(footprints) if footprints else None
    for r in range(3, 120, 3):  # 由近及远绕地标一圈圈找
        ring = geom.buffer(r, quad_segs=4).exterior
        pts = {(math.floor(p.x), math.floor(p.y)) for p in
               (ring.interpolate(s) for s in np.arange(0, ring.length, 1.0))}
        for x, z in sorted(pts, key=lambda p: (geom.distance(shapely.Point(p[0] + 0.5, p[1] + 0.5)), p)):
            if not (x0 <= x <= x1 and z0 <= z <= z1):
                continue
            pt = shapely.Point(x + 0.5, z + 0.5)
            if tree is None or not any(footprints[i].contains(pt) for i in tree.query(pt)):
                return (x, SPAWN_Y, z)
    return ((x0 + x1) // 2, SPAWN_Y, (z0 + z1) // 2)


def osm_name(tags: dict) -> str:
    return tags.get("name") or tags.get("name:en") or tags.get("name:zh") or ""


def landmark_rows(extra: dict, blocks: dict, rect) -> list[list]:
    """SPEC：高度 >200 m 或带 historic / tourism 标签的建筑，方便手工精修。只列质心在 bbox 内的。

    其后附 bbox 内的车站（railway=station），高度留空，方便找机位。
    """
    x0, z0, x1, z1 = rect
    parts_by_group = defaultdict(list)
    for key, info in extra["part_info"].items():
        parts_by_group[extra["group"].get(key, key)].append(info["height"])
    rows = []
    for key, info in extra["outline_info"].items():
        tags, h = info["tags"], info["height"]
        top, source, notes = h.top, h.source, []
        if key in extra["drop"] and parts_by_group.get(key):
            best = max(parts_by_group[key], key=lambda p: p.top)
            top, source = best.top, best.source
            notes.append(f"outline 不渲染，只渲染 {len(parts_by_group[key])} 个 building:part")
            if best.truncated:
                notes.append(f"超过 {blocks['max_building_height']} m 已截断")
        elif h.truncated:
            notes.append(f"超过 {blocks['max_building_height']} m 已截断")
        if not (top > 200 or "historic" in tags or "tourism" in tags):
            continue
        c = info["geom"].centroid
        if not (x0 <= c.x <= x1 + 1 and z0 <= c.y <= z1 + 1):
            continue
        rows.append([osm_name(tags), info["id"], round(c.x), round(c.y), round(top, 1), source, "；".join(notes)])
    rows.sort(key=lambda r: (-r[4], r[1]))
    stations = [[name, sid, round(x), round(z), "", "", note] for name, sid, x, z, note in extra.get("stations", [])
                if x0 <= x <= x1 + 1 and z0 <= z <= z1 + 1]
    return rows + sorted(stations, key=lambda r: (r[0], r[1]))


def windows(rect) -> list[tuple[int, int, int, int]]:
    """按 region 切的、与区块对齐的渲染窗口 (x0, z0, 宽, 深)。"""
    x0, z0, x1, z1 = rect
    cx0, cx1, cz0, cz1 = x0 >> 4, x1 >> 4, z0 >> 4, z1 >> 4
    out = []
    for rz in range(cz0 >> 5, (cz1 >> 5) + 1):
        for rx in range(cx0 >> 5, (cx1 >> 5) + 1):
            a0, a1 = max(cx0, rx * 32), min(cx1, rx * 32 + 31)
            b0, b1 = max(cz0, rz * 32), min(cz1, rz * 32 + 31)
            out.append((a0 * 16, b0 * 16, (a1 - a0 + 1) * 16, (b1 - b0 + 1) * 16))
    return out


_W: dict = {}


def _init_worker(scene_path: str, blocks: dict, city: dict, rect) -> None:
    with open(scene_path, "rb") as fh:
        _W["scene"] = pickle.load(fh)
    _W.update(blocks=blocks, city=city, rect=rect, seed=int(city["seed"]))


def render_window(win) -> dict:
    scene, blocks, city, rect, seed = _W["scene"], _W["blocks"], _W["city"], _W["rect"], _W["seed"]
    x0, z0, w, d = win
    vols = scene.volumes_in(x0, z0, w, d)
    walls = scene.walls_in(x0, z0, w, d)
    top = max([GROUND_Y + v.top + 1 for v in vols] + [GROUND_Y + 2 + t[1] for t in walls] + [GROUND_Y + 10])
    rv = RegionVolume(x0, z0, w, d, top)
    cx0, cz0 = x0 - MARGIN, z0 - MARGIN
    cat, water, park = categories(scene, cx0, cz0, w + 2 * MARGIN, d + 2 * MARGIN, rect)
    core = (slice(MARGIN, MARGIN + d), slice(MARGIN, MARGIN + w))
    fill_ground(rv, cat[core], water[core], blocks, city, seed)
    stats = Counter()
    for v in vols:
        stats.update(render_volume(rv, v, blocks, seed))
    for geom, height, block, top_block in walls:
        place_wall(rv, geom, height, block, top_block)
    near = {(x, z) for x, z in scene.rail_cells if cx0 <= x < cx0 + w + 2 * MARGIN and cz0 <= z < cz0 + d + 2 * MARGIN}
    place_rails(rv, near, cat, cx0, cz0, blocks)
    trees = [(x, z) for x, z in scene.tree_points if cx0 <= x < cx0 + w + 2 * MARGIN and cz0 <= z < cz0 + d + 2 * MARGIN]
    trees += park_tree_points(park, cat, cx0, cz0, blocks, seed)
    placed = place_trees(rv, trees, cat, cx0, cz0, blocks, seed)
    stats["trees"] = sum(1 for x, z in placed if x0 <= x < x0 + w and z0 <= z < z0 + d)

    wld = blocks["world"]
    base = base_sections(wld["bedrock"], wld["stone"], wld["biome"], 3)
    chunks, n_sections = {}, 0
    for cz in range(z0 // 16, (z0 + d) // 16):
        for cx in range(x0 // 16, (x0 + w) // 16):
            lx, lz = cx * 16 - x0, cz * 16 - z0
            secs = list(base)
            for sy in range(3, rv.top_section + 1):
                block = rv.vol[(sy - 3) * 16 : (sy - 2) * 16, lz : lz + 16, lx : lx + 16]
                sec = section_nbt(sy, block.reshape(-1), rv.palette, wld["biome"])
                if sec is not None:
                    secs.append(sec)
            n_sections += len(secs)
            chunks[(cx, cz)] = nbt_bytes(chunk_nbt(cx, cz, secs))
    counts = np.bincount(rv.vol.ravel(), minlength=len(rv.palette))
    blocks_count = Counter({rv.palette[i]: int(c) for i, c in enumerate(counts) if c and i})
    blocks_count[wld["bedrock"]] += w * d
    blocks_count[wld["stone"]] += w * d * (48 - (-63))  # y=-63..47
    stats.update(chunks=len(chunks), sections=n_sections)
    return {"region": (x0 >> 9, z0 >> 9), "bytes": region_bytes(chunks), "blocks": blocks_count, "stats": stats}


def _load_coast(city: dict, proj: Projector, min_area: float) -> list:
    wp = city.get("water_polygons")
    if not wp:
        return []
    import pyogrio
    path = ROOT / wp["file"]
    if not path.is_file():
        raise FileNotFoundError(f"缺少水体切片 {path}（见 versions.md）")
    if wp.get("sha256"):
        from .extract import sha256_file
        actual = sha256_file(path)
        if actual != wp["sha256"]:
            raise ValueError(f"水体切片 sha256 不符：{actual} != {wp['sha256']}")
    s, w, n, e = city["bbox"]
    df = pyogrio.read_dataframe(f"/vsizip/{path.as_posix()}/water-polygons-split-4326/water_polygons.shp",
                                bbox=(w - 0.01, s - 0.01, e + 0.01, n + 0.01))
    out = [polygonal(g, min_area) for g in proj.geoms(df.geometry.values)]
    return [g for g in out if g is not None]


def build(config: str | Path, workers: int = 4, out_root: Path | None = None, log=print) -> dict:
    t0 = time.monotonic()
    timings = {}
    city, blocks, paths = load_city(config), load_blocks(), load_paths()
    jar = Path(paths["client_jar"])
    problems = (validate_states(list(iter_states(blocks)) + generated_states(blocks), jar)
                + validate_biome(blocks["world"]["biome"], jar))
    if problems:
        raise ValueError("blocks.yaml 里有 1.21.8 不认识的方块状态：\n" + "\n".join(problems))
    proj = Projector(city["epsg"], city["bbox"])
    rect = proj.rect(city["bbox"])
    log(f"[1/5] 配置：{city['name']}  bbox→MC 矩形 x {rect[0]}..{rect[2]}, z {rect[1]}..{rect[3]}")

    gdf, members = load_features(city, log=log)
    coast = _load_coast(city, proj, blocks["min_area_m2"])
    timings["extract_s"] = round(time.monotonic() - t0, 1)
    log(f"[2/5] 要素 {len(gdf)} 个（{dict(Counter(gdf['kind']))}），海岸水面 {len(coast)} 块")

    t1 = time.monotonic()
    scene, extra = prepare_scene(gdf, members, blocks, city, proj, coast)
    spawn = find_spawn(city, extra, scene, rect)
    timings["scene_s"] = round(time.monotonic() - t1, 1)
    log(f"[3/5] 场景：{dict(extra['counts'])}；出生点 {spawn}")

    t2 = time.monotonic()
    wins = windows(rect)
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        scene_path = Path(tmp) / "scene.pkl"
        scene_path.write_bytes(pickle.dumps(scene, protocol=pickle.HIGHEST_PROTOCOL))
        if workers <= 1:
            _init_worker(str(scene_path), blocks, city, rect)
            results = [render_window(wn) for wn in wins]
        else:
            with ProcessPoolExecutor(max_workers=min(workers, len(wins)), initializer=_init_worker,
                                     initargs=(str(scene_path), blocks, city, rect)) as pool:
                results = list(pool.map(render_window, wins))
    timings["voxelize_s"] = round(time.monotonic() - t2, 1)
    log(f"[4/5] 体素化 {len(wins)} 个 region 窗口")

    t3 = time.monotonic()
    out_root = out_root or ROOT / "out" / city["name"]
    world = out_root / city["level_name"]
    if world.exists():
        if ROOT / "out" not in world.resolve().parents and Path(tempfile.gettempdir()).resolve() not in world.resolve().parents:
            raise RuntimeError(f"拒绝删除 out/ 和临时目录之外的目录：{world}")
        shutil.rmtree(world)
    out_root.mkdir(parents=True, exist_ok=True)
    write_skeleton(world, level_dat(city["level_name"], int(city["seed"]), spawn, blocks))
    for r in sorted(results, key=lambda r: (r["region"][1], r["region"][0])):
        (world / "region" / f"r.{r['region'][0]}.{r['region'][1]}.mca").write_bytes(r["bytes"])
    with (out_root / "landmarks.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["名称", "OSM id", "MC x", "MC z", "取用高度(m)", "高度来源", "备注"])
        writer.writerows(landmark_rows(extra, blocks, rect))
    timings["write_s"] = round(time.monotonic() - t3, 1)
    timings["total_s"] = round(time.monotonic() - t0, 1)

    all_blocks = sum((r["blocks"] for r in results), Counter())
    totals = sum((r["stats"] for r in results), Counter())
    light_names = set(blocks["lights"]["sources"])
    files = sorted(p for p in world.rglob("*") if p.is_file())
    stats = {
        "city": city["name"], "level_name": city["level_name"], "rect": rect, "spawn": spawn,
        "scene": dict(extra["counts"]), "windows": len(wins), "chunks": totals["chunks"], "sections": totals["sections"],
        "window_positions": totals["windows"], "lit_windows": totals["lit"], "trees": totals["trees"],
        "blocks_non_air": sum(all_blocks.values()),
        "light_sources": sum(c for b, c in all_blocks.items() if b in light_names),
        "light_sources_by_block": {b: c for b, c in sorted(all_blocks.items()) if b in light_names},
        "top_blocks": all_blocks.most_common(30),
        "world_bytes": sum(p.stat().st_size for p in files),
        "world_sha256": {p.relative_to(world).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        "timings": timings,
    }
    (out_root / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"[5/5] 写出 {world}（{stats['world_bytes'] / 2**20:.1f} MB，{timings['total_s']} s）")
    return stats
