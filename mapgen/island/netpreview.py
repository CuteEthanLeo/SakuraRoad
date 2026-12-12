"""道路网预览：在全岛预览图上叠加道路（地面黑、桥红、隧道蓝），并打印各路统计。"""
from __future__ import annotations

import json
import pickle
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw

from .network import build_network, summary

if __name__ == "__main__":
    t = time.time()
    net = build_network()
    print("network", round(time.time() - t, 1), "s")
    for row in summary(net):
        print(json.dumps(row, ensure_ascii=False))
    for r in net.report:
        print(r)
    base = Image.open(sys.argv[1]).convert("RGB")
    step = 10240 / base.size[0]
    d = ImageDraw.Draw(base)
    col = {0: (20, 20, 20), 1: (230, 40, 40), 2: (40, 80, 255)}
    for r in net.roads:
        P = (r.xz + 5120) / step
        for i in range(0, r.n - 4, 4):
            d.line([tuple(P[i]), tuple(P[i + 4])], fill=col[int(r.kind[i])], width=2 if r.cls.W >= 7 else 1)
    base.save(sys.argv[2])
    Path("out/map").mkdir(parents=True, exist_ok=True)
    pickle.dump(net, open("out/map/network.pkl", "wb"))
