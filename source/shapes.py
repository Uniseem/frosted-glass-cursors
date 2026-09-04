# -*- coding: utf-8 -*-
"""Neon Glow cursor set - shape definitions and generation."""
import math, os
from PIL import Image
from neonlib import (C, N, S, U, NEON, DANGER, BODY, grow_poly, rot, mv, build,
                     stylize, gradient, over, sub_mask, shadow_layer, glow_layer,
                     write_cur, write_ani, resize, CUR_SIZES, ANI_SIZES)

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)

OW = 1.45           # outline width in design units
GLOW = 0.5


# ------------------------------------------------------------------ helpers
def fit_topleft(polys, ow=OW, pad=0.35):
    """Shift a group of polygons so the outlined extreme sits at (pad, pad)."""
    g = [p for poly in polys for p in grow_poly(poly, ow)]
    dx = pad - min(p[0] for p in g)
    dy = pad - min(p[1] for p in g)
    return [mv(poly, dx, dy) for poly in polys]


ARROW = fit_topleft([[(0, 0), (0, 20.4), (5.1, 15.6), (8.4, 23.4),
                      (12.1, 21.8), (8.8, 14.2), (15.9, 14.2)]])[0]


def dbl_arrow(a=2.4, b=5.4, h=13.4, s=8.2, c=16.0):
    """Vertical double-headed arrow polygon centred on (c, c)."""
    p = [(0, -h), (b, -s), (a, -s), (a, s), (b, s), (0, h),
         (-b, s), (-a, s), (-a, -s), (-b, -s)]
    return [(x + c, y + c) for x, y in p]


def quad_arrow(a=1.9, b=5.3, s=7.6, h=12.8, c=16.0):
    p = [(0, -h), (b, -s), (a, -s), (a, -a),
         (s, -a), (s, -b), (h, 0), (s, b), (s, a),
         (a, a), (a, s), (b, s), (0, h),
         (-b, s), (-a, s), (-a, a),
         (-s, a), (-s, b), (-h, 0), (-s, -b), (-s, -a),
         (-a, -a), (-a, -s), (-b, -s)]
    return [(x + c, y + c) for x, y in p]


# ------------------------------------------------------------------ shapes
FINGERS = [(5.0, 1.7, 8.4, 16.0, 1.7),
           (9.9, 2.2, 13.3, 16.0, 1.7),
           (14.8, 3.2, 18.2, 16.0, 1.7),
           (19.7, 5.4, 22.8, 16.0, 1.55)]
PALM = (4.6, 12.2, 23.2, 27.6, 5.2)
THUMB = (2.6, 15.8, 6.6, 24.2, 2.1)


def hand(cv, g):
    for x0, y0, x1, y1, r in FINGERS:
        cv.rrect((x0, y0, x1, y1), r, g)
    cv.rrect(PALM[:4], PALM[4], g)
    cv.rrect(THUMB[:4], THUMB[4], g, deg=-10, c=(5.5, 21.0))


def pin_badge(cv, g):
    cv.disc(24.9, 20.6, 4.3, g)
    cv.poly([(21.9, 23.2), (27.9, 23.2), (24.9, 30.6)], g)


def person_badge(cv, g):
    cv.disc(24.9, 18.9, 3.5, g)
    cv.rrect((19.9, 23.4, 29.9, 32.6), 4.8, g)


_pen_nib = [(-3.9, 7.2), (3.9, 7.2), (0, 0)]
_pen_body = [(-3.9, 6.9), (3.9, 6.9), (3.9, 23.4), (-3.9, 23.4)]
PEN_NIB, PEN_BODY = fit_topleft([rot(_pen_nib, -42, (0, 0)), rot(_pen_body, -42, (0, 0))])


def _lerp(p, q, t):
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


PEN_LINES = [(PEN_BODY[0], PEN_BODY[1]),
             (_lerp(PEN_BODY[0], PEN_BODY[3], 0.42), _lerp(PEN_BODY[1], PEN_BODY[2], 0.42))]


def pen_shape(cv, g):
    cv.poly(PEN_NIB, g)
    cv.poly(PEN_BODY, g)


def spinner(centre, radius, width, angle, sweep=105.0, small=False):
    """Standalone neon spinner layer (hi-res RGBA)."""
    cx, cy = centre
    track = C(); track.ring(cx, cy, radius, width)
    track_o = C(); track_o.ring(cx, cy, radius, width, OW * (0.7 if small else 0.85))

    arc = C(); arc.arc(cx, cy, radius, width * 0.9, angle, angle + sweep)
    head = C(); head.disc(cx + radius * math.cos(math.radians(angle + sweep)),
                          cy + radius * math.sin(math.radians(angle + sweep)),
                          width * 0.6)

    img = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    img = over(img, shadow_layer(track_o.im, blur=0.9, dx=0.4, dy=0.7, alpha=0.38))
    img = over(img, glow_layer(arc.im, NEON, 0.6))
    img = over(img, gradient(sub_mask(track_o.im, track.im), NEON, alpha=0.5))
    img = over(img, gradient(track.im, [(0x18, 0x1E, 0x33), (0x0A, 0x0E, 0x1B)], diag=False))
    spin = Image.new('L', (N, N), 0)
    spin.paste(arc.im, (0, 0), arc.im)
    spin.paste(head.im, (0, 0), head.im)
    img = over(img, gradient(spin, NEON))
    return img


