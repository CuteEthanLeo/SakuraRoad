"""读取并校验 festival.json / catalog.json，算出数据包要用的几何量（判定盒、距离）。"""
from __future__ import annotations

import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ID_RE = re.compile(r"^[a-z0-9_]{1,24}$")

RACE_TYPES = {
    "street": "街道赛", "road": "公路赛", "touge": "山道赛", "rally": "拉力赛",
    "circuit": "环形赛", "offroad": "越野赛", "drag": "直线加速",
}

# Kuruma 自带的车：不在原创车包的 catalog 里，车库里补上
KURUMA_DEFAULT = {
    "id": "kurumamod:car", "class": "A", "price": 30000, "drive": "FR", "type": {"zh_cn": "跑车"},
    "names": {"zh_cn": "Kuruma 原厂跑车", "en_us": "Kuruma Stock Coupe", "ja_jp": "Kuruma 標準クーペ"},
}


class FestivalError(ValueError):
    pass


def _xyz(v, what: str, n: int = 3) -> list[int]:
    if not isinstance(v, (list, tuple)) or len(v) < n:
        raise FestivalError(f"{what} 应为 [{', '.join('xyzw'[:n])}]：{v!r}")
    return [int(round(float(a))) for a in v[:n]]


def _yaw(v) -> float:
    return float(v) if v is not None else 0.0


def clean_text(s: str, what: str) -> str:
    """数据包里会把名字放进 SNBT 引号和宏参数里：不允许引号、反斜杠、换行。"""
    s = str(s).strip()
    if not s or any(c in s for c in '"\\\n\r$'):
        raise FestivalError(f"{what} 不能为空，且不能含引号、反斜杠、换行或 $：{s!r}")
    return s


def forward(yaw: float) -> tuple[float, float]:
    r = math.radians(yaw)
    return -math.sin(r), math.cos(r)


@dataclass
class Box:
    """实体选择器的体积参数：@s[x=..,y=..,z=..,dx=..,dy=..,dz=..]（覆盖 [x, x+dx+1)）。"""
    x: int
    y: int
    z: int
    dx: int
    dy: int
    dz: int

    def sel(self) -> str:
        return f"x={self.x},y={self.y},z={self.z},dx={self.dx},dy={self.dy},dz={self.dz}"


def gate_box(pos: list[int], yaw: float, width: float, depth: float = 6.0, below: int = 2, above: int = 4) -> Box:
    """门线（路中心 pos、车流方向 yaw、宽 width）→ 轴对齐判定盒：横向多留 1 格，纵向 depth 格。
    200 km/h ≈ 2.8 格/tick，depth ≥ 6 保证每次通过至少有一个 tick 落在盒内。"""
    x, y, z = pos
    fx, fz = forward(yaw)
    px, pz = fz, -fx
    hw, hd = width / 2 + 1, depth / 2
    cx, cz = x + 0.5, z + 0.5
    xs, zs = [], []
    for a in (-1, 1):
        for b in (-1, 1):
            xs.append(cx + px * a * hw + fx * b * hd)
            zs.append(cz + pz * a * hw + fz * b * hd)
    x0, x1 = math.floor(min(xs)), math.ceil(max(xs))
    z0, z1 = math.floor(min(zs)), math.ceil(max(zs))
    return Box(x0, y - below, z0, max(0, x1 - x0 - 1), below + above - 1, max(0, z1 - z0 - 1))


def cube_box(pos: list[int], r: int, below: int = 2, above: int = 3) -> Box:
    x, y, z = pos
    return Box(x - r, y - below, z - r, 2 * r, below + above - 1, 2 * r)


@dataclass
class Gate:
    pos: list[int]
    yaw: float
    width: float

    @property
    def box(self) -> Box:
        return gate_box(self.pos, self.yaw, self.width)


def _gate(d: dict, what: str) -> Gate:
    return Gate(_xyz(d.get("pos"), f"{what}.pos"), _yaw(d.get("yaw")), float(d.get("width", 12)))


def _stars(v, what: str) -> list[int]:
    if not isinstance(v, list) or len(v) != 3 or not all(isinstance(a, (int, float)) for a in v):
        raise FestivalError(f"{what} 应为 3 个递增的数：{v!r}")
    s = [int(round(a)) for a in v]
    if not (0 < s[0] < s[1] < s[2]):
        raise FestivalError(f"{what} 应递增且为正：{v!r}")
    return s


def dist(a: list[int], b: list[int]) -> float:
    return math.hypot(a[0] - b[0], a[2] - b[2])


