# -*- coding: utf-8 -*-
"""Frosted Glass cursor set - shape definitions and generation."""
import math, os
from PIL import Image
from neonlib import (C, N, S, U, GLASS, GLASS_RED, ALPHA, GRAIN, grow_poly, rot, mv,
                     build, frost, etch, gradient, over, drop_shadow,
                     write_cur, write_ani, resize, CUR_SIZES, ANI_SIZES)

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)

GROW = 1.0          # silhouette weight, in design units (32 units == 32 px)


# ------------------------------------------------------------------ helpers
def fit_topleft(polys, grow=GROW, pad=0.5):
    """Shift a group of polygons so the grown extreme sits at (pad, pad)."""
    g = [p for poly in polys for p in grow_poly(poly, grow)]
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

# grooves are carved back out after the glass is laid down, so the fingers stay
# separate no matter how much the silhouette grow merges them
HAND_ETCH = [((9.15, 3.4), (9.15, 13.6)),
             ((14.05, 4.2), (14.05, 13.6)),
             ((18.95, 6.2), (18.95, 13.6)),
             ((6.9, 15.2), (6.9, 21.8))]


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


PEN_ETCH = [(PEN_BODY[0], PEN_BODY[1]),
            (_lerp(PEN_BODY[0], PEN_BODY[3], 0.42), _lerp(PEN_BODY[1], PEN_BODY[2], 0.42))]


def pen_shape(cv, g):
    cv.poly(PEN_NIB, g)
    cv.poly(PEN_BODY, g)


def spinner(centre, radius, width, angle, sweep=105.0):
    """Frosted ring with a denser glass segment sweeping round it."""
    cx, cy = centre
    track = C(); track.ring(cx, cy, radius, width)
    arc = C(); arc.arc(cx, cy, radius, width * 0.94, angle, angle + sweep)
    head = C(); head.disc(cx + radius * math.cos(math.radians(angle + sweep)),
                          cy + radius * math.sin(math.radians(angle + sweep)),
                          width * 0.6)
    spin = Image.new('L', (N, N), 0)
    spin.paste(arc.im, (0, 0), arc.im)
    spin.paste(head.im, (0, 0), head.im)

    img = Image.new('RGBA', (N, N), (0, 0, 0, 0))
    img = over(img, drop_shadow(track.im))
    img = over(img, gradient(track.im, GLASS, alpha=ALPHA * 0.6))
    img = over(img, gradient(spin, GLASS, alpha=ALPHA * 1.25))
    return img


# ------------------------------------------------------------------ build set
def gen(verbose=True):
    made = {}

    def emit(name, fn, hx, hy, grow=GROW, tint=GLASS, layers=(), post=None):
        img = build(fn, grow=grow, tint=tint)
        for lfn, lgrow in layers:
            img = over(img, build(lfn, grow=lgrow, tint=tint))
        if post:
            img = post(img)
        p = os.path.join(OUT, name + ".cur")
        write_cur(p, img, hx, hy, seed=abs(hash(name)) % 9000)
        made[name] = (p, img)
        if verbose:
            print("  %-9s %s" % (name, os.path.basename(p)))

    # --- pointers -------------------------------------------------------
    emit("arrow", lambda c, g: c.poly(ARROW, g), 0, 0)

    emit("help", lambda c, g: c.poly(ARROW, g), 0, 0,
         layers=[(lambda c, g: c.text((24.4, 9.4), "?", 17.0, g), GROW)])

    emit("link", hand, 7, 0, grow=0.8, post=lambda im: etch(im, HAND_ETCH, w=1.5, keep=0.26))
    emit("pin", hand, 7, 0, grow=0.8, layers=[(pin_badge, 0.8)],
         post=lambda im: etch(im, HAND_ETCH[:3], w=1.5, keep=0.26))
    emit("person", hand, 7, 0, grow=0.8, layers=[(person_badge, 0.8)],
         post=lambda im: etch(im, HAND_ETCH[:3], w=1.5, keep=0.26))

    emit("pen", pen_shape, 0, 0, post=lambda im: etch(im, PEN_ETCH, w=1.0, keep=0.3))

    # --- text / precision ----------------------------------------------
    def ibeam(c, g):
        c.cap((16, 8.6), (16, 23.4), 2.1, g)
        c.cap((12.6, 7.5), (19.4, 7.5), 1.9, g)
        c.cap((12.6, 24.5), (19.4, 24.5), 1.9, g)
    emit("ibeam", ibeam, 16, 16, grow=0.9)

    def cross(c, g):
        c.cap((2.8, 16), (29.2, 16), 1.7, g)
        c.cap((16, 2.8), (16, 29.2), 1.7, g)
    emit("cross", cross, 16, 16, grow=0.95)

    # --- resize ---------------------------------------------------------
    NS = dbl_arrow()
    emit("ns", lambda c, g: c.poly(NS, g), 16, 16)
    emit("ew", lambda c, g: c.poly(rot(NS, 90), g), 16, 16)
    emit("nesw", lambda c, g: c.poly(rot(NS, 45), g), 16, 16)
    emit("nwse", lambda c, g: c.poly(rot(NS, -45), g), 16, 16)
    emit("move", lambda c, g: c.poly(quad_arrow(), g), 16, 16, grow=0.45)

    UP = [(16, 3.4), (21.8, 12.6), (18.6, 12.6), (18.6, 27.6),
          (13.4, 27.6), (13.4, 12.6), (10.2, 12.6)]
    emit("up", lambda c, g: c.poly(UP, g), 16, 0)

    # --- unavailable ----------------------------------------------------
    def unavail(c, g):
        c.ring(16, 16, 9.0, 3.2, g)
        c.cap((9.6, 9.6), (22.4, 22.4), 3.2, g)
    emit("unavail", unavail, 16, 16, tint=GLASS_RED)

    # --- animated -------------------------------------------------------
    FR, JIF = 24, 2
    busy = [spinner((16, 16), 10.0, 4.4, -90 + 360.0 * k / FR) for k in range(FR)]
    write_ani(os.path.join(OUT, "busy.ani"), busy, 16, 16, jif=JIF, seed=311)

    arrow_img = made["arrow"][1]
    work = [over(spinner((23.8, 8.2), 5.6, 2.8, -90 + 360.0 * k / FR, sweep=115), arrow_img)
            for k in range(FR)]
    write_ani(os.path.join(OUT, "working.ani"), work, 0, 0, jif=JIF, seed=743)
    if verbose:
        print("  busy.ani / working.ani  %d frames @ %d jiffies" % (FR, JIF))

    made["busy"] = (os.path.join(OUT, "busy.ani"), busy[4])
    made["working"] = (os.path.join(OUT, "working.ani"), work[4])
    return made


if __name__ == "__main__":
    print("generating Frosted Glass cursor set ...")
    gen()
    print("done ->", OUT)
