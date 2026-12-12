# 富士斯巴鲁登山赛（山道赛，7 个门，最后一个门是终点）
execute if score @s sk.rg matches 0 if entity @s[x=-2234,y=91,z=-1521,dx=14,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 1 if entity @s[x=-2255,y=90,z=-1340,dx=16,dy=5,dz=12] run return run function sakura:race/cp
execute if score @s sk.rg matches 2 if entity @s[x=-2162,y=92,z=-1162,dx=16,dy=5,dz=8] run return run function sakura:race/cp
execute if score @s sk.rg matches 3 if entity @s[x=-2247,y=101,z=-994,dx=14,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 4 if entity @s[x=-2394,y=113,z=-872,dx=16,dy=5,dz=8] run return run function sakura:race/cp
execute if score @s sk.rg matches 5 if entity @s[x=-2359,y=131,z=-712,dx=8,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 6 if entity @s[x=-2405,y=135,z=-728,dx=10,dy=5,dz=16] run return run function sakura:race/finish {id:"r_subaru",name:"富士斯巴鲁登山赛",reward:4000,again:800,pb:400}
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 0 run particle minecraft:end_rod -2226.5 94 -1512.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 1 run particle minecraft:end_rod -2246.5 93 -1333.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 2 run particle minecraft:end_rod -2153.5 95 -1157.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 3 run particle minecraft:end_rod -2239.5 104 -985.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 4 run particle minecraft:end_rod -2385.5 116 -867.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 5 run particle minecraft:end_rod -2354.5 134 -703.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 6 run particle minecraft:end_rod -2399.5 138 -719.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 run function sakura:gen/race/r_subaru/hud
