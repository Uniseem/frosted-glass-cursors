# -*- coding: utf-8 -*-
"""Neon Glow cursor set - rendering + .cur/.ani writers."""
import math, os, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

U = 32              # design units per cursor edge
S = 14              # supersample factor
N = U * S           # hi-res canvas edge
CUR_SIZES = [32, 48, 64, 96, 128]
ANI_SIZES = [32, 48, 64]

NEON   = [(0x22, 0xD3, 0xEE), (0x5E, 0xA8, 0xFB), (0xA7, 0x8B, 0xFA), (0xE8, 0x7B, 0xF9)]
DANGER = [(0xFF, 0xB4, 0x6B), (0xFF, 0x5E, 0x7A), (0xF4, 0x3F, 0x9E)]
BODY   = [(0x1C, 0x23, 0x3C), (0x0A, 0x0D, 0x18)]


# ------------------------------------------------------------------ geometry
def _area(p):
    n = len(p)
    return 0.5 * sum(p[i][0] * p[(i + 1) % n][1] - p[(i + 1) % n][0] * p[i][1]
                     for i in range(n))


def _offset(pts, w, sign, miter=4.0):
    n = len(pts)
    out = []
    for i in range(n):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        d1 = (b[0] - a[0], b[1] - a[1])
        d2 = (c[0] - b[0], c[1] - b[1])
        l1 = math.hypot(*d1) or 1e-9
        l2 = math.hypot(*d2) or 1e-9
        d1 = (d1[0] / l1, d1[1] / l1)
        d2 = (d2[0] / l2, d2[1] / l2)
        n1 = (sign * d1[1], -sign * d1[0])
        n2 = (sign * d2[1], -sign * d2[0])
        mx, my = n1[0] + n2[0], n1[1] + n2[1]
        ml = math.hypot(mx, my)
        if ml < 1e-6:
            out.append((b[0] + n1[0] * w, b[1] + n1[1] * w))
            continue
        k = 2.0 / (ml * ml)
        px, py = mx * k * w, my * k * w
        if math.hypot(px, py) > miter * w:
            out.append((b[0] + n1[0] * w, b[1] + n1[1] * w))
            out.append((b[0] + n2[0] * w, b[1] + n2[1] * w))
        else:
            out.append((b[0] + px, b[1] + py))
    return out


def grow_poly(pts, w):
    if w <= 0:
        return list(pts)
    a = _offset(pts, w, 1.0)
    b = _offset(pts, w, -1.0)
    return a if abs(_area(a)) > abs(_area(b)) else b


def rot(pts, deg, c=(16.0, 16.0)):
    t = math.radians(deg)
    co, si = math.cos(t), math.sin(t)
    return [((x - c[0]) * co - (y - c[1]) * si + c[0],
             (x - c[0]) * si + (y - c[1]) * co + c[1]) for x, y in pts]


def mv(pts, dx, dy):
    return [(x + dx, y + dy) for x, y in pts]


