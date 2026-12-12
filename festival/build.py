#!/usr/bin/env python3
"""生成樱途节日数据包 sakura_festival（26.3，pack_format 121）和烘焙用的实体命令。

  .venv/Scripts/python -m festival.build --festival out/map/festival.json
        [--catalog carpacks/sakura_cars/catalog.json] [--out pack/datapacks/sakura_festival]
        [--commands out/festival/bake_commands.txt]

输出逐字节可复现（文件按路径排序写出，不含时间戳）。命名约定见 docs/festival.md。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from festival.model import Festival, Race, cube_box, load_catalog, load_festival  # noqa: E402
from festival.snbt import B, F, Raw, q, snbt, t  # noqa: E402

NS = "sakura"
VERSION = "1.0.0"
TIER_REWARD = (500, 500, 1000)       # 测速/区间/飞跃：首次达到 1/2/3 星分别奖励
DARUMA_REWARD = 1000
LOCATION_REWARD = 500
DARUMA_ALL_REWARD = 20000
RICH = 100000                         # 累计积分成就
HUB_RADIUS = 96                       # 在节日中心这么近时领车出现在中心车位

STATIC_OBJ = [  # (名, 准则, 显示名)
    ("sk.cr", "dummy", "樱途积分"), ("sk.crt", "dummy", "累计积分"), ("sk.pid", "dummy", None),
    ("sk.t", "dummy", None), ("sk.tmp", "dummy", None), ("sk.const", "dummy", None),
    ("sk.x", "dummy", None), ("sk.z", "dummy", None), ("sk.px", "dummy", None), ("sk.pz", "dummy", None),
    ("sk.dx", "dummy", None), ("sk.dz", "dummy", None), ("sk.spd", "dummy", "车速 ×10"),
    ("sk.in", "dummy", None), ("sk.wasin", "dummy", None),
    ("sk.lt", "dummy", None), ("sk.lzg", "dummy", None), ("sk.ljp", "dummy", None),
    ("sk.zid", "dummy", None), ("sk.zt", "dummy", None),
    ("sk.jid", "dummy", None), ("sk.jst", "dummy", None), ("sk.jt", "dummy", None),
    ("sk.jx", "dummy", None), ("sk.jz", "dummy", None), ("sk.ddx", "dummy", None), ("sk.ddz", "dummy", None),
    ("sk.rid", "dummy", None), ("sk.rst", "dummy", None), ("sk.rg", "dummy", None), ("sk.rlap", "dummy", None),
    ("sk.rt", "dummy", None), ("sk.rcd", "dummy", None), ("sk.still", "dummy", None), ("sk.rzone", "dummy", None),
    ("sk.away", "dummy", None),
    ("sk.lastcar", "dummy", None), ("sk.spawnw", "dummy", None), ("sk.welcome", "dummy", None), ("sk.own", "dummy", None),
    ("sk.left", "minecraft.custom:minecraft.leave_game", None),
    ("sk.ndar", "dummy", "达摩"), ("sk.nloc", "dummy", "地点"), ("sk.nstar", "dummy", "星"), ("sk.nrace", "dummy", "完成赛事"),
    ("sk.ncar", "dummy", "车辆"),
    ("sk.menu", "trigger", None), ("sk.car", "trigger", None), ("sk.buy", "trigger", None), ("sk.buyok", "trigger", None),
    ("sk.go", "trigger", None),
]
TRIGGERS = ["sk.menu", "sk.car", "sk.buy", "sk.buyok", "sk.go"]
PER_PLAYER = [o for o, c, _ in STATIC_OBJ if c == "dummy" and o not in ("sk.t", "sk.tmp", "sk.const", "sk.own")]
CONSTS = [5, 10, 60, 72, 100, 1000, 6000]

TIME = [{"score": {"name": "#m", "objective": "sk.tmp"}}, ":", {"score": {"name": "#s10", "objective": "sk.tmp"}},
        {"score": {"name": "#s1", "objective": "sk.tmp"}}, ".", {"score": {"name": "#c10", "objective": "sk.tmp"}},
        {"score": {"name": "#c1", "objective": "sk.tmp"}}]


def c5(v: int) -> str:
    """方块坐标 → 方块中心（负数也对：-40 → -39.5）。"""
    return f"{v + 0.5:g}"


def cy(v: int, dy: float) -> str:
    return f"{v + dy:g}"


def sc(name: str, obj: str = "sk.tmp", **kw) -> dict:
    d = {"score": {"name": name, "objective": obj}}
    d.update(kw)
    return d


def stars(k: int) -> list[dict]:
    return [t("★" * k, "gold"), t("☆" * (3 - k), "dark_gray")] if k < 3 else [t("★★★", "gold")]


def run_cmd(cmd: str) -> dict:
    return {"type": "minecraft:run_command", "command": cmd}


def button(label, cmd: str | None, tooltip=None, width: int = 200) -> dict:
    d: dict = {"label": label}
    if tooltip is not None:
        d["tooltip"] = tooltip
    d["width"] = width
    if cmd:
        d["action"] = run_cmd(cmd)
    return d


def car_tip(c: dict) -> str:
    return " · ".join(x for x in (f"等级 {c['class']}", c.get("type", ""), c.get("spec", "")) if x)


def car_label(car: dict, owned: bool) -> dict:
    name = {"translate": car["translate"], "fallback": car["zh"]}
    if owned:
        return t("", None, extra=[t("✔ ", "green"), name, t(f"  {car['class']}", "aqua")])
    return t("", None, extra=[t("◇ ", "gray"), dict(name, color="gray"), t(f"  {car['price']:,}", "gold")])


class Pack:
    def __init__(self, fest: Festival, cars: list[dict]):
        self.f = fest
        self.cars = cars
        self.files: dict[str, str] = {}

    # ---------------- 写文件 ----------------
    def fn(self, name: str, lines: list[str] | str) -> None:
        if isinstance(lines, str):
            lines = lines.strip("\n").splitlines()
        body = "\n".join(l.rstrip() for l in lines if l is not None).strip("\n") + "\n"
        self.files[f"data/{NS}/function/{name}.mcfunction"] = body

    def js(self, path: str, obj) -> None:
        self.files[path] = json.dumps(obj, ensure_ascii=False, indent=2) + "\n"

    # ---------------- 总装 ----------------
    def build(self) -> dict[str, str]:
        self.meta()
        self.registry_bits()
        self.load_tick()
        self.player()
        self.util()
        self.drive()
        self.traps_zones_jumps()
        self.collectibles()
        self.races()
        self.garage()
        self.travel()
        self.menus()
        self.world()
        self.guide()
        self.advancements()
        return dict(sorted(self.files.items()))

    def meta(self) -> None:
        self.js("pack.mcmeta", {"pack": {"description": f"樱途 SAKURA ROAD · 节日玩法 {VERSION}", "min_format": 121, "max_format": 121}})
        self.js("data/minecraft/tags/function/load.json", {"values": [f"{NS}:load"]})
        self.js("data/minecraft/tags/function/tick.json", {"values": [f"{NS}:tick"]})
        self.js("data/minecraft/tags/dialog/pause_screen_additions.json", {"values": [f"{NS}:menu"]})
        self.js("data/minecraft/tags/dialog/quick_actions.json", {"values": [f"{NS}:menu"]})

    def registry_bits(self) -> None:
        self.js(f"data/{NS}/predicate/in_car.json", {
            "type": "minecraft:entity_properties", "entity": "this",
            "predicate": {"minecraft:vehicle": {"minecraft:entity_type": "kurumamod:car"}}})
        self.js(f"data/{NS}/tags/block/passable.json", {"values": [
            "#minecraft:air", "minecraft:short_grass", "minecraft:tall_grass", "minecraft:fern", "minecraft:large_fern",
            "minecraft:light", "minecraft:snow", "minecraft:dead_bush"]})

        def score_f(obj: str) -> dict:
            return {"type": "minecraft:from_int", "input": {"type": "minecraft:score", "target": "target_entity", "score": obj}}
        # 车速（km/h ×10）：每 tick 位移（毫米）× 20 tick/s ÷ 1000 × 3.6 × 10 = × 0.72
        self.js(f"data/{NS}/context_float_provider/speed.json", {
            "type": "minecraft:mul", "inputs": [{"type": "minecraft:length", "inputs": [score_f("sk.dx"), score_f("sk.dz")]}, 0.72]})
        # 飞跃距离（分米）：毫米 × 0.01
        self.js(f"data/{NS}/context_float_provider/dist_dm.json", {
            "type": "minecraft:mul", "inputs": [{"type": "minecraft:length", "inputs": [score_f("sk.ddx"), score_f("sk.ddz")]}, 0.01]})

    # ---------------- load / tick ----------------
    def all_objectives(self) -> list[tuple[str, str, str | None]]:
        objs = list(STATIC_OBJ)
        for tr in self.f.traps:
            objs += [(f"sk.t.{tr['id']}", "dummy", None), (f"sk.ts.{tr['id']}", "dummy", None)]
        for z in self.f.zones:
            objs += [(f"sk.z.{z['id']}", "dummy", None), (f"sk.zs.{z['id']}", "dummy", None)]
        for j in self.f.jumps:
            objs += [(f"sk.j.{j['id']}", "dummy", None), (f"sk.js.{j['id']}", "dummy", None)]
        for r in self.f.races:
            objs += [(f"sk.r.{r.id}", "dummy", None), (f"sk.rc.{r.id}", "dummy", None)]
        return objs

    def load_tick(self) -> None:
        lines = ["# 樱途节日数据包：初始化（/reload 重复执行无害）"]
        for name, crit, disp in self.all_objectives():
            lines.append(f"scoreboard objectives add {name} {crit}" + (f" {snbt(t(disp))}" if disp else ""))
        lines += [f"scoreboard players set #{c} sk.const {c}" for c in CONSTS]
        lines += [f"data modify storage {NS}:data version set value {q(VERSION)}",
                  "execute unless score #next sk.pid matches 1.. run scoreboard players set #next sk.pid 0"]
        self.fn("load", lines)
        self.fn("tick", """
