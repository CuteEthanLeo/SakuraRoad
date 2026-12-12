# 关东平原大道（公路赛，15 个门，最后一个门是终点）
execute if score @s sk.rg matches 0 if entity @s[x=-1296,y=65,z=-2716,dx=16,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 1 if entity @s[x=-1082,y=64,z=-2927,dx=16,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 2 if entity @s[x=-820,y=63,z=-3073,dx=12,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 3 if entity @s[x=-530,y=63,z=-3156,dx=8,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 4 if entity @s[x=-232,y=64,z=-3155,dx=10,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 5 if entity @s[x=41,y=64,z=-3040,dx=14,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 6 if entity @s[x=273,y=64,z=-2851,dx=16,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 7 if entity @s[x=429,y=63,z=-2596,dx=18,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 8 if entity @s[x=525,y=62,z=-2312,dx=18,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 9 if entity @s[x=651,y=64,z=-2042,dx=18,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 10 if entity @s[x=832,y=64,z=-1803,dx=16,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 11 if entity @s[x=1046,y=64,z=-1595,dx=16,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 12 if entity @s[x=1314,y=64,z=-1458,dx=10,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 13 if entity @s[x=1608,y=72,z=-1397,dx=8,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 14 if entity @s[x=1787,y=64,z=-1360,dx=10,dy=5,dz=18] run return run function sakura:race/finish {id:"r_plains",name:"关东平原大道",reward:4000,again:800,pb:400}
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 0 run particle minecraft:end_rod -1287.5 68 -2707.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 1 run particle minecraft:end_rod -1073.5 67 -2917.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 2 run particle minecraft:end_rod -813.5 66 -3063.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 3 run particle minecraft:end_rod -525.5 66 -3146.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 4 run particle minecraft:end_rod -226.5 67 -3145.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 5 run particle minecraft:end_rod 48.5 67 -3030.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 6 run particle minecraft:end_rod 281.5 67 -2842.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 7 run particle minecraft:end_rod 438.5 66 -2589.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 8 run particle minecraft:end_rod 534.5 65 -2305.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 9 run particle minecraft:end_rod 660.5 67 -2034.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 10 run particle minecraft:end_rod 840.5 67 -1794.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 11 run particle minecraft:end_rod 1054.5 67 -1585.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 12 run particle minecraft:end_rod 1319.5 67 -1448.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 13 run particle minecraft:end_rod 1612.5 75 -1387.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 14 run particle minecraft:end_rod 1792.5 67 -1350.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 run function sakura:gen/race/r_plains/hud
