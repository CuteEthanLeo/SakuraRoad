#!/usr/bin/env python3
"""离线预览 Kuruma 车包的 OBJ（带贴图、z 缓冲、平面光照），不用开游戏先看外形。

  .venv/Scripts/python tools/render_obj.py <模型.obj> <贴图.png> <输出.png> [--wheel 轮.obj 轮贴图.png --wheelbase 2.28 --track 1.56 --radius 0.336]

坐标按 Kuruma 约定：+Z 车头、+Y 上、+X 车左。玻璃按 35% 不透明度画在最上层。
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image


def load_obj(path: Path):
    V, T, faces = [], [], []
    obj = mat = ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("v "):
            V.append([float(t) for t in line.split()[1:4]])
        elif line.startswith("vt "):
            T.append([float(t) for t in line.split()[1:3]])
        elif line.startswith("o "):
            obj = line[2:].strip()
        elif line.startswith("usemtl "):
            mat = line[7:].strip()
        elif line.startswith("f "):
            idx = [tuple(int(x) - 1 for x in t.split("/")[:2]) for t in line.split()[1:]]
            for k in range(1, len(idx) - 1):
                faces.append((obj, mat, idx[0], idx[k], idx[k + 1]))
    return np.array(V), np.array(T), faces


def transform_wheel(V, pos, radius, left: bool, width_scale=0.75):
    s = radius / 0.45
    W = V.copy() * s
    W[:, 0] *= width_scale
    if not left:
        W[:, 0] *= -1  # 右轮：镜像（外侧朝 −X）
    return W + np.array(pos)


def render(meshes, out: Path, yaw: float, pitch: float, size=(960, 640), dist=7.5, fov=32.0):
    w, h = size
    zbuf = np.full((h, w), np.inf)
    img = np.zeros((h, w, 3)) + np.array([196, 214, 232])
    glass_layer = []
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    Rm = np.array([[cy, 0, -sy], [0, 1, 0], [sy, 0, cy]])
    Pm = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    M = Pm @ Rm
    f = 0.5 * h / math.tan(math.radians(fov) / 2)
    light = np.array([0.4, 0.8, 0.45])
    light /= np.linalg.norm(light)
    center = np.array([0, 1.0, 0])
    # 地面阴影板
    for V, T, faces, tex in meshes:
        P = (V - center) @ M.T
        P[:, 2] += dist
        sx = w / 2 - f * P[:, 0] / P[:, 2]  # 右手系：相机看 +Z 时它的右边是 -X
        sy_ = h / 2 - f * P[:, 1] / P[:, 2]
        tw, th = tex.shape[1], tex.shape[0]
        for obj, mat, a, b, c in faces:
            ia, ib, ic = a[0], b[0], c[0]
            n = np.cross(V[ib] - V[ia], V[ic] - V[ia])
            nn = np.linalg.norm(n)
            if nn < 1e-12:
                continue
            n /= nn
            nv = n @ M.T
            if nv[2] > 0 and mat != "glass":  # 背面剔除（相机看向 +Z）
                continue
            xs = np.array([sx[ia], sx[ib], sx[ic]])
            ys = np.array([sy_[ia], sy_[ib], sy_[ic]])
            zs = np.array([P[ia, 2], P[ib, 2], P[ic, 2]])
            x0, x1 = int(max(min(xs.min(), w - 1), 0)), int(min(max(xs.max(), 0), w - 1))
            y0, y1 = int(max(min(ys.min(), h - 1), 0)), int(min(max(ys.max(), 0), h - 1))
            if x1 < x0 or y1 < y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            d = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if abs(d) < 1e-9:
                continue
            l0 = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / d
            l1 = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / d
            l2 = 1 - l0 - l1
            inside = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
            if not inside.any():
                continue
            z = l0 * zs[0] + l1 * zs[1] + l2 * zs[2]
            uv = l0[..., None] * T[a[1]] + l1[..., None] * T[b[1]] + l2[..., None] * T[c[1]]
            px = np.clip((uv[..., 0] * tw).astype(int), 0, tw - 1)
            py = np.clip(((1 - uv[..., 1]) * th).astype(int), 0, th - 1)
            col = tex[py, px, :3].astype(float)
            if obj.startswith("light_"):
                col = np.broadcast_to(np.array({"light_head": [255, 250, 225], "light_tail": [210, 30, 40],
                                                 "light_reverse": [235, 235, 235]}[obj], float), col.shape)
            lum = 0.45 + 0.55 * max(0.0, float(n @ light))
            col = col * lum
            sub = zbuf[y0:y1 + 1, x0:x1 + 1]
            if mat == "glass":
                glass_layer.append((y0, x0, inside & (z < sub), col, z))
                continue
            m = inside & (z < sub)
            sub[m] = z[m]
            img[y0:y1 + 1, x0:x1 + 1][m] = col[m]
    for y0, x0, m, col, z in glass_layer:
        sub = zbuf[y0:y0 + m.shape[0], x0:x0 + m.shape[1]]
        mm = m & (z < sub + 1e-6)
        region = img[y0:y0 + m.shape[0], x0:x0 + m.shape[1]]
        region[mm] = region[mm] * 0.65 + col[mm] * 0.35 + 18
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("obj")
    ap.add_argument("tex")
    ap.add_argument("out")
    ap.add_argument("--wheel", nargs=2)
    ap.add_argument("--wheelbase", type=float, default=2.28)
    ap.add_argument("--track", type=float, default=1.56)
    ap.add_argument("--radius", type=float, default=0.336)
    a = ap.parse_args()
    V, T, F = load_obj(Path(a.obj))
    tex = np.array(Image.open(a.tex).convert("RGB"))
    meshes = [(V, T, F, tex)]
    if a.wheel:
        WV, WT, WF = load_obj(Path(a.wheel[0]))
        wtex = np.array(Image.open(a.wheel[1]).convert("RGB"))
        tire = None
        for zc in (a.wheelbase / 2, -a.wheelbase / 2):
            for left in (True, False):
                x = (a.track / 2) * (1 if left else -1)
                meshes.append((transform_wheel(WV, (x, a.radius, zc), a.radius, left), WT, WF, wtex))
                # 轮胎：简单的黑色圆环柱
                seg = 28
                ring = []
                for k in range(seg):
                    t = 2 * math.pi * k / seg
                    ring.append((math.cos(t), math.sin(t)))
                tv, tf = [], []
                for side in (-1, 1):
                    for rr in (a.radius * 0.70, a.radius):
                        for cx_, sy_ in ring:
                            tv.append([x + side * 0.09, a.radius + rr * cx_, zc + rr * sy_])
                tv = np.array(tv)
                def idx(side, outer, k):
                    return ((0 if side < 0 else 2) + (1 if outer else 0)) * seg + k % seg
                for k in range(seg):
                    tf.append(("tire", "body", (idx(-1, 1, k), 0), (idx(-1, 1, k + 1), 0), (idx(1, 1, k + 1), 0)))
                    tf.append(("tire", "body", (idx(-1, 1, k), 0), (idx(1, 1, k + 1), 0), (idx(1, 1, k), 0)))
                    for side in (-1, 1):
                        a0, a1, b0, b1 = idx(side, 0, k), idx(side, 0, k + 1), idx(side, 1, k), idx(side, 1, k + 1)
                        if side > 0:
                            tf += [("tire", "body", (a0, 0), (b0, 0), (b1, 0)), ("tire", "body", (a0, 0), (b1, 0), (a1, 0))]
                        else:
                            tf += [("tire", "body", (a0, 0), (b1, 0), (b0, 0)), ("tire", "body", (a0, 0), (a1, 0), (b1, 0))]
                if left:
                    tf2 = tf
                else:
                    tf2 = [(o, m_, a_, c_, b_) for o, m_, a_, b_, c_ in tf]
                meshes.append((tv, np.array([[0.0, 0.0]]), tf2, np.full((2, 2, 3), 30)))
    out = Path(a.out)
    views = {"front34": (math.radians(215), math.radians(-12)), "rear34": (math.radians(35), math.radians(-14)),
             "side": (math.radians(270), math.radians(-4)), "front": (math.radians(180), math.radians(-6))}
    for name, (yaw, pitch) in views.items():
        render(meshes, out.with_name(out.stem + f"-{name}.png"), yaw, pitch)
    print("ok", list(views))


if __name__ == "__main__":
    main()
