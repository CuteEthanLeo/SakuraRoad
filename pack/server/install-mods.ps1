# 按 mods.tsv 从 Modrinth 官方 CDN 下载服务端模组，并核对 SHA-512。
$ErrorActionPreference = 'Stop'
Set-Location -Path $PSScriptRoot
New-Item -ItemType Directory -Force -Path mods | Out-Null
foreach ($line in Get-Content -Encoding UTF8 mods.tsv) {
    if (-not $line.Trim()) { continue }
    $name, $url, $sha = $line -split "`t"
    $dst = Join-Path 'mods' $name
    if ((Test-Path $dst) -and ((Get-FileHash -Algorithm SHA512 $dst).Hash -eq $sha.ToUpper())) {
        Write-Host "已有 $name"; continue
    }
    Write-Host "下载 $name"
    Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile "$dst.part"
    if ((Get-FileHash -Algorithm SHA512 "$dst.part").Hash -ne $sha.ToUpper()) {
        Remove-Item "$dst.part"; throw "校验失败：$name"
    }
    Move-Item -Force "$dst.part" $dst
}
Write-Host '全部模组就绪。'
