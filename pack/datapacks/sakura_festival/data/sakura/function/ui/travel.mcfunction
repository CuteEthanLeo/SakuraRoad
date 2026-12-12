data modify storage sakura:ui actions set value []
function sakura:gen/travel_list
execute store result storage sakura:ui n int 1 run scoreboard players get @s sk.nloc
function sakura:ui/travel_show with storage sakura:ui
