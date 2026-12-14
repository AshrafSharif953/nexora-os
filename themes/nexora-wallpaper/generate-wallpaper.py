#!/usr/bin/env python3
"""Generate the NEXORA OS wallpaper and logo PNG.

Deterministic: same inputs, same pixels. Committed output:
  nexora-wallpaper-2560x1440.png
  ../nexora-logo/nexora-logo.png

Requires Pillow with Raqm support (for correct Arabic shaping).
    python3 generate-wallpaper.py
"""
import os

from PIL import Image, ImageDraw, ImageFont, features

W, H = 2560, 1440
BG_TOP = (11, 15, 20)
BG_BOTTOM = (13, 24, 30)
TEAL = (45, 225, 194)
TEAL_DEEP = (30, 136, 168)
TEXT = (230, 241, 241)
TEXT_DIM = (143, 163, 168)

HERE = os.path.dirname(os.path.abspath(__file__))
AR_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoKufiArabic-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
]
LATIN_FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/noto/NotoSans-SemiBold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def pick(paths):
    for p in paths:
        if os.path.exists(p):
            return p
    raise SystemExit("no usable font found in: %s" % paths)


def gradient(size):
    img = Image.new("RGB", size, BG_TOP)
    d = ImageDraw.Draw(img)
    for y in range(size[1]):
        t = y / (size[1] - 1)
        d.line(
            [(0, y), (size[0], y)],
            fill=(
                round(BG_TOP[0] + (BG_BOTTOM[0] - BG_TOP[0]) * t),
                round(BG_TOP[1] + (BG_BOTTOM[1] - BG_TOP[1]) * t),
                round(BG_TOP[2] + (BG_BOTTOM[2] - BG_TOP[2]) * t),
            ),
        )
    return img


def add_glow(img, center, radius, strength=0.13):
    mask = Image.new("L", img.size, 0)
    md = ImageDraw.Draw(mask)
    steps = 90
    for i in range(steps, 0, -1):
        r = int(radius * i / steps)
        md.ellipse(
            [center[0] - r, center[1] - r, center[0] + r, center[1] + r],
            fill=int(255 * strength * (1 - i / steps) ** 1.6),
        )
    teal_layer = Image.new("RGB", img.size, TEAL)
    return Image.composite(Image.blend(img, teal_layer, 0.55), img, mask)


def add_hex_grid(img, spacing=170, color=TEAL, alpha=14):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    r = spacing / 2
    dx = spacing * 0.866
    row = 0
    y = -spacing
    while y < img.size[1] + spacing:
        offset = 0 if row % 2 == 0 else dx
        x = -spacing
        while x < img.size[0] + spacing:
            pts = [
                (x + offset + r * 0.866, y),
                (x + offset + r * 1.732, y + r * 0.5),
                (x + offset + r * 1.732, y + r * 1.5),
                (x + offset + r * 0.866, y + r * 2),
                (x + offset, y + r * 1.5),
                (x + offset, y + r * 0.5),
            ]
            d.line(pts + [pts[0]], fill=color + (alpha,), width=2)
            x += spacing * 1.732
        y += spacing * 1.5
        row += 1
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def draw_mark(draw, cx, cy, size, width):
    """Hexagon outline with the NEXORA 'N' inside."""
    import math

    pts = [
        (cx + size * math.cos(math.radians(90 - 60 * i)),
         cy - size * math.sin(math.radians(90 - 60 * i)))
        for i in range(6)
    ]
    draw.line(pts + [pts[0]], fill=TEAL, width=width, joint="curve")
    left = cx - size * 0.30
    right = cx + size * 0.30
    top = cy - size * 0.42
    bottom = cy + size * 0.42
    draw.line([(left, bottom), (left, top)], fill=TEAL, width=width, joint="curve")
    draw.line([(left, top), (right, bottom)], fill=TEAL, width=width, joint="curve")
    draw.line([(right, bottom), (right, top)], fill=TEAL, width=width, joint="curve")


def draw_centered(draw, text, font, cy, fill, spacing=0, **kwargs):
    if spacing:
        widths = [draw.textlength(ch, font=font, **kwargs) for ch in text]
        total = sum(widths) + spacing * (len(text) - 1)
        x = (W - total) / 2
        for ch, w in zip(text, widths):
            draw.text((x, cy), ch, font=font, fill=fill, **kwargs)
            x += w + spacing
    else:
        w = draw.textlength(text, font=font, **kwargs)
        draw.text(((W - w) / 2, cy), text, font=font, fill=fill, **kwargs)


def main():
    img = gradient((W, H))
    img = add_hex_grid(img)
    img = add_glow(img, (W // 2, int(H * 0.32)), 1000)

    d = ImageDraw.Draw(img)
    draw_mark(d, W // 2, int(H * 0.29), 175, 12)

    ar_font = ImageFont.truetype(pick(AR_FONT_CANDIDATES), 190)
    latin_font = ImageFont.truetype(pick(LATIN_FONT_CANDIDATES), 58)
    tag_font = ImageFont.truetype(pick(AR_FONT_CANDIDATES), 36)

    rtl = dict(direction="rtl", language="ar") if features.check("raqm") else {}
    draw_centered(d, "نكسورا", ar_font, int(H * 0.44), TEXT, **rtl)
    draw_centered(d, "NEXORA OS", latin_font, int(H * 0.70), TEAL, spacing=14)
    draw_centered(d, "عربية أولا، مبنية على دبيان", tag_font, int(H * 0.78), TEXT_DIM, **rtl)

    out = os.path.join(HERE, "nexora-wallpaper-2560x1440.png")
    img.save(out, optimize=True)
    print("wrote", out, os.path.getsize(out), "bytes")

    # --- logo PNG (transparent) for the greeter and the boot splash ---
    S = 1024
    logo = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ld = ImageDraw.Draw(logo)
    draw_mark(ld, S // 2, S // 2, 300, 26)
    logo_path = os.path.join(HERE, "..", "nexora-logo", "nexora-logo.png")
    logo.save(os.path.abspath(logo_path), optimize=True)
    print("wrote", os.path.abspath(logo_path), os.path.getsize(logo_path), "bytes")


if __name__ == "__main__":
    main()
