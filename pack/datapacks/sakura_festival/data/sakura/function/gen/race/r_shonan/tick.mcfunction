# 湘南海岸冲刺（街道赛，12 个门，最后一个门是终点）
execute if score @s sk.rg matches 0 if entity @s[x=2429,y=68,z=2502,dx=12,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 1 if entity @s[x=2145,y=63,z=2590,dx=8,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 2 if entity @s[x=1847,y=63,z=2611,dx=6,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 3 if entity @s[x=1548,y=63,z=2638,dx=8,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 4 if entity @s[x=1250,y=62,z=2678,dx=8,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 5 if entity @s[x=952,y=64,z=2693,dx=6,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 6 if entity @s[x=652,y=65,z=2684,dx=6,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 7 if entity @s[x=352,y=65,z=2679,dx=6,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 8 if entity @s[x=51,y=76,z=2685,dx=8,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 9 if entity @s[x=-245,y=79,z=2737,dx=10,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 10 if entity @s[x=-530,y=63,z=2832,dx=12,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 11 if entity @s[x=-656,y=63,z=2891,dx=12,dy=5,dz=18] run return run function sakura:race/finish {id:"r_shonan",name:"湘南海岸冲刺",reward:4000,again:800,pb:400}
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 0 run particle minecraft:end_rod 2435.5 71 2511.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 1 run particle minecraft:end_rod 2149.5 66 2599.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 2 run particle minecraft:end_rod 1850.5 66 2620.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 3 run particle minecraft:end_rod 1552.5 66 2647.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 4 run particle minecraft:end_rod 1254.5 65 2687.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 5 run particle minecraft:end_rod 955.5 67 2702.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 6 run particle minecraft:end_rod 655.5 68 2693.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 7 run particle minecraft:end_rod 355.5 68 2688.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 8 run particle minecraft:end_rod 55.5 79 2694.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 9 run particle minecraft:end_rod -239.5 82 2746.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 10 run particle minecraft:end_rod -523.5 66 2841.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 11 run particle minecraft:end_rod -649.5 66 2900.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 run function sakura:gen/race/r_shonan/hud
