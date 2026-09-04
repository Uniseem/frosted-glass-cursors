# -*- coding: utf-8 -*-
"""Contact sheet preview of the generated set on light + dark backgrounds."""
import os, struct
from PIL import Image, ImageDraw, ImageFont
import shapes

OUT = shapes.OUT
HERE = os.path.dirname(os.path.abspath(__file__))

made = shapes.gen()
ORDER = ["arrow", "working", "busy", "ibeam", "link", "help", "unavail",
         "ns", "ew", "nwse", "nesw", "move", "up", "cross", "pen", "pin", "person"]

CELL, GAP, PAD = 72, 10, 18
cols = len(ORDER)
W = PAD * 2 + cols * CELL + (cols - 1) * GAP
rowh = CELL + 26
H = PAD * 2 + rowh * 2 + 34

sheet = Image.new('RGBA', (W, H), (255, 255, 255, 255))
d = ImageDraw.Draw(sheet)
try:
    f = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 13)
    fb = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 15)
except Exception:
    f = fb = ImageFont.load_default()

# backgrounds: row0 light, row1 dark
d.rectangle([0, 0, W, PAD + rowh + 4], fill=(246, 247, 250, 255))
d.rectangle([0, PAD + rowh + 4, W, H], fill=(24, 26, 34, 255))

for r in range(2):
    y = PAD + 22 + r * rowh
    for i, name in enumerate(ORDER):
        x = PAD + i * (CELL + GAP)
        img = shapes.resize(made[name][1], CELL)
        sheet.alpha_composite(img, (x, y))
        d.text((x + CELL // 2, y + CELL + 8), name,
               fill=(90, 96, 112, 255) if r == 0 else (170, 178, 198, 255),
               font=f, anchor="ma")

d.text((PAD, 6), "Neon Glow  ·  on light", fill=(60, 66, 82, 255), font=fb)
d.text((PAD, PAD + rowh + 10), "on dark", fill=(190, 198, 218, 255), font=fb)
sheet.save(os.path.join(HERE, "preview.png"))
print("preview.png", sheet.size)

# --- animation strip -------------------------------------------------------
FR = 24
busy = [shapes.spinner((16, 16), 10.0, 3.6, -90 + 360.0 * k / FR) for k in range(0, FR, 3)]
strip = Image.new('RGBA', (len(busy) * 72 + 16, 88), (24, 26, 34, 255))
for i, b in enumerate(busy):
    strip.alpha_composite(shapes.resize(b, 64), (8 + i * 72, 12))
strip.save(os.path.join(HERE, "busy_strip.png"))
print("busy_strip.png", strip.size)

# --- zoom on the pointer ---------------------------------------------------
z = Image.new('RGBA', (2 * 160 + 24, 176), (255, 255, 255, 255))
ImageDraw.Draw(z).rectangle([160 + 12, 0, 2 * 160 + 24, 176], fill=(24, 26, 34, 255))
for i, nm in enumerate(["arrow", "link"]):
    pass
z = Image.new('RGBA', (4 * 148 + 20, 168), (255, 255, 255, 255))
dz = ImageDraw.Draw(z)
dz.rectangle([2 * 148 + 10, 0, z.size[0], 168], fill=(24, 26, 34, 255))
for i, nm in enumerate(["arrow", "link", "arrow", "link"]):
    z.alpha_composite(shapes.resize(made[nm][1], 144), (8 + i * 148, 12))
z.save(os.path.join(HERE, "zoom.png"))
print("zoom.png", z.size)
