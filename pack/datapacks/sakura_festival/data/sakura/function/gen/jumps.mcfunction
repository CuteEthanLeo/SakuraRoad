scoreboard players set #in sk.tmp 0
execute if entity @s[x=-402,y=66,z=-2344,dx=16,dy=5,dz=14] run scoreboard players set #in sk.tmp 1
execute if entity @s[x=1583,y=66,z=-2257,dx=16,dy=5,dz=12] run scoreboard players set #in sk.tmp 2
execute if entity @s[x=-2780,y=135,z=-722,dx=14,dy=5,dz=14] run scoreboard players set #in sk.tmp 3
execute if entity @s[x=3131,y=84,z=-2822,dx=14,dy=5,dz=14] run scoreboard players set #in sk.tmp 4
execute if entity @s[x=170,y=68,z=-2209,dx=12,dy=5,dz=14] run scoreboard players set #in sk.tmp 5
execute if score #in sk.tmp matches 1.. unless score #in sk.tmp = @s sk.ljp run function sakura:gen/jumps_hit
scoreboard players operation @s sk.ljp = #in sk.tmp
