"""读取城市配置（支持 extends 继承）、blocks.yaml 和本机路径，并用 1.21.8 客户端 jar 校验方块状态。"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def _yaml(path: Path) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}


def load_city(path: str | Path) -> dict:
    """读城市配置；有 extends 时先读基础配置，再用本文件的顶层键覆盖。"""
    path = Path(path).resolve()
    data = _yaml(path)
    base = data.pop("extends", None)
    if base:
        merged = load_city(path.parent / base)
        merged.update(data)
        data = merged
    for key in ("name", "level_name", "bbox", "epsg", "seed", "snapshot"):
        if key not in data:
            raise ValueError(f"{path}: 缺少 {key}")
    s, w, n, e = data["bbox"]
    if not (s < n and w < e):
        raise ValueError(f"{path}: bbox 顺序应为（南, 西, 北, 东）")
    data["_path"] = str(path)
    return data


def load_blocks() -> dict:
    return _yaml(ROOT / "blocks.yaml")


def load_paths() -> dict:
    return _yaml(ROOT / "paths.yaml")


def iter_states(node):
    """blocks.yaml 里所有方块状态：以 minecraft: 开头的字符串值和字典键。"""
    if isinstance(node, str):
        if node.startswith("minecraft:"):
            yield node
    elif isinstance(node, dict):
        for k, v in node.items():
            if k == "biome":  # 生物群系不是方块，单独核对
                continue
            if isinstance(k, str) and k.startswith("minecraft:"):
                yield k
            yield from iter_states(v)
    elif isinstance(node, list):
        for v in node:
            yield from iter_states(v)


def validate_biome(biome: str, jar: Path) -> list[str]:
    with zipfile.ZipFile(jar) as z:
        try:
            z.getinfo(f"data/minecraft/worldgen/biome/{biome.removeprefix('minecraft:')}.json")
        except KeyError:
            return [f"{biome}：1.21.8 没有这个生物群系"]
    return []


def validate_states(states, jar: Path) -> list[str]:
    """方块必须存在于 jar 的 blockstates 里；对出现在 variants 键里的属性，再核对取值。"""
    problems = []
    with zipfile.ZipFile(jar) as z:
        for state in sorted(set(states)):
            name, _, props = state.partition("[")
            entry = f"assets/minecraft/blockstates/{name.removeprefix('minecraft:')}.json"
            try:
                spec = json.loads(z.read(entry))
            except KeyError:
                problems.append(f"{state}：1.21.8 没有这个方块")
                continue
            if not props or "variants" not in spec:
                continue
            allowed: dict[str, set[str]] = {}
            for variant in spec["variants"]:
                for kv in filter(None, variant.split(",")):
                    k, v = kv.split("=")
                    allowed.setdefault(k, set()).add(v)
            for kv in props.rstrip("]").split(","):
                k, v = kv.split("=")
                if k in allowed and v not in allowed[k]:
                    problems.append(f"{state}：属性 {k} 不能取 {v}（可选 {sorted(allowed[k])}）")
    return problems
