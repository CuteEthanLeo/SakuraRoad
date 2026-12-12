execute unless score @s sk.r.r_ochudo matches 1.. run return run data modify storage sakura:ui actions append value {label:{text:"",extra:[{text:"▶ ",color:"yellow"},{text:"富士御中道拉力",color:"white"},{text:"   未完成",color:"dark_gray"}]},tooltip:{text:"拉力赛 · 2.4 km · 奖励 6,000 积分 · 点击传送到起点"},width:300,action:{type:"minecraft:run_command",command:"/trigger sk.go set 209"}}
scoreboard players operation #t sk.tmp = @s sk.r.r_ochudo
function sakura:util/fmt_time
data modify storage sakura:tmp re set value {name:"富士御中道拉力",info:"拉力赛 · 2.4 km",go:209}
data modify storage sakura:tmp re merge from storage sakura:tmp time
function sakura:ui/race_entry_best with storage sakura:tmp re
