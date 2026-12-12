# 中心—海岸冲刺（公路赛，11 个门，最后一个门是终点）
execute if score @s sk.rg matches 0 if entity @s[x=511,y=64,z=1032,dx=18,dy=5,dz=6] run return run function sakura:race/cp
execute if score @s sk.rg matches 1 if entity @s[x=540,y=64,z=1329,dx=18,dy=5,dz=8] run return run function sakura:race/cp
execute if score @s sk.rg matches 2 if entity @s[x=605,y=75,z=1621,dx=18,dy=5,dz=10] run return run function sakura:race/cp
execute if score @s sk.rg matches 3 if entity @s[x=694,y=79,z=1906,dx=18,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 4 if entity @s[x=771,y=69,z=2198,dx=18,dy=5,dz=8] run return run function sakura:race/cp
execute if score @s sk.rg matches 5 if entity @s[x=966,y=64,z=2462,dx=8,dy=5,dz=26] run return run function sakura:race/cp
execute if score @s sk.rg matches 6 if entity @s[x=1265,y=65,z=2442,dx=8,dy=5,dz=26] run return run function sakura:race/cp
execute if score @s sk.rg matches 7 if entity @s[x=1565,y=64,z=2422,dx=8,dy=5,dz=26] run return run function sakura:race/cp
execute if score @s sk.rg matches 8 if entity @s[x=1864,y=64,z=2400,dx=8,dy=5,dz=26] run return run function sakura:race/cp
execute if score @s sk.rg matches 9 if entity @s[x=2164,y=65,z=2387,dx=6,dy=5,dz=26] run return run function sakura:race/cp
execute if score @s sk.rg matches 10 if entity @s[x=2196,y=65,z=2386,dx=6,dy=5,dz=26] run return run function sakura:race/finish {id:"r_hub_coast",name:"中心—海岸冲刺",reward:3000,again:600,pb:300}
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 0 run particle minecraft:end_rod 520.5 67 1035.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 1 run particle minecraft:end_rod 549.5 67 1333.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 2 run particle minecraft:end_rod 614.5 78 1626.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 3 run particle minecraft:end_rod 703.5 82 1912.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 4 run particle minecraft:end_rod 780.5 72 2202.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 5 run particle minecraft:end_rod 970.5 67 2475.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 6 run particle minecraft:end_rod 1269.5 68 2455.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 7 run particle minecraft:end_rod 1569.5 67 2435.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 8 run particle minecraft:end_rod 1868.5 67 2413.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 9 run particle minecraft:end_rod 2167.5 68 2400.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 10 run particle minecraft:end_rod 2199.5 68 2399.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 run function sakura:gen/race/r_hub_coast/hud
