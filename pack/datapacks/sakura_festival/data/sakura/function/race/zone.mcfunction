$scoreboard players set @s sk.rzone $(i)
# 刚完赛 / 放弃后要先离开起点区（sk.still 为负），免得停在原地又自动发车
execute if score @s sk.still matches ..-1 run return 0
scoreboard players set @s sk.rst 1
execute if score @s sk.spd matches ..20 run scoreboard players add @s sk.still 1
execute if score @s sk.spd matches 21.. run scoreboard players set @s sk.still 0
$execute if score #t5 sk.t matches 0 run title @s actionbar [{text:"赛事「$(name)」 ",color:"gold"},{text:"$(info)  ·  停稳 2 秒开始",color:"white"}]
$execute if score @s sk.still matches 40.. run function sakura:race/countdown_begin {i:$(i),g0:$(g0),name:"$(name)",info:"$(info)"}
