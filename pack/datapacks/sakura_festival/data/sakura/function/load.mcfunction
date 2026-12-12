# 樱途节日数据包：初始化（/reload 重复执行无害）
scoreboard objectives add sk.cr dummy {text:"樱途积分"}
scoreboard objectives add sk.crt dummy {text:"累计积分"}
scoreboard objectives add sk.pid dummy
scoreboard objectives add sk.t dummy
scoreboard objectives add sk.tmp dummy
scoreboard objectives add sk.const dummy
scoreboard objectives add sk.x dummy
scoreboard objectives add sk.z dummy
scoreboard objectives add sk.px dummy
scoreboard objectives add sk.pz dummy
scoreboard objectives add sk.dx dummy
scoreboard objectives add sk.dz dummy
scoreboard objectives add sk.spd dummy {text:"车速 ×10"}
scoreboard objectives add sk.in dummy
scoreboard objectives add sk.wasin dummy
scoreboard objectives add sk.lt dummy
scoreboard objectives add sk.lzg dummy
scoreboard objectives add sk.ljp dummy
scoreboard objectives add sk.zid dummy
scoreboard objectives add sk.zt dummy
scoreboard objectives add sk.jid dummy
scoreboard objectives add sk.jst dummy
scoreboard objectives add sk.jt dummy
scoreboard objectives add sk.jx dummy
scoreboard objectives add sk.jz dummy
scoreboard objectives add sk.ddx dummy
scoreboard objectives add sk.ddz dummy
scoreboard objectives add sk.rid dummy
scoreboard objectives add sk.rst dummy
scoreboard objectives add sk.rg dummy
scoreboard objectives add sk.rlap dummy
scoreboard objectives add sk.rt dummy
scoreboard objectives add sk.rcd dummy
scoreboard objectives add sk.still dummy
scoreboard objectives add sk.rzone dummy
scoreboard objectives add sk.away dummy
scoreboard objectives add sk.lastcar dummy
scoreboard objectives add sk.spawnw dummy
scoreboard objectives add sk.welcome dummy
scoreboard objectives add sk.own dummy
scoreboard objectives add sk.left minecraft.custom:minecraft.leave_game
scoreboard objectives add sk.ndar dummy {text:"达摩"}
scoreboard objectives add sk.nloc dummy {text:"地点"}
scoreboard objectives add sk.nstar dummy {text:"星"}
scoreboard objectives add sk.nrace dummy {text:"完成赛事"}
scoreboard objectives add sk.ncar dummy {text:"车辆"}
scoreboard objectives add sk.menu trigger
scoreboard objectives add sk.car trigger
scoreboard objectives add sk.buy trigger
scoreboard objectives add sk.buyok trigger
scoreboard objectives add sk.go trigger
scoreboard objectives add sk.t.st01 dummy
scoreboard objectives add sk.ts.st01 dummy
scoreboard objectives add sk.t.st02 dummy
scoreboard objectives add sk.ts.st02 dummy
scoreboard objectives add sk.t.st03 dummy
scoreboard objectives add sk.ts.st03 dummy
scoreboard objectives add sk.t.st04 dummy
scoreboard objectives add sk.ts.st04 dummy
scoreboard objectives add sk.t.st05 dummy
scoreboard objectives add sk.ts.st05 dummy
scoreboard objectives add sk.t.st06 dummy
scoreboard objectives add sk.ts.st06 dummy
scoreboard objectives add sk.t.st07 dummy
scoreboard objectives add sk.ts.st07 dummy
scoreboard objectives add sk.t.st08 dummy
scoreboard objectives add sk.ts.st08 dummy
scoreboard objectives add sk.t.st09 dummy
scoreboard objectives add sk.ts.st09 dummy
scoreboard objectives add sk.z.sz01 dummy
scoreboard objectives add sk.zs.sz01 dummy
scoreboard objectives add sk.z.sz02 dummy
scoreboard objectives add sk.zs.sz02 dummy
scoreboard objectives add sk.z.sz03 dummy
scoreboard objectives add sk.zs.sz03 dummy
scoreboard objectives add sk.z.sz04 dummy
scoreboard objectives add sk.zs.sz04 dummy
scoreboard objectives add sk.z.sz05 dummy
scoreboard objectives add sk.zs.sz05 dummy
scoreboard objectives add sk.j.ds01 dummy
scoreboard objectives add sk.js.ds01 dummy
scoreboard objectives add sk.j.ds02 dummy
scoreboard objectives add sk.js.ds02 dummy
scoreboard objectives add sk.j.ds03 dummy
scoreboard objectives add sk.js.ds03 dummy
scoreboard objectives add sk.j.ds04 dummy
scoreboard objectives add sk.js.ds04 dummy
scoreboard objectives add sk.j.ds05 dummy
scoreboard objectives add sk.js.ds05 dummy
scoreboard objectives add sk.r.r_grand_loop dummy
scoreboard objectives add sk.rc.r_grand_loop dummy
scoreboard objectives add sk.r.r_circuit_gp dummy
scoreboard objectives add sk.rc.r_circuit_gp dummy
scoreboard objectives add sk.r.r_drag dummy
scoreboard objectives add sk.rc.r_drag dummy
scoreboard objectives add sk.r.r_shinjuku_ring dummy
scoreboard objectives add sk.rc.r_shinjuku_ring dummy
scoreboard objectives add sk.r.r_shuto dummy
scoreboard objectives add sk.rc.r_shuto dummy
scoreboard objectives add sk.r.r_hakone_up dummy
scoreboard objectives add sk.rc.r_hakone_up dummy
scoreboard objectives add sk.r.r_skyline dummy
scoreboard objectives add sk.rc.r_skyline dummy
scoreboard objectives add sk.r.r_subaru dummy
scoreboard objectives add sk.rc.r_subaru dummy
scoreboard objectives add sk.r.r_ochudo dummy
scoreboard objectives add sk.rc.r_ochudo dummy
scoreboard objectives add sk.r.r_rice dummy
scoreboard objectives add sk.rc.r_rice dummy
scoreboard objectives add sk.r.r_forest dummy
scoreboard objectives add sk.rc.r_forest dummy
scoreboard objectives add sk.r.r_lakes dummy
scoreboard objectives add sk.rc.r_lakes dummy
scoreboard objectives add sk.r.r_plains dummy
scoreboard objectives add sk.rc.r_plains dummy
scoreboard objectives add sk.r.r_country_n dummy
scoreboard objectives add sk.rc.r_country_n dummy
scoreboard objectives add sk.r.r_shonan dummy
scoreboard objectives add sk.rc.r_shonan dummy
scoreboard objectives add sk.r.r_miura dummy
scoreboard objectives add sk.rc.r_miura dummy
scoreboard objectives add sk.r.r_hub_coast dummy
scoreboard objectives add sk.rc.r_hub_coast dummy
scoreboard objectives add sk.r.r_fuji_hakone dummy
scoreboard objectives add sk.rc.r_fuji_hakone dummy
scoreboard players set #5 sk.const 5
scoreboard players set #10 sk.const 10
scoreboard players set #60 sk.const 60
scoreboard players set #72 sk.const 72
scoreboard players set #100 sk.const 100
scoreboard players set #1000 sk.const 1000
scoreboard players set #6000 sk.const 6000
data modify storage sakura:data version set value "1.0.0"
execute unless score #next sk.pid matches 1.. run scoreboard players set #next sk.pid 0
