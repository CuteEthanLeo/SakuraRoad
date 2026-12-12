scoreboard players set #in sk.tmp 0
execute if entity @s[x=-3122,y=69,z=1872,dx=22,dy=5,dz=22] run scoreboard players set #in sk.tmp 1
execute if entity @s[x=-3697,y=69,z=1181,dx=24,dy=5,dz=20] run scoreboard players set #in sk.tmp 2
execute if entity @s[x=4367,y=63,z=114,dx=26,dy=5,dz=10] run scoreboard players set #in sk.tmp 3
execute if entity @s[x=3824,y=67,z=794,dx=22,dy=5,dz=22] run scoreboard players set #in sk.tmp 4
execute if entity @s[x=1636,y=63,z=2627,dx=8,dy=5,dz=18] run scoreboard players set #in sk.tmp 5
execute if entity @s[x=941,y=64,z=2693,dx=6,dy=5,dz=18] run scoreboard players set #in sk.tmp 6
execute if entity @s[x=-768,y=171,z=1111,dx=12,dy=5,dz=16] run scoreboard players set #in sk.tmp 7
execute if entity @s[x=-1380,y=177,z=1193,dx=10,dy=5,dz=16] run scoreboard players set #in sk.tmp 8
execute if entity @s[x=-2190,y=130,z=-169,dx=14,dy=5,dz=14] run scoreboard players set #in sk.tmp 9
execute if entity @s[x=-2802,y=108,z=-139,dx=14,dy=5,dz=14] run scoreboard players set #in sk.tmp 10
execute if score #in sk.tmp matches 1.. unless score #in sk.tmp = @s sk.lzg run function sakura:gen/zones_hit
scoreboard players operation @s sk.lzg = #in sk.tmp
