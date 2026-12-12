# 发积分：#amt sk.tmp
scoreboard players operation @s sk.cr += #amt sk.tmp
scoreboard players operation @s sk.crt += #amt sk.tmp
execute if score @s sk.crt matches 100000.. run advancement grant @s only sakura:rich
