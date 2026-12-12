execute unless score @s sk.r.r_forest matches 1.. run return run data modify storage sakura:ui actions append value {label:{text:"",extra:[{text:"▶ ",color:"yellow"},{text:"东北林道越野",color:"white"},{text:"   未完成",color:"dark_gray"}]},tooltip:{text:"越野赛 · 1.7 km · 奖励 3,500 积分 · 点击传送到起点"},width:300,action:{type:"minecraft:run_command",command:"/trigger sk.go set 211"}}
scoreboard players operation #t sk.tmp = @s sk.r.r_forest
function sakura:util/fmt_time
data modify storage sakura:tmp re set value {name:"东北林道越野",info:"越野赛 · 1.7 km",go:211}
data modify storage sakura:tmp re merge from storage sakura:tmp time
function sakura:ui/race_entry_best with storage sakura:tmp re
