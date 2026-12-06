#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
prop_library — 50 animated, lineless Kurzgesagt-style props for reusable episode scenes.

Every item: draw_<name>(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw).
Anchors: "ground" items are standing on a surface: (x, y) is the contact point at the centre of the
footprint (bottom-centre), contact shadow included. "centre" items (wall/hanging/handheld) are
drawn around (x, y). `color` is a hex string or RGB 0..1 tuple that tints the main accent.
Registered with style_dna as "prop.<name>" (layer "prop"); the registered wrapper centres the
object's bounding box so the audit sees it fully inside its box.
"""
import contextlib
import math
import zlib

import cairo
import numpy as np

import style_dna as sd
from world_builder import draw_grounded_contact_shadow

TAU = math.tau
WHITE = (1.0, 1.0, 1.0)
BLACK = (0.0, 0.0, 0.0)

LIBRARY: dict = {}


# --------------------------------------------------------------------------- colour + maths
def rgb(c, default=None):
    c = default if c is None else c
    if isinstance(c, str):
        return sd.hex_to_rgb(c)
    return tuple(float(v) for v in c[:3])


def mix(a, b, k):
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))


def lit(c, k=0.3):
    return mix(c, WHITE, k)


def dk(c, k=0.3):
    return mix(c, BLACK, k)


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def smooth(v):
    v = clamp(v)
    return v * v * (3.0 - 2.0 * v)


def wob(t, period=2.0, phase=0.0):
    return math.sin(TAU * (t / period + phase))


def rng_for(name, seed=0):
    return np.random.default_rng(zlib.crc32(f"{name}:{seed}".encode()))


# --------------------------------------------------------------------------- cairo primitives
def setc(ctx, c, a=1.0):
    ctx.set_source_rgba(c[0], c[1], c[2], a)


def fillp(ctx, c, a=1.0):
    setc(ctx, c, a)
    ctx.fill()


def lingrad(x0, y0, x1, y1, stops):
    g = cairo.LinearGradient(x0, y0, x1, y1)
    for o, c, *a in stops:
        g.add_color_stop_rgba(o, c[0], c[1], c[2], a[0] if a else 1.0)
    return g


def radgrad(cx, cy, r0, r1, stops, fx=None, fy=None):
    g = cairo.RadialGradient(cx if fx is None else fx, cy if fy is None else fy, r0, cx, cy, r1)
    for o, c, *a in stops:
        g.add_color_stop_rgba(o, c[0], c[1], c[2], a[0] if a else 1.0)
    return g


def vfill(ctx, c, y0, y1, hi=0.22, lo=0.25, a=1.0):
    ctx.set_source(lingrad(0, y0, 0, y1, [(0, lit(c, hi), a), (1, dk(c, lo), a)]))
    ctx.fill()


def hfill(ctx, c, x0, x1, hi=0.22, lo=0.25, a=1.0):
    ctx.set_source(lingrad(x0, 0, x1, 0, [(0, lit(c, hi), a), (1, dk(c, lo), a)]))
    ctx.fill()


def rrect(ctx, x, y, w, h, r):
    r = max(0.0, min(r, w * 0.5, h * 0.5))
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
    ctx.close_path()


def box(ctx, x, y, w, h, r, c, hi=0.2, lo=0.26, horiz=True, rim=True):
    """Shaded rounded box with a lit top rim (lighter arc of the same hue)."""
    rrect(ctx, x, y, w, h, r)
    if horiz:
        hfill(ctx, c, x, x + w, hi, lo)
    else:
        vfill(ctx, c, y, y + h, hi, lo)
    if rim and w > 6 and h > 6:
        rrect(ctx, x + r * 0.5 + 1, y + 1.2, max(2.0, w - r - 2), min(3.0, h * 0.3), 1.4)
        fillp(ctx, lit(c, 0.5), 0.45)


def ell(ctx, cx, cy, rx, ry, rot=0.0):
    ctx.save()
    ctx.translate(cx, cy)
    ctx.rotate(rot)
    ctx.scale(max(rx, 0.01), max(ry, 0.01))
    ctx.new_sub_path()
    ctx.arc(0, 0, 1.0, 0, TAU)
    ctx.restore()


def ball(ctx, cx, cy, rx, ry, c, rot=0.0, hi=0.38, lo=0.32, a=1.0):
    """Shaded ellipse: radial gradient with an offset specular side."""
    ell(ctx, cx, cy, rx, ry, rot)
    r = max(rx, ry)
    ctx.set_source(radgrad(cx, cy, r * 1.05, 0, [(0, lit(c, hi), a), (0.5, c, a), (1, dk(c, lo), a)], cx - rx * 0.32, cy - ry * 0.4))
    ctx.set_source(radgrad(cx, cy, r * 1.1, 0, [(0, dk(c, lo), a), (0.55, c, a), (1, lit(c, hi), a)], cx - rx * 0.3, cy - ry * 0.38))
    ctx.fill()


def poly(ctx, pts, close=True):
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    if close:
        ctx.close_path()


def stroke_line(ctx, pts, c, w, a=1.0, cap=cairo.LINE_CAP_ROUND):
    ctx.set_line_width(w)
    ctx.set_line_cap(cap)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    setc(ctx, c, a)
    poly(ctx, pts, close=False)
    ctx.stroke()


def glow(ctx, x, y, r, c, a=0.4):
    ctx.set_source(radgrad(x, y, 0, r, [(0, c, a), (0.5, c, a * 0.35), (1, c, 0.0)]))
    ctx.arc(x, y, r, 0, TAU)
    ctx.fill()


def sparkle(ctx, x, y, r, c=(1.0, 0.97, 0.82), a=0.9):
    pts = []
    for i in range(8):
        rr = r if i % 2 == 0 else r * 0.22
        ang = i * math.pi / 4 - math.pi / 2
        pts.append((x + math.cos(ang) * rr, y + math.sin(ang) * rr))
    poly(ctx, pts)
    fillp(ctx, c, a)


def sh_ground(ctx, rx, a=0.3, dx=0.0):
    draw_grounded_contact_shadow(ctx, dx, 0, rx, a)


def steam(ctx, x, y, t, h=42.0, n=9, spread=6.0, a=0.5, c=(0.97, 0.97, 1.0)):
    """Soft rising puffs; seamless loop with period 1/0.3 s."""
    for k in range(n):
        ph = (t * 0.3 + k / n) % 1.0
        px = x + ((k % 3) - 1) * spread * 0.8 + math.sin(ph * TAU * 1.2 + k) * spread
        py = y - ph * h
        al = math.sin(math.pi * ph) ** 1.2 * a
        ball(ctx, px, py, 3.0 + ph * 5.0, 3.5 + ph * 5.5, c, hi=0.0, lo=0.08, a=al)


@contextlib.contextmanager
def placed(ctx, x, y, scale=1.0, facing=1):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale * facing, scale)
    try:
        yield
    finally:
        ctx.restore()


def leaf_path(ctx, length, width, bend=0.0):
    """Leaf pointing along -y from the origin; `bend` curls the tip sideways."""
    ctx.move_to(0, 0)
    ctx.curve_to(width, -length * 0.25, width * 0.85 + bend, -length * 0.8, bend, -length)
    ctx.curve_to(-width * 0.85 + bend, -length * 0.8, -width, -length * 0.25, 0, 0)
    ctx.close_path()


def leaf(ctx, length, width, c, bend=0.0, vein=True):
    leaf_path(ctx, length, width, bend)
    ctx.set_source(lingrad(-width, 0, width, 0, [(0, lit(c, 0.18)), (1, dk(c, 0.28))]))
    ctx.fill()
    if vein:
        stroke_line(ctx, [(0, -length * 0.08), (bend * 0.5, -length * 0.55), (bend, -length * 0.92)], lit(c, 0.45), max(1.0, width * 0.07), 0.55)


# --------------------------------------------------------------------------- registration
def item(name, kind, size, anchor="ground", params=None, tags=(), desc=""):
    """Register LIBRARY + style_dna component `prop.<name>` (wrapper centres the bounding box)."""
    full = "prop." + name
    params = dict(params or {})

    def deco(fn):
        LIBRARY[full] = {"fn": fn, "kind": kind, "params": dict(params, t=0.0, scale=1.0), "tags": list(tags),
                         "desc": desc, "anchor": anchor, "size": tuple(size)}
        dy = size[1] * 0.5 if anchor == "ground" else 0.0

        def centred(ctx, x, y, **kw):
            fn(ctx, x, y + dy * kw.get("scale", 1.0), **kw)

        box_wh = (int(size[0] + 60), int(size[1] + 60))
        sd.register_component(full, layer="prop", box=box_wh, tags=tuple(tags),
                              sample_kwargs=dict(params, t=0.7))(centred)
        return fn
    return deco


def pal(name):
    return rgb(PALETTE[name])


PALETTE = {
    "navy": "#1e293b", "slate": "#5b687a", "steel": "#6c7a90", "mist": "#afb5b9", "snow": "#e2e8f0",
    "paper": "#fef3c7", "cream": "#f9edc8", "gold": "#fbbf24", "amber": "#f59e0b", "ochre": "#d58a1b",
    "wood": "#b27044", "walnut": "#93553a", "bark": "#68493d", "coffee": "#523329", "tan": "#d9a27a",
    "skin": "#f2c6a0", "teal": "#22b89b", "forest": "#318570", "deep_teal": "#0d4a42", "mint": "#d1fae5",
    "sky": "#38bdf8", "blue": "#3b83ba", "ocean": "#0f9eb8", "ice": "#7dd3fc", "violet": "#a855f7",
    "plum": "#704274", "grape": "#5b21b6", "pink": "#f472b6", "rose": "#fb7185", "berry": "#c44555",
    "coral": "#ff6b8b", "lime": "#a3e635", "green": "#10b981", "terracotta": "#d1884d", "night": "#1e1b3a",
}


# =========================================================================== DAILY LIFE
@item("coffee_mug_steam", "daily", (70, 110), "ground", {"color": "#3b83ba"}, ("table", "warm", "steam", "cafe"),
      "Mug kopi di meja dengan uap tipis yang naik terus-menerus.")
def draw_coffee_mug_steam(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, PALETTE["blue"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 32, 0.3)
        ctx.set_line_width(7)
        ctx.arc(22, -27, 11, -1.5, 1.5)
        setc(ctx, dk(c, 0.18))
        ctx.stroke()
        box(ctx, -24, -52, 46, 52, 11, c, horiz=True)
        ell(ctx, -1, -52, 23, 6.5)
        fillp(ctx, lit(c, 0.38))
        ell(ctx, -1, -51.5, 19.5, 4.6)
        ctx.set_source(lingrad(-20, -56, 18, -47, [(0, pal("coffee")), (1, dk(pal("coffee"), 0.3))]))
        ctx.fill()
        ell(ctx, -8, -52.5, 6, 1.4, -0.1)
        fillp(ctx, lit(pal("tan"), 0.3), 0.5)
        rrect(ctx, -17, -44, 5, 30, 2.5)
        fillp(ctx, lit(c, 0.5), 0.35)
        steam(ctx, -1, -58, t, h=46)


@item("tea_cup_saucer", "daily", (90, 100), "ground", {"color": "#f472b6"}, ("table", "steam", "cafe"),
      "Cangkir teh dengan tatakan dan uap lembut.")
def draw_tea_cup_saucer(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, PALETTE["rose"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 44, 0.3)
        ell(ctx, 0, -5, 42, 9)
        ctx.set_source(lingrad(-42, 0, 42, 0, [(0, lit(pal("cream"), 0.2)), (1, dk(pal("cream"), 0.2))]))
        ctx.fill()
        ell(ctx, 0, -7, 22, 4.5)
        fillp(ctx, dk(pal("cream"), 0.12))
        ctx.set_line_width(6)
        ctx.arc(26, -30, 9, -1.4, 1.5)
        setc(ctx, pal("cream"))
        ctx.stroke()
        ctx.move_to(-32, -48)
        ctx.curve_to(-32, -14, -18, -8, 0, -8)
        ctx.curve_to(18, -8, 32, -14, 32, -48)
        ctx.close_path()
        ctx.set_source(lingrad(-32, 0, 32, 0, [(0, lit(pal("cream"), 0.3)), (1, dk(pal("cream"), 0.22))]))
        ctx.fill()
        ctx.move_to(-31, -34)
        ctx.curve_to(-20, -28, 20, -28, 31, -34)
        ctx.line_to(30, -26)
        ctx.curve_to(18, -19, -18, -19, -30, -26)
        ctx.close_path()
        fillp(ctx, c, 0.9)
        ell(ctx, 0, -48, 32, 7)
        fillp(ctx, lit(pal("cream"), 0.45))
        ell(ctx, 0, -47.5, 28, 5.2)
        ctx.set_source(lingrad(-28, -50, 28, -44, [(0, pal("amber")), (1, dk(pal("ochre"), 0.2))]))
        ctx.fill()
        stroke_line(ctx, [(10, -47), (18, -58 + wob(t, 3) * 1.5), (22, -62)], lit(pal("snow"), 0.2), 1.2, 0.8)
        steam(ctx, 0, -52, t + 0.4, h=40, n=6, spread=5)


@item("laptop_open", "daily", (150, 110), "ground", {"state": "typing"}, ("desk", "tech", "screen", "work"),
      "Laptop terbuka; state idle/typing/notification mengubah isi dan cahaya layar.")
def draw_laptop_open(ctx, x, y, t=0.0, scale=1.0, color=None, state="idle", **kw):
    state = state or "idle"
    c = rgb(color, PALETTE["steel"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 76, 0.3)
        sw, sh_ = 112, 74
        flick = 0.97 + 0.03 * wob(t, 0.13)
        glow(ctx, 0, -48, 98, pal("ice"), 0.20 * flick)
        box(ctx, -64, -sh_ - 14, 128, sh_ + 10, 7, c, horiz=False)
        rrect(ctx, -sw / 2, -sh_ - 10, sw, sh_ - 6, 3)
        base = {"idle": "#0f9eb8", "typing": "#1e3a5f", "notification": "#0f7094"}.get(state, "#0f9eb8")
        ctx.set_source(lingrad(0, -sh_ - 10, 0, -16, [(0, lit(rgb(base), 0.18)), (1, dk(rgb(base), 0.2))]))
        ctx.fill()
        ctx.save()
        rrect(ctx, -sw / 2, -sh_ - 10, sw, sh_ - 6, 3)
        ctx.clip()
        if state == "typing":
            n = 6
            for i in range(n):
                full = 70 - (i * 9) % 34
                prog = clamp((t * 1.8 - i * 0.9) % (n * 1.4) / 1.3)
                ln = full * min(1.0, prog)
                rrect(ctx, -sw / 2 + 8, -sh_ - 2 + i * 9.5, max(0.1, ln), 4, 2)
                fillp(ctx, pal("ice") if i % 3 else pal("gold"), 0.85)
            if int(t * 2.4) % 2 == 0:
                rrect(ctx, -sw / 2 + 10 + 30, -sh_ - 2 + 3 * 9.5, 2.5, 5, 1)
                fillp(ctx, WHITE, 0.9)
        elif state == "notification":
            pulse = 0.5 + 0.5 * wob(t, 1.2)
            rrect(ctx, -sw / 2 + 12, -sh_ + 6, sw - 24, 24, 6)
            fillp(ctx, pal("paper"), 0.92)
            ball(ctx, -sw / 2 + 25, -sh_ + 18, 6, 6, pal("coral"))
            rrect(ctx, -sw / 2 + 36, -sh_ + 12, 40, 4, 2)
            fillp(ctx, dk(pal("slate"), 0.1), 0.8)
            rrect(ctx, -sw / 2 + 36, -sh_ + 20, 28, 3.5, 1.7)
            fillp(ctx, pal("mist"), 0.9)
            ball(ctx, sw / 2 - 10, -sh_ + 3, 6.5 + pulse * 1.5, 6.5 + pulse * 1.5, pal("coral"))
        else:
            ball(ctx, 0, -sh_ * 0.5 - 6 + wob(t, 4) * 2, 14, 14, pal("gold"), a=0.9)
            for i in range(3):
                rrect(ctx, -sw / 2 + 10, -22 - i * 7, 20 + i * 14, 3.5, 1.7)
                fillp(ctx, pal("ice"), 0.45)
        ctx.restore()
        ctx.move_to(-70, -9)
        ctx.line_to(70, -9)
        ctx.line_to(78, 0)
        ctx.line_to(-78, 0)
        ctx.close_path()
        vfill(ctx, c, -9, 0, 0.3, 0.18)
        ctx.move_to(-68, -9)
        ctx.line_to(68, -9)
        ctx.line_to(66, -12)
        ctx.line_to(-66, -12)
        ctx.close_path()
        fillp(ctx, dk(c, 0.3))
        for r_ in range(2):
            for k in range(11):
                rrect(ctx, -56 + k * 10.2 + r_ * 1.5, -11.2 + r_ * 4.2, 7, 2.2, 1)
                fillp(ctx, lit(c, 0.35), 0.8)
        ell(ctx, 0, -2.5, 9, 1.6)
        fillp(ctx, dk(c, 0.2), 0.8)


@item("smartphone_handheld", "daily", (80, 150), "centre", {"state": "notification"}, ("handheld", "tech", "screen"),
      "Smartphone dipegang tangan; state idle/chat/notification mengubah layar.")
def draw_smartphone_handheld(ctx, x, y, t=0.0, scale=1.0, color=None, state="idle", **kw):
    state = state or "idle"
    c = rgb(color, PALETTE["navy"])
    skin = pal("skin")
    with placed(ctx, x, y, scale):
        ctx.save()
        ctx.rotate(0.06 * wob(t, 5))
        glow(ctx, 0, -14, 70, pal("ice"), 0.16)
        ball(ctx, 6, 60, 26, 32, skin, hi=0.18, lo=0.2)
        box(ctx, -30, -64, 60, 118, 11, c, horiz=False)
        rrect(ctx, -26, -58, 52, 106, 7)
        ctx.set_source(lingrad(0, -58, 0, 48, [(0, rgb("#1d4f7a")), (1, rgb("#0f9eb8"))]))
        ctx.fill()
        ctx.save()
        rrect(ctx, -26, -58, 52, 106, 7)
        ctx.clip()
        if state == "chat":
            for i in range(5):
                right = i % 2 == 0
                w_ = 22 + (i * 7) % 14
                bx = 20 - w_ if right else -20
                rrect(ctx, bx, -44 + i * 17, w_, 11, 5.5)
                fillp(ctx, pal("paper") if right else pal("gold"), 0.9)
        elif state == "notification":
            drop = smooth((t % 3.0) / 0.4) if t % 3.0 < 0.4 else 1.0
            rrect(ctx, -22, -62 + 24 * drop, 44, 17, 6)
            fillp(ctx, pal("paper"), 0.95)
            ball(ctx, -14, -53 + 24 * drop, 4.2, 4.2, pal("coral"))
            rrect(ctx, -6, -56 + 24 * drop, 22, 3, 1.5)
            fillp(ctx, pal("slate"), 0.8)
            ball(ctx, 0, 10, 12, 12, pal("gold"), a=0.55)
        else:
            for i in range(3):
                for j in range(3):
                    rrect(ctx, -18 + j * 13, -26 + i * 16, 10, 10, 3)
                    fillp(ctx, [pal("gold"), pal("coral"), pal("ice")][(i + j) % 3], 0.8)
        ctx.restore()
        rrect(ctx, -9, -62, 18, 3.5, 1.7)
        fillp(ctx, dk(c, 0.4))
        for k, fx in enumerate((-22, -10, 2, 14)):
            ball(ctx, fx - 2, 55 - abs(k - 1.5) * 1.0, 8.5, 12, skin, hi=0.15, lo=0.16)
        ball(ctx, -30, 12, 8, 16, skin, rot=-0.25, hi=0.15, lo=0.18)
        ctx.restore()


@item("desk_lamp", "daily", (100, 150), "ground", {"state": "on"}, ("desk", "light", "warm"),
      "Lampu meja berlengan dengan kerucut cahaya hangat; state on/off.")
def draw_desk_lamp(ctx, x, y, t=0.0, scale=1.0, color=None, state="on", **kw):
    c = rgb(color, PALETTE["teal"])
    on = state != "off"
    flick = 0.94 + 0.06 * math.sin(t * 17) * math.sin(t * 3.1)
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 32, 0.3)
        if on:
            ctx.move_to(-22, -114)
            ctx.line_to(-72, 0)
            ctx.line_to(58, 0)
            ctx.line_to(30, -114)
            ctx.close_path()
            ctx.set_source(lingrad(0, -112, 0, 0, [(0, pal("gold"), 0.32 * flick), (1, pal("gold"), 0.0)]))
            ctx.fill()
        ball(ctx, 0, -5, 30, 7, dk(c, 0.15), hi=0.3)
        box(ctx, -4, -9, 8, 6, 2, c, rim=False)
        stroke_line(ctx, [(0, -8), (-16, -52), (14, -96)], dk(c, 0.1), 5)
        stroke_line(ctx, [(0, -8), (-16, -52), (14, -96)], lit(c, 0.35), 1.2, 0.5)
        ball(ctx, -16, -52, 4.5, 4.5, lit(c, 0.1))
        ball(ctx, 14, -96, 4.5, 4.5, lit(c, 0.1))
        ctx.save()
        ctx.translate(18, -100)
        ctx.rotate(0.55)
        ctx.move_to(-10, 0)
        ctx.line_to(10, 0)
        ctx.line_to(22, 26)
        ctx.line_to(-22, 26)
        ctx.close_path()
        hfill(ctx, c, -22, 22, 0.25, 0.28)
        ell(ctx, 0, 26, 22, 4.5)
        fillp(ctx, pal("paper") if on else dk(c, 0.3), 0.95 * (flick if on else 1))
        ctx.restore()


@item("potted_monstera", "daily", (130, 160), "ground", {"color": "#318570"}, ("plant", "room", "green"),
      "Monstera berdaun lebar dalam pot terakota, daun bergoyang pelan.")
def draw_potted_monstera(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, PALETTE["forest"])
    pot = pal("terracotta")
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 36, 0.32)
        for i, (ang, ln, wd, ph) in enumerate([(-1.0, 70, 24, 0.0), (1.05, 74, 25, 0.3), (-0.5, 92, 28, 0.6), (0.5, 96, 28, 0.9),
                                               (0.0, 112, 30, 0.2), (-1.4, 52, 20, 0.5), (1.4, 54, 20, 0.7)]):
            ctx.save()
            ctx.translate(0, -34)
            ctx.rotate(ang + 0.05 * wob(t, 4.0, ph))
            stroke_line(ctx, [(0, 0), (0, -ln * 0.3)], dk(c, 0.2), 3)
            ctx.translate(0, -ln * 0.28)
            leaf(ctx, ln * 0.72, wd, mix(c, pal("teal"), 0.3 * (i % 3) / 2), bend=3 * (-1) ** i)
            for s in (-1, 1):
                ctx.move_to(s * wd * 0.35, -ln * 0.3)
                ctx.line_to(s * wd * 0.9, -ln * 0.28)
                ctx.line_to(s * wd * 0.45, -ln * 0.22)
                ctx.close_path()
                setc(ctx, dk(c, 0.3), 0.55)
                ctx.fill()
            ctx.restore()
        ctx.move_to(-27, -40)
        ctx.line_to(27, -40)
        ctx.line_to(20, 0)
        ctx.line_to(-20, 0)
        ctx.close_path()
        hfill(ctx, pot, -27, 27, 0.2, 0.3)
        box(ctx, -31, -48, 62, 12, 4, pot, hi=0.28, lo=0.2)
        ell(ctx, 0, -45, 25, 3.2)
        fillp(ctx, dk(pal("coffee"), 0.1))


@item("succulent_pot", "daily", (80, 80), "ground", {"color": "#22b89b"}, ("plant", "desk", "green"),
      "Sukulen mungil berdaun roset dalam pot kecil.")
def draw_succulent_pot(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, PALETTE["teal"])
    pot = rgb(PALETTE["snow"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 26, 0.3)
        for ring, (n, ln, ay) in enumerate([(7, 28, -34), (6, 22, -36), (5, 16, -38)]):
            for i in range(n):
                a = TAU * (i + ring * 0.5) / n
                lx = math.cos(a) * (14 - ring * 4)
                ctx.save()
                ctx.translate(lx, ay + math.sin(a) * 3 * (ring == 0))
                ctx.rotate(math.sin(a) * (1.1 - ring * 0.3) + 0.03 * wob(t, 3.5, i / n))
                leaf(ctx, ln, 6.5, lit(c, ring * 0.12) if math.sin(a) > -0.2 else dk(c, 0.15), vein=False)
                ctx.restore()
        ball(ctx, 0, -40, 4, 4, lit(pal("coral"), 0.1))
        ctx.move_to(-20, -32)
        ctx.line_to(20, -32)
        ctx.line_to(15, 0)
        ctx.line_to(-15, 0)
        ctx.close_path()
        hfill(ctx, pot, -20, 20, 0.0, 0.22)
        box(ctx, -22, -36, 44, 9, 4, pot, hi=0.0, lo=0.15)


@item("stacked_books", "daily", (110, 90), "ground", {"color": "#c44555"}, ("study", "table", "library"),
      "Tumpukan empat buku warna-warni yang sedikit miring.")
def draw_stacked_books(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    cols = [rgb(color, PALETTE["berry"]), pal("blue"), pal("amber"), pal("forest")]
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 58, 0.32)
        yy = 0
        for i, (w, h, dx) in enumerate([(104, 22, 0), (92, 18, 8), (84, 20, -6), (70, 16, 5)]):
            yy -= h
            box(ctx, -w / 2 + dx, yy, w, h, 4, cols[i], horiz=False)
            rrect(ctx, -w / 2 + dx + 5, yy + 3.5, w - 12, h - 7, 2)
            fillp(ctx, pal("cream"), 0.95)
            rrect(ctx, -w / 2 + dx + w - 18, yy + 3, 3, h - 6, 1.5)
            fillp(ctx, lit(cols[i], 0.4), 0.75)
        ball(ctx, 6, yy - 4, 8, 4, pal("gold"))


@item("open_notebook_pen", "daily", (130, 70), "ground", {"color": "#fef3c7"}, ("study", "desk", "writing"),
      "Buku catatan terbuka; garis tulisan muncul perlahan oleh pena yang bergerak.")
def draw_open_notebook_pen(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    pg = rgb(color, PALETTE["paper"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 70, 0.3)
        ctx.move_to(-66, -4)
        ctx.line_to(0, 0)
        ctx.line_to(0, -42)
        ctx.line_to(-62, -46)
        ctx.close_path()
        hfill(ctx, pg, -66, 0, 0.12, 0.12)
        ctx.move_to(66, -4)
        ctx.line_to(0, 0)
        ctx.line_to(0, -42)
        ctx.line_to(62, -46)
        ctx.close_path()
        hfill(ctx, pg, 66, 0, 0.12, 0.2)
        ctx.move_to(-66, -4)
        ctx.line_to(0, 0)
        ctx.line_to(66, -4)
        ctx.line_to(66, 2)
        ctx.line_to(0, 6)
        ctx.line_to(-66, 2)
        ctx.close_path()
        fillp(ctx, pal("blue"))
        k_ = clamp((t % 6.0) / 5.0)
        for i in range(5):
            ln = clamp(k_ * 5 - i) * (44 - (i % 2) * 8)
            yy = -38 + i * 7.5
            ctx.set_line_width(1.8)
            ctx.move_to(-56 + i * 0.8, yy)
            ctx.line_to(-56 + i * 0.8 + ln, yy - 0.3 * i * 0 - ln * 0.02)
            setc(ctx, pal("blue"), 0.6)
            ctx.stroke()
            ctx.move_to(8, yy - 1)
            ctx.line_to(58, yy - 2)
            setc(ctx, pal("mist"), 0.35)
            ctx.stroke()
        tipx = -56 + clamp(k_ * 5 - int(k_ * 5)) * 40
        ctx.save()
        ctx.translate(tipx + 4, -38 + int(min(4, k_ * 5)) * 7.5)
        ctx.rotate(-0.95)
        box(ctx, -2.5, -46, 5, 44, 2.2, pal("coral"), rim=False)
        poly(ctx, [(-2.5, -2), (2.5, -2), (0, 4)])
        fillp(ctx, pal("tan"))
        ctx.restore()


@item("backpack", "daily", (90, 120), "ground", {"color": "#f59e0b"}, ("school", "travel", "bag"),
      "Ransel sekolah dengan kantong depan dan tali bahu.")
def draw_backpack(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, PALETTE["amber"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 46, 0.32)
        stroke_line(ctx, [(-14, -100), (-14, -108), (14, -108), (14, -100)], dk(c, 0.25), 6)
        box(ctx, -42, -102, 84, 102, 22, c, horiz=True)
        box(ctx, -42, -102, 84, 38, 20, lit(c, 0.05), hi=0.25, lo=0.2)
        box(ctx, -30, -50, 60, 40, 9, dk(c, 0.1), hi=0.15, lo=0.25)
        stroke_line(ctx, [(-24, -50), (24, -50)], lit(c, 0.55), 1.4, 0.7)
        ball(ctx, 0, -44, 3, 3.5, pal("gold"))
        box(ctx, -50, -70, 10, 40, 5, dk(c, 0.18), rim=False)
        box(ctx, 40, -70, 10, 40, 5, dk(c, 0.25), rim=False)
        box(ctx, -6, -82, 12, 5, 2.5, pal("snow"), rim=False)


@item("handbag", "daily", (100, 100), "ground", {"color": "#c44555"}, ("fashion", "bag"),
      "Tas tangan dengan pegangan lengkung dan kancing emas.")
def draw_handbag(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, PALETTE["berry"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 46, 0.32)
        ctx.set_line_width(6)
        ctx.arc(0, -62, 26, math.pi, TAU)
        setc(ctx, dk(c, 0.22))
        ctx.stroke()
        ctx.move_to(-44, -62)
        ctx.line_to(44, -62)
        ctx.line_to(38, 0)
        ctx.line_to(-38, 0)
        ctx.close_path()
        hfill(ctx, c, -44, 44, 0.22, 0.28)
        ctx.move_to(-44, -62)
        ctx.line_to(44, -62)
        ctx.line_to(40, -44)
        ctx.curve_to(18, -32, -18, -32, -40, -44)
        ctx.close_path()
        fillp(ctx, lit(c, 0.12), 0.9)
        ball(ctx, 0, -40, 6, 6, pal("gold"))
        rrect(ctx, -36, -58, 72, 3, 1.5)
        fillp(ctx, lit(c, 0.5), 0.4)


@item("umbrella", "daily", (130, 130), "ground", {"state": "open", "color": "#a855f7"}, ("rain", "weather", "accessory"),
      "Payung; state open/closed (atau angka 0..1) mengatur bukaan kanopi.")
def draw_umbrella(ctx, x, y, t=0.0, scale=1.0, color=None, state="open", **kw):
    c = rgb(color, PALETTE["violet"])
    amt = 1.0 if state in (None, "open") else (0.0 if state == "closed" else clamp(float(state)))
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 24, 0.28)
        ctx.save()
        ctx.rotate(0.05 * wob(t, 4.5) * amt + (1 - amt) * 0.22)
        stroke_line(ctx, [(0, 0), (0, -118)], pal("walnut"), 4.5)
        ctx.set_line_width(5)
        ctx.arc(-8, -4, 8, 0, math.pi)
        setc(ctx, pal("walnut"))
        ctx.stroke()
        top = -120
        w = 8 + 62 * amt
        h = 26 + 10 * (1 - amt) * 6 - 4 * amt
        n = 6
        for i in range(n):
            x0 = -w + 2 * w * i / n
            x1 = -w + 2 * w * (i + 1) / n
            xm = (x0 + x1) / 2
            ctx.move_to(0, top - 6)
            ctx.curve_to(x0 * 0.9, top - 6 + h * 0.2, x0, top + h * 0.7, x0, top + h)
            ctx.curve_to(xm, top + h - 8 * amt - 2, xm, top + h - 8 * amt - 2, x1, top + h)
            ctx.curve_to(x1, top + h * 0.7, x1 * 0.9, top - 6 + h * 0.2, 0, top - 6)
            ctx.close_path()
            ctx.set_source(lingrad(x0, 0, x1, 0, [(0, lit(c, 0.12) if i % 2 else lit(pal("snow"), 0.0)), (1, dk(c, 0.2) if i % 2 else dk(pal("snow"), 0.25))]))
            ctx.fill()
        poly(ctx, [(0, top - 12), (-2, top - 5), (2, top - 5)])
        fillp(ctx, pal("gold"))
        ctx.restore()


@item("bicycle", "daily", (190, 110), "ground", {"color": "#0f9eb8", "travel": 0.0}, ("transport", "street", "outdoor"),
      "Sepeda dengan roda berputar; `travel` (px) menggerakkan putaran roda.")
def draw_bicycle(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, **kw):
    c = rgb(color, PALETTE["ocean"])
    ang = (travel if travel is not None else t * 90.0) / 26.0
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 84, 0.3)
        wheels = [(-56, -26), (56, -26)]
        for wx, wy in wheels:
            ell(ctx, wx, wy, 26, 26)
            ctx.set_source(radgrad(wx, wy, 26, 20, [(0, dk(pal("slate"), 0.3)), (1, pal("slate"))]))
            ctx.fill()
            ell(ctx, wx, wy, 22.5, 22.5)
            setc(ctx, pal("mist"), 0.22)
            ctx.fill()
            for k in range(8):
                a = ang + k * TAU / 8
                stroke_line(ctx, [(wx, wy), (wx + math.cos(a) * 22, wy + math.sin(a) * 22)], pal("snow"), 0.9, 0.55)
            ball(ctx, wx, wy, 4, 4, pal("gold"))
        stroke_line(ctx, [(-56, -26), (-8, -62), (34, -60), (56, -26)], dk(c, 0.1), 4.5)
        stroke_line(ctx, [(-56, -26), (-14, -26), (-8, -62)], c, 4.5)
        stroke_line(ctx, [(-14, -26), (34, -60)], lit(c, 0.1), 4.5)
        stroke_line(ctx, [(-8, -62), (-10, -76)], dk(c, 0.2), 3.5)
        box(ctx, -22, -82, 26, 7, 3.5, pal("coffee"), horiz=False)
        stroke_line(ctx, [(34, -60), (40, -80), (50, -82)], dk(c, 0.2), 3.5)
        box(ctx, 44, -86, 14, 5, 2.5, pal("coffee"), rim=False)
        ball(ctx, -14, -26, 9, 9, pal("steel"))
        pa = ang * 0.7
        stroke_line(ctx, [(-14 + math.cos(pa) * 14, -26 + math.sin(pa) * 14), (-14 - math.cos(pa) * 14, -26 - math.sin(pa) * 14)], pal("walnut"), 3)
        box(ctx, -14 + math.cos(pa) * 14 - 6, -26 + math.sin(pa) * 14 - 2, 12, 4, 2, pal("night"), rim=False)
        box(ctx, -14 - math.cos(pa) * 14 - 6, -26 - math.sin(pa) * 14 - 2, 12, 4, 2, pal("night"), rim=False)


@item("wall_poster_frame", "daily", (110, 140), "centre", {"color": "#93553a"}, ("wall", "room", "art"),
      "Poster berbingkai kayu bergambar gunung dan matahari, menempel di dinding.")
def draw_wall_poster_frame(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    fr = rgb(color, PALETTE["walnut"])
    with placed(ctx, x, y, scale):
        ctx.save()
        ctx.rotate(0.012 * wob(t, 6))
        box(ctx, -48, -62, 96, 124, 5, fr, horiz=False)
        rrect(ctx, -41, -55, 82, 110, 2)
        ctx.set_source(lingrad(0, -55, 0, 55, [(0, rgb("#f2c6a0")), (0.6, rgb("#f59e0b")), (1, rgb("#d1884d"))]))
        ctx.fill()
        ctx.save()
        rrect(ctx, -41, -55, 82, 110, 2)
        ctx.clip()
        ball(ctx, 12, -18, 15, 15, pal("paper"))
        poly(ctx, [(-45, 32), (-20, -6), (4, 32)])
        fillp(ctx, rgb("#5e3767"))
        poly(ctx, [(-10, 40), (22, -2), (50, 40)])
        fillp(ctx, rgb("#4d315e"))
        poly(ctx, [(-45, 40), (-26, 22), (-6, 34), (20, 24), (50, 38), (50, 60), (-45, 60)])
        fillp(ctx, rgb("#3b2852"))
        poly(ctx, [(-20, -6), (-26, 4), (-14, 4)])
        fillp(ctx, pal("snow"), 0.9)
        ctx.restore()
        ctx.restore()


@item("alarm_clock", "daily", (84, 90), "ground", {"state": "ring", "color": "#c44555"}, ("bedroom", "time", "morning"),
      "Jam weker berlonceng; state ring membuatnya bergetar, state idle diam.")
def draw_alarm_clock(ctx, x, y, t=0.0, scale=1.0, color=None, state="idle", **kw):
    c = rgb(color, PALETTE["berry"])
    ring = state == "ring"
    jx = math.sin(t * 60) * 1.4 if ring else 0.0
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 34, 0.3)
        ctx.translate(jx, 0)
        stroke_line(ctx, [(-24, -6), (-30, 0)], dk(c, 0.3), 4)
        stroke_line(ctx, [(24, -6), (30, 0)], dk(c, 0.3), 4)
        ctx.save()
        ctx.translate(0, -43)
        for s in (-1, 1):
            ctx.save()
            ctx.rotate(s * (0.75 + (0.05 * math.sin(t * 60) if ring else 0)))
            ball(ctx, 0, -42, 14, 9, pal("gold"), rot=0)
            ctx.restore()
        ctx.restore()
        ball(ctx, 0, -40, 34, 34, c)
        ball(ctx, 0, -40, 26, 26, pal("cream"), hi=0.18, lo=0.14)
        for k in range(12):
            a = k * TAU / 12
            r1, r2 = (21, 24.5) if k % 3 == 0 else (22.5, 24.5)
            stroke_line(ctx, [(math.cos(a) * r1, -40 + math.sin(a) * r1), (math.cos(a) * r2, -40 + math.sin(a) * r2)], pal("slate"), 1.4 if k % 3 == 0 else 0.9)
        hm = (t * 0.1) % 1.0 if not ring else 0.0
        stroke_line(ctx, [(0, -40), (math.cos(-math.pi / 2 + hm * TAU * 0.4) * 11, -40 + math.sin(-math.pi / 2 + hm * TAU * 0.4) * 11)], pal("night"), 3)
        stroke_line(ctx, [(0, -40), (math.cos(-math.pi / 2 + 1.2) * 18, -40 + math.sin(-math.pi / 2 + 1.2) * 18)], pal("night"), 2)
        sa = -math.pi / 2 + t * TAU / 4.0
        stroke_line(ctx, [(0, -40), (math.cos(sa) * 21, -40 + math.sin(sa) * 21)], pal("coral"), 1.1)
        ball(ctx, 0, -40, 2.6, 2.6, pal("gold"))


@item("headphones", "daily", (100, 100), "centre", {"color": "#a855f7"}, ("music", "audio", "tech"),
      "Headphone over-ear dengan bantalan empuk dan lampu kecil berdenyut.")
def draw_headphones(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, PALETTE["violet"])
    with placed(ctx, x, y, scale):
        ctx.set_line_width(9)
        ctx.arc(0, 4, 38, math.pi * 1.02, math.pi * 1.98)
        setc(ctx, dk(c, 0.15))
        ctx.stroke()
        ctx.set_line_width(2.5)
        ctx.arc(0, 4, 38, math.pi * 1.1, math.pi * 1.7)
        setc(ctx, lit(c, 0.5), 0.5)
        ctx.stroke()
        for s in (-1, 1):
            ball(ctx, s * 38, 14, 17, 25, dk(c, 0.1))
            ball(ctx, s * 38 + s * 5, 14, 10, 18, lit(pal("snow"), 0.0), hi=0.0, lo=0.25)
            ball(ctx, s * 36, 14, 7, 11, c)
        pulse = 0.55 + 0.45 * wob(t, 1.5)
        ball(ctx, -36, 30, 2.2 + pulse, 2.2 + pulse, pal("lime"), a=0.6 + 0.4 * pulse)
        glow(ctx, -36, 30, 10, pal("lime"), 0.25 * pulse)


@item("water_bottle", "daily", (44, 120), "ground", {"color": "#38bdf8"}, ("sport", "health", "table"),
      "Botol minum olahraga dengan label dan permukaan air berkilau.")
def draw_water_bottle(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, PALETTE["sky"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 26, 0.3)
        box(ctx, -9, -118, 18, 12, 4, pal("night"), hi=0.4, lo=0.1)
        box(ctx, -16, -108, 32, 108, 13, lit(c, 0.2), hi=0.35, lo=0.15)
        lvl = -80 + 2.2 * wob(t, 3.0)
        rrect(ctx, -14, lvl, 28, -2 - lvl, 11)
        ctx.set_source(lingrad(0, lvl, 0, 0, [(0, lit(c, 0.05), 0.9), (1, dk(c, 0.2), 0.95)]))
        ctx.fill()
        ell(ctx, 0, lvl, 14, 2.5)
        fillp(ctx, lit(c, 0.55), 0.8)
        rrect(ctx, -16, -64, 32, 28, 3)
        fillp(ctx, pal("paper"), 0.92)
        ball(ctx, 0, -50, 7, 7, pal("coral"))
        rrect(ctx, -8, -100, 3.5, 90, 1.7)
        fillp(ctx, WHITE, 0.3)


@item("sneakers_pair", "daily", (130, 60), "ground", {"color": "#c44555"}, ("fashion", "shoes", "sport"),
      "Sepasang sepatu sneaker dengan sol putih, tali, dan ujung berwarna.")
def draw_sneakers_pair(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, PALETTE["berry"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 70, 0.32)
        for k, (dx, dy, fl) in enumerate([(-34, -2, 1), (30, 0, -1)]):
            ctx.save()
            ctx.translate(dx, dy)
            ctx.scale(fl, 1)
            ctx.move_to(-32, -10)
            ctx.curve_to(-32, -34, -18, -44, -6, -42)
            ctx.curve_to(4, -30, 16, -22, 26, -18)
            ctx.curve_to(36, -16, 38, -4, 36, -2)
            ctx.line_to(-32, -2)
            ctx.close_path()
            hfill(ctx, c if k == 0 else lit(c, 0.05), -32, 38, 0.22, 0.26)
            ctx.move_to(14, -22)
            ctx.curve_to(26, -18, 36, -14, 36, -6)
            ctx.line_to(20, -6)
            ctx.close_path()
            fillp(ctx, pal("snow"), 0.95)
            box(ctx, -34, -9, 74, 9, 4.5, pal("snow"), hi=0.0, lo=0.18)
            for i in range(3):
                stroke_line(ctx, [(-2 + i * 6, -40 + i * 4), (4 + i * 6, -36 + i * 4)], pal("snow"), 1.8, 0.9)
            ball(ctx, -16, -26, 5, 8, lit(c, 0.2), a=0.5)
            ctx.restore()


@item("guitar_acoustic", "daily", (80, 180), "ground", {"color": "#d58a1b", "tilt": 0.08}, ("music", "instrument", "cafe"),
      "Gitar akustik bersandar; senar bergetar halus saat state=strum.")
def draw_guitar_acoustic(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, tilt=0.08, **kw):
    c = rgb(color, PALETTE["ochre"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 34, 0.3)
        ctx.save()
        ctx.rotate(tilt)
        ball(ctx, 0, -28, 30, 28, c)
        ball(ctx, 0, -66, 22, 24, c)
        ell(ctx, 0, -50, 16, 14)
        ell(ctx, 0, -50, 15, 13)
        fillp(ctx, dk(c, 0.1))
        ball(ctx, 0, -46, 9.5, 9.5, dk(pal("coffee"), 0.5), hi=0.0, lo=0.0)
        ball(ctx, 0, -46, 11.5, 11.5, pal("gold"), hi=0.0, lo=0.0, a=0.0)
        box(ctx, -4.5, -146, 9, 82, 3, pal("coffee"), rim=False)
        box(ctx, -8, -168, 16, 26, 5, dk(pal("coffee"), 0.2))
        box(ctx, -17, -24, 34, 5, 2.5, dk(pal("coffee"), 0.2), rim=False)
        amp = (1.0 if state == "strum" else 0.0) * math.exp(-((t % 2.0) * 2.4)) * 1.4
        for k in range(4):
            sx = -2.2 + k * 1.5
            ctx.set_line_width(0.8)
            ctx.move_to(sx, -24)
            ctx.curve_to(sx + amp * math.sin(t * 90 + k), -64, sx - amp * math.sin(t * 90 + k), -110, sx, -152)
            setc(ctx, pal("snow"), 0.75)
            ctx.stroke()
        stroke_line(ctx, [(-14, -34), (-10, -66)], lit(c, 0.5), 2, 0.4)
        ctx.restore()


@item("camera_retro", "daily", (110, 80), "ground", {"state": "idle", "color": "#6c7a90"}, ("photo", "retro", "travel"),
      "Kamera retro dengan lensa berlapis; state flash membuat lampu kilat menyala.")
def draw_camera_retro(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, PALETTE["steel"])
    leather = pal("night")
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 56, 0.3)
        box(ctx, -52, -66, 104, 66, 10, lit(c, 0.25), horiz=False)
        box(ctx, -52, -44, 104, 44, 8, leather, hi=0.4, lo=0.1, rim=False)
        box(ctx, -52, -66, 104, 12, 6, c, horiz=False)
        box(ctx, 16, -78, 24, 14, 4, c)
        box(ctx, -40, -76, 18, 12, 3, dk(c, 0.1))
        box(ctx, -8, -73, 18, 8, 3, pal("gold"))
        ball(ctx, 0, -34, 27, 27, dk(c, 0.3))
        ball(ctx, 0, -34, 21, 21, pal("night"), hi=0.5, lo=0.1)
        ball(ctx, 0, -34, 14, 14, rgb("#1d4f7a"), hi=0.5)
        ball(ctx, -4, -38, 4.5, 4, WHITE, hi=0.0, lo=0.0, a=0.55)
        ell(ctx, 0, -34, 24.5, 24.5)
        ctx.set_line_width(1.2)
        setc(ctx, lit(c, 0.5), 0.5)
        ctx.stroke()
        if state == "flash":
            f = max(0.0, math.sin(t * 12) ** 3)
            glow(ctx, -30, -74, 36, pal("paper"), 0.6 * f)
        ball(ctx, -33, -52 + 0, 5, 5, pal("paper") if state != "flash" else lit(pal("paper"), 0.5))


@item("gift_box_ribbon", "daily", (96, 100), "ground", {"color": "#f472b6"}, ("celebration", "birthday", "reward"),
      "Kotak kado dengan pita silang dan simpul yang bergoyang halus.")
def draw_gift_box_ribbon(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, PALETTE["pink"])
    rb = pal("gold")
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 52, 0.32)
        box(ctx, -40, -66, 80, 66, 5, c, horiz=True)
        box(ctx, -45, -84, 90, 24, 5, lit(c, 0.06), hi=0.25, lo=0.18)
        box(ctx, -7, -66, 14, 66, 0, rb, rim=False)
        box(ctx, -7, -84, 14, 24, 0, lit(rb, 0.05), rim=False)
        sw = wob(t, 2.4) * 0.08
        for s in (-1, 1):
            ctx.save()
            ctx.translate(0, -88)
            ctx.rotate(s * (0.55 + sw))
            ball(ctx, 0, -14, 10, 17, rb, rot=0)
            ctx.restore()
        ball(ctx, 0, -88, 7, 6, lit(rb, 0.05))


@item("letter_envelope", "daily", (100, 90), "ground", {"state": "sealed", "color": "#fef3c7"}, ("mail", "message", "story"),
      "Surat dalam amplop; state sealed (tersegel lilin) atau open (surat menyembul).")
def draw_letter_envelope(ctx, x, y, t=0.0, scale=1.0, color=None, state="sealed", **kw):
    c = rgb(color, PALETTE["paper"])
    op = state == "open"
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 50, 0.28)
        bob = 1.5 * wob(t, 3.0)
        if op:
            box(ctx, -34, -78 + bob, 68, 64, 3, WHITE, hi=0.0, lo=0.1)
            for i in range(4):
                stroke_line(ctx, [(-24, -64 + i * 10 + bob), (24 - (i % 2) * 8, -64 + i * 10 + bob)], pal("mist"), 1.6, 0.7)
        box(ctx, -46, -62, 92, 62, 5, c, horiz=False)
        if op:
            poly(ctx, [(-46, -62), (0, -96), (46, -62)])
            fillp(ctx, dk(c, 0.15))
        poly(ctx, [(-46, 0), (0, -34), (46, 0)])
        fillp(ctx, lit(c, 0.04), 0.0)
        poly(ctx, [(-46, -62), (0, -28), (46, -62)] if not op else [(-46, 0), (-6, -30), (-46, -56)])
        ctx.set_source(lingrad(0, -62, 0, -28, [(0, dk(c, 0.04)), (1, dk(c, 0.2))]))
        ctx.fill()
        if op:
            poly(ctx, [(46, 0), (6, -30), (46, -56)])
            fillp(ctx, dk(c, 0.12))
            poly(ctx, [(-46, 0), (0, -30), (46, 0)])
            fillp(ctx, lit(c, 0.02))
        else:
            ball(ctx, 0, -28, 9, 9, pal("berry"))
            ball(ctx, 0, -28, 5, 5, lit(pal("berry"), 0.2), hi=0.1)


@item("photo_frame", "daily", (80, 100), "ground", {"color": "#b27044"}, ("memory", "room", "table"),
      "Bingkai foto berdiri di meja dengan siluet dua sahabat dalam foto.")
def draw_photo_frame(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    fr = rgb(color, PALETTE["wood"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 38, 0.3)
        poly(ctx, [(10, -10), (30, -4), (24, 0), (4, 0)])
        fillp(ctx, dk(fr, 0.3))
        box(ctx, -34, -94, 68, 90, 5, fr, horiz=False)
        rrect(ctx, -27, -87, 54, 76, 2)
        ctx.set_source(lingrad(0, -87, 0, -11, [(0, pal("ice")), (1, pal("paper"))]))
        ctx.fill()
        ctx.save()
        rrect(ctx, -27, -87, 54, 76, 2)
        ctx.clip()
        ball(ctx, -9, -52, 8, 8, pal("skin"))
        ball(ctx, 11, -48, 7, 7, pal("skin"))
        ball(ctx, -9, -26, 15, 20, pal("coral"))
        ball(ctx, 11, -24, 13, 18, pal("forest"))
        poly(ctx, [(-27, -20), (-10, -36), (4, -20), (27, -30), (27, -11), (-27, -11)])
        fillp(ctx, pal("green"), 0.55)
        ctx.restore()
        shine = clamp(math.sin(t * 0.8))
        if shine > 0.0:
            sparkle(ctx, 20, -78, 4 + 3 * shine, a=0.6 * shine)


@item("candle_flame", "daily", (50, 110), "ground", {"color": "#fef3c7"}, ("light", "cozy", "ritual"),
      "Lilin dengan nyala api yang berkedip lembut dan cahaya hangat.")
def draw_candle_flame(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, PALETTE["paper"])
    f = 1.0 + 0.10 * math.sin(t * 9.0) + 0.06 * math.sin(t * 23.0 + 1)
    sway = 2.0 * math.sin(t * 4.1) + math.sin(t * 11.0)
    with placed(ctx, x, y, scale):
        glow(ctx, 0, -76, 64 * f, pal("gold"), 0.28)
        sh_ground(ctx, 26, 0.3)
        ell(ctx, 0, -3, 20, 4)
        fillp(ctx, dk(pal("slate"), 0.1))
        box(ctx, -12, -62, 24, 60, 4, c, hi=0.12, lo=0.28)
        ell(ctx, 0, -62, 12, 3.2)
        fillp(ctx, lit(c, 0.3))
        poly(ctx, [(-6, -62), (-4, -50), (-2, -62)])
        fillp(ctx, lit(c, 0.2))
        stroke_line(ctx, [(0, -62), (0, -69)], pal("night"), 1.6)
        ctx.save()
        ctx.translate(0, -69)
        ctx.move_to(0, 0)
        ctx.curve_to(10 * f, -8, 5 + sway, -22 * f, sway * 1.3, -31 * f)
        ctx.curve_to(-5 + sway, -22 * f, -10 * f, -8, 0, 0)
        ctx.close_path()
        ctx.set_source(lingrad(0, 0, 0, -32 * f, [(0, pal("ochre")), (0.45, pal("amber")), (1, lit(pal("gold"), 0.35))]))
        ctx.fill()
        ball(ctx, sway * 0.3, -9, 3.6, 7 * f, pal("paper"), hi=0.2, lo=0.0)
        ctx.restore()


@item("floor_fan", "daily", (90, 150), "ground", {"color": "#7dd3fc"}, ("summer", "air", "room"),
      "Kipas angin berdiri dengan baling-baling berputar dan motion blur halus.")
def draw_floor_fan(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, PALETTE["ice"])
    ang = t * 13.0
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 36, 0.3)
        ball(ctx, 0, -5, 34, 8, dk(pal("slate"), 0.05))
        box(ctx, -4, -76, 8, 70, 3, pal("steel"), rim=False)
        cy_ = -108
        ball(ctx, 0, cy_, 44, 44, dk(c, 0.55), hi=0.1, lo=0.1)
        ell(ctx, 0, cy_, 40, 40)
        fillp(ctx, dk(c, 0.2), 0.4)
        for k in range(3):
            a = ang + k * TAU / 3
            ctx.save()
            ctx.translate(0, cy_)
            ctx.rotate(a)
            ctx.move_to(0, 0)
            ctx.curve_to(18, -6, 34, -14, 34, -26)
            ctx.curve_to(18, -34, 4, -22, 0, 0)
            ctx.close_path()
            hfill(ctx, c, -4, 34, 0.18, 0.3, a=0.9)
            ctx.restore()
        ell(ctx, 0, cy_, 36, 36)
        ctx.set_source(radgrad(0, cy_, 6, 36, [(0, c, 0.0), (1, c, 0.18)]))
        ctx.fill()
        ball(ctx, 0, cy_, 7, 7, pal("gold"))
        for r_ in (14, 26, 40):
            ctx.set_line_width(1.2)
            ctx.arc(0, cy_, r_, 0, TAU)
            setc(ctx, lit(pal("steel"), 0.45), 0.7)
            ctx.stroke()
        for k in range(8):
            a = k * TAU / 8
            stroke_line(ctx, [(math.cos(a) * 7, cy_ + math.sin(a) * 7), (math.cos(a) * 41, cy_ + math.sin(a) * 41)], lit(pal("steel"), 0.4), 0.9, 0.6)



# =========================================================================== PUBLIC API
STATE_VARIANTS = {
    "prop.laptop_open": [{"state": "idle"}, {"state": "typing"}, {"state": "notification"}],
    "prop.smartphone_handheld": [{"state": "idle"}, {"state": "chat"}, {"state": "notification"}],
    "prop.desk_lamp": [{"state": "on"}, {"state": "off"}],
    "prop.umbrella": [{"state": "open"}, {"state": "closed"}, {"state": 0.5}],
    "prop.alarm_clock": [{"state": "ring"}, {"state": "idle"}],
    "prop.guitar_acoustic": [{"state": "strum"}, {"state": None}],
    "prop.camera_retro": [{"state": "flash"}, {"state": "idle"}],
    "prop.letter_envelope": [{"state": "sealed"}, {"state": "open"}],
}


def list_items():
    return [{"name": n, "kind": v["kind"], "params": dict(v["params"]), "tags": list(v["tags"]), "desc": v["desc"],
             "anchor": v.get("anchor", ""), "size": list(v.get("size", ()))} for n, v in sorted(LIBRARY.items())]


def draw(name, ctx, x, y, **kw):
    """Draw LIBRARY item by (full or short) name."""
    key = name if name in LIBRARY else "prop." + name
    return LIBRARY[key]["fn"](ctx, x, y, **kw)


def render_item(library, name, size=(520, 520), at=None, **kw):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, size[0], size[1])
    ctx = cairo.Context(surf)
    x, y = at if at else (size[0] * 0.5, size[1] * (0.78 if library[name].get("anchor") == "ground" else 0.5))
    library[name]["fn"](ctx, x, y, **kw)
    surf.flush()
    return np.ndarray((size[1], size[0], 4), dtype=np.uint8, buffer=surf.get_data(), strides=(surf.get_stride(), 4, 1)).copy()


def run_library_selftest(library, variants=None, audit=True, fps=60.0):
    """Shared in-memory check: draws, deterministic, continuous in t, scale-aware, passes style audit."""
    variants = variants or {}
    failures = []
    for name, spec in sorted(library.items()):
        try:
            settings = [{}, {"t": 1.37}, {"t": 2.9, "scale": 0.6}] + [dict(v, t=0.8) for v in variants.get(name, [])]
            for kw in settings:
                a = render_item(library, name, **kw)
                b = render_item(library, name, **kw)
                if not np.array_equal(a, b):
                    failures.append(f"{name}: not deterministic {kw}")
                if (a[..., 3] > 8).mean() < 0.002:
                    failures.append(f"{name}: draws (almost) nothing {kw}")
            t0 = 0.9
            f0 = render_item(library, name, t=t0).astype(np.int16)
            f1 = render_item(library, name, t=t0 + 1.0 / fps).astype(np.int16)
            pop = float((np.abs(f0 - f1).max(axis=-1) > 60).mean())
            if pop > 0.06:
                failures.append(f"{name}: discontinuous in t ({pop:.3f})")
            small = (render_item(library, name, scale=0.5)[..., 3] > 8).sum()
            big = (render_item(library, name, scale=1.0)[..., 3] > 8).sum()
            if big and small > big * 0.6:
                failures.append(f"{name}: ignores scale")
            if audit and name in sd.COMPONENT_REGISTRY:
                res = sd.audit_component(name)
                if not res["passed"]:
                    failures.append(f"{name}: audit {res}")
        except Exception as exc:  # report, keep checking the rest
            failures.append(f"{name}: exception {type(exc).__name__}: {exc}")
    return {"ok": not failures, "count": len(library), "failures": failures}


def run_selftest():
    return run_library_selftest(LIBRARY, STATE_VARIANTS)
