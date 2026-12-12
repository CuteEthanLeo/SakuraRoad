$tag @s add sk.l.$(id)
scoreboard players add @s sk.nloc 1
scoreboard players set #amt sk.tmp 500
function sakura:util/award
title @s times 10 50 15
title @s title {text:""}
$title @s subtitle [{text:"发现新地点  ",color:"aqua"},{text:"$(name)",color:"white",bold:true},{text:"   +500 积分 · 可在菜单里快速旅行",color:"gray"}]
playsound minecraft:block.note_block.chime master @s ~ ~ ~ 1 1.2
execute if score @s sk.nloc matches 15.. run advancement grant @s only sakura:explorer
