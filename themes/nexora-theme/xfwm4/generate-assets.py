#!/usr/bin/env python3
"""Generate the NEXORA window-decoration assets for xfwm4.

xfwm4 does not draw a theme: it tiles PNG files. This writes a flat, dark set that matches
the GTK theme, so window frames stop looking like stock Debian. The files are committed
next to this script; run it again only when the palette changes.

    python3 themes/nexora-theme/xfwm4/generate-assets.py
"""
import os

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))

ACTIVE = (32, 36, 42, 255)        # titlebar
ACTIVE_EDGE = (43, 48, 56, 255)   # frame
INACTIVE = (20, 23, 26, 255)
INACTIVE_EDGE = (35, 40, 48, 255)
RADIUS = 6


def solid(name, size, color):
    Image.new("RGBA", size, color).save(os.path.join(HERE, name))


def corner(name, flip_x=False, flip_y=False, color=ACTIVE):
    """A rounded corner: opaque inside the radius, transparent outside."""
    size = (RADIUS, RADIUS)
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    box = (-RADIUS, -RADIUS, RADIUS - 1, RADIUS - 1)
    if flip_x:
        box = (0, box[1], RADIUS * 2 - 1, box[3])
    if flip_y:
        box = (box[0], 0, box[2], RADIUS * 2 - 1)
    if flip_x and flip_y:
        box = (0, 0, RADIUS * 2 - 1, RADIUS * 2 - 1)
    draw.ellipse(box, fill=color)
    img.save(os.path.join(HERE, name))


def main():
    title_h = 26
    for state, bar, edge in (("active", ACTIVE, ACTIVE_EDGE),
                             ("inactive", INACTIVE, INACTIVE_EDGE)):
        # titlebar segments: xfwm4 stretches title-1..5 across the title area
        for i in range(1, 6):
            solid("title-%d-%s.png" % (i, state), (1, title_h), bar)
        solid("top-%s.png" % state, (1, title_h), bar)
        solid("left-%s.png" % state, (6, 1), edge)
        solid("right-%s.png" % state, (6, 1), edge)
        solid("bottom-%s.png" % state, (1, 6), edge)
        solid("bottom-left-%s.png" % state, (RADIUS, 6), edge)
        solid("bottom-right-%s.png" % state, (RADIUS, 6), edge)
        solid("menu-%s.png" % state, (1, 1), bar)
        # top corners are the only rounded ones, and they carry the titlebar colour
        corner("top-left-%s.png" % state, flip_y=False, color=bar)
        corner("top-right-%s.png" % state, flip_x=True, flip_y=False, color=bar)
    print("wrote xfwm4 assets to", HERE)


if __name__ == "__main__":
    main()
