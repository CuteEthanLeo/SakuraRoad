# 完赛：$(id) 赛事 id，$(reward) 首次奖励，$(again) 重复完成奖励，$(pb) 刷新纪录额外奖励
scoreboard players set @s sk.rst 0
scoreboard players set @s sk.rid 0
scoreboard players set @s sk.still -1
scoreboard players operation #t sk.tmp = @s sk.rt
function sakura:util/fmt_time
scoreboard players set #first sk.tmp 0
$execute unless score @s sk.rc.$(id) matches 1.. run scoreboard players set #first sk.tmp 1
$scoreboard players add @s sk.rc.$(id) 1
scoreboard players set #pb sk.tmp 0
$execute unless score @s sk.r.$(id) matches 1.. run scoreboard players set #pb sk.tmp 1
$execute if score @s sk.r.$(id) matches 1.. if score @s sk.rt < @s sk.r.$(id) run scoreboard players set #pb sk.tmp 1
$execute if score #pb sk.tmp matches 1 run scoreboard players operation @s sk.r.$(id) = @s sk.rt
$execute if score #first sk.tmp matches 1 run scoreboard players set #amt sk.tmp $(reward)
$execute if score #first sk.tmp matches 0 run scoreboard players set #amt sk.tmp $(again)
$execute if score #first sk.tmp matches 0 if score #pb sk.tmp matches 1 run scoreboard players add #amt sk.tmp $(pb)
function sakura:util/award
execute if score #first sk.tmp matches 1 run scoreboard players add @s sk.nrace 1
title @s times 5 70 20
title @s subtitle [{score:{name:"#m",objective:"sk.tmp"}},":",{score:{name:"#s10",objective:"sk.tmp"}},{score:{name:"#s1",objective:"sk.tmp"}},".",{score:{name:"#c10",objective:"sk.tmp"}},{score:{name:"#c1",objective:"sk.tmp"}}]
title @s title {text:"完赛！",color:"gold",bold:true}
$tellraw @s [{text:"🏁 ",color:"gold"},{text:"$(name) 完赛  ",color:"white",bold:true},{score:{name:"#m",objective:"sk.tmp"}},":",{score:{name:"#s10",objective:"sk.tmp"}},{score:{name:"#s1",objective:"sk.tmp"}},".",{score:{name:"#c10",objective:"sk.tmp"}},{score:{name:"#c1",objective:"sk.tmp"}},{text:"  +",color:"green"},{score:{name:"#amt",objective:"sk.tmp"},color:"green"},{text:" 积分",color:"green"}]
execute if score #pb sk.tmp matches 1 run tellraw @s {text:"   个人最佳纪录！",color:"aqua"}
advancement grant @s only sakura:first_race
execute if score @s sk.nrace matches 18.. run advancement grant @s only sakura:all_races
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1
