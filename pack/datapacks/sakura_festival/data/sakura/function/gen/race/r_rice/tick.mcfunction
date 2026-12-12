# 稻田拉力（拉力赛，21 个门，最后一个门是终点）
execute if score @s sk.rg matches 0 if entity @s[x=-312,y=64,z=-3044,dx=14,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 1 if entity @s[x=-435,y=64,z=-2826,dx=14,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 2 if entity @s[x=-510,y=63,z=-2588,dx=14,dy=5,dz=6] run return run function sakura:race/cp
execute if score @s sk.rg matches 3 if entity @s[x=-416,y=63,z=-2363,dx=14,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 4 if entity @s[x=-233,y=63,z=-2195,dx=12,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 5 if entity @s[x=8,y=64,z=-2159,dx=8,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 6 if entity @s[x=246,y=65,z=-2233,dx=10,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 7 if entity @s[x=486,y=62,z=-2237,dx=12,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 8 if entity @s[x=711,y=64,z=-1955,dx=18,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 9 if entity @s[x=869,y=64,z=-1761,dx=16,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 10 if entity @s[x=1051,y=64,z=-1591,dx=16,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 11 if entity @s[x=1248,y=63,z=-1596,dx=12,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 12 if entity @s[x=1463,y=63,z=-1723,dx=12,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 13 if entity @s[x=1638,y=64,z=-1894,dx=14,dy=5,dz=10] run return run function sakura:race/cp
execute if score @s sk.rg matches 14 if entity @s[x=1630,y=63,z=-2139,dx=14,dy=5,dz=10] run return run function sakura:race/cp
execute if score @s sk.rg matches 15 if entity @s[x=1523,y=63,z=-2365,dx=14,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 16 if entity @s[x=1327,y=63,z=-2510,dx=10,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 17 if entity @s[x=1097,y=63,z=-2608,dx=12,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 18 if entity @s[x=968,y=64,z=-2815,dx=14,dy=5,dz=10] run return run function sakura:race/cp
execute if score @s sk.rg matches 19 if entity @s[x=922,y=64,z=-3060,dx=14,dy=5,dz=8] run return run function sakura:race/cp
execute if score @s sk.rg matches 20 if entity @s[x=892,y=64,z=-3205,dx=14,dy=5,dz=10] run return run function sakura:race/finish {id:"r_rice",name:"稻田拉力",reward:5000,again:1000,pb:500}
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 0 run particle minecraft:end_rod -304.5 67 -3037.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 1 run particle minecraft:end_rod -427.5 67 -2819.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 2 run particle minecraft:end_rod -502.5 66 -2584.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 3 run particle minecraft:end_rod -408.5 66 -2356.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 4 run particle minecraft:end_rod -226.5 66 -2187.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 5 run particle minecraft:end_rod 12.5 67 -2151.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 6 run particle minecraft:end_rod 251.5 68 -2225.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 7 run particle minecraft:end_rod 492.5 65 -2229.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 8 run particle minecraft:end_rod 720.5 67 -1947.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 9 run particle minecraft:end_rod 877.5 67 -1752.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 10 run particle minecraft:end_rod 1059.5 67 -1581.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 11 run particle minecraft:end_rod 1254.5 66 -1588.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 12 run particle minecraft:end_rod 1469.5 66 -1715.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 13 run particle minecraft:end_rod 1645.5 67 -1888.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 14 run particle minecraft:end_rod 1637.5 66 -2133.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 15 run particle minecraft:end_rod 1530.5 66 -2358.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 16 run particle minecraft:end_rod 1332.5 66 -2502.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 17 run particle minecraft:end_rod 1103.5 66 -2600.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 18 run particle minecraft:end_rod 975.5 67 -2809.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 19 run particle minecraft:end_rod 929.5 67 -3055.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 20 run particle minecraft:end_rod 899.5 67 -3199.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 run function sakura:gen/race/r_rice/hud
