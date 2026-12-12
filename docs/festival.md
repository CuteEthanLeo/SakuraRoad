# 节日玩法数据包 sakura_festival

数据包由 `festival/` 生成，输入两份文件：
- 地图生成器写出的 `out/map/festival.json`，格式见 [festival-schema.md](festival-schema.md)；
- 车包生成的 `carpacks/sakura_cars/catalog.json`（找不到时用 `festival/catalog_fallback.json`）。

目标版本 Minecraft 26.3，数据包格式 121。命名空间是 `sakura`，所有计分项以 `sk.` 开头。

## 生成与集成（最终烘焙时）

```powershell
# 1. 生成数据包和烘焙命令（输出可复现）
.venv/Scripts/python -m festival.build --festival out/map/festival.json
#    → pack/datapacks/sakura_festival/        数据包
#    → out/festival/bake_commands.txt         放实体、gamerule、出生点、世界边界
# 2. 把数据包放进待烘焙的世界（26.3 会自动启用 world/datapacks 下新出现的包）
Copy-Item -Recurse pack/datapacks/sakura_festival <世界>/datapacks/
# 3. 烘焙时执行实体命令（不要再给 --labels 传同样的地名：festival.json 的 labels 已经在命令文件里）
.venv/Scripts/python tools/bake.py <世界> --out <输出> --area X0 Z0 X1 Z1 --commands out/festival/bake_commands.txt
# 4. 停服后写 Kuruma 赛道（只写环形赛）
.venv/Scripts/python -m festival.races out/map/festival.json <输出>
```

命令文件可以重复执行：它先 `kill @e[tag=sk.ent]` 清掉上次放的实体。数据包本身不写死任何世界数据，改了 festival.json 只要重新生成并替换 `datapacks/sakura_festival` 即可，玩家的进度都在计分板里，不会丢。

## 功能

| 功能 | 怎么做 | 验证 |
|---|---|---|
| 首次进服 | 冒险模式、分配玩家号、送起步车（价格 0）、给《樱途指南》、授予根进度、3 秒后弹欢迎 Dialog、出生点设在中心 | 服务端实测（假人） |
| 樱途菜单 | Dialog `sakura:menu`，同时挂在 `#minecraft:pause_screen_additions`（Esc 菜单里多一个「樱途菜单」按钮）和 `#minecraft:quick_actions` | 服务端实测（加载与显示），按钮点击需客户端 |
| 车库 | 动态 Dialog：已拥有的车可直接领，未解锁的显示价格，点了弹确认框，用积分解锁；节日中心的 `interaction` 实体右键也能打开 | 服务端实测（含右键实体） |
| 领车 | 在中心 96 格内 → 中心车位；在已发现地点范围内 → 该地点车位；否则就在脚下。`summon kurumamod:car{CarId}` 后 `ride` 进去；同一玩家之前领的车会被收回 | 服务端实测 |
| 快速旅行 | 中心、已发现地点、已发现赛事的起点。坐在车里传送时，到达后 10 tick 把上一台车在目的地重新领出来 | 服务端实测 |
| 地点发现 | 每 10 tick 检查，进入 radius 即发现，+500 积分、副标题提示 | 服务端实测 |
| 测速点 | 每 tick 用所乘车实体的水平位移算车速（26.3 新命令 `compute` + `context_float_provider`），进入门线判定盒时记速度；1/2/3 星首次达成分别 +500/+500/+1000 | 服务端实测（180 km/h 得 3 星） |
| 区间测速 | a 门到 b 门的直线距离 ÷ 用时；规则同上 | 服务端实测 |
| 危险标志 | 过起跳判定盒后待飞（2 秒内不离地就作废），车下 0.7 格和 1.7 格都是空气算离地，落地时算离地点到落地点的水平距离 | 服务端实测（用矿车模拟，见「测试」） |
| 达摩 | 碰到即收集（5×5×5 盒），每个 +1000，全收集 +20000；外观是面向玩家的红色方块 + 白脸 + 金色「福」字（展示实体） | 服务端实测 |
| 赛事 | 开到起点牌下停稳 2 秒 → 3-2-1 倒数（抢跑取消）→ 依次通过门；下一个门用只给本人看的光柱标出；actionbar 显示 CP / 圈数 / 用时；完赛按 tick 计时，首次奖励全额、之后 1/5、刷新纪录再 +1/10 | 服务端实测（冲刺赛 + 2 圈环形赛） |
| Kuruma 赛道 | 环形赛另外写进 `race.dat`，可以用 K 键的比赛大厅联机比赛、计时赛、幽灵车 | 服务端实测（`kuruma-admin course list`） |
| 成就 | 进度页「樱途」：钥匙到手、被拍到了、三星车手、区间达人、起飞、冲线、赛事全制霸、达摩系列、走遍樱途、收藏家、十万积分 | 服务端实测（授予） |
| 展示车 | 中心展示车位每 5 秒检查一次，被 Kuruma 的「无人车 10 分钟回收」清掉后自动补回；有人坐上去会被请下车 | 服务端实测 |
| 世界规则 | 和平、冒险为默认模式、无摔落 / 溺水伤害、死亡不掉落、关巡逻 / 幻翼 / 流浪商人、不显示命令反馈（否则每次点按钮都会刷一行 trigger） | 烘焙命令里执行 |

