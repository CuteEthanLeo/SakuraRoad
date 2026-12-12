"""樱途 SAKURA ROAD 地图生成器。

生成器写 1.21.8 格式（DataVersion 4440，osm2mc 已在 Paper 上验证过），再由 tools/bake.py 用 26.3 服务端
--forceUpgrade + Chunky 预加载，让 DFU 升级到 26.3（DataVersion 5023）并烘焙光照。
世界高度用原版 -64..319（26.3 的 dimension_type/overworld.json：min_y -64，height 384）。
"""

DATA_VERSION = 4440      # 1.21.8：生成器写出的格式
TARGET_DATA_VERSION = 5023  # 26.3：烘焙后的格式（26.3 jar 的 version.json world_version）
MIN_Y = -64
HEIGHT = 384
MAX_Y = MIN_Y + HEIGHT - 1   # 319
SEA_Y = 62               # 海面最上层水方块；水面在 63
GROUND_Y = 63            # 平地地表方块；玩家站在 y=64
