#!/usr/bin/env python3
"""生成资源包 pack/resourcepacks/sakura_ui：标题 Logo、副标题、图标、标语（原创美术，字体 Noto Sans SC，OFL）。

  .venv/Scripts/python tools/make_ui_pack.py

原版贴图尺寸（26.3 jar 实测）：gui/title/minecraft.png 1024×256（用到上方 1024×176），edition.png 512×64（用到 512×55）。
"""
from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "pack" / "resourcepacks" / "sakura_ui"
FONT = ROOT / ".cache" / "fonts" / "NotoSansSC[wght].ttf"
FONT_LICENSE = ROOT / ".cache" / "fonts" / "OFL.txt"
RESOURCE_FORMAT = 97  # 26.3：resource_major 97

NAVY = (22, 32, 56, 255)
SAKURA = (247, 168, 196, 255)
SAKURA_LIGHT = (255, 222, 234, 255)
SUN = (214, 40, 57, 255)
WHITE = (255, 255, 255, 255)


def font(size: int, weight: int = 900) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(FONT), size)
    try:
        f.set_variation_by_axes([weight])
    except Exception:  # noqa: BLE001
        pass
    return f


def skew(im: Image.Image, k: float = 0.22) -> Image.Image:
    """向右倾斜（速度感），宽度相应加宽。"""
    w, h = im.size
    extra = int(abs(k) * h)
    out = im.transform((w + extra, h), Image.AFFINE, (1, k, -extra if k > 0 else 0, 0, 1, 0), resample=Image.BICUBIC)
    return out


def outlined_text(text: str, fnt: ImageFont.FreeTypeFont, fill, outline, stroke: int, shadow: int = 0,
                  gradient: tuple | None = None) -> Image.Image:
    bbox = fnt.getbbox(text, stroke_width=stroke)
    w, h = bbox[2] - bbox[0] + shadow + 4, bbox[3] - bbox[1] + shadow + 4
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    ox, oy = -bbox[0] + 2, -bbox[1] + 2
    if shadow:
        d.text((ox + shadow, oy + shadow), text, font=fnt, fill=outline, stroke_width=stroke, stroke_fill=outline)
    d.text((ox, oy), text, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=outline)
    if gradient:
        # 文字内部做上亮下暗的渐变
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).text((ox, oy), text, font=fnt, fill=255)
        top, bottom = gradient
        grad = Image.new("RGBA", (w, h))
        gd = ImageDraw.Draw(grad)
        for y in range(h):
            t = y / max(h - 1, 1)
            gd.line([(0, y), (w, y)], fill=tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(4)))
        im.paste(grad, (0, 0), mask)
    return im


def blossom(size: int, petal=WHITE, center=(250, 214, 90, 255)) -> Image.Image:
    """五瓣樱花：每瓣是一个带缺口的椭圆。"""
    s = size * 4
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    c = s / 2
    for i in range(5):
        ang = -math.pi / 2 + i * 2 * math.pi / 5
        pet = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        pd = ImageDraw.Draw(pet)
        r = s * 0.20
        px, py = c, c - s * 0.24
        pd.ellipse([px - r * 0.78, py - r * 1.15, px + r * 0.78, py + r * 1.15], fill=petal)
        pd.polygon([(px - r * 0.22, py - r * 1.25), (px, py - r * 0.75), (px + r * 0.22, py - r * 1.25)], fill=(0, 0, 0, 0))
        pet = pet.rotate(-math.degrees(ang + math.pi / 2), resample=Image.BICUBIC, center=(c, c))
        im = Image.alpha_composite(im, pet)
    d = ImageDraw.Draw(im)
    d.ellipse([c - s * 0.07, c - s * 0.07, c + s * 0.07, c + s * 0.07], fill=center)
    return im.resize((size, size), Image.LANCZOS)


def emblem(size: int) -> Image.Image:
    """红日 + 白色樱花 + 深色描边圆环。"""
    s = size * 4
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, s - 1, s - 1], fill=NAVY)
    m = s * 0.06
    d.ellipse([m, m, s - m, s - m], fill=SUN)
    b = blossom(int(s * 0.72))
    im.alpha_composite(b, (int((s - b.width) / 2), int((s - b.height) / 2)))
    return im.resize((size, size), Image.LANCZOS)


