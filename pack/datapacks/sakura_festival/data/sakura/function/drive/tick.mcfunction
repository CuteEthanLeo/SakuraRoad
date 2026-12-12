# 坐在 Kuruma 车里：用所乘车实体每 tick 的水平位移算车速（km/h ×10）
scoreboard players operation @s sk.px = @s sk.x
scoreboard players operation @s sk.pz = @s sk.z
execute store result score @s sk.x on vehicle run data get entity @s Pos[0] 1000
execute store result score @s sk.z on vehicle run data get entity @s Pos[2] 1000
scoreboard players operation @s sk.dx = @s sk.x
scoreboard players operation @s sk.dx -= @s sk.px
scoreboard players operation @s sk.dz = @s sk.z
scoreboard players operation @s sk.dz -= @s sk.pz
execute store result score @s sk.spd run compute entity @s float sakura:speed 1
execute unless score @s sk.wasin matches 1 run scoreboard players set @s sk.spd 0
execute if score @s sk.spd matches 6000.. run scoreboard players set @s sk.spd 0
scoreboard players set @s sk.wasin 1
function sakura:gen/traps
function sakura:gen/zones
execute if score @s sk.zid matches 1.. run function sakura:zone/tick
function sakura:gen/jumps
execute if score @s sk.jst matches 1.. run function sakura:jump/tick
