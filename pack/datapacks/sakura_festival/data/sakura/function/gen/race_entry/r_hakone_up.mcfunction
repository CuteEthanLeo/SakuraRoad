execute unless score @s sk.r.r_hakone_up matches 1.. run return run data modify storage sakura:ui actions append value {label:{text:"",extra:[{text:"▶ ",color:"yellow"},{text:"箱根收费道爬坡",color:"white"},{text:"   未完成",color:"dark_gray"}]},tooltip:{text:"山道赛 · 1.3 km · 奖励 4,000 积分 · 点击传送到起点"},width:300,action:{type:"minecraft:run_command",command:"/trigger sk.go set 206"}}
scoreboard players operation #t sk.tmp = @s sk.r.r_hakone_up
function sakura:util/fmt_time
data modify storage sakura:tmp re set value {name:"箱根收费道爬坡",info:"山道赛 · 1.3 km",go:206}
data modify storage sakura:tmp re merge from storage sakura:tmp time
function sakura:ui/race_entry_best with storage sakura:tmp re
