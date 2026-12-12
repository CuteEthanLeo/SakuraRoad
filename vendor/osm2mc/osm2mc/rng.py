"""确定性随机：splitmix64 风格的整数哈希。

同样的键永远得到同样的数，与进程、线程、遍历顺序无关（不用 Python 的 hash()，它每个进程都不一样）。
键可以是标量或可广播的整数数组，所以一次能给成千上万个窗位算结果。
"""
from __future__ import annotations

import zlib

import numpy as np

_M1 = np.uint64(0xBF58476D1CE4E5B9)
_M2 = np.uint64(0x94D049BB133111EB)
_GOLDEN = np.uint64(0x9E3779B97F4A7C15)
_INIT = np.uint64(0x243F6A8885A308D3)


def _u64(key) -> np.ndarray:
    if isinstance(key, str):  # 用途标签（如 "glass"）转成稳定的整数
        key = zlib.crc32(key.encode("utf-8"))
    return np.asarray(key, dtype=np.int64).view(np.uint64)


def _mix(x: np.ndarray) -> np.ndarray:
    with np.errstate(over="ignore"):
        x = (x ^ (x >> np.uint64(30))) * _M1
        x = (x ^ (x >> np.uint64(27))) * _M2
    return x ^ (x >> np.uint64(31))


def hash64(*keys) -> np.ndarray:
    h = _INIT
    for key in keys:
        with np.errstate(over="ignore"):
            h = _mix(h ^ (_u64(key) * _GOLDEN))
    return np.asarray(h)


def uniform(*keys) -> np.ndarray:
    """[0, 1) 上的均匀数。"""
    return (hash64(*keys) >> np.uint64(11)).astype(np.float64) / float(1 << 53)


def pick(weights: dict[str, float], *keys) -> str:
    """按权重确定性地抽一个键（标量版）。"""
    return str(np.ravel(pick_many(weights, uniform(*keys)))[0])


def pick_many(weights: dict[str, float], u: np.ndarray) -> np.ndarray:
    names = list(weights)
    cum = np.cumsum([float(weights[n]) for n in names])
    idx = np.searchsorted(cum / cum[-1], np.asarray(u), side="right")
    return np.asarray(names, dtype=object)[np.minimum(idx, len(names) - 1)]
