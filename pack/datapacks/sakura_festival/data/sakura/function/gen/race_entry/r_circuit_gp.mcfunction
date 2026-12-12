execute unless score @s sk.r.r_circuit_gp matches 1.. run return run data modify storage sakura:ui actions append value {label:{text:"",extra:[{text:"▶ ",color:"yellow"},{text:"樱途赛道 GP",color:"white"},{text:"   未完成",color:"dark_gray"}]},tooltip:{text:"环形赛 · 3 圈 · 12.8 km · 奖励 6,000 积分 · 点击传送到起点"},width:300,action:{type:"minecraft:run_command",command:"/trigger sk.go set 202"}}
scoreboard players operation #t sk.tmp = @s sk.r.r_circuit_gp
function sakura:util/fmt_time
data modify storage sakura:tmp re set value {name:"樱途赛道 GP",info:"环形赛 · 3 圈 · 12.8 km",go:202}
data modify storage sakura:tmp re merge from storage sakura:tmp time
function sakura:ui/race_entry_best with storage sakura:tmp re