def speed_lines(w: int, h: int, n: int = 5) -> Image.Image:
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i in range(n):
        y = int(h * (0.25 + 0.12 * i))
        x0 = int(w * (0.02 + 0.05 * (i % 3)))
        d.rounded_rectangle([x0, y, x0 + int(w * (0.30 - 0.04 * i)), y + 5], radius=3, fill=(255, 255, 255, 170))
    return im


def make_logo() -> Image.Image:
    W, H = 1024, 176
    logo = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    em = emblem(150)
    kanji = skew(outlined_text("樱途", font(138), SAKURA, NAVY, stroke=9, shadow=7,
                               gradient=(SAKURA_LIGHT, (236, 110, 150, 255))))
    latin1 = skew(outlined_text("SAKURA", font(66), WHITE, NAVY, stroke=6, shadow=5))
    latin2 = skew(outlined_text("ROAD", font(66), WHITE, NAVY, stroke=6, shadow=5))
    lat_w = max(latin1.width, latin2.width)
    total = em.width + 14 + kanji.width + 18 + lat_w
    x = (W - total) // 2
    logo.alpha_composite(speed_lines(W, H).filter(ImageFilter.GaussianBlur(0.6)), (0, 0))
    logo.alpha_composite(em, (x, (H - em.height) // 2))
    x += em.width + 14
    logo.alpha_composite(kanji, (x, (H - kanji.height) // 2 - 2))
    x += kanji.width + 18
    logo.alpha_composite(latin1, (x, 14))
    logo.alpha_composite(latin2, (x + 10, 14 + latin1.height - 6))
    canvas = Image.new("RGBA", (1024, 256), (0, 0, 0, 0))
    canvas.alpha_composite(logo, (0, 0))
    return canvas


def make_edition() -> Image.Image:
    W, H = 512, 55
    t = outlined_text("日本开放世界赛车整合包", font(34, 700), WHITE, NAVY, stroke=4, shadow=3)
    if t.width > W - 8:
        t = t.resize((W - 8, int(t.height * (W - 8) / t.width)), Image.LANCZOS)
    im = Image.new("RGBA", (512, 64), (0, 0, 0, 0))
    im.alpha_composite(t, ((W - t.width) // 2, (H - t.height) // 2))
    return im


SPLASHES = [
    "富士山下见！", "左侧通行！", "半砖过渡，丝滑上坡！", "隧道里不会下雨！", "按 G 调校你的爱车！",
    "按 K 报名赛事！", "夜路记得开车灯（L）！", "漂移是一种生活方式！", "樱花季限定！", "首都高的夜景真美！",
    "达摩在看着你！", "下雨天路滑，慢点开！", "砂石路上换越野胎！", "PA 见，车友们！", "海岸公路兜风中！",
    "峠道传说！", "红灯停，绿灯行，赛道除外！", "今天也要安全驾驶！", "轻卡也能跑山路！", "樱途，出发！",
]


def build() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    title = OUT / "assets" / "minecraft" / "textures" / "gui" / "title"
    title.mkdir(parents=True)
    logo = make_logo()
    logo.save(title / "minecraft.png")
    logo.save(title / "minceraft.png")  # 万分之一概率的彩蛋拼写，也换掉
    make_edition().save(title / "edition.png")
    texts = OUT / "assets" / "minecraft" / "texts"
    texts.mkdir(parents=True)
    (texts / "splashes.txt").write_text("\n".join(SPLASHES) + "\n", encoding="utf-8")
    emblem(128).save(OUT / "pack.png")
    (OUT / "pack.mcmeta").write_text(json.dumps({
        "pack": {"description": "樱途 SAKURA ROAD · 界面与标题", "min_format": RESOURCE_FORMAT, "max_format": RESOURCE_FORMAT},
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    shutil.copy2(FONT_LICENSE, OUT / "FONT-LICENSE-OFL.txt")
    (OUT / "CREDITS.txt").write_text("Logo 与图标为樱途原创；文字字体 Noto Sans SC（SIL Open Font License 1.1，见 FONT-LICENSE-OFL.txt）。\n",
                                     encoding="utf-8")
    # 预览图（深色背景上看效果）
    prev = Image.new("RGBA", (1024, 300), (60, 90, 130, 255))
    prev.alpha_composite(logo.crop((0, 0, 1024, 176)), (0, 20))
    prev.alpha_composite(make_edition(), (256, 200))
    (ROOT / "docs" / "img").mkdir(parents=True, exist_ok=True)
    prev.convert("RGB").save(ROOT / "docs" / "img" / "ui-logo-preview.png")
    print(f"写入 {OUT}")


if __name__ == "__main__":
    build()
