scoreboard players add #t sk.t 1
scoreboard players operation #t5 sk.t = #t sk.t
scoreboard players operation #t5 sk.t %= #5 sk.const
scoreboard players operation #t10 sk.t = #t sk.t
scoreboard players operation #t10 sk.t %= #10 sk.const
scoreboard players operation #t100 sk.t = #t sk.t
scoreboard players operation #t100 sk.t %= #100 sk.const
execute as @a at @s run function sakura:player/tick
execute as @e[type=minecraft:interaction,tag=sk.garage] run function sakura:garage/poll
execute if score #t5 sk.t matches 0 as @e[type=kurumamod:car,tag=sk.show] run function sakura:show/guard
execute if score #t100 sk.t matches 0 run function sakura:gen/showroom
execute if score #t10 sk.t matches 0 run function sakura:gen/markers
