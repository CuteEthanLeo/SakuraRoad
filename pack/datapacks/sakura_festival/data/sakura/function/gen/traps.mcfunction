scoreboard players set #in sk.tmp 0
execute if entity @s[x=1951,y=74,z=-498,dx=20,dy=5,dz=24] run scoreboard players set #in sk.tmp 1
execute if entity @s[x=3756,y=63,z=859,dx=22,dy=5,dz=22] run scoreboard players set #in sk.tmp 2
execute if entity @s[x=2567,y=70,z=2424,dx=10,dy=5,dz=26] run scoreboard players set #in sk.tmp 3
execute if entity @s[x=754,y=64,z=2466,dx=6,dy=5,dz=26] run scoreboard players set #in sk.tmp 4
execute if entity @s[x=-2129,y=76,z=2558,dx=18,dy=5,dz=24] run scoreboard players set #in sk.tmp 5
execute if entity @s[x=2416,y=68,z=2507,dx=12,dy=5,dz=18] run scoreboard players set #in sk.tmp 6
execute if entity @s[x=1592,y=71,z=-1400,dx=8,dy=5,dz=18] run scoreboard players set #in sk.tmp 7
execute if entity @s[x=511,y=64,z=1026,dx=18,dy=5,dz=6] run scoreboard players set #in sk.tmp 8
execute if entity @s[x=2108,y=62,z=-2153,dx=8,dy=5,dz=22] run scoreboard players set #in sk.tmp 9
execute if score #in sk.tmp matches 1.. unless score #in sk.tmp = @s sk.lt run function sakura:gen/traps_hit
scoreboard players operation @s sk.lt = #in sk.tmp
