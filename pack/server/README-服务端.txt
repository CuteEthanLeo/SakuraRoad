樱途 SAKURA ROAD —— 联机服务端
================================

需要：Java 25（推荐 Eclipse Temurin 25），内存 8 GB 以上，Windows / Linux / macOS 均可。

第一次开服
1. 解压到一个英文路径的文件夹。
2. 阅读 Minecraft 最终用户许可协议 https://aka.ms/MinecraftEULA ，同意后把 eula.txt 里的 eula=false 改成 eula=true。
3. Windows 双击 start.bat；Linux / macOS 运行 bash start.sh。
   - 第一次会自动运行 install-mods 脚本，从 Modrinth 官方地址下载服务端模组并核对 SHA-512（模组不随包转载）。
   - Fabric 启动器第一次运行会自动下载 Mojang 官方的 26.3 服务端核心。
4. 看到 Done 后，客户端用「樱途 SAKURA ROAD」整合包（完整版或轻量版都行）连接。

说明
- 存档在 world/，已经包含全岛地图、赛事、测速点、达摩和车库，玩家进服即为冒险模式。
- 管理员给自己权限：在服务端控制台输入 op 你的名字。管理员可用 /gamemode creative 自由建造。
- 想把服务器重置回初始状态：关服后用压缩包里的 world/ 覆盖现有 world/。
- 修改最大人数、视距等：编辑 server.properties。
- 地图数据 © OpenStreetMap contributors（ODbL），富士山地形加工自国土地理院标高瓦片。完整署名见整合包 README。
