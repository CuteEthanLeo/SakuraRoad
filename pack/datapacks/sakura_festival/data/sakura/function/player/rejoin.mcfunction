# 重新进服：清掉跑到一半的状态（赛事 / 飞跃 / 区间），补上更新后新增的计分项
scoreboard players set @s sk.left 0
scoreboard players set @s sk.rst 0
scoreboard players set @s sk.rid 0
scoreboard players set @s sk.jst 0
scoreboard players set @s sk.zid 0
scoreboard players set @s sk.wasin 0
scoreboard players set @s sk.still 0
scoreboard players set @s sk.spawnw 0
function sakura:gen/init_scores
function sakura:gen/starter_cars
