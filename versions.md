# 版本锁定

查证日期 2026-12-11。只写确切版本号和哈希，不写「最新版」。模组表由 `python tools/pack.py versions` 从 `pack/pack.lock.json` 生成，改模组请改 `pack/pack.toml` 再 `lock`，不要手改这张表。

## 游戏与运行时

| 项 | 版本 | 依据 |
|---|---|---|
| Minecraft Java | **26.3**（2026-09-15 发布） | 26.4 在 2026-12-08 刚发布，生态未跟上，故选 26.3（Modrinth `/tag/game_version`） |
| 26.3 数据版本 | DataVersion **5023**，数据包 pack_format **121.0**，资源包 **97.1** | 26.3 客户端 jar 的 `version.json`（jar sha1 `e877b6a07acd633fb3bb475002175cec036e7b87`，与 Mojang 清单一致） |
| 世界高度 | min_y **-64**，height **384**（原版，不改） | 26.3 jar `data/minecraft/dimension_type/overworld.json` |
| Java | **25**（`java-runtime-epsilon`）；本机 `C:\Program Files\Java\jdk-25.0.3` | 26.3 版本 json 的 `javaVersion` |
| Fabric Loader | **0.20.1**（stable） | https://meta.fabricmc.net/v2/versions/loader/26.3 |
| Fabric 服务端启动器 | installer **1.1.2** → `fabric-server-mc.26.3-loader.0.20.1-launcher.1.1.2.jar`，sha256 `70446947655b4f8f286aba896aa4c19a255e8ca8a730636ef2a6017ae4415d95` | https://meta.fabricmc.net/v2/versions/loader/26.3/0.20.1/1.1.2/server/jar |
| 原版服务端 | 26.3 `server.jar`，sha1 `33680f5f2ac32864d6d7cf5e56a705fdb3e05f4c`，62,294,556 B | 26.3 版本 json 的 `downloads.server` |
| 生成器写出格式 | 1.21.8（DataVersion **4440**），由 `tools/bake.py` 用 26.3 服务端 `--forceUpgrade` 升级 | 沿用 `E:\Projects\osm2mc` 已验证的写入器 |

## 26.3 与 1.21.8 的差异（阶段 0 实测，写生成器和工具时要注意）

- **存档目录重构**：主世界区块在 `dimensions/minecraft/overworld/region/`，实体在 `.../entities/`，数据在 `.../data/`（Kuruma 赛事：`dimensions/minecraft/overworld/data/kurumamod/race.dat`）。
- **区块调色板格式**：无属性方块直接存字符串；有属性的是 `{id, properties}`；同一列表混合时字符串被包成 `{"": "..."}`。`mapgen/anvil.py` 的 `state_key` 已兼容三种写法。
- **gamerule 改成 snake_case**：如 `advance_time`、`advance_weather`、`spawn_mobs`、`mob_griefing`。旧存档里的旧名会被 DFU 自动改名（实测 `doMobSpawning` → `spawn_mobs`）。完整列表见 `tools/server/datagen/generated/reports/commands.json`。
- **维度类型**：天空色、云高等改到 `attributes` 里（`minecraft:visual/cloud_height` 等），新增 `default_clock`、`timelines`。
- **options.txt**：必须带 `version:5023` 行，否则游戏按旧版本走 DFU，遇到 `key.keyboard.unknown` 会整份读取失败。
- **数据组件**：`minecraft:can_place_on`、`minecraft:can_break` 仍在；对话框注册表 `dialog_type` / `dialog_action_type` 存在。

## 模组与光影（锁文件：`pack/pack.lock.json`）

阶段 1 调整：去掉 FancyMenu、Drippy Loading Screen（改用资源包换标题），去掉 c2me-fabric（alpha，与 DH 同开有卡顿警告，预生成地图用不上）。

