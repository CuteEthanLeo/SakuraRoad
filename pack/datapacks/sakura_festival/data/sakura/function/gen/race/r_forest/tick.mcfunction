# 东北林道越野（越野赛，10 个门，最后一个门是终点）
execute if score @s sk.rg matches 0 if entity @s[x=2377,y=83,z=-2873,dx=10,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 1 if entity @s[x=2566,y=79,z=-2899,dx=12,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 2 if entity @s[x=2707,y=87,z=-3036,dx=12,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 3 if entity @s[x=2878,y=89,z=-3082,dx=12,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 4 if entity @s[x=2999,y=85,z=-2926,dx=10,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 5 if entity @s[x=3150,y=81,z=-2799,dx=12,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 6 if entity @s[x=3280,y=79,z=-2655,dx=12,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 7 if entity @s[x=3099,y=80,z=-2587,dx=8,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 8 if entity @s[x=2940,y=94,z=-2510,dx=12,dy=5,dz=10] run return run function sakura:race/cp
execute if score @s sk.rg matches 9 if entity @s[x=2894,y=105,z=-2423,dx=12,dy=5,dz=6] run return run function sakura:race/finish {id:"r_forest",name:"东北林道越野",reward:3500,again:700,pb:350}
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 0 run particle minecraft:end_rod 2382.5 86 -2866.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 1 run particle minecraft:end_rod 2572.5 82 -2892.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 2 run particle minecraft:end_rod 2713.5 90 -3029.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 3 run particle minecraft:end_rod 2884.5 92 -3075.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 4 run particle minecraft:end_rod 3004.5 88 -2919.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 5 run particle minecraft:end_rod 3156.5 84 -2792.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 6 run particle minecraft:end_rod 3286.5 82 -2648.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 7 run particle minecraft:end_rod 3103.5 83 -2580.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 8 run particle minecraft:end_rod 2946.5 97 -2504.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 9 run particle minecraft:end_rod 2900.5 108 -2419.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 run function sakura:gen/race/r_forest/hud
