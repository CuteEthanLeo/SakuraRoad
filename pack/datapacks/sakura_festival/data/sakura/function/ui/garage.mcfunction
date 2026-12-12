data modify storage sakura:ui actions set value []
function sakura:gen/garage_list
execute store result storage sakura:ui credits int 1 run scoreboard players get @s sk.cr
execute store result storage sakura:ui owned int 1 run scoreboard players get @s sk.ncar
function sakura:ui/garage_show with storage sakura:ui
