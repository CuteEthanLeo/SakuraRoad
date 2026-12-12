#!/usr/bin/env python3
"""从一个干净实例的 config/ 生成整合包默认配置：只改 pack/config_patches.json 里列出的键，其余保持模组默认。

  python tools/config_baseline.py <实例游戏目录>
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATCHES = ROOT / "pack" / "config_patches.json"
OUT = ROOT / "pack" / "config"


def patch_properties(text: str, kv: dict) -> str:
    lines = [l for l in text.splitlines() if not l.startswith("#")]  # 去掉带时间戳的注释，保证可复现
    keys = {l.split("=", 1)[0]: i for i, l in enumerate(lines) if "=" in l}
    for k, v in kv.items():
        if k in keys:
            lines[keys[k]] = f"{k}={v}"
        else:
            lines.append(f"{k}={v}")
    return "\n".join(sorted(lines)) + "\n"


def patch_toml(text: str, kv: dict) -> str:
    for k, v in kv.items():
        pat = re.compile(rf"^(\s*){re.escape(k)}\s*=.*$", re.M)
        if not pat.search(text):
            raise SystemExit(f"TOML 里找不到键 {k}")
        text = pat.sub(lambda m: f"{m.group(1)}{k} = {v}", text, count=1)
    return text


def main() -> None:
    game = Path(sys.argv[1])
    patches = json.loads(PATCHES.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    for name, spec in patches.items():
        if name.startswith("_") or not spec["set"]:
            continue
        src = game / "config" / name
        text = src.read_text(encoding="utf-8")
        if spec["type"] == "properties":
            text = patch_properties(text, spec["set"])
        elif spec["type"] == "json":
            data = json.loads(text)
            data.update(spec["set"])
            text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        elif spec["type"] == "toml":
            text = patch_toml(text, spec["set"])
        (OUT / name).write_text(text, encoding="utf-8")
        print(f"  {name}: {len(spec['set'])} 项")


if __name__ == "__main__":
    main()
