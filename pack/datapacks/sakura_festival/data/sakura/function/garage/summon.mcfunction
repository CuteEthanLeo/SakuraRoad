$summon kurumamod:car $(x) $(y) $(z) {CarId:"$(id)",Rotation:[$(yaw)f,0f],Tags:["sk.car","sk.new"]}
scoreboard players operation @e[type=kurumamod:car,tag=sk.new] sk.own = @s sk.pid
ride @s dismount
ride @s mount @e[type=kurumamod:car,tag=sk.new,limit=1]
tag @e[type=kurumamod:car,tag=sk.new] remove sk.new
scoreboard players set @s sk.wasin 0
playsound minecraft:block.note_block.pling master @s ~ ~ ~ 0.8 1.5
advancement grant @s only sakura:first_car
