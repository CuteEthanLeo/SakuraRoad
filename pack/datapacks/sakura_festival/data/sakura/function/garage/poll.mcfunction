# 车库交互实体：被右键 / 左键时给那位玩家开车库
execute if data entity @s interaction on target run function sakura:ui/garage
execute if data entity @s attack on attacker run function sakura:ui/garage
data remove entity @s interaction
data remove entity @s attack
