"""level.dat（1.21.8 格式，由 26.3 首次加载时升级）。

字段沿用 osm2mc/level.py（已按 1.21.8 存档实物核对）。gamerule 在这里只写 1.21.8 的旧名；
26.3 改成了 snake_case（advance_time、spawn_mobs……），烘焙时用 26.3 的命令再设一遍，不依赖 DFU 改名。
"""
from __future__ import annotations

import gzip
import io
from pathlib import Path

from nbtlib import Byte, Compound, Double, Float, Int, List, Long, String

from . import DATA_VERSION
from .anvil import nbt_bytes


def level_dat(name: str, seed: int, spawn: tuple[int, int, int], *, game_type: int = 1, day_time: int = 6000,
              surface: str = "minecraft:grass_block", biome: str = "minecraft:plains",
              layers: list[tuple[str, int]] | None = None, spawn_angle: float = -90.0) -> bytes:
    flat = Compound({
        "type": String("minecraft:flat"),
        "settings": Compound({
            "biome": String(biome), "features": Byte(0), "lakes": Byte(0),
            "layers": List[Compound]([  # 从 min_y=-64 往上；默认 1 + 126 + 1 → 地表在 y=63
                Compound({"block": String(b), "height": Int(h)})
                for b, h in (layers or [("minecraft:bedrock", 1), ("minecraft:stone", 126), (surface, 1)])
            ]),
            "structure_overrides": List[String]([]),
        }),
    })
    dimensions = Compound({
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
        "GameType": Int(game_type), "Difficulty": Byte(0), "DifficultyLocked": Byte(0), "hardcore": Byte(0),
        "allowCommands": Byte(1), "initialized": Byte(1), "WasModded": Byte(0),
        "SpawnX": Int(spawn[0]), "SpawnY": Int(spawn[1]), "SpawnZ": Int(spawn[2]), "SpawnAngle": Float(spawn_angle),
        "Time": Long(0), "DayTime": Long(day_time), "LastPlayed": Long(0),
        "raining": Byte(0), "rainTime": Int(0), "thundering": Byte(0), "thunderTime": Int(0), "clearWeatherTime": Int(0),
        "GameRules": Compound({k: String(v) for k, v in {
            "doMobSpawning": "false", "doTraderSpawning": "false", "doPatrolSpawning": "false",
            "doFireTick": "false", "mobGriefing": "false", "spawnRadius": "0", "doInsomnia": "false",
        }.items()}),
        "DataPacks": Compound({
            "Enabled": List[String]([String("vanilla")]),
            "Disabled": List[String]([String(p) for p in ("minecart_improvements", "redstone_experiments", "trade_rebalance")]),
        }),
        "WorldGenSettings": Compound({"seed": Long(seed), "generate_features": Byte(0), "bonus_chest": Byte(0), "dimensions": dimensions}),
        "BorderCenterX": Double(0), "BorderCenterZ": Double(0), "BorderSize": Double(59999968.0),
        "BorderSafeZone": Double(5), "BorderWarningBlocks": Double(5), "BorderWarningTime": Double(15),
        "BorderSizeLerpTarget": Double(59999968.0), "BorderSizeLerpTime": Long(0), "BorderDamagePerBlock": Double(0.2),
        "WanderingTraderSpawnChance": Int(25), "WanderingTraderSpawnDelay": Int(24000),
        "ScheduledEvents": List[Compound]([]), "CustomBossEvents": Compound(),
        "DragonFight": Compound({"NeedsStateScanning": Byte(1), "DragonKilled": Byte(0), "PreviouslyKilled": Byte(0),
                                 "Gateways": List[Int]([Int(i) for i in range(20)])}),
    })
    out = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=0) as gz:
        gz.write(nbt_bytes(Compound({"Data": data})))
    return out.getvalue()


def write_level(world: Path, blob: bytes) -> None:
    world.mkdir(parents=True, exist_ok=True)
    (world / "level.dat").write_bytes(blob)
