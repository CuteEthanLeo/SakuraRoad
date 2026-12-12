tag @s add sk.joined
gamemode adventure @s
scoreboard players add #next sk.pid 1
scoreboard players operation @s sk.pid = #next sk.pid
function sakura:gen/init_scores
function sakura:gen/starter_cars
function sakura:guide/give
advancement grant @s only sakura:root
scoreboard players set @s sk.welcome 60
spawnpoint @s 540 66 765 180 0
tp @s 540.5 66 765.5 180 0
