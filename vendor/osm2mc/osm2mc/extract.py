"""OSM 快照 → 按 bbox 裁剪 → 要素表（GeoParquet 缓存）。运行时不联网。

缓存只为提速：键 = 快照 sha256 + bbox + 外扩 + 抽取器版本，删掉重跑结果不变。
"""
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

import geopandas as gpd
import osmium
import shapely

from .config import ROOT

EXTRACTOR_VERSION = 2  # 2：加 railway=station（只进 landmarks.csv）
MARGIN_M = 200  # 跨 bbox 边界的楼保留完整几何，到栅格化时再按 bbox 切
KEEP_RELATION_TYPES = {"multipolygon", "building"}

ROAD_CLASSES = {
    "motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link",
    "tertiary", "tertiary_link", "residential", "unclassified", "living_street", "road", "service",
    "footway", "path", "pedestrian", "steps", "cycleway",
}
RAIL_CLASSES = {"rail", "light_rail", "subway"}  # 只渲染地面段（隧道和 layer<0 已在 skipped() 里排除）
GREEN = {("leisure", "park"), ("leisure", "garden"), ("landuse", "grass"), ("natural", "wood"), ("landuse", "forest")}
WATER = {("natural", "water"), ("waterway", "riverbank"), ("landuse", "reservoir"), ("landuse", "basin")}


def skipped(tags) -> bool:
    """SPEC：跳过 layer<0、tunnel=yes、location=underground、building=roof、building=no、indoor=*。"""
    try:
        if float(tags.get("layer", "0")) < 0:
            return True
    except ValueError:
        pass
    return (tags.get("tunnel", "no") not in ("no",) or tags.get("location") == "underground"
            or tags.get("building") in ("roof", "no") or "indoor" in tags)


def classify_area(tags) -> str | None:
    if skipped(tags):
        return None
    if tags.get("building:part", "no") != "no":
        return "part"
    if "building" in tags:
        return "building"
    if tags.get("man_made") == "pier":
        return "pier"
    if any((k, tags.get(k)) in WATER for k in ("natural", "waterway", "landuse")):
        return "water"
    if any((k, tags.get(k)) in GREEN for k in ("leisure", "landuse", "natural")):
        return "green"
    if tags.get("area") == "yes" and tags.get("highway") in ROAD_CLASSES:
        return "road_area"
    if tags.get("amenity") == "parking" or "landuse" in tags:
        return "paving"
    return None


def classify_way(tags, closed: bool) -> str | None:
    if skipped(tags):
        return None
    if tags.get("highway") in ROAD_CLASSES and tags.get("area") != "yes":
        return "road"
    if tags.get("railway") in RAIL_CLASSES:
        return "rail"
    if tags.get("barrier") in ("city_wall", "wall"):
        return "wall"
    if tags.get("man_made") == "pier" and not closed:
        return "pier_line"
    return None


def extract_bbox(pbf: Path, out: Path, south: float, west: float, north: float, east: float) -> dict:
    """把 bbox 内的对象裁成一个小文件（扩展名决定格式：.osm.pbf 或 .osm），引用节点与关系成员完整。

    保留：bbox 内的节点；引用到这些节点的路径及其全部节点；type=multipolygon / building 且有成员
    落在 bbox 内的关系，连同全部成员路径（含一层嵌套关系）。
    """
    t0 = time.monotonic()
    in_nodes: set[int] = set()
    need_nodes: set[int] = set()
    ways: set[int] = set()
    member_ways: set[int] = set()
    rels: set[int] = set()
    nested: set[int] = set()
    for obj in osmium.FileProcessor(str(pbf)):  # 文件顺序：节点 → 路径 → 关系
        if obj.is_node():
            loc = obj.location
            if loc.valid() and south <= loc.lat <= north and west <= loc.lon <= east:
                in_nodes.add(obj.id)
        elif obj.is_way():
            refs = [n.ref for n in obj.nodes]
            if any(r in in_nodes for r in refs):
                ways.add(obj.id)
                need_nodes.update(refs)
        elif obj.tags.get("type") in KEEP_RELATION_TYPES:
            members = list(obj.members)
            if any((m.type == "w" and m.ref in ways) or (m.type == "n" and m.ref in in_nodes) for m in members):
                rels.add(obj.id)
                member_ways.update(m.ref for m in members if m.type == "w")
                nested.update(m.ref for m in members if m.type == "r")
    if nested:
        for rel in osmium.FileProcessor(str(pbf), osmium.osm.RELATION):
            if rel.id in nested:
                rels.add(rel.id)
                member_ways.update(m.ref for m in rel.members if m.type == "w")
    missing = member_ways - ways
    if missing:
        for way in osmium.FileProcessor(str(pbf), osmium.osm.WAY):
            if way.id in missing:
                need_nodes.update(n.ref for n in way.nodes)
        ways |= missing
    keep_nodes = in_nodes | need_nodes
    out.parent.mkdir(parents=True, exist_ok=True)
    out.unlink(missing_ok=True)
    counts = {"nodes": 0, "ways": 0, "relations": 0}
    with osmium.SimpleWriter(str(out)) as writer:
        for obj in osmium.FileProcessor(str(pbf)):
            if obj.is_node():
                if obj.id in keep_nodes:
                    writer.add_node(obj)
                    counts["nodes"] += 1
            elif obj.is_way():
                if obj.id in ways:
                    writer.add_way(obj)
                    counts["ways"] += 1
            elif obj.id in rels:
                writer.add_relation(obj)
                counts["relations"] += 1
    counts["seconds"] = round(time.monotonic() - t0, 1)
    return counts