@dataclass
class Race:
    idx: int
    id: str
    name: str
    type: str
    laps: int
    reward: int
    start: list[int]
    start_yaw: float
    gates: list[Gate]

    @property
    def circuit(self) -> bool:
        return self.type == "circuit"

    @property
    def type_name(self) -> str:
        return RACE_TYPES.get(self.type, "赛事")

    def length_m(self) -> float:
        pts = [self.start] + [g.pos for g in self.gates]
        if self.circuit:
            lap = sum(dist(self.gates[i].pos, self.gates[(i + 1) % len(self.gates)].pos) for i in range(len(self.gates)))
            return dist(self.start, self.gates[0].pos) + lap * self.laps
        return sum(dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))

    def info(self) -> str:
        km = self.length_m() / 1000
        laps = f" · {self.laps} 圈" if self.circuit else ""
        return f"{self.type_name}{laps} · {km:.1f} km"


@dataclass
class Festival:
    raw: dict
    spawn: list[int]
    spawn_yaw: float
    border_center: list[float]
    border_size: float
    hub: dict
    locations: list[dict] = field(default_factory=list)
    traps: list[dict] = field(default_factory=list)
    zones: list[dict] = field(default_factory=list)
    jumps: list[dict] = field(default_factory=list)
    daruma: list[dict] = field(default_factory=list)
    races: list[Race] = field(default_factory=list)
    labels: list[dict] = field(default_factory=list)


def _unique(items: list[dict], what: str) -> None:
    seen = set()
    for it in items:
        i = it["id"]
        if not ID_RE.match(i):
            raise FestivalError(f"{what} 的 id 只能用 [a-z0-9_]（≤24 字符）：{i!r}")
        if i in seen:
            raise FestivalError(f"{what} 的 id 重复：{i!r}")
        seen.add(i)


def load_festival(path: Path | str) -> Festival:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if raw.get("version") != 1:
        raise FestivalError(f"只支持 version 1：{raw.get('version')!r}")
    w = raw.get("world", {})
    sp = w.get("spawn") or raw.get("hub", {}).get("spawn")
    spawn = _xyz(sp, "world.spawn")
    border = w.get("border", {})
    hub_raw = raw.get("hub")
    if not hub_raw:
        raise FestivalError("缺少 hub")
    hs = _xyz(hub_raw.get("spawn", sp), "hub.spawn")
    hub = {
        "name": clean_text(hub_raw.get("name", "樱途节日中心"), "hub.name"),
        "spawn": hs, "spawn_yaw": _yaw((hub_raw.get("spawn") or sp)[3] if len(hub_raw.get("spawn") or sp) > 3 else 0),
        "garage": _xyz(hub_raw.get("garage", hs), "hub.garage"),
        "car_spawn": _xyz(hub_raw.get("car_spawn", hs), "hub.car_spawn"),
        "car_yaw": _yaw((hub_raw.get("car_spawn") or [0, 0, 0, 0])[3] if len(hub_raw.get("car_spawn") or []) > 3 else 0),
        "showroom": [(_xyz(s, "hub.showroom[]"), _yaw(s[3] if len(s) > 3 else 0)) for s in hub_raw.get("showroom", [])],
    }
    f = Festival(raw=raw, spawn=spawn, spawn_yaw=_yaw(sp[3] if len(sp) > 3 else 0),
                 border_center=[float(a) for a in border.get("center", [0, 0])], border_size=float(border.get("size", 0)),
                 hub=hub)
    for d in raw.get("locations", []):
        cs = d.get("car_spawn") or list(d["pos"]) + [d.get("yaw", 0)]
        f.locations.append({"id": d["id"], "name": clean_text(d["name"], "locations.name"), "pos": _xyz(d["pos"], "locations.pos"),
                            "yaw": _yaw(d.get("yaw")), "radius": int(d.get("radius", 64)),
                            "car_spawn": _xyz(cs, "locations.car_spawn"), "car_yaw": _yaw(cs[3] if len(cs) > 3 else d.get("yaw", 0))})
    for d in raw.get("speed_traps", []):
        f.traps.append({"id": d["id"], "name": clean_text(d["name"], "speed_traps.name"), "gate": _gate(d, "speed_traps"),
                        "stars": _stars(d.get("stars_kmh"), "speed_traps.stars_kmh")})
    for d in raw.get("speed_zones", []):
        a, b = _gate(d["a"], "speed_zones.a"), _gate(d["b"], "speed_zones.b")
        f.zones.append({"id": d["id"], "name": clean_text(d["name"], "speed_zones.name"), "a": a, "b": b,
                        "dist": max(1, int(round(dist(a.pos, b.pos)))), "stars": _stars(d.get("stars_kmh"), "speed_zones.stars_kmh")})
    for d in raw.get("danger_signs", []):
        f.jumps.append({"id": d["id"], "name": clean_text(d["name"], "danger_signs.name"), "gate": _gate(d, "danger_signs"),
                        "stars": _stars(d.get("stars_m"), "danger_signs.stars_m")})
    for d in raw.get("daruma", []):
        f.daruma.append({"id": d["id"], "pos": _xyz(d["pos"], "daruma.pos"), "hint": clean_text(d.get("hint") or "某处", "daruma.hint")})
    for i, d in enumerate(raw.get("races", [])):
        st = d.get("start")
        gates = [_gate(g, f"races[{d.get('id')}].gates") for g in d.get("gates", [])]
        r = Race(i, d["id"], clean_text(d["name"], "races.name"), str(d.get("type", "road")), max(1, int(d.get("laps", 1))),
                 max(0, int(d.get("reward", 1000))), _xyz(st, "races.start"), _yaw(st[3] if len(st) > 3 else 0), gates)
        if r.type not in RACE_TYPES:
            raise FestivalError(f"赛事 {r.id} 的 type 不认识：{r.type!r}")
        if len(gates) < (2 if r.circuit else 1):
            raise FestivalError(f"赛事 {r.id} 的门太少（环形赛至少 2 个，其他至少 1 个）")
        if len(r.name) > 32:
            raise FestivalError(f"赛事名最多 32 字：{r.name!r}")
        f.races.append(r)
    for d in raw.get("labels", []):
        f.labels.append({"pos": _xyz(d["pos"], "labels.pos"), "text": str(d["text"]), "scale": float(d.get("scale", 2.0))})
    _unique(f.locations, "locations")
    _unique(f.traps, "speed_traps")
    _unique(f.zones, "speed_zones")
    _unique(f.jumps, "danger_signs")
    _unique(f.daruma, "daruma")
    _unique([{"id": r.id} for r in f.races], "races")
    return f


