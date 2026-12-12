# 按 storage skt:d phases 依次移动测试玩家所乘的车：每段 {vx,vy,vz,n}
execute unless data storage skt:d phases[0] run return 0
data modify storage skt:d cur set from storage skt:d phases[0]
data remove storage skt:d phases[0]
execute store result score #n skt run data get storage skt:d cur.n
schedule function skt:step 1t
