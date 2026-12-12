"""极简网格工具：顶点 + UV + 带对象名/材质名的面，写成 Wavefront OBJ（Kuruma 2.2.0 能读）。

坐标约定（与 Kuruma 车包一致，见 Car guide 第 2、5 章；已用官方车包的 OBJ 核对）：
  OBJ 里 +Z = 车头，+Y = 上，+X = 车的左侧（车的右侧是 −X）。原点在地面、前后轴中点、中心线上。
UV 用「区域」分配：每个面要么塌缩到图集某个色块的中心（solid），要么按两个坐标轴平面投影到图集某个矩形（planar）。
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field


@dataclass
class Region:
    """贴图集里的一个矩形（像素，左上原点）。"""
    x0: int
    y0: int
    x1: int
    y1: int

    def uv(self, fu: float, fv: float, size: int) -> tuple[float, float]:
        """区域内的相对位置 (fu 向右, fv 向下) → OBJ 的 UV（v 向上）。"""
        px = self.x0 + 0.5 + fu * (self.x1 - self.x0 - 1)
        py = self.y0 + 0.5 + fv * (self.y1 - self.y0 - 1)
        return px / size, 1.0 - py / size


@dataclass
class Mesh:
    atlas: dict[str, Region]
    atlas_size: int
    verts: list[tuple[float, float, float]] = field(default_factory=list)
    uvs: list[tuple[float, float]] = field(default_factory=list)
    # (对象名, 材质名, [(v, vt), ...])
    faces: list[tuple[str, str, list[tuple[int, int]]]] = field(default_factory=list)
    _uv_index: dict = field(default_factory=dict)

    # ---- 基础 ----
    def v(self, p) -> int:
        self.verts.append((float(p[0]), float(p[1]), float(p[2])))
        return len(self.verts) - 1

    def vt(self, uv) -> int:
        key = (round(uv[0], 6), round(uv[1], 6))
        if key not in self._uv_index:
            self.uvs.append(key)
            self._uv_index[key] = len(self.uvs) - 1
        return self._uv_index[key]

    def face(self, pts, obj: str, paint: str, planar: tuple | None = None, mat: str = "body") -> None:
        """pts：按逆时针（从外面看）给出的 3–4 个点。

        paint：图集区域名。planar=None 时 UV 塌缩到区域中心；
        planar=(轴u, 轴v, umin, umax, vmin, vmax, 翻转u?) 时按坐标平面投影（轴 0=x 1=y 2=z；v 轴向上为正）。
        """
        if len(pts) < 3:
            return
        # 退化面（面积 ~0）不写
        a = _area(pts)
        if a < 1e-9:
            return
        reg = self.atlas[paint]
        idx = []
        for p in pts:
            if planar is None:
                uv = reg.uv(0.5, 0.5, self.atlas_size)
            else:
                au, av, umin, umax, vmin, vmax, flip = planar
                fu = (p[au] - umin) / (umax - umin)
                fv = 1.0 - (p[av] - vmin) / (vmax - vmin)
                if flip:
                    fu = 1.0 - fu
                uv = reg.uv(min(max(fu, 0), 1), min(max(fv, 0), 1), self.atlas_size)
            idx.append((self.v(p), self.vt(uv)))
        self.faces.append((obj, mat, idx))

    # ---- 组合体 ----
    def box(self, x0, x1, y0, y1, z0, z1, obj: str, paints: dict | str, planars: dict | None = None,
            skip: tuple = ()) -> None:
        """轴对齐长方体。paints 可以是单一区域名，或按面给：{'+x','-x','+y','-y','+z','-z'}。"""
        P = lambda k: paints if isinstance(paints, str) else paints.get(k, paints.get("*"))  # noqa: E731
        Q = lambda k: (planars or {}).get(k)  # noqa: E731
        c = {
            "+x": [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
            "-x": [(x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (x0, y0, z0)],
            "+y": [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)],
            "-y": [(x0, y0, z1), (x0, y0, z0), (x1, y0, z0), (x1, y0, z1)],
            "+z": [(x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (x0, y0, z1)],
            "-z": [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)],
        }
        for k, pts in c.items():
            if k in skip:
                continue
            self.face(pts, obj, P(k), Q(k))

    def tube(self, a, b, r: float, obj: str, paint: str, seg: int = 8, caps: bool = True) -> None:
        """两点之间的圆管（近似圆柱）。"""
        ax = [b[i] - a[i] for i in range(3)]
        L = math.sqrt(sum(t * t for t in ax))
        d = [t / L for t in ax]
        ref = (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0)
        u = _norm(_cross(d, ref))
        w = _cross(d, u)
        ring = lambda c: [tuple(c[i] + r * (math.cos(t) * u[i] + math.sin(t) * w[i]) for i in range(3))  # noqa: E731
                          for t in [2 * math.pi * k / seg for k in range(seg)]]
        ra, rb = ring(a), ring(b)
        for k in range(seg):
            k2 = (k + 1) % seg
            self.face([ra[k], ra[k2], rb[k2], rb[k]], obj, paint)
        if caps:
            self.face(list(reversed(ra)), obj, paint) if seg <= 4 else self.fan(list(reversed(ra)), obj, paint)
            self.face(rb, obj, paint) if seg <= 4 else self.fan(rb, obj, paint)

    def fan(self, ring, obj: str, paint: str, planar=None, center=None) -> None:
        c = center or tuple(sum(p[i] for p in ring) / len(ring) for i in range(3))
        for k in range(len(ring)):
            self.face([c, ring[k], ring[(k + 1) % len(ring)]], obj, paint, planar)

    def disc(self, center, normal, r: float, obj: str, paint: str, seg: int = 16, planar=None) -> list:
        n = _norm(normal)
        ref = (0, 1, 0) if abs(n[1]) < 0.9 else (1, 0, 0)
        u = _norm(_cross(ref, n))
        w = _cross(n, u)
        ring = [tuple(center[i] + r * (math.cos(t) * u[i] + math.sin(t) * w[i]) for i in range(3))
                for t in [2 * math.pi * k / seg for k in range(seg)]]
        self.fan(ring, obj, paint, planar, center=tuple(center))
        return ring

    def torus(self, center, axis, R: float, r: float, obj: str, paint: str, seg: int = 20, tseg: int = 6) -> None:
        n = _norm(axis)
        ref = (0, 1, 0) if abs(n[1]) < 0.9 else (1, 0, 0)
        u = _norm(_cross(ref, n))
        w = _cross(n, u)
        grid = []
        for i in range(seg):
            t = 2 * math.pi * i / seg
            radial = [math.cos(t) * u[k] + math.sin(t) * w[k] for k in range(3)]
            ring = []
            for j in range(tseg):
                s = 2 * math.pi * j / tseg
                ring.append(tuple(center[k] + (R + r * math.cos(s)) * radial[k] + r * math.sin(s) * n[k] for k in range(3)))
            grid.append(ring)
        for i in range(seg):
            for j in range(tseg):
                a, b = grid[i][j], grid[(i + 1) % seg][j]
                c, d = grid[(i + 1) % seg][(j + 1) % tseg], grid[i][(j + 1) % tseg]
                self.face([a, b, c, d], obj, paint)

    def mirror_x(self, obj_map: dict[str, str] | None = None) -> None:
        """把当前所有面沿 X 镜像复制一份（左右对称件用）。obj_map 可改镜像后的对象名。"""
        faces = list(self.faces)
        for obj, mat, idx in faces:
            new = []
            for vi, ti in reversed(idx):  # 镜像后绕序要反过来
                x, y, z = self.verts[vi]
                new.append((self.v((-x, y, z)), ti))
            self.faces.append(((obj_map or {}).get(obj, obj), mat, new))

    # ---- 写出 ----
    def write_obj(self, path, mtl_name: str, materials: dict[str, float]) -> dict:
        lines = [f"# 樱途 SAKURA ROAD 车包，由 carpacks/sakura_cars/build.py 生成", f"mtllib {mtl_name}"]
        lines += [f"v {x:.5f} {y:.5f} {z:.5f}" for x, y, z in self.verts]
        lines += [f"vt {u:.6f} {v:.6f}" for u, v in self.uvs]
        by_obj: dict[str, list] = {}
        for obj, mat, idx in self.faces:
            by_obj.setdefault(obj, []).append((mat, idx))
        n_faces = 0
        for obj in by_obj:
            lines.append(f"o {obj}")
            cur = None
            for mat, idx in by_obj[obj]:
                if mat != cur:
                    lines.append(f"usemtl {mat}")
                    cur = mat
                lines.append("f " + " ".join(f"{vi + 1}/{ti + 1}" for vi, ti in idx))
                n_faces += 1
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        mtl = ["# 樱途 SAKURA ROAD"]
        for name, alpha in materials.items():
            mtl += [f"newmtl {name}", "Ka 1.0 1.0 1.0", "Kd 1.0 1.0 1.0", "Ks 0.0 0.0 0.0", f"d {alpha:.3f}", "illum 1", ""]
        path.with_name(mtl_name).write_text("\n".join(mtl), encoding="utf-8")
        return {"verts": len(self.verts), "faces": n_faces, "objects": sorted(by_obj)}


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _norm(a):
    L = math.sqrt(sum(t * t for t in a)) or 1.0
    return tuple(t / L for t in a)


def _area(pts) -> float:
    s = [0.0, 0.0, 0.0]
    for i in range(1, len(pts) - 1):
        a = [pts[i][k] - pts[0][k] for k in range(3)]
        b = [pts[i + 1][k] - pts[0][k] for k in range(3)]
        c = _cross(a, b)
        s = [s[k] + c[k] for k in range(3)]
    return 0.5 * math.sqrt(sum(t * t for t in s))
