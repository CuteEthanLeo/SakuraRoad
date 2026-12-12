# 飞跃 ds03 火山砂飞跃  星级 [25, 40, 55] m
scoreboard players set @s sk.jst 0
scoreboard players operation @s sk.ddx = @s sk.x
scoreboard players operation @s sk.ddx -= @s sk.jx
scoreboard players operation @s sk.ddz = @s sk.z
scoreboard players operation @s sk.ddz -= @s sk.jz
execute store result score #v sk.tmp run compute entity @s float sakura:dist_dm 1
execute if score #v sk.tmp matches ..50 run return 0
scoreboard players set #st sk.tmp 0
execute if score #v sk.tmp matches 250.. run scoreboard players set #st sk.tmp 1
execute if score #v sk.tmp matches 400.. run scoreboard players set #st sk.tmp 2
execute if score #v sk.tmp matches 550.. run scoreboard players set #st sk.tmp 3
scoreboard players operation #old sk.tmp = @s sk.js.ds03
scoreboard players set #pb sk.tmp 0
execute if score #v sk.tmp > @s sk.j.ds03 run scoreboard players set #pb sk.tmp 1
execute if score #pb sk.tmp matches 1 run scoreboard players operation @s sk.j.ds03 = #v sk.tmp
execute if score #st sk.tmp > #old sk.tmp run scoreboard players operation @s sk.js.ds03 = #st sk.tmp
function sakura:util/star_reward
scoreboard players operation #m sk.tmp = #v sk.tmp
scoreboard players operation #m sk.tmp /= #10 sk.const
scoreboard players operation #d sk.tmp = #v sk.tmp
scoreboard players operation #d sk.tmp %= #10 sk.const
scoreboard players operation #bm sk.tmp = @s sk.j.ds03
scoreboard players operation #bm sk.tmp /= #10 sk.const
scoreboard players operation #bd sk.tmp = @s sk.j.ds03
scoreboard players operation #bd sk.tmp %= #10 sk.const
advancement grant @s only sakura:first_jump
execute if score #st sk.tmp matches 0 run title @s actionbar [{text:"危险标志「火山砂飞跃」 ",color:"aqua"},{text:"飞跃 ",color:"white"},{score:{name:"#m",objective:"sk.tmp"},color:"white",bold:true},{text:".",color:"white",bold:true},{score:{name:"#d",objective:"sk.tmp"},color:"white",bold:true},{text:" m  ",color:"white"},{text:"",color:"gold"},{text:"☆☆☆",color:"dark_gray"},{text:"  最佳 ",color:"gray"},{score:{name:"#bm",objective:"sk.tmp"},color:"gray"},{text:".",color:"gray"},{score:{name:"#bd",objective:"sk.tmp"},color:"gray"},{text:" m",color:"gray"}]
execute if score #st sk.tmp matches 1 run title @s actionbar [{text:"危险标志「火山砂飞跃」 ",color:"aqua"},{text:"飞跃 ",color:"white"},{score:{name:"#m",objective:"sk.tmp"},color:"white",bold:true},{text:".",color:"white",bold:true},{score:{name:"#d",objective:"sk.tmp"},color:"white",bold:true},{text:" m  ",color:"white"},{text:"★",color:"gold"},{text:"☆☆",color:"dark_gray"},{text:"  最佳 ",color:"gray"},{score:{name:"#bm",objective:"sk.tmp"},color:"gray"},{text:".",color:"gray"},{score:{name:"#bd",objective:"sk.tmp"},color:"gray"},{text:" m",color:"gray"}]
execute if score #st sk.tmp matches 2 run title @s actionbar [{text:"危险标志「火山砂飞跃」 ",color:"aqua"},{text:"飞跃 ",color:"white"},{score:{name:"#m",objective:"sk.tmp"},color:"white",bold:true},{text:".",color:"white",bold:true},{score:{name:"#d",objective:"sk.tmp"},color:"white",bold:true},{text:" m  ",color:"white"},{text:"★★",color:"gold"},{text:"☆",color:"dark_gray"},{text:"  最佳 ",color:"gray"},{score:{name:"#bm",objective:"sk.tmp"},color:"gray"},{text:".",color:"gray"},{score:{name:"#bd",objective:"sk.tmp"},color:"gray"},{text:" m",color:"gray"}]
execute if score #st sk.tmp matches 3 run title @s actionbar [{text:"危险标志「火山砂飞跃」 ",color:"aqua"},{text:"飞跃 ",color:"white"},{score:{name:"#m",objective:"sk.tmp"},color:"white",bold:true},{text:".",color:"white",bold:true},{score:{name:"#d",objective:"sk.tmp"},color:"white",bold:true},{text:" m  ",color:"white"},{text:"★★★",color:"gold"},{text:"  最佳 ",color:"gray"},{score:{name:"#bm",objective:"sk.tmp"},color:"gray"},{text:".",color:"gray"},{score:{name:"#bd",objective:"sk.tmp"},color:"gray"},{text:" m",color:"gray"}]
execute if score #amt sk.tmp matches 1.. run tellraw @s [{text:"★ ",color:"gold"},{text:"危险标志「火山砂飞跃」达成 ",color:"white"},{score:{name:"#st",objective:"sk.tmp"},color:"gold"},{text:" 星  +",color:"green"},{score:{name:"#amt",objective:"sk.tmp"},color:"green"},{text:" 积分",color:"green"}]
execute if score #pb sk.tmp matches 1 run playsound minecraft:entity.experience_orb.pickup master @s ~ ~ ~ 0.8 1.4
