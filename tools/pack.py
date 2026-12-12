#!/usr/bin/env python3
"""樱途整合包工具：锁版本、下载并校验、装测试实例、打 mrpack。只用标准库。

  python tools/pack.py lock                 解析 pack/pack.toml → pack/pack.lock.json（补全必需依赖、查不兼容）
  python tools/pack.py fetch                按锁文件下载到 .cache/files/ 并核对 sha512
  python tools/pack.py versions             把锁文件渲染成 versions.md 里的模组表
  python tools/pack.py instance <目录>      把客户端模组、车包、overrides 装进一个启动器实例的游戏目录
  python tools/pack.py mrpack [--world W]   打 dist/SakuraRoad-<版本>-lite|full.mrpack
  python tools/pack.py verify-mrpack <包> <目录>   像启动器一样从 mrpack 安装，验证包自洽

Modrinth API 文档：https://docs.modrinth.com/api/
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import time
import tomllib
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACK = ROOT / "pack"
LOCK = PACK / "pack.lock.json"
CACHE = ROOT / ".cache" / "files"
API = "https://api.modrinth.com/v2"
UA = "sakura-road-packtool/0.1 (modpack build script)"


def api(path: str, **query) -> object:
    url = API + path
    if query:
        url += "?" + urllib.parse.urlencode({k: json.dumps(v) if isinstance(v, (list, dict)) else v for k, v in query.items()})
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001 —— 网络抖动重试
            if attempt == 3:
                raise RuntimeError(f"请求失败 {url}: {e}") from e
            time.sleep(2 * (attempt + 1))


def load_pack() -> dict:
    return tomllib.loads((PACK / "pack.toml").read_text(encoding="utf-8"))


def pick_version(slug: str, mc: str, loaders: list[str], pin: str | None) -> dict:
    if pin:
        v = api(f"/version/{pin}")
        if mc not in v["game_versions"]:
            raise SystemExit(f"{slug}: 锁定的版本 {pin} 不支持 {mc}")
        return v
    vs = api(f"/project/{slug}/version", loaders=loaders, game_versions=[mc])
    if not vs:
        raise SystemExit(f"{slug}: 没有 {mc} / {loaders} 的版本")
    vs.sort(key=lambda v: v["date_published"], reverse=True)
    releases = [v for v in vs if v["version_type"] == "release"]
    return (releases or vs)[0]


def primary_file(v: dict) -> dict:
    files = [f for f in v["files"] if f["primary"]] or v["files"]
    return files[0]


def lock(args: argparse.Namespace) -> None:
    pack = load_pack()
    mc, loader = pack["pack"]["minecraft"], pack["pack"]["loader"]
    entries: dict[str, dict] = {}
    queue: list[tuple[str, str, str, str | None, bool, str | None]] = []
    for m in pack.get("mod", []):
        queue.append((m["slug"], "mod", m.get("side", "both"), m.get("pin"), m.get("trial", False), None))
    for s in pack.get("shader", []):
        queue.append((s["slug"], "shader", "client", s.get("pin"), False, None))

    incompatible: list[tuple[str, str]] = []
    while queue:
        slug, kind, side, pin, trial, required_by = queue.pop(0)
        project = api(f"/project/{slug}")
        pid = project["id"]
        if pid in entries:
            e = entries[pid]
            if required_by and required_by not in e["required_by"]:
                e["required_by"].append(required_by)
            # 依赖方的 side 并集：一个 both 的模组依赖它，它就要 both
            if e["side"] != side and "bake" not in (e["side"], side):
                e["side"] = "both"
            continue
        loaders = ["iris"] if kind == "shader" else [loader]
        v = pick_version(project["slug"], mc, loaders, pin)
        f = primary_file(v)
        entries[pid] = {
            "slug": project["slug"], "title": project["title"], "kind": kind, "side": side, "trial": trial,
            "project_id": pid, "version_id": v["id"], "version_number": v["version_number"],
            "version_type": v["version_type"], "date": v["date_published"][:10],
            "filename": f["filename"], "url": f["url"], "size": f["size"],
            "sha1": f["hashes"]["sha1"], "sha512": f["hashes"]["sha512"],
            "license": project["license"]["id"], "client_side": project["client_side"], "server_side": project["server_side"],
            "required_by": [required_by] if required_by else [],
        }
        print(f"  {project['slug']:32} {v['version_number']:36} {v['version_type']:7} {side}{'  ← ' + required_by if required_by else ''}")
        for d in v["dependencies"]:
            if d["dependency_type"] == "required" and d.get("project_id"):
                dep = api(f"/project/{d['project_id']}")
                if loader not in dep.get("loaders", []):
                    # 多加载器的 universal jar 会把别家加载器的依赖也标成 required（如 kotlin-lang-forge）
                    print(f"    跳过 {dep['slug']}（{project['slug']} 声明的依赖，但不支持 {loader}）")
                    continue
                # 依赖只按 MC 版本取最新，不跟依赖方声明的 version_id（那常常是旧版本）
                queue.append((dep["slug"], "mod", side, None, False, project["slug"]))
            elif d["dependency_type"] == "incompatible" and d.get("project_id"):
                incompatible.append((project["slug"], d["project_id"]))

    bad = [(a, entries[b]["slug"]) for a, b in incompatible if b in entries]
    if bad:
        raise SystemExit("不兼容：" + "; ".join(f"{a} ✗ {b}" for a, b in bad))
    out = {
        "pack": pack["pack"], "locked_at": time.strftime("%Y-%m-%d"),
        "files": sorted(entries.values(), key=lambda e: (e["kind"], e["side"], e["slug"])),
    }
    LOCK.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"写入 {LOCK.relative_to(ROOT)}：{len(entries)} 个文件")


def read_lock() -> dict:
    if not LOCK.is_file():
        raise SystemExit("先运行 lock")
    return json.loads(LOCK.read_text(encoding="utf-8"))


def fetch_one(e: dict) -> Path:
    path = CACHE / e["sha512"][:2] / e["filename"]
    if path.is_file() and hashlib.sha512(path.read_bytes()).hexdigest() == e["sha512"]:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(e["url"], headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=300) as r:
        data = r.read()
    got = hashlib.sha512(data).hexdigest()
    if got != e["sha512"]:
        raise SystemExit(f"{e['filename']} sha512 不符")
    path.write_bytes(data)
    return path


def fetch(args: argparse.Namespace) -> None:
    for e in read_lock()["files"]:
        p = fetch_one(e)
        print(f"  ok {p.name}")


def versions(args: argparse.Namespace) -> None:
    lk = read_lock()
    rows = ["| 类型 | 模组 | 版本 | 类型 | 装在 | Modrinth 版本 id | 文件 | sha1 | 许可证 | 被依赖 |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for e in lk["files"]:
        rows.append(f"| {e['kind']} | {e['title']}{'（试用）' if e['trial'] else ''} | {e['version_number']} | {e['version_type']} | "
                    f"{e['side']} | `{e['version_id']}` | {e['filename']} | `{e['sha1']}` | {e['license']} | {', '.join(e['required_by'])} |")
    print("\n".join(rows))


STAGE = ROOT / "dist" / "staging"
ZIP_TIME = (2026, 1, 1, 0, 0, 0)


def zip_dir(src: Path, dst: Path, prefix: str = "") -> None:
    """可复现的 zip：按路径排序、固定时间戳。"""
    import zipfile
    dst.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in sorted(p for p in src.rglob("*") if p.is_file()):
            info = zipfile.ZipInfo(prefix + str(f.relative_to(src)).replace("\\", "/"), ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, f.read_bytes())


def stage(world: str | None = None, world_name: str | None = None) -> Path:
    """把 overrides 准备到 dist/staging/overrides。

    客户端文件也放 overrides/ 而不是 client-overrides/：部分国内启动器不认 client-overrides；
    服务端包由本工具另外打，不靠 mrpack 的 server 端安装。
    """
    shutil.rmtree(STAGE, ignore_errors=True)
    both = client = STAGE / "overrides"
    both.mkdir(parents=True)
    if (PACK / "config").is_dir():
        shutil.copytree(PACK / "config", client / "config")
    shutil.copy2(PACK / "options.txt", client / "options.txt")
    for rp in sorted((PACK / "resourcepacks").iterdir()) if (PACK / "resourcepacks").is_dir() else []:
        zip_dir(rp, client / "resourcepacks" / f"{rp.name}.zip")
    for jar in sorted((ROOT / "dist" / "carpacks").glob("*.jar")):
        (both / "mods").mkdir(exist_ok=True)
        shutil.copy2(jar, both / "mods" / jar.name)
    if world:
        w = Path(world)
        shutil.copytree(w, client / "saves" / (world_name or w.name), ignore=shutil.ignore_patterns("session.lock"))
    return STAGE


def client_files(lk: dict) -> list[dict]:
    return [e for e in lk["files"] if e["side"] in ("client", "both")]


def install_tree(src: Path, game: Path) -> list[str]:
    out = []
    for f in sorted(p for p in src.rglob("*") if p.is_file()):
        rel = f.relative_to(src)
        dst = game / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(f, dst)
        out.append(str(rel).replace("\\", "/"))
    return out


def instance(args: argparse.Namespace) -> None:
    """装一个客户端实例的游戏目录（PCL 开了版本隔离时就是版本目录）。只删本工具上次装的文件。"""
    game = Path(args.dir)
    lk = read_lock()
    manifest = game / ".sakura-installed.json"
    old = json.loads(manifest.read_text(encoding="utf-8")) if manifest.is_file() else []
    for rel in old:
        if not rel.startswith("saves/"):
            (game / rel).unlink(missing_ok=True)
    installed = []
    for e in client_files(lk):
        if args.only and e["slug"] not in args.only.split(","):
            continue
        dst = game / ("shaderpacks" if e["kind"] == "shader" else "mods") / e["filename"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(fetch_one(e), dst)
        installed.append(str(dst.relative_to(game)).replace("\\", "/"))
    st = stage()
    keep_options = (game / "options.txt").is_file()
    installed += [r for r in install_tree(st / "overrides", game)]
    installed += [r for r in install_tree(st / "client-overrides", game) if not (r == "options.txt" and keep_options)]
    manifest.write_text(json.dumps(installed, ensure_ascii=False, indent=1), encoding="utf-8")
    merge_options(game)
    print(f"装好 {len(installed)} 个文件 → {game}")


def env_of(e: dict) -> dict:
    return {"client": "required", "server": "required" if e["side"] == "both" else "unsupported"}


def mrpack(args: argparse.Namespace) -> None:
    """打 Modrinth 格式整合包（PCL2 / HMCL / Prism / Modrinth App 都能导入）。模组只写下载地址和哈希，不转载。"""
    import zipfile
    lk = read_lock()
    p = lk["pack"]
    st = stage(args.world, args.world_name)
    index = {
        "formatVersion": 1, "game": "minecraft", "versionId": p["version"], "name": p["name"], "summary": p["summary"],
        "files": [{
            "path": ("shaderpacks/" if e["kind"] == "shader" else "mods/") + e["filename"],
            "hashes": {"sha1": e["sha1"], "sha512": e["sha512"]}, "env": env_of(e),
            "downloads": [e["url"]], "fileSize": e["size"],
        } for e in client_files(lk)],
        "dependencies": {"minecraft": p["minecraft"], "fabric-loader": p["loader_version"]},
    }
    tag = args.tag or ("full" if args.world else "lite")
    out = ROOT / "dist" / f"SakuraRoad-{p['version']}-{tag}.mrpack"
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        info = zipfile.ZipInfo("modrinth.index.json", ZIP_TIME)
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, json.dumps(index, ensure_ascii=False, indent=2))
        for sub in ("overrides", "client-overrides", "server-overrides"):
            d = st / sub
            if not d.is_dir():
                continue
            for f in sorted(x for x in d.rglob("*") if x.is_file()):
                info = zipfile.ZipInfo(f"{sub}/" + str(f.relative_to(d)).replace("\\", "/"), ZIP_TIME)
                # 区块文件本身已经 zlib 压缩过，再压只会慢：直接存
                info.compress_type = zipfile.ZIP_STORED if f.suffix in (".mca", ".mcc", ".jar", ".zip") else zipfile.ZIP_DEFLATED
                with f.open("rb") as src, z.open(info, "w", force_zip64=True) as dst:
                    shutil.copyfileobj(src, dst, 1 << 20)
    print(f"写入 {out.relative_to(ROOT)}：{len(index['files'])} 个下载文件，{out.stat().st_size / 1e6:.1f} MB")


def verify_mrpack(args: argparse.Namespace) -> None:
    """像启动器一样安装 mrpack：按 index 里的地址下载、核对 sha512、解出 overrides。用来证明包是自洽的。"""
    import zipfile
    game = Path(args.dir)
    for sub in ("mods", "shaderpacks", "config", "resourcepacks"):
        shutil.rmtree(game / sub, ignore_errors=True)
    (game / "options.txt").unlink(missing_ok=True)
    (game / ".sakura-installed.json").unlink(missing_ok=True)
    with zipfile.ZipFile(args.mrpack) as z:
        index = json.loads(z.read("modrinth.index.json"))
        n = 0
        for f in index["files"]:
            if f["env"]["client"] == "unsupported":
                continue
            fake = {"url": f["downloads"][0], "sha512": f["hashes"]["sha512"], "filename": Path(f["path"]).name}
            src = fetch_one(fake)  # 走缓存也按 sha512 校验；缓存没有就按 index 的地址下载
            dst = game / f["path"]
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            n += 1
        m = 0
        for name in z.namelist():
            for sub in ("overrides/", "client-overrides/"):
                if name.startswith(sub) and not name.endswith("/"):
                    dst = game / name[len(sub):]
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    dst.write_bytes(z.read(name))
                    m += 1
    print(f"按 mrpack 装好：{n} 个下载文件 + {m} 个 overrides 文件 → {game}")
    print("依赖：", index["dependencies"])


def merge_options(game: Path) -> None:
    """把 pack/options.txt 里的键合并进实例的 options.txt（只覆盖整合包管理的键，玩家其他设置不动）。"""
    ours = [l.split(":", 1) for l in (PACK / "options.txt").read_text(encoding="utf-8").splitlines() if ":" in l]
    path = game / "options.txt"
    lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    keys = {k for k, _ in ours}
    kept = [l for l in lines if l.split(":", 1)[0] not in keys]
    path.write_text("\n".join([f"{k}:{v}" for k, v in ours] + kept) + "\n", encoding="utf-8")


def options(args: argparse.Namespace) -> None:
    merge_options(Path(args.dir))
    print("options.txt 已合并")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("lock").set_defaults(fn=lock)
    sub.add_parser("fetch").set_defaults(fn=fetch)
    sub.add_parser("versions").set_defaults(fn=versions)
    p = sub.add_parser("instance")
    p.add_argument("dir")
    p.add_argument("--only", help="只装这些 slug（逗号分隔），阶段测试用")
    p.set_defaults(fn=instance)
    p = sub.add_parser("mrpack")
    p.add_argument("--world", help="把这个烘焙好的存档放进 client-overrides/saves/")
    p.add_argument("--world-name", help="存档文件夹名（默认用目录名）")
    p.add_argument("--tag", help="文件名后缀，默认 lite / full")
    p.set_defaults(fn=mrpack)
    p = sub.add_parser("verify-mrpack")
    p.add_argument("mrpack")
    p.add_argument("dir")
    p.set_defaults(fn=verify_mrpack)
    p = sub.add_parser("options")
    p.add_argument("dir")
    p.set_defaults(fn=options)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
