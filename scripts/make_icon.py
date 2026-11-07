"""生成应用图标：assets/icon/app.ico（多尺寸）、预览 PNG 与网页 favicon。

设计口径（和界面同一套语言）：
- 底：墨色 #121A17 圆角方块 —— 桌面/任务栏上亮底暗底都立得住。
- 主体：纸色 #EDEFEA 的 Georgia 粗体「9」—— 界面里所有数字都用 Georgia 衬线，
  9 是「一件装备满值 9 档」这个产品核心常量。
- 点睛：高亮黄 #F1E45A 的横条压在数字下 —— 对应界面 h1 里唯一允许用黄的强调下划线。
- 数字与横条当一个整体垂直居中；每个尺寸单独渲染（不是把 512 缩到 16），
  小尺寸下加重笔画与横条，保证 16px 还能认。

用法（需要 Pillow，只在出图时用，不进运行时依赖）：
    python scripts/make_icon.py
"""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "icon"
WEB_PUBLIC = ROOT / "web" / "public"

INK = (18, 26, 23, 255)
PAPER = (237, 239, 234, 255)
HIGHLIGHT = (241, 228, 90, 255)

ICO_SIZES = [16, 20, 24, 32, 40, 48, 64, 128, 256]
SS = 4  # 超采样倍数
FONTS = [
    "C:/Windows/Fonts/georgiab.ttf",
    "C:/Windows/Fonts/georgia.ttf",
    "C:/Windows/Fonts/DejaVuSerif-Bold.ttf",
]


def _font_path() -> str:
    for path in FONTS:
        if Path(path).exists():
            return path
    sys.exit("找不到 Georgia / DejaVu Serif 字体，图标里的 9 画不出来")


def render(size: int) -> Image.Image:
    """按目标像素尺寸渲染（内部 4 倍超采样再缩回，边缘才干净）。"""
    big = size * SS
    small = size <= 24  # 小尺寸单独加重，否则 16px 掉成一条灰线
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    def px(ratio: float) -> float:
        return ratio * big

    draw.rounded_rectangle([0, 0, big - 1, big - 1], radius=px(0.146), fill=INK)

    stroke = px(0.012) if small else 0
    font = ImageFont.truetype(_font_path(), round(big * 0.70))
    bbox = draw.textbbox((0, 0), "9", font=font, stroke_width=stroke)
    glyph_w = bbox[2] - bbox[0]
    glyph_h = bbox[3] - bbox[1]

    bar_h = px(0.07 if small else 0.039)
    gap = px(0.05)
    top = (big - (glyph_h + gap + bar_h)) / 2  # 数字 + 横条整体居中
    draw.text(
        (px(0.5) - glyph_w / 2 - bbox[0], top - bbox[1]),
        "9",
        font=font,
        fill=PAPER,
        stroke_width=stroke,
        stroke_fill=PAPER,
    )

    bar_y = top + glyph_h + gap
    draw.rectangle([px(0.271), bar_y, px(0.729), bar_y + bar_h], fill=HIGHLIGHT)
    return img.resize((size, size), Image.LANCZOS)


def preview(frames: dict[int, Image.Image]) -> Image.Image:
    """尺寸实况预览：浅底/深底两条任务栏 + 大图，方便肉眼判断缩小后还认不认得出。"""
    sizes = [16, 24, 32, 48]
    width, band = 420, 70
    sheet = Image.new("RGBA", (width, band * 2 + 190), (255, 255, 255, 255))
    draw = ImageDraw.Draw(sheet)
    for index, color in enumerate(((243, 243, 243, 255), (32, 32, 32, 255))):
        top = band * index
        draw.rectangle([0, top, width, top + band], fill=color)
        x = 24
        for size in sizes:
            sheet.alpha_composite(frames[size], (x, top + (band - size) // 2))
            x += size + 44
    big = frames[128].resize((128, 128), Image.LANCZOS)
    sheet.alpha_composite(big, (24, band * 2 + 30))
    return sheet


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    WEB_PUBLIC.mkdir(parents=True, exist_ok=True)

    frames = {size: render(size) for size in ICO_SIZES}
    frames[256].save(
        OUT / "app.ico",
        format="ICO",
        sizes=[(size, size) for size in ICO_SIZES],
        append_images=[frames[size] for size in ICO_SIZES if size != 256],
    )
    render(512).save(OUT / "app-512.png")
    render(64).save(WEB_PUBLIC / "favicon.png")
    preview({**frames, 128: frames[128]}).save(OUT / "preview.png")

    for path in (
        OUT / "app.ico",
        OUT / "app-512.png",
        OUT / "preview.png",
        WEB_PUBLIC / "favicon.png",
    ):
        print(f"generated: {path}")


if __name__ == "__main__":
    main()
