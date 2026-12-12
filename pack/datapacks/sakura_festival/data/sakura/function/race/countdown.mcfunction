scoreboard players remove @s sk.rcd 1
execute if score @s sk.in matches 0 run return run function sakura:race/cancel_countdown
execute if score @s sk.spd matches 31.. run return run function sakura:race/false_start
execute if score @s sk.rcd matches 60 run title @s title {text:"3",color:"red",bold:true}
execute if score @s sk.rcd matches 60 run playsound minecraft:block.note_block.pling master @s ~ ~ ~ 1 0.9
execute if score @s sk.rcd matches 40 run title @s title {text:"2",color:"gold",bold:true}
execute if score @s sk.rcd matches 40 run playsound minecraft:block.note_block.pling master @s ~ ~ ~ 1 0.9
execute if score @s sk.rcd matches 20 run title @s title {text:"1",color:"yellow",bold:true}
execute if score @s sk.rcd matches 20 run playsound minecraft:block.note_block.pling master @s ~ ~ ~ 1 0.9
execute if score @s sk.rcd matches ..0 run function sakura:race/go