scoreboard players add #t sk.t 1
scoreboard players operation #t5 sk.t = #t sk.t
scoreboard players operation #t5 sk.t %= #5 sk.const
scoreboard players operation #t10 sk.t = #t sk.t
scoreboard players operation #t10 sk.t %= #10 sk.const
scoreboard players operation #t100 sk.t = #t sk.t
scoreboard players operation #t100 sk.t %= #100 sk.const
execute as @a at @s run function sakura:player/tick
execute as @e[type=minecraft:interaction,tag=sk.garage] run function sakura:garage/poll
execute if score #t5 sk.t matches 0 as @e[type=kurumamod:car,tag=sk.show] run function sakura:show/guard
execute if score #t100 sk.t matches 0 run function sakura:gen/showroom
execute if score #t10 sk.t matches 0 run function sakura:gen/markers
""")

    # ---------------- 玩家 ----------------
    def player(self) -> None:
        enable = [f"scoreboard players enable @s {o}" for o in TRIGGERS]
        hub = self.f.hub
        hx, hy, hz = hub["spawn"][0] + 0.5, hub["spawn"][1], hub["spawn"][2] + 0.5
        self.fn("player/tick", [
            "# 每个玩家每 tick（as @a at @s）",
            "execute unless entity @s[tag=sk.joined] run function sakura:player/first_join",
            "execute if score @s sk.left matches 1.. run function sakura:player/rejoin",
            f"execute if entity @s[y=-64,dy=50] run tp @s {hx} {hy} {hz}",
            *enable,
            "execute if score @s sk.menu matches 1.. run function sakura:menu/trigger",
            "execute if score @s sk.car matches 1.. run function sakura:garage/trigger",
            "execute if score @s sk.buy matches 1.. run function sakura:garage/buy_ask",
            "execute if score @s sk.buyok matches 1.. run function sakura:garage/buy",
            "execute if score @s sk.go matches 1.. run function sakura:travel/trigger",
            "execute if score @s sk.welcome matches 1.. run function sakura:player/welcome_tick",
            "execute if score @s sk.spawnw matches 1.. run function sakura:garage/spawn_wait",
            "execute store success score @s sk.in if predicate sakura:in_car",
            "execute if score @s sk.in matches 1 run function sakura:drive/tick",
            "execute if score @s sk.in matches 0 if score @s sk.wasin matches 1 run function sakura:drive/exit",
            "execute if score #t10 sk.t matches 0 run function sakura:gen/discover",
            "function sakura:gen/daruma",
            "execute if score @s sk.in matches 1 unless score @s sk.rst matches 2.. run function sakura:gen/race_zones",
            "execute if score @s sk.rst matches 2.. run function sakura:race/tick",
        ])
        hub = self.f.hub
        self.fn("player/first_join", [
            "tag @s add sk.joined",
            "gamemode adventure @s",
            "scoreboard players add #next sk.pid 1",
            "scoreboard players operation @s sk.pid = #next sk.pid",
            "function sakura:gen/init_scores",
            "function sakura:gen/starter_cars",
            "function sakura:guide/give",
            "advancement grant @s only sakura:root",
            "scoreboard players set @s sk.welcome 60",
            f"spawnpoint @s {hub['spawn'][0]} {hub['spawn'][1]} {hub['spawn'][2]} {int(hub['spawn_yaw'])} 0",
            # 26.3 单人存档里新玩家偶尔会被放到出生柱最底下（y=-63）：首次进入直接送到广场
            f"tp @s {hx} {hy} {hz} {int(hub['spawn_yaw'])} 0",
        ])
        self.fn("player/rejoin", """
# 重新进服：清掉跑到一半的状态（赛事 / 飞跃 / 区间），补上更新后新增的计分项
scoreboard players set @s sk.left 0
scoreboard players set @s sk.rst 0
scoreboard players set @s sk.rid 0
scoreboard players set @s sk.jst 0
scoreboard players set @s sk.zid 0
scoreboard players set @s sk.wasin 0
scoreboard players set @s sk.still 0
scoreboard players set @s sk.spawnw 0
function sakura:gen/init_scores
function sakura:gen/starter_cars
""")
        self.fn("player/welcome_tick", """
scoreboard players remove @s sk.welcome 1
execute if score @s sk.welcome matches 0 run dialog show @s sakura:welcome
""")
        inits = [f"scoreboard players add @s {o} 0" for o in PER_PLAYER]
        for name, crit, _ in self.all_objectives()[len(STATIC_OBJ):]:
            inits.append(f"scoreboard players add @s {name} 0")
        self.fn("gen/init_scores", inits)
        starter = []
        for c in self.cars:
            if c["price"] == 0:
                starter += [f"execute unless entity @s[tag={c['tag']}] run scoreboard players add @s sk.ncar 1",
                            f"tag @s add {c['tag']}"]
        self.fn("gen/starter_cars", starter)

    # ---------------- 工具 ----------------
    def util(self) -> None:
        self.fn("util/award", [
            "# 发积分：#amt sk.tmp",
            "scoreboard players operation @s sk.cr += #amt sk.tmp",
            "scoreboard players operation @s sk.crt += #amt sk.tmp",
            f"execute if score @s sk.crt matches {RICH}.. run advancement grant @s only sakura:rich",
        ])
        self.fn("util/star_reward", [
            "# #old → #st 星：按档发奖、加星数",
            "scoreboard players set #amt sk.tmp 0",
            f"execute if score #old sk.tmp matches ..0 if score #st sk.tmp matches 1.. run scoreboard players add #amt sk.tmp {TIER_REWARD[0]}",
            f"execute if score #old sk.tmp matches ..1 if score #st sk.tmp matches 2.. run scoreboard players add #amt sk.tmp {TIER_REWARD[1]}",
            f"execute if score #old sk.tmp matches ..2 if score #st sk.tmp matches 3.. run scoreboard players add #amt sk.tmp {TIER_REWARD[2]}",
            "scoreboard players operation #gain sk.tmp = #st sk.tmp",
            "scoreboard players operation #gain sk.tmp -= #old sk.tmp",
            "execute if score #gain sk.tmp matches 1.. run scoreboard players operation @s sk.nstar += #gain sk.tmp",
            "execute if score #amt sk.tmp matches 1.. run function sakura:util/award",
            "execute if score #st sk.tmp matches 3 run advancement grant @s only sakura:three_stars",
        ])
        ops = [("#cs", "#t", "*=", "#5"), ("#m", "#cs", "/=", "#6000"), ("#s", "#cs", "/=", "#100"), (None, "#s", "%=", "#60"),
               ("#s10", "#s", "/=", "#10"), ("#s1", "#s", "%=", "#10"), ("#c", "#cs", "%=", "#100"),
               ("#c10", "#c", "/=", "#10"), ("#c1", "#c", "%=", "#10")]
        lines = ["# #t sk.tmp（tick）→ #m #s10 #s1 #c10 #c1 和 storage sakura:tmp time"]
        for dst, src, op, k in ops:
            if dst:
                lines.append(f"scoreboard players operation {dst} sk.tmp = {src} sk.tmp")
                lines.append(f"scoreboard players operation {dst} sk.tmp {op} {k} sk.const")
            else:
                lines.append(f"scoreboard players operation {src} sk.tmp {op} {k} sk.const")
        for k in ("m", "s10", "s1", "c10", "c1"):
            lines.append(f"execute store result storage sakura:tmp time.{k} int 1 run scoreboard players get #{k} sk.tmp")
        self.fn("util/fmt_time", lines)

    # ---------------- 驾驶 ----------------
    def drive(self) -> None:
        self.fn("drive/tick", """
# 坐在 Kuruma 车里：用所乘车实体每 tick 的水平位移算车速（km/h ×10）
scoreboard players operation @s sk.px = @s sk.x
scoreboard players operation @s sk.pz = @s sk.z
execute store result score @s sk.x on vehicle run data get entity @s Pos[0] 1000
execute store result score @s sk.z on vehicle run data get entity @s Pos[2] 1000
scoreboard players operation @s sk.dx = @s sk.x
scoreboard players operation @s sk.dx -= @s sk.px
scoreboard players operation @s sk.dz = @s sk.z
scoreboard players operation @s sk.dz -= @s sk.pz
execute store result score @s sk.spd run compute entity @s float sakura:speed 1
execute unless score @s sk.wasin matches 1 run scoreboard players set @s sk.spd 0
execute if score @s sk.spd matches 6000.. run scoreboard players set @s sk.spd 0
scoreboard players set @s sk.wasin 1
function sakura:gen/traps
function sakura:gen/zones
execute if score @s sk.zid matches 1.. run function sakura:zone/tick
function sakura:gen/jumps
execute if score @s sk.jst matches 1.. run function sakura:jump/tick
""")
        self.fn("drive/exit", """
