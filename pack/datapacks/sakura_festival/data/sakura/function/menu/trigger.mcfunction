execute if score @s sk.menu matches 1 run dialog show @s sakura:menu
execute if score @s sk.menu matches 2 run function sakura:ui/garage
execute if score @s sk.menu matches 3 run function sakura:ui/travel
execute if score @s sk.menu matches 4 run function sakura:ui/races
execute if score @s sk.menu matches 5 run function sakura:ui/stats
execute if score @s sk.menu matches 6 run function sakura:guide/give
execute if score @s sk.menu matches 8 run function sakura:race/abandon
execute if score @s sk.menu matches 9 run function sakura:garage/remove_mine
execute if score @s sk.menu matches 9 run title @s actionbar {text:"已收车",color:"gray"}
scoreboard players set @s sk.menu 0
