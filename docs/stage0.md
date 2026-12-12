# 阶段 0 报告：查证、版本锁定、世界格式管线与驾驶测试图（2026-12-11）

## 结论

1. **版本**：Minecraft 26.3 + Fabric Loader 0.20.1 + Java 25。42 个模组和光影已按 Modrinth 锁定，全部下载并通过 sha512 校验，明细见 [`versions.md`](../versions.md)。
2. **世界格式管线跑通**：生成器写 1.21.8 格式 → `tools/bake.py` 用 Fabric 26.3 服务端 `--forceUpgrade` 加 Chunky 预加载 → 得到 26.3 原生存档。
   - 区块 DataVersion 为 5023，`isLightOn=1`，光照已烘焙，方块逐格比对无误。
   - 测试图共 2310 个区块：生成 1.4 s，升级 2 s，预加载 4 s。
3. **客户端冒烟通过**：在 PCL 新建版本「樱途测试」，离线启动后直接进入测试图。
   - Kuruma 和 Iris 的 Complementary 光影都正常工作。
   - 没有模组冲突，也没有崩溃。
4. **一处更正**：Kuruma 官方 Basic Car Pack（911、普拉多）**不能随包分发**。
   - 它的说明写着「All rights reserved. Do not redistribute.」。
   - 整合包的车辆因此改为 Kuruma 自带的 S15 加我们的原创车包。官方车包只在说明里引导玩家自己下载（可选）。
   - Example Car Pack 写的是「Free to use… no credit or permission needed」，阶段 2 用它当模板。
5. **好消息**：Kuruma 2.2.0 本身已带完整简体中文（1151 条，0 条缺失），不需要再汉化。

## 已核对的 26.3 事实（会影响后续实现）

| 项 | 结果 | 影响 |
|---|---|---|
| 世界高度 | 原版 -64~319 | 不加自定义维度，富士山顶按约 y=300–315 设计 |
| 存档目录 | 主世界在 `dimensions/minecraft/overworld/{region,entities,data}` | 烘焙和检查工具已适配 |
| 区块调色板 | 字符串，或 `{id, properties}` | 读取工具已兼容 |
| gamerule | 改成 snake_case（`advance_time`、`spawn_mobs`…），旧名会被自动改名 | 烘焙时用新名设置 |
| `can_place_on` | `kurumamod:car[can_place_on={blocks:[...]}]` 在 26.3 服务端实测可用 | 冒险模式发车方案可行，待你在客户端确认能放车 |
| Kuruma 赛事命令 | 服务端已注册 `kuruma-admin course …` | 赛事可以预置 |
| Dialog 注册表 | 存在 | 车库和传送菜单可以用 Dialog 做 |
| options.txt | 必须带 `version:5023` | 已写进 `pack/options.txt` |

## 测试实例

- **位置**：PCL 版本「**樱途测试**」，目录 `D:\PCL\.minecraft\versions\樱途测试`，版本隔离与「26.3生存」相同。
- **模组**：只装了驾驶测试需要的 11 个：fabric-api、kuruma、sodium、lithium、ferritecore、iris、modmenu、placeholder-api、immediatelyfast、entityculling、dynamic-fps。
- **光影**：Complementary Reimagined r5.10.1，默认开启，按 I 打开光影选择界面。
- **键位**：Iris 的 K 和 R 已解绑，避免和 Kuruma 的「K 赛事」「R 升挡」冲突。
- **存档**：「樱途 阶段0 驾驶测试」（创造模式、正午、晴天、不刷怪）。
- **已知但无害的问题**：
  - 第一次启动时 options.txt 还没有 `version` 行，所以这次界面是英文。我挂了一个后台脚本，你关掉游戏后会自动把语言改成中文，下次再从 PCL 启动就正常了。
  - Complementary 有一条 `inIceCaves` 自定义 uniform 解析失败（26.3 没有这个生物群系变量），只是一条警告，光影正常运行。

## 测试图内容

见 [`img/stage0-topdown.png`](img/stage0-topdown.png)。在灰色停车坪放车，往东（+X）开。每条道路起点都有中文浮空标签。

![俯视图](img/stage0-topdown.png)

| 区域 | 位置 | 测什么 |
|---|---|---|
| 8 条坡道（升 12 格再降回） | z=0…168，每条间隔 24 | 3 / 6 / 10 / 15 / 20% 坡（半砖过渡）；10% 只用整块的对照道；8% 灰色沥青；8% 深板岩加黄色中线 |
| 路面条 | z≈210 | 柏油 → 砂石 → 粗泥土 → 沙地 → 雪地 → 冰面，各 105 格，看 Kuruma 的抓地变化 |
| 绕圈场 | 中心 (150, 310)，半径 50 | 漂移；外圈红白地毯就是 Kuruma 的路缘石 |
| 隧道 + 高架 | z=430 | 山体隧道（橙色墙灯）；8% 匝道上 14 格高架；护栏三选一；路灯两种（白光海晶灯 / 暖光灯笼） |

## 请你试驾后告诉我（这些决定会写进全图的道路算法）

1. **最大坡度**：哪个坡度开起来还舒服？3 / 6 / 10 / 15 / 20% 里选一个当山路上限，高速公路我按更缓的来做。
2. **半砖 vs 整块**：10% 两条对比，半砖过渡是否明显更顺？
3. **路面颜色**：选一种。
   - 黑：磨制黑石，第 1–6 条和其他区域；
   - 灰：磨制安山岩，第 7 条；
   - 深板岩，第 8 条。
4. **护栏**：A 闪长岩墙 / B 铁栏杆 / C 安山岩墙，选一种。**路灯**：白光 / 暖光，选一种。
5. **体验**：
   - 下雨（`/weather rain`）时，路面是否打滑、隧道里是否干燥；
   - 夜里（`/time set night`）车灯配光影的效果；
   - 有没有哪里卡车或颠簸异常。
6. **冒险模式发车（可选）**：
   1. 执行 `/gamemode adventure`。
   2. 执行 `/give @s kurumamod:car[can_place_on={blocks:["minecraft:polished_blackstone","minecraft:polished_andesite"]}]`。
   3. 看能否把车放到路面上、上车、开走。

## 产物与工具

| 路径 | 内容 |
|---|---|
| `pack/pack.toml`、`pack/pack.lock.json` | 模组清单与锁文件 |
| `pack/options.txt` | 默认语言和键位（会持续补充） |
| `tools/pack.py` | 锁版本（自动补依赖、查不兼容）、下载校验、装实例、合并 options |
| `tools/bake.py` | 26.3 服务端升级、烘焙光照、写标签和命令 |
| `tools/render_map.py` | 离线俯视图，1.21.8 和 26.3 存档都能读 |
| `tools/launch_client.py` | 离线启动 PCL 实例做冒烟测试 |
| `mapgen/` | 生成器：`anvil.py`（复用 osm2mc）、`canvas.py`、`level.py`、`road.py`、`testtrack.py` |
| `tests/test_stage0.py` | 可复现性检查和坡道半格检查，2 个测试全部通过 |
| `out/stage0/` | 测试图的原始存档和烘焙后存档（不进 git） |
