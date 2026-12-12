# 富士箱根峠（山道赛，12 个门，最后一个门是终点）
execute if score @s sk.rg matches 0 if entity @s[x=-2434,y=119,z=11,dx=16,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 1 if entity @s[x=-2317,y=99,z=208,dx=16,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 2 if entity @s[x=-2246,y=93,z=414,dx=10,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 3 if entity @s[x=-2181,y=92,z=314,dx=12,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 4 if entity @s[x=-1943,y=86,z=310,dx=16,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 5 if entity @s[x=-1835,y=83,z=513,dx=8,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 6 if entity @s[x=-1820,y=79,z=723,dx=18,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 7 if entity @s[x=-1869,y=93,z=887,dx=18,dy=5,dz=14] run return run function sakura:race/cp
execute if score @s sk.rg matches 8 if entity @s[x=-1720,y=113,z=1007,dx=8,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 9 if entity @s[x=-1584,y=133,z=972,dx=16,dy=5,dz=16] run return run function sakura:race/cp
execute if score @s sk.rg matches 10 if entity @s[x=-1570,y=153,z=1132,dx=12,dy=5,dz=18] run return run function sakura:race/cp
execute if score @s sk.rg matches 11 if entity @s[x=-1463,y=169,z=1155,dx=16,dy=5,dz=16] run return run function sakura:race/finish {id:"r_fuji_hakone",name:"富士箱根峠",reward:5000,again:1000,pb:500}
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 0 run particle minecraft:end_rod -2425.5 122 18.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 1 run particle minecraft:end_rod -2308.5 102 215.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 2 run particle minecraft:end_rod -2240.5 96 422.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 3 run particle minecraft:end_rod -2174.5 95 323.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 4 run particle minecraft:end_rod -1934.5 89 318.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 5 run particle minecraft:end_rod -1830.5 86 522.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 6 run particle minecraft:end_rod -1810.5 82 730.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 7 run particle minecraft:end_rod -1859.5 96 894.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 8 run particle minecraft:end_rod -1715.5 116 1016.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 9 run particle minecraft:end_rod -1575.5 136 980.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 10 run particle minecraft:end_rod -1563.5 156 1141.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 if score @s sk.rg matches 11 run particle minecraft:end_rod -1454.5 172 1163.5 0.5 2.5 0.5 0.01 16 force @s
execute if score #t5 sk.t matches 0 run function sakura:gen/race/r_fuji_hakone/hud
