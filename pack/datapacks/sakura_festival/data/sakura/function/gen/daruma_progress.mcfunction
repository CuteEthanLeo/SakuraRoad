advancement grant @s only sakura:daruma_1
execute if score @s sk.ndar matches 10.. run advancement grant @s only sakura:daruma_10
execute if score @s sk.ndar matches 28.. unless entity @s[advancements={sakura:daruma_all=true}] run function sakura:daruma/all
