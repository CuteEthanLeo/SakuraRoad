$scoreboard players remove @s sk.cr $(price)
$tag @s add $(tag)
scoreboard players add @s sk.ncar 1
$tellraw @s [{text:"✔ 解锁了 ",color:"green"},{text:"$(name)",color:"white",bold:true},{text:"  −$(price) 积分",color:"gray"}]
playsound minecraft:entity.player.levelup master @s ~ ~ ~ 0.8 1.2
execute if score @s sk.ncar matches 7.. run advancement grant @s only sakura:collector
$function sakura:garage/spawn {i:$(i),id:"$(id)"}
