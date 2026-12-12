scoreboard players add @s sk.rt 1
execute if score @s sk.in matches 0 run scoreboard players add @s sk.away 1
execute if score @s sk.in matches 1 run scoreboard players set @s sk.away 0
execute if score @s sk.away matches 1 run title @s actionbar {text:"回到车上继续比赛（10 秒内）",color:"red"}
execute if score @s sk.away matches 200.. run return run function sakura:race/abandon
execute if score @s sk.rt matches 36000.. run return run function sakura:race/abandon
execute if score @s sk.in matches 1 run function sakura:gen/race_dispatch
