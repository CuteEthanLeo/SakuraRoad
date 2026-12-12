execute unless score @s sk.r.r_miura matches 1.. run return run data modify storage sakura:ui actions append value {label:{text:"",extra:[{text:"▶ ",color:"yellow"},{text:"三浦岬山路",color:"white"},{text:"   未完成",color:"dark_gray"}]},tooltip:{text:"山道赛 · 1.2 km · 奖励 3,000 积分 · 点击传送到起点"},width:300,action:{type:"minecraft:run_command",command:"/trigger sk.go set 216"}}
scoreboard players operation #t sk.tmp = @s sk.r.r_miura
function sakura:util/fmt_time
data modify storage sakura:tmp re set value {name:"三浦岬山路",info:"山道赛 · 1.2 km",go:216}
data modify storage sakura:tmp re merge from storage sakura:tmp time
function sakura:ui/race_entry_best with storage sakura:tmp re
