scoreboard players operation #lap sk.tmp = @s sk.rlap
scoreboard players add #lap sk.tmp 1
scoreboard players operation #cp sk.tmp = @s sk.rg
scoreboard players remove #cp sk.tmp 1
execute if score @s sk.rg matches 0 run scoreboard players set #cp sk.tmp 15
scoreboard players operation #t sk.tmp = @s sk.rt
function sakura:util/fmt_time
title @s actionbar [{text:"樱途赛道 GP  ",color:"gold"},{text:"第 ",color:"gray"},{score:{name:"#lap",objective:"sk.tmp"}},{text:"/3 圈",color:"gray"},{text:"  CP ",color:"gray"},{score:{name:"#cp",objective:"sk.tmp"},color:"white"},{text:"/15  ",color:"gray"},{score:{name:"#m",objective:"sk.tmp"}},":",{score:{name:"#s10",objective:"sk.tmp"}},{score:{name:"#s1",objective:"sk.tmp"}},".",{score:{name:"#c10",objective:"sk.tmp"}},{score:{name:"#c1",objective:"sk.tmp"}}]
