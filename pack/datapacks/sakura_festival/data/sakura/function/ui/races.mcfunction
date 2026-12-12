data modify storage sakura:ui actions set value []
execute if entity @s[tag=sk.rd.r_grand_loop] run function sakura:gen/race_entry/r_grand_loop
execute if entity @s[tag=sk.rd.r_circuit_gp] run function sakura:gen/race_entry/r_circuit_gp
execute if entity @s[tag=sk.rd.r_drag] run function sakura:gen/race_entry/r_drag
execute if entity @s[tag=sk.rd.r_shinjuku_ring] run function sakura:gen/race_entry/r_shinjuku_ring
execute if entity @s[tag=sk.rd.r_shuto] run function sakura:gen/race_entry/r_shuto
execute if entity @s[tag=sk.rd.r_hakone_up] run function sakura:gen/race_entry/r_hakone_up
execute if entity @s[tag=sk.rd.r_skyline] run function sakura:gen/race_entry/r_skyline
execute if entity @s[tag=sk.rd.r_subaru] run function sakura:gen/race_entry/r_subaru
execute if entity @s[tag=sk.rd.r_ochudo] run function sakura:gen/race_entry/r_ochudo
execute if entity @s[tag=sk.rd.r_rice] run function sakura:gen/race_entry/r_rice
execute if entity @s[tag=sk.rd.r_forest] run function sakura:gen/race_entry/r_forest
execute if entity @s[tag=sk.rd.r_lakes] run function sakura:gen/race_entry/r_lakes
execute if entity @s[tag=sk.rd.r_plains] run function sakura:gen/race_entry/r_plains
execute if entity @s[tag=sk.rd.r_country_n] run function sakura:gen/race_entry/r_country_n
execute if entity @s[tag=sk.rd.r_shonan] run function sakura:gen/race_entry/r_shonan
execute if entity @s[tag=sk.rd.r_miura] run function sakura:gen/race_entry/r_miura
execute if entity @s[tag=sk.rd.r_hub_coast] run function sakura:gen/race_entry/r_hub_coast
execute if entity @s[tag=sk.rd.r_fuji_hakone] run function sakura:gen/race_entry/r_fuji_hakone
execute store result storage sakura:ui n int 1 run scoreboard players get @s sk.nrace
function sakura:ui/races_show with storage sakura:ui
