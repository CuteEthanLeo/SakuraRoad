execute unless score @s sk.rst matches 1.. run return 0
scoreboard players set @s sk.rst 0
scoreboard players set @s sk.rid 0
scoreboard players set @s sk.still -1
title @s times 5 40 10
title @s subtitle {text:"随时可以回到起点重新挑战",color:"gray"}
title @s title {text:"赛事已结束",color:"red"}
