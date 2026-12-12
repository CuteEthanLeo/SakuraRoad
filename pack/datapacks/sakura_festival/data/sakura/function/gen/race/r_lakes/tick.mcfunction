# 富士五湖巡游（公路赛，18 个门，最后一个门是终点）
execute if score @s sk.rg matches 0 if entity @s[x=-3419,y=78,z=-1334,dx=10,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 1 if entity @s[x=-3641,y=82,z=-1456,dx=16,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 2 if entity @s[x=-3416,y=77,z=-1549,dx=10,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 3 if entity @s[x=-3164,y=77,z=-1581,dx=10,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 4 if entity @s[x=-2916,y=91,z=-1590,dx=18,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 5 if entity @s[x=-2725,y=95,z=-1737,dx=10,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 6 if entity @s[x=-2457,y=115,z=-1783,dx=18,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 7 if entity @s[x=-2203,y=114,z=-1762,dx=18,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 8 if entity @s[x=-2207,y=94,z=-1512,dx=14,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 9 if entity @s[x=-2181,y=90,z=-1313,dx=10,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 10 if entity @s[x=-1930,y=84,z=-1464,dx=14,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 11 if entity @s[x=-1666,y=79,z=-1547,dx=16,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 12 if entity @s[x=-1519,y=88,z=-1286,dx=18,dy=5,dz=6] run return run function sakura:race/cp
execute if score @s sk.rg matches 13 if entity @s[x=-1509,y=90,z=-1318,dx=18,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 14 if entity @s[x=-1411,y=87,z=-1504,dx=6,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 15 if entity @s[x=-1186,y=76,z=-1338,dx=18,dy=5,dz=10] run return run function sakura:race/cp
execute if score @s sk.rg matches 16 if entity @s[x=-983,y=69,z=-1135,dx=16,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 17 if entity @s[x=-858,y=69,z=-1008,dx=16,dy=5,dz=16] run return run function sakura:race/finish {id:"r_lakes",name:"富士五湖巡游",reward:4000,again:800,pb:400}
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 0 run particle minecraft:end_rod -3413.5 81 -1324.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 1 run particle minecraft:end_rod -3632.5 85 -1447.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 2 run particle minecraft:end_rod -3410.5 80 -1539.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 3 run particle minecraft:end_rod -3158.5 80 -1571.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 4 run particle minecraft:end_rod -2906.5 94 -1583.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 5 run particle minecraft:end_rod -2719.5 98 -1727.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 6 run particle minecraft:end_rod -2447.5 118 -1775.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 7 run particle minecraft:end_rod -2193.5 117 -1754.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 8 run particle minecraft:end_rod -2199.5 97 -1502.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 9 run particle minecraft:end_rod -2175.5 93 -1303.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 10 run particle minecraft:end_rod -1922.5 87 -1454.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 11 run particle minecraft:end_rod -1657.5 82 -1538.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 12 run particle minecraft:end_rod -1509.5 91 -1282.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 13 run particle minecraft:end_rod -1499.5 93 -1311.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 14 run particle minecraft:end_rod -1407.5 90 -1494.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 15 run particle minecraft:end_rod -1176.5 79 -1332.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 16 run particle minecraft:end_rod -974.5 72 -1126.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 17 run particle minecraft:end_rod -849.5 72 -999.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 run function sakura:gen/race/r_lakes/hud
