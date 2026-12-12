# 箱根收费道爬坡（山道赛，8 个门，最后一个门是终点）
execute if score @s sk.rg matches 0 if entity @s[x=-447,y=126,z=2408,dx=12,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 1 if entity @s[x=-330,y=146,z=2255,dx=16,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 2 if entity @s[x=-254,y=165,z=2071,dx=16,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 3 if entity @s[x=-210,y=163,z=1903,dx=16,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 4 if entity @s[x=-201,y=169,z=1730,dx=16,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 5 if entity @s[x=-295,y=178,z=1560,dx=16,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 6 if entity @s[x=-375,y=177,z=1378,dx=16,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 7 if entity @s[x=-428,y=178,z=1284,dx=16,dy=5,dz=12] run return run function sakura:race/finish {id:"r_hakone_up",name:"箱根收费道爬坡",reward:4000,again:800,pb:400}
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 0 run particle minecraft:end_rod -440.5 129 2416.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 1 run particle minecraft:end_rod -321.5 149 2261.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 2 run particle minecraft:end_rod -245.5 168 2077.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 3 run particle minecraft:end_rod -201.5 166 1909.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 4 run particle minecraft:end_rod -192.5 172 1737.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 5 run particle minecraft:end_rod -286.5 181 1567.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 6 run particle minecraft:end_rod -366.5 180 1384.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 7 run particle minecraft:end_rod -419.5 181 1290.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 run function sakura:gen/race/r_hakone_up/hud
