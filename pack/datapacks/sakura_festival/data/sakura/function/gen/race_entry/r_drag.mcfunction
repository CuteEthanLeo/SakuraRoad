execute unless score @s sk.r.r_drag matches 1.. run return run data modify storage sakura:ui actions append value {label:{text:"",extra:[{text:"▶ ",color:"yellow"},{text:"樱途直线加速",color:"white"},{text:"   未完成",color:"dark_gray"}]},tooltip:{text:"直线加速 · 0.7 km · 奖励 1,500 积分 · 点击传送到起点"},width:300,action:{type:"minecraft:run_command",command:"/trigger sk.go set 203"}}
scoreboard players operation #t sk.tmp = @s sk.r.r_drag
function sakura:util/fmt_time
data modify storage sakura:tmp re set value {name:"樱途直线加速",info:"直线加速 · 0.7 km",go:203}
data modify storage sakura:tmp re merge from storage sakura:tmp time
function sakura:ui/race_entry_best with storage sakura:tmp re
