# 阶段 1 报告：可导入的整合包骨架（2026-12-11）

## 结论

- **打包**：`tools/pack.py mrpack` 能打出标准 Modrinth 整合包（`.mrpack`），PCL2、HMCL、Prism、Modrinth App 都能导入。
  - 模组只写 Modrinth CDN 下载地址和 sha512，不转载。
  - 36 个下载地址逐个 HEAD 检查过：全部 200，文件大小与清单一致。
- **安装和启动**：用 `verify-mrpack` 按启动器的方式，从包装进 PCL 测试实例「樱途测试」，再离线启动。
  - 标题画面、中文、资源包、光影、Distant Horizons 远景、JourneyMap 小地图都正常。
  - 日志里没有模组冲突，也没有崩溃。
- **道路规则**：按你的试驾结论写进了 [`docs/design-roads.md`](design-roads.md)：
  - 坡度上限 10%，高速公路 6%；
  - 半砖过渡、黑色路面、护栏 A（闪长岩墙）、暖光吊灯笼路灯。

## 产物

| 文件 | 内容 |
|---|---|
| `dist/SakuraRoad-0.1.0-dev.mrpack`（2.3 MB） | 整合包 + 「樱途 驾驶测试场」存档（就是阶段 0 的测试图），导入后可以直接开车 |
| `dist/SakuraRoad-0.1.0-lite.mrpack`（0.2 MB） | 只有整合包，不带存档 |

## 模组调整

| 变化 | 原因 |
|---|---|
| 去掉 **FancyMenu、Drippy Loading Screen**（连带依赖 Konkrete、Melody） | 标题画面改用资源包 `sakura_ui` 实现：原创 Logo、副标题「日本开放世界赛车整合包」、20 条中文标语。少 4 个模组，更稳 |
| 去掉 **c2me-fabric** | alpha 版。和 Distant Horizons 同开时，DH 报「高度图在非 DH 线程创建，可能卡顿」。我们的地图全部预生成，c2me 主要的世界生成加速用不上 |
| **Iris 保持 1.12.3**，不降级 | Kuruma 2.2.0 是对着 Iris 1.11.7 写的。Iris 1.12 下，Kuruma 读不到光影的中间画面，会改用自带的后备方式，把车灯叠到最终画面上，日志里只出一条提示，车灯照常工作。要降回 1.11.7，就得连带降级 Sodium、DH 等 5 个模组，不划算，等 Kuruma 跟进 |
| **sound-physics-remastered** 暂时保留（beta） | 日志里没有报错。隧道回声听起来值不值得留，请你实际听一下再决定 |

最终清单：34 个客户端模组 + 2 个光影，明细见 [`versions.md`](../versions.md)。

## 默认设置（`pack/options.txt`、`pack/config/`）

- **画面**：简体中文；视距 12，模拟距离 8，远处交给 Distant Horizons（LOD 半径 256 区块，约 4 km）；`graphicsPreset` 固定为 custom（不固定的话，游戏会把视距改回 16）。
- **光影**：默认开启 Complementary Reimagined。低配可在光影界面（I 键）换成 MakeUp Ultra Fast，或者直接关掉。
- **少弹窗**：关闭首次启动的辅助功能引导、教程提示，以及 DH、Iris、ModMenu 的联网更新检查。国内网络下这些检查会各卡 8 秒以上超时。
- **Kuruma**：默认不显示左下角的调校遥测数字，速度用 km/h，仪表用 90 年代 JDM 风格。按 H 可在模组菜单里重新打开遥测。

### 键位（已消除冲突，Kuruma 原键位一律不动）

| 键 | 功能 | 改动 |
|---|---|---|
| W / S / A / D / 空格 | 油门、刹车、转向、手刹 | Kuruma 原样 |
| G / H / K / J / L / V | 调校改装 / 模组菜单 / 赛事 / 手柄方向盘 / 车灯 / 视角 | Kuruma 原样 |
| R / F | 升挡 / 降挡（手动挡） | 原版「副手交换」从 F 移到 **Y** |
| PgUp / PgDn | 追尾视角拉近、拉远 | Kuruma 原样 |
| **M** | 全屏地图（JourneyMap） | 原为 J，与 Kuruma 手柄设置冲突，改到 M |
| **U** | 进度 | 原为 L，与车灯冲突 |
| I | 光影选择 | Iris 原样；它的 K（开关光影）和 R（重载）已解绑 |
| C / F6 | 望远（Zoomify） | 原样 |
| F4 | 自由视角拍照（Freecam） | 原样 |
| B | 新建路点（JourneyMap） | 原样 |

剩下 3 处同键，都只在不同场景生效，没有影响：
- 中键：选取方块 / 旁观者快捷栏；
- F4：Freecam / 旁观者滤镜；
- C：望远 / 创造模式的快捷栏保存。

## 截图核对（离线启动后截的游戏窗口）

- **标题画面**：樱途 Logo、副标题、中文标语「左侧通行！」都正确显示，界面是中文，右下角显示「125 个模组」。这个数字含 Fabric API 的子模块，实际是 34 个 jar。
- **进入存档后**：JourneyMap 小地图在右上角；Distant Horizons 的远景正常（远处的坡道和山体）；光影已加载。

## 已知问题（都不影响游玩）

- Complementary r5.10.1 有一条自定义变量 `inIceCaves` 解析失败，只是一条警告。
- 离线启动时 Realms、皮肤属性、Modrinth 连不上，会报错。正版登录后这些就没有了。

## 请你试一下

1. 在 PCL 里**导入** `dist/SakuraRoad-0.1.0-dev.mrpack`，确认国内启动器导入整合包这条路走得通。导入时可以起个新版本名，比如「樱途 0.1.0」。也可以直接用已经装好的「樱途测试」版本。
2. 看看标题画面的 Logo 和标语满不满意。
3. 开车绕一圈，告诉我三件事：
   - 开着光影的帧数大概多少；
   - 夜里车灯效果怎么样（Kuruma 在 Iris 1.12 下走的是后备叠加方式）；
   - 隧道回声（sound-physics）要不要留。

确认后进入**阶段 2：原创车包**。先做 1 台样车给你看，候选是轻卡或掀背拉力车。
