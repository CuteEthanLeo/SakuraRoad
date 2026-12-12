#!/usr/bin/env bash
# 樱途 SAKURA ROAD 服务端（需要 Java 25）
cd "$(dirname "$0")"
[ -f mods/kurumamod-fabric-26.3-2.2.0.jar ] || bash install-mods.sh
exec java -Xms4G -Xmx8G -jar fabric-server-launch.jar nogui