def _tags(obj) -> dict[str, str]:
    return {t.k: t.v for t in obj.tags}


def parse_features(osm_file: Path) -> tuple[gpd.GeoDataFrame, list[tuple[int, str, int, str]]]:
    """小文件 → 要素表（WGS84）+ type=building 关系的成员表 [(关系 id, 成员类型, 成员 id, 角色)]。"""
    wkb = osmium.geom.WKBFactory()
    rows, members = [], []
    fp = osmium.FileProcessor(str(osm_file)).with_locations().with_areas()
    for obj in fp:
        if obj.is_area():
            # 车站另成一行，与面本身的分类（常是 building）并存；不走 skipped()，地下站也列出
            kinds = [k for k in (classify_area(obj.tags), "station" if obj.tags.get("railway") == "station" else None) if k]
            if not kinds:
                continue
            try:
                geom = shapely.from_wkb(wkb.create_multipolygon(obj))
            except Exception:  # 拼不成面的残缺关系
                continue
            for kind in kinds:
                rows.append((kind, "w" if obj.from_way() else "r", obj.orig_id(), _tags(obj), geom))
        elif obj.is_way():
            closed = obj.is_closed()
            kind = classify_way(obj.tags, closed)
            if kind is None:
                continue
            try:
                geom = shapely.from_wkb(wkb.create_linestring(obj))
            except Exception:
                continue
            rows.append((kind, "w", obj.id, _tags(obj), geom))
        elif obj.is_node():
            kind = "tree" if obj.tags.get("natural") == "tree" else "station" if obj.tags.get("railway") == "station" else None
            if kind and obj.location.valid():
                rows.append((kind, "n", obj.id, _tags(obj), shapely.Point(obj.location.lon, obj.location.lat)))
        elif obj.is_relation() and obj.tags.get("type") == "building":
            for m in obj.members:
                members.append((obj.id, m.type, m.ref, m.role))
    rows.sort(key=lambda r: (r[0], r[1], r[2]))  # 固定顺序，保证下游可复现
    gdf = gpd.GeoDataFrame(
        {"kind": [r[0] for r in rows], "osm_type": [r[1] for r in rows], "osm_id": [r[2] for r in rows],
         "tags": [json.dumps(r[3], ensure_ascii=False, sort_keys=True) for r in rows]},
        geometry=[r[4] for r in rows], crs="EPSG:4326")
    return gdf, sorted(members)


def margin_bbox(bbox: list[float], margin_m: float = MARGIN_M) -> tuple[float, float, float, float]:
    s, w, n, e = bbox
    dlat = margin_m / 111_320
    dlon = margin_m / (111_320 * math.cos(math.radians((s + n) / 2)))
    return s - dlat, w - dlon, n + dlat, e + dlon


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_features(city: dict, log=print) -> tuple[gpd.GeoDataFrame, list]:
    snap = ROOT / city["snapshot"]["file"]
    if not snap.is_file():
        raise FileNotFoundError(f"缺少快照 {snap}（见 versions.md 下载）")
    key_src = json.dumps([city["snapshot"]["sha256"], city["bbox"], MARGIN_M, EXTRACTOR_VERSION])
    key = hashlib.sha256(key_src.encode()).hexdigest()[:16]
    cache = ROOT / "data" / "cache" / city["name"] / key
    feats, rel = cache / "features.parquet", cache / "building_relations.json"
    if feats.is_file() and rel.is_file():
        log(f"  读取缓存 {cache.relative_to(ROOT)}")
        return gpd.read_parquet(feats), [tuple(m) for m in json.loads(rel.read_text(encoding="utf-8"))]
    actual = sha256_file(snap)
    if actual != city["snapshot"]["sha256"]:
        raise ValueError(f"快照 sha256 不符：{actual} != {city['snapshot']['sha256']}")
    cache.mkdir(parents=True, exist_ok=True)
    small = cache / "extract.osm.pbf"
    log(f"  从快照裁剪 bbox（外扩 {MARGIN_M} m），要扫几遍整个快照……")
    log(f"  {extract_bbox(snap, small, *margin_bbox(city['bbox']))}")
    gdf, members = parse_features(small)
    gdf.to_parquet(feats)
    rel.write_text(json.dumps(members), encoding="utf-8")
    return gdf, members
