#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
creature_library — 16 animated, lineless 3/4 cute Kurzgesagt-style animals and companions.

Every item: draw_<name>(ctx, x, y, t=0.0, scale=1.0, facing=1, color=None, **kw).
`facing=1` looks right, `facing=-1` mirrors with ctx.scale(-1, 1). Ground creatures: (x, y) is the
contact point under the feet (bottom-centre, shadow included). Swimmers/flyers/swarms: (x, y) is the
centre. Idle loops are deterministic and continuous in `t`; blinks ease the eyelid (no 1-frame pops).
Gait items accept `travel` (pixels walked) so the legs stay locked to the ground speed.
Registered with style_dna as "creature.<name>" (layer character for main animals, midground for
swarms/schools/swimmers).
"""
import math

import cairo

import numpy as np

import style_dna as sd
from prop_library import (PALETTE, TAU, WHITE, ball, box, clamp, dk, ell, fillp, glow, hfill, leaf, lingrad, lit, mix,
                          pal, placed, poly, radgrad, render_item, rgb, rng_for, rrect, run_library_selftest, setc,
                          sh_ground, smooth, sparkle, stroke_line, vfill, wob)

LIBRARY: dict = {}


def creature(name, size, anchor="ground", layer="character", params=None, tags=(), desc=""):
    """Register LIBRARY + style_dna component `creature.<name>` (wrapper centres the bounding box)."""
    full = "creature." + name
    params = dict(params or {})

    def deco(fn):
        LIBRARY[full] = {"fn": fn, "kind": "creature", "params": dict(params, t=0.0, scale=1.0, facing=1),
                         "tags": list(tags), "desc": desc, "anchor": anchor, "size": tuple(size), "layer": layer}
        dy = size[1] * 0.5 if anchor == "ground" else 0.0

        def centred(ctx, x, y, **kw):
            fn(ctx, x, y + dy * kw.get("scale", 1.0), **kw)

        sd.register_component(full, layer=layer, box=(int(size[0] + 60), int(size[1] + 60)), tags=tuple(tags),
                              sample_kwargs=dict(params, t=0.7))(centred)
        return fn
    return deco


# --------------------------------------------------------------------------- animation helpers
def blink_amount(t, period=3.6, phase=0.0, dur=0.26):
    """0..1..0 eyelid closure; eases with a squared sine so there is never a 1-frame pop."""
    k = (t + phase * period) % period
    return math.sin(math.pi * k / dur) ** 2 if k < dur else 0.0


def pulse(t, period, dur, phase=0.0):
    """Smooth bump 0..1..0 lasting `dur` seconds once per `period`."""
    k = (t + phase * period) % period
    return math.sin(math.pi * k / dur) ** 2 if k < dur else 0.0


def eye(ctx, x, y, r, closed=0.0, col=None, look=0.0):
    col = col or pal("night")
    ry = max(0.6, r * (1.0 - 0.92 * closed))
    ball(ctx, x, y, r, ry, col, hi=0.3, lo=0.0)
    ball(ctx, x - r * 0.28 + look * r * 0.3, y - ry * 0.34, r * 0.3, r * 0.3 * (1 - closed * 0.6), WHITE, hi=0.0, lo=0.0, a=0.9 * (1 - closed))


def tri(ctx, p0, p1, p2, c, a=1.0):
    poly(ctx, [p0, p1, p2])
    fillp(ctx, c, a)


def whiskers(ctx, x, y, c, spread=1.0):
    for s in (-1, 1):
        for k, dy in enumerate((-3, 2)):
            stroke_line(ctx, [(x + s * 6, y + dy), (x + s * 20 * spread, y + dy * 2.2 - 2 + k)], lit(c, 0.7), 0.9, 0.55)


def leg(ctx, hx, hy, ph, length, w, col, swing=14.0, lift=8.0, paw=None):
    """Two-point leg: hip fixed, foot swings forward/back and lifts during the forward half of the stride."""
    fx = hx + math.sin(ph) * swing
    fy = hy + length - max(0.0, math.cos(ph)) * lift
    stroke_line(ctx, [(hx, hy), ((hx + fx) / 2, (hy + fy) / 2 - 1), (fx, fy)], col, w)
    ball(ctx, fx + 2, fy, w * 0.75, w * 0.5, paw or lit(col, 0.12), hi=0.15, lo=0.15)


def fish_shape(ctx, L, c, wag, belly=None):
    """Side-view fish pointing +x with centre at the origin; `wag` swings the tail."""
    belly = belly or lit(c, 0.5)
    ctx.save()
    ctx.translate(-L * 0.78, 0)
    ctx.rotate(wag * 0.55)
    poly(ctx, [(0, 0), (-L * 0.55, -L * 0.42), (-L * 0.4, 0), (-L * 0.55, L * 0.42)])
    hfill(ctx, dk(c, 0.1), -L * 0.55, 0, 0.1, 0.25)
    ctx.restore()
    poly(ctx, [(-L * 0.1, -L * 0.38), (L * 0.2, -L * 0.66 + wag * 1.2), (L * 0.28, -L * 0.34)])
    fillp(ctx, dk(c, 0.12))
    ball(ctx, 0, 0, L, L * 0.46, c)
    ctx.save()
    ell(ctx, 0, 0, L, L * 0.46)
    ctx.clip()
    ell(ctx, L * 0.05, L * 0.36, L * 0.95, L * 0.26)
    fillp(ctx, belly, 0.8)
    ctx.restore()
    ball(ctx, L * 0.55, -L * 0.1, L * 0.14, L * 0.14, pal("night"), hi=0.3, lo=0.0)


# =========================================================================== PETS
@creature("cat_sitting", (110, 120), "ground", "character", {"color": "#d1884d"}, ("pet", "cat", "cozy", "idle"),
          "Kucing duduk manis: ekor bergoyang, telinga berkedut, dan berkedip halus.")
def draw_cat_sitting(ctx, x, y, t=0.0, scale=1.0, facing=1, color=None, **kw):
    c = rgb(color, PALETTE["terracotta"])
    belly = lit(c, 0.5)
    with placed(ctx, x, y, scale, facing):
        sh_ground(ctx, 44, 0.32)
        sw = wob(t, 2.8)
        # Tail: one smooth S-curve curling up behind the body (a 3-point polyline read as a bent pipe).
        tx, ty = -42 + sw * 9, -50 + wob(t, 2.8, 0.2) * 2
        ctx.new_path()
        ctx.move_to(-18, -8)
        ctx.curve_to(-46, -2, -56 + sw * 3, -22, tx, ty)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_width(10)
        setc(ctx, dk(c, 0.14))
        ctx.stroke()
        ball(ctx, tx, ty, 5.4, 5.8, lit(c, 0.35))
        ball(ctx, 0, -34, 28, 35, c)
        ctx.save()
        ell(ctx, 0, -34, 28, 35)
        ctx.clip()
        for i in range(3):
            stroke_line(ctx, [(-30, -52 + i * 13), (-14, -48 + i * 13)], dk(c, 0.3), 5, 0.3)
        ctx.restore()
        ball(ctx, 8, -26, 15, 25, belly, hi=0.1, lo=0.14)
        ball(ctx, 20, -4, 9, 6, belly, hi=0.1, lo=0.15)
        ball(ctx, 2, -4, 9, 6, lit(c, 0.35), hi=0.1, lo=0.15)
        ctx.save()
        ctx.translate(8, -70)
        ctx.rotate(0.05 * wob(t, 4.6))
        tw = 6 * pulse(t, 5.3, 0.3, 0.3)
        for s, tws in ((-1, 0.0), (1, tw)):
            tri(ctx, (s * 8, -12), (s * 22, -32 + tws), (s * 23, -8), dk(c, 0.04))
            tri(ctx, (s * 11, -13), (s * 19, -26 + tws * 0.8), (s * 20, -11), lit(pal("coral"), 0.15), 0.9)
        ball(ctx, 0, 0, 26, 23, c)
        ball(ctx, 0, 9, 12, 9, belly, hi=0.1, lo=0.1)
        bl = blink_amount(t, 3.8, 0.1)
        for s in (-1, 1):
            eye(ctx, s * 11, -2, 4.8, bl)
            ball(ctx, s * 18, 7, 5, 3.4, pal("coral"), hi=0.0, lo=0.0, a=0.28)
        tri(ctx, (-3.5, 4.5), (3.5, 4.5), (0, 8.5), pal("coral"))
        whiskers(ctx, 0, 8, c)
        ctx.restore()


@creature("cat_walking", (120, 100), "ground", "character", {"color": "#d9a27a", "travel": 0.0}, ("pet", "cat", "walk", "loop"),
          "Kucing berjalan; langkah kaki terkunci pada jarak tempuh `travel` (piksel).")
def draw_cat_walking(ctx, x, y, t=0.0, scale=1.0, facing=1, color=None, travel=None, **kw):
    c = rgb(color, PALETTE["tan"])
    belly = lit(c, 0.45)
    dist = travel if travel is not None else t * 55.0
    ph = dist / 38.0 * TAU
    bob = math.sin(2 * ph) * 1.3
    with placed(ctx, x, y, scale, facing):
        sh_ground(ctx, 54, 0.3)
        for hx, p0 in ((-26, math.pi), (24, 0.0)):
            leg(ctx, hx, -34 + bob, ph + p0 + 0.0, 33, 8, dk(c, 0.26), swing=13, lift=8)
        sway = wob(t, 2.2) * 0.1
        ctx.save()
        ctx.translate(-34, -48 + bob)
        ctx.rotate(-1.0 + sway + 0.06 * math.sin(ph))
        stroke_line(ctx, [(0, 0), (4, -16), (-2, -32), (-4 + sway * 30, -48)], dk(c, 0.12), 8)
        ball(ctx, -4 + sway * 30, -48, 4.6, 5, lit(c, 0.3))
        ctx.restore()
        ball(ctx, 0, -46 + bob, 40, 20, c)
        ctx.save()
        ell(ctx, 0, -46 + bob, 40, 20)
        ctx.clip()
        for i in range(4):
            stroke_line(ctx, [(-22 + i * 14, -70 + bob), (-14 + i * 14, -44 + bob)], dk(c, 0.3), 5, 0.28)
        ell(ctx, 4, -32 + bob, 36, 10)
        fillp(ctx, belly, 0.85)
        ctx.restore()
        for hx, p0 in ((-24, 0.0), (26, math.pi)):
            leg(ctx, hx, -34 + bob, ph + p0, 33, 9, c, swing=13, lift=8)
        ctx.save()
        ctx.translate(40, -58 + bob * 1.2)
        ctx.rotate(0.03 * math.sin(ph * 2))
        for s, tws in ((-1, 0), (1, 0)):
            tri(ctx, (s * 6 + 2, -12), (s * 17 + 4, -28), (s * 20 + 2, -8), dk(c, 0.04))
        ball(ctx, 0, 0, 21, 18, c)
        ball(ctx, 11, 6, 10, 8, belly, hi=0.1, lo=0.1)
        eye(ctx, 8, -3, 4.2, blink_amount(t, 4.1, 0.3))
        eye(ctx, -8, -3, 3.6, blink_amount(t, 4.1, 0.3))
        tri(ctx, (14, 3), (20, 3), (17, 7), pal("coral"))
        ctx.restore()


@creature("dog_sitting", (110, 120), "ground", "character", {"color": "#d9a27a"}, ("pet", "dog", "happy", "idle"),
          "Anjing duduk riang: ekor mengibas, telinga berkedut, lidah bernapas.")
def draw_dog_sitting(ctx, x, y, t=0.0, scale=1.0, facing=1, color=None, **kw):
    c = rgb(color, PALETTE["tan"])
    ear = pal("walnut")
    belly = lit(c, 0.5)
    with placed(ctx, x, y, scale, facing):
        sh_ground(ctx, 46, 0.32)
        wag = math.sin(t * 11.0) * 0.35
        ctx.save()
        ctx.translate(-24, -10)
        ctx.rotate(-0.9 + wag)
        stroke_line(ctx, [(0, 0), (-4, -16), (-2, -30)], dk(c, 0.12), 10)
        ball(ctx, -2, -30, 5, 6, lit(c, 0.2))
        ctx.restore()
        ball(ctx, 0, -34, 29, 35, c)
        ball(ctx, 8, -26, 16, 25, belly, hi=0.1, lo=0.14)
        ball(ctx, 22, -4, 10, 6, belly, hi=0.1, lo=0.15)
        ball(ctx, 3, -4, 10, 6, lit(c, 0.3), hi=0.1, lo=0.15)
        ctx.save()
        ctx.translate(10, -72)
        ctx.rotate(0.04 * wob(t, 5.0))
        flick = 0.25 * pulse(t, 4.4, 0.35, 0.5)
        ctx.save()
        ctx.translate(-18, -6)
        ctx.rotate(0.35 - flick)
        ball(ctx, -3, 14, 10, 20, ear)
        ctx.restore()
        ctx.save()
        ctx.translate(17, -8)
        ctx.rotate(-0.1)
        ball(ctx, 2, 12, 9, 17, dk(ear, 0.1))
        ctx.restore()
        ball(ctx, 0, 0, 25, 22, c)
        ball(ctx, 3, 9, 17, 13, belly, hi=0.1, lo=0.12)
        ball(ctx, -9, -4, 11, 9, ear, hi=0.1, lo=0.1, a=0.55)
        bl = blink_amount(t, 4.4, 0.5)
        eye(ctx, -9, -4, 4.4, bl)
        eye(ctx, 11, -4, 4.4, bl)
        ball(ctx, 6, 5, 7, 5, pal("night"), hi=0.35, lo=0.0)
        pant = 0.5 + 0.5 * math.sin(t * 6.0)
        ball(ctx, 6, 19 + pant * 2, 4.8, 5 + pant * 3, pal("coral"), hi=0.2, lo=0.1)
        ctx.restore()


@creature("dog_running", (140, 100), "ground", "character", {"color": "#b27044", "travel": 0.0}, ("pet", "dog", "run", "loop"),
          "Anjing berlari galop; ayunan kaki dan telinga terkunci pada `travel`.")
def draw_dog_running(ctx, x, y, t=0.0, scale=1.0, facing=1, color=None, travel=None, **kw):
    c = rgb(color, PALETTE["wood"])
    belly = lit(c, 0.5)
    dist = travel if travel is not None else t * 150.0
    ph = dist / 60.0 * TAU
    bob = -abs(math.sin(ph * 0.5)) * 5.0
    with placed(ctx, x, y, scale, facing):
        sh_ground(ctx, 62 - 6 * (-bob / 5), 0.3)
        for hx, p0 in ((-32, 0.55 * TAU), (34, 0.0)):
            leg(ctx, hx, -40 + bob, ph + p0 * 0.5 + 0.9, 36, 8, dk(c, 0.28), swing=24, lift=15)
        ctx.save()
        ctx.translate(-48, -56 + bob)
        ctx.rotate(0.7 + 0.25 * math.sin(ph * 2))
        stroke_line(ctx, [(0, 0), (-2, -16), (4, -30)], dk(c, 0.12), 8)
        ctx.restore()
        ctx.save()
        ctx.translate(0, bob)
        ctx.rotate(0.05 * math.sin(ph))
        ball(ctx, 0, -52, 48, 22, c)
        ctx.save()
        ell(ctx, 0, -52, 48, 22)
        ctx.clip()
        ell(ctx, 4, -36, 44, 11)
        fillp(ctx, belly, 0.85)
        ctx.restore()
        ctx.restore()
        for hx, p0 in ((-30, 0.55 * TAU), (36, 0.0)):
            leg(ctx, hx, -40 + bob, ph + p0 * 0.5 + 0.9 + math.pi * 0.4, 36, 9, c, swing=24, lift=15)
        ctx.save()
        ctx.translate(48, -66 + bob * 1.2)
        ctx.rotate(0.06 * math.sin(ph))
        ctx.save()
        ctx.translate(-10, -6)
        ctx.rotate(-0.7 - 0.35 * math.sin(ph * 2))
        ball(ctx, -2, 8, 8, 16, pal("walnut"))
        ctx.restore()
        ball(ctx, 0, 0, 22, 19, c)
        ball(ctx, 16, 6, 14, 10, belly, hi=0.1, lo=0.12)
        ball(ctx, 28, 4, 6, 4.6, pal("night"), hi=0.35, lo=0.0)
        eye(ctx, 8, -4, 4.2, blink_amount(t, 4.0, 0.2))
        ball(ctx, 18, 13 + math.sin(ph * 2) * 1.2, 4, 6, pal("coral"))
        ctx.restore()


# =========================================================================== BIRDS
@creature("songbird_perched", (80, 80), "ground", "character", {"color": "#d1884d"}, ("bird", "nature", "idle", "cute"),
          "Burung kecil bertengger: melompat sesekali dan memiringkan kepala.")
def draw_songbird_perched(ctx, x, y, t=0.0, scale=1.0, facing=1, color=None, **kw):
    c = rgb(color, PALETTE["terracotta"])
    hop = pulse(t, 3.4, 0.5, 0.2)
    lift = math.sin(math.pi * hop) * 0 + hop * (1 - hop) * 4 * 14
    tilt = 0.28 * math.sin(t * 0.9) * (0.5 + 0.5 * math.sin(t * 0.37))
    with placed(ctx, x, y, scale, facing):
        sh_ground(ctx, 30, 0.25)
        stroke_line(ctx, [(-36, -4), (0, 0), (36, -6)], pal("bark"), 6)
        ctx.translate(0, -lift)
        for lx in (-4, 5):
            stroke_line(ctx, [(lx, -12), (lx, -3)], pal("ochre"), 2)
        ctx.save()
        ctx.rotate(-0.5)
        poly(ctx, [(-14, -26), (-36, -22), (-34, -16), (-14, -18)])
        fillp(ctx, dk(c, 0.25))
        ctx.restore()
        ball(ctx, 0, -28, 20, 18, c)
        ball(ctx, 6, -22, 13, 13, pal("paper"), hi=0.05, lo=0.15)
        ball(ctx, -6, -28, 12, 8.5, dk(c, 0.18), rot=0.35)
        ball(ctx, -9, -30, 6, 4, lit(c, 0.1), rot=0.35)
        ctx.save()
        ctx.translate(8, -46)
        ctx.rotate(tilt)
        ball(ctx, 0, 0, 13, 12, c)
        ball(ctx, 3, 4, 8, 6, pal("paper"), hi=0.05, lo=0.1)
        tri(ctx, (10, -3), (22, 1), (10, 4), pal("gold"))
        eye(ctx, 4, -3, 2.8, blink_amount(t, 3.1, 0.4))
        ctx.restore()


@creature("pigeon_walking", (100, 90), "ground", "character", {"color": "#6c7a90", "travel": 0.0}, ("bird", "city", "walk", "loop"),
          "Merpati berjalan dengan kepala mengangguk mengikuti langkah (`travel`).")
def draw_pigeon_walking(ctx, x, y, t=0.0, scale=1.0, facing=1, color=None, travel=None, **kw):
    c = rgb(color, PALETTE["steel"])
    dist = travel if travel is not None else t * 40.0
    ph = dist / 22.0 * TAU
    bob = abs(math.sin(ph * 0.5)) * -2
    nod = math.sin(ph) * 5
    with placed(ctx, x, y, scale, facing):
        sh_ground(ctx, 36, 0.28)
        for p0, col in ((math.pi, dk(pal("coral"), 0.3)), (0.0, pal("coral"))):
            fx = math.sin(ph + p0) * 8
            fy = -max(0.0, math.cos(ph + p0)) * 5
            stroke_line(ctx, [(2, -26 + bob), (fx * 0.5, -14 + fy * 0.5), (fx + 3, -1 + fy)], col, 3)
            stroke_line(ctx, [(fx - 2, -1 + fy), (fx + 8, -1 + fy)], col, 2.4)
        # Tail fan attached to the back of the body (rotating around the ground origin detached it).
        poly(ctx, [(-22, -46 + bob), (-50, -40 + bob), (-52, -32 + bob), (-22, -34 + bob)])
        fillp(ctx, dk(c, 0.3))
        stroke_line(ctx, [(-44, -38 + bob), (-51, -36 + bob)], dk(c, 0.5), 2.2, 0.8)
        ball(ctx, 0, -42 + bob, 32, 19, c)
        ball(ctx, -4, -42 + bob, 20, 11, dk(c, 0.15), rot=0.15)
        ball(ctx, 18, -48 + bob, 11, 12, mix(pal("teal"), pal("violet"), 0.4), hi=0.2, lo=0.25)
        stroke_line(ctx, [(20, -45 + bob), (30 + nod * 0.5, -56 + bob)], c, 11)
        ball(ctx, 31 + nod, -61 + bob, 11, 10, lit(c, 0.05))
        tri(ctx, (39 + nod, -63 + bob), (50 + nod, -60 + bob), (39 + nod, -57 + bob), pal("tan"))
        ball(ctx, 46 + nod, -61 + bob, 2.4, 2.2, pal("paper"), hi=0, lo=0.1, a=0.95)
        eye(ctx, 35 + nod, -64 + bob, 2.6, blink_amount(t, 3.3, 0.6), col=pal("ochre"))


@creature("owl_blink", (90, 120), "ground", "character", {"color": "#93553a"}, ("bird", "night", "wise", "blink"),
          "Burung hantu bijak di dahan: kelopak mata menutup halus, kepala bergoyang pelan.")
def draw_owl_blink(ctx, x, y, t=0.0, scale=1.0, facing=1, color=None, **kw):
    c = rgb(color, PALETTE["walnut"])
    belly = pal("tan")
    face = lit(pal("tan"), 0.2)
    bl = blink_amount(t, 4.2, 0.15, 0.34)
    with placed(ctx, x, y, scale, facing):
        sh_ground(ctx, 42, 0.28)
        box(ctx, -46, -10, 92, 10, 5, pal("bark"), horiz=False)
        for lx in (-9, 9):
            ball(ctx, lx, -9, 8, 4, pal("gold"))
        ball(ctx, 0, -52, 34, 44, c)
        ball(ctx, 0, -42, 21, 32, belly, hi=0.1, lo=0.18)
        for r in range(3):
            for q in range(3 - (r == 2)):
                ball(ctx, -10 + q * 10 + (r % 2) * 4, -54 + r * 14, 5.5, 5, lit(belly, 0.2), hi=0.0, lo=0.18, a=0.8)
        for s in (-1, 1):
            ctx.save()
            ctx.translate(s * 30, -46)
            ctx.rotate(s * 0.12 + 0.03 * wob(t, 5.0, 0.2 * s))
            ball(ctx, 0, 10, 9, 28, dk(c, 0.15))
            ctx.restore()
        ctx.save()
        ctx.translate(2 * math.sin(t * 0.6), -78)
        ctx.rotate(0.07 * wob(t, 6.0))
        for s in (-1, 1):
            tri(ctx, (s * 14, -10), (s * 26, -34), (s * 28, -6), dk(c, 0.1))
        ball(ctx, 0, 0, 31, 28, c)
        for s in (-1, 1):
            ball(ctx, s * 13, 0, 15, 15, face)
            ball(ctx, s * 13, 0, 10.5, 10.5, pal("amber"), hi=0.35, lo=0.2)
            ball(ctx, s * 13, 0, 5.2, 5.6 * (1 - 0.0), pal("night"), hi=0.2, lo=0.0)
            ball(ctx, s * 13 - 2, -2.5, 1.8, 1.8, WHITE, hi=0, lo=0, a=0.9 * (1 - bl))
            ctx.save()
            ell(ctx, s * 13, 0, 11, 11)
            ctx.clip()
            rrect(ctx, s * 13 - 12, -12.5, 24, 24 * bl + 0.01, 0)
            fillp(ctx, dk(c, 0.04))
            ctx.restore()
        tri(ctx, (-4.5, 7), (4.5, 7), (0, 17), pal("gold"))
        ctx.restore()


@creature("butterfly_flutter", (90, 80), "centre", "character", {"color": "#f59e0b"}, ("insect", "spring", "flying", "loop"),
          "Kupu-kupu mengepak dengan melayang naik-turun yang halus.")
def draw_butterfly_flutter(ctx, x, y, t=0.0, scale=1.0, facing=1, color=None, **kw):
    c = rgb(color, PALETTE["amber"])
    flap = 0.18 + 0.82 * (0.5 + 0.5 * math.cos(t * TAU * 2.4))
    with placed(ctx, x, y, scale, facing):
        ctx.translate(6 * math.sin(t * 1.3), 6 * math.sin(t * 2.6) - 3)
        ctx.rotate(-0.25 + 0.12 * math.sin(t * 1.3))
        for up, (wx, wy, rx, ry, col) in enumerate([(-8, -14, 26, 20, c), (-4, 12, 16, 15, dk(c, 0.1))]):
            for s in (-1, 1):
                ctx.save()
                ctx.scale(flap, 1.0)
                ball(ctx, s * wx * 0.4 + s * 6, wy, rx, ry, col, rot=s * (0.5 if up == 0 else -0.5))
                ball(ctx, s * (wx * 0.4 + 14), wy - 1, rx * 0.4, ry * 0.4, pal("paper"), hi=0.1, lo=0.1, a=0.9)
                ball(ctx, s * (wx * 0.4 + 20), wy + 3, rx * 0.18, ry * 0.18, pal("night"), hi=0.2, lo=0.0, a=0.75)
                ctx.restore()
        ball(ctx, 0, 0, 3.8, 20, pal("night"), hi=0.5, lo=0.0)
        ball(ctx, 0, -20, 4.4, 4.4, pal("night"), hi=0.5, lo=0.0)
        for s in (-1, 1):
            stroke_line(ctx, [(0, -22), (s * 7, -34), (s * 12, -38 + 2 * math.sin(t * 5))], pal("night"), 1.0, 0.85)


# =========================================================================== SEA
@creature("fish_school", (200, 120), "centre", "midground", {"color": "#38bdf8", "n": 9}, ("ocean", "school", "ambient", "loop"),
          "Kawanan ikan kecil berputar melingkar dengan ekor menyapu; `n` = jumlah ikan.")
def draw_fish_school(ctx, x, y, t=0.0, scale=1.0, facing=1, color=None, n=9, **kw):
    c = rgb(color, PALETTE["sky"])
    rng = rng_for("fish_school", n)
    offs = rng.random((int(n), 4))
    items = []
    for i in range(int(n)):
        a = t * 0.55 + i * TAU / n + offs[i, 0] * 0.5
        rx, ry = 74 + offs[i, 1] * 16, 34 + offs[i, 2] * 14
        px, py = math.cos(a) * rx, math.sin(a * 1.0) * ry + math.sin(t * 1.3 + i) * 3
        hd = math.atan2(math.cos(a) * ry, -math.sin(a) * rx)
        items.append((math.sin(a), i, px, py, hd))
    with placed(ctx, x, y, scale, facing):
        for depth, i, px, py, hd in sorted(items):
            ctx.save()
            ctx.translate(px, py)
            ctx.rotate(hd)
            if math.cos(hd) < 0:
                ctx.scale(1, -1)
            col = mix(c, pal("teal"), 0.35 * (i % 3) / 2.0)
            k = 0.82 + 0.18 * depth
            ctx.scale(k, k)
            fish_shape(ctx, 14, col, math.sin(t * 7.0 + i * 1.3))
            ctx.restore()


@creature("sea_turtle_swim", (150, 90), "centre", "midground", {"color": "#318570"}, ("ocean", "turtle", "calm", "swim"),
          "Penyu berenang santai: sirip depan mengayuh, tubuh naik-turun pelan.")
def draw_sea_turtle_swim(ctx, x, y, t=0.0, scale=1.0, facing=1, color=None, **kw):
    c = rgb(color, PALETTE["forest"])
    skin = mix(pal("lime"), pal("forest"), 0.55)
    paddle = math.sin(t * 2.0)
    with placed(ctx, x, y, scale, facing):
        ctx.translate(0, 4 * math.sin(t * 1.0))
        ctx.rotate(0.05 * math.sin(t * 1.0 + 0.8) - 0.04)
        ctx.save()
        ctx.translate(-26, 12)
        ctx.rotate(0.5 - 0.35 * math.sin(t * 2.0 + 0.8))
        ball(ctx, -14, 4, 20, 7, dk(skin, 0.15), rot=0.2)
        ctx.restore()
        ctx.save()
        # Front flippers hinge at the FRONT of the shell and sweep backward (a flipper hanging straight down
        # in front of the shell reads as a leg / banana).
        ctx.translate(30, 0)
        ctx.rotate(1.2 + 0.35 * paddle)
        ball(ctx, 0, 22, 9, 26, dk(skin, 0.12), rot=0.1)
        ctx.restore()
        poly(ctx, [(-50, 2), (-62, 8), (-46, 8)])
        fillp(ctx, dk(skin, 0.1))
        ball(ctx, 0, 4, 54, 22, pal("tan"), hi=0.1, lo=0.2)
        ball(ctx, 0, -6, 52, 34, c)
        ctx.save()
        ell(ctx, 0, -6, 52, 34)
        ctx.clip()
        for px, py, w in ((-4, -20, 16), (-34, -12, 11), (28, -12, 12), (-14, 2, 12), (14, 2, 12)):
            poly(ctx, [(px - w, py), (px - w * 0.5, py - w * 0.8), (px + w * 0.5, py - w * 0.8), (px + w, py), (px + w * 0.5, py + w * 0.8), (px - w * 0.5, py + w * 0.8)])
            fillp(ctx, lit(c, 0.22), 0.8)
        ctx.restore()
        stroke_line(ctx, [(46, 0), (58, -6)], skin, 11)
        ball(ctx, 62, -8, 14, 12, skin)
        ball(ctx, 69, -5, 6, 4.4, lit(skin, 0.2), hi=0.1, lo=0.1)
        eye(ctx, 64, -13, 3.0, blink_amount(t, 5.0, 0.2), col=pal("night"))
        ctx.save()
        ctx.translate(28, 14)
        ctx.rotate(0.75 + 0.35 * math.sin(t * 2.0 + 0.4))
        ball(ctx, 0, 20, 9, 24, skin, rot=0.1)
        ctx.restore()


@creature("jellyfish_drift", (100, 150), "centre", "midground", {"color": "#fb7185"}, ("ocean", "ambient", "glow", "drift"),
          "Ubur-ubur melayang berdenyut dengan lengan bergelombang dan tepi lonceng bergerigi.")
def draw_jellyfish_drift(ctx, x, y, t=0.0, scale=1.0, facing=1, color=None, **kw):
    c = rgb(color, PALETTE["rose"])
    beat = 0.5 + 0.5 * math.sin(t * 2.2)
    with placed(ctx, x, y, scale, facing):
        ctx.translate(5 * math.sin(t * 0.7), -10 * math.sin(t * 2.2 - 0.6))
        for k in range(5):
            tx = -24 + k * 12
            pts = [(tx, 12)]
            for j in range(1, 7):
                pts.append((tx + math.sin(t * 2.6 - j * 0.9 + k) * (2 + j * 1.1), 12 + j * 11))
            stroke_line(ctx, pts, lit(c, 0.35), 2.0, 0.55)
        for k in (-1, 1):
            pts = [(k * 8, 14)]
            for j in range(1, 6):
                pts.append((k * (8 + j * 2) + math.sin(t * 1.9 - j * 0.8 + k) * 6, 14 + j * 10))
            stroke_line(ctx, pts, lit(pal("plum"), 0.4), 6.5, 0.55)
        w = 40 + 5 * beat
        h = 36 - 5 * beat
        ctx.move_to(-w, 14)
        ctx.curve_to(-w, 14 - h * 1.35, w, 14 - h * 1.35, w, 14)
        for i in range(6, 0, -1):
            xs, xe = w - (6 - i) * w / 3.0, w - (7 - i) * w / 3.0
            ctx.curve_to(xs + (xe - xs) * 0.2, 14 + 9, xs + (xe - xs) * 0.8, 14 + 9, xe, 14)
        ctx.close_path()
        ctx.set_source(lingrad(0, 14 - h * 1.1, 0, 14, [(0, lit(c, 0.35), 0.92), (1, dk(c, 0.08), 0.9)]))
        ctx.fill()
        ball(ctx, 0, 0, w * 0.5, h * 0.38, lit(pal("paper"), 0.1), hi=0.0, lo=0.1, a=0.28)
        for k in range(4):
            ball(ctx, -14 + k * 9.3, 4 + 3 * math.sin(t * 2 + k), 3.0, 3.0, pal("paper"), hi=0.0, lo=0.0, a=0.55)
        glow(ctx, 0, 6, 66, c, 0.16)


# =========================================================================== COMPANIONS / AMBIENT
@creature("small_robot_helper", (90, 130), "ground", "character", {"color": "#69afc0"}, ("robot", "helper", "tech", "companion"),
          "Robot kecil pendamping melayang dengan roket bergetar, antena berdenyut, mata berkedip.")
def draw_small_robot_helper(ctx, x, y, t=0.0, scale=1.0, facing=1, color=None, **kw):
    c = rgb(color, "#69afc0")
    hov = 8 * math.sin(t * 2.0)
    height = 40 + hov
    with placed(ctx, x, y, scale, facing):
        sh_ground(ctx, 32 - hov * 0.8, 0.3 - hov * 0.006)
        ctx.translate(0, -height)
        fl = 1.0 + 0.2 * math.sin(t * 31.0)
        poly(ctx, [(-10, 4), (10, 4), (4, 22 * fl), (-4, 22 * fl)])
        ctx.set_source(lingrad(0, 4, 0, 22, [(0, pal("gold")), (1, pal("coral"), 0.0)]))
        ctx.fill()
        glow(ctx, 0, 18, 28, pal("gold"), 0.18)
        for s in (-1, 1):
            ctx.save()
            ctx.translate(s * 26, -22)
            ctx.rotate(s * (0.3 + 0.12 * math.sin(t * 2.0 + 1.0)))
            ball(ctx, 0, 7, 6, 12, dk(c, 0.1))
            ctx.restore()
        ball(ctx, 0, -20, 26, 28, c)
        ball(ctx, 0, -14, 15, 16, lit(c, 0.38), hi=0.1, lo=0.12)
        for k in range(3):
            lit_k = 0.5 + 0.5 * math.sin(t * 3 - k * 1.0)
            ball(ctx, -8 + k * 8, -10, 2.4, 2.4, mix(pal("gold"), pal("coral"), k / 2), hi=0.0, lo=0.0, a=0.5 + 0.5 * lit_k)
        stroke_line(ctx, [(0, -66), (0, -80)], pal("steel"), 2.4)
        ball(ctx, 0, -82, 4.4, 4.4, pal("coral"))
        glow(ctx, 0, -82, 12 + 3 * math.sin(t * 4), pal("coral"), 0.4)
        ball(ctx, 0, -50, 29, 24, lit(c, 0.12))
        ball(ctx, 0, -48, 20, 13, pal("night"), hi=0.35, lo=0.0)
        bl = blink_amount(t, 3.6, 0.2)
        ey = max(1.0, 6 * (1 - 0.92 * bl))
        for s in (-1, 1):
            ball(ctx, s * 8.5, -48, 4.6, ey, pal("ice"), hi=0.2, lo=0.0)
            glow(ctx, s * 8.5, -48, 9, pal("ice"), 0.25 * (1 - bl))


@creature("firefly_swarm", (240, 180), "centre", "midground", {"color": "#fbbf24", "n": 14}, ("night", "ambient", "glow", "magic"),
          "Kumpulan kunang-kunang melayang acak dengan kerlip cahaya lembut; `n` = jumlah.")
def draw_firefly_swarm(ctx, x, y, t=0.0, scale=1.0, facing=1, color=None, n=14, **kw):
    c = rgb(color, PALETTE["gold"])
    rng = rng_for("firefly", n)
    p = rng.random((int(n), 7))
    with placed(ctx, x, y, scale, facing):
        for i in range(int(n)):
            px = math.sin(t * (0.3 + p[i, 0] * 0.4) + p[i, 1] * TAU) * (50 + p[i, 2] * 70)
            py = math.cos(t * (0.25 + p[i, 3] * 0.35) + p[i, 4] * TAU) * (30 + p[i, 5] * 50)
            bright = (0.5 + 0.5 * math.sin(t * (1.2 + p[i, 6]) + i * 2.1)) ** 2
            glow(ctx, px, py, 16 + 8 * bright, c, 0.15 + 0.5 * bright)
            ball(ctx, px, py, 2.6, 2.6, lit(c, 0.55), hi=0.2, lo=0.0, a=0.55 + 0.45 * bright)


@creature("koi_fish", (170, 80), "centre", "midground", {"color": "#f9edc8", "travel": 0.0}, ("pond", "zen", "swim", "loop"),
          "Ikan koi tampak atas berenang meliuk dengan sirip dan ekor tembus cahaya.")
def draw_koi_fish(ctx, x, y, t=0.0, scale=1.0, facing=1, color=None, travel=None, **kw):
    c = rgb(color, PALETTE["cream"])
    dist = travel if travel is not None else t * 40.0
    ph = dist / 30.0
    L = 124.0
    spine = []
    for k in range(13):
        s = k / 12.0
        spine.append((L * 0.5 - s * L, math.sin(ph * 1.0 - s * 5.0) * (4 + 14 * s * s)))

    def width(s):
        return 15 * math.sin(math.pi * (0.08 + 0.78 * s)) ** 0.8 * (1 - 0.45 * s) + 1.5

    with placed(ctx, x, y, scale, facing):
        tx, ty = spine[-1]
        for s in (-1, 1):
            ang = math.sin(ph * 1.0 - 5.0) * 0.4
            poly(ctx, [(tx + 6, ty), (tx - 38, ty + s * 18 + ang * 30), (tx - 26, ty + ang * 20), (tx - 36, ty + s * 6 + ang * 40)])
            fillp(ctx, lit(pal("coral"), 0.35), 0.55)
        for s in (-1, 1):
            hx, hy = spine[3]
            fl = math.sin(ph * 2 + s) * 0.3
            ball(ctx, hx - 4, hy + s * (width(0.25) + 6), 15, 5, lit(pal("coral"), 0.35), rot=s * (0.5 + fl), hi=0.1, lo=0.1, a=0.7)
        top = [(px, py - width(k / 12.0)) for k, (px, py) in enumerate(spine)]
        bot = [(px, py + width(k / 12.0)) for k, (px, py) in enumerate(spine)]
        pts = top + bot[::-1]
        ctx.move_to(*pts[0])
        for pt in pts[1:]:
            ctx.line_to(*pt)
        ctx.close_path()
        ctx.set_source(lingrad(0, -16, 0, 16, [(0, lit(c, 0.2)), (1, dk(c, 0.18))]))
        ctx.fill_preserve()
        ctx.save()
        ctx.clip()
        for k, (r, col) in ((3, (14, pal("coral"))), (6, (12, pal("amber"))), (9, (9, pal("coral")))):
            px, py = spine[k]
            ball(ctx, px, py + (-1) ** k * 3, r, 10, col, hi=0.2, lo=0.15)
        ctx.restore()
        ctx.new_path()
        hx, hy = spine[0]
        for s in (-1, 1):
            ball(ctx, hx - 8, hy + s * 8, 2.4, 2.4, pal("night"), hi=0.3, lo=0.0)


@creature("squirrel_nibble", (100, 130), "ground", "character", {"color": "#b27044"}, ("forest", "nature", "snack", "idle"),
          "Tupai duduk menggerogoti biji ek dengan pipi dan ekor lebat yang bergoyang.")
def draw_squirrel_nibble(ctx, x, y, t=0.0, scale=1.0, facing=1, color=None, **kw):
    c = rgb(color, PALETTE["wood"])
    belly = lit(pal("paper"), 0.0)
    nib = 0.5 + 0.5 * math.sin(t * 2.0 * math.pi * 0.35)
    nib = smooth((nib - 0.35) / 0.4)
    chew = math.sin(t * 22.0) * nib
    with placed(ctx, x, y, scale, facing):
        sh_ground(ctx, 42, 0.3)
        ctx.save()
        ctx.translate(-14, -12)
        ctx.rotate(0.12 * math.sin(t * 1.6))
        ball(ctx, -22, -42, 21, 46, dk(c, 0.04), rot=-0.25)
        ball(ctx, -26, -50, 12, 32, lit(c, 0.35), rot=-0.25, a=0.8)
        ball(ctx, -16, -86, 14, 14, lit(c, 0.18))
        ctx.restore()
        ball(ctx, 0, -32, 22, 30, c)
        ball(ctx, 8, -28, 13, 22, belly, hi=0.05, lo=0.2)
        ball(ctx, 14, -4, 11, 5.4, lit(c, 0.2), hi=0.1, lo=0.15)
        ball(ctx, -6, -4, 10, 5.4, dk(c, 0.1), hi=0.1, lo=0.15)
        ctx.save()
        ctx.translate(12, -64 + 3 * nib)
        ctx.rotate(0.08 * nib + 0.03 * math.sin(t * 2.0))
        tri(ctx, (-12, -10), (-10, -28), (0, -14), dk(c, 0.1))
        tri(ctx, (4, -12), (12, -27), (14, -9), c)
        ball(ctx, 0, 0, 20, 17, c)
        ball(ctx, 7, 6 + chew * 0.8, 11, 8, belly, hi=0.05, lo=0.15)
        ball(ctx, 12, -1, 6, 5, lit(c, 0.28), hi=0.1, lo=0.1, a=0.7)
        eye(ctx, 8, -5, 3.8, blink_amount(t, 4.2, 0.1))
        ball(ctx, 17, 3, 3.0, 2.4, pal("night"), hi=0.3, lo=0.0)
        ctx.restore()
        ax, ay = 26 + chew * 1.2, -50 + nib * 3
        ball(ctx, ax, ay + 4, 9, 8, pal("tan"), hi=0.3, lo=0.2)
        ball(ctx, ax, ay - 2, 10, 5, pal("walnut"))
        ball(ctx, 20, -40, 6, 5, lit(c, 0.2), hi=0.15, lo=0.15)


@creature("sheep_grazing", (130, 100), "ground", "character", {"color": "#f9edc8"}, ("farm", "nature", "graze", "calm"),
          "Domba berbulu tebal merumput: kepala menunduk mengunyah di rumput.")
def draw_sheep_grazing(ctx, x, y, t=0.0, scale=1.0, facing=1, color=None, **kw):
    wool = rgb(color, PALETTE["cream"])
    face = mix(pal("bark"), pal("night"), 0.2)
    dip = 0.5 + 0.5 * math.sin(t * 0.9)
    chew = math.sin(t * 7.0) * 1.0
    with placed(ctx, x, y, scale, facing):
        sh_ground(ctx, 56, 0.3)
        for lx in (-26, -14, 18, 30):
            stroke_line(ctx, [(lx, -30), (lx, -4)], dk(face, 0.15) if lx in (-14, 30) else face, 6)
            ball(ctx, lx, -3, 5, 3, dk(face, 0.35), hi=0.1, lo=0.1)
        blobs = [(-34, -58, 20), (-14, -66, 22), (8, -64, 22), (28, -56, 20), (-30, -40, 19), (-8, -40, 22), (16, -40, 21), (34, -42, 17),
                 (-14, -54, 22), (10, -52, 22)]
        for i, (bx, by, r) in enumerate(blobs):
            ball(ctx, bx, by + 0.6 * math.sin(t * 1.5 + i), r, r * 0.92, lit(wool, 0.0 + 0.05 * (i % 3)) if i < 8 else lit(wool, 0.08), hi=0.25, lo=0.16)
        ball(ctx, -40, -50, 8, 8, lit(wool, 0.1))
        ctx.save()
        ctx.translate(44, -34 + 22 * dip)
        ctx.rotate(0.55 * dip - 0.1 + chew * 0.01)
        ball(ctx, -2, -14, 13, 16, lit(wool, 0.05))
        ball(ctx, 0, 0, 14, 17, face, rot=0.0)
        ball(ctx, 3, 8 + chew * 0.5, 9, 9, lit(face, 0.12), hi=0.1, lo=0.1)
        tri(ctx, (-10, -6), (-26, -2 + 4 * dip), (-12, 6), dk(face, 0.15))
        eye(ctx, 6, -5, 3.2, blink_amount(t, 4.6, 0.3), col=pal("night"))
        ball(ctx, 8, 10, 3.6, 2.6, pal("coral"), hi=0.1, lo=0.1, a=0.75)
        ctx.restore()
        gx, gy = 64, -2
        for k in range(5):
            ctx.save()
            ctx.translate(gx + k * 3 - 6, gy)
            ctx.rotate(-0.5 + k * 0.25 + 0.06 * math.sin(t * 2 + k))
            leaf(ctx, 14 + (k % 2) * 4, 2.6, mix(pal("green"), pal("lime"), 0.18 * k / 4), vein=False)
            ctx.restore()


# =========================================================================== PUBLIC API
STATE_VARIANTS = {
    "creature.cat_walking": [{"travel": 40.0}, {"travel": 130.0}],
    "creature.dog_running": [{"travel": 25.0}, {"travel": 90.0}],
    "creature.pigeon_walking": [{"travel": 10.0}],
    "creature.koi_fish": [{"travel": 55.0}],
    "creature.fish_school": [{"n": 5}, {"n": 14}],
    "creature.firefly_swarm": [{"n": 6}],
    "creature.cat_sitting": [{"facing": -1}],
    "creature.owl_blink": [{"facing": -1}],
}


def list_items():
    return [{"name": n, "kind": v["kind"], "params": dict(v["params"]), "tags": list(v["tags"]), "desc": v["desc"],
             "anchor": v.get("anchor", ""), "layer": v.get("layer", ""), "size": list(v.get("size", ()))}
            for n, v in sorted(LIBRARY.items())]


def draw(name, ctx, x, y, **kw):
    """Draw LIBRARY creature by (full or short) name."""
    key = name if name in LIBRARY else "creature." + name
    return LIBRARY[key]["fn"](ctx, x, y, **kw)


def render_creature(name, **kw):
    return render_item(LIBRARY, name if name in LIBRARY else "creature." + name, **kw)


def run_selftest():
    return run_library_selftest(LIBRARY, STATE_VARIANTS)
