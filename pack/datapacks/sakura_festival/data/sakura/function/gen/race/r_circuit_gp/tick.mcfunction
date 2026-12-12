# 樱途赛道 GP（环形赛，16 个门，第 0 个门是起终点线）
execute if score @s sk.rg matches 16.. run scoreboard players set @s sk.rg 0
execute if score @s sk.rg matches 0 if entity @s[x=1296,y=64,z=204,dx=6,dy=5,dz=22] run return run function sakura:gen/race/r_circuit_gp/lap
execute if score @s sk.rg matches 1 if entity @s[x=1445,y=64,z=210,dx=8,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 2 if entity @s[x=1738,y=64,z=262,dx=12,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 3 if entity @s[x=1925,y=64,z=475,dx=22,dy=5,dz=10] run return run function sakura:race/cp
execute if score @s sk.rg matches 4 if entity @s[x=1847,y=64,z=744,dx=18,dy=5,dz=20] run return run function sakura:race/cp
execute if score @s sk.rg matches 5 if entity @s[x=1582,y=64,z=751,dx=12,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 6 if entity @s[x=1398,y=64,z=938,dx=22,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 7 if entity @s[x=1627,y=64,z=1121,dx=10,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 8 if entity @s[x=1848,y=64,z=1261,dx=22,dy=5,dz=8] run return run function sakura:race/cp
execute if score @s sk.rg matches 9 if entity @s[x=1654,y=68,z=1432,dx=8,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 10 if entity @s[x=1358,y=64,z=1388,dx=14,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 11 if entity @s[x=1113,y=64,z=1215,dx=18,dy=5,dz=20] run return run function sakura:race/cp
execute if score @s sk.rg matches 12 if entity @s[x=1020,y=64,z=966,dx=20,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 13 if entity @s[x=1002,y=64,z=717,dx=20,dy=5,dz=20] run return run function sakura:race/cp
execute if score @s sk.rg matches 14 if entity @s[x=888,y=64,z=454,dx=22,dy=5,dz=8] run return run function sakura:race/cp
execute if score @s sk.rg matches 15 if entity @s[x=1058,y=64,z=224,dx=10,dy=5,dz=22] run return run function sakura:race/cp
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 0 run particle minecraft:end_rod 1299.5 67 215.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 1 run particle minecraft:end_rod 1449.5 67 221.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 2 run particle minecraft:end_rod 1744.5 67 273.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 3 run particle minecraft:end_rod 1936.5 67 480.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 4 run particle minecraft:end_rod 1856.5 67 754.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 5 run particle minecraft:end_rod 1588.5 67 762.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 6 run particle minecraft:end_rod 1409.5 67 945.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 7 run particle minecraft:end_rod 1632.5 67 1132.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 8 run particle minecraft:end_rod 1859.5 67 1265.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 9 run particle minecraft:end_rod 1658.5 71 1443.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 10 run particle minecraft:end_rod 1365.5 67 1399.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 11 run particle minecraft:end_rod 1122.5 67 1225.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 12 run particle minecraft:end_rod 1030.5 67 975.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 13 run particle minecraft:end_rod 1012.5 67 727.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 14 run particle minecraft:end_rod 899.5 67 458.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 15 run particle minecraft:end_rod 1063.5 67 235.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 run function sakura:gen/race/r_circuit_gp/hud
