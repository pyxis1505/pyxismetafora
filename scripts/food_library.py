#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
food_library — 37 everyday foods & drinks (Indonesian / SEA flavour + global staples), lineless style.

Every item: fn(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw).
Anchor "ground": (x, y) is the contact point on the table under the item (contact shadow included).
`progress` 0..1 = how much has been eaten / drunk (0 = full, 1 = empty); None = full.
Animated from `t`: steam, condensation drips, bobbing ice, candle flicker, smoke.
Registered with style_dna as "food.<name>" (layer "prop"). Generic designs only, no brands.
"""
import math

import cairo
import numpy as np

import style_dna as sd
from prop_library import (PALETTE, TAU, ball, box, clamp, dk, ell, fillp, glow, hfill, leaf, lingrad, lit, mix, pal, placed,
                          poly, radgrad, rgb, rng_for, rrect, run_library_selftest, setc, sh_ground, smooth, steam,
                          stroke_line, vfill, wob)

LIBRARY: dict = {}
NS = "food."

EXTRA = {
    "rice": "#f4ead0", "noodle": "#f1c75b", "broth": "#c98a4b", "soto": "#f0c860", "meat": "#8d5a3b", "char": "#52352b",
    "leafg": "#318570", "chili": "#c44555", "egg": "#fef3c7", "fry": "#d58a1b", "kraft": "#d9a27a", "ice": "#e8f4fb",
}


def col(name):
    return rgb(EXTRA.get(name) or PALETTE[name])


def food(name, kind, size, params=None, tags=(), desc="", anchor="ground"):
    """Register LIBRARY + style_dna component `food.<name>`; the wrapper centres the bounding box."""
    full = NS + name
    params = dict(params or {})

    def deco(fn):
        LIBRARY[full] = {"fn": fn, "kind": kind, "params": dict(params, t=0.0, scale=1.0, progress=None),
                         "tags": list(tags), "desc": desc, "anchor": anchor, "size": tuple(size)}
        dy = size[1] * 0.5 if anchor == "ground" else 0.0

        def centred(ctx, x, y, **kw):
            fn(ctx, x, y + dy * kw.get("scale", 1.0), **kw)

        sd.register_component(full, layer="prop", box=(int(size[0] + 60), int(size[1] + 60)), tags=tuple(tags),
                              sample_kwargs=dict(params, t=0.7))(centred)
        return fn
    return deco


def eaten(progress):
    return clamp(float(progress)) if isinstance(progress, (int, float)) else 0.0


def remain(progress, a=0.0, b=1.0):
    """1 -> 0 as progress runs from a to b."""
    return 1.0 - smooth((eaten(progress) - a) / max(b - a, 1e-6))


def scatter(name, n, rx, ry, seed=0):
    r = rng_for(name, seed)
    out = []
    for _ in range(n):
        a = r.uniform(0, TAU)
        d = math.sqrt(r.uniform(0.05, 1.0))
        out.append((math.cos(a) * rx * d, math.sin(a) * ry * d, r.uniform(0, 1)))
    return out


def bites(ctx, p, spots):
    """Clip away circular bites (cx, cy, r, start_progress) as `progress` grows. Caller must ctx.save()/restore()."""
    ctx.rectangle(-600, -600, 1200, 1200)
    for cx, cy, r, s0 in spots:
        k = smooth((eaten(p) - s0) / 0.28)
        if k > 0.01:
            ctx.new_sub_path()
            ctx.arc_negative(cx, cy, r * k, 0, -TAU)
    ctx.clip()


# --------------------------------------------------------------------------- shared vessels
def plate(ctx, rx, c=None, ry=None):
    c = c or pal("snow")
    ry = ry or rx * 0.3
    sh_ground(ctx, rx * 1.05, 0.3)
    cy = -ry - 2
    ell(ctx, 0, cy + 2.5, rx, ry)
    fillp(ctx, dk(c, 0.3))
    ell(ctx, 0, cy, rx, ry)
    ctx.set_source(lingrad(-rx, 0, rx, 0, [(0, lit(c, 0.2)), (1, dk(c, 0.12))]))
    ctx.fill()
    ell(ctx, 0, cy + 0.8, rx * 0.72, ry * 0.7)
    fillp(ctx, dk(c, 0.08))
    ell(ctx, -rx * 0.25, cy - ry * 0.55, rx * 0.35, ry * 0.12, -0.1)
    fillp(ctx, lit(c, 0.6), 0.5)
    return cy, ry


def bowl(ctx, w, h, shell, content=None, level=1.0, band=None):
    """Side-view bowl, base at y=0, rim at y=-h. Returns (rx, ry, y_of_content_surface)."""
    rx, ry = w / 2, w * 0.1
    sh_ground(ctx, rx * 0.95, 0.3)
    box(ctx, -w * 0.2, -5, w * 0.4, 5, 2, dk(shell, 0.2), rim=False)
    ctx.move_to(-rx, -h)
    ctx.curve_to(-rx * 0.98, -h * 0.3, -rx * 0.55, -3, 0, -3)
    ctx.curve_to(rx * 0.55, -3, rx * 0.98, -h * 0.3, rx, -h)
    ctx.close_path()
    ctx.set_source(lingrad(-rx, 0, rx, 0, [(0, lit(shell, 0.22)), (0.55, shell), (1, dk(shell, 0.3))]))
    ctx.fill()
    if band is not None:
        ctx.move_to(-rx * 0.94, -h * 0.72)
        ctx.curve_to(-rx * 0.5, -h * 0.5, rx * 0.5, -h * 0.5, rx * 0.94, -h * 0.72)
        ctx.line_to(rx * 0.88, -h * 0.58)
        ctx.curve_to(rx * 0.5, -h * 0.36, -rx * 0.5, -h * 0.36, -rx * 0.88, -h * 0.58)
        ctx.close_path()
        fillp(ctx, band, 0.9)
    ctx.move_to(-rx * 0.84, -h * 0.82)
    ctx.curve_to(-rx * 0.8, -h * 0.4, -rx * 0.55, -h * 0.16, -rx * 0.3, -h * 0.1)
    ctx.set_source_rgba(*lit(shell, 0.5), 0.35)
    ctx.set_line_width(3)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.stroke()
    ell(ctx, 0, -h, rx, ry)
    fillp(ctx, lit(shell, 0.38))
    ell(ctx, 0, -h + 0.8, rx * 0.92, ry * 0.8)
    fillp(ctx, dk(shell, 0.22))
    cy = -h + 1.0 + (1.0 - clamp(level)) * ry * 0.7
    if content is not None and level > 0.02:
        ell(ctx, 0, cy, rx * (0.88 - 0.05 * (1 - level)), ry * 0.7)
        ctx.set_source(lingrad(0, cy - ry, 0, cy + ry, [(0, lit(content, 0.18)), (1, dk(content, 0.15))]))
        ctx.fill()
    return rx, ry, cy


def tpath(ctx, wt, wb, h, r=5.0):
    ctx.move_to(-wt / 2, -h)
    ctx.line_to(wt / 2, -h)
    ctx.line_to(wb / 2, -r)
    ctx.curve_to(wb / 2, -r * 0.3, wb / 2 - r * 0.3, 0, wb / 2 - r, 0)
    ctx.line_to(-wb / 2 + r, 0)
    ctx.curve_to(-wb / 2 + r * 0.3, 0, -wb / 2, -r * 0.3, -wb / 2, -r)
    ctx.close_path()


def width_at(wt, wb, h, y):
    return wb + (wt - wb) * clamp(-y / h)


def glass(ctx, wt, wb, h, liquid, level=1.0, t=0.0, drips=0, ice=0, foam=None, glass_c=None, fill_a=0.95):
    """Tall tumbler: transparent body, liquid with surface ellipse, optional ice cubes and condensation drips."""
    gc = glass_c or pal("ice")
    sh_ground(ctx, wb * 0.7, 0.28)
    tpath(ctx, wt, wb, h)
    ctx.set_source(lingrad(-wt / 2, 0, wt / 2, 0, [(0, lit(gc, 0.3), 0.32), (0.5, gc, 0.18), (1, dk(gc, 0.2), 0.34)]))
    ctx.fill()
    level = clamp(level)
    if liquid is not None and level > 0.02:
        ly = -4 - (h - 8) * level + 1.4 * math.sin(t * 2.2)
        ctx.save()
        tpath(ctx, wt, wb, h)
        ctx.clip()
        ctx.rectangle(-wt, ly, wt * 2, h)
        ctx.set_source(lingrad(0, ly, 0, 0, [(0, lit(liquid, 0.12), fill_a), (1, dk(liquid, 0.28), fill_a)]))
        ctx.fill()
        ctx.restore()
        w = width_at(wt, wb, h, ly)
        ell(ctx, 0, ly, w / 2 - 1, w * 0.07)
        fillp(ctx, lit(foam or liquid, 0.3 if foam is None else 0.0), 0.95)
        if ice:
            for k in range(ice):
                u = (k + 0.5) / ice
                ix = (u - 0.5) * (w - 22) + 2 * math.sin(t * 1.3 + k * 2.1)
                iy = ly + 5 + 3.5 * math.sin(t * 1.7 + k * 1.9) + (k % 2) * 7
                ctx.save()
                ctx.translate(ix, iy)
                ctx.rotate(0.35 * math.sin(t * 0.8 + k) + k * 0.6)
                rrect(ctx, -7, -7, 14, 14, 3)
                ctx.set_source(lingrad(-7, -7, 7, 7, [(0, lit(pal("ice"), 0.65), 0.78), (1, lit(pal("sky"), 0.35), 0.5)]))
                ctx.fill()
                ctx.restore()
    for k in range(drips):
        ph = (t * 0.14 + k * 0.37) % 1.0
        dx = (-0.32 + 0.3 * (k % 3)) * wt * 0.5 * (1 if k % 2 else -1) + (k - drips / 2) * 4
        dy = -h * 0.82 + ph * h * 0.78
        al = math.sin(math.pi * ph) ** 0.5 * 0.75
        ell(ctx, dx, dy, 1.9, 2.6 + ph * 2.2)
        fillp(ctx, lit(gc, 0.8), al)
    ell(ctx, 0, -h, wt / 2, wt * 0.065)
    fillp(ctx, lit(gc, 0.7), 0.5)
    rrect(ctx, -wt / 2 + 4, -h + 8, 4, h * 0.62, 2)
    fillp(ctx, WHITE_, 0.42)


WHITE_ = (1.0, 1.0, 1.0)


def straw(ctx, x0, y0, x1, y1, c, w=4.5):
    ctx.set_line_width(w)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(x0, y0)
    ctx.line_to(x1, y1)
    ctx.set_source(lingrad(x0, y0, x1, y1, [(0, lit(c, 0.2), 0.95), (1, dk(c, 0.12), 0.95)]))
    ctx.stroke()
    ctx.set_line_width(1.4)
    ctx.move_to(x0 - w * 0.22, y0 + 3)
    ctx.line_to(x1 - w * 0.22, y1)
    setc(ctx, lit(c, 0.6), 0.5)
    ctx.stroke()


def mound(ctx, cx, cy, rx, ry, c, name, grains=30, hi=0.24):
    ball(ctx, cx, cy, rx, ry, c, hi=hi, lo=0.2)
    for gx, gy, k in scatter(name, grains, rx * 0.8, ry * 0.7):
        ell(ctx, cx + gx, cy + gy - ry * 0.1, 2.6, 1.3, k * 2 - 1)
        fillp(ctx, lit(c, 0.28) if k > 0.5 else dk(c, 0.12), 0.8)


def wave_strand(ctx, x0, y0, x1, y1, amp, c, w=2.2, a=0.9, ph=0.0, n=14):
    pts = []
    for i in range(n + 1):
        u = i / n
        pts.append((x0 + (x1 - x0) * u + math.sin(u * 9 + ph) * amp * 0.4, y0 + (y1 - y0) * u + math.sin(u * 11 + ph) * amp))
    stroke_line(ctx, pts, c, w, a)


# =========================================================================== MEALS
@food("nasi_goreng_plate_with_egg", "meal", (110, 96), {}, ("indonesia", "warung", "breakfast", "rice"),
      "Sepiring nasi goreng dengan telur mata sapi, irisan timun-tomat, dan kerupuk.")
def draw_nasi_goreng(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    with placed(ctx, x, y, scale):
        cy, ry = plate(ctx, 52, rgb(color, PALETTE["snow"]))
        k = remain(progress, 0.0, 0.9)
        ctx.save()
        ctx.translate(-30, cy - 20)
        ctx.rotate(-0.25)
        ell(ctx, 0, 0, 20, 21)
        ctx.set_source(radgrad(0, 0, 0, 22, [(0, lit(col("kraft"), 0.45)), (1, col("kraft"))], -6, -6))
        ctx.fill()
        ctx.restore()
        for i, (cx, c) in enumerate(((-22, "leafg"), (-12, "leafg"))):
            ell(ctx, cx, cy + 3, 7, 3.4)
            fillp(ctx, lit(col(c), 0.18))
        ell(ctx, 30, cy + 4, 7, 3.4)
        fillp(ctx, pal("berry"))
        ell(ctx, 29, cy + 3, 4, 1.6)
        fillp(ctx, lit(pal("berry"), 0.3))
        if k > 0.02:
            mound(ctx, -2, cy - 5 * k, 33 * k, 21 * k, pal("walnut"), "nasi_goreng", 34)
            for gx, gy, q in scatter("nasi_goreng_p", 6, 22 * k, 11 * k):
                ell(ctx, -2 + gx, cy - 6 + gy, 2.4, 1.8)
                fillp(ctx, pal("lime") if q > 0.5 else pal("berry"), 0.9)
        e = remain(progress, 0.2, 0.8)
        if e > 0.02:
            ctx.save()
            ctx.translate(14, cy + 2)
            ctx.scale(e, e)
            ctx.move_to(-18, 0)
            ctx.curve_to(-20, -12, -4, -16, 8, -12)
            ctx.curve_to(22, -12, 22, 4, 8, 7)
            ctx.curve_to(-6, 10, -18, 9, -18, 0)
            ctx.close_path()
            ctx.set_source(radgrad(0, 0, 0, 24, [(0, WHITE_), (1, lit(pal("mist"), 0.35))], -6, -6))
            ctx.fill()
            ball(ctx, 2, -2, 6.4, 5.8, pal("gold"))
            ctx.restore()
        steam(ctx, 0, cy - 24, t, h=44, a=0.4 * k)


@food("mie_ayam_bowl", "meal", (96, 98), {}, ("indonesia", "warung", "noodle", "chicken"),
      "Semangkuk mie ayam: mie kuning, ayam kecap, sawi, dan taburan daun bawang.")
def draw_mie_ayam(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    shell = rgb(color, PALETTE["ocean"])
    with placed(ctx, x, y, scale):
        rx, ry, cy = bowl(ctx, 78, 42, shell, col("broth"), 1.0 - 0.5 * eaten(progress), band=lit(shell, 0.45))
        k = remain(progress, 0.0, 0.95)
        if k > 0.02:
            ball(ctx, 0, -42 - 6 * k, rx * 0.84 * k + 2, ry * 1.55 * k + 1, col("noodle"))
            for i in range(7):
                wave_strand(ctx, -26 * k, -42 - 6 * k + i * 1.5, 26 * k, -42 - 10 * k + i * 1.2, 2.5, lit(col("noodle"), 0.25),
                            1.8, 0.8, i * 0.8 + t * 0.0)
            for gx, gy, q in scatter("mie_ayam", 7, 22 * k, 7 * k):
                ball(ctx, gx, -48 - 5 * k + gy, 4.4, 3.2, col("meat") if q > 0.3 else col("char"), rot=q)
            for gx, gy, q in scatter("mie_ayam_s", 6, 24 * k, 8 * k, 2):
                ell(ctx, gx, -50 - 4 * k + gy, 2.4, 1.2, q * 3)
                fillp(ctx, pal("lime"), 0.95)
            ctx.save()
            ctx.translate(19 * k, -46 - 6 * k)
            ctx.rotate(0.6)
            leaf(ctx, 20 * k, 8 * k, col("leafg"), 3)
            ctx.restore()
        steam(ctx, 0, -62, t, h=46, a=0.42 * max(k, 0.3))


@food("bakso_bowl", "meal", (96, 100), {}, ("indonesia", "street", "soup", "meatball"),
      "Bakso kuah hangat: bola daging, mie, tahu, bawang goreng, dan uap.")
def draw_bakso(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    shell = rgb(color, PALETTE["snow"])
    with placed(ctx, x, y, scale):
        rx, ry, cy = bowl(ctx, 80, 44, shell, col("broth"), 1.0 - 0.45 * eaten(progress), band=pal("berry"))
        for i in range(5):
            wave_strand(ctx, -26, cy - 2 + i * 1.3, 24, cy + i * 1.4, 2.4, col("rice"), 2, 0.9, i)
        for i, (bx, by, r) in enumerate(((-16, 2, 10.5), (8, -2, 11.5), (22, 3, 9.5), (-2, 6, 9.0))):
            k = remain(progress, 0.15 + i * 0.17, 0.4 + i * 0.17)
            if k > 0.02:
                ball(ctx, bx, cy + by - 3, r * k, r * 0.82 * k, mix(pal("tan"), pal("mist"), 0.35), hi=0.3)
        ell(ctx, 2, cy + 6, 6, 2.6)
        fillp(ctx, col("fry"), 0.9)
        for gx, gy, q in scatter("bakso", 10, 28, 6):
            ell(ctx, gx, cy + gy - 2, 2.2, 1.0, q * 3)
            fillp(ctx, lit(pal("gold"), 0.1) if q > 0.4 else pal("lime"), 0.95)
        steam(ctx, 0, cy - 8, t, h=48, a=0.42)


@food("soto_bowl", "meal", (96, 100), {}, ("indonesia", "soup", "chicken", "breakfast"),
      "Soto ayam kuah kuning dengan telur rebus, suwiran ayam, dan jeruk nipis.")
def draw_soto(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    shell = rgb(color, PALETTE["teal"])
    with placed(ctx, x, y, scale):
        rx, ry, cy = bowl(ctx, 80, 44, shell, col("soto"), 1.0 - 0.5 * eaten(progress), band=lit(shell, 0.4))
        for gx, gy, q in scatter("soto", 14, 28, 6):
            ell(ctx, gx, cy + gy, 3.4, 1.2, q * 3)
            fillp(ctx, lit(pal("tan"), 0.2), 0.95)
        k = remain(progress, 0.1, 0.5)
        if k > 0.02:
            ctx.save()
            ctx.translate(-12, cy - 1)
            ctx.scale(k, k)
            ell(ctx, 0, 0, 13, 9)
            fillp(ctx, pal("snow"))
            ball(ctx, 1, 0, 6.2, 5, pal("gold"))
            ctx.restore()
        k2 = remain(progress, 0.3, 0.7)
        if k2 > 0.02:
            ctx.save()
            ctx.translate(26, cy - 7)
            ctx.scale(k2, k2)
            ctx.move_to(-10, 4)
            ctx.curve_to(-8, -9, 8, -9, 10, 4)
            ctx.close_path()
            ctx.set_source(lingrad(0, -9, 0, 4, [(0, lit(pal("lime"), 0.1)), (1, dk(pal("lime"), 0.25))]))
            ctx.fill()
            ctx.restore()
        for gx, gy, q in scatter("soto_s", 6, 22, 5, 3):
            ell(ctx, gx + 8, cy + gy, 2.2, 1.2)
            fillp(ctx, pal("lime"), 0.95)
        steam(ctx, 0, cy - 8, t, h=48, a=0.4)


@food("sate_skewers_plate", "meal", (118, 70), {}, ("indonesia", "street", "grill", "peanut"),
      "Sepiring sate ayam dengan bumbu kacang dan dua potong lontong.")
def draw_sate(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    with placed(ctx, x, y, scale):
        cy, ry = plate(ctx, 58, rgb(color, PALETTE["cream"]), 17)
        for i in range(5):
            ang = -0.32 + i * 0.16
            ctx.save()
            ctx.translate(-10, cy - 1 + (i - 2) * 3.6)
            ctx.rotate(ang * 0.4)
            stroke_line(ctx, [(-44, 0), (48, 0)], lit(pal("wood"), 0.3), 2.0)
            for j in range(4):
                k = remain(progress, 0.05 * i + 0.1 * j, 0.45 + 0.12 * j)
                if k > 0.02:
                    ball(ctx, -26 + j * 12, 0, 6.4 * k, 5.4 * k, col("meat") if (i + j) % 2 else dk(col("meat"), 0.1))
                    ell(ctx, -27 + j * 12, -2.4, 3.2 * k, 1.2 * k)
                    fillp(ctx, col("char"), 0.7)
            ctx.restore()
        ell(ctx, 38, cy + 5, 13, 5)
        fillp(ctx, pal("plum"))
        ell(ctx, 38, cy + 3.6, 10.5, 3.6)
        ctx.set_source(lingrad(30, cy, 46, cy + 6, [(0, lit(pal("tan"), 0.0)), (1, dk(pal("walnut"), 0.1))]))
        ctx.fill()
        for i in range(2):
            k = remain(progress, 0.5 + i * 0.2, 0.9 + i * 0.1)
            if k > 0.02:
                box(ctx, -52 + i * 14 - 6, cy + 2 - 5 * k + i * 4, 18 * k, 12 * k, 4, col("rice"), horiz=False)
        steam(ctx, -10, cy - 12, t, h=34, a=0.32, spread=14)


@food("gorengan_basket", "snack", (104, 82), {}, ("indonesia", "street", "fried", "snack"),
      "Keranjang gorengan hangat: bakwan, tempe, dan pisang goreng, plus cabai rawit.")
def draw_gorengan(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    wick = rgb(color, PALETTE["wood"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 50, 0.3)
        k0 = remain(progress, 0.0, 0.9)
        items = [(-26, -34, 0), (0, -38, 1), (24, -33, 2), (-12, -44, 1), (14, -46, 0), (-34, -42, 2)]
        for i, (ix, iy, kind_) in enumerate(items):
            k = remain(progress, 0.08 * i, 0.5 + 0.08 * i)
            if k < 0.02:
                continue
            ctx.save()
            ctx.translate(ix, iy)
            ctx.scale(k, k)
            if kind_ == 0:
                ball(ctx, 0, 0, 14, 10, col("fry"))
                for gx, gy, q in scatter(f"bakwan{i}", 5, 9, 6):
                    ell(ctx, gx, gy, 2.4, 1.6, q)
                    fillp(ctx, pal("lime") if q > 0.5 else pal("coral"), 0.85)
            elif kind_ == 1:
                rrect(ctx, -14, -8, 28, 16, 4)
                ctx.set_source(lingrad(0, -8, 0, 8, [(0, lit(pal("amber"), 0.2)), (1, dk(col("fry"), 0.25))]))
                ctx.fill()
                for gx, gy, q in scatter(f"tempe{i}", 6, 10, 4):
                    ell(ctx, gx, gy, 1.6, 1.1)
                    fillp(ctx, lit(pal("cream"), 0.0), 0.8)
            else:
                ctx.rotate(-0.4)
                ball(ctx, 0, 0, 17, 6.2, lit(pal("amber"), 0.1))
            ctx.restore()
        if k0 > 0.02:
            for i in range(3):
                stroke_line(ctx, [(30 + i * 2, -50 - i), (40 + i * 3, -58 - i * 2)], pal("lime") if i != 1 else pal("berry"), 2.6)
        ctx.move_to(-46, -42)
        ctx.curve_to(-48, -10, -34, -2, 0, -2)
        ctx.curve_to(34, -2, 48, -10, 46, -42)
        ctx.close_path()
        ctx.set_source(lingrad(-46, 0, 46, 0, [(0, lit(wick, 0.2)), (0.6, wick), (1, dk(wick, 0.3))]))
        ctx.fill()
        for r_ in range(4):
            yy = -34 + r_ * 8
            rrect(ctx, -46 + r_ * 2.5, yy, 92 - r_ * 5, 3.2, 1.6)
            fillp(ctx, lit(wick, 0.35), 0.5)
        for c_ in range(-3, 4):
            stroke_line(ctx, [(c_ * 12, -40), (c_ * 10, -4)], dk(wick, 0.25), 1.6, 0.4)
        ell(ctx, 0, -42, 46, 7)
        fillp(ctx, lit(wick, 0.3))
        steam(ctx, 0, -50, t, h=36, a=0.3 * k0, spread=14)


@food("martabak_box", "snack", (112, 70), {}, ("indonesia", "street", "sweet", "night"),
      "Kotak martabak manis terbuka, potongan bersusun dengan cokelat dan keju.")
def draw_martabak(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    kr = rgb(color, PALETTE["kraft"]) if color else col("kraft")
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 58, 0.3)
        # Open takeaway box: lid standing up behind, low front wall, so the slabs are the hero (not a closed crate).
        poly(ctx, [(-50, -34), (50, -34), (44, -76), (-44, -76)])
        hfill(ctx, lit(kr, 0.08), -50, 50, 0.15, 0.25)
        ctx.arc(0, -56, 11, 0, math.tau)
        fillp(ctx, pal("berry"), 0.85)
        ctx.arc(0, -56, 6, 0, math.tau)
        fillp(ctx, lit(kr, 0.35))
        poly(ctx, [(-54, -14), (-46, -36), (46, -36), (54, -14)])
        fillp(ctx, dk(kr, 0.22))
        poly(ctx, [(-50, -16), (-43, -33), (43, -33), (50, -16)])
        fillp(ctx, lit(pal("mist") if "mist" in PALETTE else kr, 0.55), 0.9)  # waxed paper
        for r_, (py, w, x0) in enumerate(((-34, 20, -42), (-25, 23, -47))):
            for c_ in range(4):
                n = r_ * 4 + c_
                k = remain(progress, n * 0.1, 0.25 + n * 0.1)
                if k < 0.02:
                    continue
                px = x0 + c_ * (w + 1.5)
                hgt = 4 + 7 * k
                rrect(ctx, px, py + 11 - hgt, w, hgt, 2)  # cake side with holes
                ctx.set_source(lingrad(0, py, 0, py + 11, [(0, lit(col("fry"), 0.15)), (1, dk(col("fry"), 0.18))]))
                ctx.fill()
                for j in range(3):
                    ell(ctx, px + 4 + j * (w - 8) / 2, py + 11 - hgt * 0.45, 1.2, 1.8)
                    fillp(ctx, dk(col("fry"), 0.3), 0.7)
                rrect(ctx, px, py + 8 - hgt, w, 5, 2)  # chocolate + cheese top
                ctx.set_source(lingrad(px, 0, px + w, 0, [(0, lit(pal("coffee"), 0.1)), (1, dk(pal("coffee"), 0.15))]))
                ctx.fill()
                rrect(ctx, px + 3, py + 8.6 - hgt, w - 8, 1.6, 0.8)
                fillp(ctx, lit(pal("gold"), 0.25), 0.9)
        poly(ctx, [(-54, -14), (54, -14), (50, 0), (-50, 0)])
        hfill(ctx, kr, -54, 54, 0.2, 0.3)
        poly(ctx, [(-54, -14), (54, -14), (53, -11), (-53, -11)])
        fillp(ctx, lit(kr, 0.18))
        steam(ctx, 0, -40, t, h=30, a=0.26, spread=18)


@food("nasi_bungkus_banana_leaf", "meal", (100, 66), {}, ("indonesia", "warung", "takeaway", "rice"),
      "Nasi bungkus daun pisang terbuka: nasi, orek tempe, telur, dan sambal.")
def draw_nasi_bungkus(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    lf = rgb(color, PALETTE["forest"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 52, 0.3)
        poly(ctx, [(-48, -8), (-30, -34), (30, -34), (48, -8), (30, 0), (-30, 0)])
        ctx.set_source(lingrad(-48, 0, 48, 0, [(0, lit(lf, 0.1)), (1, dk(lf, 0.25))]))
        ctx.fill()
        for i in range(-3, 4):
            stroke_line(ctx, [(i * 12, -17), (i * 15, -2)], lit(lf, 0.4), 1.2, 0.35)
        poly(ctx, [(-46, -8), (-34, -32), (-26, -8)])
        fillp(ctx, lit(lf, 0.18), 0.6)
        poly(ctx, [(46, -8), (34, -32), (26, -8)])
        fillp(ctx, dk(lf, 0.1), 0.6)
        ell(ctx, 0, -14, 34, 13)
        fillp(ctx, lit(lf, 0.06))
        k = remain(progress, 0.0, 0.9)
        if k > 0.02:
            mound(ctx, -6, -21, 22 * k, 14 * k, col("rice"), "nasi_bungkus", 22, 0.1)
            ell(ctx, 18, -14, 11 * k, 5 * k)
            fillp(ctx, col("meat"))
            for gx, gy, q in scatter("orek", 8, 9 * k, 3 * k):
                ell(ctx, 18 + gx, -14 + gy, 2, 1.2, q)
                fillp(ctx, lit(col("meat"), 0.3) if q > 0.5 else col("char"))
            ctx.save()
            ctx.translate(12, -26)
            ctx.scale(k, k)
            ball(ctx, 0, 0, 9, 7, pal("snow"))
            ball(ctx, 0, 0, 3.6, 3.2, pal("gold"))
            ctx.restore()
            ball(ctx, -26, -13, 5 * k, 3 * k, pal("coral"))
        steam(ctx, 0, -32, t, h=30, a=0.3 * k)


@food("rice_cooker_scoop_bowl", "meal", (96, 96), {}, ("indonesia", "home", "rice", "staple"),
      "Semangkuk nasi putih panas dengan centong, uapnya terus mengepul.")
def draw_rice_bowl(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    shell = rgb(color, PALETTE["violet"]) if color else mix(pal("blue"), pal("mist"), 0.2)
    with placed(ctx, x, y, scale):
        rx, ry, cy = bowl(ctx, 68, 38, shell, None, 1.0, band=lit(shell, 0.5))
        k = remain(progress, 0.0, 0.95)
        if k > 0.02:
            mound(ctx, 0, -38 - 8 * k, 31 * k + 2, 17 * k + 1, col("rice"), "rice_bowl", 40, 0.16)
        ctx.save()
        ctx.translate(36, -36)
        ctx.rotate(0.35)
        box(ctx, -3, -34, 6, 38, 3, pal("wood"), horiz=True)
        ball(ctx, 0, -38, 11, 9, lit(pal("wood"), 0.1))
        ctx.restore()
        steam(ctx, -2, -56 - 6 * k, t, h=50, a=0.5 * max(k, 0.2), spread=9)


@food("tempe_tahu_plate", "meal", (104, 62), {}, ("indonesia", "home", "tofu", "tempeh"),
      "Piring tahu dan tempe goreng dengan cabai rawit dan sambal.")
def draw_tempe_tahu(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    with placed(ctx, x, y, scale):
        cy, ry = plate(ctx, 52, rgb(color, PALETTE["mint"]) if color else lit(pal("teal"), 0.6), 15)
        for i in range(3):
            k = remain(progress, i * 0.12, 0.35 + i * 0.15)
            if k > 0.02:
                ctx.save()
                ctx.translate(-28 + i * 17, cy - 5 - i % 2 * 3)
                ctx.scale(k, k)
                poly(ctx, [(-10, -4), (8, -7), (12, 3), (-8, 7)])
                ctx.set_source(lingrad(0, -7, 0, 7, [(0, lit(pal("gold"), 0.1)), (1, dk(col("fry"), 0.15))]))
                ctx.fill()
                ball(ctx, 0, 0, 6.5, 3.5, lit(pal("gold"), 0.4), a=0.5)
                ctx.restore()
        for i in range(3):
            k = remain(progress, 0.2 + i * 0.12, 0.6 + i * 0.12)
            if k > 0.02:
                ctx.save()
                ctx.translate(14 + i * 4, cy - 12 + i * 5)
                ctx.scale(k, k)
                rrect(ctx, -13, -5, 26, 10, 3)
                ctx.set_source(lingrad(0, -5, 0, 5, [(0, lit(col("fry"), 0.1)), (1, dk(col("fry"), 0.3))]))
                ctx.fill()
                for j in range(5):
                    ell(ctx, -9 + j * 4.5, -1 + (j % 2) * 2, 1.4, 1.0)
                    fillp(ctx, pal("cream"), 0.8)
                ctx.restore()
        ell(ctx, 38, cy + 2, 9, 3.5)
        fillp(ctx, pal("plum"))
        ell(ctx, 38, cy + 1, 7, 2.4)
        fillp(ctx, pal("berry"))
        for i in range(3):
            stroke_line(ctx, [(-8 + i * 5, cy + 10), (-2 + i * 5, cy + 9)], pal("lime") if i != 1 else pal("coral"), 2.4)
        steam(ctx, 0, cy - 14, t, h=26, a=0.28, spread=16)


@food("rendang_plate", "meal", (110, 80), {}, ("indonesia", "padang", "beef", "festive"),
      "Piring nasi Padang: rendang daging, nasi putih, daun singkong, sambal hijau.")
def draw_rendang(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    with placed(ctx, x, y, scale):
        cy, ry = plate(ctx, 54, rgb(color, PALETTE["snow"]), 18)
        k = remain(progress, 0.0, 0.9)
        mound(ctx, -20, cy - 6 * k, 24 * k, 16 * k, col("rice"), "rendang_rice", 24, 0.12) if k > 0.02 else None
        for i, (bx, by) in enumerate(((8, -4), (26, 2), (14, 7))):
            kk = remain(progress, 0.1 + i * 0.15, 0.5 + i * 0.15)
            if kk > 0.02:
                ball(ctx, bx, cy + by - 3, 11 * kk, 8 * kk, mix(pal("walnut"), pal("berry"), 0.25), rot=i)
                ell(ctx, bx - 3, cy + by - 6, 4.4 * kk, 1.7 * kk, -0.3)
                fillp(ctx, lit(pal("tan"), 0.2), 0.55)
        ctx.save()
        ctx.translate(-36, cy + 5)
        ctx.rotate(-0.5)
        leaf(ctx, 24, 8, col("leafg"), 3)
        ctx.restore()
        ell(ctx, 38, cy + 8, 8, 3)
        fillp(ctx, lit(pal("green"), 0.0), 0.95)
        steam(ctx, -4, cy - 20, t, h=36, a=0.34)


@food("ketupat_pair", "festive", (84, 92), {}, ("indonesia", "lebaran", "rice", "festive"),
      "Sepasang ketupat anyaman janur, siap menemani opor di hari raya.")
def draw_ketupat(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    g = rgb(color, PALETTE["green"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 44, 0.3)
        for s, (cx, cyy, rot, sz) in enumerate(((-18, -34, 0.18, 30), (20, -32, -0.12, 27))):
            k = remain(progress, s * 0.4, 0.5 + s * 0.4)
            if k < 0.02:
                continue
            ctx.save()
            ctx.translate(cx, cyy)
            ctx.rotate(rot + 0.03 * math.sin(t * 1.4 + s))
            ctx.scale(k, k)
            poly(ctx, [(0, -sz), (sz * 0.88, 0), (0, sz), (-sz * 0.88, 0)])
            ctx.set_source(lingrad(-sz, -sz, sz, sz, [(0, lit(g, 0.2)), (1, dk(g, 0.3))]))
            ctx.fill()
            for j in range(-2, 3):
                o = j * sz * 0.32
                stroke_line(ctx, [(o - sz * 0.45, -sz * 0.45 + 0), (o + sz * 0.45, sz * 0.45)], lit(g, 0.45), 1.8, 0.42)
                stroke_line(ctx, [(o + sz * 0.45, -sz * 0.45), (o - sz * 0.45, sz * 0.45)], dk(g, 0.3), 1.8, 0.4)
            ball(ctx, 0, -sz - 3, 3, 4, dk(g, 0.1))
            for tx in (-3, 0, 3):
                stroke_line(ctx, [(tx * 0.5, -sz - 5), (tx * 1.6, -sz - 14)], lit(g, 0.1), 1.8)
            ctx.restore()


@food("kue_lapis_slices", "snack", (96, 62), {}, ("indonesia", "traditional", "sweet", "layered"),
      "Irisan kue lapis berlapis merah muda dan putih di atas piring kecil.")
def draw_kue_lapis(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    pk = rgb(color, PALETTE["rose"])
    with placed(ctx, x, y, scale):
        cy, ry = plate(ctx, 46, pal("snow"), 13)
        for i in range(3):
            k = remain(progress, i * 0.28, 0.35 + i * 0.28)
            if k < 0.02:
                continue
            ctx.save()
            ctx.translate(-22 + i * 22, cy + 2 - 4 * i % 2)
            ctx.scale(k, k)
            for j in range(6):
                yy = -32 + j * 5
                poly(ctx, [(-10, yy), (10, yy - 4), (10, yy + 1), (-10, yy + 5)])
                c = pk if j % 2 == 0 else lit(pal("cream"), 0.4)
                fillp(ctx, c if j % 2 else lit(c, 0.05))
            poly(ctx, [(-10, -32), (10, -36), (16, -34), (-4, -30)])
            fillp(ctx, lit(pk, 0.5))
            poly(ctx, [(10, -36), (16, -34), (16, -2), (10, 0)])
            fillp(ctx, dk(pk, 0.28), 0.7)
            ctx.restore()


# =========================================================================== DRINKS
@food("es_teh_glass", "drink", (62, 108), {}, ("indonesia", "warung", "cold", "tea"),
      "Es teh manis dalam gelas tinggi: es batu bergoyang, embun mengalir.")
def draw_es_teh(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    tea = rgb(color, PALETTE["amber"]) if color else mix(pal("amber"), pal("walnut"), 0.35)
    with placed(ctx, x, y, scale):
        lvl = 0.86 * (1 - 0.8 * eaten(progress))
        straw(ctx, 8, -52, 18, -104, pal("teal"))
        glass(ctx, 50, 38, 88, tea, lvl, t, drips=4, ice=4 if lvl > 0.3 else 0)
        straw(ctx, 8, -52, 12, -62, pal("teal"))
        ctx.save()
        ctx.translate(-22, -88)
        ell(ctx, 0, 0, 9, 9)
        fillp(ctx, pal("gold"), 0.95)
        ell(ctx, 0, 0, 6.5, 6.5)
        fillp(ctx, lit(pal("lime"), 0.55), 0.9)
        ctx.restore()


@food("kopi_tubruk_glass", "drink", (70, 76), {}, ("indonesia", "warung", "hot", "coffee"),
      "Kopi tubruk di gelas kecil dengan ampas di dasar, piring alas, dan uap.")
def draw_kopi_tubruk(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    cof = rgb(color, PALETTE["coffee"])
    with placed(ctx, x, y, scale):
        ell(ctx, 0, -3, 36, 8)
        fillp(ctx, dk(pal("snow"), 0.3))
        ell(ctx, 0, -5, 36, 8)
        fillp(ctx, pal("snow"))
        ell(ctx, 0, -5, 25, 5)
        fillp(ctx, dk(pal("snow"), 0.1))
        lvl = 0.8 * (1 - 0.85 * eaten(progress))
        ctx.save()
        ctx.translate(0, -4)
        glass(ctx, 38, 32, 48, cof, lvl, t)
        ctx.restore()
        ell(ctx, 0, -6, 15, 2.2)
        fillp(ctx, dk(cof, 0.3), 0.8)
        stroke_line(ctx, [(20, -8), (46, -22)], lit(pal("mist"), 0.3), 2.4)
        ell(ctx, 46, -22, 4, 2.6, -0.5)
        fillp(ctx, lit(pal("mist"), 0.35))
        steam(ctx, 0, -50 * lvl - 12, t, h=40, a=0.42 * max(lvl, 0.3), spread=7)


@food("kopi_sachet_cup", "drink", (96, 80), {}, ("indonesia", "home", "hot", "coffee"),
      "Cangkir kopi sachet dengan bungkus sachet kosong tergeletak di samping.")
def draw_kopi_sachet(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["cream"]) if color else pal("snow")
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 46, 0.3)
        ctx.set_line_width(7)
        ctx.arc(14, -22, 10, -1.4, 1.4)
        setc(ctx, dk(c, 0.15))
        ctx.stroke()
        ctx.move_to(-20, -40)
        ctx.curve_to(-20, -4, -10, 0, 0, 0)
        ctx.curve_to(10, 0, 20, -4, 20, -40)
        ctx.close_path()
        hfill(ctx, c, -20, 20, 0.15, 0.22)
        ell(ctx, 0, -40, 20, 6)
        fillp(ctx, lit(c, 0.3))
        lvl = 0.9 * (1 - 0.8 * eaten(progress))
        ell(ctx, 0, -38.5 + (1 - lvl) * 4, 17, 4.6)
        ctx.set_source(lingrad(-17, -42, 17, -36, [(0, pal("tan")), (1, pal("coffee"))]))
        ctx.fill()
        ell(ctx, -6, -39, 5, 1.2, -0.1)
        fillp(ctx, lit(pal("tan"), 0.4), 0.6)
        ctx.save()
        ctx.translate(40, -4)
        ctx.rotate(-0.2)
        rrect(ctx, -2, -6, 38, 11, 2)
        ctx.set_source(lingrad(0, -6, 0, 5, [(0, lit(pal("gold"), 0.1)), (1, col("fry"))]))
        ctx.fill()
        poly(ctx, [(-2, -6), (2, -6), (2, 5), (-2, 5)])
        fillp(ctx, dk(pal("gold"), 0.2))
        rrect(ctx, 8, -3, 20, 2, 1)
        fillp(ctx, lit(pal("cream"), 0.3), 0.7)
        ctx.restore()
        steam(ctx, 0, -46, t, h=38, a=0.4 * max(lvl, 0.3), spread=7)


@food("teh_botol_style_bottle", "drink", (36, 112), {}, ("indonesia", "cold", "tea", "bottle"),
      "Botol kaca teh manis polos tanpa label, berembun dan dingin.")
def draw_teh_botol(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    liq = rgb(color, PALETTE["bark"]) if color else mix(pal("walnut"), pal("amber"), 0.3)
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 24, 0.3)
        def body():
            ctx.move_to(-5, -106)
            ctx.line_to(5, -106)
            ctx.line_to(6, -90)
            ctx.curve_to(6, -78, 17, -74, 17, -58)
            ctx.line_to(17, -6)
            ctx.curve_to(17, -1, 14, 0, 10, 0)
            ctx.line_to(-10, 0)
            ctx.curve_to(-14, 0, -17, -1, -17, -6)
            ctx.line_to(-17, -58)
            ctx.curve_to(-17, -74, -6, -78, -6, -90)
            ctx.close_path()
        body()
        ctx.set_source(lingrad(-17, 0, 17, 0, [(0, lit(liq, 0.18)), (0.5, liq), (1, dk(liq, 0.35))]))
        ctx.fill()
        lvl = clamp(1 - 0.85 * eaten(progress))
        if lvl < 0.98:
            ctx.save()
            body()
            ctx.clip()
            top = -74 + (1 - lvl) * 70
            ctx.rectangle(-20, -110, 40, top + 110)
            fillp(ctx, lit(pal("ice"), 0.2), 0.3)
            ctx.restore()
        box(ctx, -7, -112, 14, 7, 2, pal("gold"), hi=0.3, horiz=True)
        rrect(ctx, -12, -50, 4, 38, 2)
        fillp(ctx, WHITE_, 0.35)
        for k in range(3):
            ph = (t * 0.16 + k * 0.33) % 1.0
            ell(ctx, -9 + k * 9, -66 + ph * 56, 1.6, 2.2 + ph * 2)
            fillp(ctx, WHITE_, math.sin(math.pi * ph) * 0.6)


@food("es_kelapa_muda", "drink", (78, 100), {}, ("indonesia", "tropical", "cold", "coconut"),
      "Es kelapa muda: kelapa hijau terbuka dengan sedotan, sendok, dan daging kelapa.")
def draw_es_kelapa(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    g = rgb(color, PALETTE["green"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 40, 0.3)
        ball(ctx, 0, -32, 33, 31, g, hi=0.3)
        ctx.save()
        ell(ctx, 0, -32, 33, 31)
        ctx.clip()
        ell(ctx, 0, -2, 22, 7)
        fillp(ctx, dk(g, 0.25), 0.8)
        ctx.restore()
        ell(ctx, 0, -58, 21, 7)
        fillp(ctx, lit(pal("cream"), 0.3))
        ell(ctx, 0, -58, 17, 5)
        ctx.set_source(lingrad(0, -62, 0, -52, [(0, lit(pal("mint"), 0.5)), (1, lit(pal("ice"), 0.2))]))
        ctx.fill()
        lvl = remain(progress, 0.0, 0.9)
        for i in range(4):
            if lvl > 0.2 + i * 0.1:
                ell(ctx, -9 + i * 6, -57 + (i % 2) * 2 + 1.0 * math.sin(t * 1.5 + i), 3.4, 2.2)
                fillp(ctx, WHITE_, 0.85)
        straw(ctx, 6, -56, 22, -98, pal("rose"))
        stroke_line(ctx, [(-8, -56), (-26, -86)], lit(pal("mist"), 0.3), 2.6)
        ell(ctx, -27, -88, 4, 5, 0.5)
        fillp(ctx, lit(pal("mist"), 0.3))
        rrect(ctx, -28, -22, 5, 24, 2.5)
        fillp(ctx, lit(g, 0.5), 0.3)


@food("jus_alpukat_glass", "drink", (62, 104), {}, ("indonesia", "cold", "avocado", "sweet"),
      "Jus alpukat kental dengan saus cokelat, sedotan, dan busa tipis.")
def draw_jus_alpukat(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    av = rgb(color, PALETTE["lime"])
    with placed(ctx, x, y, scale):
        lvl = 0.9 * (1 - 0.82 * eaten(progress))
        straw(ctx, 8, -50, 16, -100, pal("coral"))
        glass(ctx, 48, 34, 82, av, lvl, t, drips=2, foam=lit(av, 0.5))
        ctx.save()
        tpath(ctx, 48, 34, 82)
        ctx.clip()
        for i in range(3):
            xx = -14 + i * 12
            ctx.move_to(xx, -4 - 82 * lvl)
            ctx.curve_to(xx + 3, -14 - 82 * lvl, xx - 3, -24 - 82 * lvl, xx + 1, -32 - 82 * lvl + i * 4)
            ctx.set_line_width(3.2)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            setc(ctx, pal("coffee"), 0.9)
            ctx.stroke()
        ctx.restore()
        ell(ctx, 0, -4 - 82 * lvl, 14, 3.2)
        fillp(ctx, pal("coffee"), 0.9)


@food("boba_milk_tea", "drink", (62, 126), {}, ("global", "cafe", "cold", "tea"),
      "Boba milk tea: pearl hitam di dasar, teh susu krem, sedotan besar.")
def draw_boba(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    milk = rgb(color, PALETTE["tan"]) if color else mix(pal("tan"), pal("cream"), 0.5)
    with placed(ctx, x, y, scale):
        lvl = 0.88 * (1 - 0.75 * eaten(progress))
        straw(ctx, 6, -72, 14, -122, pal("teal"), 7.0)
        glass(ctx, 52, 40, 92, milk, lvl, t, drips=3, fill_a=0.97)
        ctx.save()
        tpath(ctx, 52, 40, 92)
        ctx.clip()
        for i in range(12):
            r = 5.2
            bx = -14 + (i % 4) * 9.4 + (i // 4) * 2
            by = -r - (i // 4) * 8.6 + 1.2 * math.sin(t * 1.6 + i)
            ball(ctx, bx, by, r, r, pal("coffee"), hi=0.3)
        ctx.restore()
        ell(ctx, 0, -93, 26, 6)
        fillp(ctx, lit(pal("snow"), 0.0), 0.95)
        ell(ctx, 0, -94, 22, 4.2)
        fillp(ctx, lit(pal("mist"), 0.35), 0.9)
        straw(ctx, 6, -92, 12, -112, pal("teal"), 7.0)


@food("water_galon_glass", "drink", (54, 80), {}, ("indonesia", "home", "water", "glass"),
      "Segelas air putih dari galon dengan gelembung kecil yang naik.")
def draw_water_glass(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    w = rgb(color, PALETTE["ice"])
    with placed(ctx, x, y, scale):
        lvl = 0.84 * (1 - 0.88 * eaten(progress))
        glass(ctx, 40, 32, 68, w, lvl, t, drips=0)
        for k in range(4):
            ph = (t * 0.25 + k * 0.25) % 1.0
            top = 60 * lvl
            ball(ctx, -8 + k * 5.5 + math.sin(ph * 9 + k) * 1.4, -6 - ph * top, 1.5 + (k % 2), 1.5 + (k % 2), WHITE_,
                 hi=0.0, lo=0.0, a=math.sin(math.pi * ph) * 0.7)


@food("es_cendol_glass", "drink", (62, 104), {}, ("indonesia", "traditional", "cold", "sweet"),
      "Es cendol: cendol hijau, santan, gula aren, dan serutan es.")
def draw_cendol(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    gr = rgb(color, PALETTE["green"])
    with placed(ctx, x, y, scale):
        lvl = 0.88 * (1 - 0.8 * eaten(progress))
        straw(ctx, 8, -52, 18, -100, pal("rose"))
        glass(ctx, 50, 36, 84, pal("cream"), lvl, t, drips=3)
        ctx.save()
        tpath(ctx, 50, 36, 84)
        ctx.clip()
        ctx.rectangle(-30, -80 * lvl + 10, 60, 40 * lvl)
        ctx.set_source(lingrad(0, -80 * lvl, 0, -30, [(0, pal("terracotta"), 0.0), (1, pal("terracotta"), 0.85)]))
        ctx.fill()
        for i in range(8):
            ang = i * 0.9
            ax, ay = -10 + (i % 3) * 9, -8 - (i // 3) * 8
            stroke_line(ctx, [(ax, ay), (ax + 7 * math.cos(ang), ay - 4 * math.sin(ang * 0.7))], gr, 3.4, 0.95)
        ctx.restore()
        ell(ctx, 0, -4 - 80 * lvl, 17, 4)
        fillp(ctx, lit(pal("ice"), 0.6), 0.95)
        ball(ctx, 0, -8 - 80 * lvl, 12, 6, lit(pal("snow"), 0.0), hi=0.0)


@food("bubur_ayam_bowl", "meal", (96, 90), {}, ("indonesia", "breakfast", "porridge", "street"),
      "Bubur ayam hangat dengan suwiran ayam, cakwe, bawang goreng, dan daun bawang.")
def draw_bubur(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    shell = rgb(color, PALETTE["gold"]) if color else mix(pal("gold"), pal("snow"), 0.4)
    with placed(ctx, x, y, scale):
        rx, ry, cy = bowl(ctx, 76, 40, shell, col("rice"), 1.0 - 0.3 * eaten(progress), band=pal("teal"))
        k = remain(progress, 0.0, 0.95)
        if k > 0.02:
            ball(ctx, 0, -40 - 4 * k, rx * 0.86 * k + 2, ry * 1.3 * k + 1, lit(col("rice"), 0.1))
            for gx, gy, q in scatter("bubur", 8, 22 * k, 6 * k):
                ball(ctx, gx, -44 - 3 * k + gy, 4.2, 2.8, col("meat"), rot=q)
            for gx, gy, q in scatter("bubur_s", 9, 24 * k, 6 * k, 4):
                ell(ctx, gx, -46 - 2 * k + gy, 2.2, 1.0, q * 3)
                fillp(ctx, pal("lime") if q > 0.5 else col("fry"), 0.95)
            for i in range(2):
                ctx.save()
                ctx.translate(-8 + i * 22, -48 - 4 * k)
                ctx.rotate(-0.5 + i)
                rrect(ctx, -10, -3, 20, 6, 3)
                ctx.set_source(lingrad(0, -3, 0, 3, [(0, lit(col("fry"), 0.2)), (1, col("fry"))]))
                ctx.fill()
                ctx.restore()
        steam(ctx, 0, -56, t, h=44, a=0.4 * max(k, 0.3))


# =========================================================================== SNACKS & GLOBAL
@food("instant_noodle_bowl", "meal", (96, 96), {}, ("global", "kos", "noodle", "late_night"),
      "Mi instan rebus polos dalam mangkuk, dengan telur dan sawi, masih mengepul.")
def draw_instant_noodle(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    shell = rgb(color, PALETTE["coral"]) if color else mix(pal("coral"), pal("terracotta"), 0.45)
    with placed(ctx, x, y, scale):
        rx, ry, cy = bowl(ctx, 78, 44, shell, col("broth"), 1.0 - 0.4 * eaten(progress), band=lit(shell, 0.55))
        k = remain(progress, 0.0, 0.95)
        if k > 0.02:
            for i in range(9):
                wave_strand(ctx, -28 * k, -44 - i * 1.4 * k, 26 * k, -50 - i * 0.8 * k, 3.4, col("noodle") if i % 2 else lit(col("noodle"), 0.2),
                            2.6, 0.95, i * 0.7 + 0.4 * math.sin(t * 1.2 + i) * 0)
            ctx.save()
            ctx.translate(14 * k, -52 - 3 * k)
            ctx.scale(k, k)
            ell(ctx, 0, 0, 11, 7)
            fillp(ctx, pal("snow"))
            ball(ctx, 0, 0, 4.8, 3.8, pal("gold"))
            ctx.restore()
            ctx.save()
            ctx.translate(-18 * k, -48)
            ctx.rotate(-0.6)
            leaf(ctx, 18 * k, 7 * k, col("leafg"), 3)
            ctx.restore()
        steam(ctx, 0, -58, t, h=48, a=0.45 * max(k, 0.3))


@food("bread_and_jam", "snack", (110, 62), {}, ("global", "breakfast", "bread", "sweet"),
      "Roti tawar berselai stroberi di piring, lengkap dengan stoples selai polos dan pisau.")
def draw_bread_jam(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    jam = rgb(color, PALETTE["berry"])
    with placed(ctx, x, y, scale):
        cy, ry = plate(ctx, 50, pal("snow"), 15)
        for i in range(2):
            ctx.save()
            ctx.translate(-14 + i * 8, cy - 3 - i * 5)
            ctx.rotate(-0.06 + i * 0.12)
            ctx.save()
            bites(ctx, progress if i == 0 else eaten(progress) * 0.0, [(10, -6, 16, 0.0), (-10, -14, 12, 0.35)])
            bread = [(-17, 4), (-19, -9), (-12, -17), (-6, -15), (0, -18), (8, -15), (14, -17), (19, -9), (17, 4)]
            ctx.move_to(*bread[0])
            for bx, by in bread[1:]:
                ctx.line_to(bx, by)
            ctx.close_path()
            ctx.set_source(lingrad(0, -18, 0, 4, [(0, lit(pal("tan"), 0.2)), (1, dk(pal("tan"), 0.2))]))
            ctx.fill()
            ctx.move_to(-14, 1)
            ctx.line_to(-15, -9)
            ctx.line_to(-8, -14)
            ctx.line_to(8, -12)
            ctx.line_to(15, -9)
            ctx.line_to(14, 1)
            ctx.close_path()
            ctx.set_source(lingrad(0, -14, 0, 1, [(0, lit(pal("cream"), 0.3)), (1, pal("cream"))]))
            ctx.fill()
            if i == 1:
                ctx.move_to(-13, -2)
                ctx.curve_to(-14, -10, -2, -14, 6, -11)
                ctx.curve_to(14, -10, 15, -3, 10, 0)
                ctx.close_path()
                ctx.set_source(lingrad(-10, -12, 10, 0, [(0, lit(jam, 0.2)), (1, dk(jam, 0.2))]))
                ctx.fill()
            ctx.restore()
            ctx.restore()
        ctx.save()
        ctx.translate(38, cy + 4)
        box(ctx, -12, -22, 24, 22, 5, mix(pal("mist"), pal("snow"), 0.5), hi=0.4, horiz=True)
        rrect(ctx, -9, -17, 18, 13, 3)
        fillp(ctx, jam, 0.9)
        box(ctx, -13, -29, 26, 8, 3, pal("gold"), hi=0.3, horiz=True)
        ctx.restore()
        stroke_line(ctx, [(-44, cy + 8), (-26, cy + 3)], lit(pal("mist"), 0.35), 2.6)


@food("fried_chicken_box", "meal", (100, 78), {}, ("global", "fastfood", "chicken", "takeaway"),
      "Kotak kertas ayam goreng renyah dan kentang goreng, tanpa merek.")
def draw_fried_chicken(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    kr = rgb(color, PALETTE["kraft"]) if color else col("kraft")
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 50, 0.3)
        for i in range(5):
            k = remain(progress, i * 0.12, 0.4 + i * 0.12)
            if k > 0.02:
                stroke_line(ctx, [(-30 + i * 12, -34), (-33 + i * 13, -52 * k - 8)], pal("gold") if i % 2 else lit(pal("gold"), 0.2), 5.0)
        for i, (cx, ang) in enumerate(((-18, -0.5), (6, 0.1), (24, 0.5))):
            k = remain(progress, 0.15 + i * 0.2, 0.55 + i * 0.2)
            if k < 0.02:
                continue
            ctx.save()
            ctx.translate(cx, -36)
            ctx.rotate(ang)
            ctx.scale(k, k)
            ball(ctx, 0, -14, 13, 17, col("fry"), hi=0.3)
            for gx, gy, q in scatter(f"fc{i}", 6, 8, 11):
                ell(ctx, gx, -14 + gy, 2.4, 1.6, q * 3)
                fillp(ctx, lit(col("fry"), 0.25), 0.7)
            stroke_line(ctx, [(0, -28), (0, -36)], pal("cream"), 4.4)
            ball(ctx, -2, -37, 3.4, 3, pal("snow"))
            ball(ctx, 2, -37, 3.4, 3, pal("snow"))
            ctx.restore()
        poly(ctx, [(-44, -34), (44, -34), (38, 0), (-38, 0)])
        hfill(ctx, kr, -44, 44, 0.2, 0.3)
        poly(ctx, [(-44, -34), (44, -34), (43, -28), (-43, -28)])
        fillp(ctx, lit(kr, 0.25))
        ell(ctx, 0, -14, 14, 9)
        fillp(ctx, lit(kr, 0.3), 0.8)
        steam(ctx, 0, -60, t, h=28, a=0.28, spread=18)


@food("pizza_slice", "meal", (96, 72), {}, ("global", "fastfood", "cheese", "slice"),
      "Sepotong pizza keju dengan pepperoni, daun basil, dan keju yang menetes.")
def draw_pizza(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    ch = rgb(color, PALETTE["gold"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 52, 0.3)
        ctx.save()
        # Slice lies flat on the table in 3/4 view: crust on the left, tip to the right (never standing on its tip).
        ctx.translate(-2, -10)
        ctx.scale(1.0, 0.62)
        ctx.rotate(-math.pi / 2)
        poly(ctx, [(-46, -30), (46, -30), (4, 10)])  # dough thickness, drawn slightly lower = side edge
        ctx.save(); ctx.translate(-8, 0); fillp(ctx, dk(pal("tan"), 0.15)); ctx.restore()
        bites(ctx, progress, [(-8, -20, 20, 0.0), (22, -4, 18, 0.25), (-26, -8, 15, 0.5)])
        poly(ctx, [(-46, -30), (46, -30), (4, 10)])
        ctx.set_source(lingrad(0, -30, 0, 10, [(0, lit(ch, 0.1)), (1, dk(ch, 0.12))]))
        ctx.fill()
        poly(ctx, [(-50, -36), (50, -36), (50, -28), (-50, -28)])
        ctx.set_source(lingrad(0, -36, 0, -28, [(0, lit(pal("tan"), 0.25)), (1, dk(pal("tan"), 0.2))]))
        ctx.fill()
        for i, (px, py) in enumerate(((-26, -20), (-2, -22), (24, -20), (-12, -8), (10, -8), (-1, 1))):
            ball(ctx, px, py, 8.2, 5.8, pal("berry"), hi=0.3)
            ell(ctx, px - 2, py - 1.5, 3.2, 1.4)
            fillp(ctx, lit(pal("berry"), 0.5), 0.6)
        ctx.save()
        ctx.translate(14, -18)
        ctx.rotate(0.5)
        leaf(ctx, 12, 5, pal("green"), 2, vein=False)
        ctx.restore()
        ctx.restore()
        # melted cheese drips over the front edge onto the table (short, stays above the shadow)
        for dx, ln in ((8, 7), (22, 5)):
            ctx.move_to(dx, -8)
            ctx.curve_to(dx - 1, -4, dx + 2, -2, dx + 1, -8 + ln + 1.5 * math.sin(t * 1.3 + dx))
            ctx.set_line_width(3.0)
            ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            setc(ctx, lit(ch, 0.15), 0.95)
            ctx.stroke()
        steam(ctx, -6, -24, t, h=34, a=0.28, spread=16)


@food("burger", "meal", (80, 82), {}, ("global", "fastfood", "beef", "bun"),
      "Burger berlapis: roti wijen, selada, tomat, keju, dan patty daging.")
def draw_burger(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    bun = rgb(color, PALETTE["ochre"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 44, 0.3)
        ctx.save()
        bites(ctx, progress, [(26, -30, 22, 0.0), (-24, -50, 18, 0.3), (20, -52, 16, 0.55)])
        box(ctx, -34, -12, 68, 12, 6, lit(bun, 0.05), horiz=False)
        ball(ctx, 0, -17, 34, 6, pal("green"))
        for i in range(9):
            ball(ctx, -30 + i * 7.5, -19 + 2.2 * math.sin(i * 1.7), 6, 4, lit(pal("green"), 0.1 * (i % 2)), hi=0.2)
        box(ctx, -33, -29, 66, 11, 5.5, dk(col("meat"), 0.1), horiz=False)
        poly(ctx, [(-34, -30), (34, -30), (22, -22), (-10, -22), (-14, -16), (-18, -22), (-34, -22)])
        fillp(ctx, pal("gold"))
        box(ctx, -32, -36, 64, 7, 3.5, pal("berry"), horiz=False)
        ctx.move_to(-35, -38)
        ctx.curve_to(-38, -80, 38, -80, 35, -38)
        ctx.close_path()
        ctx.set_source(lingrad(-35, -80, 35, -38, [(0, lit(bun, 0.3)), (0.6, bun), (1, dk(bun, 0.25))]))
        ctx.fill()
        for gx, gy, q in scatter("burger", 10, 24, 10):
            ell(ctx, gx, -58 + gy, 2.4, 1.2, q * 3 - 1.5)
            fillp(ctx, pal("cream"), 0.9)
        ell(ctx, -10, -66, 14, 4, -0.2)
        fillp(ctx, lit(bun, 0.5), 0.4)
        ctx.restore()


@food("birthday_cake_candles", "festive", (92, 112), {"state": "lit"}, ("global", "party", "birthday", "candle"),
      "Kue ulang tahun dua tingkat dengan lilin menyala yang berkedip; state 'blown' = padam berasap.")
def draw_birthday_cake(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    fr = rgb(color, PALETTE["pink"])
    out = state == "blown"
    with placed(ctx, x, y, scale):
        cy, ry = plate(ctx, 50, pal("snow"), 13)
        ctx.save()
        bites(ctx, progress, [(30, -20, 22, 0.0), (-26, -38, 20, 0.4)])
        for (w, h, by, c) in ((80, 26, cy + 4, fr), (54, 24, cy + 4 - 26, lit(fr, 0.3))):
            rrect(ctx, -w / 2, by - h, w, h, 5)
            hfill(ctx, mix(pal("cream"), c, 0.25), -w / 2, w / 2, 0.15, 0.2)
            ell(ctx, 0, by - h, w / 2, w * 0.1)
            fillp(ctx, lit(c, 0.25))
            ctx.move_to(-w / 2, by - h)
            for i in range(6):
                u = (i + 0.5) / 6
                ctx.line_to(-w / 2 + w * u, by - h + 7 + 5 * ((i * 7) % 3))
            ctx.line_to(w / 2, by - h)
            ctx.close_path()
            fillp(ctx, c)
            ell(ctx, 0, by - h, w / 2 * 0.98, w * 0.092)
            fillp(ctx, lit(c, 0.3))
            for gx, gy, q in scatter(f"cake{w}", 8, w * 0.4, w * 0.06):
                ell(ctx, gx, by - h + gy, 2, 0.9, q * 3)
                fillp(ctx, pal("gold") if q > 0.5 else pal("sky"), 0.95)
        ctx.restore()
        for i, cx in enumerate((-12, 0, 12)):
            wx = cx
            rrect(ctx, wx - 2, cy - 76, 4, 20, 2)
            fillp(ctx, lit(pal("sky"), 0.2) if i % 2 else lit(pal("gold"), 0.1))
            if not out:
                fl = 1.0 + 0.15 * math.sin(t * 9 + i * 2.1) + 0.08 * math.sin(t * 15 + i)
                sway = 1.6 * math.sin(t * 5.5 + i * 1.7)
                glow(ctx, wx, cy - 86, 16, pal("gold"), 0.35)
                ctx.save()
                ctx.translate(wx, cy - 77)
                ctx.move_to(0, 0)
                ctx.curve_to(5, -4, sway + 3, -9 * fl, sway, -16 * fl)
                ctx.curve_to(sway - 3, -9 * fl, -5, -4, 0, 0)
                ctx.set_source(lingrad(0, 0, 0, -16, [(0, pal("amber")), (0.6, pal("gold")), (1, lit(pal("gold"), 0.6))]))
                ctx.fill()
                ctx.restore()
            else:
                for j in range(3):
                    ph = (t * 0.35 + j / 3 + i * 0.2) % 1.0
                    ball(ctx, wx + math.sin(ph * 8 + i) * 3, cy - 80 - ph * 26, 2 + ph * 3, 2 + ph * 3, pal("mist"), hi=0.0,
                         a=math.sin(math.pi * ph) * 0.4)


@food("fruit_basket_tropical", "produce", (112, 92), {}, ("indonesia", "tropical", "fruit", "market"),
      "Keranjang buah tropis: rambutan, mangga, dan pisang segar.")
def draw_fruit_basket(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    wick = rgb(color, PALETTE["wood"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 54, 0.3)
        for i in range(4):
            k = remain(progress, i * 0.12, 0.4 + i * 0.12)
            if k > 0.02:
                bx = -24 + i * 17
                by = -38 - (i % 2) * 6
                ball(ctx, bx, by, 11 * k, 11 * k, pal("berry"), hi=0.28)
                for a_ in range(10):
                    ang = a_ * 0.63 + i
                    ctx.move_to(bx + math.cos(ang) * 8 * k, by + math.sin(ang) * 8 * k)
                    ctx.line_to(bx + math.cos(ang) * 13 * k, by + math.sin(ang) * 13 * k)
                    ctx.set_line_width(1.8)
                    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                    setc(ctx, lit(pal("coral"), 0.0), 0.9)
                    ctx.stroke()
        for i in range(2):
            k = remain(progress, 0.3 + i * 0.2, 0.7 + i * 0.2)
            if k > 0.02:
                ctx.save()
                ctx.translate(-8 + i * 34, -50 - i * 2)
                ctx.rotate(-0.4 + i * 0.7)
                ctx.scale(k, k)
                ball(ctx, 0, 0, 19, 14, pal("gold"), hi=0.3)
                ell(ctx, 6, 2, 12, 8, 0.2)
                fillp(ctx, pal("coral"), 0.4)
                ctx.restore()
        k = remain(progress, 0.4, 0.95)
        if k > 0.02:
            ctx.save()
            ctx.translate(14, -58)
            ctx.scale(k, k)
            for i in range(4):
                ctx.save()
                ctx.rotate(-0.7 + i * 0.2)
                ctx.translate(0, 0)
                ball(ctx, 0, -20, 4.8, 21, lit(pal("gold"), 0.15 * (i % 2)), rot=0.0)
                ctx.restore()
            ctx.restore()
        ctx.save()
        ctx.translate(-40, -48)
        leaf(ctx, 20, 7, pal("forest"), -3)
        ctx.restore()
        ctx.move_to(-52, -42)
        ctx.curve_to(-52, -10, -36, -2, 0, -2)
        ctx.curve_to(36, -2, 52, -10, 52, -42)
        ctx.close_path()
        ctx.set_source(lingrad(-52, 0, 52, 0, [(0, lit(wick, 0.2)), (0.6, wick), (1, dk(wick, 0.3))]))
        ctx.fill()
        for r_ in range(4):
            rrect(ctx, -50 + r_ * 3, -38 + r_ * 9, 100 - r_ * 6, 3.4, 1.7)
            fillp(ctx, lit(wick, 0.35), 0.5)
        for c_ in range(-4, 5):
            stroke_line(ctx, [(c_ * 11, -42), (c_ * 9, -4)], dk(wick, 0.25), 1.5, 0.35)
        ell(ctx, 0, -42, 52, 7)
        fillp(ctx, lit(wick, 0.3))


@food("watermelon_slices", "produce", (110, 70), {}, ("indonesia", "tropical", "fruit", "summer"),
      "Dua irisan semangka merah segar dengan biji hitam dan kulit hijau.")
def draw_watermelon(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    red = rgb(color, PALETTE["coral"]) if color else mix(pal("coral"), pal("berry"), 0.35)
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 54, 0.3)
        for i, (cx, rot, sz) in enumerate(((-24, -0.12, 1.0), (26, 0.1, 0.92))):
            ctx.save()
            ctx.translate(cx, -2)
            ctx.rotate(rot)
            ctx.scale(sz, sz)
            bites(ctx, progress, [(0, -50, 22, 0.0 + i * 0.25), (18, -38, 14, 0.4 + i * 0.2)])
            ctx.move_to(-42, -60)
            ctx.line_to(42, -60)
            ctx.curve_to(40, -20, 20, 0, 0, 0)
            ctx.curve_to(-20, 0, -40, -20, -42, -60)
            ctx.close_path()
            fillp(ctx, dk(pal("forest"), 0.1))
            ctx.move_to(-40, -60)
            ctx.line_to(40, -60)
            ctx.curve_to(38, -24, 18, -5, 0, -5)
            ctx.curve_to(-18, -5, -38, -24, -40, -60)
            ctx.close_path()
            fillp(ctx, lit(pal("mint"), 0.4))
            ctx.move_to(-37, -60)
            ctx.line_to(37, -60)
            ctx.curve_to(35, -26, 17, -9, 0, -9)
            ctx.curve_to(-17, -9, -35, -26, -37, -60)
            ctx.close_path()
            ctx.set_source(lingrad(0, -60, 0, -9, [(0, lit(red, 0.12)), (1, dk(red, 0.1))]))
            ctx.fill()
            for gx, gy, q in scatter(f"wm{i}", 7, 24, 18):
                ell(ctx, gx, -32 + gy * 0.9, 1.7, 3.0, 0.4 * (q - 0.5))
                fillp(ctx, pal("night"), 0.9)
            ctx.restore()


@food("street_corn_bakar", "snack", (100, 54), {}, ("indonesia", "street", "grill", "corn"),
      "Jagung bakar dengan kelobot, olesan mentega, dan jelaga bakaran.")
def draw_corn(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    ye = rgb(color, PALETTE["gold"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 50, 0.3)
        k = remain(progress, 0.0, 0.95)
        ctx.save()
        ctx.translate(0, -17)
        ctx.rotate(-0.04)
        ctx.save()
        rrect(ctx, -44, -15, 88, 30, 15)
        ctx.clip()
        ctx.rectangle(-44 + 88 * (1 - k) - 1, -16, 90, 32)
        ctx.clip()
        ctx.set_source(lingrad(0, -15, 0, 15, [(0, lit(ye, 0.3)), (0.5, ye), (1, dk(ye, 0.3))]))
        ctx.paint()
        for r_ in range(5):
            for c_ in range(13):
                ex = -40 + c_ * 6.6 + (r_ % 2) * 3.3
                ey = -10 + r_ * 5.2
                burnt = ((c_ * 5 + r_ * 3) % 7 == 0)
                ell(ctx, ex, ey, 2.8, 2.4)
                fillp(ctx, dk(col("fry"), 0.4) if burnt else lit(ye, 0.3), 0.8)
        ell(ctx, -6, -9, 28, 2.2, -0.02)
        fillp(ctx, WHITE_, 0.3)
        ctx.restore()
        for s in (-1, 1):
            ctx.save()
            ctx.translate(-44, 0)
            ctx.rotate(s * 0.4)
            leaf(ctx, 36, 10, pal("forest"), 0.0, vein=False)
            ctx.restore()
        ctx.restore()
        stroke_line(ctx, [(46, -18), (60, -20)], lit(pal("wood"), 0.3), 4)
        steam(ctx, 4, -34, t, h=34, a=0.3 * max(k, 0.3), spread=14, c=(0.8, 0.8, 0.82))


@food("packed_lunch_rantang", "meal", (62, 112), {}, ("indonesia", "home", "lunch", "tiffin"),
      "Rantang susun tiga: bekal makan siang dari rumah dengan gagang kawat.")
def draw_rantang(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    st = rgb(color, PALETTE["ocean"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 36, 0.3)
        sep = 0.0 if state != "open" else 7.0
        for i in range(3):
            by = -i * (28 + sep)
            box(ctx, -26, by - 28, 52, 28, 5, st, hi=0.3, lo=0.3, horiz=True)
            rrect(ctx, -24, by - 14, 48, 3, 1.5)
            fillp(ctx, lit(st, 0.4), 0.6)
            rrect(ctx, -20, by - 24, 4, 20, 2)
            fillp(ctx, WHITE_, 0.35)
            if state == "open" and i == 2:
                ell(ctx, 0, by - 28, 24, 5)
                fillp(ctx, col("rice"))
        top = -3 * 28 - 2 * sep
        ell(ctx, 0, top, 26, 5)
        fillp(ctx, lit(st, 0.35))
        ball(ctx, 0, top - 5, 5, 4, dk(st, 0.1))
        ctx.set_line_width(3)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(0, top - 5, 22, math.pi * 1.02, math.pi * 1.98)
        setc(ctx, lit(pal("steel"), 0.45), 0.95)
        ctx.stroke()
        for sx in (-29, 29):
            stroke_line(ctx, [(sx, 4 + top * 0.25 - 2), (sx, -3 * 28 * 0.5 + 8)], dk(st, 0.2), 2.2, 0.9)
        steam(ctx, 0, top - 6, t, h=30, a=0.28 if state == "open" else 0.0)


@food("snack_jars_toples", "festive", (118, 92), {}, ("indonesia", "lebaran", "cookies", "jar"),
      "Dua toples kue Lebaran berisi nastar, kastengel, dan putri salju.")
def draw_toples(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    lid = rgb(color, PALETTE["berry"]) if color else pal("berry")
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 56, 0.3)
        for j, (cx, w, h, lc, kind_) in enumerate(((-28, 50, 62, lid, 0), (30, 46, 72, pal("blue"), 1))):
            ctx.save()
            ctx.translate(cx, 0)
            tpath(ctx, w, w * 0.92, h, 8)
            ctx.set_source(lingrad(-w / 2, 0, w / 2, 0, [(0, lit(pal("ice"), 0.3), 0.3), (0.5, pal("ice"), 0.16), (1, dk(pal("ice"), 0.2), 0.34)]))
            ctx.fill()
            ctx.save()
            tpath(ctx, w, w * 0.92, h, 8)
            ctx.clip()
            n = int(14 * remain(progress, 0.0, 0.95) + 1)
            for i in range(n):
                px = -w * 0.36 + (i % 4) * w * 0.24 + (i // 4 % 2) * 5
                py = -7 - (i // 4) * 11
                if kind_ == 0:
                    ball(ctx, px, py, 8.5, 8.5, pal("gold") if i % 2 else col("fry"), hi=0.3)
                    ell(ctx, px - 1, py - 1, 2.4, 2.4)
                    fillp(ctx, lit(pal("amber"), 0.55), 0.8)
                else:
                    if i % 2:
                        ball(ctx, px, py, 8.2, 8.2, pal("snow"), hi=0.1)
                    else:
                        rrect(ctx, px - 8, py - 4, 16, 8, 3)
                        fillp(ctx, lit(pal("tan"), 0.1))
            ctx.restore()
            rrect(ctx, -w / 2 - 2, -h - 12, w + 4, 13, 5)
            hfill(ctx, lc, -w / 2, w / 2, 0.25, 0.3)
            rrect(ctx, -w / 2 + 4, -h - 10, w - 8, 3, 1.5)
            fillp(ctx, lit(lc, 0.5), 0.5)
            rrect(ctx, -w / 2 + 5, -h + 8, 4, h * 0.6, 2)
            fillp(ctx, WHITE_, 0.38)
            ctx.restore()


# =========================================================================== PUBLIC API
STATE_VARIANTS = {
    NS + "birthday_cake_candles": [{"state": "lit"}, {"state": "blown"}],
    NS + "packed_lunch_rantang": [{"state": "open"}, {"state": "closed"}],
    NS + "es_teh_glass": [{"progress": 0.6}, {"progress": 1.0}],
    NS + "nasi_goreng_plate_with_egg": [{"progress": 0.5}, {"progress": 1.0}],
    NS + "bakso_bowl": [{"progress": 0.5}, {"progress": 1.0}],
    NS + "burger": [{"progress": 0.5}, {"progress": 1.0}],
    NS + "pizza_slice": [{"progress": 0.5}, {"progress": 1.0}],
    NS + "boba_milk_tea": [{"progress": 0.5}],
}


def list_items():
    return [{"name": n, "kind": v["kind"], "params": {k: p for k, p in v["params"].items() if p is None or isinstance(p, (int, float, str, bool))},
             "tags": list(v["tags"]), "desc": v["desc"], "anchor": v.get("anchor", ""), "size": list(v.get("size", ()))}
            for n, v in sorted(LIBRARY.items())]


def draw(name, ctx, x, y, **kw):
    """Draw a library item by full or short name."""
    key = name if name in LIBRARY else NS + name
    return LIBRARY[key]["fn"](ctx, x, y, **kw)


def run_selftest():
    return run_library_selftest(LIBRARY, STATE_VARIANTS)


if __name__ == "__main__":
    res = run_selftest()
    print(f"food_library: {res['count']} items ok={res['ok']}")
    for f in res["failures"]:
        print(" -", f)