## 命名

**计分项**
- 积分与计数：`sk.cr` 积分，`sk.crt` 累计积分；`sk.ndar` / `sk.nloc` / `sk.nstar` / `sk.nrace` / `sk.ncar` 分别是达摩、地点、星、完成赛事、拥有车辆的数量。
- 玩家与驾驶：
  - `sk.pid` 玩家号；`sk.own` 记在车实体上，表示主人的玩家号。
  - `sk.x` `sk.z` `sk.px` `sk.pz` `sk.dx` `sk.dz` 是位置和每 tick 位移，单位毫米。
  - `sk.spd` 是车速，单位 km/h×10。
  - `sk.in` 表示本 tick 在车里，`sk.wasin` 表示上 tick 在车里。
- 判定去重：`sk.lt`、`sk.lzg`、`sk.ljp` 记录上 tick 所在的测速点、区间门、起跳盒。
- 区间与飞跃：
  - `sk.zid` `sk.zt` 是当前区间和已用 tick。
  - `sk.jid` `sk.jst` `sk.jt` `sk.jx` `sk.jz` `sk.ddx` `sk.ddz` 记录飞跃状态和起跳点。
- 赛事：
  - `sk.rid` 赛事序号；`sk.rst` 状态（1 在起点区，2 倒数，3 比赛中）。
  - `sk.rg` 下一个门，`sk.rlap` 圈数，`sk.rt` 用时（tick），`sk.rcd` 倒数。
  - `sk.still` 停稳计时，`sk.rzone` 所在起点区，`sk.away` 离车计时。
- 其他状态：`sk.lastcar` 上次领的车，`sk.spawnw` 传送后延迟领车，`sk.welcome` 欢迎页延迟，`sk.left` 离开游戏统计（用来识别重新进服）。
- 每个元素各占两个计分项：
  - 测速点：`sk.t.<id>` 最佳 km/h，`sk.ts.<id>` 星级。
  - 区间测速：`sk.z.<id>`、`sk.zs.<id>`。
  - 危险标志：`sk.j.<id>` 最佳距离（分米），`sk.js.<id>` 星级。
  - 赛事：`sk.r.<id>` 最佳用时（tick），`sk.rc.<id>` 完成次数。
- 触发器（玩家可用 `/trigger`，界面按钮都走这些）：
  - `sk.menu`：1 菜单、2 车库、3 旅行、4 赛事、5 进度、6 指南书、8 放弃赛事、9 收车。
  - `sk.car`：领第 i 台车。`sk.buy` / `sk.buyok`：询问 / 确认解锁第 i 台车。
  - `sk.go`：1 回中心，100+i 去第 i 个地点，200+i 去第 i 场赛事起点。
- 系统用：`sk.t`、`sk.tmp`、`sk.const`。

**玩家标签**：`sk.joined`；`sk.c.<命名空间>.<车>` 已拥有的车；`sk.l.<id>` 已发现地点；`sk.rd.<id>` 已发现赛事；`sk.d.<id>` 已收集达摩。

**实体标签**：`sk.ent` 是烘焙命令放的所有实体；`sk.garage` 车库交互；`sk.show` 展示车；`sk.car` 玩家领的车；`sk.daruma` / `sk.dar.<id>` 达摩。

**storage**：`sakura:ui` 拼界面，`sakura:tmp` 放临时数据，`sakura:data` 存版本号。

## Kuruma 2.2.0 的赛事机制（javap 查证）

- 存档：`dimensions/minecraft/overworld/data/kurumamod/race.dat`，是 gzip 压缩的 NBT：
  `{DataVersion, data:{Courses:[{Name, Laps, Lines:[{AX,AZ,BX,BZ,YMin,YMax,FX,FZ}]}], Best:[…]}}`。
- `Lines[0]` 是起终点线，其后是按顺序的检查点，最多 32 个；赛道最多 256 条，名字最多 32 字。
- 线段由 `CourseLine.from(x,y,z,yaw,width,height)` 生成：
  - 两端在路中心左右各 width/2 处；
  - Y 范围是 [y-2, y+height]；
  - 前进方向 (FX,FZ) = (-sin yaw, cos yaw)，只有沿这个方向越线才算数。
