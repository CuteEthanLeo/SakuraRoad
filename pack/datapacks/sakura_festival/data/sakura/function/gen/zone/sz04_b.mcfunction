execute unless score @s sk.zid matches 4 run return 0
scoreboard players set @s sk.zid 0
execute if score @s sk.zt matches ..0 run return 0
scoreboard players set #v sk.tmp 618
scoreboard players operation #v sk.tmp *= #72 sk.const
scoreboard players operation #v sk.tmp /= @s sk.zt
scoreboard players set #st sk.tmp 0
execute if score #v sk.tmp matches 70.. run scoreboard players set #st sk.tmp 1
execute if score #v sk.tmp matches 90.. run scoreboard players set #st sk.tmp 2
execute if score #v sk.tmp matches 110.. run scoreboard players set #st sk.tmp 3
scoreboard players operation #old sk.tmp = @s sk.zs.sz04
scoreboard players set #pb sk.tmp 0
execute if score #v sk.tmp > @s sk.z.sz04 run scoreboard players set #pb sk.tmp 1
execute if score #pb sk.tmp matches 1 run scoreboard players operation @s sk.z.sz04 = #v sk.tmp
execute if score #st sk.tmp > #old sk.tmp run scoreboard players operation @s sk.zs.sz04 = #st sk.tmp
function sakura:util/star_reward
advancement grant @s only sakura:first_zone
execute if score #st sk.tmp matches 0 run title @s actionbar [{text:"区间测速「箱根山脊区间」 ",color:"aqua"},{text:"平均 ",color:"white"},{score:{name:"#v",objective:"sk.tmp"},color:"white",bold:true},{text:" km/h  ",color:"white"},{text:"",color:"gold"},{text:"☆☆☆",color:"dark_gray"},{text:"  最佳 ",color:"gray"},{score:{name:"@s",objective:"sk.z.sz04"},color:"gray"}]
execute if score #st sk.tmp matches 1 run title @s actionbar [{text:"区间测速「箱根山脊区间」 ",color:"aqua"},{text:"平均 ",color:"white"},{score:{name:"#v",objective:"sk.tmp"},color:"white",bold:true},{text:" km/h  ",color:"white"},{text:"★",color:"gold"},{text:"☆☆",color:"dark_gray"},{text:"  最佳 ",color:"gray"},{score:{name:"@s",objective:"sk.z.sz04"},color:"gray"}]
execute if score #st sk.tmp matches 2 run title @s actionbar [{text:"区间测速「箱根山脊区间」 ",color:"aqua"},{text:"平均 ",color:"white"},{score:{name:"#v",objective:"sk.tmp"},color:"white",bold:true},{text:" km/h  ",color:"white"},{text:"★★",color:"gold"},{text:"☆",color:"dark_gray"},{text:"  最佳 ",color:"gray"},{score:{name:"@s",objective:"sk.z.sz04"},color:"gray"}]
execute if score #st sk.tmp matches 3 run title @s actionbar [{text:"区间测速「箱根山脊区间」 ",color:"aqua"},{text:"平均 ",color:"white"},{score:{name:"#v",objective:"sk.tmp"},color:"white",bold:true},{text:" km/h  ",color:"white"},{text:"★★★",color:"gold"},{text:"  最佳 ",color:"gray"},{score:{name:"@s",objective:"sk.z.sz04"},color:"gray"}]
execute if score #amt sk.tmp matches 1.. run tellraw @s [{text:"★ ",color:"gold"},{text:"区间测速「箱根山脊区间」达成 ",color:"white"},{score:{name:"#st",objective:"sk.tmp"},color:"gold"},{text:" 星  +",color:"green"},{score:{name:"#amt",objective:"sk.tmp"},color:"green"},{text:" 积分",color:"green"}]
execute if score #pb sk.tmp matches 1 run playsound minecraft:entity.experience_orb.pickup master @s ~ ~ ~ 0.8 1.4
