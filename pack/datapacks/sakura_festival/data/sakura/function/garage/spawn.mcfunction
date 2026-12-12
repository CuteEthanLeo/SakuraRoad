# 领车：$(i) 车库序号，$(id) CarId
execute if score @s sk.rst matches 2.. run return run tellraw @s {text:"比赛进行中不能换车（菜单里可以放弃赛事）",color:"red"}
$scoreboard players set @s sk.lastcar $(i)
function sakura:garage/remove_mine
$data modify storage sakura:tmp sp set value {id:"$(id)"}
execute store result score #x sk.tmp run data get entity @s Pos[0] 10
execute store result score #y sk.tmp run data get entity @s Pos[1] 10
execute store result score #z sk.tmp run data get entity @s Pos[2] 10
scoreboard players add #y sk.tmp 6
execute store result storage sakura:tmp sp.x double 0.1 run scoreboard players get #x sk.tmp
execute store result storage sakura:tmp sp.y double 0.1 run scoreboard players get #y sk.tmp
execute store result storage sakura:tmp sp.z double 0.1 run scoreboard players get #z sk.tmp
execute store result storage sakura:tmp sp.yaw int 1 run data get entity @s Rotation[0]
function sakura:gen/spawn_pos
function sakura:garage/summon with storage sakura:tmp sp
