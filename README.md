# 樱途 SAKURA ROAD

**日本开放世界赛车整合包**（Minecraft Java 26.3 · Fabric）。在一座约 52 km² 的原创岛屿上开车：富士山、新宿高架、箱根山路、湘南海岸、关东平原的稻田，还有一座节日中心和原创环形赛道。驾驶用 Kuruma 真实物理模组，另有 6 台原创日系车、18 场赛事、测速点、飞跃、达摩收集和积分车库。

> 本包不使用 Forza / Horizon 的名称、Logo、美术或音乐。地图由本项目自己写的生成器，从 OpenStreetMap 与国土地理院标高数据生成，不复刻任何游戏的地图布局。

![节日中心](docs/img/release-hub.jpg)

| | |
|---|---|
| ![首都高式高架](docs/img/release-shuto.jpg) | ![新宿夜景](docs/img/release-shinjuku-night.jpg) |
| ![关东平原](docs/img/release-countryside.jpg) | ![富士山](docs/img/release-fuji.jpg) |

![全岛地图](docs/img/island-map.png)

## 下载

所有文件都在 **[Releases 页面](https://github.com/CuteEthanLeo/SakuraRoad/releases/latest)**。不知道选哪个，就下第一个：

| 文件 | 大小 | 用途 |
|---|---|---|
| **[SakuraRoad-1.0.0-full.mrpack](https://github.com/CuteEthanLeo/SakuraRoad/releases/download/v1.0.0/SakuraRoad-1.0.0-full.mrpack)** | 1.2 GB | **第一次玩选这个**：含全部配置和已烘焙好的岛屿存档「樱途 SAKURA ROAD」 |
| [SakuraRoad-1.0.0-lite.mrpack](https://github.com/CuteEthanLeo/SakuraRoad/releases/download/v1.0.0/SakuraRoad-1.0.0-lite.mrpack) | 1.3 MB | 不含存档。已经有存档、只想更新模组和配置时用（不会覆盖你的进度） |
| [SakuraRoad-1.0.0-server.zip](https://github.com/CuteEthanLeo/SakuraRoad/releases/download/v1.0.0/SakuraRoad-1.0.0-server.zip) | 1.2 GB | 联机服务端：存档 + 服务端配置 + 一键下载模组脚本，说明见压缩包里的 `README-服务端.txt` |

`.mrpack` 不用解压，直接拖进启动器导入。36 个模组和光影由启动器从 Modrinth 官方地址自动下载并校验，导入时要联网。文件的 SHA-256 写在 Releases 页面的 `SHA256SUMS.txt` 里。

## 安装

用任意一个支持 Modrinth 整合包（`.mrpack`）的启动器导入即可，模组会从 Modrinth 官方地址自动下载并校验：

- **PCL2 / PCL CE**：点「版本选择」，左栏「导入整合包」，选 `.mrpack`；也可以直接把文件拖进 PCL 窗口。
- **HMCL**：「添加游戏 → 导入整合包」。
- **Prism Launcher**：「添加实例 → 导入」。
- **Modrinth App**：「Add instance → From file」。

配置建议：

- 启动器会自动准备 **Java 25**；内存分配至少 **6 GB**，推荐 8 GB（地图大、默认开远景）。
- 默认开启 Complementary 光影。显卡吃力时：「选项 → 视频设置 → 光影包」换成 MakeUp Ultra Fast 或关闭；还不够就在 Distant Horizons 设置里调低远景距离。
- 第一次进入世界会有几秒到几十秒加载，属于正常现象。

## 开始玩

1. 单人游戏里打开存档 **「樱途 SAKURA ROAD」**，你会出现在节日中心广场，弹出欢迎页并拿到一本中文指南。
2. 按 **Z**（或 Esc → 「樱途菜单」）打开菜单：车库领车、快速旅行、查看积分和成就。
3. 起步就送两台车（稻穗 INAHO 轻卡、都 MIYAKO 出租车）；跑赛事、过测速点、飞跃、找达摩挣积分，在车库解锁其余车。
4. 玩家默认是冒险模式，不能破坏地图。想自由建造：单人里开作弊后 `/gamemode creative`。

### 驾驶键位（Kuruma）

| 键 | 作用 | 键 | 作用 |
|---|---|---|---|
| W / S | 油门 / 刹车 | 空格 | 手刹 |
| A / D | 转向 | Shift | 下车 |
| F / R | 降挡 / 升挡 | L | 车灯 |
| V | 切换视角 | PgUp / PgDn | 镜头远近 |
| G | 调校与改装（喷漆、部件） | H | Kuruma 菜单 |
| J | 手柄 / 方向盘设置 | K | Kuruma 计时赛 / 联机比赛 |
| Z | 樱途菜单 | M | 全屏地图（JourneyMap） |

### 玩法

- **赛事 18 场**：公路、山路、拉力、越野、街道、环形赛、直线加速，起点有标志，菜单里能传送到已发现的起点。停稳 2 秒后倒数发车，光柱指示下一个检查点，首次完赛拿全额奖励，刷新个人最佳另有奖励。
- **测速点 9 个、区间测速 5 段、危险标志飞跃 5 处**：三星评级，记录个人最佳。
- **达摩 28 个**：藏在神社、塔顶、山顶、海滩、高架……碰到就收集，全收集有大奖。
- **快速旅行**：节日中心、新宿、富士山两个五合目、五湖、箱根、湘南、江之岛、三浦岬、服务区和各村落，靠近一次即解锁。
- **成就页「樱途」**：按 U 打开进度界面查看。
- **Kuruma 联机比赛**：岛上的绕圈赛事（樱途赛道 GP、新宿环状、富士御中道拉力）同时写进了 Kuruma 的赛道表，按 K 可以举办和报名；越过它们的起终点线也会自动开始 Kuruma 计时赛。

### 地图

| 区域 | 看点 |
|---|---|
| 富士山 | 由国土地理院标高数据生成，山顶约 y 298，冬季积雪；北、南两条登山路到五合目，半山腰一圈砂石拉力路 |
| 新宿 | OpenStreetMap 1:1 的真实街区，首都高 4 号线走向的高架横穿城南，外圈环状路 |
| 关东平原 | 大片稻田、麦田和茶园，村落、神社、电线杆、河边樱花，砂石拉力路 |
| 节日中心 | 广场、车库、展台、舞台、摊位，约 4.6 km 原创环形赛道（看台、维修区、路缘石） |
| 箱根 | 火山口外轮山与湖，收费道、山脊线、湖畔路三条山路，湖中鸟居 |
| 湘南与三浦 | 海岸公路、沙滩、跨海桥连着江之岛，半岛山路尽头是灯塔 |
| 高速环线 | 约 23 km 绕岛一圈，桥梁、隧道、服务区 |

## 车辆

| 车 | 类型 | 驱动 | 等级 | 价格 |
|---|---|---|---|---|
| 稻穗 INAHO | 轻卡 | 后驱 | D | 起步车 |
| 都 MIYAKO | 出租车 | 后驱 | D | 起步车 |
| 蜜柑 MIKAN | 厢式轻自动车 | 前驱 | D | 6000 |
| 旅路 TABIJI | 旅行车 | 四驱 | B | 26000 |
| 疾风 HAYATE | 拉力掀背 | 四驱 | A | 38000 |
| 迅雷 JINRAI | 改装跑车 | 后驱 | S | 45000 |
| Kuruma 原厂跑车 | Kuruma 自带的跑车 | 后驱 | A | 30000 |

每台原创车有 5 种涂装，可以在 G 键菜单里改装、喷漆。

## 常见问题

- **卡顿**：先关光影或换 MakeUp；再把 Distant Horizons 的远景距离调小；内存分配到 8 GB。
- **更新整合包会不会覆盖存档**：完整版会把存档放回初始状态。已有进度请用轻量版更新，或先备份 `saves/樱途 SAKURA ROAD`。
- **想要原版 Kuruma 官方车包（911、普拉多）**：它禁止二次分发，没有放进本包；可以自己去 Kuruma 的发布页下载后放进 `mods/`。
- **按键冲突**：本包已把 Iris、JourneyMap 等与 Kuruma 冲突的键改绑（见 `pack/options.txt`），如需调整去「选项 → 控制」。

## 署名与许可

- 地图数据 © OpenStreetMap contributors，以 ODbL 1.0 授权；本存档为其衍生作品（Produced Work）。
- 富士山地形：国土地理院 標高タイル（出典：国土地理院），由本项目加工生成。
- 驾驶：KurumaMod（GPL-3.0）。其他模组、光影的版本与许可证见 [`versions.md`](versions.md)；整合包只引用它们在 Modrinth 上的官方下载地址，不转载文件。
- 原创车包 `sakura_cars`、地图生成器、玩法数据包、标题资源包：本项目原创。字体 Noto Sans SC（SIL OFL 1.1）。
- 城区生成复用了作者本人的 osm2mc 项目（见 `vendor/osm2mc/VENDORED.md`）。

---

## 开发者：从源码构建

```powershell
py -3.12 -m venv .venv; .venv\Scripts\python -m pip install -r requirements.txt   # pip.ini 指向阿里云镜像
.venv\Scripts\python carpacks\sakura_cars\build.py          # 原创车包 → dist/carpacks/sakura_cars-1.0.0.jar
.venv\Scripts\python tools\make_ui_pack.py                  # 标题 Logo 资源包
.venv\Scripts\python -m mapgen.island.world --workers 12    # 全岛 → out/map（约 5 分钟）
.venv\Scripts\python tools\release.py all                   # 数据包 → 烘焙 → Kuruma 赛道 → dist/ 三个产物
.venv\Scripts\python -m pytest
```

城区底图（只在换 bbox 时需要）：在纯英文路径下运行 `vendor/osm2mc` 的 `python -m osm2mc build cities/shinjuku.yaml`（osmium 打不开中文路径），把 `out/sakura_shinjuku/` 拷到 `out/city/`。

文档：[`docs/stage3-map.md`](docs/stage3-map.md)（地图）、[`docs/festival.md`](docs/festival.md)（玩法数据包）、[`docs/stage2-cars.md`](docs/stage2-cars.md)（车）、[`docs/design-roads.md`](docs/design-roads.md)（道路规则）、[`docs/stage5-release.md`](docs/stage5-release.md)（发布与验收）、[`versions.md`](versions.md)（版本锁定）。
