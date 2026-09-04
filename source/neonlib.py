# -*- coding: utf-8 -*-
"""Frosted Glass cursor set - rendering + .cur/.ani writers."""
import math, os, struct
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

U = 32              # design units per cursor edge
S = 14              # supersample factor
N = U * S           # hi-res canvas edge
CUR_SIZES = [32, 48, 64, 96, 128]
ANI_SIZES = [32, 48, 64]

# dark slate blue glass, plus a rose variant for "unavailable"
# (kept warm on purpose - it is the only semantic colour in the set).
# see preview/depth-ladder.png for the range that was considered
GLASS = [(0x60, 0x73, 0x94), (0x3E, 0x4F, 0x6E), (0x2E, 0x3C, 0x58)]
GLASS_RED = [(0x73, 0x64, 0x66), (0x6E, 0x46, 0x4E), (0x67, 0x37, 0x46)]

ALPHA = 0.86        # base glass opacity (transparency 28% -> 14%)
GRAIN = 0.115       # frost speckle strength

# flat white edge. no blur, no bloom - the rim is a hard band between the
# grown and ungrown silhouette, so it reads as an outline and never as a glow
RIM = 1.45          # rim width in design units
RIM_COLOR = (0xFF, 0xFF, 0xFF)
RIM_ALPHA = 0.95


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
    t = np.clip(gx * 0.55 + gy * 0.45, 0, 1) if diag else np.clip(gy + 0 * gx, 0, 1)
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


def drop_shadow(mask, blur=1.2, dx=0.45, dy=0.85, alpha=0.42, clip_inside=True):
    """Soft shadow beneath the glass, for depth. The white rim carries
    legibility now, so this runs lighter than it did without one. Clipped to
    the outside of the silhouette so the glass stays clean."""
    sh = mask.filter(ImageFilter.GaussianBlur(blur * S))
    sh = sh.transform(sh.size, Image.AFFINE, (1, 0, -dx * S, 0, 1, -dy * S))
    if clip_inside:
        sh = ImageChops.multiply(sh, ImageChops.invert(mask))
    return gradient(sh, [(0, 0, 0)], alpha=alpha)


def frost(core, outer, tint=GLASS, alpha=ALPHA, shadow=True):
    """White-edged frosted glass: a hard white band between the grown and
    ungrown silhouette, translucent tinted glass inside it, soft shadow under.
    Speckle is added later, per output size."""
    img = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    if shadow:
        img = over(img, drop_shadow(outer))
    img = over(img, gradient(sub_mask(outer, core), [RIM_COLOR], alpha=RIM_ALPHA))
    return over(img, gradient(core, tint, alpha=alpha))


def build(draw_fn, grow=0.0, rim=RIM, tint=GLASS, alpha=ALPHA, shadow=True):
    """draw_fn(canvas, grow) -> None. Returns hi-res RGBA."""
    core = C()
    draw_fn(core, grow)
    outer = C()
    draw_fn(outer, grow + rim)
    return frost(core.im, outer.im, tint=tint, alpha=alpha, shadow=shadow)


def lines_layer(img, segs, w=0.9, alpha=RIM_ALPHA):
    """White creases where two merged parts need separating and the rim
    cannot reach - a thumb against a palm, a pen nib against its body."""
    m = C()
    for p0, p1 in segs:
        m.cap(p0, p1, w)
    return over(img, gradient(m.im, [RIM_COLOR], alpha=alpha))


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


def speckle(img, amount=GRAIN, fine=0.045, seed=0):
    """Frost texture. MUST run at the final pixel size - applied before
    downsampling it would just average away to a flat wash."""
    if amount <= 0:
        return img
    a = np.asarray(img).astype(np.float32) / 255.0
    h, w = a.shape[:2]
    rng = np.random.default_rng(seed)
    cell = max(10, w // 2)
    lo = (rng.random((cell, cell)) * 255).astype(np.uint8)
    lo = np.asarray(Image.fromarray(lo, 'L').resize((w, h), Image.BICUBIC)) \
           .astype(np.float32) / 255.0
    mod = (lo - 0.5) * 2.0 * amount + (rng.random((h, w)).astype(np.float32) - 0.5) * 2.0 * fine
    al = np.clip(a[..., 3] * (1.0 + mod), 0, 1)
    rgb = np.clip(a[..., :3] * np.clip(1.0 + mod * 0.5, 0.7, 1.3)[..., None], 0, 1)
    return Image.fromarray((np.dstack([rgb, al]) * 255 + 0.5).astype(np.uint8), 'RGBA')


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


def _frames(hires, sizes, grain, seed0):
    return [speckle(resize(hires, s), amount=grain, seed=seed0 + s) for s in sizes]


def write_cur(path, hires, hx, hy, sizes=None, grain=GRAIN, seed=0):
    sizes = sizes or CUR_SIZES
    data = cur_bytes(_frames(hires, sizes, grain, seed), hx, hy)
    open(path, 'wb').write(data)
    return data


def write_ani(path, hires_frames, hx, hy, jif=2, sizes=None, grain=GRAIN, seed=0):
    sizes = sizes or ANI_SIZES
    frames = [cur_bytes(_frames(f, sizes, grain, seed + 97 * i), hx, hy)
              for i, f in enumerate(hires_frames)]

    def ck(cid, data):
        return cid + struct.pack('<I', len(data)) + data + (b'\x00' if len(data) % 2 else b'')

    n = len(frames)
    body = ck(b'anih', struct.pack('<9I', 36, n, n, 0, 0, 0, 0, jif, 0x1))
    body += ck(b'rate', struct.pack('<%dI' % n, *([jif] * n)))
    fram = b'fram' + b''.join(ck(b'icon', f) for f in frames)
    body += b'LIST' + struct.pack('<I', len(fram)) + fram
    riff = b'ACON' + body
    open(path, 'wb').write(b'RIFF' + struct.pack('<I', len(riff)) + riff)
