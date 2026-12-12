$scoreboard players set @s sk.rid $(i)
$scoreboard players set @s sk.rg $(g0)
scoreboard players set @s sk.rst 2
scoreboard players set @s sk.rcd 70
scoreboard players set @s sk.rt 0
scoreboard players set @s sk.rlap 0
scoreboard players set @s sk.away 0
scoreboard players set @s sk.still 0
title @s times 0 25 5
$title @s subtitle {text:"$(info)",color:"white"}
$title @s title {text:"$(name)",color:"gold"}
playsound minecraft:block.note_block.bell master @s ~ ~ ~ 1 0.8
