# #t sk.tmp（tick）→ #m #s10 #s1 #c10 #c1 和 storage sakura:tmp time
scoreboard players operation #cs sk.tmp = #t sk.tmp
scoreboard players operation #cs sk.tmp *= #5 sk.const
scoreboard players operation #m sk.tmp = #cs sk.tmp
scoreboard players operation #m sk.tmp /= #6000 sk.const
scoreboard players operation #s sk.tmp = #cs sk.tmp
scoreboard players operation #s sk.tmp /= #100 sk.const
scoreboard players operation #s sk.tmp %= #60 sk.const
scoreboard players operation #s10 sk.tmp = #s sk.tmp
scoreboard players operation #s10 sk.tmp /= #10 sk.const
scoreboard players operation #s1 sk.tmp = #s sk.tmp
scoreboard players operation #s1 sk.tmp %= #10 sk.const
scoreboard players operation #c sk.tmp = #cs sk.tmp
scoreboard players operation #c sk.tmp %= #100 sk.const
scoreboard players operation #c10 sk.tmp = #c sk.tmp
scoreboard players operation #c10 sk.tmp /= #10 sk.const
scoreboard players operation #c1 sk.tmp = #c sk.tmp
scoreboard players operation #c1 sk.tmp %= #10 sk.const
execute store result storage sakura:tmp time.m int 1 run scoreboard players get #m sk.tmp
execute store result storage sakura:tmp time.s10 int 1 run scoreboard players get #s10 sk.tmp
execute store result storage sakura:tmp time.s1 int 1 run scoreboard players get #s1 sk.tmp
execute store result storage sakura:tmp time.c10 int 1 run scoreboard players get #c10 sk.tmp
execute store result storage sakura:tmp time.c1 int 1 run scoreboard players get #c1 sk.tmp
