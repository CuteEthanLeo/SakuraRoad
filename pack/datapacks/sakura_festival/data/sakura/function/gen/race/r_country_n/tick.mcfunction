# 北部乡道（公路赛，12 个门，最后一个门是终点）
execute if score @s sk.rg matches 0 if entity @s[x=417,y=63,z=-2886,dx=12,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 1 if entity @s[x=617,y=64,z=-3053,dx=12,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 2 if entity @s[x=838,y=64,z=-3189,dx=10,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 3 if entity @s[x=1095,y=64,z=-3233,dx=6,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 4 if entity @s[x=1353,y=64,z=-3209,dx=8,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 5 if entity @s[x=1607,y=81,z=-3155,dx=8,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 6 if entity @s[x=1855,y=84,z=-3079,dx=10,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 7 if entity @s[x=2093,y=65,z=-2977,dx=12,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 8 if entity @s[x=2315,y=89,z=-2842,dx=12,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 9 if entity @s[x=2514,y=94,z=-2677,dx=14,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 10 if entity @s[x=2677,y=88,z=-2473,dx=14,dy=5,dz=10] run return run function sakura:race/cp
execute if score @s sk.rg matches 11 if entity @s[x=2693,y=86,z=-2404,dx=14,dy=5,dz=6] run return run function sakura:race/finish {id:"r_country_n",name:"北部乡道",reward:3000,again:600,pb:300}
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 0 run particle minecraft:end_rod 423.5 66 -2878.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 1 run particle minecraft:end_rod 623.5 67 -3045.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 2 run particle minecraft:end_rod 843.5 67 -3181.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 3 run particle minecraft:end_rod 1098.5 67 -3225.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 4 run particle minecraft:end_rod 1357.5 67 -3201.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 5 run particle minecraft:end_rod 1611.5 84 -3147.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 6 run particle minecraft:end_rod 1860.5 87 -3071.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 7 run particle minecraft:end_rod 2099.5 68 -2969.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 8 run particle minecraft:end_rod 2321.5 92 -2834.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 9 run particle minecraft:end_rod 2521.5 97 -2669.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 10 run particle minecraft:end_rod 2684.5 91 -2467.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 11 run particle minecraft:end_rod 2700.5 89 -2400.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 run function sakura:gen/race/r_country_n/hud
