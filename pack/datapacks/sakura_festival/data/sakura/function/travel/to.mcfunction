execute if score @s sk.rst matches 2.. run return run tellraw @s {text:"比赛进行中不能传送（菜单里可以放弃赛事）",color:"red"}
scoreboard players set @s sk.rst 0
scoreboard players set #had sk.tmp 0
execute if score @s sk.in matches 1 run scoreboard players set #had sk.tmp 1
function sakura:garage/remove_mine
ride @s dismount
$tp @s $(x) $(y) $(z) $(yaw) 0
$title @s actionbar {text:"已到达：$(name)",color:"aqua"}
scoreboard players set @s sk.wasin 0
execute if score #had sk.tmp matches 1 if score @s sk.lastcar matches 1.. run scoreboard players set @s sk.spawnw 10
playsound minecraft:entity.enderman.teleport master @s ~ ~ ~ 0.6 1.3