# 刚下车
scoreboard players set @s sk.wasin 0
scoreboard players set @s sk.spd 0
scoreboard players set @s sk.jst 0
scoreboard players set @s sk.zid 0
scoreboard players set @s sk.lt 0
scoreboard players set @s sk.lzg 0
scoreboard players set @s sk.ljp 0
execute if score @s sk.rst matches 2 run function sakura:race/cancel_countdown
""")

    # ---------------- 测速 / 区间 / 飞跃 ----------------
    def _hit_block(self, kind: str, last_obj: str, items: list[tuple[int, str, str]]) -> None:
        """items: (代码, 判定盒选择器, 命中时执行的函数调用)。同一判定盒连续多 tick 只触发一次。"""
        lines = ["scoreboard players set #in sk.tmp 0"]
        lines += [f"execute if entity @s[{box}] run scoreboard players set #in sk.tmp {code}" for code, box, _ in items]
        lines.append(f"execute if score #in sk.tmp matches 1.. unless score #in sk.tmp = @s {last_obj} run function sakura:gen/{kind}_hit")
        lines.append(f"scoreboard players operation @s {last_obj} = #in sk.tmp")
        self.fn(f"gen/{kind}", lines if items else ["# 没有"])
        self.fn(f"gen/{kind}_hit", [f"execute if score #in sk.tmp matches {code} run return run {call}" for code, _, call in items] or ["# 没有"])

    def _result_msgs(self, label: str, name: str, value: list, unit: str, best: list) -> list[str]:
        """按 #st 星数显示 actionbar；有奖励时再发一行聊天。"""
        out = []
        for k in range(4):
            comp = [t(f"{label}「{name}」 ", "aqua"), *value, t(f" {unit}  ", "white"), *stars(k), t("  最佳 ", "gray"), *best]
            out.append(f"execute if score #st sk.tmp matches {k} run title @s actionbar {snbt(comp)}")
        out.append("execute if score #amt sk.tmp matches 1.. run tellraw @s " + snbt(
            [t("★ ", "gold"), t(f"{label}「{name}」达成 ", "white"), sc("#st", color="gold"), t(" 星  +", "green"),
             sc("#amt", color="green"), t(" 积分", "green")]))
        out.append("execute if score #pb sk.tmp matches 1 run playsound minecraft:entity.experience_orb.pickup master @s ~ ~ ~ 0.8 1.4")
        return out

    def _stars_calc(self, best_obj: str, star_obj: str, s: list[int]) -> list[str]:
        return [
            "scoreboard players set #st sk.tmp 0",
            f"execute if score #v sk.tmp matches {s[0]}.. run scoreboard players set #st sk.tmp 1",
            f"execute if score #v sk.tmp matches {s[1]}.. run scoreboard players set #st sk.tmp 2",
            f"execute if score #v sk.tmp matches {s[2]}.. run scoreboard players set #st sk.tmp 3",
            f"scoreboard players operation #old sk.tmp = @s {star_obj}",
            "scoreboard players set #pb sk.tmp 0",
            f"execute if score #v sk.tmp > @s {best_obj} run scoreboard players set #pb sk.tmp 1",
            f"execute if score #pb sk.tmp matches 1 run scoreboard players operation @s {best_obj} = #v sk.tmp",
            f"execute if score #st sk.tmp > #old sk.tmp run scoreboard players operation @s {star_obj} = #st sk.tmp",
            "function sakura:util/star_reward",
        ]

    def traps_zones_jumps(self) -> None:
        f = self.f
        # 测速点
        items = []
        for i, tr in enumerate(f.traps, 1):
            fn = f"gen/trap/{tr['id']}"
            items.append((i, tr["gate"].box.sel(), f"function sakura:{fn}"))
            self.fn(fn, [
                f"# 测速点 {tr['id']} {tr['name']}  星级 {tr['stars']} km/h",
                "scoreboard players operation #v sk.tmp = @s sk.spd",
                "scoreboard players operation #v sk.tmp /= #10 sk.const",
                *self._stars_calc(f"sk.t.{tr['id']}", f"sk.ts.{tr['id']}", tr["stars"]),
                "advancement grant @s only sakura:first_trap",
                *self._result_msgs("测速点", tr["name"], [sc("#v", color="white", bold=True)], "km/h",
                                   [sc("@s", f"sk.t.{tr['id']}", color="gray")]),
            ])
        self._hit_block("traps", "sk.lt", items)

        # 区间测速：a 门代码 2k-1，b 门代码 2k
        items = []
        for k, z in enumerate(f.zones, 1):
            items.append((2 * k - 1, z["a"].box.sel(), f"function sakura:gen/zone/{z['id']}_a"))
            items.append((2 * k, z["b"].box.sel(), f"function sakura:gen/zone/{z['id']}_b"))
            self.fn(f"gen/zone/{z['id']}_a", [
                f"scoreboard players set @s sk.zid {k}",
                "scoreboard players set @s sk.zt 0",
                f"title @s actionbar {snbt([t('区间测速开始「' + z['name'] + '」', 'aqua'), t(f'  全长 {z['dist']} m', 'gray')])}",
                "playsound minecraft:block.note_block.hat master @s ~ ~ ~ 1 1.2",
            ])
            self.fn(f"gen/zone/{z['id']}_b", [
                f"execute unless score @s sk.zid matches {k} run return 0",
                "scoreboard players set @s sk.zid 0",
                "execute if score @s sk.zt matches ..0 run return 0",
                f"scoreboard players set #v sk.tmp {z['dist']}",
                "scoreboard players operation #v sk.tmp *= #72 sk.const",
                "scoreboard players operation #v sk.tmp /= @s sk.zt",
                *self._stars_calc(f"sk.z.{z['id']}", f"sk.zs.{z['id']}", z["stars"]),
                "advancement grant @s only sakura:first_zone",
                *self._result_msgs("区间测速", z["name"], [t("平均 ", "white"), sc("#v", color="white", bold=True)], "km/h",
                                   [sc("@s", f"sk.z.{z['id']}", color="gray")]),
            ])
        self._hit_block("zones", "sk.lzg", items)
        self.fn("zone/tick", """
scoreboard players add @s sk.zt 1
execute if score @s sk.zt matches 6000.. run scoreboard players set @s sk.zid 0
""")

        # 飞跃：进起跳判定盒 → 待飞（1）；离地 → 空中（2），记起跳点；落地 → 结算
        items, land = [], []
        for k, j in enumerate(f.jumps, 1):
            box = j["gate"]
            from festival.model import gate_box
            items.append((k, gate_box(box.pos, box.yaw, box.width, depth=8).sel(), f"function sakura:jump/arm {{i:{k}}}"))
            land.append(f"execute if score @s sk.jid matches {k} run return run function sakura:gen/jump/{j['id']}")
            s10 = [s * 10 for s in j["stars"]]
            self.fn(f"gen/jump/{j['id']}", [
                f"# 飞跃 {j['id']} {j['name']}  星级 {j['stars']} m",
                "scoreboard players set @s sk.jst 0",
                "scoreboard players operation @s sk.ddx = @s sk.x",
                "scoreboard players operation @s sk.ddx -= @s sk.jx",
                "scoreboard players operation @s sk.ddz = @s sk.z",
                "scoreboard players operation @s sk.ddz -= @s sk.jz",
                "execute store result score #v sk.tmp run compute entity @s float sakura:dist_dm 1",
                "execute if score #v sk.tmp matches ..50 run return 0",
                *self._stars_calc(f"sk.j.{j['id']}", f"sk.js.{j['id']}", s10),
                "scoreboard players operation #m sk.tmp = #v sk.tmp",
                "scoreboard players operation #m sk.tmp /= #10 sk.const",
                "scoreboard players operation #d sk.tmp = #v sk.tmp",
                "scoreboard players operation #d sk.tmp %= #10 sk.const",
                f"scoreboard players operation #bm sk.tmp = @s sk.j.{j['id']}",
                "scoreboard players operation #bm sk.tmp /= #10 sk.const",
                f"scoreboard players operation #bd sk.tmp = @s sk.j.{j['id']}",
                "scoreboard players operation #bd sk.tmp %= #10 sk.const",
                "advancement grant @s only sakura:first_jump",
                *self._result_msgs("危险标志", j["name"], [t("飞跃 ", "white"), sc("#m", color="white", bold=True), t(".", "white", bold=True),
                                                          sc("#d", color="white", bold=True)], "m",
                                   [sc("#bm", color="gray"), t(".", "gray"), sc("#bd", color="gray"), t(" m", "gray")]),
            ])
        self._hit_block("jumps", "sk.ljp", items)
        self.fn("gen/jump_land", land or ["scoreboard players set @s sk.jst 0"])
        self.fn("jump/arm", """
$execute if score @s sk.jst matches 0 run scoreboard players set @s sk.jid $(i)
execute if score @s sk.jst matches 0 run scoreboard players set @s sk.jt 0
execute if score @s sk.jst matches 0 run scoreboard players set @s sk.jst 1
""")
        self.fn("jump/tick", """
scoreboard players add @s sk.jt 1
scoreboard players set #air sk.tmp 0
execute on vehicle at @s if block ~ ~-0.7 ~ #sakura:passable if block ~ ~-1.7 ~ #sakura:passable run scoreboard players set #air sk.tmp 1
execute if score @s sk.jst matches 1 if score #air sk.tmp matches 1 run function sakura:jump/takeoff
execute if score @s sk.jst matches 1 if score @s sk.jt matches 40.. run scoreboard players set @s sk.jst 0
execute if score @s sk.jst matches 2 if score #air sk.tmp matches 0 run function sakura:gen/jump_land
execute if score @s sk.jst matches 2 if score @s sk.jt matches 400.. run scoreboard players set @s sk.jst 0
""")
        self.fn("jump/takeoff", """
scoreboard players set @s sk.jst 2
scoreboard players set @s sk.jt 0
scoreboard players operation @s sk.jx = @s sk.px
scoreboard players operation @s sk.jz = @s sk.pz
""")

    # ---------------- 收集与发现 ----------------
    def collectibles(self) -> None:
        f = self.f
        n = len(f.daruma)
        lines = []
        for d in f.daruma:
            lines.append(f"execute unless entity @s[tag=sk.d.{d['id']}] if entity @s[{cube_box(d['pos'], 2, 2, 3).sel()}] "
                         f"run function sakura:daruma/get {{id:{q(d['id'])}}}")
        self.fn("gen/daruma", lines or ["# 没有"])
        self.fn("daruma/get", [
            "$tag @s add sk.d.$(id)",
            "scoreboard players add @s sk.ndar 1",
            f"scoreboard players set #amt sk.tmp {DARUMA_REWARD}",
            "function sakura:util/award",
            "title @s times 5 40 10",
            "title @s title {text:\"\"}",
            f"title @s subtitle {snbt([t('达摩 ', 'red'), sc('@s', 'sk.ndar', color='white'), t(f' / {n}', 'gray'), t(f'   +{DARUMA_REWARD} 积分', 'gold')])}",
            "playsound minecraft:entity.player.levelup master @s ~ ~ ~ 0.8 1.6",
            "particle minecraft:totem_of_undying ~ ~1 ~ 0.6 0.8 0.6 0.3 40 normal @s",
            "function sakura:gen/daruma_progress",
        ])
        prog = ["advancement grant @s only sakura:daruma_1"]
        if n >= 10:
            prog.append("execute if score @s sk.ndar matches 10.. run advancement grant @s only sakura:daruma_10")
        if n:
            prog += [f"execute if score @s sk.ndar matches {n}.. unless entity @s[advancements={{sakura:daruma_all=true}}] "
                     f"run function sakura:daruma/all"]
        self.fn("gen/daruma_progress", prog)
        self.fn("daruma/all", [
            "advancement grant @s only sakura:daruma_all",
            f"scoreboard players set #amt sk.tmp {DARUMA_ALL_REWARD}",
            "function sakura:util/award",
            "tellraw @s " + snbt([t("✿ 全部达摩收集完成！", "gold", bold=True), t(f"  +{DARUMA_ALL_REWARD:,} 积分", "green")]),
            "playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1",
        ])
        # 地点与赛事发现（每 10 tick）
        nl = len(f.locations)
        lines = []
        for loc in f.locations:
            x, y, z = loc["pos"]
            lines.append(f"execute unless entity @s[tag=sk.l.{loc['id']}] positioned {x} {y} {z} if entity @s[distance=..{loc['radius']}] "
                         f"run function sakura:loc/found {{id:{q(loc['id'])},name:{q(loc['name'])}}}")
        for r in f.races:
            x, y, z = r.start
            lines.append(f"execute unless entity @s[tag=sk.rd.{r.id}] positioned {x} {y} {z} if entity @s[distance=..64] "
                         f"run function sakura:race/found {{id:{q(r.id)},name:{q(r.name)},info:{q(r.info())}}}")
        self.fn("gen/discover", lines or ["# 没有"])
        self.fn("loc/found", [
            "$tag @s add sk.l.$(id)",
            "scoreboard players add @s sk.nloc 1",
            f"scoreboard players set #amt sk.tmp {LOCATION_REWARD}",
            "function sakura:util/award",
            "title @s times 10 50 15",
            "title @s title {text:\"\"}",
            "$title @s subtitle [{text:\"发现新地点  \",color:\"aqua\"},{text:\"$(name)\",color:\"white\",bold:true},"
            f"{{text:\"   +{LOCATION_REWARD} 积分 · 可在菜单里快速旅行\",color:\"gray\"}}]",
            "playsound minecraft:block.note_block.chime master @s ~ ~ ~ 1 1.2",
            f"execute if score @s sk.nloc matches {max(1, nl)}.. run advancement grant @s only sakura:explorer",
        ])
        self.fn("race/found", [
            "$tag @s add sk.rd.$(id)",
            "$tellraw @s [{text:\"◆ 发现赛事 \",color:\"gold\"},{text:\"$(name)\",color:\"white\",bold:true},{text:\"  $(info)\",color:\"gray\"},"
            "{text:\"\\n   开到发光的赛事牌下停稳 2 秒即可开始；菜单「赛事」里可以随时传送过来。\",color:\"gray\"}]",
        ])

    # ---------------- 赛事 ----------------
    def races(self) -> None:
        f = self.f
        total = len(f.races)
        zones = ["scoreboard players set @s sk.rzone 0"]
        dispatch = []
        for r in f.races:
            sb = cube_box(r.start, 5, 2, 4).sel()
            g0 = 1 if r.circuit else 0
            zones.append(f"execute if entity @s[{sb}] run function sakura:race/zone "
                         f"{{i:{r.idx + 1},g0:{g0},name:{q(r.name)},info:{q(r.info())}}}")
            dispatch.append(f"execute if score @s sk.rid matches {r.idx + 1} run return run function sakura:gen/race/{r.id}/tick")
            self._race_fns(r, total)
        zones += ["execute if score @s sk.rzone matches 0 run scoreboard players set @s sk.still 0",
                  "execute if score @s sk.rzone matches 0 if score @s sk.rst matches 1 run scoreboard players set @s sk.rst 0"]
        self.fn("gen/race_zones", zones if f.races else ["# 没有"])
        self.fn("gen/race_dispatch", dispatch or ["scoreboard players set @s sk.rst 0"])
        self.fn("race/zone", """
$scoreboard players set @s sk.rzone $(i)
# 刚完赛 / 放弃后要先离开起点区（sk.still 为负），免得停在原地又自动发车
execute if score @s sk.still matches ..-1 run return 0
scoreboard players set @s sk.rst 1
execute if score @s sk.spd matches ..20 run scoreboard players add @s sk.still 1
execute if score @s sk.spd matches 21.. run scoreboard players set @s sk.still 0
$execute if score #t5 sk.t matches 0 run title @s actionbar [{text:"赛事「$(name)」 ",color:"gold"},{text:"$(info)  ·  停稳 2 秒开始",color:"white"}]
$execute if score @s sk.still matches 40.. run function sakura:race/countdown_begin {i:$(i),g0:$(g0),name:"$(name)",info:"$(info)"}
""")
        self.fn("race/countdown_begin", """
$scoreboard players set @s sk.rid $(i)
$scoreboard players set @s sk.rg $(g0)
scoreboard players set @s sk.rst 2
scoreboard players set @s sk.rcd 70
scoreboard players set @s sk.rt 0
scoreboard players set @s sk.rlap 0
scoreboard players set @s sk.away 0
scoreboard players set @s sk.still 0
title @s times 0 25 5
$title @s subtitle {text:"$(info)",color:"white"}
$title @s title {text:"$(name)",color:"gold"}
playsound minecraft:block.note_block.bell master @s ~ ~ ~ 1 0.8
""")
        self.fn("race/tick", """
execute if score @s sk.rst matches 2 run function sakura:race/countdown
execute if score @s sk.rst matches 3 run function sakura:race/running
""")
        self.fn("race/countdown", """
scoreboard players remove @s sk.rcd 1
execute if score @s sk.in matches 0 run return run function sakura:race/cancel_countdown
execute if score @s sk.spd matches 31.. run return run function sakura:race/false_start
execute if score @s sk.rcd matches 60 run title @s title {text:"3",color:"red",bold:true}
execute if score @s sk.rcd matches 60 run playsound minecraft:block.note_block.pling master @s ~ ~ ~ 1 0.9
execute if score @s sk.rcd matches 40 run title @s title {text:"2",color:"gold",bold:true}
execute if score @s sk.rcd matches 40 run playsound minecraft:block.note_block.pling master @s ~ ~ ~ 1 0.9
execute if score @s sk.rcd matches 20 run title @s title {text:"1",color:"yellow",bold:true}
execute if score @s sk.rcd matches 20 run playsound minecraft:block.note_block.pling master @s ~ ~ ~ 1 0.9
execute if score @s sk.rcd matches ..0 run function sakura:race/go
""")
        self.fn("race/go", """
scoreboard players set @s sk.rst 3
scoreboard players set @s sk.rt 0
title @s subtitle {text:""}
title @s title {text:"GO!",color:"green",bold:true}
playsound minecraft:block.note_block.pling master @s ~ ~ ~ 1 1.8
""")
        self.fn("race/false_start", """
scoreboard players set @s sk.rst 0
scoreboard players set @s sk.rid 0
scoreboard players set @s sk.still 0
title @s subtitle {text:"发车前请停稳，重新停 2 秒再开始",color:"white"}
title @s title {text:"抢跑！",color:"red",bold:true}
playsound minecraft:block.note_block.bass master @s ~ ~ ~ 1 0.6
""")
        self.fn("race/cancel_countdown", """
scoreboard players set @s sk.rst 0
scoreboard players set @s sk.rid 0
title @s clear
""")
        self.fn("race/running", """
scoreboard players add @s sk.rt 1
execute if score @s sk.in matches 0 run scoreboard players add @s sk.away 1
execute if score @s sk.in matches 1 run scoreboard players set @s sk.away 0
execute if score @s sk.away matches 1 run title @s actionbar {text:"回到车上继续比赛（10 秒内）",color:"red"}
execute if score @s sk.away matches 200.. run return run function sakura:race/abandon
execute if score @s sk.rt matches 36000.. run return run function sakura:race/abandon
execute if score @s sk.in matches 1 run function sakura:gen/race_dispatch
""")
        self.fn("race/abandon", """
execute unless score @s sk.rst matches 1.. run return 0
scoreboard players set @s sk.rst 0
scoreboard players set @s sk.rid 0
scoreboard players set @s sk.still -1
title @s times 5 40 10
title @s subtitle {text:"随时可以回到起点重新挑战",color:"gray"}
title @s title {text:"赛事已结束",color:"red"}
""")
        self.fn("race/cp", """
scoreboard players add @s sk.rg 1
playsound minecraft:block.note_block.bell master @s ~ ~ ~ 0.8 1.5
""")
        self.fn("race/finish", f"""
# 完赛：$(id) 赛事 id，$(reward) 首次奖励，$(again) 重复完成奖励，$(pb) 刷新纪录额外奖励
scoreboard players set @s sk.rst 0
scoreboard players set @s sk.rid 0
scoreboard players set @s sk.still -1
scoreboard players operation #t sk.tmp = @s sk.rt
function sakura:util/fmt_time
scoreboard players set #first sk.tmp 0
$execute unless score @s sk.rc.$(id) matches 1.. run scoreboard players set #first sk.tmp 1
$scoreboard players add @s sk.rc.$(id) 1
scoreboard players set #pb sk.tmp 0
$execute unless score @s sk.r.$(id) matches 1.. run scoreboard players set #pb sk.tmp 1
$execute if score @s sk.r.$(id) matches 1.. if score @s sk.rt < @s sk.r.$(id) run scoreboard players set #pb sk.tmp 1
$execute if score #pb sk.tmp matches 1 run scoreboard players operation @s sk.r.$(id) = @s sk.rt
$execute if score #first sk.tmp matches 1 run scoreboard players set #amt sk.tmp $(reward)
$execute if score #first sk.tmp matches 0 run scoreboard players set #amt sk.tmp $(again)
$execute if score #first sk.tmp matches 0 if score #pb sk.tmp matches 1 run scoreboard players add #amt sk.tmp $(pb)
function sakura:util/award
execute if score #first sk.tmp matches 1 run scoreboard players add @s sk.nrace 1
title @s times 5 70 20
title @s subtitle {snbt(TIME)}
title @s title {snbt(t('完赛！', 'gold', bold=True))}
$tellraw @s [{{text:"🏁 ",color:"gold"}},{{text:"$(name) 完赛  ",color:"white",bold:true}},{snbt(TIME)[1:-1]},{{text:"  +",color:"green"}},{{score:{{name:"#amt",objective:"sk.tmp"}},color:"green"}},{{text:" 积分",color:"green"}}]
execute if score #pb sk.tmp matches 1 run tellraw @s {{text:"   个人最佳纪录！",color:"aqua"}}
advancement grant @s only sakura:first_race
execute if score @s sk.nrace matches {max(1, total)}.. run advancement grant @s only sakura:all_races
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1
""")

    def _race_fns(self, r: Race, total: int) -> None:
        n = len(r.gates)
        base = f"gen/race/{r.id}"
        lines = [f"# {r.name}（{r.type_name}，{n} 个门，{'第 0 个门是起终点线' if r.circuit else '最后一个门是终点'}）"]
        finish = (f"function sakura:race/finish {{id:{q(r.id)},name:{q(r.name)},reward:{r.reward},"
                  f"again:{r.reward // 5},pb:{r.reward // 10}}}")
        for k, g in enumerate(r.gates):
            box = g.box.sel()
            if r.circuit:
                if k == 0:
                    act = f"function sakura:{base}/lap"
                else:
                    act = "function sakura:race/cp"
            else:
                act = finish if k == n - 1 else "function sakura:race/cp"
            lines.append(f"execute if score @s sk.rg matches {k} if entity @s[{box}] run return run {act}")
        if r.circuit:
            lines.insert(1, f"execute if score @s sk.rg matches {n}.. run scoreboard players set @s sk.rg 0")
        for k, g in enumerate(r.gates):
            x, y, z = g.pos
            lines.append(f"execute if score #t5 sk.t matches 0 if score @s sk.rg matches {k} "
                         f"run particle minecraft:end_rod {c5(x)} {y + 1} {c5(z)} 0.5 2.5 0.5 0.01 16 force @s")
        lines.append(f"execute if score #t5 sk.t matches 0 run function sakura:{base}/hud")
        self.fn(f"{base}/tick", lines)
        if r.circuit:
            self.fn(f"{base}/lap", [
                "scoreboard players add @s sk.rlap 1",
                f"execute if score @s sk.rlap matches {r.laps}.. run return run {finish}",
                "scoreboard players set @s sk.rg 1",
                "title @s times 0 30 10",
                "title @s title {text:\"\"}",
                f"title @s subtitle {snbt([t('第 ', 'gold'), sc('@s', 'sk.rlap', color='gold'), t(f' / {r.laps} 圈完成', 'gold')])}",
                "playsound minecraft:block.note_block.bell master @s ~ ~ ~ 1 1.8",
            ])
            prog = [t(f"{r.name}  ", "gold"), t("第 ", "gray"), sc("#lap"), t(f"/{r.laps} 圈", "gray"),
                    t("  CP ", "gray"), sc("#cp", color="white"), t(f"/{n - 1}  ", "gray")]
            pre = ["scoreboard players operation #lap sk.tmp = @s sk.rlap", "scoreboard players add #lap sk.tmp 1",
                   "scoreboard players operation #cp sk.tmp = @s sk.rg", "scoreboard players remove #cp sk.tmp 1",
                   f"execute if score @s sk.rg matches 0 run scoreboard players set #cp sk.tmp {n - 1}"]
        else:
            prog = [t(f"{r.name}  ", "gold"), t("CP ", "gray"), sc("@s", "sk.rg", color="white"), t(f"/{n}  ", "gray")]
            pre = []
        self.fn(f"{base}/hud", [
            *pre,
            "scoreboard players operation #t sk.tmp = @s sk.rt",
            "function sakura:util/fmt_time",
            f"title @s actionbar {snbt(prog + TIME)}",
        ])

    # ---------------- 车库 ----------------
    def garage(self) -> None:
        f, cars = self.f, self.cars
        ncar = len(cars)
        trig, ask, buy, last, lst = [], [], [], [], []
        for i, c in enumerate(cars, 1):
            trig += [f"execute if score @s sk.car matches {i} if entity @s[tag={c['tag']}] run function sakura:garage/spawn {{i:{i},id:{q(c['id'])}}}",
                     f"execute if score @s sk.car matches {i} unless entity @s[tag={c['tag']}] run tellraw @s "
                     + snbt(t(f"{c['zh']} 还没解锁：在车库里用积分解锁。", "red"))]
            ask += [f"execute if score @s sk.buy matches {i} if entity @s[tag={c['tag']}] run function sakura:garage/spawn {{i:{i},id:{q(c['id'])}}}",
                    f"execute if score @s sk.buy matches {i} unless entity @s[tag={c['tag']}] run function sakura:ui/buy_ask "
                    f"{{i:{i},name:{q(c['zh'])},price:{c['price']}}}"]
            buy += [f"execute if score @s sk.buyok matches {i} unless entity @s[tag={c['tag']}] if score @s sk.cr matches {c['price']}.. "
                    f"run function sakura:garage/bought {{i:{i},id:{q(c['id'])},tag:{q(c['tag'])},name:{q(c['zh'])},price:{c['price']}}}",
                    f"execute if score @s sk.buyok matches {i} unless entity @s[tag={c['tag']}] unless score @s sk.cr matches {c['price']}.. "
                    f"run tellraw @s " + snbt(t(f"积分不够：解锁 {c['zh']} 需要 {c['price']:,} 积分。", "red"))]
            last.append(f"execute if score @s sk.lastcar matches {i} run return run function sakura:garage/spawn {{i:{i},id:{q(c['id'])}}}")
            lst += [f"execute if entity @s[tag={c['tag']}] run data modify storage sakura:ui actions append value "
                    + snbt(button(car_label(c, True), f"/trigger sk.car set {i}", t(car_tip(c) + " · 点击在身边领车"))),
                    f"execute unless entity @s[tag={c['tag']}] run data modify storage sakura:ui actions append value "
                    + snbt(button(car_label(c, False), f"/trigger sk.buy set {i}", t(car_tip(c) + f" · 解锁需要 {c['price']:,} 积分")))]
        self.fn("gen/car_trigger", trig)
        self.fn("gen/buy_ask", ask)
        self.fn("gen/buy", buy)
        self.fn("gen/spawn_last", last)
        self.fn("gen/garage_list", lst)
        self.fn("garage/trigger", """
function sakura:gen/car_trigger
scoreboard players set @s sk.car 0
""")
        self.fn("garage/buy_ask", """
function sakura:gen/buy_ask
scoreboard players set @s sk.buy 0
""")
        self.fn("garage/buy", """
function sakura:gen/buy
scoreboard players set @s sk.buyok 0
""")
        self.fn("garage/bought", f"""
$scoreboard players remove @s sk.cr $(price)
$tag @s add $(tag)
scoreboard players add @s sk.ncar 1
$tellraw @s [{{text:"✔ 解锁了 ",color:"green"}},{{text:"$(name)",color:"white",bold:true}},{{text:"  −$(price) 积分",color:"gray"}}]
playsound minecraft:entity.player.levelup master @s ~ ~ ~ 0.8 1.2
execute if score @s sk.ncar matches {ncar}.. run advancement grant @s only sakura:collector
$function sakura:garage/spawn {{i:$(i),id:"$(id)"}}
""")
        # 领车位置：节日中心附近 → 中心车位；已发现地点范围内 → 该地点车位；否则就在脚下
        hub = f.hub
        hx, hy, hz = hub["spawn"]
        qx, qy, qz = hub["car_spawn"]
        pos = [f"execute positioned {hx} {hy} {hz} if entity @s[distance=..{HUB_RADIUS}] run return run data modify storage sakura:tmp sp merge value "
               + snbt({"x": qx + 0.5, "y": qy + 0.6, "z": qz + 0.5, "yaw": int(hub["car_yaw"])})]
        for loc in f.locations:
            x, y, z = loc["pos"]
            sx, sy, sz = loc["car_spawn"]
            pos.append(f"execute if entity @s[tag=sk.l.{loc['id']}] positioned {x} {y} {z} if entity @s[distance=..{loc['radius']}] "
                       f"run return run data modify storage sakura:tmp sp merge value " + snbt({"x": sx + 0.5, "y": sy + 0.6, "z": sz + 0.5, "yaw": int(loc["car_yaw"])}))
        self.fn("gen/spawn_pos", pos)
        self.fn("garage/spawn", """
# 领车：$(i) 车库序号，$(id) CarId
execute if score @s sk.rst matches 2.. run return run tellraw @s {text:"比赛进行中不能换车（菜单里可以放弃赛事）",color:"red"}
$scoreboard players set @s sk.lastcar $(i)
function sakura:garage/remove_mine
$data modify storage sakura:tmp sp set value {id:"$(id)"}
execute store result score #x sk.tmp run data get entity @s Pos[0] 10
execute store result score #y sk.tmp run data get entity @s Pos[1] 10
execute store result score #z sk.tmp run data get entity @s Pos[2] 10
scoreboard players add #y sk.tmp 6
execute store result storage sakura:tmp sp.x double 0.1 run scoreboard players get #x sk.tmp
execute store result storage sakura:tmp sp.y double 0.1 run scoreboard players get #y sk.tmp
execute store result storage sakura:tmp sp.z double 0.1 run scoreboard players get #z sk.tmp
execute store result storage sakura:tmp sp.yaw int 1 run data get entity @s Rotation[0]
function sakura:gen/spawn_pos
function sakura:garage/summon with storage sakura:tmp sp
""")
        self.fn("garage/summon", """
$summon kurumamod:car $(x) $(y) $(z) {CarId:"$(id)",Rotation:[$(yaw)f,0f],Tags:["sk.car","sk.new"]}
scoreboard players operation @e[type=kurumamod:car,tag=sk.new] sk.own = @s sk.pid
ride @s dismount
ride @s mount @e[type=kurumamod:car,tag=sk.new,limit=1]
tag @e[type=kurumamod:car,tag=sk.new] remove sk.new
scoreboard players set @s sk.wasin 0
playsound minecraft:block.note_block.pling master @s ~ ~ ~ 0.8 1.5
advancement grant @s only sakura:first_car
""")
        self.fn("garage/remove_mine", """
# 收回这个玩家之前领的车
scoreboard players operation #me sk.tmp = @s sk.pid
execute as @e[type=kurumamod:car,tag=sk.car] if score @s sk.own = #me sk.tmp run kill @s
""")
        self.fn("garage/spawn_wait", """
scoreboard players remove @s sk.spawnw 1
execute if score @s sk.spawnw matches 0 run function sakura:gen/spawn_last
""")
        self.fn("garage/poll", """
# 车库交互实体：被右键 / 左键时给那位玩家开车库
execute if data entity @s interaction on target run function sakura:ui/garage
execute if data entity @s attack on attacker run function sakura:ui/garage
data remove entity @s interaction
data remove entity @s attack
""")
        self.fn("show/guard", "execute on passengers run function sakura:show/kick")
        self.fn("show/kick", [
            "ride @s dismount",
            "title @s actionbar " + snbt(t("展示车不能开走：右键车库领你自己的车", "yellow")),
        ])
        show = []
        for k, (p, yaw) in enumerate(f.hub["showroom"]):
            car = cars[k % ncar]
            x, y, z = p
            show.append(f"execute positioned {c5(x)} {y} {c5(z)} if entity @a[distance=..96] unless entity @e[type=kurumamod:car,tag=sk.show,distance=..3] "
                        f"run summon kurumamod:car {c5(x)} {cy(y, 0.6)} {c5(z)} " + snbt({"CarId": car["id"], "Rotation": [F(yaw), F(0)], "Tags": ["sk.show", "sk.ent"]}))
        self.fn("gen/showroom", show or ["# 没有展示车位"])

    # ---------------- 快速旅行 ----------------
    def travel(self) -> None:
        f = self.f
        hub = f.hub
        hx, hy, hz = hub["spawn"]
        disp = [f"execute if score @s sk.go matches 1 run return run function sakura:travel/to "
                + snbt({"x": hx + 0.5, "y": float(hy), "z": hz + 0.5, "yaw": int(hub["spawn_yaw"]), "name": hub["name"]})]
        lst = ["data modify storage sakura:ui actions append value "
               + snbt(button(t("", None, extra=[t("◆ ", "gold"), t(hub["name"], "white")]), "/trigger sk.go set 1",
                             t("回到节日中心：车库、展示车、所有赛事的起点信息")))]
        for i, loc in enumerate(f.locations, 1):
            x, y, z = loc["car_spawn"]
            disp.append(f"execute if score @s sk.go matches {100 + i} if entity @s[tag=sk.l.{loc['id']}] run return run function sakura:travel/to "
                        + snbt({"x": x + 0.5, "y": float(y), "z": z + 0.5, "yaw": int(loc["car_yaw"]), "name": loc["name"]}))
            lst.append(f"execute if entity @s[tag=sk.l.{loc['id']}] run data modify storage sakura:ui actions append value "
                       + snbt(button(t("", None, extra=[t("▶ ", "aqua"), t(loc["name"], "white")]), f"/trigger sk.go set {100 + i}")))
        for r in f.races:
            x, y, z = r.start
            disp.append(f"execute if score @s sk.go matches {200 + r.idx + 1} if entity @s[tag=sk.rd.{r.id}] run return run function sakura:travel/to "
                        + snbt({"x": x + 0.5, "y": float(y), "z": z + 0.5, "yaw": int(r.start_yaw), "name": f"赛事「{r.name}」起点"}))
        disp.append("tellraw @s " + snbt(t("这个地方还没发现：先开车去一次。", "red")))
        self.fn("gen/travel", disp)
        self.fn("gen/travel_list", lst)
        self.fn("travel/trigger", """
function sakura:gen/travel
scoreboard players set @s sk.go 0
""")
        self.fn("travel/to", """
execute if score @s sk.rst matches 2.. run return run tellraw @s {text:"比赛进行中不能传送（菜单里可以放弃赛事）",color:"red"}
scoreboard players set @s sk.rst 0
scoreboard players set #had sk.tmp 0
execute if score @s sk.in matches 1 run scoreboard players set #had sk.tmp 1
function sakura:garage/remove_mine
ride @s dismount
$tp @s $(x) $(y) $(z) $(yaw) 0
$title @s actionbar {text:"已到达：$(name)",color:"aqua"}
scoreboard players set @s sk.wasin 0
execute if score #had sk.tmp matches 1 if score @s sk.lastcar matches 1.. run scoreboard players set @s sk.spawnw 10
playsound minecraft:entity.enderman.teleport master @s ~ ~ ~ 0.6 1.3
""")

    # ---------------- 菜单与界面 ----------------
    def menus(self) -> None:
        f, cars = self.f, self.cars
        nl, nr, nd = len(f.locations), len(f.races), len(f.daruma)
        nstar = 3 * (len(f.traps) + len(f.zones) + len(f.jumps))
        back = {"label": t("返回菜单"), "width": 200, "action": {"type": "minecraft:show_dialog", "dialog": f"{NS}:menu"}}
        menu_btn = [
            (t("车库 · 领车", "gold"), "/trigger sk.menu set 2", "领已拥有的车，或者用积分解锁新车"),
            (t("快速旅行", "aqua"), "/trigger sk.menu set 3", "传送到节日中心或已发现的地点"),
            (t("赛事", "yellow"), "/trigger sk.menu set 4", "已发现的赛事、个人最佳，传送到起点"),
            (t("我的进度", "green"), "/trigger sk.menu set 5", "积分、达摩、星级、赛事完成情况"),
            (t("回节日中心", "white"), "/trigger sk.go set 1", None),
            (t("收车（收回我领的车）", "white"), "/trigger sk.menu set 9", None),
            (t("放弃当前赛事", "red"), "/trigger sk.menu set 8", None),
            (t("指南书", "white"), "/trigger sk.menu set 6", "再领一本《樱途指南》"),
        ]
        self.js(f"data/{NS}/dialog/menu.json", {
            "type": "minecraft:multi_action",
            "title": t("樱途 SAKURA ROAD", "light_purple", bold=True),
            "external_title": t("樱途菜单"),
            "body": {"type": "minecraft:plain_message", "width": 300, "contents": t(
                "按 Z 键，或在 Esc 暂停菜单里点「樱途菜单」，随时可以打开这里。", "gray")},
            "actions": [button(lb, cmd, t(tip) if tip else None, 150) for lb, cmd, tip in menu_btn],
            "columns": 2,
            "exit_action": {"label": t("关闭"), "width": 200},
        })
        self.js(f"data/{NS}/dialog/welcome.json", {
            "type": "minecraft:notice",
            "title": t("欢迎来到樱途岛", "light_purple", bold=True),
            "body": [
                {"type": "minecraft:plain_message", "width": 420, "contents": t(
                    "一座浓缩了日本风景的赛车岛：都市高架、富士山、山道、海岸线和田园。", "white")},
                {"type": "minecraft:plain_message", "width": 420, "contents": t(
                    "按 Z 打开樱途菜单（也可以 Esc →「樱途菜单」）\n"
                    "菜单里「车库 · 领车」，稻穗轻卡和都出租车一开始就有", "yellow")},
                {"type": "minecraft:plain_message", "width": 420, "contents": t(
                    "W/S 油门刹车　A/D 转向　F/R 降挡升挡　空格 手刹\n"
                    "L 车灯　V 视角　G 调校　K 计时赛/联机　M 地图", "aqua")},
                {"type": "minecraft:plain_message", "width": 420, "contents": t(
                    "发现地点、过测速点、飞跃、收集达摩、完成赛事都能赚积分，用来解锁新车。\n背包里有一本《樱途指南》。", "gray")},
            ],
            "action": {"label": t("去车库领车", "gold"), "width": 200, "action": run_cmd("/trigger sk.menu set 2")},
        })
        self.fn("menu/trigger", """
execute if score @s sk.menu matches 1 run dialog show @s sakura:menu
execute if score @s sk.menu matches 2 run function sakura:ui/garage
execute if score @s sk.menu matches 3 run function sakura:ui/travel
execute if score @s sk.menu matches 4 run function sakura:ui/races
execute if score @s sk.menu matches 5 run function sakura:ui/stats
execute if score @s sk.menu matches 6 run function sakura:guide/give
execute if score @s sk.menu matches 8 run function sakura:race/abandon
execute if score @s sk.menu matches 9 run function sakura:garage/remove_mine
execute if score @s sk.menu matches 9 run title @s actionbar {text:"已收车",color:"gray"}
scoreboard players set @s sk.menu 0
""")
        # 车库
        self.fn("ui/garage", """
data modify storage sakura:ui actions set value []
function sakura:gen/garage_list
execute store result storage sakura:ui credits int 1 run scoreboard players get @s sk.cr
execute store result storage sakura:ui owned int 1 run scoreboard players get @s sk.ncar
function sakura:ui/garage_show with storage sakura:ui
""")
        garage = {
            "type": "minecraft:multi_action", "title": t("车库 · 领车", "gold", bold=True),
            "body": {"type": "minecraft:plain_message", "width": 400, "contents": [
                t("积分 ", "gray"), t("$(credits)", "gold", bold=True), t(f"     已拥有 $(owned) / {len(cars)} 台\n", "gray"),
                t("点已拥有的车：在身边领车（在节日中心或已发现地点附近会停到车位上），之前领的车会收回。点未解锁的车：花积分解锁。", "gray")]},
            "actions": Raw("$(actions)"), "columns": 2, "exit_action": back,
        }
        self.fn("ui/garage_show", "$dialog show @s " + snbt(garage))
        self.fn("ui/buy_ask", """
$data modify storage sakura:ui buy set value {i:$(i),name:"$(name)",price:$(price)}
execute store result storage sakura:ui buy.credits int 1 run scoreboard players get @s sk.cr
function sakura:ui/buy_ask_show with storage sakura:ui buy
""")
        ask = {
            "type": "minecraft:confirmation", "title": t("解锁车辆", "gold", bold=True),
            "body": {"type": "minecraft:plain_message", "width": 300, "contents": [
                t("解锁 ", "white"), t("$(name)", "white", bold=True), t(" 需要 ", "white"), t("$(price)", "gold"),
                t(" 积分。\n你现在有 ", "white"), t("$(credits)", "gold"), t(" 积分。", "white")]},
            "yes": {"label": t("解锁", "green"), "width": 120, "action": run_cmd("/trigger sk.buyok set $(i)")},
            "no": {"label": t("再想想"), "width": 120, "action": run_cmd("/trigger sk.menu set 2")},
        }
        self.fn("ui/buy_ask_show", "$dialog show @s " + snbt(ask))
        # 快速旅行
        self.fn("ui/travel", """
data modify storage sakura:ui actions set value []
function sakura:gen/travel_list
execute store result storage sakura:ui n int 1 run scoreboard players get @s sk.nloc
function sakura:ui/travel_show with storage sakura:ui
""")
        trav = {
            "type": "minecraft:multi_action", "title": t("快速旅行", "aqua", bold=True),
            "body": {"type": "minecraft:plain_message", "width": 400, "contents": t(
                f"已发现 $(n) / {nl} 个地点。开车经过地图上的地名就会发现它。坐在车里传送时，车会一起带过去。", "gray")},
            "actions": Raw("$(actions)"), "columns": 2, "exit_action": back,
        }
        self.fn("ui/travel_show", "$dialog show @s " + snbt(trav))
        # 赛事
        rl = ["data modify storage sakura:ui actions set value []"]
        for r in f.races:
            rl.append(f"execute if entity @s[tag=sk.rd.{r.id}] run function sakura:gen/race_entry/{r.id}")
            self.fn(f"gen/race_entry/{r.id}", [
                f"execute unless score @s sk.r.{r.id} matches 1.. run return run data modify storage sakura:ui actions append value "
                + snbt(button(t("", None, extra=[t("▶ ", "yellow"), t(r.name, "white"), t("   未完成", "dark_gray")]),
                              f"/trigger sk.go set {200 + r.idx + 1}", t(f"{r.info()} · 奖励 {r.reward:,} 积分 · 点击传送到起点"), 300)),
                f"scoreboard players operation #t sk.tmp = @s sk.r.{r.id}",
                "function sakura:util/fmt_time",
                "data modify storage sakura:tmp re set value " + snbt({"name": r.name, "info": r.info(), "go": 200 + r.idx + 1}),
                "data modify storage sakura:tmp re merge from storage sakura:tmp time",
                "function sakura:ui/race_entry_best with storage sakura:tmp re",
            ])
        rl += ["execute store result storage sakura:ui n int 1 run scoreboard players get @s sk.nrace",
               "function sakura:ui/races_show with storage sakura:ui"]
        self.fn("ui/races", rl)
        best_btn = button(t("", None, extra=[t("▶ ", "yellow"), t("$(name)", "white"), t("   $(m):$(s10)$(s1).$(c10)$(c1)", "aqua")]),
                          "/trigger sk.go set $(go)", t("$(info) · 个人最佳 $(m):$(s10)$(s1).$(c10)$(c1) · 点击传送到起点"), 300)
        self.fn("ui/race_entry_best", "$data modify storage sakura:ui actions append value " + snbt(best_btn))
        races_d = {
            "type": "minecraft:multi_action", "title": t("赛事", "yellow", bold=True),
            "body": {"type": "minecraft:plain_message", "width": 400, "contents": t(
                f"已完成 $(n) / {nr} 场。在地图上找到发光的赛事牌，开到牌子下停稳 2 秒就会倒数发车，按顺序通过光柱标出的检查点。"
                "环形赛还可以按 K 打开 Kuruma 的比赛大厅，和朋友一起跑。", "gray")},
            "actions": Raw("$(actions)"), "columns": 1, "exit_action": back,
        }
        self.fn("ui/races_show", "$dialog show @s " + snbt(races_d))
        # 我的进度
        self.fn("ui/stats", [
            *[f"execute store result storage sakura:ui st.{k} int 1 run scoreboard players get @s {o}"
              for k, o in (("cr", "sk.cr"), ("crt", "sk.crt"), ("dar", "sk.ndar"), ("loc", "sk.nloc"), ("star", "sk.nstar"),
                           ("race", "sk.nrace"), ("car", "sk.ncar"))],
            "function sakura:ui/stats_show with storage sakura:ui st",
        ])
        rows = [("积分", "$(cr)  （累计 $(crt)）"), ("达摩", f"$(dar) / {nd}"), ("地点", f"$(loc) / {nl}"),
                ("星级", f"$(star) / {nstar}"), ("赛事", f"$(race) / {nr}"), ("车辆", f"$(car) / {len(cars)}")]
        contents = []
        for k, (a, b) in enumerate(rows):
            contents += [t(f"{a}  ", "gray"), t(b + ("\n" if k < len(rows) - 1 else ""), "white")]
        stats_d = {
            "type": "minecraft:multi_action", "title": t("我的进度", "green", bold=True),
            "body": {"type": "minecraft:plain_message", "width": 260, "contents": contents},
            "actions": [button(t("成就（U 键）里有更多", "gray"), None, None, 200)],
            "exit_action": back,
        }
        self.fn("ui/stats_show", "$dialog show @s " + snbt(stats_d))

    # ---------------- 世界：标志与粒子 ----------------
    def world(self) -> None:
        f = self.f
        mk = []
        for r in f.races:
            x, y, z = r.start
            mk.append(f"execute positioned {c5(x)} {y} {c5(z)} if entity @a[distance=..80] run particle minecraft:end_rod {c5(x)} {y + 2} {c5(z)} 0.3 2 0.3 0.01 6")
        for d in f.daruma:
            x, y, z = d["pos"]
            mk.append(f"execute positioned {c5(x)} {y} {c5(z)} if entity @a[distance=..24] run particle minecraft:wax_on {c5(x)} {y + 1} {c5(z)} 0.4 0.5 0.4 0 2")
        self.fn("gen/markers", mk or ["# 没有"])

    # ---------------- 指南书 ----------------
    def guide(self) -> None:
        pages = [
            [t("樱途指南\n\n", "dark_purple", bold=True), t("欢迎来到樱途岛！这本书讲怎么领车、怎么开、怎么赚积分。\n\n菜单：按 Z 键，或按 Esc 点「樱途菜单」。", "black")],
            [t("领车\n\n", "dark_red", bold=True), t("菜单 →「车库 · 领车」，或者右键节日中心的车库。\n\n稻穗轻卡、都出租车一开始就有，其他车用积分解锁。\n\n再领一台时，之前那台会收回。", "black")],
            [t("驾驶键位\n\n", "dark_red", bold=True), t("W / S  油门 / 刹车\nA / D  转向\nF / R  降挡 / 升挡\n空格  手刹\nShift  下车\nL  车灯\nV  视角\nPgUp / PgDn  镜头远近\nG  调校与改装\nH  Kuruma 菜单\nJ  手柄 / 方向盘\nK  计时赛 / 联机比赛", "black")],
            [t("地图与旅行\n\n", "dark_red", bold=True), t("M 打开地图。\n\n开车经过地名就会「发现」这个地点（+500 积分），之后可以在菜单「快速旅行」里直接过去，车会一起带上。", "black")],
            [t("测速点 · 区间 · 飞跃\n\n", "dark_red", bold=True), t("路边写着「测速点」的地方：开得越快星越多。\n\n「区间测速」：两个门之间的平均速度。\n\n「危险标志」：从坡上飞出去，量飞了多远。\n\n每个第一次拿到的星都有积分。", "black")],
            [t("达摩\n\n", "dark_red", bold=True), t("岛上藏着很多红色的达摩。开车或走路碰到它就收集到了（+1000 积分）。\n\n全部收集还有大奖。", "black")],
            [t("赛事\n\n", "dark_red", bold=True), t("找到发光的赛事牌，开到牌子下停稳 2 秒，倒数后发车。\n\n跟着光柱依次通过检查点。第一次完赛奖励最多，刷新个人最佳也有奖励。\n\n环形赛可以按 K 和朋友联机比。", "black")],
            [t("关于\n\n", "dark_red", bold=True), t("樱途 SAKURA ROAD 整合包。\n\n地图数据 © OpenStreetMap 贡献者（ODbL）；地形据国土地理院标高瓦片加工。\n\n车辆物理：Kuruma 模组。", "black")],
        ]
        book = {"title": "樱途指南", "author": "樱途节日", "pages": pages}
        self.fn("guide/give", "give @s minecraft:written_book[minecraft:written_book_content=" + snbt(book) + "]")

    # ---------------- 成就 ----------------
    def advancements(self) -> None:
        f = self.f
        def adv(name: str, parent: str | None, icon: str, title: str, desc: str, frame: str = "task", toast: bool = True, hidden: bool = False):
            d = {"display": {"icon": {"id": icon}, "title": t(title), "description": t(desc), "frame": frame,
                             "show_toast": toast, "announce_to_chat": toast, "hidden": hidden},
                 "criteria": {"done": {"trigger": "minecraft:impossible"}}, "sends_telemetry_event": False}
            if parent:
                d["parent"] = f"{NS}:{parent}"
            else:
                d["display"]["background"] = "minecraft:block/cherry_planks"
            self.js(f"data/{NS}/advancement/{name}.json", d)
        adv("root", None, "minecraft:cherry_sapling", "樱途", "来到樱途岛", toast=False)
        adv("first_car", "root", "minecraft:minecart", "钥匙到手", "第一次从车库领车")
        adv("first_trap", "first_car", "minecraft:spyglass", "被拍到了", "通过一个测速点")
        adv("three_stars", "first_trap", "minecraft:nether_star", "三星车手", "在测速点、区间测速或危险标志拿到三星", "goal")
        adv("first_zone", "first_trap", "minecraft:clock", "区间达人", "跑完一段区间测速")
        adv("first_jump", "first_car", "minecraft:feather", "起飞", "从危险标志飞出去并安全落地")
        adv("first_race", "first_car", "minecraft:white_banner", "冲线", "完成一场赛事")
        adv("all_races", "first_race", "minecraft:golden_helmet", "赛事全制霸", f"完成全部 {len(f.races)} 场赛事", "challenge")
        adv("daruma_1", "root", "minecraft:red_dye", "达摩", "收集第一个达摩")
        if len(f.daruma) >= 10:
            adv("daruma_10", "daruma_1", "minecraft:red_wool", "十全十美", "收集 10 个达摩")
        adv("daruma_all", "daruma_10" if len(f.daruma) >= 10 else "daruma_1", "minecraft:red_glazed_terracotta", "愿望成真",
            f"收集全部 {len(f.daruma)} 个达摩", "challenge")
        adv("explorer", "root", "minecraft:filled_map", "走遍樱途", f"发现全部 {len(f.locations)} 个地点", "goal")
        adv("collector", "first_car", "minecraft:emerald", "收藏家", f"拥有全部 {len(self.cars)} 台车", "challenge")
        adv("rich", "root", "minecraft:gold_ingot", "十万积分", f"累计获得 {RICH:,} 积分", "goal")


