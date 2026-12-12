$data modify storage sakura:ui buy set value {i:$(i),name:"$(name)",price:$(price)}
execute store result storage sakura:ui buy.credits int 1 run scoreboard players get @s sk.cr
function sakura:ui/buy_ask_show with storage sakura:ui buy
