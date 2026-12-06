#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
nature_library — plants & nature bits (tropical + temperate), lineless Kurzgesagt-style, namespace "nature.".

Every item: fn(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw).
`wind` (0..2) scales the sway amplitude; sway is a smooth function of t, so it never pops. Anchors: "ground" =
(x, y) at the base centre (soft contact shadow included), "top" = attachment point of hanging things, "centre"
for sky items (moon_and_stars_cluster, rainbow_arc). rice_plants_row takes `progress` 0..1 (green -> golden).
"""
import math

import style_dna as sd
from prop_library import (TAU, ball, dk, ell, fillp, glow, leaf, lingrad, lit, mix, placed, poly, rgb, rng_for, rrect,
                          run_library_selftest, setc, stroke_line)

LIBRARY: dict = {}

NAVY = rgb("#1e293b")
SLATE = rgb("#5b697a")
STEEL = rgb("#6c7b90")
MIST = rgb("#b0b5ba")
SNOW = rgb("#e2e8f0")
GOLD = rgb("#fbbf24")
AMBER = rgb("#f59e0b")
OCHRE = rgb("#d58a1b")
TERRA = rgb("#d1884e")
WOOD = rgb("#b27044")
BARK = rgb("#69493e")
COFFEE = rgb("#52332a")
TEAL = rgb("#22b89b")
FOREST = rgb("#318570")
DTEAL = rgb("#0d4a42")
GREEN = rgb("#10b981")
SKY = rgb("#38bdf8")
BLUE = rgb("#3c84ba")
OCEAN = rgb("#0f9eb8")
CORAL = rgb("#ff6b8b")
BERRY = rgb("#c44555")
PINK = rgb("#ff8fa3")
PAPER = rgb("#fef3c7")
CREAM = rgb("#f9eec8")
LIME = rgb("#a3e635")
PLUM = rgb("#714374")
VIOLET = rgb("#a855f7")
SAND = rgb("#d9a27a")


# --------------------------------------------------------------------------- registration
def item(name, kind, size, anchor="ground", params=None, tags=(), desc="", biome=None, layer="prop"):
    """Register LIBRARY["nature.<name>"] + style_dna component; wrapper centres the box on (x, y)."""
    full = "nature." + name
    params = dict(params or {})

    def deco(fn):
        LIBRARY[full] = {"fn": fn, "kind": kind, "params": dict(params, t=0.0, scale=1.0), "tags": list(tags),
                         "desc": desc, "anchor": anchor, "size": tuple(size)}
        dy = {"ground": size[1] * 0.5, "top": -size[1] * 0.5 + 24}.get(anchor, 0.0)

        def centred(ctx, x, y, **kw):
            fn(ctx, x, y + dy * kw.get("scale", 1.0), **kw)

        sd.register_component(full, layer=layer, box=(int(size[0] + 60), int(size[1] + 60)), tags=tuple(tags),
                              sample_kwargs=dict(params, t=0.7), biome=biome)(centred)
        return fn
    return deco


# --------------------------------------------------------------------------- helpers
def shadow(ctx, rx, a=0.26):
    ctx.save()
    ctx.translate(0, 1.5)
    ctx.scale(1.0, min(0.17, 7.0 / rx))
    ctx.arc(0, 0, rx, 0, TAU)
    ctx.set_source_rgba(0.03, 0.02, 0.07, a)
    ctx.fill()
    ctx.restore()


def sw(t, wind, phase=0.0, period=3.2, amp=1.0):
    """Smooth gusty sway in -amp..amp (two incommensurate harmonics, continuous in t)."""
    return (math.sin(TAU * (t / period + phase)) * 0.75 + math.sin(TAU * (t / (period * 0.43) + phase * 2.3)) * 0.25) * amp * wind


def bez(p0, p1, p2, p3, u):
    k = 1 - u
    return (k ** 3 * p0[0] + 3 * k * k * u * p1[0] + 3 * k * u * u * p2[0] + u ** 3 * p3[0],
            k ** 3 * p0[1] + 3 * k * k * u * p1[1] + 3 * k * u * u * p2[1] + u ** 3 * p3[1])


def ribbon(ctx, pts, w0, w1, c, hi=0.25, lo=0.3, rings=0):
    """Tapering shaded stem along a polyline; returns nothing, fills immediately."""
    n = len(pts)
    left, right = [], []
    for i, p in enumerate(pts):
        a = pts[max(0, i - 1)]
        b = pts[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln, dx / ln
        w = (w0 + (w1 - w0) * i / (n - 1)) * 0.5
        left.append((p[0] + nx * w, p[1] + ny * w))
        right.append((p[0] - nx * w, p[1] - ny * w))
    poly(ctx, left + right[::-1])
    xs = [p[0] for p in left + right]
    ctx.set_source(lingrad(min(xs), 0, max(xs) + 0.01, 0, [(0, lit(c, hi)), (0.5, c), (1, dk(c, lo))]))
    ctx.fill()
    for k in range(rings):
        i = int((k + 1) * (n - 1) / (rings + 1))
        a, b = left[i], right[i]
        stroke_line(ctx, [a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 2), b], dk(c, 0.25), 1.2, 0.35)


def blob(ctx, cx, cy, r, c, ry=None, hi=0.3, lo=0.22):
    ball(ctx, cx, cy, r, r * 0.85 if ry is None else ry, c, hi=hi, lo=lo)


def petals(ctx, x, y, r, n, c, rot=0.0, centre=GOLD):
    for k in range(n):
        a = rot + k * TAU / n
        ell(ctx, x + math.cos(a) * r * 0.55, y + math.sin(a) * r * 0.55, r * 0.55, r * 0.34, a)
        ctx.set_source(lingrad(x - r, y - r, x + r, y + r, [(0, lit(c, 0.3)), (1, dk(c, 0.12))]))
        ctx.fill()
    ball(ctx, x, y, r * 0.24, r * 0.24, centre)


# =========================================================================== TREES
def frond(ctx, length, droop, c, phase_leaf=0.0):
    """Palm frond leaving the origin: arched rib with paired leaflets (local x right, up = -y)."""
    n = 13
    rib = [(u * length, -math.sin(u * 1.45) * length * 0.38 + u * u * droop * length) for u in [i / n for i in range(n + 1)]]
    for side in (1, -1):
        for i in range(1, n + 1):
            u = i / n
            px, py = rib[i]
            ll = length * 0.26 * math.sin(math.pi * (0.1 + 0.9 * u)) ** 0.8
            tx, ty = rib[i][0] - rib[i - 1][0], rib[i][1] - rib[i - 1][1]
            ln = math.hypot(tx, ty) or 1.0
            tx, ty = tx / ln, ty / ln
            nx, ny = -ty * side, tx * side
            tipx, tipy = px + nx * ll + tx * ll * 0.55, py + ny * ll + ty * ll * 0.55 + ll * 0.35
            poly(ctx, [(px - tx * 7, py - ty * 7), (tipx, tipy), (px + tx * 6, py + ty * 6)])
            ctx.set_source(lingrad(px, py - ll, px, py + ll, [(0, lit(c, 0.25 if side > 0 else 0.1)), (1, dk(c, 0.22 if side > 0 else 0.1))]))
            ctx.fill()
    stroke_line(ctx, rib, lit(c, 0.5), 2.4, 0.7)


@item("coconut_palm", "tree", (380, 470), "ground", {"color": "#318570", "wind": 1.0},
      ("kelapa", "tropis", "pantai", "pohon"), "Pohon kelapa tinggi melengkung dengan pelepah berayun dan sekumpulan kelapa muda.", biome="botanical")
def draw_coconut_palm(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, FOREST)
    with placed(ctx, x, y, scale):
        shadow(ctx, 50)
        s0 = sw(t, wind, 0.0, 4.0, 0.012)
        ctx.save()
        ctx.rotate(s0)
        top = (62, -345)
        trunk = [bez((0, 0), (-10, -110), (28, -240), top, i / 14) for i in range(15)]
        ribbon(ctx, trunk, 26, 15, rgb("#957463"), 0.2, 0.3, rings=9)
        ctx.save()
        ctx.translate(*top)
        ctx.rotate(sw(t, wind, 0.1, 3.0, 0.03))
        for k, (ang, ln, dr) in enumerate([(-170, 120, 0.45), (-10, 118, 0.5), (-140, 130, 0.35), (-40, 128, 0.35), (-112, 110, 0.18), (-68, 110, 0.18),
                                           (-155, 105, 0.7), (-25, 100, 0.7)]):
            ctx.save()
            a = math.radians(ang)
            if math.cos(a) < 0:
                ctx.scale(-1, 1)
                ctx.rotate(math.pi - a - sw(t, wind, 0.07 * k, 2.4, 0.045))
            else:
                ctx.rotate(a + sw(t, wind, 0.07 * k, 2.4, 0.045))
            frond(ctx, ln, dr, mix(c, GREEN, 0.25 * (k % 3) / 2.0))
            ctx.restore()
        for ox, oy in ((-10, 12), (6, 16), (-2, 6)):
            blob(ctx, ox, oy, 11, rgb("#d1884e") if ox > 0 else rgb("#b27044"))
        ctx.restore()
        ctx.restore()


@item("banana_tree", "tree", (250, 320), "ground", {"color": "#10b981", "wind": 1.0},
      ("pisang", "tropis", "kebun", "pohon"), "Pohon pisang berdaun lebar sobek-sobek dengan jantung ungu dan sesisir pisang menggantung.")
def draw_banana_tree(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, GREEN)
    with placed(ctx, x, y, scale):
        shadow(ctx, 60)
        stem = [(0, 0), (2, -50), (-2, -110), (0, -170)]
        ribbon(ctx, [bez(stem[0], stem[1], stem[2], stem[3], i / 10) for i in range(11)], 36, 24, mix(LIME, FOREST, 0.35), 0.25, 0.3, rings=5)
        ctx.save()
        ctx.translate(0, -170)
        for k, (ang, ln) in enumerate([(-110, 120), (-70, 130), (-30, 118), (-150, 112), (-190, 96), (10, 96)]):
            ctx.save()
            a = math.radians(ang + 90) + sw(t, wind, 0.09 * k, 2.8, 0.05)
            ctx.rotate(a)
            col = mix(c, LIME, 0.2 * (k % 2))
            ctx.new_path()
            ctx.move_to(0, 0)
            ctx.curve_to(26, -ln * 0.2, 30, -ln * 0.75, 2, -ln)
            ctx.curve_to(-30, -ln * 0.75, -26, -ln * 0.2, 0, 0)
            ctx.close_path()
            ctx.set_source(lingrad(-30, 0, 30, 0, [(0, lit(col, 0.22)), (1, dk(col, 0.28))]))
            ctx.fill()
            stroke_line(ctx, [(0, -4), (1, -ln * 0.5), (2, -ln * 0.96)], lit(col, 0.5), 2.2, 0.75)
            for j in range(5):
                yy = -ln * (0.18 + j * 0.16)
                stroke_line(ctx, [(0, yy), (24, yy - 10)], dk(col, 0.2), 1.0, 0.28)
                stroke_line(ctx, [(0, yy), (-24, yy - 10)], dk(col, 0.2), 1.0, 0.28)
            ctx.restore()
        ctx.restore()
        sg = sw(t, wind, 0.3, 3.0, 2.0)
        stroke_line(ctx, [(-2, -150), (16 + sg, -118), (20 + sg, -96)], dk(FOREST, 0.2), 4)
        for k in range(4):
            for j in range(3):
                bx = 20 + sg + (j - 1) * 7 + k * 1.2
                by = -98 + k * 7
                ball(ctx, bx, by + j * 1.5, 5, 9, mix(GOLD, LIME, 0.25 + 0.2 * k), rot=0.2 * (j - 1))
        ell(ctx, 22 + sg, -88, 8, 12, 0.3)
        ctx.set_source(lingrad(14, -100, 30, -76, [(0, lit(PLUM, 0.1)), (1, dk(PLUM, 0.3))]))
        ctx.fill()


@item("mango_tree_fruiting", "tree", (340, 380), "ground", {"color": "#318570", "wind": 1.0},
      ("mangga", "buah", "halaman", "pohon"), "Pohon mangga rindang berbuah, dengan buah kuning-oranye yang bergoyang di antara daun.", biome="botanical")
def draw_mango_tree(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, FOREST)
    with placed(ctx, x, y, scale):
        shadow(ctx, 90)
        ribbon(ctx, [bez((0, 0), (-4, -60), (8, -110), (0, -170), i / 10) for i in range(11)], 40, 26, BARK, 0.2, 0.3)
        stroke_line(ctx, [(0, -120), (-40, -170)], BARK, 12)
        stroke_line(ctx, [(2, -130), (48, -176)], BARK, 11)
        ctx.save()
        ctx.translate(0, -230)
        ctx.rotate(sw(t, wind, 0.0, 4.2, 0.012))
        for i, (ox, oy, r, col) in enumerate([(-96, 20, 66, dk(c, 0.2)), (96, 24, 64, dk(c, 0.15)), (0, 34, 80, dk(c, 0.1)), (-60, -34, 72, c),
                                              (62, -38, 70, c), (0, -62, 76, lit(c, 0.06)), (-100, -4, 46, c), (102, 0, 48, lit(c, 0.04))]):
            blob(ctx, ox + sw(t, wind, 0.06 * i, 3.4, 1.8), oy, r, col, ry=r * 0.82)
        for i, (ox, oy) in enumerate([(-40, -70), (30, -30), (-80, 10), (70, 20), (4, 40), (-20, -10)]):
            sg = sw(t, wind, 0.11 * i, 2.6, 1.8)
            stroke_line(ctx, [(ox, oy - 14), (ox + sg * 0.4, oy - 4)], dk(c, 0.3), 1.6, 0.9)
            ball(ctx, ox + sg, oy + 6, 9, 13, mix(GOLD, CORAL, 0.2 + 0.18 * (i % 3)), rot=0.3)
        for i, (ox, oy) in enumerate([(-30, -90), (50, -70), (-70, -40)]):
            ball(ctx, ox, oy, 6, 4, lit(c, 0.35), a=0.8)
        ctx.restore()


@item("bamboo_cluster", "plant", (260, 400), "ground", {"color": "#318570", "wind": 1.0},
      ("bambu", "tropis", "hutan", "kampung"), "Rumpun bambu berruas dengan daun-daun runcing yang bergoyang pelan tertiup angin.", biome="botanical")
def draw_bamboo(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, FOREST)
    stem_c = mix(LIME, FOREST, 0.45)
    with placed(ctx, x, y, scale):
        shadow(ctx, 70)
        for i, (bx, h, lean) in enumerate([(-50, 270, -0.12), (-20, 340, -0.04), (10, 300, 0.06), (42, 350, 0.1), (66, 250, 0.16)]):
            ctx.save()
            ctx.translate(bx, 0)
            ctx.rotate(lean + sw(t, wind, 0.1 * i, 3.4, 0.016) * (h / 300))
            ribbon(ctx, [(0, -h * u) for u in [k / 8 for k in range(9)]], 13, 9, mix(stem_c, GOLD, 0.15 * (i % 2)), 0.3, 0.3)
            for j in range(1, 9):
                yy = -h * j / 9.0
                ell(ctx, 0, yy, 7.5, 2.8)
                fillp(ctx, dk(stem_c, 0.3), 0.75)
            for j, (hh, dr) in enumerate([(0.62, 1), (0.8, -1), (0.96, 1)]):
                ctx.save()
                ctx.translate(0, -h * hh)
                for q in range(3):
                    ctx.save()
                    ctx.rotate(dr * (0.9 + q * 0.5) + sw(t, wind, 0.17 * (i + j + q), 2.2, 0.07))
                    leaf(ctx, 56, 7, mix(c, GREEN, 0.3 * (q % 2)), 0.0, vein=False)
                    ctx.restore()
                ctx.restore()
            ctx.restore()


@item("frangipani_tree", "tree", (300, 340), "ground", {"color": "#318570", "wind": 1.0},
      ("kamboja", "bunga", "tropis", "pohon"), "Pohon kamboja berbatang berkelok dengan daun lonjong dan bunga putih-merah muda berpusat kuning.", biome="botanical")
def draw_frangipani(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, FOREST)
    with placed(ctx, x, y, scale):
        shadow(ctx, 80)
        ribbon(ctx, [bez((0, 0), (-12, -50), (14, -90), (0, -130), i / 10) for i in range(11)], 36, 22, rgb("#957463"), 0.2, 0.28)
        branches = [((0, -120), (-70, -170), (-96, -200)), ((0, -128), (60, -176), (92, -204)), ((0, -130), (4, -190), (-14, -236))]
        for i, (a, m, e) in enumerate(branches):
            ribbon(ctx, [bez(a, m, m, e, k / 8) for k in range(9)], 16, 8, rgb("#957463"), 0.2, 0.28)
            ctx.save()
            ctx.translate(*e)
            ctx.rotate(sw(t, wind, 0.12 * i, 3.6, 0.03))
            for q in range(7):
                ctx.save()
                ctx.rotate(-math.pi / 2 - 1.5 + q * 0.5)
                leaf(ctx, 70, 14, mix(c, GREEN, 0.15 * (q % 3)), 0.0)
                ctx.restore()
            for q, (fx, fy) in enumerate([(-8, -6), (14, 4), (2, 18)]):
                petals(ctx, fx, fy, 12, 5, mix(SNOW, PINK, 0.15 + 0.2 * ((q + i) % 3)), 0.3 * q)
            ctx.restore()


@item("rain_tree_large", "tree", (440, 400), "ground", {"color": "#318570", "wind": 1.0},
      ("trembesi", "peneduh", "taman", "pohon"), "Pohon trembesi besar berkanopi payung lebar yang meneduhi halaman atau jalan kampung.", biome="botanical")
def draw_rain_tree(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, FOREST)
    with placed(ctx, x, y, scale):
        shadow(ctx, 130, 0.28)
        ribbon(ctx, [bez((0, 0), (-10, -70), (10, -120), (0, -170), i / 10) for i in range(11)], 58, 34, BARK, 0.22, 0.3)
        for side in (-1, 1):
            stroke_line(ctx, [(side * 2, -150), (side * 70, -196), (side * 120, -214)], BARK, 14)
        ctx.save()
        ctx.translate(0, -250)
        ctx.rotate(sw(t, wind, 0.0, 5.0, 0.006))
        for i, (ox, oy, r, col) in enumerate([(-170, 34, 58, dk(c, 0.22)), (170, 34, 58, dk(c, 0.22)), (-110, 40, 74, dk(c, 0.15)), (110, 42, 72, dk(c, 0.15)),
                                              (0, 50, 90, dk(c, 0.1)), (-120, -10, 78, c), (122, -8, 76, c), (-50, -40, 86, c), (54, -46, 84, lit(c, 0.04)),
                                              (0, -72, 78, lit(c, 0.08)), (-170, 6, 42, c), (172, 8, 42, c)]):
            blob(ctx, ox + sw(t, wind, 0.05 * i, 3.8, 1.6), oy, r, col, ry=r * 0.7)
        for i, (ox, oy) in enumerate([(-110, -50), (-20, -100), (80, -80), (150, -30)]):
            ball(ctx, ox, oy, 24, 9, lit(c, 0.3), a=0.55)
        ctx.restore()


@item("pine_tree", "tree", (190, 380), "ground", {"color": "#0d4a42", "wind": 1.0},
      ("pinus", "dataran_tinggi", "hutan", "pohon"), "Pohon pinus bertingkat kerucut dengan sisi terang di kiri dan bayangan hijau tua di kanan.", biome="botanical")
def draw_pine(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, DTEAL)
    with placed(ctx, x, y, scale):
        shadow(ctx, 56)
        ribbon(ctx, [(0, -u * 90) for u in [k / 6 for k in range(7)]], 22, 16, BARK, 0.2, 0.3)
        ctx.save()
        ctx.translate(0, -70)
        ctx.rotate(sw(t, wind, 0.0, 4.6, 0.012))
        for i, (yy, wd, h) in enumerate([(0, 82, 110), (-62, 68, 100), (-120, 54, 92), (-174, 40, 84), (-224, 28, 74)]):
            sg = sw(t, wind, 0.08 * i, 2.8, 2.0)
            top = (sg * (i + 1) * 0.35, yy - h)
            poly(ctx, [(-wd, yy), (top[0], top[1]), (wd, yy), (wd * 0.3, yy + 12), (-wd * 0.3, yy + 12)])
            ctx.set_source(lingrad(-wd, 0, wd, 0, [(0, lit(mix(c, GREEN, 0.4), 0.14)), (0.5, mix(c, FOREST, 0.35)), (1, dk(c, 0.3))]))
            ctx.fill()
            poly(ctx, [(-wd, yy), (top[0], top[1]), (-wd * 0.2, yy - h * 0.1)])
            fillp(ctx, lit(c, 0.25), 0.25)
        ctx.restore()


@item("cherry_blossom_tree", "tree", (360, 380), "ground", {"color": "#ff8fa3", "wind": 1.0},
      ("sakura", "musim_semi", "bunga", "pohon"), "Pohon sakura berbatang gelap dengan awan bunga merah muda dan kelopak yang jatuh berulang mulus.")
def draw_cherry_blossom(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, PINK)
    with placed(ctx, x, y, scale):
        shadow(ctx, 90)
        ribbon(ctx, [bez((0, 0), (-14, -60), (16, -100), (0, -160), i / 10) for i in range(11)], 36, 20, COFFEE, 0.25, 0.25)
        for sx, ex, ey in ((-1, -90, -214), (1, 96, -222), (0, -4, -250)):
            ribbon(ctx, [bez((0, -140), (sx * 30, -180), (sx * 60, -200), (ex, ey), k / 8) for k in range(9)], 16, 6, COFFEE, 0.25, 0.25)
        ctx.save()
        ctx.translate(0, -250)
        ctx.rotate(sw(t, wind, 0.0, 4.4, 0.01))
        for i, (ox, oy, r, col) in enumerate([(-110, 36, 56, dk(c, 0.18)), (110, 40, 56, dk(c, 0.18)), (0, 40, 72, dk(c, 0.1)), (-80, -8, 66, c),
                                              (82, -6, 66, c), (0, -42, 76, lit(c, 0.08)), (-130, 6, 36, c), (132, 8, 36, lit(c, 0.04))]):
            blob(ctx, ox + sw(t, wind, 0.07 * i, 3.6, 1.6), oy, r, col, ry=r * 0.84)
        ctx.restore()
        for k in range(12):
            ph = (t * 0.14 + k / 12.0) % 1.0
            px = -150 + (k * 71 % 300) + math.sin(ph * TAU * 1.4 + k) * 22 + wind * ph * 20
            py = -230 + ph * 236
            ell(ctx, px, py, 4.5, 2.6, ph * 6.0 + k)
            fillp(ctx, lit(c, 0.25), math.sin(math.pi * ph) * 0.9)


# =========================================================================== SMALL PLANTS
@item("flower_bush_hibiscus", "plant", (220, 190), "ground", {"color": "#ff6b8b", "wind": 1.0},
      ("kembang_sepatu", "bunga", "pagar", "halaman"), "Semak kembang sepatu rimbun dengan bunga merah muda besar berputik kuning yang bergoyang.", biome="botanical")
def draw_hibiscus(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    fc = rgb(color, CORAL)
    with placed(ctx, x, y, scale):
        shadow(ctx, 90)
        for i, (ox, oy, r, col) in enumerate([(-60, -50, 46, dk(FOREST, 0.15)), (60, -50, 46, dk(FOREST, 0.15)), (0, -60, 56, FOREST), (-30, -100, 42, lit(FOREST, 0.05)),
                                              (34, -98, 42, lit(FOREST, 0.08)), (0, -128, 36, lit(FOREST, 0.1))]):
            blob(ctx, ox + sw(t, wind, 0.08 * i, 3.2, 1.4), oy, r, col)
        for i, (fx, fy) in enumerate([(-50, -60), (30, -110), (62, -52), (-8, -140), (-18, -84)]):
            sg = sw(t, wind, 0.13 * i, 2.6, 1.8)
            petals(ctx, fx + sg, fy, 17, 5, mix(fc, lit(fc, 0.15), 0.4 * (i % 2)), 0.4 * i, centre=GOLD)
            stroke_line(ctx, [(fx + sg, fy), (fx + sg + 12, fy - 10)], lit(GOLD, 0.3), 1.6, 0.9)
            ball(ctx, fx + sg + 12, fy - 10, 2.4, 2.4, rgb("#fde68a"))


@item("flower_bed_mixed", "plant", (260, 120), "ground", {"color": "#ff8fa3", "wind": 1.0},
      ("taman", "bunga", "halaman", "bedeng"), "Bedeng bunga campuran dengan tanah gembur dan bunga aneka warna lembut yang bergoyang pelan.", biome="botanical")
def draw_flower_bed(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, PINK)
    cols = [c, GOLD, VIOLET, SKY, CORAL, SNOW]
    with placed(ctx, x, y, scale):
        shadow(ctx, 120)
        rrect(ctx, -116, -22, 232, 22, 9)
        ctx.set_source(lingrad(0, -22, 0, 0, [(0, lit(BARK, 0.15)), (1, dk(BARK, 0.25))]))
        ctx.fill()
        for i in range(14):
            bx = -104 + i * 16
            h = 40 + (i * 37 % 41)
            sg = sw(t, wind, 0.09 * i, 2.6, 2.6)
            stroke_line(ctx, [(bx, -16), (bx + sg * 0.4, -16 - h * 0.5), (bx + sg, -16 - h)], dk(FOREST, 0.05), 2.2)
            ctx.save()
            ctx.translate(bx, -16 - h * 0.35)
            ctx.rotate(0.8 if i % 2 else -0.8)
            leaf(ctx, 20, 5, lit(FOREST, 0.08), 0.0, vein=False)
            ctx.restore()
            petals(ctx, bx + sg, -16 - h - 4, 8 + (i % 3) * 1.5, 5 + (i % 3), cols[i % 6], 0.5 * i)


@item("grass_tufts", "plant", (200, 90), "ground", {"color": "#a3e635", "wind": 1.0},
      ("rumput", "ladang", "taman"), "Beberapa rumpun rumput lembut yang meliuk ke arah angin dengan nuansa hijau cerah.", biome="botanical")
def draw_grass(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, LIME)
    rng = rng_for("grass", 3)
    with placed(ctx, x, y, scale):
        shadow(ctx, 90, 0.18)
        for g in range(5):
            gx = -80 + g * 40 + float(rng.uniform(-6, 6))
            for b in range(9):
                h = 26 + float(rng.uniform(0, 36))
                lean = (b - 4) * 4.5
                sg = sw(t, wind, 0.07 * (g * 9 + b), 2.4, 5.0) * (h / 50)
                col = mix(dk(c, 0.25), c, (b % 3) / 2.0 * 0.8 + 0.1)
                poly(ctx, [(gx - 3 + b * 1.2 - 4, 0), (gx + lean + sg, -h), (gx + 3 + b * 1.2 - 4, 0)])
                fillp(ctx, mix(col, FOREST, 0.2))


@item("rice_plants_row", "crop", (320, 150), "ground", {"color": "#a3e635", "wind": 1.0, "progress": 0.0},
      ("padi", "sawah", "tanam", "panen"), "Barisan padi di sawah; progress 0 hijau muda tegak, 1 menguning dengan bulir menunduk siap panen.", biome="botanical")
def draw_rice_row(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, progress=0.0, **kw):
    p = max(0.0, min(1.0, float(progress)))
    green = rgb(color, LIME)
    ripe = mix(GOLD, OCHRE, 0.2)
    c = mix(green, ripe, smooth_step(p * 1.4 - 0.2))
    with placed(ctx, x, y, scale):
        ell(ctx, 0, -10, 150, 16)
        ctx.set_source(lingrad(0, -26, 0, 6, [(0, lit(SKY, 0.15), 0.85), (1, dk(OCEAN, 0.1), 0.95)]))
        ctx.fill()
        for i in range(17):
            bx = -144 + i * 18
            lh = 50 + p * 34 + (i * 53 % 17)
            for b in range(4):
                bb = (b - 1.5) * 4
                sg = sw(t, wind, 0.06 * (i * 4 + b), 2.7, 5.0) * 0.5
                droop = p * (12 + (i % 3) * 3)
                tip = (bx + bb * 2 + sg + droop * 0.9, -lh + droop * 0.5 + abs(bb))
                ctx.new_path()
                ctx.move_to(bx + bb - 2, -4)
                ctx.curve_to(bx + bb * 1.5, -lh * 0.5, bx + bb + sg * 0.6 + droop * 0.2, -lh * 0.9, tip[0], tip[1])
                ctx.curve_to(bx + bb + sg * 0.6 + droop * 0.2 + 4, -lh * 0.9, bx + bb * 1.5 + 4, -lh * 0.5, bx + bb + 2, -4)
                ctx.close_path()
                ctx.set_source(lingrad(bx - 8, 0, bx + 12, 0, [(0, lit(c, 0.2)), (1, dk(c, 0.2))]))
                ctx.fill()
                if p > 0.35:
                    for q in range(4):
                        ball(ctx, tip[0] - 2 + q * 2.2, tip[1] + 3 + q * 5 * p, 2.8, 5.2, mix(c, GOLD, 0.45 * p), rot=-0.3)
        ell(ctx, 0, -2, 156, 6)
        fillp(ctx, lit(SKY, 0.35), 0.28)


def smooth_step(v):
    v = max(0.0, min(1.0, v))
    return v * v * (3.0 - 2.0 * v)


@item("corn_stalks", "crop", (210, 330), "ground", {"color": "#318570", "wind": 1.0},
      ("jagung", "ladang", "pangan"), "Rumpun batang jagung tinggi berdaun panjang melengkung dengan tongkol kuning di tengah batang.", biome="botanical")
def draw_corn(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, FOREST)
    with placed(ctx, x, y, scale):
        shadow(ctx, 70)
        for i, (bx, h) in enumerate([(-44, 250), (4, 300), (50, 270)]):
            ctx.save()
            ctx.translate(bx, 0)
            ctx.rotate(sw(t, wind, 0.1 * i, 3.4, 0.02) * (h / 250))
            ribbon(ctx, [(0, -h * u) for u in [k / 8 for k in range(9)]], 9, 6, mix(LIME, FOREST, 0.4), 0.3, 0.3)
            for j, (yy, side) in enumerate([(0.2, 1), (0.34, -1), (0.5, 1), (0.64, -1), (0.8, 1)]):
                ctx.save()
                ctx.translate(0, -h * yy)
                ctx.rotate(side * (1.15 - 0.06 * j) + sw(t, wind, 0.09 * (i + j), 2.2, 0.08))
                leaf(ctx, 96 - j * 6, 11, mix(c, GREEN, 0.15 * (j % 2)), side * -14.0)
                ctx.restore()
            ctx.save()
            ctx.translate(side_x(i), -h * 0.52)
            ball(ctx, 0, 0, 9, 28, mix(GOLD, LIME, 0.2), rot=0.1)
            ell(ctx, 0, -2, 11, 30, 0.1)
            ctx.set_source(lingrad(-11, 0, 11, 0, [(0, lit(FOREST, 0.25), 0.9), (1, dk(FOREST, 0.15), 0.9)]))
            ctx.fill()
            ball(ctx, 0, -26, 4, 8, rgb("#d58a1b"))
            ctx.restore()
            ctx.restore()


def side_x(i):
    return 10 if i % 2 == 0 else -10


@item("sunflower", "plant", (150, 300), "ground", {"color": "#fbbf24", "wind": 1.0},
      ("bunga_matahari", "ladang", "cerah"), "Bunga matahari tinggi berkelopak emas dan cakram cokelat yang bergoyang dan menunduk ringan.", biome="botanical")
def draw_sunflower(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, GOLD)
    with placed(ctx, x, y, scale):
        shadow(ctx, 40)
        ctx.save()
        ctx.rotate(sw(t, wind, 0.0, 3.6, 0.03))
        ribbon(ctx, [bez((0, 0), (4, -70), (-6, -150), (0, -226), i / 10) for i in range(11)], 10, 7, mix(LIME, FOREST, 0.45), 0.3, 0.3)
        for yy, side in ((-70, 1), (-120, -1)):
            ctx.save()
            ctx.translate(0, yy)
            ctx.rotate(side * 1.1)
            leaf(ctx, 56, 20, mix(FOREST, GREEN, 0.3), side * -8.0)
            ctx.restore()
        ctx.translate(0, -234)
        ctx.rotate(0.12 + sw(t, wind, 0.2, 3.0, 0.03))
        for k in range(16):
            a = k * TAU / 16
            ell(ctx, math.cos(a) * 34, math.sin(a) * 34, 22, 8.5, a)
            fillp(ctx, mix(c, lit(c, 0.2), (k % 2) * 0.8) if k % 2 else dk(c, 0.08))
        for k in range(16):
            a = (k + 0.5) * TAU / 16
            ell(ctx, math.cos(a) * 28, math.sin(a) * 28, 20, 8, a)
            fillp(ctx, lit(c, 0.18))
        ball(ctx, 0, 0, 24, 24, COFFEE, hi=0.4, lo=0.2)
        for k in range(10):
            a = k * 2.4
            ball(ctx, math.cos(a) * k * 2.0, math.sin(a) * k * 2.0, 2.0, 2.0, lit(COFFEE, 0.45), a=0.8)
        ctx.restore()


@item("cactus_pot_desert", "plant", (130, 190), "ground", {"color": "#318570", "wind": 0.3},
      ("kaktus", "pot", "gurun", "meja"), "Kaktus bertangan dua dalam pot tanah liat dengan bunga kecil di pucuknya.", biome="botanical")
def draw_cactus(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=0.3, **kw):
    c = rgb(color, FOREST)
    with placed(ctx, x, y, scale):
        shadow(ctx, 50)
        ctx.save()
        ctx.rotate(sw(t, wind, 0.0, 4.0, 0.01))
        for pts, w in (([(0, -40), (0, -92), (0, -150)], 38), ([(-18, -80), (-44, -86), (-44, -122)], 20), ([(18, -66), (44, -72), (44, -108)], 20)):
            ribbon(ctx, [bez(pts[0], pts[1], pts[1], pts[2], k / 8) for k in range(9)], w, w * 0.92, mix(c, GREEN, 0.1), 0.3, 0.3)
        for sx, sy in ((0, -150), (-44, -122), (44, -108)):
            ball(ctx, sx, sy, 19 if sx == 0 else 10, 19 if sx == 0 else 10, mix(c, GREEN, 0.1))
        for k in range(5):
            stroke_line(ctx, [(-10, -50 - k * 18), (-10, -64 - k * 18)], lit(c, 0.4), 1.2, 0.35)
            stroke_line(ctx, [(10, -50 - k * 18), (10, -64 - k * 18)], lit(c, 0.4), 1.2, 0.35)
        petals(ctx, 0, -168, 10, 6, CORAL, 0.3)
        ctx.restore()
        shape_pot(ctx)


def shape_pot(ctx):
    poly(ctx, [(-34, -48), (34, -48), (26, 0), (-26, 0)])
    ctx.set_source(lingrad(-34, 0, 34, 0, [(0, lit(TERRA, 0.25)), (0.5, TERRA), (1, dk(TERRA, 0.3))]))
    ctx.fill()
    rrect(ctx, -38, -58, 76, 16, 6)
    ctx.set_source(lingrad(-38, 0, 38, 0, [(0, lit(TERRA, 0.35)), (1, dk(TERRA, 0.15))]))
    ctx.fill()
    ell(ctx, 0, -58, 32, 5)
    fillp(ctx, dk(BARK, 0.3))


@item("lotus_pond_leaves", "water", (320, 130), "ground", {"color": "#ff8fa3", "wind": 1.0},
      ("teratai", "kolam", "air", "bunga"), "Kolam kecil dengan daun teratai bundar dan dua bunga merah muda yang mengapung dan berayun.", biome="botanical")
def draw_lotus_pond(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    fc = rgb(color, PINK)
    with placed(ctx, x, y, scale):
        ell(ctx, 0, -16, 150, 20)
        ctx.set_source(lingrad(0, -36, 0, 6, [(0, lit(OCEAN, 0.2)), (1, dk(OCEAN, 0.25))]))
        ctx.fill()
        for k in range(3):
            ph = (t * 0.3 + k / 3.0) % 1.0
            ell(ctx, -20 + k * 30, -14, 24 + ph * 60, 3 + ph * 6)
            fillp(ctx, lit(OCEAN, 0.5), 0.3 * math.sin(math.pi * ph))
        pads = [(-100, -14, 38, 0.0), (-40, -8, 44, 0.3), (60, -16, 36, 0.6), (110, -8, 30, 0.9), (10, -22, 28, 0.15)]
        for i, (px, py, r, ph) in enumerate(pads):
            bobv = math.sin(TAU * (t / 3.0 + ph)) * 1.2
            ctx.save()
            ctx.translate(px, py + bobv)
            ctx.scale(1, 0.32)
            ctx.new_path()
            ctx.move_to(0, 0)
            ctx.arc(0, 0, r, 0.45, TAU - 0.0)
            ctx.close_path()
            ctx.set_source(lingrad(-r, -r, r, r, [(0, lit(FOREST, 0.2)), (1, dk(FOREST, 0.1))]))
            ctx.fill()
            ctx.restore()
            ell(ctx, px - r * 0.2, py + bobv - 3, r * 0.4, r * 0.1)
            fillp(ctx, lit(FOREST, 0.4), 0.45)
        for i, (fx, fy) in enumerate([(-10, -26), (84, -24)]):
            bobv = math.sin(TAU * (t / 3.4 + 0.2 * i)) * 1.4
            for k, a in enumerate((-0.9, -0.45, 0.0, 0.45, 0.9)):
                ctx.save()
                ctx.translate(fx, fy + bobv)
                ctx.rotate(a)
                leaf(ctx, 30 - abs(a) * 8, 8, mix(fc, lit(fc, 0.3), 0.5 * (k % 2)), 0.0, vein=False)
                ctx.restore()
            ball(ctx, fx, fy + bobv - 4, 4, 3, GOLD)


# =========================================================================== ROCKS, WATER, GROUND
@item("river_rocks", "rock", (240, 100), "ground", {"color": "#957463"},
      ("batu", "sungai", "kerikil"), "Tumpukan batu sungai halus berbagai ukuran dengan sisi terang di atas dan bayangan lembut.")
def draw_river_rocks(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, rgb("#957463"))
    with placed(ctx, x, y, scale):
        shadow(ctx, 110)
        for i, (rx, ry, r1, r2, col) in enumerate([(-70, -14, 54, 26, dk(c, 0.1)), (30, -16, 62, 32, c), (-8, -50, 36, 20, lit(c, 0.06)),
                                                   (90, -10, 32, 18, mix(c, SAND, 0.35)), (-110, -8, 28, 14, mix(c, SLATE, 0.3))]):
            ball(ctx, rx, ry, r1, r2, col, hi=0.28, lo=0.26)
            ell(ctx, rx - r1 * 0.25, ry - r2 * 0.45, r1 * 0.42, r2 * 0.2, -0.1)
            fillp(ctx, lit(col, 0.45), 0.3)


@item("boulder_mossy", "rock", (240, 190), "ground", {"color": "#6c7b90"},
      ("batu_besar", "lumut", "hutan"), "Batu besar berlumut hijau di bagian atas dengan retakan halus dan rumput kecil di kaki.", biome="botanical")
def draw_boulder(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, STEEL)
    with placed(ctx, x, y, scale):
        shadow(ctx, 100)
        ctx.new_path()
        ctx.move_to(-100, -4)
        ctx.curve_to(-112, -80, -70, -150, -10, -156)
        ctx.curve_to(52, -162, 108, -110, 100, -4)
        ctx.close_path()
        ctx.set_source(lingrad(-100, -150, 100, 0, [(0, lit(c, 0.28)), (0.5, c), (1, dk(c, 0.35))]))
        ctx.fill()
        ctx.new_path()
        ctx.move_to(-92, -80)
        ctx.curve_to(-70, -140, -20, -158, 14, -156)
        ctx.curve_to(70, -156, 100, -120, 96, -86)
        ctx.curve_to(70, -112, 40, -96, 10, -108)
        ctx.curve_to(-30, -96, -60, -92, -92, -80)
        ctx.close_path()
        ctx.set_source(lingrad(0, -160, 0, -80, [(0, lit(FOREST, 0.15)), (1, dk(FOREST, 0.1))]))
        ctx.fill()
        for px, py, r in ((-40, -124, 10), (30, -118, 12), (68, -102, 8)):
            ball(ctx, px, py, r, r * 0.6, lit(LIME, 0.0), a=0.8)
        stroke_line(ctx, [(-20, -70), (-8, -40), (-16, -14)], dk(c, 0.3), 1.6, 0.45)
        for g in range(5):
            gx = -96 + g * 8
            sg = sw(t, wind, 0.1 * g, 2.4, 3.0)
            poly(ctx, [(gx, -4), (gx + sg - 2, -26 - g % 3 * 4), (gx + 4, -4)])
            fillp(ctx, mix(LIME, FOREST, 0.3))


@item("small_waterfall_loop", "water", (200, 300), "ground", {"color": "#957463"},
      ("air_terjun", "curug", "hutan", "loop"), "Air terjun kecil dari tebing batu dengan aliran putih-biru berulang mulus dan percikan di dasar.", biome="botanical")
def draw_waterfall(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, rgb("#957463"))
    with placed(ctx, x, y, scale):
        shadow(ctx, 90)
        poly(ctx, [(-96, 0), (-80, -230), (-30, -272), (30, -272), (84, -230), (98, 0)])
        ctx.set_source(lingrad(-96, -270, 98, 0, [(0, lit(c, 0.2)), (1, dk(c, 0.35))]))
        ctx.fill()
        poly(ctx, [(-96, -150), (-70, -190), (-20, -170), (-10, -140)])
        fillp(ctx, dk(c, 0.2), 0.5)
        shape_fall = [(-26, -268), (26, -268), (30, -26), (-30, -26)]
        poly(ctx, shape_fall)
        ctx.set_source(lingrad(0, -268, 0, -26, [(0, lit(SKY, 0.55)), (1, lit(SKY, 0.25))]))
        ctx.fill()
        ctx.save()
        poly(ctx, shape_fall)
        ctx.clip()
        for k in range(7):
            sx = -20 + k * 7
            for j in range(3):
                ph = (t * 0.9 + j / 3 + k * 0.13) % 1.0
                yy = -268 + ph * 244
                rrect(ctx, sx - 1.6, yy, 3.2, 34, 1.6)
                fillp(ctx, (1, 1, 1), 0.55)
        ctx.restore()
        for k in range(8):
            ph = (t * 0.8 + k / 8.0) % 1.0
            a = math.pi + ph * math.pi
            r = 14 + ph * 38
            ball(ctx, math.cos(a) * r, -26 + math.sin(a) * r * 0.5 + ph * 12, 3.4 - ph * 1.6 + 1.0, 3.0, lit(SKY, 0.6), a=math.sin(math.pi * ph) * 0.7)
        ell(ctx, 0, -8, 70, 10)
        ctx.set_source(lingrad(0, -18, 0, 2, [(0, lit(SKY, 0.3), 0.8), (1, dk(OCEAN, 0.1), 0.85)]))
        ctx.fill()
        for k in range(3):
            ph = (t * 0.5 + k / 3.0) % 1.0
            ell(ctx, 0, -8, 24 + ph * 56, 3 + ph * 5)
            fillp(ctx, (1, 1, 1), 0.38 * math.sin(math.pi * ph))


@item("fallen_leaves_pile", "ground", (210, 90), "ground", {"color": "#d58a1b", "wind": 1.0},
      ("daun_kering", "musim_gugur", "taman"), "Tumpukan daun gugur oranye-cokelat dengan beberapa daun yang beterbangan pelan tertiup angin.", biome="botanical")
def draw_fallen_leaves(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, OCHRE)
    rng = rng_for("leafpile", 5)
    cols = [c, TERRA, GOLD, BERRY, WOOD]
    with placed(ctx, x, y, scale):
        shadow(ctx, 90, 0.2)
        ell(ctx, 0, -14, 88, 22)
        ctx.set_source(lingrad(0, -36, 0, 8, [(0, lit(c, 0.1)), (1, dk(c, 0.3))]))
        ctx.fill()
        for i in range(26):
            a = float(rng.uniform(0, TAU))
            d = float(rng.uniform(0, 1.0)) ** 0.7
            lx, ly = math.cos(a) * 78 * d, -14 + math.sin(a) * 18 * d - 8 * (1 - d)
            ell(ctx, lx, ly, 11, 5, float(rng.uniform(-0.8, 0.8)))
            col = cols[i % 5]
            ctx.set_source(lingrad(lx - 10, ly - 4, lx + 10, ly + 4, [(0, lit(col, 0.25)), (1, dk(col, 0.2))]))
            ctx.fill()
        for k in range(4):
            ph = (t * 0.25 + k / 4.0) % 1.0
            lx = -30 + ph * 140 * (0.5 + 0.5 * wind) + math.sin(ph * 9 + k) * 6
            ly = -22 - math.sin(math.pi * ph) * 40
            ell(ctx, lx, ly, 8, 3.6, ph * 8 + k)
            fillp(ctx, lit(cols[k], 0.2), math.sin(math.pi * ph))


@item("mushroom_cluster", "plant", (160, 130), "ground", {"color": "#c44555"},
      ("jamur", "hutan", "lembap"), "Segerombol jamur berbintik krem, topi merah-merah muda dan batang pucat di atas rumput lembap.")
def draw_mushrooms(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, BERRY)
    with placed(ctx, x, y, scale):
        shadow(ctx, 62, 0.22)
        for i, (mx, h, r, flip) in enumerate([(-34, 52, 34, 0), (8, 72, 40, 1), (46, 40, 24, 0), (-6, 34, 18, 1)]):
            squash = 1.0 + 0.012 * math.sin(TAU * (t / 2.8 + 0.2 * i))
            ribbon(ctx, [(mx + math.sin(u * 2.0 + i) * 2, -h * u * 0.9) for u in [k / 6 for k in range(7)]], r * 0.34, r * 0.28, CREAM, 0.1, 0.25)
            ctx.save()
            ctx.translate(mx, -h * 0.9)
            ctx.scale(1.0, squash)
            ctx.new_path()
            ctx.move_to(-r, 2)
            ctx.curve_to(-r, -r * 1.2, r, -r * 1.2, r, 2)
            ctx.curve_to(r * 0.5, 6, -r * 0.5, 6, -r, 2)
            ctx.close_path()
            col = mix(c, CORAL, 0.35 * flip)
            ctx.set_source(lingrad(-r, -r, r, r * 0.4, [(0, lit(col, 0.25)), (1, dk(col, 0.22))]))
            ctx.fill()
            for sx, sy, sr in ((-0.4, -0.55, 0.16), (0.2, -0.8, 0.13), (0.5, -0.4, 0.11)):
                ball(ctx, sx * r, sy * r, sr * r, sr * r * 0.75, PAPER)
            ctx.restore()
        for g in range(6):
            gx = -62 + g * 22
            sg = sw(t, wind, 0.1 * g, 2.5, 2.0)
            poly(ctx, [(gx - 3, 0), (gx + sg, -16 - g % 3 * 4), (gx + 3, 0)])
            fillp(ctx, mix(LIME, FOREST, 0.35))


@item("beehive_tree_branch", "wildlife", (260, 250), "top", {"color": "#fbbf24", "wind": 1.0},
      ("lebah", "sarang", "madu", "dahan"), "Dahan pohon dengan sarang lebah menggantung dan beberapa lebah terbang melingkar halus.", biome="botanical")
def draw_beehive_branch(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, GOLD)
    with placed(ctx, x, y, scale):
        ribbon(ctx, [bez((-120, 6), (-60, -4), (40, 14), (120, 0), i / 12) for i in range(13)], 18, 12, BARK, 0.2, 0.3)
        for lx, ly, a in ((-80, 0, -0.6), (-40, -2, -1.0), (60, 6, 0.7), (96, 2, 1.0)):
            ctx.save()
            ctx.translate(lx, ly)
            ctx.rotate(a + sw(t, wind, 0.1 * lx / 40.0, 2.8, 0.05))
            leaf(ctx, 44, 11, mix(FOREST, GREEN, 0.2), 0.0)
            ctx.restore()
        sg = sw(t, wind, 0.0, 3.6, 0.04)
        ctx.save()
        ctx.translate(0, 8)
        stroke_line(ctx, [(0, 0), (0, 16)], dk(BARK, 0.1), 3)
        ctx.rotate(sg)
        ctx.translate(0, 16)
        ctx.new_path()
        ctx.move_to(-14, 0)
        ctx.curve_to(-46, 36, -44, 96, -10, 142)
        ctx.curve_to(-4, 150, 4, 150, 10, 142)
        ctx.curve_to(44, 96, 46, 36, 14, 0)
        ctx.close_path()
        ctx.set_source(lingrad(-44, 0, 44, 0, [(0, lit(mix(c, TERRA, 0.4), 0.2)), (1, dk(mix(c, TERRA, 0.4), 0.25))]))
        ctx.fill()
        for k in range(4):
            yy = 30 + k * 28
            ell(ctx, 0, yy, 34 - k * 4, 6)
            fillp(ctx, dk(mix(c, TERRA, 0.4), 0.22), 0.6)
        ball(ctx, 0, 112, 7, 9, dk(BARK, 0.35))
        ctx.restore()
        for i in range(5):
            ang = TAU * (t / 2.6 + i / 5.0)
            r = 60 + 14 * math.sin(i * 1.7)
            bx = math.cos(ang) * r + sg * 40
            by = 70 + math.sin(ang * 1.0) * 26 + math.sin(ang * 3 + i) * 5
            ball(ctx, bx, by, 6, 4.2, c)
            stroke_line(ctx, [(bx - 2, by - 1), (bx - 2, by + 2)], dk(BARK, 0.4), 1.8, 0.8)
            wf = abs(math.sin(t * 38.0 + i)) * 0.6 + 0.4
            ell(ctx, bx - 1, by - 5, 5, 3 * wf, 0.4)
            fillp(ctx, (1, 1, 1), 0.55)


@item("vines_hanging", "plant", (240, 230), "top", {"color": "#318570", "wind": 1.0},
      ("sulur", "gantung", "hutan", "teras"), "Sulur hijau menjuntai dari atas dengan daun-daun hati yang berayun dengan jeda berbeda.", biome="botanical")
def draw_vines(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, FOREST)
    with placed(ctx, x, y, scale):
        stroke_line(ctx, [(-110, 0), (110, 0)], dk(BARK, 0.1), 7)
        for i, (vx, ln) in enumerate([(-96, 150), (-60, 210), (-26, 120), (6, 190), (38, 150), (72, 220), (100, 130)]):
            pts = []
            for k in range(11):
                u = k / 10.0
                pts.append((vx + sw(t, wind, 0.09 * i - u * 0.2, 3.0, 6.0) * u * (ln / 150.0), u * ln))
            stroke_line(ctx, pts, dk(c, 0.1), 2.6)
            for k in range(2, 11, 2):
                px, py = pts[k]
                ctx.save()
                ctx.translate(px, py)
                ctx.rotate((1 if (k // 2 + i) % 2 else -1) * 0.9 + sw(t, wind, 0.1 * (i + k), 2.2, 0.12))
                leaf(ctx, 24 + (k % 3) * 4, 11, mix(c, GREEN, 0.25 * ((k + i) % 3) / 2), 0.0, vein=False)
                ctx.restore()
            ball(ctx, pts[-1][0], pts[-1][1] + 4, 5, 5, lit(c, 0.2))


@item("moon_and_stars_cluster", "sky", (260, 220), "centre", {"color": "#fef3c7"},
      ("bulan", "bintang", "malam", "langit"), "Bulan sabit bercahaya lembut dikelilingi bintang yang berkelap-kelip bergantian.", layer="midground")
def draw_moon_stars(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, PAPER)
    with placed(ctx, x, y, scale):
        glow(ctx, -20, 0, 110, c, 0.25 + 0.04 * math.sin(TAU * t / 5.0))
        ctx.save()
        ctx.new_path()
        ctx.arc(-20, 0, 62, 0, TAU)
        ctx.new_sub_path()
        ctx.arc(8, -14, 54, 0, TAU)
        ctx.set_fill_rule(1)
        ctx.clip()
        ctx.set_fill_rule(0)
        ctx.arc(-20, 0, 66, 0, TAU)
        ctx.set_source(lingrad(-80, -60, 40, 60, [(0, lit(c, 0.3)), (1, dk(c, 0.18))]))
        ctx.fill()
        ctx.restore()
        for i, (sx, sy, r) in enumerate([(70, -60, 12), (96, 10, 8), (50, 56, 10), (-96, -70, 8), (88, -100, 6), (-110, 60, 7), (20, -96, 6)]):
            k = 0.55 + 0.45 * math.sin(TAU * (t / 2.4 + i * 0.19))
            glow(ctx, sx, sy, r * 2.6, c, 0.25 * k)
            pts = []
            for j in range(8):
                rr = r * k if j % 2 == 0 else r * 0.3 * k
                a = j * math.pi / 4 - math.pi / 2
                pts.append((sx + math.cos(a) * rr, sy + math.sin(a) * rr))
            poly(ctx, pts)
            fillp(ctx, lit(GOLD, 0.45), 0.95)


@item("rainbow_arc", "sky", (420, 230), "centre", {"color": "#fb7185"},
      ("pelangi", "hujan", "langit"), "Pelangi melengkung lembut dengan tujuh pita transparan yang menyala perlahan.", layer="midground")
def draw_rainbow(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    cols = [rgb(color, rgb("#fb7185")), AMBER, GOLD, LIME, SKY, BLUE, VIOLET]
    k = 0.9 + 0.1 * math.sin(TAU * t / 4.0)
    with placed(ctx, x, y + 80, scale):
        for i, col in enumerate(cols):
            r = 190 - i * 14
            ctx.new_path()
            ctx.arc(0, 0, r, math.pi, TAU)
            ctx.set_line_width(14.5)
            setc(ctx, col, 0.5 * k)
            ctx.stroke()
        for ox in (-1, 1):
            for j in range(3):
                ball(ctx, ox * 176 + (j - 1) * 16 * ox, 6 - j * 3, 30 - j * 4, 10, SNOW, hi=0.0, lo=0.05, a=0.55)


# =========================================================================== PUBLIC API
VARIANTS = {
    "nature.rice_plants_row": [{"progress": 1.0}, {"progress": 0.5}],
    "nature.coconut_palm": [{"wind": 0.0}, {"wind": 2.0}],
}


def list_items():
    return [{"name": n, "kind": v["kind"], "params": dict(v["params"]), "tags": list(v["tags"]), "desc": v["desc"],
             "anchor": v["anchor"], "size": list(v["size"])} for n, v in sorted(LIBRARY.items())]


def draw(name, ctx, x, y, **kw):
    """Draw a nature item by full ("nature.sunflower") or short name."""
    key = name if name in LIBRARY else "nature." + name
    return LIBRARY[key]["fn"](ctx, x, y, **kw)


def run_selftest():
    return run_library_selftest(LIBRARY, VARIANTS)