# ------------------------------------------------------------------ canvas
class C:
    """Mask canvas in 32-unit design space; every primitive takes a grow `g`."""

    def __init__(self):
        self.im = Image.new('L', (N, N), 0)
        self.d = ImageDraw.Draw(self.im)

    def poly(self, pts, g=0.0):
        p = grow_poly(pts, g)
        self.d.polygon([(x * S, y * S) for x, y in p], fill=255)

    def rrect(self, box, r, g=0.0, deg=0.0, c=(16.0, 16.0)):
        x0, y0, x1, y1 = box
        bb = [(x0 - g) * S, (y0 - g) * S, (x1 + g) * S, (y1 + g) * S]
        rad = max(r + g, 0.01) * S
        if deg:
            sub = Image.new('L', (N, N), 0)
            ImageDraw.Draw(sub).rounded_rectangle(bb, radius=rad, fill=255)
            sub = sub.rotate(-deg, resample=Image.BICUBIC, center=(c[0] * S, c[1] * S))
            self.im.paste(sub, (0, 0), sub)
            self.d = ImageDraw.Draw(self.im)
        else:
            self.d.rounded_rectangle(bb, radius=rad, fill=255)

    def cap(self, p0, p1, w, g=0.0):
        r = (w / 2.0 + g) * S
        self.d.line([p0[0] * S, p0[1] * S, p1[0] * S, p1[1] * S],
                    fill=255, width=max(int(round(2 * r)), 1))
        for p in (p0, p1):
            self.d.ellipse([p[0] * S - r, p[1] * S - r, p[0] * S + r, p[1] * S + r], fill=255)

    def disc(self, cx, cy, r, g=0.0):
        R = (r + g) * S
        self.d.ellipse([cx * S - R, cy * S - R, cx * S + R, cy * S + R], fill=255)

    def ring(self, cx, cy, r, w, g=0.0):
        R = w / 2.0 + g
        self.d.ellipse([(cx - r - R) * S, (cy - r - R) * S,
                        (cx + r + R) * S, (cy + r + R) * S], fill=255)
        self.d.ellipse([(cx - r + R) * S, (cy - r + R) * S,
                        (cx + r - R) * S, (cy + r - R) * S], fill=0)

    def arc(self, cx, cy, r, w, a0, a1, g=0.0, caps=True):
        R = w / 2.0 + g
        self.d.arc([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S],
                   a0, a1, fill=255, width=max(int(round(2 * R * S)), 1))
        if caps:
            for a in (a0, a1):
                t = math.radians(a)
                self.disc(cx + r * math.cos(t), cy + r * math.sin(t), R)

    def text(self, xy, s, px, g=0.0, font="segoeuib.ttf"):
        f = ImageFont.truetype(os.path.join(os.environ.get("WINDIR", r"C:\Windows"),
                                            "Fonts", font), int(px * S))
        kw = dict(stroke_width=int(round(g * S)), stroke_fill=255) if g > 0 else {}
        self.d.text((xy[0] * S, xy[1] * S), s, fill=255, font=f, anchor="mm", **kw)


