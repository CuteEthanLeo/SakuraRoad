"""坐标投影、几何清洗、building:part / outline 判定。

坐标约定：bbox 中心投影到 UTM 后的 (Ec, Nc) 是 MC (0, 0)；X = E − Ec（东为 +X），Z = Nc − N（北为 −Z）。
方块 (x, z) 覆盖 [x, x+1) × [z, z+1)，栅格化时取格心 (x+0.5, z+0.5)。
"""
from __future__ import annotations

import math
from collections import defaultdict

import numpy as np
import shapely
from pyproj import Transformer

OSM_TYPE_CODE = {"n": 0, "w": 1, "r": 2}


def osm_key(osm_type: str, osm_id: int) -> int:
    """把 (类型, id) 编成一个整数，给确定性随机当键用。"""
    return int(osm_id) * 4 + OSM_TYPE_CODE[osm_type]


class Projector:
    def __init__(self, epsg: int, bbox: list[float]):
        s, w, n, e = bbox
        self.tf = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg}", always_xy=True)
        self.ec, self.nc = self.tf.transform((w + e) / 2, (s + n) / 2)

    def xz(self, lon, lat):
        east, north = self.tf.transform(lon, lat)
        return np.asarray(east) - self.ec, self.nc - np.asarray(north)

    def geoms(self, geoms):
        def fn(coords):
            x, z = self.xz(coords[:, 0], coords[:, 1])
            return np.column_stack([x, z])
        return shapely.transform(np.asarray(geoms, dtype=object), fn)

    def rect(self, bbox: list[float]) -> tuple[int, int, int, int]:
        """bbox 四角投影后的外接矩形（闭区间方块坐标 x0, z0, x1, z1）。"""
        s, w, n, e = bbox
        xs, zs = self.xz(np.array([w, w, e, e]), np.array([s, n, s, n]))
        return math.floor(xs.min()), math.floor(zs.min()), math.floor(xs.max()), math.floor(zs.max())


def polygonal(geom, min_area: float):
    """make_valid 后只保留面，丢掉小于 min_area 的碎片；没剩下就返回 None。"""
    if geom is None or geom.is_empty:
        return None
    geom = shapely.make_valid(geom)
    parts = [g for g in shapely.get_parts(geom) if g.geom_type in ("Polygon", "MultiPolygon")]
    parts = [p for g in parts for p in shapely.get_parts(g) if p.area >= min_area]
    if not parts:
        return None
    return parts[0] if len(parts) == 1 else shapely.MultiPolygon(parts)


def resolve_outlines(buildings: list, parts: list, members: list) -> tuple[set[int], dict[int, int]]:
    """硬规则：有 building:part 的建筑只渲染 part，outline 不渲染。

    buildings / parts：[(osm_key, geom), ...]（MC 坐标）；members：type=building 关系的成员表。
    返回（要丢弃的 outline 键集合, part 键 → 所属 outline 键）。后者让同一栋楼的 part 共用一套配色。
    """
    drop: set[int] = set()
    group: dict[int, int] = {}
    outline_of, parts_of = defaultdict(set), defaultdict(set)
    for rel_id, mtype, mref, role in members:
        key = osm_key(mtype, mref)
        if role in ("outline", "outer"):
            outline_of[rel_id].add(key)
        elif role == "part":
            parts_of[rel_id].add(key)
    for rel_id, outlines in outline_of.items():  # 1. 关系判定
        if parts_of.get(rel_id):
            drop |= outlines
            for p in parts_of[rel_id]:
                group.setdefault(p, min(outlines))
    if parts:  # 2. 空间判定：part 至少一半面积落在 outline 内
        tree = shapely.STRtree([g for _, g in parts])
        for b_key, b_geom in buildings:
            for i in tree.query(b_geom):
                p_key, p_geom = parts[i]
                if p_geom.area > 0 and p_geom.intersection(b_geom).area >= 0.5 * p_geom.area:
                    drop.add(b_key)
                    group.setdefault(p_key, b_key)
    return drop, group
