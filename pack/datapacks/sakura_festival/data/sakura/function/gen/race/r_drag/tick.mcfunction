# 樱途直线加速（直线加速，3 个门，最后一个门是终点）
execute if score @s sk.rg matches 0 if entity @s[x=1164,y=64,z=208,dx=8,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 1 if entity @s[x=1514,y=64,z=217,dx=8,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 2 if entity @s[x=1694,y=64,z=249,dx=12,dy=5,dz=22] run return run function sakura:race/finish {id:"r_drag",name:"樱途直线加速",reward:1500,again:300,pb:150}
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 0 run particle minecraft:end_rod 1168.5 67 219.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 1 run particle minecraft:end_rod 1518.5 67 228.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 2 run particle minecraft:end_rod 1700.5 67 260.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 run function sakura:gen/race/r_drag/hud
