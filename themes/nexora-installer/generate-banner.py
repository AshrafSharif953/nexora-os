#!/usr/bin/env python3
"""Generate the NEXORA banner used in the Debian installer's graphical header.

The installer shows usr/share/graphics/logo_debian.png as an 800x75 banner with its
own label drawn beside it, so the banner carries the NEXORA mark and wordmark on the
left and stays dark across the rest.

    python3 generate-banner.py
"""
import os

from PIL import Image, ImageDraw, ImageFont

W, H = 800, 75
BG = (11, 15, 20)
TEAL = (45, 225, 194)
TEXT = (230, 241, 241)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
LOGO = os.path.join(ROOT, "themes", "nexora-logo", "nexora-logo.png")
OUT = os.path.join(HERE, "nexora-banner.png")
FONTS = [
    "/usr/share/fonts/truetype/noto/NotoSans-SemiBold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def main():
    banner = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(banner)

    if os.path.exists(LOGO):
        mark = Image.open(LOGO).convert("RGBA")
        size = 62
        mark = mark.resize((size, size), Image.LANCZOS)
        banner.paste(mark, (12, (H - size) // 2), mark)

    font_path = next((f for f in FONTS if os.path.exists(f)), None)
    font = ImageFont.truetype(font_path, 30) if font_path else ImageFont.load_default()
    draw.text((88, H // 2 - 20), "NEXORA OS", font=font, fill=TEXT)
    draw.text((88, H // 2 + 10), "Debian 13 base", font=ImageFont.truetype(font_path, 14)
              if font_path else font, fill=TEAL)

    banner.save(OUT, optimize=True)
    print("wrote", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
