scoreboard players add @s sk.jt 1
scoreboard players set #air sk.tmp 0
execute on vehicle at @s if block ~ ~-0.7 ~ #sakura:passable if block ~ ~-1.7 ~ #sakura:passable run scoreboard players set #air sk.tmp 1
execute if score @s sk.jst matches 1 if score #air sk.tmp matches 1 run function sakura:jump/takeoff
execute if score @s sk.jst matches 1 if score @s sk.jt matches 40.. run scoreboard players set @s sk.jst 0
execute if score @s sk.jst matches 2 if score #air sk.tmp matches 0 run function sakura:gen/jump_land
execute if score @s sk.jst matches 2 if score @s sk.jt matches 400.. run scoreboard players set @s sk.jst 0
