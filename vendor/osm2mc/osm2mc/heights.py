"""高度取值（SPEC「高度取值」）：height（解析单位）→ building:levels × FLOOR_H → 按类型的默认值。"""
from __future__ import annotations

import re
from dataclasses import dataclass

_NUM = r"\d+(?:\.\d+)?"


def parse_length(text) -> float | None:
    """米。支持 m、ft、'（英尺）、"（英寸）和 12'6" 写法，没有单位按米。解析失败返回 None。"""
    if text is None:
        return None
    s = str(text).strip().lower().replace(",", ".")
    m = re.fullmatch(rf"({_NUM})\s*'\s*(?:({_NUM})\s*(?:\"|''))?", s)
    if m:
        return float(m[1]) * 0.3048 + (float(m[2]) * 0.0254 if m[2] else 0.0)
    m = re.fullmatch(rf"({_NUM})\s*(?:\"|in|inch|inches)", s)
    if m:
        return float(m[1]) * 0.0254
    m = re.fullmatch(rf"({_NUM})\s*(m|meter|meters|metre|metres|ft|feet|foot)?", s)
    if m:
        value = float(m[1])
        return value * 0.3048 if m[2] in ("ft", "feet", "foot") else value
    return None


def parse_levels(text) -> float | None:
    try:
        value = float(str(text).strip().replace(",", "."))
    except (TypeError, ValueError):
        return None
    return value if value > 0 else None


@dataclass(frozen=True)
class Height:
    top: float        # 米，离地
    bottom: float     # 米，离地（part 的 min_height）
    source: str       # height / levels / default
    truncated: bool   # 超过上限被截断

    def blocks(self) -> tuple[int, int]:
        """(底, 顶) 的方块层数：墙从 y = 64 + 底 到 y = 63 + 顶。"""
        top = max(1, round(self.top))
        bottom = min(round(self.bottom), top - 1)
        return bottom, top


def building_height(tags: dict, blocks: dict) -> Height:
    floor_h = blocks["floor_height"]
    defaults = blocks["default_heights"]
    top, source = parse_length(tags.get("height")), "height"
    if top is None or top <= 0:
        levels = parse_levels(tags.get("building:levels"))
        top, source = (levels * floor_h, "levels") if levels else (None, None)
    if top is None:
        kind = tags.get("building") or tags.get("building:part") or "yes"
        top, source = float(defaults.get(kind, defaults["yes"])), "default"
    bottom = parse_length(tags.get("min_height"))
    if bottom is None:
        min_level = parse_levels(tags.get("building:min_level"))
        bottom = min_level * floor_h if min_level else 0.0
    if bottom >= top:  # 数据自相矛盾时当作落地
        bottom = 0.0
    limit = blocks["max_building_height"]
    return Height(min(top, limit), bottom, source, top > limit)
