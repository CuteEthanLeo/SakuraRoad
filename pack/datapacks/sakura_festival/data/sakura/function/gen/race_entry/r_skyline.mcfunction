execute unless score @s sk.r.r_skyline matches 1.. run return run data modify storage sakura:ui actions append value {label:{text:"",extra:[{text:"▶ ",color:"yellow"},{text:"芦之湖山脊线",color:"white"},{text:"   未完成",color:"dark_gray"}]},tooltip:{text:"山道赛 · 3.2 km · 奖励 5,000 积分 · 点击传送到起点"},width:300,action:{type:"minecraft:run_command",command:"/trigger sk.go set 207"}}
scoreboard players operation #t sk.tmp = @s sk.r.r_skyline
function sakura:util/fmt_time
data modify storage sakura:tmp re set value {name:"芦之湖山脊线",info:"山道赛 · 3.2 km",go:207}
data modify storage sakura:tmp re merge from storage sakura:tmp time
function sakura:ui/race_entry_best with storage sakura:tmp re
