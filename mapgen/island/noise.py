"""numpy 向量化的梯度噪声（Perlin 风格）、fBm 和山脊噪声。纯函数，同样的输入永远同样的输出。"""
from __future__ import annotations

import numpy as np

_M = np.uint64(0xFFFFFFFF)


def _hash(ix: np.ndarray, iz: np.ndarray, seed: int) -> np.ndarray:
    h = (ix.astype(np.int64) * 374761393 + iz.astype(np.int64) * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = h.astype(np.uint64)
    h = ((h ^ (h >> np.uint64(13))) * np.uint64(1274126177)) & _M
    h = h ^ (h >> np.uint64(16))
    return h


def _grad(ix, iz, seed, fx, fz):
    a = _hash(ix, iz, seed).astype(np.float64) * (2 * np.pi / 4294967296.0)
    return np.cos(a) * fx + np.sin(a) * fz


def _fade(t):
    return t * t * t * (t * (t * 6 - 15) + 10)


def perlin(x, z, seed: int = 0) -> np.ndarray:
    """约在 [-0.7, 0.7]。x、z 是浮点数组（以晶格为单位）。"""
    x = np.asarray(x, dtype=np.float64)
    z = np.asarray(z, dtype=np.float64)
    x0, z0 = np.floor(x), np.floor(z)
    fx, fz = x - x0, z - z0
    ix, iz = x0.astype(np.int64), z0.astype(np.int64)
    n00 = _grad(ix, iz, seed, fx, fz)
    n10 = _grad(ix + 1, iz, seed, fx - 1, fz)
    n01 = _grad(ix, iz + 1, seed, fx, fz - 1)
    n11 = _grad(ix + 1, iz + 1, seed, fx - 1, fz - 1)
    u, v = _fade(fx), _fade(fz)
    a = n00 + u * (n10 - n00)
    b = n01 + u * (n11 - n01)
    return a + v * (b - a)


def _unit_grid(x, z):
    """x、z 是不是间距 1 的规则网格（meshgrid），而且原点在 4 的倍数上。"""
    if not (isinstance(x, np.ndarray) and isinstance(z, np.ndarray)) or x.ndim != 2 or x.shape != z.shape:
        return False
    if x.shape[0] < 16 or x.shape[1] < 16:
        return False
    return (x[0, 1] - x[0, 0] == 1 and z[1, 0] - z[0, 0] == 1 and x[1, 0] == x[0, 0] and z[0, 1] == z[0, 0]
            and x[0, 0] % 4 == 0 and z[0, 0] % 4 == 0)


def _coarse(fn, x, z, *args, **kw):
    """在全局 4 格晶格上求值再双线性插值：同一晶格点在所有 region 里取值一样，接缝处完全一致。"""
    from scipy.ndimage import map_coordinates
    x0, z0 = x[0, 0], z[0, 0]
    h, w = x.shape
    gx = x0 + 4 * np.arange((w + 6) // 4 + 1)
    gz = z0 + 4 * np.arange((h + 6) // 4 + 1)
    GX, GZ = np.meshgrid(gx, gz)
    c = fn(GX, GZ, *args, _fine=True, **kw)
    ii, jj = np.mgrid[0:h, 0:w]
    return map_coordinates(c, [ii.ravel() / 4.0, jj.ravel() / 4.0], order=1, mode="nearest").reshape(h, w)


def fbm(x, z, scale: float, seed: int, octaves: int = 5, gain: float = 0.5, lac: float = 2.0, _fine: bool = False) -> np.ndarray:
    """约在 [-1, 1]。scale = 最大一层的波长（格）。最小一层波长 ≥ 16 格时按 4 格晶格插值求（快 16 倍）。"""
    if not _fine and scale / lac ** (octaves - 1) >= 16 and _unit_grid(x, z):
        return _coarse(fbm, x, z, scale, seed, octaves, gain, lac)
    x = np.asarray(x, dtype=np.float64) / scale
    z = np.asarray(z, dtype=np.float64) / scale
    out = np.zeros(np.broadcast(x, z).shape)
    amp, norm = 1.0, 0.0
    for o in range(octaves):
        out += amp * perlin(x, z, seed + o * 101)
        norm += amp
        amp *= gain
        x, z = x * lac + 17.3, z * lac - 9.1
    return out / norm * 1.6


def ridged(x, z, scale: float, seed: int, octaves: int = 5, gain: float = 0.5, lac: float = 2.0, _fine: bool = False) -> np.ndarray:
    """山脊噪声，约在 [0, 1]，脊线处接近 1。"""
    if not _fine and scale / lac ** (octaves - 1) >= 16 and _unit_grid(x, z):
        return _coarse(ridged, x, z, scale, seed, octaves, gain, lac)
    x = np.asarray(x, dtype=np.float64) / scale
    z = np.asarray(z, dtype=np.float64) / scale
    out = np.zeros(np.broadcast(x, z).shape)
    amp, norm, w = 1.0, 0.0, 1.0
    for o in range(octaves):
        n = 1.0 - np.abs(perlin(x, z, seed + o * 131) * 1.45)
        n = np.clip(n, 0, 1) ** 2
        out += amp * n * w
        w = np.clip(n * 1.6, 0, 1)
        norm += amp
        amp *= gain
        x, z = x * lac + 5.7, z * lac + 3.3
    return out / norm


def hash01(*keys: int) -> float:
    """确定性的 [0,1) 随机数（标量键）。"""
    h = 2166136261
    for k in keys:
        h = ((h ^ (int(k) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
        h ^= h >> 15
        h = (h * 2246822519) & 0xFFFFFFFF
        h ^= h >> 13
    return h / 4294967296.0


def hash_grid(ix: np.ndarray, iz: np.ndarray, seed: int) -> np.ndarray:
    """数组版 [0,1) 随机数。"""
    return _hash(ix, iz, seed).astype(np.float64) / 4294967296.0
