"""osm2mc：OpenStreetMap 快照 → Minecraft Java 1.21.8 存档（832 格高，给航拍用）。"""

DATA_VERSION = 4440      # 1.21.8，见 README「已查证」
MIN_Y = -64
HEIGHT = 832             # 与 datapack/osm2mc_height 一致，最高方块 y=767
MAX_Y = MIN_Y + HEIGHT - 1
GROUND_Y = 63            # 地表方块；玩家站在 y=64
WATER_TOP_Y = 62         # 水体顶层方块（表面 63）
