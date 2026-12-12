# 测速点 st02 樱途环线测速 2  星级 [140, 190, 240] km/h
scoreboard players operation #v sk.tmp = @s sk.spd
scoreboard players operation #v sk.tmp /= #10 sk.const
scoreboard players set #st sk.tmp 0
execute if score #v sk.tmp matches 140.. run scoreboard players set #st sk.tmp 1
execute if score #v sk.tmp matches 190.. run scoreboard players set #st sk.tmp 2
execute if score #v sk.tmp matches 240.. run scoreboard players set #st sk.tmp 3
scoreboard players operation #old sk.tmp = @s sk.ts.st02
scoreboard players set #pb sk.tmp 0
execute if score #v sk.tmp > @s sk.t.st02 run scoreboard players set #pb sk.tmp 1
execute if score #pb sk.tmp matches 1 run scoreboard players operation @s sk.t.st02 = #v sk.tmp
execute if score #st sk.tmp > #old sk.tmp run scoreboard players operation @s sk.ts.st02 = #st sk.tmp
function sakura:util/star_reward
advancement grant @s only sakura:first_trap
execute if score #st sk.tmp matches 0 run title @s actionbar [{text:"测速点「樱途环线测速 2」 ",color:"aqua"},{score:{name:"#v",objective:"sk.tmp"},color:"white",bold:true},{text:" km/h  ",color:"white"},{text:"",color:"gold"},{text:"☆☆☆",color:"dark_gray"},{text:"  最佳 ",color:"gray"},{score:{name:"@s",objective:"sk.t.st02"},color:"gray"}]
execute if score #st sk.tmp matches 1 run title @s actionbar [{text:"测速点「樱途环线测速 2」 ",color:"aqua"},{score:{name:"#v",objective:"sk.tmp"},color:"white",bold:true},{text:" km/h  ",color:"white"},{text:"★",color:"gold"},{text:"☆☆",color:"dark_gray"},{text:"  最佳 ",color:"gray"},{score:{name:"@s",objective:"sk.t.st02"},color:"gray"}]
execute if score #st sk.tmp matches 2 run title @s actionbar [{text:"测速点「樱途环线测速 2」 ",color:"aqua"},{score:{name:"#v",objective:"sk.tmp"},color:"white",bold:true},{text:" km/h  ",color:"white"},{text:"★★",color:"gold"},{text:"☆",color:"dark_gray"},{text:"  最佳 ",color:"gray"},{score:{name:"@s",objective:"sk.t.st02"},color:"gray"}]
execute if score #st sk.tmp matches 3 run title @s actionbar [{text:"测速点「樱途环线测速 2」 ",color:"aqua"},{score:{name:"#v",objective:"sk.tmp"},color:"white",bold:true},{text:" km/h  ",color:"white"},{text:"★★★",color:"gold"},{text:"  最佳 ",color:"gray"},{score:{name:"@s",objective:"sk.t.st02"},color:"gray"}]
execute if score #amt sk.tmp matches 1.. run tellraw @s [{text:"★ ",color:"gold"},{text:"测速点「樱途环线测速 2」达成 ",color:"white"},{score:{name:"#st",objective:"sk.tmp"},color:"gold"},{text:" 星  +",color:"green"},{score:{name:"#amt",objective:"sk.tmp"},color:"green"},{text:" 积分",color:"green"}]
execute if score #pb sk.tmp matches 1 run playsound minecraft:entity.experience_orb.pickup master @s ~ ~ ~ 0.8 1.4
