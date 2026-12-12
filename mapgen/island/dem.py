"""国土地理院 標高タイル（dem_png）→ 富士山一带的高程栅格（米）。

出典：国土地理院（https://maps.gsi.go.jp/development/ichiran.html#dem）。地图里的富士山由该数据「加工して作成」：
水平按 1:16 缩小，竖直按非线性映射压进 26.3 的建筑高度（见 terrain.fuji_y）。
瓦片缓存在 .cache/gsi/，栅格缓存在 .cache/island/。只在缓存缺失时联网。
"""
from __future__ import annotations

import io
import math
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
TILE_DIR = ROOT / ".cache" / "gsi" / "dem_png"
CACHE = ROOT / ".cache" / "island"
URL = "https://cyberjapandata.gsi.go.jp/xyz/dem_png/{z}/{x}/{y}.png"
ZOOM = 13

FUJI_LAT, FUJI_LON = 35.36060, 138.72740   # 剣ヶ峰
SCALE = 16.0                                # 1 格 = 16 m（12 m 时富士山看着太平，验收后改）
RADIUS = 1700                               # 栅格半径（格）


def _tile_xy(lat: float, lon: float, z: int) -> tuple[float, float]:
    n = 2 ** z
    x = (lon + 180) / 360 * n
    y = (1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n
    return x, y


def _tile(z: int, x: int, y: int) -> np.ndarray:
    p = TILE_DIR / str(z) / str(x) / f"{y}.png"
    if not p.is_file():
        p.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(URL.format(z=z, x=x, y=y), headers={"User-Agent": "sakura-road-mapgen"})
        try:
            data = urllib.request.urlopen(req, timeout=30).read()
        except urllib.error.HTTPError as e:   # 海上没有瓦片 → 404
            if e.code != 404:
                raise
            data = b""
        p.write_bytes(data)
    raw = p.read_bytes()
    if not raw:
        return np.zeros((256, 256))
    rgb = np.asarray(Image.open(io.BytesIO(raw)).convert("RGB"), dtype=np.int64)
    v = (rgb[..., 0] << 16) | (rgb[..., 1] << 8) | rgb[..., 2]
    h = np.where(v < (1 << 23), v, v - (1 << 24)) * 0.01
    h[v == (1 << 23)] = 0.0   # 无数据（海）
    return h


def fuji_raster() -> np.ndarray:
    """返回 (2R+1)×(2R+1) 的高程（米），[i, j] 对应相对山顶的方块偏移 (dz=i-R, dx=j-R)。"""
    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / f"fuji_z{ZOOM}_s{int(SCALE)}_r{RADIUS}.npy"
    if out.is_file():
        return np.load(out)
    R = RADIUS
    off = np.arange(-R, R + 1, dtype=np.float64)
    dx, dz = np.meshgrid(off, off)
    east, north = dx * SCALE, -dz * SCALE
    lat = FUJI_LAT + north / 110_574.0
    lon = FUJI_LON + east / (111_320.0 * math.cos(math.radians(FUJI_LAT)))
    n = 2 ** ZOOM
    tx = (lon + 180) / 360 * n
    ty = (1 - np.log(np.tan(np.radians(lat)) + 1 / np.cos(np.radians(lat))) / np.pi) / 2 * n
    px, py = tx * 256 - 0.5, ty * 256 - 0.5
    x0, y0 = int(np.floor(px.min())) - 2, int(np.floor(py.min())) - 2
    x1, y1 = int(np.ceil(px.max())) + 2, int(np.ceil(py.max())) + 2
    mosaic = np.zeros((y1 - y0, x1 - x0))
    for ty_ in range(y0 // 256, (y1 - 1) // 256 + 1):
        for tx_ in range(x0 // 256, (x1 - 1) // 256 + 1):
            t = _tile(ZOOM, tx_, ty_)
            gx, gy = tx_ * 256 - x0, ty_ * 256 - y0
            sx0, sy0 = max(0, -gx), max(0, -gy)
            ex, ey = min(256, mosaic.shape[1] - gx), min(256, mosaic.shape[0] - gy)
            mosaic[gy + sy0: gy + ey, gx + sx0: gx + ex] = t[sy0:ey, sx0:ex]
    fx, fy = px - x0, py - y0
    ix, iy = np.floor(fx).astype(int), np.floor(fy).astype(int)
    ax, ay = fx - ix, fy - iy
    m = mosaic
    h = (m[iy, ix] * (1 - ax) * (1 - ay) + m[iy, ix + 1] * ax * (1 - ay)
         + m[iy + 1, ix] * (1 - ax) * ay + m[iy + 1, ix + 1] * ax * ay)
    h = h.astype(np.float32)
    np.save(out, h)
    return h


if __name__ == "__main__":
    import time
    t = time.time()
    h = fuji_raster()
    print(h.shape, float(h.max()), float(h.min()), round(time.time() - t, 1), "s")
