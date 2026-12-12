# 阶段 5：烘焙、发布与验收

## 流水线

```powershell
.venv\Scripts\python -m mapgen.island.world --workers 12   # 1. 生成全岛（1.21.8 格式）→ out/map
.venv\Scripts\python tools\release.py bake                 # 2. 数据包 → 拷世界 → 26.3 升级 + Chunky 烘焙光照 → 摆实体 → 写 Kuruma 赛道
.venv\Scripts\python tools\release.py pack                 # 3. full / lite mrpack + 服务端包
```

`release.py bake` 依次做：

1. `python -m festival.build --festival out/map/festival.json`：生成 `pack/datapacks/sakura_festival/` 和实体命令文件。
2. 把 `out/map/SakuraRoad` 拷到 `out/release/SakuraRoad-src`，数据包放进 `datapacks/`。
3. `tools/bake.py --existing-only`：只给已有 region 文件覆盖的范围跑 Chunky（按行合并成矩形），远海不生成；服务端只装 fabric-api、kuruma、chunky、lithium、ferrite-core。
4. 控制台依次执行发布用 gamerule（关怪物、开昼夜和天气、死亡不掉落、立即重生……）和数据包的实体命令（车库、展示车、达摩、地名浮空字、出生点、世界边界）。
5. 停服后 `python -m festival.races` 写 `race.dat`（绕圈赛事：樱途赛道 GP、新宿环状、富士御中道拉力）。
6. 存档名改为「樱途 SAKURA ROAD」，删掉 `session.lock`、`level.dat_old`。

`release.py pack`：

- `dist/SakuraRoad-1.0.0-lite.mrpack`、`-full.mrpack`：模组和光影只写 Modrinth 地址 + 哈希；overrides 里是配置、资源包、原创车包、`options.txt`，完整版另含存档。区块文件已经压过，用 STORED 直接存。
- `dist/SakuraRoad-1.0.0-server.zip`：`world/`、`server.properties`（冒险模式、和平、离线关闭）、Fabric 服务端启动器、原创车包、`mods.tsv` + `install-mods.ps1/.sh`（从 Modrinth 下载并核对 SHA-512，不转载模组）、`start.bat/.sh`、`eula.txt`（默认 false，需要服主自己同意）、中文说明。

## 产物（2026-12-12）

| 文件 | 大小 | SHA-256 |
|---|---|---|
| `SakuraRoad-1.0.0-full.mrpack` | 1232.5 MB | 见 `dist/SHA256SUMS.txt` |
| `SakuraRoad-1.0.0-lite.mrpack` | 1.3 MB | 同上 |
| `SakuraRoad-1.0.0-server.zip` | 1232 MB | 同上 |

## 烘焙统计

- 生成：261 个 region、228,614 个区块（未烘焙 939 MB），12 进程约 4.5 分钟。
- 烘焙：26.3 服务端 `--forceUpgrade` 约 3 分钟（约 1500 区块/秒），Chunky 20 个行矩形约 4.5 分钟，总计约 8.5 分钟；服务端日志除 Windows 性能计数器提示外没有 ERROR，297 条实体/规则命令全部无报错。
- 烘焙后存档 1.5 GB（DataVersion 5023，`isLightOn=1`，高度图齐全）。

## 验收

1. **测试**：`pytest tests` 18 项全过（车包 3、玩法数据包 8、全岛生成器 5、阶段 0 2）。
2. **像启动器一样安装**：`tools/pack.py verify-mrpack` 把完整版装进全新的 PCL 版本「樱途1.0.0」：36 个模组/光影从 Modrinth 地址下载并核对 SHA-512，613 个 overrides 文件。
3. **客户端冒烟**：客户端日志里 7 种车、32 个部件全部加载，数据包与资源包启用，只有离线测试必然出现的正版验证/Realms 报错。
4. **服务端 + 客户端联机**：`tools/photo_server.py` 开烘焙好的世界，客户端直连后由控制台遥控取景：
   - 首次进入弹出欢迎页（见 `docs/img/release-welcome.jpg`），Esc 菜单出现「樱途菜单」按钮；
   - 节日中心、首都高高架（白天/夜景）、关东平原、富士山都检查过，截图在 `docs/img/release-*.jpg`。

## 验收中发现并修掉的问题

| 问题 | 原因 | 修法 |
|---|---|---|
| 单人首次进图死在地底（y = -63「在墙里窒息」） | 26.3 单人新玩家偶尔被放到出生柱最底部 | 数据包首次进入直接传送到广场；玩家掉到 y < -14 时自动送回中心 |
| 联机服进不去「You are not white-listed」 | 26.3 服务端 `white-list` 默认是 true | 服务端包的 `server.properties` 明确写 `white-list=false` |
| 富士山看着像缓丘 | 水平 1:12 + 指数 1.2 太平 | 改为水平 1:16、指数 1.4，从五湖看山顶仰角约 15° |
| 节日广场 300×260 太空旷、中心区没有树 | 布局过大 | 广场缩到 180×150，加摊位街、灯笼串、喷泉、花坛、停车场；中心区按 30% 密度种樱花和阔叶树 |
| 欢迎页文字挤成一团 | 一段长文本居中换行 | 拆成 4 段、加宽 |

## 已知限制

- 后台截图无法给游戏发键鼠，所以**实际驾驶手感、赛事完整流程（发车倒数→检查点→完赛奖励）只在服务端用假人验证过**，没有真人开车跑一遍；新车的座位位置、迅雷部件显隐也需要真人确认。
- 富士山远景依赖 Distant Horizons 逐步生成 LOD，刚传送过去的几十秒里能看到区块边缘的断面。
- 赛道、新宿环状等写进 Kuruma 赛道表的路线最多 32 个检查点，长路线会被均匀抽样。
