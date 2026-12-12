# 道路规则（阶段 0 试驾后由用户拍板，2026-12-11）

全图道路生成一律按这里来；改规则要先改这份文档。

| 项 | 决定 | 实现 |
|---|---|---|
| 最大坡度 | **10%**（山路上限）；高速公路和城市快速路按更缓的 6% 设计 | `mapgen/road.py`：`MAX_GRADE = 0.10`、`MAX_GRADE_HIGHWAY = 0.06` |
| 坡面做法 | **半砖过渡**（路面高度按 0.5 格量化：整块 + 下半砖），不用纯整块台阶 | `RoadStyle.slabs = True`，`quantize()` |
| 路面颜色 | **黑**：磨制黑石 `polished_blackstone` / `polished_blackstone_slab` | `RoadStyle` 默认值 |
| 护栏 | **A：闪长岩墙** `diorite_wall`（写出时带好连接状态，不依赖方块更新） | `GUARDRAIL = "diorite_wall"` |
| 路灯 | **暖光**：安山岩墙灯杆 + 平滑石半砖灯臂 + 吊灯笼 `lantern[hanging=true]` | `STREET_LIGHT = "lantern"` |
| 标线 | 日本左行：白色虚线中线；山路用黄色实线（禁止超车）；路缘白色实线 | `RoadStyle.center` |
| 路肩 | 每侧 1 格磨制安山岩 | `RoadStyle.shoulder` |
| 填挖方 | 两侧 1:1 放坡；填方 > 12 格改桥，挖方 > 20 格改隧道（阶段 3 实现） | `straight_road_x` → 阶段 3 改成沿折线 |
| 隧道 | 宽 11、拱高 7，平滑石衬砌，两侧每 10 格一盏赭黄蛙明灯 | 阶段 0 测试图已验证 |
