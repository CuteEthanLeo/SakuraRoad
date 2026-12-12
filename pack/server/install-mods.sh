#!/usr/bin/env bash
# 按 mods.tsv 从 Modrinth 官方 CDN 下载服务端模组，并核对 SHA-512。
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p mods
while IFS=$'\t' read -r name url sha; do
  [ -z "$name" ] && continue
  if [ -f "mods/$name" ] && echo "$sha  mods/$name" | sha512sum -c --status; then
    echo "已有 $name"; continue
  fi
  echo "下载 $name"
  curl -fL --retry 3 -o "mods/$name.part" "$url"
  echo "$sha  mods/$name.part" | sha512sum -c --status || { echo "校验失败：$name"; rm -f "mods/$name.part"; exit 1; }
  mv "mods/$name.part" "mods/$name"
done < mods.tsv
echo "全部模组就绪。"