| 类型 | 模组 | 版本 | 类型 | 装在 | Modrinth 版本 id | 文件 | sha1 | 许可证 | 被依赖 |
|---|---|---|---|---|---|---|---|---|---|
| mod | Chunky | 1.5.66 | release | bake | `86FKD9qx` | Chunky-Fabric-1.5.66.jar | `f78eca46c3882ee637d3ba3982da217776f55fc7` | GPL-3.0-only |  |
| mod | Distant Horizons | 3.4.1-26.3 | release | both | `IhoXrCRh` | DistantHorizons-3.4.1-26.3-fabric-neoforge.jar | `066aca22525e66eb075699419943de51298cf03b` | LGPL-3.0-only |  |
| mod | Fabric API | 0.169.0+26.3 | release | both | `nhe4QKNC` | fabric-api-0.169.0+26.3.jar | `c44058a55280aea963774abe2861bdb21a22620f` | Apache-2.0 | kuruma, entityculling, dynamic-fps, continuity, particle-rain, modmenu, journeymap, controlling, zoomify, flashback, language-reload, ambientsounds, no-chat-reports, chunky, searchables, yacl, creativecore |
| mod | FerriteCore | 9.0.0-fabric | release | both | `d5ddUdiB` | ferritecore-9.0.0-fabric.jar | `eac76ff0f3753422c61b2c44487d0d195d88d4bc` | MIT |  |
| mod | JourneyMap | 26.3-6.0.12+fabric | release | both | `Oi8vqe12` | journeymap-fabric-26.3-6.0.12.jar | `b8734d70cffb160c8a35f00e5e7947961e0ccac4` | LicenseRef-All-Rights-Reserved |  |
| mod | Krypton | 0.3.2 | release | both | `UugdIYJw` | krypton-0.3.2.jar | `21b21cb88e412f0bce73b6609de6dd6aca958d7d` | LGPL-3.0-only |  |
| mod | Kuruma | 2.2.0-fabric-26.3 | release | both | `c2RkKn4m` | kurumamod-fabric-26.3-2.2.0.jar | `afd72df17ad183b6f7e61b728acbd1cce2183e6b` | GPL-3.0-only |  |
| mod | Lithium | mc26.3-0.26.6-fabric | release | both | `W9og9eYF` | lithium-fabric-0.26.6+mc26.3.jar | `c76412bbfb645652ca53e5d44c9419b431f18cd0` | LGPL-3.0-only |  |
| mod | No Chat Reports | Fabric-MC26.3-v2.21.3 | release | both | `e3GIS0Ep` | NoChatReports-FABRIC-MC26.3-v2.21.3.jar | `ff1da7f333f93dbe46db3f6784ea803e7baddcac` | WTFPL |  |
| mod | AmbientSounds | 6.3.11 | release | client | `LFUkYKC1` | AmbientSounds_FABRIC_v6.3.11_mc26.3.jar | `fff553cf5aef69026b1b25d1435da39e9097a2f3` | LGPL-3.0-only |  |
| mod | Chat Heads | 1.3.3 | release | client | `9O2ZSOkh` | chat_heads-1.3.3-fabric-26.3.jar | `7c5267b57d813e6394b848cbdecc34c8cebe73bd` | MPL-2.0 |  |
| mod | Cloth Config API | 26.3.161+fabric | release | client | `x10ElkQ0` | cloth-config-fabric-26.3.161.jar | `60a093c15cd1a4c9791648445f06cf1af5c6b35a` | LGPL-3.0-only | moreculling |
| mod | Continuity | 3.0.1+26.3 | release | client | `Jt2sCWTQ` | continuity-3.0.1+26.3.jar | `63d51781b2c87e3b4b4ca98a133db8c98d3f2afb` | LGPL-3.0-only |  |
| mod | Controlling | 26.3.4 | release | client | `V6AbRm67` | Controlling-fabric-26.3-26.3.4.jar | `c08b9b1ab6e5850c869ae4c22aa8205d164f7304` | MIT |  |
| mod | CreativeCore | 2.14.25 | release | client | `pB8O6fTf` | CreativeCore_FABRIC_v2.14.25_mc26.3.jar | `4d28a1ccab6a6d6709472ee3fb23c6e06f291830` | LGPL-3.0-only | ambientsounds |
| mod | Dynamic FPS | 3.11.11 | release | client | `czyFT0J7` | dynamic-fps-3.11.11+minecraft-26.3.0-fabric.jar | `dd0536ac827ea64e78748551a753f20a390d214c` | MIT |  |
| mod | Entity Culling | 1.12.3 | release | client | `GhNW7PQ9` | entityculling-fabric-1.12.3-mc26.3.jar | `c16a0d4d72857fe7a19dafc9aea51421d0ebe06d` | LicenseRef-tr7zw-Protective-License |  |
| mod | Fabric Language Kotlin | 1.14.4+kotlin.2.5.0 | release | client | `5gm6MHc3` | fabric-language-kotlin-1.14.4+kotlin.2.5.0.jar | `0f6486d270a42d8004139b593fee2367756a3b2b` | Apache-2.0 | zoomify |
| mod | Flashback | 0.50.0 | release | client | `U1mfuj15` | Flashback-0.50.0-for-MC26.3.jar | `1ecb0a5a5b23bddb74301d181b8a20972af07b2b` | LicenseRef-All-Rights-Reserved |  |
| mod | Freecam | 1.6.1 | release | client | `dkiz5jB8` | freecam-fabric-1.6.1+mc26.3.jar | `e2a71b13e3f8b526d9750fb839c2edc7b51d7995` | MIT |  |
| mod | I18nUpdateMod | 3.8.0+fabric | release | client | `O9LHJLdZ` | I18nUpdateMod-3.8.0-all.jar | `80ac47b656a422c4e0f0c411ef96f784e21aedc0` | AGPL-3.0-only |  |
| mod | ImmediatelyFast | 1.17.1+26.3-fabric | release | client | `3MP9UR23` | ImmediatelyFast-Fabric-1.17.1+26.3.jar | `f565bbeb201f2305e81761429d3f1f47e1c3a321` | LGPL-3.0-or-later |  |
| mod | Iris Shaders | 1.12.3+26.3-fabric | release | client | `fvZhQOqk` | iris-fabric-1.12.3+mc26.3.jar | `49a06bbc38247351712248fcca0609e3e408a7aa` | LGPL-3.0-only |  |
| mod | Language Reload | 1.7.8+26.3 | release | client | `QVn4cccd` | language-reload-1.7.8+26.3.jar | `e6fd2df83d1d3d0f352a7e45eaf76f4551c136f2` | MIT |  |
| mod | Mod Menu | 21.0.3 | release | client | `l3vdx2pJ` | modmenu-21.0.3.jar | `fbab367242194b331a0b143e668a4bd6a0e30278` | MIT |  |
| mod | More Culling | 1.9.2 | release | client | `loquqFkT` | moreculling-fabric-26.3-1.9.2.jar | `4acecf7b1414950c6eb853a8ff2820a7eb2b0069` | GPL-3.0-only |  |
| mod | Particle Rain | v4.0.4+26.3-fabric | release | client | `PbaF66N6` | particlerain-4.0.4+26.3-fabric.jar | `090199c3d5763501aa7a1a845ac98cd38713bb36` | MIT |  |
| mod | Text Placeholder API | 3.2.0+26.3 | release | client | `lXytLqWj` | placeholder-api-3.2.0+26.3.jar | `4c455faa6333dbaef72cedbb91fe4a2a03176741` | LGPL-3.0-only | modmenu |
| mod | Reese's Sodium Options | mc26.3-2.2.9+fabric | release | client | `4J9doNaF` | reeses-sodium-options-fabric-2.2.9+mc26.3.jar | `cab85f9954218be80ac8e79f4c3820ba04954ba4` | MIT |  |
| mod | Searchables | 1.0.3 | release | client | `wV79bLRS` | Searchables-fabric-26.3-1.0.3.jar | `2712ba020dd0d373fb39c399c89497340e290117` | MIT | controlling |
| mod | Sodium | mc26.3-0.9.4-fabric | release | client | `WpLMZKBh` | sodium-fabric-0.9.4+mc26.3.jar | `861d8a780378d6b4ee7aa0ec4b15a41ae8ef9d72` | LicenseRef-Polyform-Shield-1.0.0 | iris, sodium-extra, reeses-sodium-options |
| mod | Sodium Extra | mc26.3-0.9.7+fabric | release | client | `x7dhlTg5` | sodium-extra-fabric-0.9.7+mc26.3.jar | `222c261b80f40b0cd7ebbcda2077fd3ccc87169e` | LGPL-3.0-only |  |
| mod | Sound Physics Remastered（试用） | fabric-1.5.5+26.3 | beta | client | `JETFdFk8` | sound-physics-remastered-fabric-1.5.5+26.3.jar | `10720a0e64351341afced0dbb07cbcda6fb6ec10` | GPL-3.0-only |  |
| mod | YetAnotherConfigLib (YACL) | 3.9.12+26.3-fabric | release | client | `GAdyZJj9` | yet_another_config_lib_v3-3.9.12+26.3-fabric.jar | `f653be8298b329fb5c9a46b79a3116f62359e500` | LGPL-3.0-or-later | zoomify |
| mod | Zoomify (Zoom) | 2.17.2+mc26.3 | release | client | `TmQ26dl5` | zoomify-2.17.2+mc26.3-universal.jar | `e32d4b48c0e07cc38056594836834f5cafd5cbc9` | LGPL-3.0-only |  |
| shader | Complementary Shaders - Reimagined | r5.10.1 | release | client | `fokAwHpM` | ComplementaryReimagined_r5.10.1.zip | `7fc947d1e7032616e39d6adf8a7c5e6fc171b807` | LicenseRef-Custom |  |
| shader | MakeUp - Ultra Fast | 9.6b | release | client | `lmC9ppNR` | MakeUp-UltraFast-9.6b.zip | `a9c8a6e6282baa102002a59a848430346ea81996` | LGPL-3.0-or-later |  |

