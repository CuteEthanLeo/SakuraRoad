# 新宿环状（街道赛，23 个门，最后一个门是终点）
execute if score @s sk.rg matches 0 if entity @s[x=1888,y=62,z=-2120,dx=14,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 1 if entity @s[x=2089,y=62,z=-2152,dx=8,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 2 if entity @s[x=2489,y=63,z=-2173,dx=6,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 3 if entity @s[x=2889,y=65,z=-2180,dx=6,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 4 if entity @s[x=3289,y=65,z=-2178,dx=6,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 5 if entity @s[x=3689,y=62,z=-2166,dx=6,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 6 if entity @s[x=4085,y=62,z=-2129,dx=10,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 7 if entity @s[x=4195,y=62,z=-1770,dx=22,dy=5,dz=8] run return run function sakura:race/cp
execute if score @s sk.rg matches 8 if entity @s[x=4210,y=62,z=-1369,dx=22,dy=5,dz=6] run return run function sakura:race/cp
execute if score @s sk.rg matches 9 if entity @s[x=4213,y=63,z=-969,dx=22,dy=5,dz=6] run return run function sakura:race/cp
execute if score @s sk.rg matches 10 if entity @s[x=4207,y=64,z=-569,dx=22,dy=5,dz=6] run return run function sakura:race/cp
execute if score @s sk.rg matches 11 if entity @s[x=4186,y=62,z=-171,dx=22,dy=5,dz=8] run return run function sakura:race/cp
execute if score @s sk.rg matches 12 if entity @s[x=3970,y=62,z=75,dx=8,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 13 if entity @s[x=3571,y=62,z=99,dx=6,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 14 if entity @s[x=3172,y=63,z=107,dx=6,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 15 if entity @s[x=2772,y=63,z=107,dx=6,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 16 if entity @s[x=2372,y=62,z=97,dx=6,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 17 if entity @s[x=1971,y=62,z=67,dx=10,dy=5,dz=22] run return run function sakura:race/cp
execute if score @s sk.rg matches 18 if entity @s[x=1800,y=62,z=-235,dx=22,dy=5,dz=8] run return run function sakura:race/cp
execute if score @s sk.rg matches 19 if entity @s[x=1782,y=62,z=-633,dx=22,dy=5,dz=6] run return run function sakura:race/cp
execute if score @s sk.rg matches 20 if entity @s[x=1778,y=63,z=-1033,dx=20,dy=5,dz=6] run return run function sakura:race/cp
execute if score @s sk.rg matches 21 if entity @s[x=1782,y=64,z=-1433,dx=22,dy=5,dz=6] run return run function sakura:race/cp
execute if score @s sk.rg matches 22 if entity @s[x=1801,y=62,z=-1834,dx=22,dy=5,dz=8] run return run function sakura:race/finish {id:"r_shinjuku_ring",name:"新宿环状",reward:5000,again:1000,pb:500}
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 0 run particle minecraft:end_rod 1895.5 65 -2108.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 1 run particle minecraft:end_rod 2093.5 65 -2140.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 2 run particle minecraft:end_rod 2492.5 66 -2161.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 3 run particle minecraft:end_rod 2892.5 68 -2168.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 4 run particle minecraft:end_rod 3292.5 68 -2166.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 5 run particle minecraft:end_rod 3692.5 65 -2154.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 6 run particle minecraft:end_rod 4090.5 65 -2117.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 7 run particle minecraft:end_rod 4206.5 65 -1765.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 8 run particle minecraft:end_rod 4221.5 65 -1365.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 9 run particle minecraft:end_rod 4224.5 66 -965.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 10 run particle minecraft:end_rod 4218.5 67 -565.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 11 run particle minecraft:end_rod 4197.5 65 -166.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 12 run particle minecraft:end_rod 3974.5 65 86.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 13 run particle minecraft:end_rod 3574.5 65 110.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 14 run particle minecraft:end_rod 3175.5 66 118.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 15 run particle minecraft:end_rod 2775.5 66 118.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 16 run particle minecraft:end_rod 2375.5 65 108.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 17 run particle minecraft:end_rod 1976.5 65 78.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 18 run particle minecraft:end_rod 1811.5 65 -230.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 19 run particle minecraft:end_rod 1793.5 65 -629.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 20 run particle minecraft:end_rod 1788.5 66 -1029.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 21 run particle minecraft:end_rod 1793.5 67 -1429.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 22 run particle minecraft:end_rod 1812.5 65 -1829.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 run function sakura:gen/race/r_shinjuku_ring/hud
