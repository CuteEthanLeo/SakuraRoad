# 每个玩家每 tick（as @a at @s）
execute unless entity @s[tag=sk.joined] run function sakura:player/first_join
execute if score @s sk.left matches 1.. run function sakura:player/rejoin
execute if entity @s[y=-64,dy=50] run tp @s 540.5 66 765.5
scoreboard players enable @s sk.menu
scoreboard players enable @s sk.car
scoreboard players enable @s sk.buy
scoreboard players enable @s sk.buyok
scoreboard players enable @s sk.go
execute if score @s sk.menu matches 1.. run function sakura:menu/trigger
execute if score @s sk.car matches 1.. run function sakura:garage/trigger
execute if score @s sk.buy matches 1.. run function sakura:garage/buy_ask
execute if score @s sk.buyok matches 1.. run function sakura:garage/buy
execute if score @s sk.go matches 1.. run function sakura:travel/trigger
execute if score @s sk.welcome matches 1.. run function sakura:player/welcome_tick
execute if score @s sk.spawnw matches 1.. run function sakura:garage/spawn_wait
execute store success score @s sk.in if predicate sakura:in_car
execute if score @s sk.in matches 1 run function sakura:drive/tick
execute if score @s sk.in matches 0 if score @s sk.wasin matches 1 run function sakura:drive/exit
execute if score #t10 sk.t matches 0 run function sakura:gen/discover
function sakura:gen/daruma
execute if score @s sk.in matches 1 unless score @s sk.rst matches 2.. run function sakura:gen/race_zones
execute if score @s sk.rst matches 2.. run function sakura:race/tick
