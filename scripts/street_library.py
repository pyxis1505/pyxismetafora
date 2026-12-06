#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
street_library — street & neighbourhood life (kampung + modern city), lineless Kurzgesagt-style, namespace "street.".

Every item: fn(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw).
Anchor "ground": (x, y) is the contact point at the middle of the footprint (bottom-centre), soft contact shadow
included. Lights take state "on"/"off" (default on); traffic_light takes "red"/"yellow"/"green"/"cycle";
shop_rolling_door and gate items take `progress` where documented. No brand names, no readable text.
"""
import math

import style_dna as sd
from prop_library import (TAU, ball, dk, ell, fillp, glow, lingrad, lit, mix, placed, poly, rgb, rrect,
                          run_library_selftest, setc, stroke_line, vfill)
from vehicle_library import pane, rpoly, shape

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
WINE = rgb("#8b2942")
CREAM = rgb("#f9eec8")
PAPER = rgb("#fef3c7")
LIME = rgb("#a3e635")
PLUM = rgb("#714374")
ASPHALT = rgb("#29334d")
WARM = (1.0, 0.92, 0.62)


# --------------------------------------------------------------------------- registration
def item(name, kind, size, anchor="ground", params=None, tags=(), desc="", biome=None, layer="prop"):
    """Register LIBRARY["street.<name>"] + style_dna component; wrapper centres the box on (x, y)."""
    full = "street." + name
    params = dict(params or {})

    def deco(fn):
        LIBRARY[full] = {"fn": fn, "kind": kind, "params": dict(params, t=0.0, scale=1.0), "tags": list(tags),
                         "desc": desc, "anchor": anchor, "size": tuple(size)}
        dy = size[1] * 0.5 if anchor == "ground" else 0.0

        def centred(ctx, x, y, **kw):
            fn(ctx, x, y + dy * kw.get("scale", 1.0), **kw)

        sd.register_component(full, layer=layer, box=(int(size[0] + 60), int(size[1] + 60)), tags=tuple(tags),
                              sample_kwargs=dict(params, t=0.7), biome=biome)(centred)
        return fn
    return deco


# --------------------------------------------------------------------------- helpers
def on_state(state):
    return state not in ("off", "dark", False)


def shadow(ctx, rx, a=0.28):
    ctx.save()
    ctx.translate(0, 1.5)
    ctx.scale(1.0, min(0.17, 7.0 / rx))
    ctx.arc(0, 0, rx, 0, TAU)
    ctx.set_source_rgba(0.03, 0.02, 0.07, a)
    ctx.fill()
    ctx.restore()


def pole(ctx, x, y0, y1, w, c, hi=0.25):
    """Vertical shaded pole from y0 (bottom) up to y1."""
    rrect(ctx, x - w / 2, y1, w, y0 - y1, min(w * 0.4, 4))
    ctx.set_source(lingrad(x - w / 2, 0, x + w / 2, 0, [(0, lit(c, hi)), (0.55, c), (1, dk(c, 0.3))]))
    ctx.fill()


def flicker(t, seed=0.0):
    return 0.9 + 0.07 * math.sin(t * 11.0 + seed) + 0.03 * math.sin(t * 23.0 + seed * 2)


def string_lights(ctx, p0, p1, sag, n, t, cols, r=3.2, on=True):
    """Hanging string of bulbs between two points (thin light wire + twinkling bulbs)."""
    pts = []
    for i in range(n + 1):
        u = i / n
        pts.append((p0[0] + (p1[0] - p0[0]) * u, p0[1] + (p1[1] - p0[1]) * u + math.sin(math.pi * u) * sag))
    stroke_line(ctx, pts, lit(STEEL, 0.4), 1.0, 0.7)
    for i, (px, py) in enumerate(pts[1:-1], 1):
        k = 0.65 + 0.35 * math.sin(t * 3.0 + i * 1.7) if on else 0.0
        col = cols[i % len(cols)]
        if on:
            glow(ctx, px, py + 3, r * 4.0, col, 0.35 * k)
        ball(ctx, px, py + 3, r, r, mix(dk(col, 0.35), col, 0.3 + 0.7 * k), hi=0.2, lo=0.1)


def sway(t, period=2.6, phase=0.0, amp=1.0):
    return math.sin(TAU * (t / period + phase)) * amp


def arrow_mark(ctx, cx, cy, s, c):
    """Blank pictogram: a bold chevron arrow (no letters)."""
    poly(ctx, [(cx - s, cy + s * 0.1), (cx, cy - s), (cx + s, cy + s * 0.1), (cx + s * 0.45, cy + s * 0.1),
               (cx + s * 0.45, cy + s), (cx - s * 0.45, cy + s), (cx - s * 0.45, cy + s * 0.1)])
    fillp(ctx, c)


# =========================================================================== ROAD FURNITURE
@item("street_lamp_classic", "light", (200, 340), "ground", {"color": "#fbbf24", "state": "on"},
      ("lampu_jalan", "malam", "klasik", "taman"), "Lampu jalan klasik berlengan melengkung dengan lentera hangat yang berkedip halus.")
def draw_street_lamp_classic(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, GOLD)
    on = on_state(state)
    with placed(ctx, x, y, scale):
        shadow(ctx, 30)
        shape(ctx, [(-14, 0), (14, 0), (10, -18), (-10, -18)], dk(SLATE, 0.2), 3)
        pole(ctx, 0, -14, -280, 9, SLATE)
        shape(ctx, [(-8, -250), (8, -250), (8, -240), (-8, -240)], dk(SLATE, 0.1), 3)
        ctx.set_line_width(7)
        setc(ctx, SLATE)
        ctx.move_to(0, -284)
        ctx.curve_to(0, -312, 26, -318, 40, -306)
        ctx.stroke()
        k = flicker(t) if on else 0.0
        if on:
            glow(ctx, 40, -278, 90, c, 0.28 * k)
            poly(ctx, [(30, -268), (50, -268), (86, -8), (-6, -8)])
            ctx.set_source(lingrad(0, -268, 0, -8, [(0, c, 0.12 * k), (1, c, 0.0)]))
            ctx.fill()
        shape(ctx, [(26, -300), (54, -300), (50, -288), (30, -288)], dk(SLATE, 0.1), 4)
        shape(ctx, [(28, -288), (52, -288), (54, -262), (26, -262)], mix(dk(c, 0.5), c, 0.2 + 0.8 * k) if on else dk(SNOW, 0.2), 4)
        poly(ctx, [(28, -262), (52, -262), (46, -254), (34, -254)])
        fillp(ctx, dk(SLATE, 0.1))
        poly(ctx, [(34, -312), (46, -312), (40, -322)])
        fillp(ctx, dk(SLATE, 0.1))


@item("street_lamp_modern", "light", (260, 350), "ground", {"color": "#fef3c7", "state": "on"},
      ("lampu_jalan", "modern", "kota", "malam"), "Lampu jalan modern berlengan lurus dengan kepala LED datar dan kerucut cahaya.")
def draw_street_lamp_modern(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, PAPER)
    on = on_state(state)
    with placed(ctx, x, y, scale):
        shadow(ctx, 34)
        shape(ctx, [(-14, 0), (14, 0), (9, -22), (-9, -22)], dk(STEEL, 0.15), 3)
        pole(ctx, 0, -18, -300, 8, STEEL)
        stroke_line(ctx, [(0, -300), (14, -318), (70, -320)], STEEL, 7)
        shape(ctx, [(46, -326), (100, -326), (104, -312), (42, -312)], dk(STEEL, 0.2), 6)
        k = flicker(t, 1.0) if on else 0.0
        if on:
            poly(ctx, [(50, -312), (96, -312), (130, -8), (16, -8)])
            ctx.set_source(lingrad(0, -312, 0, -8, [(0, c, 0.28 * k), (1, c, 0.0)]))
            ctx.fill()
            glow(ctx, 73, -308, 60, c, 0.4 * k)
        shape(ctx, [(52, -314), (94, -314), (92, -310), (54, -310)], mix(MIST, c, k), 2)


@item("power_pole_with_wires", "utility", (340, 370), "ground", {"color": "#b27044"},
      ("tiang_listrik", "kabel", "kampung", "kota"), "Tiang listrik dengan palang, isolator, dan kabel tipis yang melengkung ke kiri-kanan.")
def draw_power_pole(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, rgb("#8d5a3b"))
    with placed(ctx, x, y, scale):
        shadow(ctx, 34)
        pole(ctx, 0, 0, -330, 15, c, 0.2)
        for yy in (-130, -200):
            shape(ctx, [(-18, yy + 4), (18, yy + 4), (18, yy + 10), (-18, yy + 10)], dk(c, 0.2), 2)
        shape(ctx, [(-70, -310), (70, -310), (70, -298), (-70, -298)], dk(c, 0.1), 3)
        shape(ctx, [(-50, -276), (50, -276), (50, -266), (-50, -266)], dk(c, 0.2), 3)
        wires = [(-62, -314), (-30, -314), (30, -314), (62, -314), (-42, -280), (42, -280)]
        for i, (wx, wy) in enumerate(wires):
            ball(ctx, wx, wy + 2, 3.6, 5, rgb("#d9a27a") if i < 4 else rgb("#d1fae5"), hi=0.2, lo=0.15)
            for sgn, reach in ((-1, 130), (1, 130)):
                sg = 10 + 2 * math.sin(t * 0.9 + i + sgn)
                pts = [(wx + sgn * reach * u, wy + math.sin(math.pi * u) * sg + u * 18 * (i % 3 - 1)) for u in [k / 10 for k in range(11)]]
                stroke_line(ctx, pts, lit(SLATE, 0.45), 1.2, 0.75)
        ball(ctx, 6, -226, 5, 6, SLATE)


@item("traffic_light", "signal", (80, 290), "ground", {"state": "cycle"},
      ("lampu_lalu_lintas", "persimpangan", "kota"), "Lampu lalu lintas tiang tunggal; state red/yellow/green atau cycle untuk siklus otomatis.")
def draw_traffic_light(ctx, x, y, t=0.0, scale=1.0, color=None, state="cycle", **kw):
    st = state or "cycle"
    if st == "cycle":
        ph = (t % 9.0)
        st = "green" if ph < 4.0 else "yellow" if ph < 5.5 else "red"
    cols = {"red": CORAL, "yellow": GOLD, "green": rgb("#2ce6b8")}
    with placed(ctx, x, y, scale):
        shadow(ctx, 26)
        pole(ctx, 0, 0, -190, 8, SLATE)
        shape(ctx, [(-12, 0), (12, 0), (8, -16), (-8, -16)], dk(SLATE, 0.2), 3)
        shape(ctx, [(-24, -280), (24, -280), (24, -192), (-24, -192)], dk(rgb("#29334d"), 0.0), 9, hi=0.25, lo=0.15)
        for i, name in enumerate(("red", "yellow", "green")):
            cy = -262 + i * 29
            lit_on = name == st
            col = cols[name]
            if lit_on:
                glow(ctx, 0, cy, 44, col, 0.5)
            ball(ctx, 0, cy, 11, 11, col if lit_on else dk(col, 0.62), hi=0.3 if lit_on else 0.05, lo=0.1)
        shape(ctx, [(-20, -286), (20, -286), (22, -280), (-22, -280)], dk(SLATE, 0.2), 3)


@item("road_sign_generic", "signage", (90, 250), "ground", {"color": "#3c84ba"},
      ("rambu", "jalan", "umum"), "Rambu bundar generik bergambar panah tebal tanpa huruf, di tiang abu-abu.")
def draw_road_sign(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, BLUE)
    with placed(ctx, x, y, scale):
        shadow(ctx, 24)
        pole(ctx, 0, 0, -176, 7, SLATE)
        ctx.save()
        ctx.translate(0, -214 + sway(t, 3.0, 0.0, 0.4))
        ball(ctx, 0, 0, 40, 40, SNOW, hi=0.15, lo=0.12)
        ball(ctx, 0, 0, 33, 33, c, hi=0.2, lo=0.18)
        arrow_mark(ctx, 0, 0, 20, SNOW)
        ctx.restore()
        shape(ctx, [(-24, -90), (24, -90), (24, -78), (-24, -78)], MIST, 3)


@item("zebra_crossing_strip", "markings", (320, 80), "ground", {"color": "#e2e8f0"},
      ("zebra_cross", "jalan", "penyeberangan"), "Strip zebra cross di aspal gelap, dilihat dari samping jalan.")
def draw_zebra(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, SNOW)
    with placed(ctx, x, y, scale):
        rrect(ctx, -150, -70, 300, 70, 10)
        ctx.set_source(lingrad(0, -70, 0, 0, [(0, lit(ASPHALT, 0.12)), (1, dk(ASPHALT, 0.15))]))
        ctx.fill()
        for k in range(9):
            sx = -130 + k * 30
            poly(ctx, [(sx + 6, -58), (sx + 24, -58), (sx + 18, -14), (sx, -14)])
            ctx.set_source(lingrad(0, -58, 0, -14, [(0, lit(c, 0.05)), (1, dk(c, 0.18))]))
            ctx.fill()


@item("speed_bump_and_cones", "road", (240, 100), "ground", {"color": "#d58a1b"},
      ("polisi_tidur", "kerucut", "jalan"), "Polisi tidur bergaris kuning-gelap dengan dua kerucut lalu lintas oranye di kiri-kanan.")
def draw_speed_bump(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, OCHRE)
    with placed(ctx, x, y, scale):
        shadow(ctx, 110)
        rrect(ctx, -90, -14, 180, 14, 6)
        ctx.set_source(lingrad(0, -14, 0, 0, [(0, lit(ASPHALT, 0.12)), (1, dk(ASPHALT, 0.1))]))
        ctx.fill()
        ctx.new_path()
        ctx.move_to(-80, 0)
        ctx.curve_to(-60, -34, 60, -34, 80, 0)
        ctx.close_path()
        ctx.save()
        ctx.clip_preserve()
        ctx.set_source(lingrad(0, -30, 0, 0, [(0, lit(GOLD, 0.15)), (1, dk(GOLD, 0.2))]))
        ctx.fill()
        for k in range(-3, 4):
            poly(ctx, [(k * 22 - 8, -40), (k * 22 + 4, -40), (k * 22 + 14, 2), (k * 22 + 2, 2)])
            fillp(ctx, dk(ASPHALT, 0.0), 0.85)
        ctx.restore()
        for cx in (-112, 112):
            shape(ctx, [(cx - 18, 0), (cx + 18, 0), (cx + 18, -5), (cx - 18, -5)], dk(c, 0.2), 2)
            poly(ctx, [(cx - 12, -5), (cx + 12, -5), (cx + 4, -58), (cx - 4, -58)])
            ctx.set_source(lingrad(cx - 12, 0, cx + 12, 0, [(0, lit(c, 0.2)), (1, dk(c, 0.2))]))
            ctx.fill()
            poly(ctx, [(cx - 8, -26), (cx + 8, -26), (cx + 6, -36), (cx - 6, -36)])
            fillp(ctx, SNOW)


@item("motor_parking_row", "parking", (300, 120), "ground", {"color": "#3c84ba"},
      ("parkir", "motor", "pasar", "kota"), "Deretan petak parkir motor bergaris putih dengan tiang meteran parkir kecil di ujungnya.")
def draw_motor_parking(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, BLUE)
    with placed(ctx, x, y, scale):
        rrect(ctx, -140, -26, 280, 26, 8)
        ctx.set_source(lingrad(0, -26, 0, 0, [(0, lit(ASPHALT, 0.1)), (1, dk(ASPHALT, 0.12))]))
        ctx.fill()
        for k in range(6):
            sx = -130 + k * 46
            poly(ctx, [(sx, -22), (sx + 4, -22), (sx - 2, -3), (sx - 6, -3)])
            fillp(ctx, SNOW, 0.85)
        pole(ctx, 128, -20, -92, 7, STEEL)
        shape(ctx, [(114, -128), (142, -128), (142, -92), (114, -92)], c, 7)
        pane(ctx, [(120, -122), (136, -122), (136, -108), (120, -108)], 3, c=rgb("#0a5c75"))
        ball(ctx, 128, -100, 3.6, 3.6, GOLD)


@item("bollard_post_row", "road", (260, 90), "ground", {"color": "#fbbf24"},
      ("bollard", "trotoar", "jalan"), "Deretan tiang pembatas trotoar pendek bergaris warna dengan kilau tipis.")
def draw_bollards(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, GOLD)
    with placed(ctx, x, y, scale):
        shadow(ctx, 120)
        for k in range(4):
            bx = -90 + k * 60
            rrect(ctx, bx - 9, -58, 18, 58, 8)
            ctx.set_source(lingrad(bx - 9, 0, bx + 9, 0, [(0, lit(SLATE, 0.25)), (1, dk(SLATE, 0.25))]))
            ctx.fill()
            rrect(ctx, bx - 9, -40, 18, 7, 2)
            fillp(ctx, c)
            ball(ctx, bx, -58, 9, 5, lit(SLATE, 0.3))


# =========================================================================== STREET LIFE
@item("bus_stop_shelter", "shelter", (270, 240), "ground", {"color": "#22b89b"},
      ("halte", "bus", "kota"), "Halte bus beratap dengan bangku panjang dan panel info kosong bergradasi lembut.")
def draw_bus_stop(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, TEAL)
    with placed(ctx, x, y, scale):
        shadow(ctx, 120)
        pane(ctx, [(-110, -150), (-10, -150), (-10, -20), (-110, -20)], 4, c=rgb("#0a5c75"))
        shape(ctx, [(-122, -160), (122, -160), (130, -146), (-130, -146)], c, 7)
        pole(ctx, -118, 0, -150, 7, STEEL)
        pole(ctx, 118, 0, -150, 7, STEEL)
        shape(ctx, [(-100, -52), (60, -52), (60, -42), (-100, -42)], WOOD, 4)
        pole(ctx, -90, 0, -44, 6, STEEL)
        pole(ctx, 50, 0, -44, 6, STEEL)
        shape(ctx, [(76, -170), (110, -170), (110, -80), (76, -80)], dk(c, 0.2), 5)
        ctx.set_source(lingrad(76, -164, 110, -86, [(0, lit(SKY, 0.5)), (1, lit(SKY, 0.1))]))
        rrect(ctx, 80, -164, 26, 74, 3)
        ctx.fill()
        pole(ctx, 93, -80, 0, 6, STEEL)
        pole(ctx, 93, 0, -80, 6, STEEL)


@item("warung_kiosk_front", "shop", (320, 280), "ground", {"color": "#c44555"},
      ("warung", "kios", "kampung", "jajan"), "Warung kecil beratap terpal bergaris dengan toples jajanan dan renteng sachet warna-warni tanpa merek.")
def draw_warung(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, BERRY)
    with placed(ctx, x, y, scale):
        shadow(ctx, 150)
        shape(ctx, [(-140, 0), (-140, -190), (140, -190), (140, 0)], dk(WOOD, 0.0), 6)
        shape(ctx, [(-124, -150), (124, -150), (124, -20), (-124, -20)], dk(WOOD, 0.45), 4)
        shape(ctx, [(-124, -64), (124, -64), (124, -48), (-124, -48)], lit(WOOD, 0.2), 3)
        # shelves with jars
        for row, yy in enumerate((-120, -96)):
            for k in range(8):
                jx = -110 + k * 28
                col = (GOLD, CORAL, LIME, SKY, TERRA)[(k + row * 2) % 5]
                rrect(ctx, jx - 9, yy - 20, 18, 20, 4)
                ctx.set_source(lingrad(jx - 9, 0, jx + 9, 0, [(0, lit(col, 0.3), 0.95), (1, dk(col, 0.1), 0.95)]))
                ctx.fill()
                shape(ctx, [(jx - 6, yy - 25), (jx + 6, yy - 25), (jx + 6, yy - 20), (jx - 6, yy - 20)], lit(MIST, 0.1), 2)
        # hanging sachets (sway)
        for k in range(10):
            sx = -108 + k * 24
            sw = math.sin(TAU * (t / 2.4 + k * 0.13)) * 2.2
            col = (CORAL, GOLD, SKY, LIME, rgb("#a855f7"))[k % 5]
            stroke_line(ctx, [(sx, -156), (sx + sw * 0.4, -150)], lit(STEEL, 0.4), 1.0, 0.8)
            shape(ctx, [(sx - 6 + sw, -150), (sx + 6 + sw, -150), (sx + 5 + sw, -122), (sx - 5 + sw, -122)], col, 2)
            shape(ctx, [(sx - 4 + sw, -142), (sx + 4 + sw, -142), (sx + 4 + sw, -134), (sx - 4 + sw, -134)], PAPER, 1)
        # counter
        shape(ctx, [(-134, -44), (134, -44), (134, 0), (-134, 0)], dk(c, 0.1), 4)
        shape(ctx, [(-140, -50), (140, -50), (140, -40), (-140, -40)], lit(WOOD, 0.3), 4)
        # striped awning
        poly(ctx, [(-154, -176), (154, -176), (166, -142), (-166, -142)])
        ctx.set_source(lingrad(0, -176, 0, -142, [(0, lit(c, 0.2)), (1, dk(c, 0.1))]))
        ctx.fill()
        for k in range(9):
            sx = -150 + k * 34
            if k % 2 == 0:
                poly(ctx, [(sx, -176), (sx + 34, -176), (sx + 37, -142), (sx - 3, -142)])
                fillp(ctx, PAPER, 0.92)
        for k in range(9):
            sx = -166 + k * 37
            poly(ctx, [(sx, -142), (sx + 37, -142), (sx + 18.5, -130)])
            fillp(ctx, PAPER if k % 2 == 0 else lit(c, 0.05))
        shape(ctx, [(-148, -200), (148, -200), (140, -176), (-140, -176)], dk(c, 0.3), 6)


@item("pos_ronda_hut", "shelter", (270, 270), "ground", {"color": "#d1884e"},
      ("pos_ronda", "kampung", "keamanan", "malam"), "Pos ronda kampung panggung kecil beratap genteng dengan bangku bambu dan kentongan menggantung.")
def draw_pos_ronda(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, TERRA)
    with placed(ctx, x, y, scale):
        shadow(ctx, 120)
        for px in (-92, -30, 30, 92):
            pole(ctx, px, 0, -70, 9, BARK)
        shape(ctx, [(-110, -80), (110, -80), (110, -66), (-110, -66)], WOOD, 4)
        shape(ctx, [(-100, -70), (100, -70), (100, -58), (-100, -58)], dk(WOOD, 0.25), 3)
        shape(ctx, [(-96, -170), (96, -170), (96, -80), (-96, -80)], dk(rgb("#c79b7e"), 0.0), 4)
        for k in range(6):
            bx = -86 + k * 34
            shape(ctx, [(bx - 12, -164), (bx + 12, -164), (bx + 12, -88), (bx - 12, -88)], lit(rgb("#c79b7e"), 0.05), 3)
        pane(ctx, [(-70, -148), (-14, -148), (-14, -104), (-70, -104)], 4, c=rgb("#2f3c57"), refl=False)
        shape(ctx, [(20, -150), (84, -150), (84, -88), (20, -88)], dk(WOOD, 0.55), 4)
        poly(ctx, [(-124, -166), (0, -240), (124, -166)])
        ctx.set_source(lingrad(0, -240, 0, -166, [(0, lit(c, 0.25)), (1, dk(c, 0.15))]))
        ctx.fill()
        for k in range(5):
            stroke_line(ctx, [(-100 + k * 50 - 20 + 0 * k, -172), (-60 + k * 30, -226 + k * 4 - 12)], dk(c, 0.2), 1.4, 0.4)
        stroke_line(ctx, [(0, -240), (0, -255)], dk(c, 0.2), 4)
        sw = sway(t, 3.0, 0.0, 2.0)
        stroke_line(ctx, [(-80, -160), (-80 + sw * 0.2, -134)], lit(STEEL, 0.4), 1.4, 0.8)
        ctx.save()
        ctx.translate(-80 + sw * 0.2, -134)
        ctx.rotate(sw * 0.03)
        shape(ctx, [(-5, 0), (5, 0), (6, 34), (-6, 34)], dk(WOOD, 0.1), 4)
        ctx.restore()


@item("gate_kampung_arch", "gate", (330, 290), "ground", {"color": "#c44555"},
      ("gapura", "kampung", "perayaan", "17an"), "Gapura kampung berhias dengan spanduk kosong, lampu-lampu kecil, dan bendera segitiga warna-warni.")
def draw_gate_kampung(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, BERRY)
    with placed(ctx, x, y, scale):
        shadow(ctx, 140)
        for sx in (-120, 120):
            shape(ctx, [(sx - 20, 0), (sx + 20, 0), (sx + 16, -200), (sx - 16, -200)], lit(rgb("#d9a27a"), 0.05), 5)
            shape(ctx, [(sx - 26, 0), (sx + 26, 0), (sx + 26, -24), (sx - 26, -24)], dk(WOOD, 0.1), 4)
            shape(ctx, [(sx - 24, -204), (sx + 24, -204), (sx + 22, -190), (sx - 22, -190)], c, 4)
            poly(ctx, [(sx - 10, -204), (sx + 10, -204), (sx, -234)])
            fillp(ctx, GOLD)
        ctx.new_path()
        ctx.move_to(-136, -196)
        ctx.curve_to(-136, -276, 136, -276, 136, -196)
        ctx.line_to(104, -196)
        ctx.curve_to(100, -240, -100, -240, -104, -196)
        ctx.close_path()
        ctx.set_source(lingrad(0, -270, 0, -196, [(0, lit(c, 0.25)), (1, dk(c, 0.15))]))
        ctx.fill()
        # blank banner
        sw = sway(t, 3.4, 0.1, 1.2)
        shape(ctx, [(-84, -178 + sw * 0.2), (84, -178 + sw * 0.2), (84, -140 - sw * 0.2), (-84, -140 - sw * 0.2)], PAPER, 5, hi=0.05, lo=0.12)
        shape(ctx, [(-84, -178), (84, -178), (84, -172), (-84, -172)], lit(GOLD, 0.1), 2)
        # bunting
        cols = (CORAL, GOLD, SKY, LIME, rgb("#a855f7"))
        for i in range(12):
            u = (i + 0.5) / 12
            bx = -108 + u * 216
            by = -214 + math.sin(math.pi * u) * -22 * -1 * 0.0
            sg = sway(t, 1.8, i * 0.11, 2.0)
            poly(ctx, [(bx - 7, -196), (bx + 7, -196), (bx + sg * 0.5, -176 + abs(sg) * 0.3)])
            fillp(ctx, cols[i % 5])
        string_lights(ctx, (-130, -222), (130, -222), 6, 10, t, [GOLD, CORAL, SKY], 3.0, on_state(state))


@item("mailbox_post", "post", (80, 160), "ground", {"color": "#c44555"},
      ("kotak_surat", "pos", "perumahan"), "Kotak surat berdiri di tiang kayu dengan bendera kecil yang berayun pelan.")
def draw_mailbox(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, BERRY)
    with placed(ctx, x, y, scale):
        shadow(ctx, 24)
        pole(ctx, 0, 0, -96, 9, WOOD)
        shape(ctx, [(-28, -96), (28, -96), (28, -134), (-28, -134)], c, 9)
        ctx.new_path()
        ctx.arc(0, -134, 28, math.pi, TAU)
        ctx.close_path()
        ctx.set_source(lingrad(0, -162, 0, -134, [(0, lit(c, 0.25)), (1, c)]))
        ctx.fill()
        shape(ctx, [(-12, -114), (12, -114), (12, -110), (-12, -110)], dk(c, 0.4), 1)
        sw = sway(t, 2.4, 0.0, 0.08)
        ctx.save()
        ctx.translate(26, -130)
        ctx.rotate(sw - 0.1)
        shape(ctx, [(-2, 0), (2, 0), (2, -34), (-2, -34)], STEEL, 1)
        shape(ctx, [(2, -34), (18, -30), (2, -22)], GOLD, 1)
        ctx.restore()


@item("trash_bins_set", "bins", (180, 110), "ground", {"color": "#22b89b"},
      ("tempat_sampah", "pilah", "taman", "kota"), "Tiga tempat sampah pilah (hijau, biru, kuning) berjajar dengan tutup dan kilau lembut.")
def draw_trash_bins(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c0 = rgb(color, TEAL)
    with placed(ctx, x, y, scale):
        shadow(ctx, 76)
        for k, col in enumerate((c0, BLUE, GOLD)):
            bx = -56 + k * 56
            poly(ctx, [(bx - 22, -4), (bx + 22, -4), (bx + 26, -76), (bx - 26, -76)])
            ctx.set_source(lingrad(bx - 26, 0, bx + 26, 0, [(0, lit(col, 0.28)), (0.5, col), (1, dk(col, 0.28))]))
            ctx.fill()
            shape(ctx, [(bx - 30, -84), (bx + 30, -84), (bx + 28, -74), (bx - 28, -74)], dk(col, 0.1), 4)
            shape(ctx, [(bx - 12, -50), (bx + 12, -50), (bx + 12, -34), (bx - 12, -34)], lit(col, 0.45), 3, hi=0.1, lo=0.05)
            ball(ctx, bx - 14, -4, 4, 3, dk(NAVY, 0.0))
            ball(ctx, bx + 14, -4, 4, 3, dk(NAVY, 0.0))


@item("fire_hydrant", "post", (70, 100), "ground", {"color": "#c44555"},
      ("hidran", "pemadam", "kota"), "Hidran pemadam kebakaran pendek berkepala bulat dan dua nozel samping.")
def draw_hydrant(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, BERRY)
    with placed(ctx, x, y, scale):
        shadow(ctx, 28)
        shape(ctx, [(-20, 0), (20, 0), (18, -10), (-18, -10)], dk(c, 0.2), 4)
        shape(ctx, [(-16, -10), (16, -10), (14, -52), (-14, -52)], c, 6)
        shape(ctx, [(-24, -26), (24, -26), (24, -40), (-24, -40)], lit(c, 0.05), 4)
        ball(ctx, -26, -33, 6, 8, dk(c, 0.1))
        ball(ctx, 26, -33, 6, 8, dk(c, 0.1))
        shape(ctx, [(-20, -52), (20, -52), (18, -58), (-18, -58)], dk(c, 0.15), 3)
        ctx.new_path()
        ctx.arc(0, -58, 16, math.pi, TAU)
        ctx.close_path()
        ctx.set_source(lingrad(-16, -74, 16, -58, [(0, lit(c, 0.3)), (1, dk(c, 0.15))]))
        ctx.fill()
        ball(ctx, 0, -76, 4, 4, dk(c, 0.2))
        ball(ctx, 0, -33, 5, 5, lit(SLATE, 0.2))


@item("bench_park", "seat", (200, 110), "ground", {"color": "#b27044"},
      ("bangku", "taman", "istirahat"), "Bangku taman kayu bersandaran dengan kaki besi melengkung.")
def draw_bench(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, WOOD)
    with placed(ctx, x, y, scale):
        shadow(ctx, 84)
        for bx in (-70, 70):
            stroke_line(ctx, [(bx, 0), (bx, -34), (bx + 8, -34)], dk(SLATE, 0.1), 6)
            stroke_line(ctx, [(bx + 6, -38), (bx + 10, -92)], dk(SLATE, 0.1), 6)
        for k in range(3):
            shape(ctx, [(-86, -40 - k * 3 - 0), (86, -40 - k * 3), (86, -34 - k * 3), (-86, -34 - k * 3)], c, 3)
        shape(ctx, [(-86, -42), (86, -42), (86, -34), (-86, -34)], c, 4)
        for k in range(3):
            shape(ctx, [(-84, -70 - k * 12 - 8), (88, -70 - k * 12 - 8), (88, -70 - k * 12), (-84, -70 - k * 12)], lit(c, 0.1), 3)


@item("street_vendor_umbrella", "stall", (200, 230), "ground", {"color": "#fb7185"},
      ("payung", "pedagang", "kaki_lima", "pasar"), "Payung besar pedagang kaki lima dengan meja kecil, keranjang buah, dan tepi payung bergoyang.")
def draw_vendor_umbrella(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, rgb("#fb7185"))
    with placed(ctx, x, y, scale):
        shadow(ctx, 90)
        pole(ctx, 0, 0, -178, 7, BARK)
        shape(ctx, [(-72, -52), (72, -52), (72, -42), (-72, -42)], WOOD, 4)
        shape(ctx, [(-62, -42), (-52, -42), (-52, 0), (-62, 0)], dk(WOOD, 0.2), 2)
        shape(ctx, [(52, -42), (62, -42), (62, 0), (52, 0)], dk(WOOD, 0.2), 2)
        for k, col in enumerate((CORAL, GOLD, LIME, AMBER, GREEN)):
            ball(ctx, -52 + k * 24, -60 - (k % 2) * 4, 11, 11, col)
        sw = sway(t, 2.2, 0.0, 1.4)
        for k in range(5):
            x0 = -100 + k * 40
            poly(ctx, [(x0, -156), (x0 + 40, -156), (0, -214)])
            fillp(ctx, PAPER if k % 2 else c)
        ctx.new_path()
        ctx.move_to(-100, -156)
        for k in range(5):
            x0 = -100 + k * 40
            ctx.curve_to(x0 + 10, -148 + sw * (1 if k % 2 else -1) * 0.3, x0 + 30, -148, x0 + 40, -156)
        ctx.line_to(100, -158)
        ctx.line_to(-100, -158)
        ctx.close_path()
        ctx.set_source(lingrad(0, -214, 0, -146, [(0, lit(c, 0.2)), (1, dk(c, 0.1))]))
        ctx.fill()
        ball(ctx, 0, -216, 4, 4, GOLD)


@item("food_stall_tenda", "stall", (400, 300), "ground", {"color": "#fbbf24"},
      ("pasar_malam", "tenda", "kuliner", "malam"), "Tenda warung pasar malam dengan kain bergaris, meja saji, uap, dan untaian lampu berkelip.")
def draw_food_stall(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, GOLD)
    on = on_state(state)
    with placed(ctx, x, y, scale):
        shadow(ctx, 150)
        for px in (-136, 136):
            pole(ctx, px, 0, -190, 7, BARK)
        shape(ctx, [(-120, -118), (120, -118), (120, -22), (-120, -22)], dk(rgb("#2f3c57"), 0.0), 3)
        if on:
            glow(ctx, 0, -80, 130, WARM, 0.18)
        shape(ctx, [(-134, -64), (134, -64), (134, 0), (-134, 0)], dk(BERRY, 0.15), 4)
        shape(ctx, [(-140, -70), (140, -70), (140, -58), (-140, -58)], lit(WOOD, 0.2), 4)
        for k in range(6):
            bx = -100 + k * 40
            shape(ctx, [(bx - 14, -92), (bx + 14, -92), (bx + 12, -70), (bx - 12, -70)], (GOLD, CORAL, TERRA, LIME, SKY, AMBER)[k], 6)
        for k in range(3):
            steam_x = -70 + k * 70
            for j in range(4):
                ph = (t * 0.3 + j / 4 + k * 0.2) % 1.0
                ball(ctx, steam_x + math.sin(ph * 7 + k) * 5, -98 - ph * 40, 3 + ph * 5, 3 + ph * 5, rgb("#e2e8f0"), hi=0.0, lo=0.05,
                     a=math.sin(math.pi * ph) * 0.4)
        poly(ctx, [(-160, -170), (160, -170), (176, -136), (-176, -136)])
        ctx.set_source(lingrad(0, -170, 0, -136, [(0, lit(c, 0.2)), (1, dk(c, 0.1))]))
        ctx.fill()
        for k in range(8):
            sx = -160 + k * 40
            if k % 2 == 0:
                poly(ctx, [(sx, -170), (sx + 40, -170), (sx + 44, -136), (sx - 4, -136)])
                fillp(ctx, lit(BERRY, 0.0), 0.95)
        for k in range(9):
            sx = -176 + k * 44
            poly(ctx, [(sx, -136), (sx + 44, -136), (sx + 22, -122)])
            fillp(ctx, c if k % 2 else lit(BERRY, 0.0))
        poly(ctx, [(-170, -170), (0, -216), (170, -170)])
        ctx.set_source(lingrad(0, -216, 0, -166, [(0, lit(BERRY, 0.25)), (1, dk(BERRY, 0.1))]))
        ctx.fill()
        string_lights(ctx, (-160, -122), (160, -122), 10, 14, t, [GOLD, CORAL, SKY, LIME], 3.4, on)


@item("billboard_blank", "signage", (320, 340), "ground", {"color": "#7dd3fc"},
      ("baliho", "iklan", "kosong", "kota"), "Baliho kosong bergradasi lembut di atas dua tiang baja, siap diisi gambar nanti.")
def draw_billboard(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, rgb("#7dd3fc"))
    with placed(ctx, x, y, scale):
        shadow(ctx, 90)
        for px in (-70, 70):
            pole(ctx, px, 0, -150, 10, STEEL)
        shape(ctx, [(-150, -330), (150, -330), (150, -150), (-150, -150)], dk(STEEL, 0.15), 8)
        ctx.set_source(lingrad(-140, -320, 140, -160, [(0, lit(c, 0.35)), (0.5, c), (1, mix(c, rgb("#c79b7e"), 0.55))]))
        rrect(ctx, -140, -320, 280, 160, 5)
        ctx.fill()
        ctx.save()
        rrect(ctx, -140, -320, 280, 160, 5)
        ctx.clip()
        sx = (t * 20 % 60)
        poly(ctx, [(-160 + sx, -160), (-120 + sx, -160), (-60 + sx, -320), (-100 + sx, -320)])
        fillp(ctx, (1, 1, 1), 0.1)
        ctx.restore()
        shape(ctx, [(-150, -340), (150, -340), (150, -330), (-150, -330)], lit(STEEL, 0.1), 4)
        for lx in (-100, 0, 100):
            shape(ctx, [(lx - 5, -346), (lx + 5, -346), (lx + 5, -340), (lx - 5, -340)], MIST, 2)


@item("shop_rolling_door", "shop", (240, 230), "ground", {"color": "#5b697a", "progress": 0.0},
      ("ruko", "rolling_door", "toko", "kota"), "Toko ruko dengan pintu rolling bergaris; progress 0 tertutup, 1 terbuka dan terlihat isi toko.")
def draw_rolling_door(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, progress=0.0, **kw):
    c = rgb(color, SLATE)
    p = max(0.0, min(1.0, float(progress)))
    with placed(ctx, x, y, scale):
        shadow(ctx, 112)
        shape(ctx, [(-110, 0), (-110, -200), (110, -200), (110, 0)], lit(rgb("#e4c09c"), 0.0), 6)
        shape(ctx, [(-110, -214), (110, -214), (110, -184), (-110, -184)], dk(BERRY, 0.0), 5)
        shape(ctx, [(-86, -176), (86, -176), (86, -10), (-86, -10)], dk(rgb("#2f3c57"), 0.0), 3)
        if p > 0.05:
            shape(ctx, [(-80, -170), (80, -170), (80, -14), (-80, -14)], lit(rgb("#fde68a"), 0.0), 3)
            shape(ctx, [(-70, -90), (70, -90), (70, -80), (-70, -80)], WOOD, 2)
            for k in range(5):
                shape(ctx, [(-62 + k * 28, -110), (-42 + k * 28, -110), (-42 + k * 28, -90), (-62 + k * 28, -90)],
                      (CORAL, SKY, LIME, GOLD, TERRA)[k], 3)
        ctx.save()
        rrect(ctx, -86, -176, 172, 166, 3)
        ctx.clip()
        top = -176 - 166 * 0 - 0
        bottom = -10 - 160 * p
        n = 12
        h = (bottom - top) / n if bottom > top else 0
        if h > 0:
            for k in range(n):
                yy = top + k * h
                rrect(ctx, -86, yy, 172, h + 0.6, 1)
                ctx.set_source(lingrad(0, yy, 0, yy + h, [(0, lit(c, 0.22)), (1, dk(c, 0.22))]))
                ctx.fill()
        ctx.restore()
        shape(ctx, [(-86, -184), (86, -184), (86, -174), (-86, -174)], dk(c, 0.2), 3)
        ball(ctx, 0, -14 - 160 * p, 5, 3, lit(c, 0.3))


@item("atm_booth_generic", "booth", (140, 250), "ground", {"color": "#3c84ba", "state": "on"},
      ("atm", "kios", "kota", "keuangan"), "Bilik ATM generik dengan layar menyala lembut, tanpa logo atau tulisan.")
def draw_atm_booth(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, BLUE)
    on = on_state(state)
    with placed(ctx, x, y, scale):
        shadow(ctx, 52)
        shape(ctx, [(-50, 0), (-50, -210), (50, -210), (50, 0)], c, 9)
        shape(ctx, [(-56, -216), (56, -216), (50, -200), (-50, -200)], dk(c, 0.2), 5)
        pane(ctx, [(-38, -190), (38, -190), (38, -102), (-38, -102)], 5, c=rgb("#0a5c75"))
        k = (0.8 + 0.2 * math.sin(t * 2.0)) if on else 0.2
        shape(ctx, [(-28, -170), (28, -170), (28, -128), (-28, -128)], mix(dk(SKY, 0.5), SKY, k), 4, hi=0.15, lo=0.1)
        if on:
            glow(ctx, 0, -150, 50, SKY, 0.22 * k)
        shape(ctx, [(-34, -92), (34, -92), (34, -56), (-34, -56)], dk(c, 0.3), 4)
        for r_ in range(3):
            for c_ in range(3):
                ball(ctx, -16 + c_ * 16, -84 + r_ * 11, 3.2, 3.2, lit(MIST, 0.1))
        shape(ctx, [(-22, -44), (22, -44), (22, -34), (-22, -34)], NAVY, 3)


@item("water_tower_tank", "utility", (160, 330), "ground", {"color": "#3c84ba"},
      ("tandon", "air", "kampung", "menara_air"), "Tandon air di atas menara besi dengan tangga, tutup, dan kilau silinder.")
def draw_water_tower(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, **kw):
    c = rgb(color, BLUE)
    with placed(ctx, x, y, scale):
        shadow(ctx, 74)
        for sx in (-52, 52):
            stroke_line(ctx, [(sx, 0), (sx * 0.8, -150)], dk(STEEL, 0.1), 7)
        stroke_line(ctx, [(-52, -30), (52, -86)], dk(STEEL, 0.25), 3, 0.7)
        stroke_line(ctx, [(52, -30), (-52, -86)], dk(STEEL, 0.25), 3, 0.7)
        stroke_line(ctx, [(-44, -90), (44, -90)], dk(STEEL, 0.1), 5)
        for k in range(9):
            yy = -10 - k * 14
            stroke_line(ctx, [(62, yy), (74, yy)], lit(STEEL, 0.25), 2.4)
        stroke_line(ctx, [(62, 0), (62, -130)], STEEL, 3)
        stroke_line(ctx, [(74, 0), (74, -130)], STEEL, 3)
        rrect(ctx, -66, -300, 132, 150, 22)
        ctx.set_source(lingrad(-66, 0, 66, 0, [(0, lit(c, 0.35)), (0.45, c), (1, dk(c, 0.3))]))
        ctx.fill()
        shape(ctx, [(-66, -246), (66, -246), (66, -236), (-66, -236)], dk(c, 0.15), 2)
        ctx.new_path()
        ctx.arc(0, -300, 30, math.pi, TAU)
        ctx.close_path()
        ctx.set_source(lingrad(0, -332, 0, -300, [(0, lit(c, 0.3)), (1, dk(c, 0.1))]))
        ctx.fill()
        shape(ctx, [(-46, -280), (-38, -280), (-38, -170), (-46, -170)], lit(c, 0.55), 3, hi=0.0, lo=0.0)


@item("clothesline_with_laundry", "home", (300, 220), "ground", {"color": "#fb7185"},
      ("jemuran", "rumah", "kos", "kampung"), "Tali jemuran di antara dua tiang dengan baju-baju warna lembut yang berayun mengikuti angin.")
def draw_clothesline(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c0 = rgb(color, rgb("#fb7185"))
    w = float(wind)
    with placed(ctx, x, y, scale):
        shadow(ctx, 130)
        for px in (-130, 130):
            pole(ctx, px, 0, -170, 8, BARK)
        pts = [(-130 + u * 260, -166 + math.sin(math.pi * u) * 12) for u in [k / 12 for k in range(13)]]
        stroke_line(ctx, pts, lit(STEEL, 0.4), 1.4, 0.85)
        cloth = [(c0, "shirt"), (SKY, "towel"), (GOLD, "shirt"), (LIME, "sock"), (PAPER, "towel"), (CORAL, "shirt")]
        for i, (col, kind) in enumerate(cloth):
            u = (i + 0.7) / 6.6
            cx = -130 + u * 260
            cy = -166 + math.sin(math.pi * u) * 12
            swing = math.sin(TAU * (t / 2.2 + i * 0.17)) * 0.1 * w
            ctx.save()
            ctx.translate(cx, cy)
            ctx.rotate(swing)
            if kind == "shirt":
                poly(ctx, [(-18, 0), (18, 0), (34, 14), (26, 24), (18, 16), (18, 62), (-18, 62), (-18, 16), (-26, 24), (-34, 14)])
            elif kind == "towel":
                poly(ctx, [(-16, 0), (16, 0), (16, 74), (-16, 74)])
            else:
                poly(ctx, [(-8, 0), (8, 0), (8, 28), (16, 38), (6, 46), (-8, 40)])
            ctx.set_source(lingrad(-24, 0, 24, 0, [(0, lit(col, 0.25)), (1, dk(col, 0.18))]))
            ctx.fill()
            shape(ctx, [(-7, -4), (-3, -4), (-3, 4), (-7, 4)], lit(WOOD, 0.2), 1)
            shape(ctx, [(4, -4), (8, -4), (8, 4), (4, 4)], lit(WOOD, 0.2), 1)
            ctx.restore()


@item("flag_pole", "post", (230, 350), "ground", {"color": "#c44555"},
      ("tiang_bendera", "perayaan", "sekolah", "kantor"), "Tiang bendera dengan kain warna-warni generik yang berkibar mulus dan bola emas di puncak.")
def draw_flag_pole(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, wind=1.0, **kw):
    c = rgb(color, BERRY)
    w = float(wind)
    with placed(ctx, x, y, scale):
        shadow(ctx, 36)
        shape(ctx, [(-16, 0), (16, 0), (10, -14), (-10, -14)], dk(STEEL, 0.1), 4)
        pole(ctx, 0, -10, -308, 6, STEEL)
        ball(ctx, 0, -312, 6, 6, GOLD)
        top, h, ln = -296, 70, 108
        n = 18
        upper = []
        lower = []
        for i in range(n + 1):
            u = i / n
            wave = math.sin(TAU * (u * 1.3 - t / 1.2)) * 9 * u * w
            upper.append((3 + u * ln, top + wave + u * 3))
            lower.append((3 + u * ln, top + h + wave + u * 3))
        ctx.move_to(*upper[0])
        for p in upper[1:]:
            ctx.line_to(*p)
        for p in reversed(lower):
            ctx.line_to(*p)
        ctx.close_path()
        ctx.set_source(lingrad(0, top, 0, top + h, [(0, lit(c, 0.2)), (1, dk(c, 0.12))]))
        ctx.fill()
        ctx.move_to(*[(3, top)][0])
        mid = []
        for i in range(n + 1):
            u = i / n
            wave = math.sin(TAU * (u * 1.3 - t / 1.2)) * 9 * u * w
            mid.append((3 + u * ln, top + h * 0.5 + wave + u * 3))
        ctx.new_path()
        for i, p in enumerate(mid):
            (ctx.move_to if i == 0 else ctx.line_to)(p[0], p[1] - 14)
        for p in reversed(mid):
            ctx.line_to(p[0], p[1] + 14)
        ctx.close_path()
        fillp(ctx, PAPER, 0.95)


# =========================================================================== PUBLIC API
VARIANTS = {
    "street.street_lamp_classic": [{"state": "off"}],
    "street.street_lamp_modern": [{"state": "off"}],
    "street.traffic_light": [{"state": "red"}, {"state": "yellow"}, {"state": "green"}],
    "street.shop_rolling_door": [{"progress": 1.0}, {"progress": 0.5}],
    "street.food_stall_tenda": [{"state": "off"}],
    "street.atm_booth_generic": [{"state": "off"}],
}


def list_items():
    return [{"name": n, "kind": v["kind"], "params": dict(v["params"]), "tags": list(v["tags"]), "desc": v["desc"],
             "anchor": v["anchor"], "size": list(v["size"])} for n, v in sorted(LIBRARY.items())]


def draw(name, ctx, x, y, **kw):
    """Draw a street item by full ("street.fire_hydrant") or short name."""
    key = name if name in LIBRARY else "street." + name
    return LIBRARY[key]["fn"](ctx, x, y, **kw)


def run_selftest():
    return run_library_selftest(LIBRARY, VARIANTS)
