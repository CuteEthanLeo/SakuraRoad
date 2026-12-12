# #old → #st 星：按档发奖、加星数
scoreboard players set #amt sk.tmp 0
execute if score #old sk.tmp matches ..0 if score #st sk.tmp matches 1.. run scoreboard players add #amt sk.tmp 500
execute if score #old sk.tmp matches ..1 if score #st sk.tmp matches 2.. run scoreboard players add #amt sk.tmp 500
execute if score #old sk.tmp matches ..2 if score #st sk.tmp matches 3.. run scoreboard players add #amt sk.tmp 1000
scoreboard players operation #gain sk.tmp = #st sk.tmp
scoreboard players operation #gain sk.tmp -= #old sk.tmp
execute if score #gain sk.tmp matches 1.. run scoreboard players operation @s sk.nstar += #gain sk.tmp
execute if score #amt sk.tmp matches 1.. run function sakura:util/award
execute if score #st sk.tmp matches 3 run advancement grant @s only sakura:three_stars
