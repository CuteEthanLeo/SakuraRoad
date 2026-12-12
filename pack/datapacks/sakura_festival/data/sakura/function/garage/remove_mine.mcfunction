# 收回这个玩家之前领的车
scoreboard players operation #me sk.tmp = @s sk.pid
execute as @e[type=kurumamod:car,tag=sk.car] if score @s sk.own = #me sk.tmp run kill @s