# ---------------- 烘焙命令（实体） ----------------

def entity_commands(f: Festival, cars: list[dict]) -> list[str]:
    from tools.bake import label_cmd
    out = ["# 樱途节日：烘焙时执行（tools/bake.py --commands）。可重复执行：先清掉旧的 sk.ent 实体。",
           "gamerule spawn_patrols false", "gamerule spawn_phantoms false", "gamerule spawn_wandering_traders false",
           "gamerule mob_griefing false", "gamerule fire_spread_radius_around_player 0", "gamerule keep_inventory true",
           "gamerule fall_damage false", "gamerule drowning_damage false", "gamerule send_command_feedback false",
           "gamerule respawn_radius 0", "gamerule advance_time true", "gamerule advance_weather true",
           "difficulty peaceful", "defaultgamemode adventure", "time set 1000", "weather clear",
           f"setworldspawn {f.spawn[0]} {f.spawn[1]} {f.spawn[2]} {int(f.spawn_yaw)} 0"]
    if f.border_size > 0:
        out += [f"worldborder center {f.border_center[0]} {f.border_center[1]}", f"worldborder set {f.border_size}"]


    ents: list[str] = []

    def label(pos, text, scale=1.5, bg=0xCC1B2A41, view=4.0):
        return label_cmd({"pos": pos, "text": text, "scale": scale, "background": bg}).replace(
            'Tags:["sakura_label"]', 'Tags:["sakura_label","sk.ent"]').replace("view_range:4f", f"view_range:{view}f")

    hub = f.hub
    gx, gy, gz = hub["garage"]
    ents += [f"forceload add {gx} {gz}",
             f"summon minecraft:interaction {c5(gx)} {gy} {c5(gz)} " + snbt({"width": F(2.5), "height": F(2.5), "response": B(1), "Tags": ["sk.garage", "sk.ent"]}),
             label([gx, gy + 3, gz], "车库 · 领车\n右键这里", 2.0, 0xCCB0306A)]
    for k, (p, yaw) in enumerate(hub["showroom"]):
        car = cars[k % len(cars)]
        x, y, z = p
        ents += [f"forceload add {x} {z}",
                 f"summon kurumamod:car {c5(x)} {cy(y, 0.6)} {c5(z)} " + snbt({"CarId": car["id"], "Rotation": [F(yaw), F(0)], "Tags": ["sk.show", "sk.ent"]}),
                 label([x, y + 3, z], f"{car['zh']}\n等级 {car['class']}" + ("  ·  起步车" if car["price"] == 0 else f"  ·  {car['price']:,} 积分"), 1.0, 0xAA101018, 2.0)]
    for lb in f.labels:
        x, y, z = lb["pos"]
        ents += [f"forceload add {x} {z}", label(lb["pos"], lb["text"], lb["scale"], view=8.0)]
    for r in f.races:
        x, y, z = r.start
        ents += [f"forceload add {x} {z}", label([x, y + 4, z], f"赛事 · {r.name}\n{r.info()}\n停稳 2 秒开始", 1.6, 0xCCC8A000, 4.0)]
    for tr in f.traps:
        x, y, z = tr["gate"].pos
        ents += [f"forceload add {x} {z}", label([x, y + 6, z], f"测速点 · {tr['name']}", 1.4, 0xCC0060A0, 3.0)]
    for zn in f.zones:
        for side, g in (("起点", zn["a"]), ("终点", zn["b"])):
            x, y, z = g.pos
            ents += [f"forceload add {x} {z}", label([x, y + 6, z], f"区间测速 · {zn['name']} · {side}", 1.4, 0xCC0060A0, 3.0)]
    for j in f.jumps:
        x, y, z = j["gate"].pos
        ents += [f"forceload add {x} {z}", label([x, y + 5, z], f"⚠ 危险标志 · {j['name']}", 1.4, 0xCCC03000, 3.0)]
    for d in f.daruma:
        ents += [f"forceload add {d['pos'][0]} {d['pos'][2]}", *daruma_cmds(d)]
    out.append("kill @e[tag=sk.ent]")
    out += ents
    out += ["forceload remove all"]
    return out


