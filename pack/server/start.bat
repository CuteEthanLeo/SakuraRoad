@echo off
rem Sakura Road server - needs Java 25 (https://adoptium.net/)
cd /d "%~dp0"
if not exist mods\kurumamod-fabric-26.3-2.2.0.jar (
  echo [Sakura Road] Mods not downloaded yet. Running install-mods.ps1 ...
  powershell -NoProfile -ExecutionPolicy Bypass -File install-mods.ps1
)
java -Xms4G -Xmx8G -jar fabric-server-launch.jar nogui
pause