# ------------------------------------------------------------------ shading
def gradient(mask, stops, alpha=1.0, diag=True):
    bb = mask.getbbox()
    if bb is None:
        return Image.new('RGBA', (N, N), (0, 0, 0, 0))
    x0, y0, x1, y1 = bb
    w, h = max(x1 - x0, 1), max(y1 - y0, 1)
    gx = np.linspace(0, 1, w)[None, :]
    gy = np.linspace(0, 1, h)[:, None]
    t = np.clip(gx * 0.62 + gy * 0.38, 0, 1) if diag else np.clip(gy + 0 * gx, 0, 1)
    ks = np.linspace(0, 1, len(stops))
    arr = np.zeros((h, w, 3), np.float32)
    for ch in range(3):
        arr[..., ch] = np.interp(t, ks, [s[ch] for s in stops])
    tile = Image.new('RGB', (N, N), stops[len(stops) // 2])
    tile.paste(Image.fromarray(arr.astype(np.uint8), 'RGB'), (x0, y0))
    out = tile.convert('RGBA')
    out.putalpha(mask if alpha >= 1.0 else mask.point(lambda v: int(v * alpha)))
    return out


def over(base, layer):
    return Image.alpha_composite(base, layer)


def sub_mask(a, b):
    return Image.fromarray(np.maximum(np.asarray(a).astype(np.int16) -
                                      np.asarray(b).astype(np.int16), 0).astype(np.uint8))


def shadow_layer(outer, blur=1.15, dx=0.55, dy=0.95, alpha=0.42):
    sh = outer.filter(ImageFilter.GaussianBlur(blur * S))
    sh = sh.transform(sh.size, Image.AFFINE, (1, 0, -dx * S, 0, 1, -dy * S))
    return gradient(sh, [(0, 0, 0)], alpha=alpha)


def glow_layer(outer, neon, strength=0.55):
    g = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    g = over(g, gradient(outer.filter(ImageFilter.GaussianBlur(1.9 * S)), neon, alpha=strength))
    g = over(g, gradient(outer.filter(ImageFilter.GaussianBlur(0.7 * S)), neon,
                         alpha=strength * 0.5))
    return g


def stylize(core, outer, neon=NEON, glow=0.55, shadow=True):
    img = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    if shadow:
        img = over(img, shadow_layer(outer))
    if glow > 0:
        img = over(img, glow_layer(outer, neon, glow))
    img = over(img, gradient(sub_mask(outer, core), neon))
    img = over(img, gradient(core, BODY, diag=False))
    return img


def build(draw_fn, ow=1.45, neon=NEON, glow=0.55):
    """draw_fn(canvas, grow) -> None. Returns hi-res RGBA."""
    core = C()
    draw_fn(core, 0.0)
    outer = C()
    draw_fn(outer, ow)
    return stylize(core.im, outer.im, neon=neon, glow=glow)


# ------------------------------------------------------------------ writers
def resize(img, size):
    a = np.asarray(img).astype(np.float32) / 255.0
    pm = np.concatenate([a[..., :3] * a[..., 3:4], a[..., 3:4]], -1)
    r = Image.fromarray((pm * 255 + 0.5).astype(np.uint8), 'RGBA') \
             .resize((size, size), Image.LANCZOS)
    b = np.asarray(r).astype(np.float32) / 255.0
    al = b[..., 3:4]
    rgb = np.where(al > 1e-4, b[..., :3] / np.maximum(al, 1e-4), 0)
    o = np.concatenate([np.clip(rgb, 0, 1), al], -1)
    return Image.fromarray((o * 255 + 0.5).astype(np.uint8), 'RGBA')


def _dib(img):
    a = np.asarray(img.convert('RGBA'))
    h, w = a.shape[:2]
    xor = np.ascontiguousarray(a[::-1][..., [2, 1, 0, 3]]).tobytes()
    packed = np.packbits(a[..., 3][::-1] == 0, axis=1)
    stride = ((w + 31) // 32) * 4
    rows = np.zeros((h, stride), np.uint8)
    rows[:, :packed.shape[1]] = packed
    andm = rows.tobytes()
    hdr = struct.pack('<IiiHHIIiiII', 40, w, h * 2, 1, 32, 0,
                      len(xor) + len(andm), 0, 0, 0, 0)
    return hdr + xor + andm


def cur_bytes(images, hx, hy):
    """images: square RGBA list. hotspot hx/hy expressed in 32-unit design space."""
    blobs = [_dib(im) for im in images]
    off = 6 + 16 * len(blobs)
    entries = []
    for im, b in zip(images, blobs):
        w = im.size[0]
        k = w / 32.0
        entries.append(struct.pack('<BBBBHHII', w % 256, w % 256, 0, 0,
                                   int(round(hx * k)), int(round(hy * k)), len(b), off))
        off += len(b)
    return struct.pack('<HHH', 0, 2, len(blobs)) + b''.join(entries) + b''.join(blobs)


def write_cur(path, hires, hx, hy, sizes=None):
    sizes = sizes or CUR_SIZES
    data = cur_bytes([resize(hires, s) for s in sizes], hx, hy)
    open(path, 'wb').write(data)
    return data


def write_ani(path, hires_frames, hx, hy, jif=2, sizes=None):
    sizes = sizes or ANI_SIZES
    frames = [cur_bytes([resize(f, s) for s in sizes], hx, hy) for f in hires_frames]

    def ck(cid, data):
        return cid + struct.pack('<I', len(data)) + data + (b'\x00' if len(data) % 2 else b'')

    n = len(frames)
    body = ck(b'anih', struct.pack('<9I', 36, n, n, 0, 0, 0, 0, jif, 0x1))
    body += ck(b'rate', struct.pack('<%dI' % n, *([jif] * n)))
    fram = b'fram' + b''.join(ck(b'icon', f) for f in frames)
    body += b'LIST' + struct.pack('<I', len(fram)) + fram
    riff = b'ACON' + body
    open(path, 'wb').write(b'RIFF' + struct.pack('<I', len(riff)) + riff)
