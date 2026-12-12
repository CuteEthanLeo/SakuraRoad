execute unless score @s sk.r.r_shinjuku_ring matches 1.. run return run data modify storage sakura:ui actions append value {label:{text:"",extra:[{text:"▶ ",color:"yellow"},{text:"新宿环状",color:"white"},{text:"   未完成",color:"dark_gray"}]},tooltip:{text:"街道赛 · 8.5 km · 奖励 5,000 积分 · 点击传送到起点"},width:300,action:{type:"minecraft:run_command",command:"/trigger sk.go set 204"}}
scoreboard players operation #t sk.tmp = @s sk.r.r_shinjuku_ring
function sakura:util/fmt_time
data modify storage sakura:tmp re set value {name:"新宿环状",info:"街道赛 · 8.5 km",go:204}
data modify storage sakura:tmp re merge from storage sakura:tmp time
function sakura:ui/race_entry_best with storage sakura:tmp re
