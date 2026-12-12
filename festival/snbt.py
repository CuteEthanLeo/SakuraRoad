"""把 Python 值写成 26.3 的 SNBT（命令和函数文件里用）。"""
from __future__ import annotations

import re

_BARE = re.compile(r"^[A-Za-z0-9._+-]+$")


class F(float):
    """float 标签：1.5f"""


class D(float):
    """double 标签：1.5d"""


class B(int):
    """byte 标签：1b"""


class Raw(str):
    """原样插入（宏参数 $(x) 之类）。"""


def q(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def _num(v: float) -> str:
    s = repr(float(v))
    return s[:-2] if s.endswith(".0") else s


def snbt(v) -> str:
    if isinstance(v, Raw):
        return str(v)
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, B):
        return f"{int(v)}b"
    if isinstance(v, F):
        return f"{_num(v)}f"
    if isinstance(v, D):
        return f"{_num(v)}d"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return _num(v) if v != int(v) else f"{int(v)}.0"
    if isinstance(v, str):
        return q(v)
    if isinstance(v, dict):
        return "{" + ",".join(f"{k if _BARE.match(k) else q(k)}:{snbt(x)}" for k, x in v.items()) + "}"
    if isinstance(v, (list, tuple)):
        return "[" + ",".join(snbt(x) for x in v) + "]"
    raise TypeError(f"不支持的 SNBT 值：{v!r}")


def t(text: str, color: str | None = None, **kw) -> dict:
    """文本组件。"""
    d: dict = {"text": text}
    if color:
        d["color"] = color
    d.update(kw)
    return d