## 车包

- **Kuruma 官方 Basic Car Pack（911、普拉多）不能随包分发**：它的 `fabric.mod.json` 写 `All Rights Reserved`，说明写「All rights reserved. Do not redistribute.」（源码虽在 GPL 仓库 `jdmmc/kuruma/carpack/basic`，但该包单独声明了权利）。整合包只在说明里引导玩家去 CurseForge 自行下载（可选）。
- **Example Car Pack** 的说明写「Free to use. Copy it as the base of your own pack; no credit or permission needed.」，原创车包按它的格式组织。
- **樱途原创车包 `sakura_cars` 1.0.0**（`dist/carpacks/sakura_cars-1.0.0.jar`，由 `carpacks/sakura_cars/build.py` 生成，模型与贴图全部原创，All Rights Reserved，随整合包分发）：稻穗 INAHO 轻卡、都 MIYAKO 出租车、蜜柑 MIKAN 厢式轻自动车、旅路 TABIJI 旅行车、疾风 HAYATE 拉力掀背、迅雷 JINRAI 改装跑车；车库价格与等级见 `carpacks/sakura_cars/catalog.json`。

## 数据

| 数据 | 版本 | 来源 |
|---|---|---|
| OSM 关东 | `kanto-261001.osm.pbf`，sha256 `5e0b1bec8d8754a18db3950c6a39e4921e8c19069106a1ac038731f3d250ca83` | 复用 `E:\Projects\osm2mc\data\snapshots\`（Geofabrik 2026-10-01 月度快照，© OpenStreetMap contributors，ODbL） |
| 地形 | 国土地理院 標高タイル `dem_png` **z13**（约 15.6 m/像素），富士山顶周围半径 1700 格（1 格 = 16 m，即 27.2 km）范围，瓦片缓存 `.cache/gsi/dem_png/13/` | https://cyberjapandata.gsi.go.jp/xyz/dem_png/{z}/{x}/{y}.png（出典：国土地理院；地图中的富士山由该数据加工生成） |
| 新宿城区 | osm2mc（`vendor/osm2mc/`，作者本人项目的原样拷贝）按 `vendor/osm2mc/cities/shinjuku.yaml` 生成，bbox 35.6765–35.6955 N、139.685–139.710 E | 同上 OSM 快照 |

## Python

Python 3.12.10，依赖见 `requirements.txt`（照抄 osm2mc 并加 scipy、opensimplex），venv 的 `pip.ini` 指向阿里云镜像。
