execute as Tester on vehicle at @s run function skt:move with storage skt:d cur
scoreboard players remove #n skt 1
execute if score #n skt matches 1.. run return run schedule function skt:step 1t
function skt:next
