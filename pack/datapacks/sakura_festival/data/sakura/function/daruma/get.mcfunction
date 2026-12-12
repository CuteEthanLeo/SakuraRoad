$tag @s add sk.d.$(id)
scoreboard players add @s sk.ndar 1
scoreboard players set #amt sk.tmp 1000
function sakura:util/award
title @s times 5 40 10
title @s title {text:""}
title @s subtitle [{text:"达摩 ",color:"red"},{score:{name:"@s",objective:"sk.ndar"},color:"white"},{text:" / 28",color:"gray"},{text:"   +1000 积分",color:"gold"}]
playsound minecraft:entity.player.levelup master @s ~ ~ ~ 0.8 1.6
particle minecraft:totem_of_undying ~ ~1 ~ 0.6 0.8 0.6 0.3 40 normal @s
function sakura:gen/daruma_progress
