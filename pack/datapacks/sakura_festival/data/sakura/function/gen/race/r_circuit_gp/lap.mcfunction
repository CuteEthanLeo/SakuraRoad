scoreboard players add @s sk.rlap 1
execute if score @s sk.rlap matches 3.. run return run function sakura:race/finish {id:"r_circuit_gp",name:"樱途赛道 GP",reward:6000,again:1200,pb:600}
scoreboard players set @s sk.rg 1
title @s times 0 30 10
title @s title {text:""}
title @s subtitle [{text:"第 ",color:"gold"},{score:{name:"@s",objective:"sk.rlap"},color:"gold"},{text:" / 3 圈完成",color:"gold"}]
playsound minecraft:block.note_block.bell master @s ~ ~ ~ 1 1.8
