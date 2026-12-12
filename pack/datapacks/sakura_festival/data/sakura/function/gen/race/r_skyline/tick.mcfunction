# 芦之湖山脊线（山道赛，16 个门，最后一个门是终点）
execute if score @s sk.rg matches 0 if entity @s[x=-547,y=174,z=1266,dx=10,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 1 if entity @s[x=-751,y=170,z=1124,dx=14,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 2 if entity @s[x=-976,y=166,z=1069,dx=16,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 3 if entity @s[x=-1170,y=176,z=1136,dx=10,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 4 if entity @s[x=-1407,y=175,z=1201,dx=10,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 5 if entity @s[x=-1554,y=173,z=1376,dx=16,dy=5,dz=8] run return run function sakura:race/cp
execute if score @s sk.rg matches 6 if entity @s[x=-1637,y=172,z=1579,dx=16,dy=5,dz=8] run return run function sakura:race/cp
execute if score @s sk.rg matches 7 if entity @s[x=-1573,y=171,z=1800,dx=16,dy=5,dz=10] run return run function sakura:race/cp
execute if score @s sk.rg matches 8 if entity @s[x=-1559,y=163,z=1968,dx=14,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 9 if entity @s[x=-1364,y=148,z=2062,dx=12,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 10 if entity @s[x=-1144,y=143,z=2177,dx=12,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 11 if entity @s[x=-913,y=143,z=2114,dx=10,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 12 if entity @s[x=-702,y=161,z=2140,dx=16,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 13 if entity @s[x=-583,y=153,z=2290,dx=14,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 14 if entity @s[x=-568,y=128,z=2497,dx=16,dy=5,dz=8] run return run function sakura:race/cp
execute if score @s sk.rg matches 15 if entity @s[x=-548,y=123,z=2523,dx=14,dy=5,dz=16] run return run function sakura:race/finish {id:"r_skyline",name:"芦之湖山脊线",reward:5000,again:1000,pb:500}
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 0 run particle minecraft:end_rod -541.5 177 1274.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 1 run particle minecraft:end_rod -743.5 173 1132.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 2 run particle minecraft:end_rod -967.5 169 1076.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 3 run particle minecraft:end_rod -1164.5 179 1144.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 4 run particle minecraft:end_rod -1401.5 178 1209.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 5 run particle minecraft:end_rod -1545.5 176 1380.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 6 run particle minecraft:end_rod -1628.5 175 1583.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 7 run particle minecraft:end_rod -1564.5 174 1805.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 8 run particle minecraft:end_rod -1551.5 166 1976.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 9 run particle minecraft:end_rod -1357.5 151 2070.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 10 run particle minecraft:end_rod -1137.5 146 2185.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 11 run particle minecraft:end_rod -907.5 146 2122.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 12 run particle minecraft:end_rod -693.5 164 2147.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 13 run particle minecraft:end_rod -575.5 156 2298.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 14 run particle minecraft:end_rod -559.5 131 2501.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 15 run particle minecraft:end_rod -540.5 126 2531.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 run function sakura:gen/race/r_skyline/hud
