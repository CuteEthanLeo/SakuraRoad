"""level.dat（超平坦、创造、和平、夜晚、gamerule）与高度数据包。字段按本机 1.21.8 存档实物核对过。"""
from __future__ import annotations

import gzip
import io
import shutil
from pathlib import Path

from nbtlib import Byte, Compound, Double, Float, Int, List, Long, String

from . import DATA_VERSION
from .anvil import nbt_bytes
from .config import ROOT

DATAPACK = ROOT / "datapack" / "osm2mc_height"
DATAPACK_ID = "file/osm2mc_height"

GAME_RULES = {
    # SPEC「世界设置」
    "randomTickSpeed": "0", "doMobSpawning": "false", "doDaylightCycle": "false",
    "doWeatherCycle": "false", "doFireTick": "false", "mobGriefing": "false",
    # 第 0 步确认追加
    "spawnRadius": "0", "doTraderSpawning": "false", "doPatrolSpawning": "false",
}
NIGHT = 18000  # SPEC：默认夜晚，方便验收夜景


def level_dat(name: str, seed: int, spawn: tuple[int, int, int], blocks: dict) -> bytes:
    w = blocks["world"]
    flat = Compound({
        "type": String("minecraft:flat"),
        "settings": Compound({
            "biome": String(w["biome"]),
            "features": Byte(0), "lakes": Byte(0),
            "layers": List[Compound]([  # 从 min_y=-64 往上：1 + 126 + 1 → 草方块顶在 y=63
                Compound({"block": String(w["bedrock"].split("[")[0]), "height": Int(1)}),
                Compound({"block": String(w["stone"].split("[")[0]), "height": Int(126)}),
                Compound({"block": String(w["grass"].split("[")[0]), "height": Int(1)}),
            ]),
            "structure_overrides": List[String]([]),
        }),
    })
    dimensions = Compound({  # 下界/末地照抄 1.21.8 jar 里的 world_preset/flat.json
        "minecraft:overworld": Compound({"type": String("minecraft:overworld"), "generator": flat}),
        "minecraft:the_nether": Compound({"type": String("minecraft:the_nether"), "generator": Compound({
            "type": String("minecraft:noise"), "settings": String("minecraft:nether"),
            "biome_source": Compound({"type": String("minecraft:multi_noise"), "preset": String("minecraft:nether")})})}),
        "minecraft:the_end": Compound({"type": String("minecraft:the_end"), "generator": Compound({
            "type": String("minecraft:noise"), "settings": String("minecraft:end"),
            "biome_source": Compound({"type": String("minecraft:the_end")})})}),
    })
    data = Compound({
        "DataVersion": Int(DATA_VERSION), "version": Int(19133),
        "Version": Compound({"Id": Int(DATA_VERSION), "Name": String("1.21.8"), "Series": String("main"), "Snapshot": Byte(0)}),
        "LevelName": String(name),
        "GameType": Int(1), "Difficulty": Byte(0), "DifficultyLocked": Byte(0), "hardcore": Byte(0),
        "allowCommands": Byte(1), "initialized": Byte(1), "WasModded": Byte(0),
        "SpawnX": Int(spawn[0]), "SpawnY": Int(spawn[1]), "SpawnZ": Int(spawn[2]), "SpawnAngle": Float(0),
        "Time": Long(0), "DayTime": Long(NIGHT), "LastPlayed": Long(0),
        "raining": Byte(0), "rainTime": Int(0), "thundering": Byte(0), "thunderTime": Int(0), "clearWeatherTime": Int(0),
        "GameRules": Compound({k: String(v) for k, v in GAME_RULES.items()}),
        "DataPacks": Compound({
            "Enabled": List[String]([String("vanilla"), String(DATAPACK_ID)]),
            "Disabled": List[String]([String(p) for p in ("minecart_improvements", "redstone_experiments", "trade_rebalance")]),
        }),
        "WorldGenSettings": Compound({"seed": Long(seed), "generate_features": Byte(0), "bonus_chest": Byte(0), "dimensions": dimensions}),
        "BorderCenterX": Double(0), "BorderCenterZ": Double(0), "BorderSize": Double(59999968.0),
        "BorderSafeZone": Double(5), "BorderWarningBlocks": Double(5), "BorderWarningTime": Double(15),
        "BorderSizeLerpTarget": Double(59999968.0), "BorderSizeLerpTime": Long(0), "BorderDamagePerBlock": Double(0.2),
        "WanderingTraderSpawnChance": Int(25), "WanderingTraderSpawnDelay": Int(24000),
        "ScheduledEvents": List[Compound]([]), "CustomBossEvents": Compound(),
        # 缺这个键时服务端会打 "key missing: DragonFight" 错误日志
        "DragonFight": Compound({"NeedsStateScanning": Byte(1), "DragonKilled": Byte(0), "PreviouslyKilled": Byte(0),
                                 "Gateways": List[Int]([Int(i) for i in range(20)])}),
    })
    out = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=0) as gz:  # mtime=0 才能逐字节复现
        gz.write(nbt_bytes(Compound({"Data": data})))
    return out.getvalue()


def write_skeleton(world: Path, level: bytes) -> None:
    (world / "region").mkdir(parents=True, exist_ok=True)
    shutil.copytree(DATAPACK, world / "datapacks" / DATAPACK.name)
    (world / "level.dat").write_bytes(level)