- 一圈的判定：越过起终点线 → 依次通过所有检查点 → 再越过起终点线；一圈至少 3 秒。所以 **Kuruma 的赛道只能是绕圈的**。
- 两种玩法：
  - **计时赛**：任何玩家开车越过任一赛道的起终点线就自动开始计时，最佳圈速记在 `Best` 里。
  - **比赛**：有人按 K 选赛道举办，其他人按 K 报名，主办者发车，信号灯倒数。
- Kuruma 没有提供给数据包的完赛事件（没有统计、进度或命令输出可以监听），所以无法直接给「Kuruma 比赛」发奖励。
- 本包的处理：
  - 积分和奖励全部由数据包自己的赛事流程计时和判定（上面「赛事」一行），冲刺赛和环形赛都支持。
  - 环形赛另外写进 `race.dat`，玩家也可以用 K 键和朋友联机比赛。这部分只有 Kuruma 自己的排名，不发积分。

## 快捷操作键（quick_actions）

- 26.3 有一个「快捷操作」键（`key.quickActions`），按下会打开 `#minecraft:quick_actions` 里的 Dialog；标签里只有一个 Dialog 时直接打开它。本包已把 `sakura:menu` 放进这个标签。
- 这个键原版默认是 G，和 Kuruma 的调校键 G 冲突，所以 `pack/options.txt` 里把它解绑了。
- 核对了测试实例里所有已绑定的键：
  - Kuruma 占用 G H J K L V R F，还有 PgUp、PgDn、空格、Shift；
  - JourneyMap 占用 B、N（全屏地图里）、M、`[`、`\`、`-`、`=`；
  - Zoomify 占用 C；Freecam 占用 F4；Iris 占用 I。
  - **Z 没有被任何模组占用**。
- 已采用：`pack/options.txt` 里 `key_key.quickActions:key.keyboard.z`，菜单和指南里写的是「按 Z 键」。

## 测试

```powershell
.venv/Scripts/python -m pytest tests/test_festival.py      # 静态检查：可复现、JSON 合法、函数引用 / 计分项 / 括号 / 宏行
# 服务端集成测试：阶段 0 测试场 + Fabric 26.3 + Kuruma + 车包 + Carpet 假人（只在测试服里用，不随包分发）
.venv/Scripts/python -m festival.build --festival festival/test_festival.json --out out/festival/test/sakura_festival --commands out/festival/test/bake_commands.txt
.venv/Scripts/python -m festival.servertest festival/server_test_script.txt --datapack out/festival/test/sakura_festival --datapack festival/testdata/sakura_test --race-dat festival/test_festival.json --report out/festival/test/server_report.json
```

- 服务端测试用 `tools/server/run-festival/`（端口 25601，内存 3G）。Carpet 26.3 放在 `tools/server/test-mods/`，sha512 已对照 Modrinth 校验。
- 假人 `Tester` 依次测试：
  - 首次进服、各个界面、领车 / 换车、解锁新车；
  - 180 km/h 冲刺赛（顺带测速点和区间测速）、模拟飞跃、2 圈环形赛、放弃赛事；
  - 达摩、地点发现、快速旅行（徒步和带车两种）；
  - 展示车补回、展示车不能乘坐、右键车库实体、重新进服。
- 车速用测试数据包 `festival/testdata/sakura_test` 每 tick 传送车辆来模拟。
- 飞跃没法用 Kuruma 车模拟：服务端上被 `/tp` 抬高的 Kuruma 车在同一 tick 就被按回地面（真玩家开车时位置由 Kuruma 的物理决定，不受影响）。所以测试包把 `sakura:in_car` 覆盖成「Kuruma 车或矿车」，用原版矿车按住前进、抬高 9 格再落下来测。
- `tools/bake.py` 没有改：测试需要的 Carpet 由 `festival/servertest.py` 自己拷进测试服的 mods。
- 判定标准：回复里不能有报错，所有 `#expect` 都要满足，服务端日志里没有和数据包相关的 WARN 或 ERROR。

## 已知限制

- Dialog 按钮的点击、Esc 菜单里的入口、标题和副标题的显示效果需要真客户端确认；服务端只能验证 Dialog 能解析、能发出去。
- 测速和飞跃依据的是车实体的位移。车被别的方式传送时（例如管理员 /tp）不会误判：单 tick 超过 600 km/h 的位移按 0 处理。但碰到地形突然掉落时，也会触发「离地」。
- 区间测速的距离按两门的直线距离计算，所以区间应放在比较直的路段上。
- 达摩是公共实体：一个玩家收集后，其他人仍能看到；对已收集的玩家，碰到它不会再有反应。
