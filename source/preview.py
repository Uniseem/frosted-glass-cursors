# -*- coding: utf-8 -*-
"""Preview sheets. Pixels are decoded back out of the generated .cur/.ani
files, so what you see is exactly what Windows will load."""
import os, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import shapes

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = shapes.OUT

ORDER = ["arrow", "working", "busy", "ibeam", "link", "help", "unavail", "ns", "ew",
         "nwse", "nesw", "move", "up", "cross", "pen", "pin", "person"]
FILES = {"working": "working.ani", "busy": "busy.ani"}


def load_frame(name, size=32, frame=6):
    """Decode one size out of our own .cur / .ani writer output."""
    path = os.path.join(OUT, FILES.get(name, name + ".cur"))
    d = open(path, 'rb').read()
    if path.endswith('.ani'):
        i = -1
        for _ in range(frame + 1):
            i = d.find(b'icon', i + 1)
        sz = struct.unpack_from('<I', d, i + 4)[0]
        d = d[i + 8:i + 8 + sz]
    n = struct.unpack_from('<H', d, 4)[0]
    for k in range(n):
        w, h, cc, rv, hx, hy, blen, off = struct.unpack_from('<BBBBHHII', d, 6 + 16 * k)
        if (w or 256) == size:
            bw, bh = struct.unpack_from('<ii', d, off + 4)
            px = d[off + 40: off + 40 + bw * (bh // 2) * 4]
            a = np.frombuffer(px, np.uint8).reshape(bh // 2, bw, 4)[::-1][..., [2, 1, 0, 3]]
            return Image.fromarray(a.copy(), 'RGBA'), (hx, hy)
    raise KeyError("%s has no %dpx frame" % (name, size))


F = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 12)
FB = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 14)

BANDS = [("on light", (246, 247, 250), (95, 100, 116)),
         ("on mid grey", (128, 132, 140), (28, 30, 36)),
         ("on dark", (22, 24, 32), (168, 176, 196))]


def sheet(scale, fname, title, nearest=False):
    cell = 32 * scale
    gap, pad = 10, 16
    W = pad * 2 + len(ORDER) * (cell + gap)
    rowh = cell + 24
    H = pad + 20 + len(BANDS) * rowh + 8
    im = Image.new('RGBA', (W, H), (255, 255, 255, 255))
    d = ImageDraw.Draw(im)
    for r, (label, bg, fg) in enumerate(BANDS):
        y0 = pad + 20 + r * rowh
        d.rectangle([0, y0 - 6, W, y0 + rowh - 6], fill=bg + (255,))
        for i, nm in enumerate(ORDER):
            x = pad + i * (cell + gap)
            g, _ = load_frame(nm, 32)
            g = g.resize((cell, cell), Image.NEAREST if nearest else Image.LANCZOS)
            im.alpha_composite(g, (x, y0))
            if r == len(BANDS) - 1:
                d.text((x + cell // 2, y0 + cell + 6), nm, font=F, anchor="ma", fill=fg + (255,))
        d.text((pad, y0 + cell + 4 if r < len(BANDS) - 1 else y0 - 2), "", font=F)
        d.text((W - pad, y0 + 2), label, font=F, anchor="ra", fill=fg + (255,))
    d.rectangle([0, 0, W, pad + 12], fill=(255, 255, 255, 255))
    d.text((pad, 2), title, font=FB, fill=(50, 56, 72, 255))
    im.save(os.path.join(HERE, fname))
    print(fname, im.size)


shapes.gen(verbose=False)
sheet(2, "preview.png", "Frosted Glass  -  32px frame, 2x")
sheet(4, "px32.png", "actual 32px, magnified 4x (nearest neighbour)", nearest=True)

# --- translucency demo: cursors over busy content --------------------------
w, h = 1000, 150
bgx = np.linspace(0, 1, w)[None, :]
bgy = np.linspace(0, 1, h)[:, None]
bg = np.dstack([(40 + 200 * bgx + 0 * bgy), (90 + 120 * bgy + 40 * bgx), (220 - 150 * bgx + 20 * bgy)])
demo = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8), 'RGB').convert('RGBA')
dd = ImageDraw.Draw(demo)
for i in range(0, w, 26):
    dd.line([i, 0, i - 60, h], fill=(255, 255, 255, 28), width=7)
for i, nm in enumerate(ORDER):
    g, _ = load_frame(nm, 64)
    demo.alpha_composite(g, (16 + i * 58, 42))
demo.save(os.path.join(HERE, "translucency.png"))
print("translucency.png", demo.size)