def daruma_cmds(d: dict) -> list[str]:
    """达摩：两块红色方块（身体 + 头）+ 一张白脸（文字展示）+ 金色「福」字；都是面向玩家的公告板，悬空。"""
    x, y, z = d["pos"]
    base = f"{c5(x)} {cy(y, 0.25)} {c5(z)}"
    tags = ["sk.ent", "sk.daruma", f"sk.dar.{d['id']}"]

    def tf(tx, ty, tz, sx, sy, sz):
        return {"left_rotation": [F(0), F(0), F(0), F(1)], "right_rotation": [F(0), F(0), F(0), F(1)],
                "translation": [F(tx), F(ty), F(tz)], "scale": [F(sx), F(sy), F(sz)]}
    bright = {"sky": 15, "block": 15}
    cmds = [
        f"summon minecraft:block_display {base} " + snbt({"block_state": "minecraft:red_concrete", "billboard": "vertical",
                                                         "brightness": bright, "view_range": F(1.5),
                                                         "transformation": tf(-0.42, 0.0, -0.38, 0.84, 0.72, 0.76), "Tags": tags}),
        f"summon minecraft:block_display {base} " + snbt({"block_state": "minecraft:red_concrete", "billboard": "vertical",
                                                         "brightness": bright, "view_range": F(1.5),
                                                         "transformation": tf(-0.33, 0.72, -0.3, 0.66, 0.34, 0.6), "Tags": tags}),
        f"summon minecraft:text_display {base} " + snbt({"text": t("◉ ◉", "black", bold=True), "billboard": "vertical",
                                                        "background": -1, "line_width": 60, "brightness": bright, "view_range": F(1.5),
                                                        "transformation": tf(0.0, 0.66, 0.39, 0.9, 0.9, 0.9), "Tags": tags}),
        f"summon minecraft:text_display {base} " + snbt({"text": t("福", "gold", bold=True), "billboard": "vertical",
                                                        "background": 0, "brightness": bright, "view_range": F(1.5),
                                                        "transformation": tf(0.0, 0.12, 0.39, 1.6, 1.6, 1.6), "Tags": tags}),
    ]
    return cmds


