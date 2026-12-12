advancement grant @s only sakura:daruma_all
scoreboard players set #amt sk.tmp 20000
function sakura:util/award
tellraw @s [{text:"✿ 全部达摩收集完成！",color:"gold",bold:true},{text:"  +20,000 积分",color:"green"}]
playsound minecraft:ui.toast.challenge_complete master @s ~ ~ ~ 1 1