# ---------------- 车辆目录 ----------------

def _norm_car(d: dict) -> dict:
    cid = d.get("id") or d.get("car_id") or d.get("CarId")
    if not cid:
        raise FestivalError(f"catalog 里有车缺 id：{d!r}")
    if ":" not in cid:
        cid = f"sakura_cars:{cid}"
    names = d.get("names") or d.get("name") or {}
    if isinstance(names, str):
        names = {"zh_cn": names}
    zh = names.get("zh_cn") or names.get("en_us") or cid
    cls = str(d.get("class") or d.get("tier") or d.get("rating") or "C").strip()
    price = d.get("price", d.get("suggested_price", 0))
    ns, path = cid.split(":", 1)
    spec = []
    if d.get("drive"):
        spec.append(str(d["drive"]))
    if d.get("power_ps"):
        spec.append(f"{int(d['power_ps'])} PS")
    if d.get("mass_kg"):
        spec.append(f"{int(d['mass_kg'])} kg")
    typ = d.get("type")
    typ = (typ.get("zh_cn") if isinstance(typ, dict) else typ) or ""
    return {"id": cid, "zh": clean_text(zh, "car name"), "class": clean_text(cls, "car class")[:6], "price": max(0, int(price)),
            "translate": f"car.{ns}.{path}", "tag": f"sk.c.{ns}.{path}",
            "spec": clean_text(" · ".join(spec), "car spec") if spec else "", "type": clean_text(typ, "car type") if typ else ""}


def load_catalog(path: Path | str | None) -> list[dict]:
    p = Path(path) if path else None
    if p is None or not p.is_file():
        p = ROOT / "festival" / "catalog_fallback.json"
    raw = json.loads(p.read_text(encoding="utf-8"))
    items = raw.get("cars", raw) if isinstance(raw, dict) else raw
    cars = [_norm_car(d) for d in items]
    if not any(c["id"] == KURUMA_DEFAULT["id"] for c in cars):
        cars.append(_norm_car(KURUMA_DEFAULT))
    ids = [c["id"] for c in cars]
    if len(set(ids)) != len(ids):
        raise FestivalError(f"catalog 里车 id 重复：{ids}")
    order = {c["id"]: i for i, c in enumerate(cars)}
    cars.sort(key=lambda c: (c["price"], order[c["id"]]))
    if not any(c["price"] == 0 for c in cars):
        raise FestivalError("catalog 里至少要有一台价格 0 的起步车")
    return cars
