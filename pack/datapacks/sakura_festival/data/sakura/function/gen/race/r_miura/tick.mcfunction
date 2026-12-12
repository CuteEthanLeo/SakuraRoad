# 三浦岬山路（山道赛，7 个门，最后一个门是终点）
execute if score @s sk.rg matches 0 if entity @s[x=3303,y=71,z=2363,dx=14,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 1 if entity @s[x=3436,y=77,z=2512,dx=16,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 2 if entity @s[x=3513,y=78,z=2698,dx=16,dy=5,dz=10] run return run function sakura:race/cp
execute if score @s sk.rg matches 3 if entity @s[x=3447,y=81,z=2868,dx=16,dy=5,dz=10] run return run function sakura:race/cp
execute if score @s sk.rg matches 4 if entity @s[x=3515,y=86,z=3044,dx=16,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 5 if entity @s[x=3572,y=73,z=3220,dx=16,dy=5,dz=8] run return run function sakura:race/cp
execute if score @s sk.rg matches 6 if entity @s[x=3632,y=69,z=3324,dx=16,dy=5,dz=12] run return run function sakura:race/finish {id:"r_miura",name:"三浦岬山路",reward:3000,again:600,pb:300}
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 0 run particle minecraft:end_rod 3310.5 74 2371.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 1 run particle minecraft:end_rod 3444.5 80 2519.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 2 run particle minecraft:end_rod 3521.5 81 2703.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 3 run particle minecraft:end_rod 3455.5 84 2873.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 4 run particle minecraft:end_rod 3523.5 89 3051.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 5 run particle minecraft:end_rod 3580.5 76 3224.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 6 run particle minecraft:end_rod 3640.5 72 3330.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 run function sakura:gen/race/r_miura/hud
