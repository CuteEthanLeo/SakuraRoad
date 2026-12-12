"""樱途节日玩法：从 festival.json + catalog.json 生成数据包 sakura_festival、烘焙命令和 Kuruma 赛道数据。

入口：
  .venv/Scripts/python -m festival.build  --festival out/map/festival.json
  .venv/Scripts/python -m festival.races  out/map/festival.json <已烘焙的世界>
接口说明见 docs/festival-schema.md，功能与命名见 docs/festival.md。
"""
