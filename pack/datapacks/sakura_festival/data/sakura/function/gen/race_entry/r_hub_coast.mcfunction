execute unless score @s sk.r.r_hub_coast matches 1.. run return run data modify storage sakura:ui actions append value {label:{text:"",extra:[{text:"▶ ",color:"yellow"},{text:"中心—海岸冲刺",color:"white"},{text:"   未完成",color:"dark_gray"}]},tooltip:{text:"公路赛 · 2.9 km · 奖励 3,000 积分 · 点击传送到起点"},width:300,action:{type:"minecraft:run_command",command:"/trigger sk.go set 217"}}
scoreboard players operation #t sk.tmp = @s sk.r.r_hub_coast
function sakura:util/fmt_time
data modify storage sakura:tmp re set value {name:"中心—海岸冲刺",info:"公路赛 · 2.9 km",go:217}
data modify storage sakura:tmp re merge from storage sakura:tmp time
function sakura:ui/race_entry_best with storage sakura:tmp re
