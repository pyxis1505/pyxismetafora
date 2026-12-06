#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
furniture_library — 36 household furniture & appliances for real homes (kos, rumah sederhana, apartment).

Every item: fn(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw).
Anchors: "ground" = (x, y) is the floor contact point at the centre of the footprint (contact shadow included);
"centre" = wall / ceiling hung items drawn around (x, y). `color` tints the main accent (hex or RGB 0..1).
`progress` 0..1 drives a continuous parameter (door opening, messiness, speed, crossed days...), `state` selects
named modes (see each description). Animated from `t`: flames, steam, rotation, sway, drips, smoke.
Registered with style_dna as "furniture.<name>" (layer "prop"). Generic designs only, no brands.
"""
import math

import cairo
import numpy as np

import style_dna as sd
from prop_library import (PALETTE, TAU, ball, box, clamp, dk, ell, fillp, glow, hfill, leaf, lingrad, lit, mix, pal, placed,
                          poly, radgrad, rgb, rng_for, rrect, run_library_selftest, setc, sh_ground, smooth, steam,
                          stroke_line, vfill, wob)

LIBRARY: dict = {}
NS = "furniture."
WHITE_ = (1.0, 1.0, 1.0)


def furn(name, kind, size, params=None, tags=(), desc="", anchor="ground"):
    """Register LIBRARY + style_dna component `furniture.<name>`; the wrapper centres the bounding box."""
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


def num(v, default=0.0):
    return clamp(float(v)) if isinstance(v, (int, float)) and not isinstance(v, bool) else default


def leg(ctx, x, y0, y1, w, c):
    rrect(ctx, x - w / 2, y0, w, y1 - y0, w / 2)
    ctx.set_source(lingrad(x - w / 2, 0, x + w / 2, 0, [(0, lit(c, 0.25)), (1, dk(c, 0.3))]))
    ctx.fill()


def shine(ctx, x, y, w, h, a=0.38):
    rrect(ctx, x, y, w, h, min(w, h) / 2)
    fillp(ctx, WHITE_, a)


def scatter(name, n, rx, ry, seed=0):
    r = rng_for(name, seed)
    return [(r.uniform(-rx, rx), r.uniform(-ry, ry), r.uniform(0, 1)) for _ in range(n)]


def knob(ctx, x, y, r, c):
    ball(ctx, x, y, r, r, c, hi=0.4)


# =========================================================================== SEATING & SLEEPING
@furn("sofa_fabric", "seating", (200, 100), {}, ("living_room", "home", "sofa", "relax"),
      "Sofa kain tiga dudukan dengan bantal sandaran, cocok untuk ruang tamu.")
def draw_sofa(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["teal"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 108, 0.3)
        for fx in (-84, 84):
            leg(ctx, fx, -10, 0, 8, pal("walnut"))
        box(ctx, -88, -94, 176, 60, 18, c, horiz=False)
        box(ctx, -88, -42, 176, 34, 10, dk(c, 0.08), horiz=False)
        for i in range(3):
            box(ctx, -78 + i * 52, -62, 50, 24, 9, lit(c, 0.06), hi=0.26, horiz=True)
            box(ctx, -77 + i * 52, -50, 48, 12, 6, lit(c, 0.04), horiz=False, rim=False)
        for sx in (-1, 1):
            box(ctx, sx * 86 - 14, -72, 28, 66, 13, dk(c, 0.04), horiz=True)
        ctx.save()
        ctx.translate(-52, -66)
        ctx.rotate(-0.18)
        box(ctx, -17, -17, 34, 32, 9, pal("gold"), hi=0.3, horiz=True)
        ctx.restore()
        ctx.save()
        ctx.translate(30, -64)
        ctx.rotate(0.14)
        box(ctx, -15, -15, 30, 28, 8, pal("coral"), hi=0.3, horiz=True)
        ctx.restore()


@furn("armchair_reading", "seating", (110, 110), {}, ("living_room", "home", "reading", "chair"),
      "Kursi baca empuk dengan sandaran tinggi, kaki kayu, dan selimut tipis.")
def draw_armchair(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["terracotta"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 60, 0.3)
        for fx, fy in ((-38, 0), (38, 0)):
            ctx.save()
            ctx.translate(fx, fy)
            ctx.rotate(0.1 if fx > 0 else -0.1)
            leg(ctx, 0, -16, 0, 7, pal("walnut"))
            ctx.restore()
        box(ctx, -38, -108, 76, 78, 24, c, horiz=False)
        box(ctx, -52, -64, 104, 44, 12, dk(c, 0.1), horiz=False)
        box(ctx, -34, -50, 68, 24, 10, lit(c, 0.08), hi=0.26, horiz=True)
        for sx in (-1, 1):
            box(ctx, sx * 46 - 11, -70, 22, 56, 11, dk(c, 0.04), horiz=True)
        ctx.save()
        ctx.translate(30, -52)
        ctx.rotate(0.18)
        poly(ctx, [(-8, -2), (22, 0), (30, 26), (-4, 22)])
        ctx.set_source(lingrad(-8, 0, 30, 26, [(0, lit(pal("gold"), 0.1)), (1, dk(pal("gold"), 0.18))]))
        ctx.fill()
        for k in range(4):
            stroke_line(ctx, [(-4 + k * 8, 0), (0 + k * 8, 24)], lit(pal("amber"), 0.35), 1.6, 0.5)
        ctx.restore()


@furn("bed_single_kos", "bedroom", (190, 100), {"state": "neat"}, ("kos", "bedroom", "bed", "sleep"),
      "Kasur single ala kos dengan bantal dan selimut; state 'neat' rapi, 'messy' berantakan (progress 0..1 juga bisa).")
def draw_bed(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    bl = rgb(color, PALETTE["ocean"])
    mess = num(progress, 1.0 if state == "messy" else 0.0)
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 100, 0.3)
        for fx in (-84, 84):
            leg(ctx, fx, -16, 0, 8, pal("walnut"))
        box(ctx, -92, -88, 12, 76, 5, pal("wood"), horiz=True)
        box(ctx, -92, -26, 184, 14, 5, pal("wood"), horiz=False)
        box(ctx, -86, -42, 172, 20, 9, pal("cream"), hi=0.3, horiz=False)
        ctx.save()
        ctx.translate(-62, -52)
        ctx.rotate(-0.1 * mess)
        box(ctx, -22, -14, 44, 22, 10, pal("snow"), hi=0.4, horiz=False)
        ctx.restore()
        pts_top = []
        for i in range(9):
            u = i / 8
            pts_top.append((-34 + u * 118, -46 - 4 * mess * math.sin(u * 11 + 1) - 1.5 * mess))
        ctx.move_to(-34, -26)
        for p in pts_top:
            ctx.line_to(*p)
        ctx.line_to(86, -24)
        ctx.line_to(86, -20 + 6 * mess)
        for i in range(8):
            u = 1 - i / 7
            ctx.line_to(-34 + u * 120, -16 + 5 * mess * math.sin(u * 7))
        ctx.close_path()
        ctx.set_source(lingrad(0, -52, 0, -12, [(0, lit(bl, 0.18)), (1, dk(bl, 0.22))]))
        ctx.fill()
        for k in range(3):
            xx = -16 + k * 34
            stroke_line(ctx, [(xx, -44), (xx + 8 * mess + 3, -22)], lit(bl, 0.4), 2.0, 0.35 + 0.3 * mess)
        poly(ctx, [(-34, -46), (-34, -34), (-28, -30), (-28, -46)])
        fillp(ctx, lit(pal("snow"), 0.0), 0.9)
        if mess > 0.4:
            ball(ctx, 34, -48, 14 * mess, 6 * mess, lit(bl, 0.2), hi=0.2)


@furn("bunk_bed", "bedroom", (150, 190), {}, ("kos", "bedroom", "bunk", "shared"),
      "Ranjang tingkat dua dengan tangga, pagar atas, dan dua kasur berselimut.")
def draw_bunk_bed(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    bl = rgb(color, PALETTE["blue"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 82, 0.3)
        for px in (-66, 66):
            box(ctx, px - 5, -186, 10, 186, 3, pal("wood"), horiz=True)
        for lvl, (by, c, ang) in enumerate(((-52, pal("coral"), 0.0), (-122, bl, 0.0))):
            box(ctx, -66, by - 6, 132, 8, 3, pal("walnut"), horiz=False)
            box(ctx, -62, by - 24, 124, 18, 8, pal("cream"), hi=0.3, horiz=False)
            poly(ctx, [(-40, by - 22), (60, by - 24), (60, by - 12), (-40, by - 10)])
            ctx.set_source(lingrad(0, by - 24, 0, by - 8, [(0, lit(c, 0.15)), (1, dk(c, 0.22))]))
            ctx.fill()
            box(ctx, -56, by - 32, 32, 14, 7, pal("snow"), hi=0.4, horiz=False)
        for k in range(4):
            yy = -164 + k * 8
            box(ctx, -66, yy, 132, 4, 2, pal("wood"), horiz=False, rim=False) if k % 2 == 0 else None
        for k in range(5):
            xx = -60 + k * 30
            leg(ctx, xx, -166, -128, 3.4, pal("wood"))
        for k in range(5):
            yy = -100 + k * 18
            box(ctx, 66, yy, 16, 5, 2, pal("wood"), horiz=True, rim=False)
        box(ctx, 78, -112, 5, 112, 2, pal("wood"), horiz=True)


@furn("plastic_chair_stack", "seating", (80, 118), {"color": "#c44555"}, ("indonesia", "warung", "plastic", "event"),
      "Tumpukan kursi plastik monoblok khas warung dan hajatan; `progress` 0..1 mengurangi jumlah kursi.")
def draw_plastic_chairs(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["berry"])
    n = max(1, 4 - int(num(progress) * 3.01))
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 44, 0.3)
        for i in range(n):
            dy = -i * 17
            dx = i * 2
            cc = lit(c, 0.04 * i)
            for lx, ang in ((-24, -0.04), (22, 0.04)):
                ctx.save()
                ctx.translate(dx + lx, dy)
                ctx.rotate(ang)
                leg(ctx, 0, -42, 0, 6, dk(cc, 0.12))
                ctx.restore()
            poly(ctx, [(dx - 34, dy - 46), (dx - 30, dy - 100), (dx - 16, dy - 100), (dx - 14, dy - 46)])
            ctx.set_source(lingrad(dx - 34, 0, dx - 14, 0, [(0, lit(cc, 0.2)), (1, dk(cc, 0.2))]))
            ctx.fill()
            for sl in range(3):
                rrect(ctx, dx - 28, dy - 94 + sl * 12, 8, 7, 3)
                fillp(ctx, dk(cc, 0.35), 0.45)
            poly(ctx, [(dx - 34, dy - 46), (dx + 34, dy - 44), (dx + 36, dy - 36), (dx - 34, dy - 38)])
            ctx.set_source(lingrad(0, dy - 46, 0, dy - 36, [(0, lit(cc, 0.3)), (1, dk(cc, 0.15))]))
            ctx.fill()
            rrect(ctx, dx - 28, dy - 45, 50, 2, 1)
            fillp(ctx, WHITE_, 0.3)


@furn("floor_mat_tikar", "floor", (170, 30), {}, ("indonesia", "home", "mat", "floor"),
      "Tikar anyaman pandan terbentang di lantai, pola kotak sederhana dan tepi rapi.")
def draw_tikar(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["gold"]) if color else mix(pal("tan"), pal("gold"), 0.35)
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 84, 0.2)
        poly(ctx, [(-70, -22), (74, -22), (84, -2), (-84, -2)])
        ctx.set_source(lingrad(0, -22, 0, -2, [(0, lit(c, 0.18)), (1, dk(c, 0.1))]))
        ctx.fill()
        for i in range(9):
            u = i / 9
            xa = -70 + u * 144
            xb = -84 + u * 168
            stroke_line(ctx, [(xa, -22), (xb, -2)], dk(c, 0.18), 1.2, 0.5)
        for j in range(3):
            yy = -22 + (j + 1) * 5
            sx = (yy + 22) / 20
            stroke_line(ctx, [(-70 - 14 * sx, yy), (74 + 10 * sx, yy)], lit(c, 0.35), 1.2, 0.5)
        for s in (0, 1):
            poly(ctx, [(-70 - 14 * s * 0.0, -22 + s * 16), (74, -22 + s * 16), (74 + 10 * (0.2 + s * 0.8), -18 + s * 16),
                       (-70 - 14 * (0.2 + s * 0.8), -18 + s * 16)])
            fillp(ctx, pal("terracotta"), 0.55)


@furn("prayer_mat_rolled", "floor", (84, 36), {}, ("indonesia", "home", "prayer", "mat"),
      "Sajadah polos tergulung rapi di lantai, dengan tepi bergaris sederhana.")
def draw_prayer_mat(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["forest"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 44, 0.28)
        rrect(ctx, -36, -28, 72, 28, 14)
        ctx.set_source(lingrad(0, -28, 0, 0, [(0, lit(c, 0.28)), (0.5, c), (1, dk(c, 0.3))]))
        ctx.fill()
        ell(ctx, 36, -14, 8, 14)
        fillp(ctx, dk(c, 0.15))
        ell(ctx, 36, -14, 5.5, 10.5)
        fillp(ctx, lit(c, 0.25))
        ell(ctx, 36, -14, 2.8, 5.4)
        fillp(ctx, pal("gold"))
        for k in range(3):
            ell(ctx, 36, -14, 2.8 + k * 2.6, 5.4 + k * 2.6)
            ctx.set_line_width(1.0)
            setc(ctx, lit(c, 0.5), 0.35)
            ctx.stroke()
        for xx in (-26, -14, 14, 26):
            rrect(ctx, xx - 1.2, -26, 2.4, 24, 1.2)
            fillp(ctx, pal("gold"), 0.65)
        for k in range(5):
            stroke_line(ctx, [(-44, -18 + k * 3), (-38, -18 + k * 3.2)], pal("gold"), 1.4, 0.8)
        rrect(ctx, -30, -24, 40, 3.4, 1.7)
        fillp(ctx, WHITE_, 0.3)


# =========================================================================== STORAGE & DESKS
@furn("wardrobe_lemari", "storage", (110, 190), {"state": "closed"}, ("kos", "bedroom", "wardrobe", "clothes"),
      "Lemari pakaian dua pintu; state 'open' (atau progress 0..1) membuka pintu kiri dan memperlihatkan baju.")
def draw_wardrobe(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["wood"])
    k = num(progress, 1.0 if state == "open" else 0.0)
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 62, 0.3)
        box(ctx, -52, -184, 104, 176, 6, dk(c, 0.1), horiz=True, rim=False)
        rrect(ctx, -46, -178, 92, 164, 3)
        fillp(ctx, dk(c, 0.45))
        if k > 0.01:
            for i in range(5):
                bx = -40 + i * 11
                rrect(ctx, bx, -160 + (i % 2) * 6, 7, 70 - (i % 3) * 8, 3)
                fillp(ctx, [pal("teal"), pal("coral"), pal("gold"), pal("sky"), pal("rose")][i], 0.95)
            stroke_line(ctx, [(-44, -168), (44, -168)], pal("steel"), 2.0, 0.9)
        dw = 44 * (1 - 0.82 * k)
        poly(ctx, [(-45, -178), (-45 + dw, -178 + 7 * k), (-45 + dw, -14 - 7 * k), (-45, -14)])
        ctx.set_source(lingrad(-45, 0, -45 + dw, 0, [(0, lit(c, 0.18)), (1, dk(c, 0.22 + 0.2 * k))]))
        ctx.fill()
        box(ctx, 1, -178, 44, 164, 3, c, hi=0.18, horiz=True, rim=False)
        rrect(ctx, 6, -168, 34, 60, 3)
        ctx.set_source(lingrad(6, -168, 40, -108, [(0, lit(pal("ice"), 0.5), 0.42), (1, lit(pal("sky"), 0.2), 0.3)]))
        ctx.fill()
        rrect(ctx, 6, -100, 34, 70, 3)
        fillp(ctx, dk(c, 0.08), 0.6)
        knob(ctx, -45 + dw - 5, -96, 2.8, pal("gold"))
        knob(ctx, 8, -96, 2.8, pal("gold"))
        for fx in (-42, 42):
            leg(ctx, fx, -10, 0, 8, dk(c, 0.3))


@furn("bookshelf_filled", "storage", (104, 176), {}, ("study", "home", "books", "shelf"),
      "Rak buku tinggi berisi banyak buku berwarna dan beberapa pajangan kecil.")
def draw_bookshelf(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["walnut"])
    cols = [pal("teal"), pal("berry"), pal("gold"), pal("blue"), pal("green"), pal("coral"), pal("violet"), pal("sky"), pal("amber")]
    r = rng_for("bookshelf")
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 58, 0.3)
        box(ctx, -48, -172, 96, 172, 4, dk(c, 0.15), horiz=True, rim=False)
        for row in range(4):
            top = -166 + row * 42
            rrect(ctx, -44, top, 88, 38, 2)
            fillp(ctx, dk(c, 0.5))
            xx = -42.0
            while xx < 36:
                w = float(r.uniform(5, 10))
                h = float(r.uniform(22, 34))
                ci = int(r.integers(0, len(cols)))
                if xx + w > 42:
                    break
                lean = 0.0
                ctx.save()
                ctx.translate(xx + w / 2, top + 38)
                rrect(ctx, -w / 2, -h, w, h, 1.5)
                ctx.set_source(lingrad(-w / 2, 0, w / 2, 0, [(0, lit(cols[ci], 0.2)), (1, dk(cols[ci], 0.2))]))
                ctx.fill()
                rrect(ctx, -w / 2 + 1, -h + 5, w - 2, 2, 1)
                fillp(ctx, lit(cols[ci], 0.55), 0.7)
                ctx.restore()
                xx += w + float(r.uniform(0.4, 1.4)) + lean
            if row == 1:
                ball(ctx, 34, top + 30, 6, 7, pal("terracotta"))
            box(ctx, -46, top + 38, 92, 4, 1.5, c, horiz=False)


@furn("study_desk_with_drawer", "storage", (140, 96), {}, ("study", "kos", "desk", "school"),
      "Meja belajar kayu dengan laci, buku, dan alat tulis di atasnya.")
def draw_study_desk(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["wood"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 76, 0.3)
        leg(ctx, -62, -60, 0, 8, dk(c, 0.2))
        box(ctx, 8, -62, 56, 62, 4, dk(c, 0.05), horiz=True)
        for i in range(2):
            box(ctx, 12, -58 + i * 28, 48, 26, 3, c, hi=0.2, horiz=False)
            knob(ctx, 36, -45 + i * 28, 3, pal("gold"))
        box(ctx, -70, -70, 140, 10, 4, lit(c, 0.1), hi=0.3, horiz=False)
        for i in range(3):
            box(ctx, -52, -80 - i * 6, 36 + (i % 2) * 4, 6, 2, [pal("blue"), pal("coral"), pal("teal")][i], horiz=False, rim=False)
        ctx.save()
        ctx.translate(-20, -76)
        poly(ctx, [(-50, 0), (-26, -2), (-26, 5), (-50, 4)])
        ctx.restore()
        rrect(ctx, 30, -96, 14, 26, 3)
        fillp(ctx, pal("sky"))
        rrect(ctx, 31, -96, 12, 6, 3)
        fillp(ctx, lit(pal("sky"), 0.4))
        for k in range(2):
            stroke_line(ctx, [(36 + k * 3, -96), (38 + k * 5, -114 + k * 3)], pal("coral") if k else pal("gold"), 2.4)
        box(ctx, 46, -78, 12, 8, 2, pal("snow"), horiz=False, rim=False)


@furn("dining_table_set", "dining", (200, 110), {}, ("home", "dining", "table", "kitchen"),
      "Meja makan kayu dengan empat kursi, siap untuk makan bersama keluarga.")
def draw_dining_set(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["wood"])
    ch = rgb(None, PALETTE["teal"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 108, 0.3)
        for sx in (-1, 1):
            ctx.save()
            ctx.translate(sx * 76, 0)
            box(ctx, -9 + sx * 6, -76, 18, 6, 3, dk(ch, 0.05), horiz=False)
            box(ctx, -9 + sx * 6, -44, 18, 16, 6, ch, horiz=False)
            leg(ctx, -6 + sx * 6, -30, 0, 4, dk(ch, 0.2))
            leg(ctx, 6 + sx * 6, -30, 0, 4, dk(ch, 0.2))
            ctx.restore()
        for lx in (-66, 66):
            leg(ctx, lx, -62, 0, 8, dk(c, 0.22))
        for lx in (-52, 52):
            leg(ctx, lx, -62, -6, 7, dk(c, 0.34))
        box(ctx, -84, -72, 168, 12, 5, lit(c, 0.08), hi=0.3, horiz=False)
        ell(ctx, -20, -76, 14, 3)
        fillp(ctx, pal("snow"))
        ball(ctx, -20, -82, 11, 6, pal("sky"))
        ell(ctx, 30, -76, 12, 3)
        fillp(ctx, pal("snow"))
        ball(ctx, 30, -82, 8, 6, pal("coral"))
        rrect(ctx, 8, -92, 7, 18, 3)
        fillp(ctx, pal("gold"), 0.95)


@furn("shoe_rack", "storage", (100, 86), {}, ("indonesia", "entrance", "shoes", "rack"),
      "Rak sepatu tiga tingkat berisi sandal jepit, sepatu sekolah, dan sneakers.")
def draw_shoe_rack(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["steel"]) if color else pal("ocean")
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 54, 0.3)
        for px in (-44, 44):
            leg(ctx, px, -82, 0, 5, dk(c, 0.15))
        for r in range(3):
            by = -r * 28
            box(ctx, -46, by - 8, 92, 6, 3, c, horiz=False)
            if r == 0:
                for i in range(2):
                    ctx.save()
                    ctx.translate(-30 + i * 28, by - 8)
                    ball(ctx, 0, -6, 14, 7, pal("snow") if i == 0 else pal("coral"), hi=0.3)
                    box(ctx, -14, -2, 28, 4, 2, dk(c, 0.3), horiz=False, rim=False)
                    ctx.restore()
                for sx in (24, 38):
                    poly(ctx, [(sx - 5, by - 8), (sx - 6, by - 20), (sx + 6, by - 19), (sx + 6, by - 8)])
                    fillp(ctx, pal("gold"))
                    stroke_line(ctx, [(sx - 1, by - 18), (sx - 1, by - 12)], pal("berry"), 2)
            elif r == 1:
                for i in range(2):
                    ctx.save()
                    ctx.translate(-26 + i * 34, by - 8)
                    ball(ctx, 0, -7, 15, 8, pal("night") if i == 0 else pal("blue"), hi=0.3)
                    ell(ctx, 6, -4, 5, 3)
                    fillp(ctx, WHITE_, 0.35)
                    ctx.restore()
            else:
                for i in range(3):
                    ctx.save()
                    ctx.translate(-32 + i * 28, by - 8)
                    ball(ctx, 0, -6, 12, 6, [pal("terracotta"), pal("teal"), pal("gold")][i], hi=0.3)
                    ctx.restore()


# =========================================================================== APPLIANCES
@furn("tv_stand_with_tv", "electronics", (170, 130), {"state": "on"}, ("living_room", "tv", "screen", "media"),
      "TV layar datar di atas meja TV; state 'on' (layar menyala dan berpendar), 'off', atau 'standby'.")
def draw_tv(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["wood"])
    on = state not in ("off", "standby")
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 84, 0.3)
        box(ctx, -80, -42, 160, 36, 6, c, horiz=False)
        for i in range(2):
            rrect(ctx, -72 + i * 76, -37, 68, 26, 3)
            fillp(ctx, dk(c, 0.18))
            knob(ctx, -42 + i * 76 + (1 - i) * 0 + (20 if i == 0 else -20), -24, 2.6, pal("gold"))
        for lx in (-70, 70):
            leg(ctx, lx, -8, 0, 6, dk(c, 0.3))
        box(ctx, -12, -50, 24, 8, 3, pal("night"), horiz=True)
        box(ctx, -64, -124, 128, 76, 6, mix(pal("night"), pal("steel"), 0.5), horiz=False)
        rrect(ctx, -60, -120, 120, 68, 3)
        if on:
            sky = lingrad(0, -120, 0, -52, [(0, pal("sky")), (1, pal("ocean"))])
            ctx.set_source(sky)
            ctx.fill()
            ctx.save()
            rrect(ctx, -60, -120, 120, 68, 3)
            ctx.clip()
            cx = ((t * 6) % 160) - 80
            ball(ctx, cx, -102, 16, 6, WHITE_, hi=0.0, lo=0.05, a=0.9)
            ball(ctx, cx + 10, -98, 12, 5, WHITE_, hi=0.0, lo=0.05, a=0.9)
            ctx.move_to(-60, -62)
            ctx.curve_to(-30, -86, 10, -64, 60, -80)
            ctx.line_to(60, -52)
            ctx.line_to(-60, -52)
            ctx.close_path()
            fillp(ctx, pal("green"))
            ball(ctx, -20, -66, 30, 10, pal("forest"), hi=0.1)
            ell(ctx, 36, -70, 4, 4)
            fillp(ctx, pal("gold"))
            ctx.restore()
            glow(ctx, 0, -86, 120, pal("sky"), 0.16 + 0.03 * math.sin(t * 3.0))
        else:
            ctx.set_source(lingrad(-60, -120, 60, -52, [(0, (0.14, 0.17, 0.24)), (1, (0.08, 0.1, 0.16))]))
            ctx.fill()
            poly(ctx, [(-50, -118), (-18, -118), (-52, -86)])
            fillp(ctx, WHITE_, 0.08)
            if state == "standby":
                ell(ctx, 54, -48, 2, 2)
                fillp(ctx, pal("berry"), 0.7 + 0.3 * math.sin(t * 2))


@furn("fridge_two_door", "appliance", (84, 178), {"state": "closed"}, ("kitchen", "fridge", "appliance", "home"),
      "Kulkas dua pintu dengan magnet; state 'open' (atau progress 0..1) membuka pintu bawah dan menunjukkan isi.")
def draw_fridge(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["mint"]) if color else lit(pal("ocean"), 0.55)
    k = num(progress, 1.0 if state == "open" else 0.0)
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 52, 0.3)
        box(ctx, -38, -174, 76, 168, 8, dk(c, 0.1), horiz=True, rim=False)
        for fx in (-30, 30):
            leg(ctx, fx, -8, 0, 7, dk(c, 0.45))
        rrect(ctx, -32, -170, 64, 158, 4)
        fillp(ctx, lit(pal("ice"), 0.7))
        if k > 0.01:
            for i in range(3):
                yy = -128 + i * 40
                rrect(ctx, -30, yy, 60, 3, 1.5)
                fillp(ctx, dk(pal("ice"), 0.1))
            for i, (cx, cy, r_, cc) in enumerate(((-16, -144, 8, pal("coral")), (4, -146, 7, pal("gold")), (-14, -104, 9, pal("green")),
                                                  (10, -100, 7, pal("berry")), (-6, -62, 10, pal("sky")), (14, -60, 8, pal("amber")))):
                ball(ctx, cx, cy, r_, r_, cc)
            glow(ctx, 0, -90, 70, WHITE_, 0.18 * k)
        dw = 70 * (1 - 0.85 * k)
        poly(ctx, [(-38, -112), (-38 + dw, -112 + 4 * k), (-38 + dw, -10 - 4 * k), (-38, -10)])
        ctx.set_source(lingrad(-38, 0, -38 + dw, 0, [(0, lit(c, 0.2)), (1, dk(c, 0.18 + 0.25 * k))]))
        ctx.fill()
        box(ctx, -38, -174, 76, 58, 8, c, hi=0.2, horiz=True)
        rrect(ctx, -34, -172, 68, 3, 1.5)
        fillp(ctx, WHITE_, 0.4)
        rrect(ctx, 26, -150, 4, 28, 2)
        fillp(ctx, pal("steel"))
        if dw > 24:
            rrect(ctx, -38 + dw - 10, -104, 4, 40, 2)
            fillp(ctx, pal("steel"))
            rrect(ctx, -22, -92, 14, 18, 2)
            fillp(ctx, pal("coral"), 0.9)
            rrect(ctx, -4, -80, 12, 12, 6)
            fillp(ctx, pal("gold"), 0.9)


@furn("gas_stove_with_pan", "kitchen", (126, 76), {}, ("kitchen", "stove", "cooking", "fire"),
      "Kompor gas dua tungku dengan wajan di atas, api biru yang berkedip dan uap tipis.")
def draw_gas_stove(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["steel"]) if color else pal("blue")
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 66, 0.3)
        for fx in (-52, 52):
            leg(ctx, fx, -8, 0, 8, dk(c, 0.3))
        box(ctx, -60, -34, 120, 28, 7, c, horiz=False)
        for i in range(3):
            knob(ctx, -30 + i * 30, -20, 4.2, pal("snow"))
        poly(ctx, [(-62, -34), (62, -34), (56, -44), (-56, -44)])
        ctx.set_source(lingrad(0, -44, 0, -34, [(0, lit(c, 0.4)), (1, lit(c, 0.1))]))
        ctx.fill()
        for bx in (-30, 30):
            ell(ctx, bx, -40, 18, 5)
            fillp(ctx, dk(c, 0.4))
            for k in range(14):
                ang = k / 14 * TAU
                fl = 1 + 0.35 * math.sin(t * 11 + k * 1.7) + 0.2 * math.sin(t * 17 + k)
                px = bx + math.cos(ang) * 11
                py = -40 + math.sin(ang) * 3.2
                ctx.move_to(px - 1.6, py)
                ctx.curve_to(px - 1.6, py - 4 * fl, px, py - 6 * fl, px, py - 7 * fl)
                ctx.curve_to(px, py - 6 * fl, px + 1.6, py - 4 * fl, px + 1.6, py)
                ctx.close_path()
                ctx.set_source(lingrad(0, py, 0, py - 7 * fl, [(0, pal("sky")), (0.7, pal("ocean")), (1, lit(pal("ice"), 0.2), 0.7)]))
                ctx.fill()
            glow(ctx, bx, -44, 22, pal("sky"), 0.12)
        ctx.save()
        ctx.translate(-30, -48)
        ctx.move_to(-22, -2)
        ctx.line_to(22, -2)
        ctx.line_to(18, 14)
        ctx.curve_to(8, 16, -8, 16, -18, 14)
        ctx.close_path()
        ctx.set_source(lingrad(-22, 0, 22, 0, [(0, lit(pal("night"), 0.4)), (1, dk(pal("night"), 0.2))]))
        ctx.fill()
        ctx.restore()
        ctx.save()
        ctx.translate(-30, -62)
        ell(ctx, 0, 0, 22, 6)
        fillp(ctx, lit(pal("night"), 0.5))
        ell(ctx, 0, 0.8, 18.5, 4.4)
        fillp(ctx, pal("night"))
        ell(ctx, -4, 0.5, 8, 1.4, -0.1)
        fillp(ctx, lit(pal("amber"), 0.2), 0.55)
        box(ctx, 20, -3, 32, 6, 3, lit(pal("night"), 0.25), hi=0.3, horiz=False)
        ctx.restore()
        steam(ctx, -30, -64, t, h=30, a=0.3, spread=7)


@furn("rice_cooker", "appliance", (74, 76), {"state": "cook"}, ("kitchen", "indonesia", "rice", "appliance"),
      "Penanak nasi dengan lampu indikator dan uap; state 'cook' (menanak, uap deras) atau 'warm' (hangat).")
def draw_rice_cooker(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["snow"])
    cook = state != "warm"
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 42, 0.3)
        for fx in (-24, 24):
            leg(ctx, fx, -6, 0, 8, pal("night"))
        ctx.move_to(-33, -8)
        ctx.curve_to(-35, -44, -32, -52, -30, -56)
        ctx.line_to(30, -56)
        ctx.curve_to(32, -52, 35, -44, 33, -8)
        ctx.curve_to(33, -3, 28, -2, 22, -2)
        ctx.line_to(-22, -2)
        ctx.curve_to(-28, -2, -33, -3, -33, -8)
        ctx.close_path()
        ctx.set_source(lingrad(-34, 0, 34, 0, [(0, lit(c, 0.1)), (0.5, c), (1, dk(c, 0.22))]))
        ctx.fill()
        rrect(ctx, -26, -28, 52, 20, 5)
        ctx.set_source(lingrad(0, -28, 0, -8, [(0, lit(pal("ocean"), 0.1)), (1, dk(pal("ocean"), 0.15))]))
        ctx.fill()
        for i, lc in enumerate((pal("amber") if cook else dk(pal("amber"), 0.45), pal("green") if not cook else dk(pal("green"), 0.5))):
            ball(ctx, -10 + i * 20, -18, 4.2, 4.2, lc, hi=0.4)
            glow(ctx, -10 + i * 20, -18, 11, lc, 0.25 + 0.1 * math.sin(t * 3 + i) if (cook == (i == 0)) else 0.0)
        ctx.move_to(-33, -52)
        ctx.curve_to(-34, -72, -18, -78, 0, -78)
        ctx.curve_to(18, -78, 34, -72, 33, -52)
        ctx.close_path()
        ctx.set_source(lingrad(-34, 0, 34, 0, [(0, lit(c, 0.2)), (0.5, lit(c, 0.04)), (1, dk(c, 0.26))]))
        ctx.fill()
        box(ctx, -8, -80, 16, 6, 3, pal("steel"), hi=0.3, horiz=True)
        ell(ctx, -16, -66, 8, 3, -0.4)
        fillp(ctx, WHITE_, 0.4)
        steam(ctx, 0, -80, t, h=44 if cook else 24, a=0.5 if cook else 0.22, spread=9 if cook else 5)


@furn("water_dispenser_galon", "appliance", (66, 170), {}, ("indonesia", "home", "water", "galon"),
      "Dispenser air dengan galon terbalik, keran panas-dingin, gelembung naik, dan tetesan kecil.")
def draw_water_dispenser(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["snow"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 40, 0.3)
        box(ctx, -28, -96, 56, 90, 7, c, horiz=True)
        for fx in (-22, 22):
            leg(ctx, fx, -6, 0, 8, pal("steel"))
        rrect(ctx, -22, -88, 44, 4, 2)
        fillp(ctx, WHITE_, 0.35)
        for i, tc in enumerate((pal("coral"), pal("sky"))):
            rrect(ctx, -14 + i * 18 - 3, -78, 6, 8, 2)
            fillp(ctx, tc)
        rrect(ctx, -20, -52, 40, 6, 3)
        fillp(ctx, dk(c, 0.3))
        ph = (t * 0.5) % 1.0
        ell(ctx, 4, -62 + ph * 38, 2, 2.8 + ph * 1.4)
        fillp(ctx, lit(pal("sky"), 0.4), math.sin(math.pi * ph) ** 0.5 * 0.9)
        box(ctx, -26, -108, 52, 14, 5, dk(c, 0.1), horiz=True)
        ctx.move_to(-10, -108)
        ctx.line_to(10, -108)
        ctx.curve_to(10, -112, 20, -114, 24, -124)
        ctx.curve_to(26, -164, 22, -170, 0, -170)
        ctx.curve_to(-22, -170, -26, -164, -24, -124)
        ctx.curve_to(-20, -114, -10, -112, -10, -108)
        ctx.close_path()
        ctx.set_source(lingrad(-26, 0, 26, 0, [(0, lit(pal("sky"), 0.4), 0.72), (0.5, pal("sky"), 0.5), (1, dk(pal("sky"), 0.15), 0.72)]))
        ctx.fill()
        ctx.save()
        ctx.move_to(-26, -118)
        ctx.curve_to(-24, -150, -22, -170, 0, -170)
        ctx.curve_to(22, -170, 26, -150, 24, -118)
        ctx.close_path()
        ctx.clip()
        for k in range(4):
            bph = (t * 0.28 + k * 0.25) % 1.0
            ball(ctx, -8 + k * 5 + math.sin(bph * 9 + k) * 2, -112 - bph * 52, 2 + k % 2, 2 + k % 2, WHITE_, hi=0.0, lo=0.0,
                 a=math.sin(math.pi * bph) * 0.7)
        ctx.restore()
        rrect(ctx, -18, -160, 4, 36, 2)
        fillp(ctx, WHITE_, 0.5)
        box(ctx, -6, -176, 12, 8, 3, pal("night"), hi=0.3, horiz=True)


@furn("washing_machine", "appliance", (86, 98), {"state": "run"}, ("home", "laundry", "washer", "appliance"),
      "Mesin cuci pintu depan dengan drum berputar berisi cucian; state 'run' memutar drum, 'idle' diam.")
def draw_washing_machine(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["snow"])
    spin = 0.0 if state == "idle" else t * 2.4
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 50, 0.3)
        for fx in (-34, 34):
            leg(ctx, fx, -6, 0, 8, pal("night"))
        box(ctx, -40, -94, 80, 90, 8, c, horiz=True)
        rrect(ctx, -34, -90, 68, 14, 4)
        ctx.set_source(lingrad(0, -90, 0, -76, [(0, lit(pal("ocean"), 0.1)), (1, dk(pal("ocean"), 0.2))]))
        ctx.fill()
        ball(ctx, 22, -83, 5, 5, pal("snow"), hi=0.4)
        for i in range(3):
            ell(ctx, -26 + i * 8, -83, 2, 2)
            fillp(ctx, [pal("green"), pal("amber"), pal("sky")][i], 0.9)
        ball(ctx, 0, -40, 29, 29, dk(c, 0.18), hi=0.0, lo=0.2)
        ball(ctx, 0, -40, 23, 23, pal("steel"), hi=0.2, lo=0.35)
        ctx.save()
        ell(ctx, 0, -40, 21, 21)
        ctx.clip()
        ctx.set_source(lingrad(0, -62, 0, -18, [(0, lit(pal("ocean"), 0.1)), (1, dk(pal("ocean"), 0.4))]))
        ctx.paint()
        for i, cc in enumerate((pal("coral"), pal("gold"), pal("blue"), pal("teal"))):
            a = spin + i * TAU / 4 + 0.4
            ball(ctx, math.cos(a) * 11, -40 + math.sin(a) * 11, 9, 7, cc, rot=a, hi=0.2)
        ctx.restore()
        ell(ctx, -8, -52, 9, 4, -0.6)
        fillp(ctx, WHITE_, 0.35)
        ctx.arc(0, -40, 22.5, 0, TAU)
        ctx.set_line_width(1.6)
        setc(ctx, lit(pal("mist"), 0.5), 0.8)
        ctx.stroke()


@furn("stand_fan", "appliance", (68, 128), {}, ("home", "fan", "cooling", "indonesia"),
      "Kipas angin berdiri dengan baling berputar dan kepala yang menoleh pelan (osilasi).")
def draw_stand_fan(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["sky"])
    speed = 0.0 if state == "off" else 1.0
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 40, 0.3)
        ell(ctx, 0, -5, 30, 6)
        fillp(ctx, dk(pal("night"), 0.0))
        ell(ctx, 0, -7, 30, 6)
        fillp(ctx, lit(pal("night"), 0.25))
        box(ctx, -4, -64, 8, 58, 3, pal("steel"), horiz=True)
        osc = math.sin(t * 0.8)
        ctx.save()
        ctx.translate(osc * 4, -88)
        ctx.scale(0.86 + 0.14 * math.cos(t * 0.8), 1.0)
        ball(ctx, 0, 0, 34, 34, lit(c, 0.35), hi=0.0, lo=0.1, a=0.35)
        for k in range(4):
            a = t * 9.5 * speed + k * TAU / 4
            ctx.save()
            ctx.rotate(a)
            ctx.move_to(0, 0)
            ctx.curve_to(8, -8, 12, -22, 3, -28)
            ctx.curve_to(-6, -22, -8, -8, 0, 0)
            ctx.set_source(lingrad(0, 0, 0, -28, [(0, lit(c, 0.1)), (1, dk(c, 0.2))]))
            ctx.fill()
            ctx.restore()
        ball(ctx, 0, 0, 6, 6, pal("gold"), hi=0.4)
        for r in (14, 22, 32):
            ctx.arc(0, 0, r, 0, TAU)
            ctx.set_line_width(1.4)
            setc(ctx, lit(pal("mist"), 0.5), 0.75)
            ctx.stroke()
        for k in range(8):
            a = k * TAU / 8
            stroke_line(ctx, [(math.cos(a) * 6, math.sin(a) * 6), (math.cos(a) * 33, math.sin(a) * 33)], lit(pal("mist"), 0.45), 1.0, 0.5)
        ctx.restore()
        ball(ctx, 0, -48, 5, 4, pal("coral"), hi=0.3)


@furn("ceiling_fan", "appliance", (150, 60), {}, ("home", "fan", "cooling", "ceiling"),
      "Kipas angin langit-langit tiga bilah dengan baling berputar; state 'off' diam.",
      anchor="centre")
def draw_ceiling_fan(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["wood"])
    spd = 0.0 if state == "off" else 1.0
    with placed(ctx, x, y, scale):
        stroke_line(ctx, [(0, -30), (0, -10)], pal("steel"), 4.0)
        ell(ctx, 0, -28, 8, 3)
        fillp(ctx, pal("steel"))
        blades = []
        for k in range(3):
            a = t * 7.0 * spd + k * TAU / 3
            blades.append((math.sin(a), a))
        blades.sort()
        if spd > 0:
            ell(ctx, 0, 4, 66, 12)
            fillp(ctx, WHITE_, 0.08)

        def blade(a):
            ex, ey = math.cos(a) * 62, math.sin(a) * 11
            nx, ny = -math.sin(a) * 0.18, math.cos(a) * 0.04
            wd = 8 + 4 * abs(math.sin(a))
            ctx.move_to(0, 2)
            ctx.line_to(ex * 0.3, ey * 0.3 + 2 - wd * 0.3)
            ctx.curve_to(ex * 0.8, ey * 0.8 + 2 - wd, ex, ey + 2 - wd * 0.6, ex, ey + 2)
            ctx.curve_to(ex, ey + 2 + wd * 0.7, ex * 0.8, ey * 0.8 + 2 + wd, ex * 0.3, ey * 0.3 + 2 + wd * 0.3)
            ctx.close_path()
            ctx.set_source(lingrad(0, 2 - wd, 0, 2 + wd, [(0, lit(c, 0.25)), (1, dk(c, 0.25))]))
            ctx.fill()
        for s, a in blades:
            if s < 0:
                blade(a)
        ball(ctx, 0, 2, 12, 7, pal("steel"), hi=0.3)
        for s, a in blades:
            if s >= 0:
                blade(a)
        ball(ctx, 0, 6, 9, 5, lit(pal("steel"), 0.2), hi=0.4)


@furn("air_conditioner_wall", "appliance", (160, 100), {}, ("home", "ac", "cooling", "apartment"),
      "AC dinding dengan lampu indikator dan garis angin dingin yang mengalir ke bawah.",
      anchor="centre")
def draw_ac(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["ice"])
    with placed(ctx, x, y, scale):
        by = -32
        box(ctx, -72, by, 144, 44, 12, c, hi=0.3, lo=0.2, horiz=False)
        rrect(ctx, -62, by + 6, 124, 6, 3)
        fillp(ctx, dk(c, 0.18))
        poly(ctx, [(-66, by + 36), (66, by + 36), (62, by + 46), (-62, by + 46)])
        ctx.set_source(lingrad(0, by + 36, 0, by + 46, [(0, lit(c, 0.05)), (1, dk(c, 0.3))]))
        ctx.fill()
        ball(ctx, 52, by + 22, 3, 3, pal("sky"), hi=0.4)
        glow(ctx, 52, by + 22, 10, pal("sky"), 0.25 + 0.12 * math.sin(t * 2))
        rrect(ctx, -56, by + 18, 30, 8, 3)
        ctx.set_source(lingrad(0, by + 18, 0, by + 26, [(0, lit(pal("ocean"), 0.1)), (1, dk(pal("ocean"), 0.3))]))
        ctx.fill()
        for k in range(5):
            xx = -52 + k * 26
            for j in range(3):
                ph = (t * 0.45 + j / 3 + k * 0.17) % 1.0
                yy = by + 50 + ph * 40
                sw = math.sin(ph * 5 + k) * 3
                stroke_line(ctx, [(xx + sw, yy), (xx + sw * 0.6 + 1, yy + 12 * (1 - ph * 0.5))], lit(pal("ice"), 0.2), 2.0,
                            math.sin(math.pi * ph) * 0.55)


@furn("standing_mirror", "decor", (66, 160), {}, ("home", "mirror", "bedroom", "decor"),
      "Cermin berdiri berbingkai kayu dengan kilau yang bergeser pelan.")
def draw_standing_mirror(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["ochre"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 34, 0.3)
        for s in (-1, 1):
            stroke_line(ctx, [(s * 18, -8), (s * 26, 0)], dk(c, 0.3), 5)
        stroke_line(ctx, [(-24, 0), (-18, -140)], dk(c, 0.25), 5)
        ctx.save()
        ctx.translate(0, -78)
        rrect(ctx, -29, -76, 58, 152, 28)
        hfill(ctx, c, -29, 29, 0.25, 0.3)
        rrect(ctx, -23, -70, 46, 140, 23)
        ctx.set_source(lingrad(-23, -70, 23, 70, [(0, pal("ice")), (0.5, pal("sky")), (1, pal("ocean"))]))
        ctx.fill()
        ctx.save()
        rrect(ctx, -23, -70, 46, 140, 23)
        ctx.clip()
        ph = (t * 0.2) % 1.0
        sx = -50 + ph * 110
        poly(ctx, [(sx, -80), (sx + 14, -80), (sx - 34, 80), (sx - 48, 80)])
        fillp(ctx, WHITE_, 0.35 * math.sin(math.pi * ph))
        poly(ctx, [(-23, -70), (-6, -70), (-23, -30)])
        fillp(ctx, WHITE_, 0.2)
        ctx.restore()
        ctx.restore()


@furn("kitchen_sink_with_tap", "kitchen", (150, 112), {}, ("kitchen", "sink", "tap", "water"),
      "Meja cuci piring dengan bak, keran leher angsa, dan tetesan air yang jatuh berulang.")
def draw_kitchen_sink(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["teal"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 80, 0.3)
        box(ctx, -70, -62, 140, 56, 4, c, horiz=False)
        for i in range(2):
            rrect(ctx, -64 + i * 64, -56, 60, 44, 3)
            fillp(ctx, lit(c, 0.1))
            knob(ctx, -14 + i * 24 + (i * 0), -34, 2.6, pal("gold"))
        for fx in (-62, 62):
            leg(ctx, fx, -8, 0, 8, dk(c, 0.4))
        box(ctx, -76, -72, 152, 12, 4, pal("snow"), hi=0.3, horiz=False)
        ell(ctx, -18, -72, 34, 6)
        fillp(ctx, dk(pal("steel"), 0.1))
        ell(ctx, -18, -71, 30, 4.4)
        ctx.set_source(lingrad(0, -75, 0, -67, [(0, dk(pal("steel"), 0.3)), (1, lit(pal("steel"), 0.1))]))
        ctx.fill()
        ctx.set_line_width(5)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(40, -72)
        ctx.line_to(40, -112)
        ctx.curve_to(40, -124, 8, -124, 8, -108)
        ctx.line_to(8, -102)
        ctx.set_source(lingrad(0, -124, 0, -72, [(0, lit(pal("steel"), 0.4)), (1, pal("steel"))]))
        ctx.stroke()
        ball(ctx, 40, -74, 7, 4, pal("steel"), hi=0.3)
        ph = (t * 0.9) % 1.0
        dy = -100 + ph * 24
        ell(ctx, 8, dy, 1.8, 2.6 + ph * 2)
        fillp(ctx, lit(pal("sky"), 0.3), 0.9 * min(1.0, ph * 6) * (1 - max(0.0, ph - 0.85) * 6))
        r = ((t * 0.9 + 0.1) % 1.0)
        ell(ctx, 8, -70, 3 + r * 7, 1 + r * 2)
        ctx.set_line_width(1.0)
        setc(ctx, lit(pal("ice"), 0.6), (1 - r) * 0.7)
        ctx.stroke()
        ball(ctx, 62, -78, 6, 8, pal("gold"))
        ell(ctx, 62, -86, 6, 2.2)
        fillp(ctx, lit(pal("gold"), 0.4))


@furn("dish_rack_rak_piring", "kitchen", (96, 70), {}, ("kitchen", "indonesia", "dishes", "rack"),
      "Rak piring kawat berisi piring berdiri dan gelas terbalik, dengan nampan penampung.")
def draw_dish_rack(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["steel"]) if color else pal("ocean")
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 52, 0.3)
        box(ctx, -46, -8, 92, 8, 4, dk(c, 0.1), horiz=False)
        for i in range(5):
            ctx.save()
            ctx.translate(-34 + i * 10, -10)
            ctx.rotate(-0.08)
            ell(ctx, 0, -22, 5, 22)
            ctx.set_source(lingrad(-5, 0, 5, 0, [(0, lit([pal("snow"), pal("cream"), pal("sky"), pal("snow"), pal("mint")][i], 0.0)), (1, dk(pal("mist"), 0.1))]))
            ctx.fill()
            ell(ctx, 0, -22, 2.4, 14)
            fillp(ctx, [pal("coral"), pal("gold"), pal("teal"), pal("rose"), pal("sky")][i], 0.6)
            ctx.restore()
        for i in range(2):
            ctx.save()
            ctx.translate(26 + i * 18, -10)
            ctx.move_to(-7, -20)
            ctx.line_to(7, -20)
            ctx.line_to(6, 0)
            ctx.line_to(-6, 0)
            ctx.close_path()
            ctx.set_source(lingrad(-7, 0, 7, 0, [(0, lit(pal("ice"), 0.4), 0.8), (1, dk(pal("ice"), 0.2), 0.8)]))
            ctx.fill()
            ell(ctx, 0, -20, 7, 2)
            fillp(ctx, lit(pal("ice"), 0.6), 0.9)
            ctx.restore()
        for k in range(4):
            xx = -42 + k * 28
            stroke_line(ctx, [(xx, -8), (xx, -26)], lit(c, 0.4), 1.6, 0.8)
        stroke_line(ctx, [(-44, -26), (44, -26)], lit(c, 0.4), 1.6, 0.8)
        ph = (t * 0.5) % 1.0
        ell(ctx, -20 + (ph * 4), -2, 1.6, 2.2)
        fillp(ctx, lit(pal("ice"), 0.5), math.sin(math.pi * ph) * 0.7)


@furn("cupboard_kitchen_wall", "kitchen", (140, 84), {}, ("kitchen", "cupboard", "storage", "wall"),
      "Lemari dapur gantung dua pintu dengan gagang bulat dan sisi pintu menyala lembut.",
      anchor="centre")
def draw_kitchen_cupboard(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["coral"]) if color else mix(pal("terracotta"), pal("wood"), 0.3)
    k = num(progress, 1.0 if state == "open" else 0.0)
    with placed(ctx, x, y, scale):
        box(ctx, -64, -38, 128, 76, 5, dk(c, 0.15), horiz=True, rim=False)
        rrect(ctx, -58, -32, 116, 64, 3)
        fillp(ctx, dk(c, 0.5))
        if k > 0.01:
            for i in range(3):
                rrect(ctx, -52 + i * 26, 6, 18, 20, 4)
                fillp(ctx, [pal("snow"), pal("gold"), pal("sky")][i])
            rrect(ctx, -56, -4, 112, 3, 1.5)
            fillp(ctx, lit(c, 0.2))
        dw = 56 * (1 - 0.75 * k)
        for s, off in ((-1, 0), (1, 0)):
            x0 = s * 58
            poly(ctx, [(x0, -34), (x0 - s * dw, -34 + 4 * k), (x0 - s * dw, 34 - 4 * k), (x0, 34)])
            a, b = sorted((x0, x0 - s * dw))
            ctx.set_source(lingrad(a, 0, b, 0, [(0, lit(c, 0.2)), (1, dk(c, 0.2))]))
            ctx.fill()
        if k < 0.5:
            for s in (-1, 1):
                knob(ctx, s * 7, 6, 3.2, pal("gold"))
            rrect(ctx, -52, -28, 44, 3, 1.5)
            fillp(ctx, WHITE_, 0.3)
            rrect(ctx, 8, -28, 44, 3, 1.5)
            fillp(ctx, WHITE_, 0.3)
        glow(ctx, 0, 40, 60, pal("gold"), 0.1)


@furn("window_curtains", "decor", (160, 180), {}, ("home", "window", "curtain", "daylight"),
      "Jendela dengan gorden tebal yang bergoyang ditiup angin dan cahaya pagi di luar.",
      anchor="centre")
def draw_window_curtains(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["violet"]) if color else pal("plum")
    with placed(ctx, x, y, scale):
        box(ctx, -52, -64, 104, 128, 5, pal("snow"), hi=0.2, horiz=False)
        rrect(ctx, -46, -58, 92, 116, 3)
        ctx.set_source(lingrad(0, -58, 0, 58, [(0, pal("sky")), (1, lit(pal("ice"), 0.5))]))
        ctx.fill()
        ctx.save()
        rrect(ctx, -46, -58, 92, 116, 3)
        ctx.clip()
        glow(ctx, 22, -34, 40, pal("gold"), 0.6)
        ball(ctx, 24, -36, 9, 9, lit(pal("gold"), 0.5), hi=0.0)
        cx = ((t * 4) % 140) - 70
        ball(ctx, cx, -20, 18, 6, WHITE_, hi=0.0, lo=0.05, a=0.85)
        ctx.move_to(-46, 58)
        ctx.curve_to(-20, 20, 10, 30, 46, 14)
        ctx.line_to(46, 58)
        ctx.close_path()
        fillp(ctx, pal("green"))
        ctx.restore()
        stroke_line(ctx, [(0, -58), (0, 58)], pal("snow"), 3.0)
        stroke_line(ctx, [(-46, 0), (46, 0)], pal("snow"), 3.0)
        stroke_line(ctx, [(-70, -78), (70, -78)], pal("walnut"), 4.0)
        for s in (-1, 1):
            ball(ctx, s * 72, -78, 5, 5, pal("gold"))
            sway = math.sin(t * 1.4 + (0 if s < 0 else 1.2))
            ctx.move_to(s * 66, -76)
            ctx.line_to(s * 14, -76)
            xs = []
            n = 7
            for i in range(n + 1):
                u = i / n
                xs.append((s * (14 + (66 - 14) * (1 - u) * 0 + 52 * u) * (1.0), 0))
            hem = 92
            ctx.line_to(s * (14 + 4 * sway), hem)
            for i in range(1, 9):
                u = i / 8
                xx = s * (14 + 52 * u)
                ctx.curve_to(xx - s * 3, hem + 8 * math.sin(i * 1.3 + t * 1.8), xx, hem + 5, xx + s * 0.0, hem + 3 * math.sin(i + t * 1.8))
            ctx.line_to(s * 66, hem)
            ctx.close_path()
            ctx.set_source(lingrad(s * 14, 0, s * 66, 0, [(0, lit(c, 0.2)), (0.5, c), (1, dk(c, 0.28))]))
            ctx.fill()
            for i in range(5):
                xx = s * (22 + i * 11)
                stroke_line(ctx, [(xx, -72), (xx + sway * 3 * (i % 2 + 0.5), 0), (xx + sway * 2, 84)], lit(c, 0.35) if i % 2 else dk(c, 0.3), 3.2, 0.4)


@furn("wall_clock_round_large", "decor", (110, 110), {}, ("home", "clock", "time", "wall"),
      "Jam dinding bulat besar berbingkai tebal dengan penunjuk hijau toska; detiknya menyapu halus dan `progress` mengatur jam.",
      anchor="centre")
def draw_wall_clock(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["teal"])
    base = num(progress, 10.12 / 12.0) * 12.0
    hours = base + t / 3600.0
    mins = (hours % 1.0) * 60.0 + t / 60.0 * 0
    with placed(ctx, x, y, scale):
        ball(ctx, 0, 0, 50, 50, c, hi=0.2, lo=0.0)
        ball(ctx, 0, 0, 43, 43, lit(c, 0.35), hi=0.1, lo=0.0)
        ell(ctx, -12, -22, 22, 8, -0.5)
        fillp(ctx, WHITE_, 0.22)
        for i in range(12):
            a = i * TAU / 12 - math.pi / 2
            big = i % 3 == 0
            ball(ctx, math.cos(a) * 36, math.sin(a) * 36, 3.2 if big else 1.8, 3.2 if big else 1.8, dk(c, 0.3) if big else pal("steel"), hi=0.1)
        ha = (hours % 12) / 12 * TAU - math.pi / 2
        ma = (mins / 60.0) * TAU - math.pi / 2
        sa = (t % 60) / 60 * TAU - math.pi / 2
        stroke_line(ctx, [(0, 0), (math.cos(ha) * 20, math.sin(ha) * 20)], dk(c, 0.4), 4.4)
        stroke_line(ctx, [(0, 0), (math.cos(ma) * 31, math.sin(ma) * 31)], dk(c, 0.4), 3.0)
        stroke_line(ctx, [(-math.cos(sa) * 8, -math.sin(sa) * 8), (math.cos(sa) * 33, math.sin(sa) * 33)], pal("berry"), 1.5)
        ball(ctx, 0, 0, 4, 4, pal("berry"), hi=0.4)


@furn("calendar_wall_hanging", "decor", (84, 108), {}, ("home", "calendar", "planning", "wall"),
      "Kalender dinding bergrid kosong (tanpa tanggal nyata); progress 0..1 menandai hari yang sudah dicoret.",
      anchor="centre")
def draw_calendar(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["berry"])
    done = int(num(progress) * 28.0)
    with placed(ctx, x, y, scale):
        box(ctx, -38, -50, 76, 100, 4, pal("snow"), hi=0.1, horiz=False)
        box(ctx, -38, -50, 76, 24, 4, c, hi=0.28, horiz=False)
        for sx in (-22, 0, 22):
            ball(ctx, sx, -50, 3.2, 3.2, pal("steel"), hi=0.4)
        rrect(ctx, -22, -42, 44, 5, 2.5)
        fillp(ctx, lit(c, 0.5), 0.8)
        rrect(ctx, -14, -33, 28, 3, 1.5)
        fillp(ctx, lit(c, 0.4), 0.6)
        stroke_line(ctx, [(0, -62), (0, -52)], pal("steel"), 2.0)
        ball(ctx, 0, -62, 3, 3, pal("gold"))
        for i in range(7):
            ell(ctx, -27 + i * 9, -20, 2.4, 1.4)
            fillp(ctx, pal("mist"), 0.9)
        for r in range(4):
            for k in range(7):
                n = r * 7 + k
                xx = -31 + k * 10.2
                yy = -12 + r * 15
                rrect(ctx, xx, yy, 9, 12, 2)
                fillp(ctx, lit(pal("cream"), 0.1) if k < 5 else lit(pal("rose"), 0.5))
                if n < done:
                    stroke_line(ctx, [(xx + 2, yy + 2), (xx + 7, yy + 10)], pal("coral"), 1.4, 0.9)
                    stroke_line(ctx, [(xx + 7, yy + 2), (xx + 2, yy + 10)], pal("coral"), 1.4, 0.9)
                else:
                    ell(ctx, xx + 4.5, yy + 6, 1.1, 1.1)
                    fillp(ctx, pal("mist"), 0.8)


# =========================================================================== HOUSEHOLD CHORES & DECOR
@furn("clothes_rack_jemuran_indoor", "laundry", (130, 130), {}, ("indonesia", "kos", "laundry", "drying"),
      "Jemuran lipat dalam ruangan berisi kaos, handuk, dan celana yang bergoyang pelan.")
def draw_clothes_rack(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["steel"]) if color else pal("ocean")
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 66, 0.28)
        for s in (-1, 1):
            stroke_line(ctx, [(s * 58, 0), (s * 40, -122)], lit(c, 0.15), 4)
            stroke_line(ctx, [(s * 26, -2), (s * 14, -122)], lit(c, 0.15), 3)
        stroke_line(ctx, [(-46, -118), (46, -118)], lit(c, 0.4), 3.4)
        stroke_line(ctx, [(-50, -82), (50, -82)], lit(c, 0.4), 3.0)
        stroke_line(ctx, [(-54, -46), (54, -46)], lit(c, 0.4), 3.0)

        def tee(cx, top, col_, sw):
            ctx.save()
            ctx.translate(cx, top)
            ctx.rotate(sw)
            poly(ctx, [(-10, 0), (-4, 3), (4, 3), (10, 0), (18, 8), (13, 14), (9, 10), (9, 36), (-9, 36), (-9, 10), (-13, 14), (-18, 8)])
            ctx.set_source(lingrad(-14, 0, 14, 36, [(0, lit(col_, 0.18)), (1, dk(col_, 0.2))]))
            ctx.fill()
            ctx.restore()
        sw = 0.05 * math.sin(t * 1.5)
        tee(-26, -118, pal("coral"), sw)
        tee(10, -118, pal("teal"), sw * 0.8 + 0.01)
        ctx.save()
        ctx.translate(34, -118)
        ctx.rotate(-sw)
        poly(ctx, [(-8, 0), (8, 0), (9, 56), (2, 56), (0, 22), (-2, 56), (-9, 56)])
        ctx.set_source(lingrad(-8, 0, 8, 56, [(0, lit(pal("blue"), 0.2)), (1, dk(pal("blue"), 0.2))]))
        ctx.fill()
        ctx.restore()
        ctx.save()
        ctx.translate(-26, -82)
        ctx.rotate(sw * 0.6)
        rrect(ctx, -14, 0, 28, 34, 3)
        ctx.set_source(lingrad(-14, 0, 14, 34, [(0, lit(pal("gold"), 0.2)), (1, dk(pal("gold"), 0.15))]))
        ctx.fill()
        for k in range(3):
            rrect(ctx, -12, 6 + k * 9, 24, 2.2, 1)
            fillp(ctx, WHITE_, 0.35)
        ctx.restore()
        ctx.save()
        ctx.translate(26, -82)
        ctx.rotate(-sw * 0.6)
        poly(ctx, [(-14, 0), (14, 0), (12, 30), (-12, 30)])
        fillp(ctx, pal("rose"))
        ctx.restore()


@furn("potted_plant_corner_large", "decor", (110, 176), {}, ("home", "plant", "green", "corner"),
      "Tanaman hias besar di pot tanah liat dengan daun lebar yang melambai pelan.")
def draw_big_plant(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    g = rgb(color, PALETTE["forest"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 44, 0.3)
        for i, (ang, ln, w, gc) in enumerate(((-0.9, 100, 17, g), (0.95, 106, 17, g), (-0.45, 130, 19, pal("green")), (0.4, 124, 19, g),
                                              (-0.1, 150, 20, pal("green")), (-1.25, 78, 15, g), (1.3, 82, 15, pal("green")))):
            ctx.save()
            ctx.translate(0, -48)
            ctx.rotate(ang + 0.04 * math.sin(t * 1.3 + i * 0.9))
            ctx.translate(0, 0)
            stroke_line(ctx, [(0, 0), (0, -ln * 0.35)], dk(gc, 0.2), 2.4)
            ctx.translate(0, -ln * 0.3)
            leaf(ctx, ln * 0.7, w, gc, 6 * math.sin(i))
            ctx.restore()
        ctx.move_to(-30, -52)
        ctx.line_to(30, -52)
        ctx.line_to(24, -6)
        ctx.curve_to(23, -1, 20, 0, 16, 0)
        ctx.line_to(-16, 0)
        ctx.curve_to(-20, 0, -23, -1, -24, -6)
        ctx.close_path()
        ctx.set_source(lingrad(-30, 0, 30, 0, [(0, lit(pal("terracotta"), 0.22)), (1, dk(pal("terracotta"), 0.3))]))
        ctx.fill()
        box(ctx, -33, -60, 66, 12, 5, pal("terracotta"), hi=0.3, horiz=True)
        ell(ctx, 0, -58, 28, 4)
        fillp(ctx, pal("bark"))


@furn("laundry_basket", "laundry", (76, 76), {}, ("home", "laundry", "basket", "clothes"),
      "Keranjang cucian plastik berlubang-lubang dengan baju yang menjuntai keluar.")
def draw_laundry_basket(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["sky"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 42, 0.3)
        for i, (cx, cy, col_, w) in enumerate(((-12, -56, pal("coral"), 16), (12, -58, pal("gold"), 15), (0, -52, pal("snow"), 18))):
            ball(ctx, cx, cy, w, 11, col_, hi=0.25)
        ctx.save()
        ctx.translate(26, -50)
        ctx.rotate(0.5 + 0.06 * math.sin(t * 1.1))
        poly(ctx, [(0, 0), (8, 0), (11, 22), (0, 26)])
        ctx.set_source(lingrad(0, 0, 10, 24, [(0, lit(pal("teal"), 0.2)), (1, dk(pal("teal"), 0.2))]))
        ctx.fill()
        ctx.restore()
        ctx.move_to(-34, -52)
        ctx.line_to(34, -52)
        ctx.line_to(28, -4)
        ctx.curve_to(27, -1, 24, 0, 20, 0)
        ctx.line_to(-20, 0)
        ctx.curve_to(-24, 0, -27, -1, -28, -4)
        ctx.close_path()
        ctx.set_source(lingrad(-34, 0, 34, 0, [(0, lit(c, 0.25)), (0.6, c), (1, dk(c, 0.28))]))
        ctx.fill()
        for r in range(3):
            for k in range(5):
                rrect(ctx, -24 + k * 11 + (r % 2) * 5, -42 + r * 14, 6, 8, 3)
                fillp(ctx, dk(c, 0.4), 0.55)
        box(ctx, -36, -58, 72, 9, 4, c, hi=0.35, horiz=True)
        rrect(ctx, -28, -56, 56, 2.4, 1.2)
        fillp(ctx, WHITE_, 0.4)


@furn("ironing_board_iron", "laundry", (150, 100), {}, ("home", "ironing", "laundry", "clothes"),
      "Meja setrika lipat dengan setrika uap yang mengepulkan uap tipis.")
def draw_ironing_board(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["blue"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 64, 0.28)
        stroke_line(ctx, [(-34, -2), (28, -64)], lit(pal("steel"), 0.1), 4)
        stroke_line(ctx, [(34, -2), (-28, -64)], lit(pal("steel"), 0.1), 4)
        stroke_line(ctx, [(-36, -2), (-26, -2)], pal("night"), 4)
        stroke_line(ctx, [(26, -2), (36, -2)], pal("night"), 4)
        ctx.move_to(-70, -72)
        ctx.curve_to(-74, -80, -60, -84, -30, -84)
        ctx.line_to(46, -84)
        ctx.curve_to(66, -84, 72, -74, 62, -66)
        ctx.line_to(-62, -66)
        ctx.curve_to(-68, -66, -70, -69, -70, -72)
        ctx.close_path()
        ctx.set_source(lingrad(0, -86, 0, -64, [(0, lit(c, 0.3)), (1, dk(c, 0.12))]))
        ctx.fill()
        for k in range(5):
            ell(ctx, -44 + k * 22, -76, 4, 2.4)
            fillp(ctx, lit(c, 0.55), 0.6)
        ctx.save()
        ctx.translate(-4, -84)
        ctx.move_to(-16, 0)
        ctx.line_to(14, 0)
        ctx.curve_to(26, 0, 30, -6, 24, -12)
        ctx.curve_to(18, -22, 6, -22, -6, -22)
        ctx.line_to(-16, -14)
        ctx.close_path()
        ctx.set_source(lingrad(-16, -22, 20, 0, [(0, lit(pal("coral"), 0.15)), (1, dk(pal("coral"), 0.25))]))
        ctx.fill()
        box(ctx, -17, -2, 44, 5, 2.5, pal("steel"), hi=0.4, horiz=True)
        rrect(ctx, -10, -24, 20, 6, 3)
        fillp(ctx, dk(pal("coral"), 0.3))
        ctx.restore()
        stroke_line(ctx, [(-20, -88), (-44, -80), (-62, -70)], pal("night"), 1.8, 0.8)
        steam(ctx, 8, -88, t, h=40, a=0.42, spread=8)


@furn("bathroom_bucket_gayung", "bathroom", (86, 80), {}, ("indonesia", "bathroom", "bucket", "gayung"),
      "Ember mandi plastik dengan gayung bergagang panjang, tetesan jatuh membuat riak.")
def draw_bucket_gayung(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["blue"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 42, 0.3)
        ctx.set_line_width(3.2)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(0, -52, 34, math.pi * 1.1, math.pi * 1.9)
        setc(ctx, lit(pal("steel"), 0.3), 0.95)
        ctx.stroke()
        ctx.move_to(-34, -60)
        ctx.line_to(34, -60)
        ctx.line_to(26, -4)
        ctx.curve_to(25, -1, 22, 0, 18, 0)
        ctx.line_to(-18, 0)
        ctx.curve_to(-22, 0, -25, -1, -26, -4)
        ctx.close_path()
        ctx.set_source(lingrad(-34, 0, 34, 0, [(0, lit(c, 0.28)), (0.55, c), (1, dk(c, 0.3))]))
        ctx.fill()
        for k in range(2):
            rrect(ctx, -30 + k * 4, -46 + k * 20, 60 - k * 8, 3, 1.5)
            fillp(ctx, lit(c, 0.35), 0.5)
        ell(ctx, 0, -60, 34, 8)
        fillp(ctx, lit(c, 0.4))
        ell(ctx, 0, -59.5, 30, 6)
        fillp(ctx, dk(c, 0.3))
        ell(ctx, 0, -58, 28, 5)
        ctx.set_source(lingrad(0, -62, 0, -53, [(0, lit(pal("sky"), 0.3)), (1, pal("ocean"))]))
        ctx.fill()
        r = (t * 0.7) % 1.0
        for j in range(2):
            rr = (r + j * 0.5) % 1.0
            ell(ctx, 14, -58, 3 + rr * 14, 1 + rr * 3.8)
            ctx.set_line_width(1.0)
            setc(ctx, lit(pal("ice"), 0.6), (1 - rr) * 0.8)
            ctx.stroke()
        ctx.save()
        ctx.translate(38, -66)
        ctx.rotate(0.55)
        box(ctx, -3, -50, 6, 56, 3, pal("coral"), hi=0.3, horiz=True)
        ctx.restore()
        ctx.save()
        ctx.translate(18, -62)
        ctx.rotate(0.2)
        ctx.move_to(-12, 0)
        ctx.curve_to(-12, 14, 12, 14, 12, 0)
        ctx.close_path()
        ctx.set_source(lingrad(-12, 0, 12, 14, [(0, lit(pal("coral"), 0.2)), (1, dk(pal("coral"), 0.28))]))
        ctx.fill()
        ctx.restore()
        ph = (t * 0.7 + 0.2) % 1.0
        ell(ctx, 22, -52 + ph * 8, 1.6, 2.2)
        fillp(ctx, lit(pal("ice"), 0.4), math.sin(math.pi * ph) * 0.85)


@furn("sapu_and_pengki", "cleaning", (76, 138), {}, ("indonesia", "home", "cleaning", "broom"),
      "Sapu ijuk bersandar dengan pengki dan sedikit debu di lantai.")
def draw_sapu_pengki(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["coral"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 44, 0.28)
        ctx.save()
        ctx.translate(-16, -4)
        ctx.rotate(0.12)
        box(ctx, -2.5, -130, 5, 112, 2.5, pal("wood"), horiz=True)
        poly(ctx, [(-6, -24), (6, -24), (16, 0), (-16, 0)])
        ctx.set_source(lingrad(-16, -24, 16, 0, [(0, lit(pal("gold"), 0.0)), (1, dk(pal("walnut"), 0.1))]))
        ctx.fill()
        for k in range(9):
            xx = -14 + k * 3.5
            stroke_line(ctx, [(xx * 0.45, -24), (xx, 0)], dk(pal("walnut"), 0.2) if k % 2 else lit(pal("tan"), 0.0), 1.2, 0.7)
        box(ctx, -7, -26, 14, 6, 2, c, hi=0.3, horiz=True)
        ctx.restore()
        ctx.save()
        ctx.translate(20, 0)
        ctx.move_to(-20, -2)
        ctx.line_to(18, -2)
        ctx.line_to(12, -14)
        ctx.line_to(-14, -14)
        ctx.close_path()
        ctx.set_source(lingrad(0, -14, 0, -2, [(0, lit(c, 0.3)), (1, dk(c, 0.2))]))
        ctx.fill()
        ctx.move_to(-14, -14)
        ctx.line_to(12, -14)
        ctx.line_to(10, -42)
        ctx.curve_to(2, -48, -8, -48, -14, -44)
        ctx.close_path()
        ctx.set_source(lingrad(-14, -14, 12, -44, [(0, c), (1, lit(c, 0.2))]))
        ctx.fill()
        ctx.set_line_width(4)
        ctx.arc(-1, -44, 8, math.pi, TAU)
        setc(ctx, dk(c, 0.15))
        ctx.stroke()
        ctx.restore()
        for gx, gy, q in scatter("sapu_dust", 5, 12, 2):
            ell(ctx, -28 + gx, -2 + gy, 3 + q * 2, 1.4)
            fillp(ctx, pal("tan"), 0.8)


@furn("mosquito_coil_smoke", "home", (72, 130), {}, ("indonesia", "night", "mosquito", "smoke"),
      "Obat nyamuk bakar spiral di dudukan logam, ujung membara dan asap melingkar naik.")
def draw_mosquito_coil(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["forest"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 34, 0.3)
        ell(ctx, 0, -6, 32, 8)
        fillp(ctx, dk(pal("steel"), 0.2))
        ell(ctx, 0, -9, 32, 8)
        ctx.set_source(lingrad(-32, -9, 32, -9, [(0, lit(pal("steel"), 0.4)), (1, dk(pal("steel"), 0.15))]))
        ctx.fill()
        ell(ctx, 0, -10, 24, 5.5)
        fillp(ctx, dk(pal("steel"), 0.25))
        pts = []
        for i in range(60):
            u = i / 59
            a = u * 4.4 * TAU
            r = 4 + u * 20
            pts.append((math.cos(a) * r, -14 + math.sin(a) * r * 0.24))
        stroke_line(ctx, pts, dk(c, 0.2), 3.6, 0.95)
        stroke_line(ctx, [(p[0], p[1] - 0.7) for p in pts], lit(c, 0.2), 1.6, 0.6)
        ex, ey = pts[0]
        glow(ctx, ex, ey - 2, 12, pal("amber"), 0.55 + 0.15 * math.sin(t * 4))
        ball(ctx, ex, ey - 1, 3, 2.2, pal("coral"), hi=0.4)
        for k in range(14):
            ph = (t * 0.2 + k / 14) % 1.0
            h = ph * 100
            sx = ex + math.sin(ph * TAU * 2.2 + k * 0.4) * (3 + ph * 12) + ph * 8
            sy = ey - 4 - h
            ball(ctx, sx, sy, 2.4 + ph * 5, 2.4 + ph * 5, pal("mist"), hi=0.1, lo=0.0, a=math.sin(math.pi * ph) ** 1.1 * 0.42)


@furn("lpg_cylinder_3kg", "kitchen", (52, 78), {}, ("indonesia", "kitchen", "gas", "tabung"),
      "Tabung gas elpiji 3 kg polos berwarna hijau, lengkap dengan katup dan pegangan atas.")
def draw_lpg(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=None, **kw):
    c = rgb(color, PALETTE["green"])
    with placed(ctx, x, y, scale):
        sh_ground(ctx, 30, 0.3)
        rrect(ctx, -22, -6, 44, 6, 3)
        fillp(ctx, dk(c, 0.4))
        ctx.move_to(-24, -10)
        ctx.line_to(-24, -50)
        ctx.curve_to(-24, -62, -14, -66, 0, -66)
        ctx.curve_to(14, -66, 24, -62, 24, -50)
        ctx.line_to(24, -10)
        ctx.curve_to(24, -4, 18, -3, 14, -3)
        ctx.line_to(-14, -3)
        ctx.curve_to(-18, -3, -24, -4, -24, -10)
        ctx.close_path()
        ctx.set_source(lingrad(-24, 0, 24, 0, [(0, lit(c, 0.3)), (0.45, c), (1, dk(c, 0.32))]))
        ctx.fill()
        rrect(ctx, -24, -38, 48, 3, 1.5)
        fillp(ctx, lit(c, 0.3), 0.6)
        rrect(ctx, -24, -20, 48, 3, 1.5)
        fillp(ctx, dk(c, 0.3), 0.6)
        rrect(ctx, -15, -58, 5, 36, 2.5)
        fillp(ctx, WHITE_, 0.38)
        box(ctx, -7, -72, 14, 8, 3, pal("steel"), hi=0.4, horiz=True)
        ctx.set_line_width(3)
        ctx.arc(0, -72, 12, math.pi * 1.05, math.pi * 1.95)
        setc(ctx, pal("steel"), 0.95)
        ctx.stroke()
        ball(ctx, 0, -78, 4, 3, pal("gold"), hi=0.4)


# =========================================================================== PUBLIC API
STATE_VARIANTS = {
    NS + "bed_single_kos": [{"state": "messy"}, {"state": "neat"}, {"progress": 0.5}],
    NS + "wardrobe_lemari": [{"state": "open"}, {"progress": 0.5}],
    NS + "fridge_two_door": [{"state": "open"}, {"progress": 0.5}],
    NS + "tv_stand_with_tv": [{"state": "off"}, {"state": "standby"}],
    NS + "rice_cooker": [{"state": "warm"}],
    NS + "washing_machine": [{"state": "idle"}],
    NS + "stand_fan": [{"state": "off"}],
    NS + "ceiling_fan": [{"state": "off"}],
    NS + "plastic_chair_stack": [{"progress": 0.7}],
    NS + "calendar_wall_hanging": [{"progress": 0.5}],
    NS + "cupboard_kitchen_wall": [{"state": "open"}],
    NS + "wall_clock_round_large": [{"progress": 0.25}],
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
    print(f"furniture_library: {res['count']} items ok={res['ok']}")
    for f in res["failures"]:
        print(" -", f)
