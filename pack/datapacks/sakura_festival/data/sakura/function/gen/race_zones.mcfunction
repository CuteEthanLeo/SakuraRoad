scoreboard players set @s sk.rzone 0
execute if entity @s[x=1774,y=71,z=-371,dx=10,dy=5,dz=10] run function sakura:race/zone {i:1,g0:0,name:"樱途大环线",info:"公路赛 · 22.6 km"}
execute if entity @s[x=1294,y=64,z=210,dx=10,dy=5,dz=10] run function sakura:race/zone {i:2,g0:1,name:"樱途赛道 GP",info:"环形赛 · 3 圈 · 12.8 km"}
execute if entity @s[x=995,y=64,z=255,dx=10,dy=5,dz=10] run function sakura:race/zone {i:3,g0:0,name:"樱途直线加速",info:"直线加速 · 0.7 km"}
execute if entity @s[x=1890,y=62,z=-2114,dx=10,dy=5,dz=10] run function sakura:race/zone {i:4,g0:0,name:"新宿环状",info:"街道赛 · 8.5 km"}
execute if entity @s[x=1505,y=66,z=-547,dx=10,dy=5,dz=10] run function sakura:race/zone {i:5,g0:0,name:"首都高夜行",info:"街道赛 · 19.3 km"}
execute if entity @s[x=-431,y=116,z=2489,dx=10,dy=5,dz=10] run function sakura:race/zone {i:6,g0:0,name:"箱根收费道爬坡",info:"山道赛 · 1.3 km"}
execute if entity @s[x=-425,y=178,z=1285,dx=10,dy=5,dz=10] run function sakura:race/zone {i:7,g0:0,name:"芦之湖山脊线",info:"山道赛 · 3.2 km"}
execute if entity @s[x=-2207,y=99,z=-1603,dx=10,dy=5,dz=10] run function sakura:race/zone {i:8,g0:0,name:"富士斯巴鲁登山赛",info:"山道赛 · 1.1 km"}
execute if entity @s[x=-2105,y=128,z=-405,dx=10,dy=5,dz=10] run function sakura:race/zone {i:9,g0:0,name:"富士御中道拉力",info:"拉力赛 · 2.4 km"}
execute if entity @s[x=-255,y=64,z=-3155,dx=10,dy=5,dz=10] run function sakura:race/zone {i:10,g0:0,name:"稻田拉力",info:"拉力赛 · 5.0 km"}
execute if entity @s[x=2295,y=87,z=-2855,dx=10,dy=5,dz=10] run function sakura:race/zone {i:11,g0:0,name:"东北林道越野",info:"越野赛 · 1.7 km"}
execute if entity @s[x=-3355,y=89,z=-1305,dx=10,dy=5,dz=10] run function sakura:race/zone {i:12,g0:0,name:"富士五湖巡游",info:"公路赛 · 4.1 km"}
execute if entity @s[x=-1392,y=66,z=-2600,dx=10,dy=5,dz=10] run function sakura:race/zone {i:13,g0:0,name:"关东平原大道",info:"公路赛 · 4.2 km"}
execute if entity @s[x=314,y=63,z=-2806,dx=10,dy=5,dz=10] run function sakura:race/zone {i:14,g0:0,name:"北部乡道",info:"公路赛 · 2.8 km"}
execute if entity @s[x=2569,y=70,z=2449,dx=10,dy=5,dz=10] run function sakura:race/zone {i:15,g0:0,name:"湘南海岸冲刺",info:"街道赛 · 3.3 km"}
execute if entity @s[x=3232,y=68,z=2297,dx=10,dy=5,dz=10] run function sakura:race/zone {i:16,g0:0,name:"三浦岬山路",info:"山道赛 · 1.2 km"}
execute if entity @s[x=515,y=64,z=880,dx=10,dy=5,dz=10] run function sakura:race/zone {i:17,g0:0,name:"中心—海岸冲刺",info:"公路赛 · 2.9 km"}
execute if entity @s[x=-2445,y=131,z=-85,dx=10,dy=5,dz=10] run function sakura:race/zone {i:18,g0:0,name:"富士箱根峠",info:"山道赛 · 2.1 km"}
execute if score @s sk.rzone matches 0 run scoreboard players set @s sk.still 0
execute if score @s sk.rzone matches 0 if score @s sk.rst matches 1 run scoreboard players set @s sk.rst 0
