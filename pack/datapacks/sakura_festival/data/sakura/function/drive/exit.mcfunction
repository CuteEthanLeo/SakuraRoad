# 刚下车
scoreboard players set @s sk.wasin 0
scoreboard players set @s sk.spd 0
scoreboard players set @s sk.jst 0
scoreboard players set @s sk.zid 0
scoreboard players set @s sk.lt 0
scoreboard players set @s sk.lzg 0
scoreboard players set @s sk.ljp 0
execute if score @s sk.rst matches 2 run function sakura:race/cancel_countdown
