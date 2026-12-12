# 富士御中道拉力（拉力赛，10 个门，最后一个门是终点）
execute if score @s sk.rg matches 0 if entity @s[x=-2107,y=128,z=-404,dx=14,dy=5,dz=8] run return run function sakura:race/cp
execute if score @s sk.rg matches 1 if entity @s[x=-2148,y=129,z=-262,dx=14,dy=5,dz=8] run return run function sakura:race/cp
execute if score @s sk.rg matches 2 if entity @s[x=-2339,y=129,z=-48,dx=12,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 3 if entity @s[x=-2627,y=114,z=-25,dx=10,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 4 if entity @s[x=-2851,y=107,z=-214,dx=14,dy=5,dz=10] run return run function sakura:race/cp
execute if score @s sk.rg matches 5 if entity @s[x=-2896,y=115,z=-493,dx=14,dy=5,dz=6] run return run function sakura:race/cp
execute if score @s sk.rg matches 6 if entity @s[x=-2753,y=134,z=-746,dx=12,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 7 if entity @s[x=-2471,y=125,z=-784,dx=12,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 8 if entity @s[x=-2207,y=129,z=-692,dx=14,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 9 if entity @s[x=-2111,y=129,z=-429,dx=14,dy=5,dz=8] run return run function sakura:race/finish {id:"r_ochudo",name:"富士御中道拉力",reward:6000,again:1200,pb:600}
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 0 run particle minecraft:end_rod -2099.5 131 -399.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 1 run particle minecraft:end_rod -2140.5 132 -257.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 2 run particle minecraft:end_rod -2332.5 132 -40.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 3 run particle minecraft:end_rod -2621.5 117 -17.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 4 run particle minecraft:end_rod -2843.5 110 -208.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 5 run particle minecraft:end_rod -2888.5 118 -489.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 6 run particle minecraft:end_rod -2746.5 137 -738.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 7 run particle minecraft:end_rod -2464.5 128 -776.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 8 run particle minecraft:end_rod -2199.5 132 -684.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 9 run particle minecraft:end_rod -2103.5 132 -424.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 run function sakura:gen/race/r_ochudo/hud