# ---------------- 入口 ----------------

def write_pack(files: dict[str, str], out: Path) -> str:
    if out.exists():
        if out.name != "sakura_festival" and not (out / "pack.mcmeta").is_file():
            sys.exit(f"拒绝覆盖不像数据包的目录：{out}")
        shutil.rmtree(out)
    h = hashlib.sha256()
    for path, text in files.items():
        p = out / path
        p.parent.mkdir(parents=True, exist_ok=True)
        data = text.encode("utf-8")
        p.write_bytes(data)
        h.update(path.encode() + b"\0" + data + b"\0")
    return h.hexdigest()


def build(festival: Path, catalog: Path | None, out: Path, commands: Path | None) -> dict:
    f = load_festival(festival)
    cars = load_catalog(catalog)
    files = Pack(f, cars).build()
    digest = write_pack(files, out)
    rep = {"datapack": str(out), "files": len(files), "sha256": digest, "cars": len(cars),
           "races": len(f.races), "traps": len(f.traps), "zones": len(f.zones), "jumps": len(f.jumps),
           "daruma": len(f.daruma), "locations": len(f.locations)}
    if commands:
        cmds = entity_commands(f, cars)
        commands.parent.mkdir(parents=True, exist_ok=True)
        commands.write_text("\n".join(cmds) + "\n", encoding="utf-8")
        rep["commands"] = str(commands)
        rep["command_lines"] = len(cmds)
    return rep


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--festival", required=True)
    ap.add_argument("--catalog", default=str(ROOT / "carpacks" / "sakura_cars" / "catalog.json"),
                    help="车辆目录；不存在时用 festival/catalog_fallback.json")
    ap.add_argument("--out", default=str(ROOT / "pack" / "datapacks" / "sakura_festival"))
    ap.add_argument("--commands", default=str(ROOT / "out" / "festival" / "bake_commands.txt"))
    a = ap.parse_args()
    print(json.dumps(build(Path(a.festival), Path(a.catalog), Path(a.out), Path(a.commands) if a.commands else None),
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