def lines_layer(img, segs, w=0.8, alpha=0.95):
    m = C()
    for p0, p1 in segs:
        m.cap(p0, p1, w)
    return over(img, gradient(m.im, NEON, alpha=alpha))


# ------------------------------------------------------------------ build set
def gen(verbose=True):
    made = {}

    def emit(name, fn, hx, hy, ow=OW, neon=NEON, glow=GLOW, layers=(), post=None):
        img = build(fn, ow=ow, neon=neon, glow=glow)
        for lfn, low, lneon in layers:
            img = over(img, build(lfn, ow=low, neon=lneon, glow=glow * 0.8))
        if post:
            img = post(img)
        p = os.path.join(OUT, name + ".cur")
        write_cur(p, img, hx, hy)
        made[name] = (p, img)
        if verbose:
            print("  %-9s %s" % (name, os.path.basename(p)))

    # --- pointers -------------------------------------------------------
    emit("arrow", lambda c, g: c.poly(ARROW, g), 0, 0)

    emit("help", lambda c, g: c.poly(ARROW, g), 0, 0,
         layers=[(lambda c, g: c.text((24.4, 9.4), "?", 17.0, g), OW, NEON)])

    thumb_crease = [((6.6, 15.4), (6.6, 21.6))]
    emit("link", hand, 7, 0, post=lambda im: lines_layer(im, thumb_crease))
    emit("pin", hand, 7, 0, layers=[(pin_badge, OW, NEON)],
         post=lambda im: lines_layer(im, thumb_crease))
    emit("person", hand, 7, 0, layers=[(person_badge, OW, NEON)],
         post=lambda im: lines_layer(im, thumb_crease))

    emit("pen", pen_shape, 0, 0,
         post=lambda im: lines_layer(im, PEN_LINES, w=0.9))

    # --- text / precision ----------------------------------------------
    def ibeam(c, g):
        c.cap((16, 8.6), (16, 23.4), 2.1, g)
        c.cap((12.6, 7.5), (19.4, 7.5), 1.9, g)
        c.cap((12.6, 24.5), (19.4, 24.5), 1.9, g)
    emit("ibeam", ibeam, 16, 16, ow=1.15)

    def cross(c, g):
        c.cap((2.8, 16), (29.2, 16), 1.7, g)
        c.cap((16, 2.8), (16, 29.2), 1.7, g)
    emit("cross", cross, 16, 16, ow=1.0)

    # --- resize ---------------------------------------------------------
    NS = dbl_arrow()
    emit("ns", lambda c, g: c.poly(NS, g), 16, 16)
    emit("ew", lambda c, g: c.poly(rot(NS, 90), g), 16, 16)
    emit("nesw", lambda c, g: c.poly(rot(NS, 45), g), 16, 16)
    emit("nwse", lambda c, g: c.poly(rot(NS, -45), g), 16, 16)
    emit("move", lambda c, g: c.poly(quad_arrow(), g), 16, 16, ow=1.2)

    UP = [(16, 3.4), (21.8, 12.6), (18.6, 12.6), (18.6, 27.6),
          (13.4, 27.6), (13.4, 12.6), (10.2, 12.6)]
    emit("up", lambda c, g: c.poly(UP, g), 16, 0)

    # --- unavailable ----------------------------------------------------
    def unavail(c, g):
        c.ring(16, 16, 9.0, 3.2, g)
        c.cap((9.6, 9.6), (22.4, 22.4), 3.2, g)
    emit("unavail", unavail, 16, 16, neon=DANGER, glow=0.55)

    # --- animated -------------------------------------------------------
    FR, JIF = 24, 2
    busy = [spinner((16, 16), 10.0, 3.6, -90 + 360.0 * k / FR) for k in range(FR)]
    write_ani(os.path.join(OUT, "busy.ani"), busy, 16, 16, jif=JIF)

    arrow_img = made["arrow"][1]
    work = [over(spinner((23.8, 8.2), 5.6, 2.3, -90 + 360.0 * k / FR, sweep=115, small=True),
                 arrow_img) for k in range(FR)]
    write_ani(os.path.join(OUT, "working.ani"), work, 0, 0, jif=JIF)
    if verbose:
        print("  busy.ani / working.ani  %d frames @ %d jiffies" % (FR, JIF))

    made["busy"] = (os.path.join(OUT, "busy.ani"), busy[4])
    made["working"] = (os.path.join(OUT, "working.ani"), work[4])
    return made


if __name__ == "__main__":
    print("generating Neon Glow cursor set ...")
    gen()
    print("done ->", OUT)
