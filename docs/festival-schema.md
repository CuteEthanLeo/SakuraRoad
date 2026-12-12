# festival.json：地图生成器 → 玩法数据包的接口

地图生成器（`mapgen/`）在生成全岛时写出 `out/map/festival.json`，玩法数据包生成器（`festival/`）只读这个文件，不读地图本身。
坐标一律是 26.3 世界里的方块坐标（整数，`y` 是路面方块上面那一格，即车/人站的位置）。`yaw` 用 Minecraft 约定：0 = 朝南(+Z)，90 = 朝西(-X)，180/-180 = 朝北，-90 = 朝东。

```jsonc
{
  "version": 1,
  "world": {
    "spawn": [x, y, z, yaw],            // 世界出生点（= 节日中心广场）
    "border": {"center": [0, 0], "size": 10200}
  },
  "hub": {
    "name": "樱途节日中心",
    "spawn": [x, y, z, yaw],            // 回中心传送点
    "garage": [x, y, z],                // 车库交互点（数据包在这里放 interaction + 文字）
    "car_spawn": [x, y, z, yaw],        // 在中心领车时车出现的位置
    "showroom": [[x, y, z, yaw], ...]   // 展示车位（静态展示，玩家不能开走）
  },
  "locations": [                        // 快速旅行点：玩家进入 radius 即「发现」，之后可在车库菜单传送
    {"id": "shinjuku", "name": "新宿", "pos": [x, y, z], "yaw": 0, "radius": 80, "car_spawn": [x, y, z, yaw]}
  ],
  "speed_traps": [                      // 测速点：pos = 路中心，yaw = 车流方向，门线垂直于 yaw，宽 width
    {"id": "st01", "name": "湾岸测速", "pos": [x, y, z], "yaw": -90, "width": 16, "stars_kmh": [120, 160, 200]}
  ],
  "speed_zones": [                      // 区间测速：从 a 门到 b 门的平均速度
    {"id": "sz01", "name": "富士见区间", "a": {"pos": [x, y, z], "yaw": 0, "width": 12},
     "b": {"pos": [x, y, z], "yaw": 0, "width": 12}, "stars_kmh": [100, 130, 160]}
  ],
  "danger_signs": [                     // 飞跃：pos = 起跳坡顶中心，yaw = 起跳方向
    {"id": "ds01", "name": "稻田飞跃", "pos": [x, y, z], "yaw": 0, "width": 8, "stars_m": [40, 70, 100]}
  ],
  "daruma": [                           // 达摩收集品（悬空，玩家/车碰到即收集）
    {"id": "d01", "pos": [x, y, z], "hint": "神社鸟居下"}
  ],
  "races": [
    {"id": "r01", "name": "湾岸夜行", "type": "street",   // street | road | touge | rally | circuit | offroad | drag
     "laps": 1, "reward": 3000,
     "start": [x, y, z, yaw],                          // 发车点（第一辆车的位置）
     "gates": [ {"pos": [x, y, z], "yaw": 0, "width": 14}, ... ]  // 依次通过；非环形赛最后一个是终点；环形赛第一个是起终点线
    }
  ],
  "labels": [ {"pos": [x, y, z], "text": "新宿", "scale": 3.0} ]  // 地名浮空字（bake 时摆 text_display）
}
```

约定：
- 地图生成器保证每个 `pos` 下方是实心方块，上方至少 3 格空气。
- `races[].gates` 的 `pos` 在路中心，`width` 覆盖整条路面（含路肩）。
- 列表里的 `id` 在各自列表内唯一，只用 `[a-z0-9_]`。
- 新增字段只加不改；数据包生成器遇到不认识的字段直接忽略。

测试用：`festival/test_festival.json` 是放在阶段 0 测试场（`mapgen/testtrack.py`）上的同格式样例。
