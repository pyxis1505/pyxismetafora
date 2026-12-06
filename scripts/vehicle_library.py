#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
vehicle_library — everyday vehicles (Indonesian + universal), lineless Kurzgesagt-style, namespace "vehicle.".

Every item: fn(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, **kw).
Anchor "ground": (x, y) is the contact point under the middle of the footprint; vehicle faces +x
(facing=-1 mirrors it). Wheels turn from `travel` (pixels rolled, so tyres never slide); when `travel`
is None it is t * 110. `state` "off" switches headlights off. `exhaust` (0/1) toggles the puff.
Rideable vehicles list LIBRARY[name]["seat"] = (dx, dy): seat point relative to the anchor at scale 1,
facing +1 (multiply dx by facing and both by scale).
Sky/water items use their own anchors ("centre" / "water").
"""
import math

import style_dna as sd
from prop_library import (TAU, ball, dk, ell, fillp, glow, lingrad, lit, mix, placed, poly, rgb, rrect,
                          run_library_selftest, setc, stroke_line, steam, vfill)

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
GLASS = rgb("#0a5c75")


# --------------------------------------------------------------------------- registration
def item(name, kind, size, anchor="ground", params=None, tags=(), desc="", biome=None, layer="prop", seat=None):
    """Register LIBRARY["vehicle.<name>"] + style_dna component; wrapper centres the box on (x, y)."""
    full = "vehicle." + name
    params = dict(params or {})

    def deco(fn):
        LIBRARY[full] = {"fn": fn, "kind": kind, "params": dict(params, t=0.0, scale=1.0), "tags": list(tags),
                         "desc": desc, "anchor": anchor, "size": tuple(size)}
        if seat is not None:
            LIBRARY[full]["seat"] = tuple(seat)
        dy = size[1] * 0.5 if anchor in ("ground", "water") else 0.0

        def centred(ctx, x, y, **kw):
            fn(ctx, x, y + dy * kw.get("scale", 1.0), **kw)

        sd.register_component(full, layer=layer, box=(int(size[0] + 60), int(size[1] + 60)), tags=tuple(tags),
                              sample_kwargs=dict(params, t=0.7), biome=biome)(centred)
        return fn
    return deco


# --------------------------------------------------------------------------- shared drawing helpers
def rpoly(ctx, pts, r=8.0):
    """Closed polygon path with rounded corners (quadratic corners)."""
    n = len(pts)
    ctx.new_path()
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        d0 = math.hypot(p0[0] - p1[0], p0[1] - p1[1]) or 1.0
        d2 = math.hypot(p2[0] - p1[0], p2[1] - p1[1]) or 1.0
        k0, k2 = min(r, d0 * 0.45) / d0, min(r, d2 * 0.45) / d2
        a = (p1[0] + (p0[0] - p1[0]) * k0, p1[1] + (p0[1] - p1[1]) * k0)
        b = (p1[0] + (p2[0] - p1[0]) * k2, p1[1] + (p2[1] - p1[1]) * k2)
        if i == 0:
            ctx.move_to(*a)
        else:
            ctx.line_to(*a)
        ctx.curve_to(a[0] + (p1[0] - a[0]) * 0.66, a[1] + (p1[1] - a[1]) * 0.66,
                     b[0] + (p1[0] - b[0]) * 0.66, b[1] + (p1[1] - b[1]) * 0.66, b[0], b[1])
    ctx.close_path()


def shape(ctx, pts, c, r=8.0, y0=None, y1=None, hi=0.2, lo=0.28):
    """Rounded vertical-gradient body panel."""
    ys = [p[1] for p in pts]
    rpoly(ctx, pts, r)
    vfill(ctx, c, min(ys) if y0 is None else y0, max(ys) if y1 is None else y1, hi, lo)


def pane(ctx, pts, r=5.0, c=GLASS, refl=True):
    """Window: glass gradient with a soft diagonal reflection."""
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    rpoly(ctx, pts, r)
    ctx.set_source(lingrad(0, min(ys), 0, max(ys), [(0, lit(c, 0.55)), (1, c)]))
    ctx.fill_preserve()
    if refl:
        ctx.save()
        ctx.clip()
        w = max(xs) - min(xs)
        poly(ctx, [(min(xs) + w * 0.18, max(ys) + 2), (min(xs) + w * 0.34, max(ys) + 2),
                   (min(xs) + w * 0.56, min(ys) - 2), (min(xs) + w * 0.4, min(ys) - 2)])
        fillp(ctx, (1, 1, 1), 0.2)
        ctx.restore()
    ctx.new_path()


def wheel(ctx, cx, cy, r, ang, tyre=rgb("#29334d"), rim=SLATE, spokes=5):
    if r < 16:
        rim = mix(rim, tyre, 0.6)
    ball(ctx, cx, cy, r, r, tyre, hi=0.14, lo=0.08)
    ball(ctx, cx, cy, r * 0.6, r * 0.6, rim, hi=0.1, lo=0.2)
    for k in range(spokes):
        a = ang + k * TAU / spokes
        stroke_line(ctx, [(cx, cy), (cx + math.cos(a) * r * 0.56, cy + math.sin(a) * r * 0.56)], dk(rim, 0.3), max(1.0, r * 0.07), 0.6)
    ball(ctx, cx, cy, r * 0.22, r * 0.22, lit(rim, 0.12))


def spoke_wheel(ctx, cx, cy, r, ang, rim=MIST, tyre=NAVY, n=10):
    """Thin-spoked bicycle wheel: tyre ring + light spokes."""
    ctx.set_line_width(max(2.0, r * 0.13))
    setc(ctx, tyre)
    ctx.arc(cx, cy, r - r * 0.07, 0, TAU)
    ctx.stroke()
    ctx.set_line_width(max(1.0, r * 0.05))
    setc(ctx, lit(rim, 0.15), 0.9)
    ctx.arc(cx, cy, r * 0.86, 0, TAU)
    ctx.stroke()
    for k in range(n):
        a = ang + k * TAU / n
        stroke_line(ctx, [(cx, cy), (cx + math.cos(a) * r * 0.86, cy + math.sin(a) * r * 0.86)], lit(rim, 0.25), 0.9, 0.6)
    ball(ctx, cx, cy, r * 0.12, r * 0.12, STEEL)


def lamp(ctx, x, y, r, on, beam=0.0):
    """Headlamp bulb; `beam` > 0 adds a soft forward light cone (px length)."""
    if on:
        if beam > 0:
            ctx.set_source(lingrad(x, 0, x + beam, 0, [(0, (1.0, 0.95, 0.7), 0.4), (1, (1.0, 0.95, 0.7), 0.0)]))
            poly(ctx, [(x, y - r * 0.6), (x + beam, y - r * 2.6), (x + beam, y + r * 3.2), (x, y + r * 0.6)])
            ctx.fill()
        glow(ctx, x, y, r * 3.0, (1.0, 0.92, 0.6), 0.45)
    ball(ctx, x, y, r, r, rgb("#fef9c3") if on else MIST, hi=0.2, lo=0.15)


def tail(ctx, x, y, w, h, on=True):
    rrect(ctx, x, y, w, h, min(w, h) * 0.4)
    fillp(ctx, lit(BERRY, 0.1) if on else dk(BERRY, 0.3))


def puff(ctx, x, y, t, n=7, a=0.38, size=1.0):
    """Exhaust puffs drifting back (-x) and rising; seamless loop. Few, chunky, flat puffs fused in one group
    (many tiny gradient balls read as a bead trail)."""
    ctx.push_group()
    for k in range(4):
        ph = (t * 0.9 + k / 4) % 1.0
        px = x - ph * 50 * size
        py = y - ph * 18 * size - math.sin(ph * 6 + k) * 2
        al = math.sin(math.pi * ph) ** 0.8
        ctx.arc(px, py, (4.5 + ph * 9) * size, 0, TAU)
        setc(ctx, rgb("#cdd0d5"), al)
        ctx.fill()
        ctx.arc(px - 1.5 * size, py - 2 * size, (2.5 + ph * 5) * size, 0, TAU)
        setc(ctx, rgb("#e5e7eb"), al)
        ctx.fill()
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(a)


def prelude(t, travel, speed=110.0):
    return t * speed if travel is None else travel


def bob(t, amp=0.9, period=0.55):
    return math.sin(TAU * t / period) * amp


def on_state(state):
    return state not in ("off", "dark", False)


def shadow(ctx, rx, a=0.3):
    """Flat contact shadow: height capped so long vehicles stay grounded without a huge ellipse."""
    ctx.save()
    ctx.translate(0, 1.5)
    ctx.scale(1.0, min(0.17, 8.0 / rx))
    ctx.arc(0, 0, rx, 0, TAU)
    ctx.set_source_rgba(0.03, 0.02, 0.07, a)
    ctx.fill()
    ctx.restore()


# =========================================================================== TWO WHEELERS
def motorbike(ctx, kind, c, t, travel, state, exhaust, rider_gear=False):
    # Bodies are a few large, connected panels (rear cowl -> floor/frame -> leg shield, fenders hugging the tyres) so
    # the bike reads solid at small sizes; thin floating parts made earlier versions look like wireframes.
    # Seat tops stay at the registered anchors (matic -74, bebek -68) so rider placement is unchanged.
    on = on_state(state)
    r = 22 if kind == "matic" else 23
    xr, xf = (-54, 54) if kind == "matic" else (-56, 56)
    ang = travel / r
    shadow(ctx, 90)
    wheel(ctx, xr, -r, r, ang)
    wheel(ctx, xf, -r, r, ang)
    ctx.save()
    ctx.translate(0, bob(t))
    stroke_line(ctx, [(xf - 9, -r - 58), (xf, -r)], dk(STEEL, 0.1), 7)  # front fork
    stroke_line(ctx, [(xf - 9, -r - 58), (xf, -r)], lit(STEEL, 0.25), 2.2, 0.8)
    if kind == "matic":
        shape(ctx, [(-58, -30), (-18, -32), (-12, -18), (-50, -16)], dk(STEEL, 0.15), 5)  # engine + swingarm
        shape(ctx, [(-88, -42), (-84, -70), (-22, -72), (-6, -48), (-6, -32), (-30, -34), (-40, -46), (-70, -48)], c, 12)
        shape(ctx, [(-12, -36), (34, -36), (38, -24), (-8, -24)], dk(c, 0.22), 5)  # floorboard
        shape(ctx, [(22, -26), (30, -86), (46, -92), (58, -74), (52, -34), (38, -24)], c, 12)  # leg shield
        shape(ctx, [(40, -46), (64, -50), (74, -38), (48, -36)], c, 7)  # front fender
        shape(ctx, [(-76, -82), (-14, -82), (-10, -72), (-80, -70)], rgb("#52332a"), 7)  # seat (top ~ -74 after round)
        tail(ctx, -92, -60, 7, 12, on)
        stroke_line(ctx, [(42, -92), (38, -108)], STEEL, 5)
        stroke_line(ctx, [(28, -109), (50, -110)], dk(STEEL, 0.2), 6)
        ball(ctx, 54, -86, 9, 8, lit(c, 0.2))
        lamp(ctx, 61, -86, 5, on, 60)
        stroke_line(ctx, [(34, -110), (30, -128)], lit(STEEL, 0.2), 1.6, 0.8)
        seat = (-34, -74)
    else:
        stroke_line(ctx, [(xr, -r), (-10, -r - 6)], dk(STEEL, 0.1), 6)  # swingarm
        shape(ctx, [(-12, -46), (22, -46), (26, -22), (-10, -20)], STEEL, 6)  # engine block
        for k in range(3):
            stroke_line(ctx, [(-6 + k * 9, -42), (-6 + k * 9, -26)], dk(STEEL, 0.3), 1.6, 0.8)
        stroke_line(ctx, [(-6, -20), (-74, -18), (-84, -22)], lit(STEEL, 0.1), 6)  # exhaust pipe
        shape(ctx, [(-90, -48), (-76, -60), (-48, -58), (-60, -46)], dk(c, 0.15), 6)  # rear fender
        shape(ctx, [(-82, -50), (-78, -68), (-8, -68), (-2, -50), (-28, -44), (-62, -46)], c, 10)  # side cover
        shape(ctx, [(-14, -64), (16, -84), (40, -98), (50, -86), (30, -62), (6, -40), (-8, -44)], c, 10)  # underbone cover
        shape(ctx, [(42, -46), (66, -50), (76, -38), (48, -36)], c, 7)  # front fender
        shape(ctx, [(-76, -76), (-6, -76), (-2, -66), (-80, -64)], rgb("#52332a"), 7)  # seat (top ~ -68)
        tail(ctx, -90, -58, 7, 10, on)
        stroke_line(ctx, [(42, -96), (38, -110)], STEEL, 5)
        stroke_line(ctx, [(30, -111), (52, -112)], dk(STEEL, 0.2), 6)
        ball(ctx, 54, -96, 9, 8.5, lit(c, 0.2))
        lamp(ctx, 61, -96, 5, on, 60)
        seat = (-34, -68)
    if rider_gear:
        ball(ctx, 34, -124, 11, 10, GOLD)
        ctx.arc(42, -123, 7, -1.2, 1.2)
        setc(ctx, GLASS, 0.9)
        ctx.fill()
        stroke_line(ctx, [(34, -114), (36, -110)], MIST, 1.6, 0.8)
        shape(ctx, [(-92, -74), (-82, -74), (-82, -52), (-92, -52)], dk(c, 0.2), 3)
        stroke_line(ctx, [(-80, -82), (-60, -82), (-56, -72)], MIST, 3)
    ctx.restore()
    if exhaust:
        puff(ctx, -88 if kind != "matic" else -60, -18 if kind != "matic" else -22, t)
    return seat


@item("motor_scooter", "two_wheeler", (300, 160), "ground", {"color": "#d1884e", "travel": None, "exhaust": 1},
      ("motor", "matic", "city", "kampung", "ride"), "Motor matic sehari-hari: roda berputar sesuai jarak, lampu bisa mati, knalpot berasap.",
      seat=(-34, -74))
def draw_motor_scooter(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, exhaust=1, **kw):
    with placed(ctx, x, y, scale, facing):
        motorbike(ctx, "matic", rgb(color, TERRA), t, prelude(t, travel), state, exhaust)


@item("motor_bebek", "two_wheeler", (300, 160), "ground", {"color": "#c44555", "travel": None, "exhaust": 1},
      ("motor", "bebek", "kampung", "ride"), "Motor bebek klasik dengan tangki dan jok panjang; cocok untuk boncengan.",
      seat=(-34, -68))
def draw_motor_bebek(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, exhaust=1, **kw):
    with placed(ctx, x, y, scale, facing):
        motorbike(ctx, "bebek", rgb(color, BERRY), t, prelude(t, travel), state, exhaust)


@item("ojek_helmet_hook", "two_wheeler", (300, 180), "ground", {"color": "#318570", "travel": None, "exhaust": 1},
      ("motor", "ojek", "kampung", "city", "ride"), "Motor ojek dengan helm cadangan tergantung di stang dan besi pegangan boncengan.",
      seat=(-34, -68))
def draw_ojek_helmet_hook(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, exhaust=1, **kw):
    with placed(ctx, x, y, scale, facing):
        motorbike(ctx, "bebek", rgb(color, FOREST), t, prelude(t, travel), state, exhaust, rider_gear=True)


@item("bicycle_city_basket", "two_wheeler", (180, 140), "ground", {"color": "#fb7185", "travel": None},
      ("sepeda", "city", "pasar", "ride"), "Sepeda kota step-through dengan keranjang depan dan boncengan belakang.",
      seat=(-14, -82))
def draw_bicycle_city_basket(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, **kw):
    c = rgb(color, rgb("#fb7185"))
    trv = prelude(t, travel, 70.0)
    r = 30
    ang = trv / r
    with placed(ctx, x, y, scale, facing):
        shadow(ctx, 74, 0.26)
        spoke_wheel(ctx, -50, -r, r, ang)
        spoke_wheel(ctx, 50, -r, r, ang)
        ctx.save()
        ctx.translate(0, bob(t, 0.5, 0.9))
        stroke_line(ctx, [(-50, -r), (-26, -r - 10), (-6, -r - 18), (34, -r - 30)], c, 4.5)
        stroke_line(ctx, [(-26, -r - 10), (-18, -86)], dk(c, 0.1), 4)
        stroke_line(ctx, [(-6, -r - 18), (34, -r - 30)], lit(c, 0.2), 4)
        stroke_line(ctx, [(34, -r - 30), (50, -r)], STEEL, 4)
        stroke_line(ctx, [(34, -r - 30), (30, -86)], STEEL, 3.5)
        stroke_line(ctx, [(24, -88), (40, -90)], dk(STEEL, 0.2), 4)
        shape(ctx, [(-28, -86), (-4, -86), (-6, -80), (-26, -80)], rgb("#52332a"), 4)
        # basket with weave + fruits
        shape(ctx, [(46, -100), (78, -100), (74, -72), (52, -72)], rgb("#d9a27a"), 4)
        for k in range(3):
            stroke_line(ctx, [(50 + k * 9, -98), (53 + k * 7, -74)], lit(WOOD, 0.3), 1.0, 0.6)
        ball(ctx, 56, -104, 6, 6, rgb("#fb7185"))
        ball(ctx, 66, -106, 6, 6, rgb("#ffb703"))
        ball(ctx, 74, -103, 5, 5, rgb("#a3e635"))
        shape(ctx, [(-72, -74), (-40, -74), (-42, -70), (-70, -70)], STEEL, 2)
        lamp(ctx, 44, -92, 3.6, on_state(state))
        ctx.restore()


@item("skateboard", "two_wheeler", (120, 60), "ground", {"color": "#22b89b", "travel": None},
      ("skate", "taman", "remaja"), "Papan skate dengan empat roda kecil yang berputar sesuai jarak.", seat=None)
def draw_skateboard(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, **kw):
    c = rgb(color, TEAL)
    ang = prelude(t, travel, 90.0) / 7.0
    with placed(ctx, x, y, scale, facing):
        shadow(ctx, 52, 0.26)
        for wx in (-30, 30):
            stroke_line(ctx, [(wx - 4, -13), (wx + 4, -13)], STEEL, 3)
            wheel(ctx, wx - 4, -7, 7, ang, tyre=SNOW, rim=OCHRE, spokes=3)
            wheel(ctx, wx + 4, -7, 7, ang, tyre=SNOW, rim=OCHRE, spokes=3)
        ctx.save()
        ctx.translate(0, bob(t, 0.4, 0.7))
        shape(ctx, [(-56, -22), (-48, -16), (48, -16), (56, -26), (50, -19), (-50, -22)], c, 6)
        shape(ctx, [(-52, -24), (-44, -14), (44, -14), (54, -28)], c, 6, hi=0.3)
        ctx.restore()


@item("kick_scooter", "two_wheeler", (130, 150), "ground", {"color": "#fb7185", "travel": None},
      ("skuter", "anak", "taman", "ride"), "Skuter dorong anak-anak dengan stang tinggi dan dua roda kecil.", seat=None)
def draw_kick_scooter(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, **kw):
    c = rgb(color, rgb("#fb7185"))
    ang = prelude(t, travel, 80.0) / 11.0
    with placed(ctx, x, y, scale, facing):
        shadow(ctx, 54, 0.26)
        wheel(ctx, -48, -11, 11, ang, rim=STEEL, spokes=3)
        wheel(ctx, 48, -11, 11, ang, rim=STEEL, spokes=3)
        ctx.save()
        ctx.translate(0, bob(t, 0.5, 0.8))
        shape(ctx, [(-58, -26), (-14, -26), (-12, -18), (-58, -18)], c, 3)
        stroke_line(ctx, [(-14, -22), (40, -22), (46, -12)], dk(c, 0.1), 4)
        stroke_line(ctx, [(42, -20), (36, -112)], STEEL, 4.5)
        stroke_line(ctx, [(28, -114), (46, -116)], lit(c, 0.1), 6)
        ball(ctx, -52, -28, 8, 3, lit(c, 0.25))
        ctx.restore()


@item("wheelchair", "two_wheeler", (130, 150), "ground", {"color": "#3c84ba", "travel": None},
      ("kursi_roda", "inklusif", "rumah_sakit", "ride"), "Kursi roda kosong dengan roda besar dan pegangan dorong, digambar dengan hormat.",
      seat=(-6, -62))
def draw_wheelchair(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, **kw):
    c = rgb(color, BLUE)
    ang = prelude(t, travel, 60.0) / 40.0
    with placed(ctx, x, y, scale, facing):
        shadow(ctx, 56, 0.26)
        wheel(ctx, 30, -9, 9, ang, rim=STEEL, spokes=3)
        shape(ctx, [(-30, -50), (30, -50), (32, -38), (-28, -34)], dk(c, 0.1), 5)
        shape(ctx, [(-26, -60), (22, -60), (24, -50), (-26, -50)], c, 5)
        shape(ctx, [(-30, -118), (-18, -118), (-14, -60), (-28, -60)], c, 5)
        stroke_line(ctx, [(-30, -116), (-46, -118)], STEEL, 4)
        stroke_line(ctx, [(26, -52), (40, -34), (36, -14)], STEEL, 3.5)
        shape(ctx, [(28, -16), (46, -16), (46, -10), (28, -10)], dk(c, 0.2), 3)
        wheel(ctx, -16, -34, 34, ang, tyre=SLATE, rim=SNOW, spokes=8)
        ctx.set_line_width(2.4)
        setc(ctx, lit(STEEL, 0.4))
        ctx.arc(-16, -34, 27, 0, TAU)
        ctx.stroke()


# =========================================================================== THREE WHEELERS
@item("becak", "three_wheeler", (230, 190), "ground", {"color": "#d58a1b", "travel": None},
      ("becak", "kampung", "kota_tua", "ride"), "Becak dengan kabin penumpang di depan, atap kanopi, dan pengayuh di belakang.",
      seat=(-62, -86))
def draw_becak(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, **kw):
    c = rgb(color, OCHRE)
    trv = prelude(t, travel, 70.0)
    ang = trv / 28
    with placed(ctx, x, y, scale, facing):
        shadow(ctx, 100, 0.28)
        spoke_wheel(ctx, -66, -28, 28, ang)
        spoke_wheel(ctx, 52, -28, 28, ang)
        ctx.save()
        ctx.translate(0, bob(t, 0.5, 0.9))
        stroke_line(ctx, [(-66, -28), (-48, -52), (-16, -70), (52, -28)], dk(STEEL, 0.1), 4.5)
        shape(ctx, [(-52, -92), (-36, -92), (-38, -86), (-52, -86)], rgb("#52332a"), 3)
        stroke_line(ctx, [(-54, -118), (-60, -100)], STEEL, 3.5)
        stroke_line(ctx, [(-66, -120), (-48, -120)], dk(STEEL, 0.2), 4)
        # passenger cabin
        shape(ctx, [(-4, -30), (96, -30), (100, -78), (6, -78)], c, 8)
        shape(ctx, [(8, -76), (96, -76), (98, -56), (10, -56)], lit(c, 0.18), 6, hi=0.25)
        ball(ctx, 30, -44, 7, 7, lit(c, 0.3))
        shape(ctx, [(8, -76), (92, -76), (96, -62), (12, -60)], PAPER, 6, hi=0.1, lo=0.15)
        # canopy
        poly(ctx, [(-6, -76), (14, -122), (100, -122), (108, -74)])
        ctx.set_source(lingrad(0, -122, 0, -74, [(0, lit(BERRY, 0.25)), (1, dk(BERRY, 0.2))]))
        ctx.fill()
        shape(ctx, [(-6, -82), (108, -82), (108, -72), (-4, -72)], dk(BERRY, 0.25), 3)
        ctx.restore()


@item("bajaj_three_wheeler", "three_wheeler", (280, 190), "ground", {"color": "#d58a1b", "travel": None, "exhaust": 1},
      ("bajaj", "tuktuk", "kota", "ride"), "Kendaraan roda tiga bergaya bajaj dengan kabin tertutup dan roda tunggal di depan.",
      seat=(-20, -66))
def draw_bajaj(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, exhaust=1, **kw):
    c = rgb(color, OCHRE)
    ang = prelude(t, travel) / 22
    on = on_state(state)
    with placed(ctx, x, y, scale, facing):
        shadow(ctx, 82)
        wheel(ctx, -40, -22, 22, ang)
        wheel(ctx, 62, -18, 18, ang * 22 / 18)
        ctx.save()
        ctx.translate(0, bob(t))
        shape(ctx, [(-72, -32), (-70, -122), (10, -128), (30, -96), (36, -30)], c, 12)
        shape(ctx, [(30, -96), (70, -84), (78, -50), (72, -34), (34, -30)], lit(c, 0.05), 10)
        pane(ctx, [(-60, -112), (-6, -116), (6, -90), (-60, -88)], 6)
        pane(ctx, [(14, -90), (50, -82), (66, -66), (30, -66)], 5)
        shape(ctx, [(-66, -80), (22, -80), (22, -72), (-66, -72)], lit(c, 0.2), 3)
        shape(ctx, [(-72, -130), (14, -134), (34, -104), (-72, -118)], dk(c, 0.18), 8)
        lamp(ctx, 76, -52, 5, on, 60)
        tail(ctx, -76, -60, 6, 10, on)
        ctx.restore()
        if exhaust:
            puff(ctx, -78, -14, t)


# =========================================================================== ROAD VEHICLES
def road_vehicle(ctx, t, travel, state, exhaust, spec):
    """Generic side-view van/car/bus built from a spec dict (length, height, cabins, wheels)."""
    c = spec["c"]
    on = on_state(state)
    L, H, r = spec["L"], spec["H"], spec["r"]
    x0, x1 = -L / 2, L / 2
    ang = travel / r
    shadow(ctx, L * 0.52)
    ctx.save()
    ctx.translate(0, bob(t, 0.8 if L < 300 else 0.5))
    shape(ctx, spec["body"], c, spec.get("rad", 14))
    if "cab" in spec:
        shape(ctx, spec["cab"], lit(c, 0.03), spec.get("rad", 14))
    for wp in spec.get("wins", []):
        pane(ctx, wp, 5)
    for sp in spec.get("stripes", []):
        shape(ctx, sp[0], sp[1], 3, hi=0.15, lo=0.2)
    for wx in spec["wheels"]:
        ctx.new_path()
        ctx.arc(wx, -r, r + 4, math.pi, TAU)
        ctx.close_path()
        setc(ctx, dk(c, 0.45))
        ctx.fill()
        wheel(ctx, wx, -r, r, ang, spokes=6, rim=spec.get("rim", SLATE))
    lamp(ctx, x1 - 3, spec["lampy"], 5.5, on, 60)
    tail(ctx, x0 - 1, spec["lampy"] - 2, 5, 11, on)
    for extra in spec.get("extras", []):
        extra(ctx, t)
    ctx.restore()
    if exhaust:
        puff(ctx, x0 - 4, -14, t, size=1.2)


def spec_angkot(c):
    w = [(-78, -26), (80, -26)]
    return {"c": c, "L": 250, "H": 120, "r": 25, "wheels": [w[0][0], w[1][0]], "lampy": -50,
            "body": [(-125, -24), (-125, -80), (-105, -118), (40, -118), (70, -84), (122, -66), (125, -30), (118, -24)],
            "wins": [[(-100, -108), (-60, -108), (-60, -78), (-116, -78)], [(-52, -108), (-6, -108), (-6, -78), (-52, -78)],
                     [(2, -108), (36, -108), (58, -80), (2, -78)]],
            "stripes": [([(-124, -60), (122, -56), (122, -48), (-124, -52)], lit(AMBER, 0.1))]}


@item("angkot_minibus", "road", (370, 160), "ground", {"color": "#3c84ba", "travel": None, "exhaust": 1},
      ("angkot", "minibus", "kota", "kampung"), "Angkot minibus umum dengan jendela deret dan garis hias tanpa tulisan.")
def draw_angkot(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, exhaust=1, **kw):
    with placed(ctx, x, y, scale, facing):
        road_vehicle(ctx, t, prelude(t, travel), state, exhaust, spec_angkot(rgb(color, BLUE)))


@item("city_bus", "road", (560, 210), "ground", {"color": "#22b89b", "travel": None, "exhaust": 1},
      ("bus", "kota", "transport"), "Bus kota panjang dengan jendela lebar, pintu, dan lampu depan.")
def draw_city_bus(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, exhaust=1, **kw):
    c = rgb(color, TEAL)
    sp = {"c": c, "L": 400, "H": 180, "r": 27, "wheels": [-120, 112], "lampy": -52, "rad": 14,
          "body": [(-200, -26), (-200, -170), (190, -172), (200, -120), (200, -28)],
          "wins": [[(-186, -156), (-136, -156), (-136, -96), (-186, -96)], [(-126, -156), (-72, -156), (-72, -96), (-126, -96)],
                   [(-62, -156), (-8, -156), (-8, -96), (-62, -96)], [(2, -156), (40, -156), (40, -96), (2, -96)],
                   [(96, -156), (180, -156), (192, -112), (96, -96)]],
          "stripes": [([(-198, -84), (198, -84), (198, -72), (-198, -72)], lit(AMBER, 0.05)),
                      ([(52, -158), (92, -158), (92, -34), (52, -34)], dk(c, 0.15)),
                      ([(58, -150), (86, -150), (86, -40), (58, -40)], SKY)]}
    with placed(ctx, x, y, scale, facing):
        road_vehicle(ctx, t, prelude(t, travel), state, exhaust, sp)


@item("commuter_train_car", "rail", (580, 200), "ground", {"color": "#3c84ba", "travel": None},
      ("kereta", "commuter", "stasiun"), "Gerbong kereta komuter dengan jendela deret, pintu, dan AC atap; bogie berputar.")
def draw_train_car(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, **kw):
    c = rgb(color, BLUE)
    trv = prelude(t, travel, 160.0)
    r = 15
    ang = trv / r
    with placed(ctx, x, y, scale, facing):
        shadow(ctx, 230, 0.26)
        stroke_line(ctx, [(-236, -6), (236, -6)], dk(STEEL, 0.3), 4)
        for bx in (-150, 150):
            shape(ctx, [(bx - 56, -32), (bx + 56, -32), (bx + 50, -14), (bx - 50, -14)], dk(SLATE, 0.2), 4)
            for wx in (bx - 30, bx + 30):
                wheel(ctx, wx, -r - 2, r, ang, rim=STEEL, spokes=6)
        ctx.save()
        ctx.translate(0, bob(t, 0.35, 0.8))
        shape(ctx, [(-236, -34), (-236, -166), (222, -168), (238, -130), (238, -36)], c, 16)
        shape(ctx, [(-236, -66), (238, -66), (238, -50), (-236, -50)], dk(c, 0.22), 2)
        shape(ctx, [(-236, -104), (238, -104), (238, -94), (-236, -94)], lit(AMBER, 0.05), 2)
        for k in range(5):
            wx = -200 + k * 78
            if k in (1, 3):
                shape(ctx, [(wx - 10, -156), (wx + 40, -156), (wx + 40, -40), (wx - 10, -40)], dk(c, 0.18), 5)
                pane(ctx, [(wx - 2, -148), (wx + 14, -148), (wx + 14, -96), (wx - 2, -96)], 3)
                pane(ctx, [(wx + 20, -148), (wx + 34, -148), (wx + 34, -96), (wx + 20, -96)], 3)
            else:
                pane(ctx, [(wx - 12, -150), (wx + 44, -150), (wx + 44, -108), (wx - 12, -108)], 6)
        pane(ctx, [(200, -156), (226, -156), (234, -126), (200, -118)], 5)
        for ax in (-130, 60):
            shape(ctx, [(ax, -178), (ax + 56, -178), (ax + 56, -166), (ax, -166)], SNOW, 5)
        lamp(ctx, 233, -76, 6, on_state(state), 60)
        ctx.restore()


def car_spec(c, kind):
    if kind == "hatch":
        return {"c": c, "L": 300, "H": 120, "r": 25, "wheels": [-92, 92], "lampy": -56, "rad": 16,
                "body": [(-150, -26), (-150, -66), (-120, -76), (-92, -112), (22, -114), (56, -74), (140, -62), (150, -30), (140, -26)],
                "wins": [[(-84, -102), (-30, -102), (-30, -74), (-110, -74)], [(-22, -102), (14, -102), (44, -76), (-22, -74)]],
                "stripes": [([(-148, -60), (146, -54), (146, -50), (-148, -56)], lit(c, 0.25))]}
    return {"c": c, "L": 330, "H": 120, "r": 25, "wheels": [-100, 102], "lampy": -56, "rad": 16,
            "body": [(-164, -26), (-164, -64), (-140, -74), (-96, -76), (-62, -112), (34, -112), (66, -76), (150, -62), (164, -30), (154, -26)],
            "wins": [[(-56, -102), (-6, -102), (-6, -76), (-86, -76)], [(2, -102), (28, -102), (54, -78), (2, -76)]],
            "stripes": [([(-162, -62), (160, -56), (160, -52), (-162, -58)], lit(c, 0.25))]}


@item("car_hatchback", "road", (420, 160), "ground", {"color": "#fb7185", "travel": None, "exhaust": 1},
      ("mobil", "hatchback", "kota"), "Mobil hatchback kecil serbaguna untuk keluarga atau kantor.")
def draw_car_hatchback(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, exhaust=1, **kw):
    with placed(ctx, x, y, scale, facing):
        road_vehicle(ctx, t, prelude(t, travel), state, exhaust, car_spec(rgb(color, rgb("#fb7185")), "hatch"))


@item("taxi_sedan_generic", "road", (450, 170), "ground", {"color": "#fbbf24", "travel": None, "exhaust": 1},
      ("taksi", "sedan", "kota"), "Taksi sedan generik berwarna cerah dengan lampu atap polos tanpa tulisan.")
def draw_taxi(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, exhaust=1, **kw):
    sp = car_spec(rgb(color, GOLD), "sedan")

    def roof_lamp(ctx2, tt):
        shape(ctx2, [(-30, -126), (6, -126), (6, -114), (-30, -114)], CREAM, 4)

    sp["extras"] = [roof_lamp]
    with placed(ctx, x, y, scale, facing):
        road_vehicle(ctx, t, prelude(t, travel), state, exhaust, sp)


@item("pickup_truck_vegetables", "road", (430, 180), "ground", {"color": "#318570", "travel": None, "exhaust": 1},
      ("pickup", "pasar", "sayur", "kampung"), "Mobil bak terbuka pengangkut sayur dan buah ke pasar dengan terpal tipis.")
def draw_pickup_veg(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, exhaust=1, **kw):
    c = rgb(color, FOREST)
    sp = {"c": c, "L": 320, "H": 130, "r": 26, "wheels": [-90, 96], "lampy": -52, "rad": 12,
          "body": [(-160, -24), (-160, -70), (-10, -70), (-10, -110), (60, -112), (96, -74), (158, -62), (160, -30), (150, -24)],
          "wins": [[(0, -102), (50, -102), (80, -76), (0, -74)]]}

    def cargo(ctx2, tt):
        shape(ctx2, [(-158, -70), (-14, -70), (-14, -60), (-158, -60)], dk(c, 0.2), 3)
        for k, (bx, col) in enumerate([(-146, CORAL), (-122, GOLD), (-98, LIME), (-74, AMBER), (-50, GREEN), (-30, BERRY)]):
            ball(ctx2, bx, -80 - (k % 2) * 4, 13, 13, col)
        poly(ctx2, [(-158, -88), (-110, -118), (-60, -104), (-14, -90), (-14, -72), (-158, -72)])
        ctx2.set_source(lingrad(0, -118, 0, -72, [(0, lit(OCHRE, 0.3), 0.92), (1, dk(OCHRE, 0.1), 0.92)]))
        ctx2.fill()

    sp["extras"] = [cargo]
    with placed(ctx, x, y, scale, facing):
        road_vehicle(ctx, t, prelude(t, travel), state, exhaust, sp)


@item("delivery_van", "road", (430, 200), "ground", {"color": "#fef3c7", "travel": None, "exhaust": 1},
      ("van", "kurir", "paket", "kota"), "Van boks pengantar paket polos dengan kabin pengemudi dan pintu geser.")
def draw_delivery_van(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, exhaust=1, **kw):
    c = rgb(color, PAPER)
    sp = {"c": c, "L": 320, "H": 170, "r": 26, "wheels": [-96, 102], "lampy": -52, "rad": 12,
          "body": [(-160, -26), (-160, -164), (60, -164), (60, -112), (108, -108), (150, -70), (160, -32), (150, -26)],
          "wins": [[(70, -104), (98, -100), (128, -76), (70, -74)]],
          "stripes": [([(-158, -70), (60, -70), (60, -58), (-158, -58)], lit(BLUE, 0.05)),
                      ([(-60, -150), (-30, -150), (-30, -30), (-60, -30)], dk(c, 0.1))]}
    with placed(ctx, x, y, scale, facing):
        road_vehicle(ctx, t, prelude(t, travel), state, exhaust, sp)


@item("school_bus_small", "road", (420, 180), "ground", {"color": "#ffb703", "travel": None, "exhaust": 1},
      ("bus", "sekolah", "anak"), "Bus sekolah kecil berwarna kuning dengan jendela anak-anak dan pintu depan.")
def draw_school_bus(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, exhaust=1, **kw):
    c = rgb(color, rgb("#ffb703"))
    sp = {"c": c, "L": 320, "H": 150, "r": 25, "wheels": [-88, 98], "lampy": -52, "rad": 12,
          "body": [(-160, -26), (-160, -140), (100, -142), (120, -108), (150, -102), (160, -32), (150, -26)],
          "wins": [[(-146, -126), (-106, -126), (-106, -92), (-146, -92)], [(-98, -126), (-58, -126), (-58, -92), (-98, -92)],
                   [(-50, -126), (-10, -126), (-10, -92), (-50, -92)], [(-2, -126), (38, -126), (38, -92), (-2, -92)],
                   [(100, -126), (122, -126), (142, -98), (100, -92)]],
          "stripes": [([(-158, -78), (158, -74), (158, -66), (-158, -70)], dk(c, 0.35)),
                      ([(50, -134), (90, -134), (90, -30), (50, -30)], dk(c, 0.12))]}
    with placed(ctx, x, y, scale, facing):
        road_vehicle(ctx, t, prelude(t, travel), state, exhaust, sp)


@item("ambulance_generic", "road", (430, 200), "ground", {"color": "#e2e8f0", "travel": None, "exhaust": 1},
      ("ambulans", "darurat", "kota"), "Ambulans generik putih dengan simbol plus lembut dan lampu atap berkedip pelan.")
def draw_ambulance(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, exhaust=1, **kw):
    c = rgb(color, SNOW)
    sp = {"c": c, "L": 320, "H": 160, "r": 26, "wheels": [-92, 100], "lampy": -52, "rad": 12,
          "body": [(-160, -26), (-160, -150), (60, -150), (60, -112), (108, -108), (150, -70), (160, -32), (150, -26)],
          "wins": [[(70, -104), (98, -100), (128, -76), (70, -74)]],
          "stripes": [([(-158, -70), (158, -66), (158, -30), (-158, -30)], BLUE), ([(-158, -76), (158, -72), (158, -68), (-158, -72)], CORAL)]}

    def cross_and_beacon(ctx2, tt):
        shape(ctx2, [(-74, -122), (-58, -122), (-58, -80), (-74, -80)], CORAL, 3)
        shape(ctx2, [(-86, -110), (-46, -110), (-46, -94), (-86, -94)], CORAL, 3)
        k = 0.5 + 0.5 * math.sin(TAU * tt * 0.9)
        shape(ctx2, [(-20, -164), (14, -164), (14, -150), (-20, -150)], mix(SKY, CORAL, k), 4)
        glow(ctx2, -3, -158, 28, mix(SKY, CORAL, k), 0.25)

    sp["extras"] = [cross_and_beacon]
    with placed(ctx, x, y, scale, facing):
        road_vehicle(ctx, t, prelude(t, travel), state, exhaust, sp)


@item("garbage_truck", "road", (440, 200), "ground", {"color": "#22b89b", "travel": None, "exhaust": 1},
      ("truk_sampah", "kebersihan", "kota"), "Truk sampah dengan bak pemadat dan kabin pengemudi untuk petugas kebersihan.")
def draw_garbage_truck(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, exhaust=1, **kw):
    c = rgb(color, TEAL)
    sp = {"c": c, "L": 330, "H": 160, "r": 27, "wheels": [-96, 102], "lampy": -52, "rad": 14,
          "body": [(-165, -26), (-165, -120), (-140, -158), (24, -158), (30, -108), (70, -112), (110, -112), (145, -76), (165, -34), (155, -26)],
          "wins": [[(80, -104), (106, -104), (130, -80), (80, -76)]],
          "stripes": [([(-164, -78), (28, -78), (28, -66), (-164, -66)], dk(c, 0.2)),
                      ([(-150, -148), (-130, -148), (-130, -90), (-150, -90)], dk(c, 0.1))]}
    with placed(ctx, x, y, scale, facing):
        road_vehicle(ctx, t, prelude(t, travel), state, exhaust, sp)


@item("gerobak_food_cart", "cart", (190, 200), "ground", {"color": "#b27044", "travel": None},
      ("gerobak", "pedagang", "makanan", "kampung"), "Gerobak pedagang dorong dengan atap terpal, lampu gantung, dan uap makanan.",
      seat=None)
def draw_gerobak(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, **kw):
    c = rgb(color, WOOD)
    ang = prelude(t, travel, 60.0) / 26
    with placed(ctx, x, y, scale, facing):
        shadow(ctx, 80, 0.28)
        stroke_line(ctx, [(40, -26), (62, -22), (76, -62)], dk(c, 0.1), 5)
        stroke_line(ctx, [(76, -62), (96, -64)], lit(c, 0.2), 5)
        shape(ctx, [(-62, -26), (-56, -42), (46, -42), (50, -26)], dk(c, 0.2), 4)
        ctx.save()
        ctx.translate(0, bob(t, 0.4, 0.9))
        shape(ctx, [(-70, -44), (60, -44), (66, -88), (-76, -88)], c, 7)
        shape(ctx, [(-66, -86), (62, -86), (64, -92), (-70, -92)], lit(c, 0.3), 3)
        for k in range(4):
            shape(ctx, [(-60 + k * 31, -78), (-38 + k * 31, -78), (-38 + k * 31, -52), (-60 + k * 31, -52)], dk(c, 0.15), 4)
        for k, col in enumerate([CORAL, GOLD, LIME, SKY]):
            ball(ctx, -52 + k * 24, -98, 9, 8, col)
        stroke_line(ctx, [(-76, -92), (-76, -156)], BARK, 3.5)
        stroke_line(ctx, [(66, -92), (66, -150)], BARK, 3.5)
        poly(ctx, [(-96, -150), (-70, -176), (70, -176), (92, -146)])
        ctx.set_source(lingrad(0, -176, 0, -146, [(0, lit(BERRY, 0.3)), (1, dk(BERRY, 0.2))]))
        ctx.fill()
        for k in range(6):
            sx = -86 + k * 30
            poly(ctx, [(sx, -146), (sx + 15, -146), (sx + 7, -140)])
            fillp(ctx, lit(BERRY, 0.55) if k % 2 else PAPER)
        sway = math.sin(TAU * t / 1.8) * 2.0
        stroke_line(ctx, [(0, -162), (sway, -148)], lit(STEEL, 0.4), 1.0, 0.8)
        lamp(ctx, sway, -144, 4, on_state(state))
        steam(ctx, -28, -96, t, h=36, n=6, spread=5, a=0.4)
        ctx.restore()
        wheel(ctx, -4, -26, 26, ang, tyre=BARK, rim=WOOD, spokes=8)


# =========================================================================== WATER + SKY
@item("perahu_fishing_boat", "boat", (300, 180), "water", {"color": "#d1884e", "travel": None},
      ("perahu", "nelayan", "pantai", "laut"), "Perahu nelayan bercadik yang mengayun lembut di atas air dengan bendera kecil.",
      biome="ocean", seat=(-30, -44))
def draw_perahu(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, **kw):
    c = rgb(color, TERRA)
    trv = prelude(t, travel, 30.0)
    rock = math.sin(TAU * t / 3.2) * 0.035
    with placed(ctx, x, y, scale, facing):
        ctx.save()
        ctx.translate(0, math.sin(TAU * t / 2.6) * 2.5 - 8)
        ctx.rotate(rock)
        # outrigger floats
        stroke_line(ctx, [(-70, -40), (-70, -4)], BARK, 3)
        stroke_line(ctx, [(60, -40), (60, -4)], BARK, 3)
        shape(ctx, [(-120, -4), (110, -4), (118, 6), (-126, 6)], dk(c, 0.1), 6)
        shape(ctx, [(-130, -34), (-70, -18), (80, -18), (140, -52), (130, -14), (60, 6), (-90, 6), (-124, -10)], c, 12)
        shape(ctx, [(-128, -34), (-70, -20), (80, -20), (138, -52), (136, -44), (80, -12), (-70, -12), (-126, -28)], lit(c, 0.28), 6, hi=0.2, lo=0.05)
        shape(ctx, [(-8, -90), (46, -90), (46, -22), (-8, -22)], PAPER, 5)
        shape(ctx, [(-14, -96), (52, -96), (52, -88), (-14, -88)], dk(BERRY, 0.1), 3)
        pane(ctx, [(0, -78), (36, -78), (36, -50), (0, -50)], 4)
        stroke_line(ctx, [(-70, -22), (-70, -112)], BARK, 3.5)
        wv = math.sin(TAU * t / 1.4)
        poly(ctx, [(-70, -112), (-34 + wv * 4, -106 + wv), (-70, -96)])
        fillp(ctx, lit(CORAL, 0.1))
        ctx.restore()
        # water cover + ripples
        for k in range(3):
            ph = (t * 0.4 + k / 3.0 + trv * 0.002) % 1.0
            ell(ctx, 0, 4 + ph * 3, 120 + ph * 40, 4 + ph * 3)
            fillp(ctx, lit(OCEAN, 0.5), 0.3 * math.sin(math.pi * ph))
        ctx.set_source(lingrad(0, -2, 0, 12, [(0, lit(OCEAN, 0.35), 0.0), (0.4, OCEAN, 0.85), (1, dk(OCEAN, 0.2), 0.9)]))
        rrect(ctx, -146, -2, 292, 14, 7)
        ctx.fill()


@item("ferry_small", "boat", (360, 250), "water", {"color": "#e2e8f0", "travel": None},
      ("kapal", "feri", "penyeberangan", "laut"), "Kapal feri kecil dengan dua dek, jendela deret, cerobong berasap, dan lambung biru.",
      biome="ocean")
def draw_ferry(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, travel=None, facing=1, **kw):
    c = rgb(color, SNOW)
    with placed(ctx, x, y, scale, facing):
        ctx.save()
        ctx.translate(0, math.sin(TAU * t / 3.0) * 2.2 - 8)
        ctx.rotate(math.sin(TAU * t / 3.7) * 0.012)
        shape(ctx, [(-170, -44), (170, -44), (150, 4), (-150, 4)], BLUE, 10)
        shape(ctx, [(-170, -46), (170, -46), (168, -38), (-168, -38)], lit(BLUE, 0.3), 3)
        shape(ctx, [(-140, -84), (120, -84), (140, -46), (-150, -46)], c, 9)
        shape(ctx, [(-90, -120), (90, -120), (100, -84), (-100, -84)], lit(c, 0.05), 8)
        for k in range(7):
            pane(ctx, [(-130 + k * 36, -76), (-108 + k * 36, -76), (-108 + k * 36, -58), (-130 + k * 36, -58)], 3, refl=False)
        for k in range(5):
            pane(ctx, [(-80 + k * 32, -112), (-58 + k * 32, -112), (-58 + k * 32, -94), (-80 + k * 32, -94)], 3, refl=False)
        shape(ctx, [(-24, -150), (24, -150), (24, -120), (-24, -120)], CORAL, 6)
        shape(ctx, [(-24, -142), (24, -142), (24, -136), (-24, -136)], PAPER, 2)
        for k in range(5):
            ph = (t * 0.35 + k / 5.0) % 1.0
            ball(ctx, 6 - ph * 50, -156 - ph * 56, 6 + ph * 14, 5 + ph * 12, rgb("#cdd0d5"), hi=0.0, lo=0.08, a=math.sin(math.pi * ph) * 0.45)
        ctx.restore()
        for k in range(3):
            ph = (t * 0.4 + k / 3.0) % 1.0
            ell(ctx, 0, 6, 150 + ph * 30, 4 + ph * 3)
            fillp(ctx, lit(OCEAN, 0.5), 0.28 * math.sin(math.pi * ph))
        ctx.set_source(lingrad(0, -2, 0, 14, [(0, lit(OCEAN, 0.35), 0.0), (0.4, OCEAN, 0.85), (1, dk(OCEAN, 0.2), 0.9)]))
        rrect(ctx, -190, -2, 380, 16, 8)
        ctx.fill()


@item("airplane_far", "sky", (240, 100), "centre", {"color": "#90e0ef"},
      ("pesawat", "langit", "jauh", "siluet"), "Pesawat penumpang jauh di langit dengan jejak awan tipis di belakangnya.",
      layer="midground")
def draw_airplane_far(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, facing=1, **kw):
    tailc = rgb("#fb7185")
    c = rgb(color, rgb("#90e0ef"))
    with placed(ctx, x, y, scale, facing):
        ctx.translate(0, math.sin(TAU * t / 5.0) * 1.2)
        ctx.set_source(lingrad(-120, 0, -40, 0, [(0, SNOW, 0.0), (1, SNOW, 0.5)]))
        rrect(ctx, -120, -3, 80, 6, 3)
        ctx.fill()
        shape(ctx, [(-40, -4), (-36, -18), (80, -14), (100, -2), (80, 8), (-36, 10)], c, 9)
        shape(ctx, [(-40, -4), (-60, -34), (-44, -34), (-20, -8)], tailc, 3)
        shape(ctx, [(0, -4), (20, -4), (-14, 34), (-30, 34)], dk(c, 0.08), 3)
        shape(ctx, [(0, -8), (24, -8), (-6, -36), (-20, -36)], lit(c, 0.05), 3)
        ball(ctx, 90, -4, 6, 4, SKY)
        if on_state(state):
            glow(ctx, 100, 0, 6, (1.0, 0.95, 0.7), 0.3 + 0.2 * math.sin(TAU * t * 1.2))


@item("helicopter_far", "sky", (220, 110), "centre", {"color": "#fb7185"},
      ("helikopter", "langit", "jauh"), "Helikopter jauh dengan baling-baling berputar tipis dan ekor kecil.",
      layer="midground")
def draw_helicopter_far(ctx, x, y, t=0.0, scale=1.0, color=None, state=None, facing=1, **kw):
    c = rgb(color, rgb("#fb7185"))
    with placed(ctx, x, y, scale, facing):
        ctx.translate(0, math.sin(TAU * t / 2.2) * 2.0)
        stroke_line(ctx, [(-20, 20), (-70, 20)], dk(c, 0.1), 3)
        stroke_line(ctx, [(-72, 14), (-72, 28)], lit(STEEL, 0.3), 2.5)
        shape(ctx, [(-80, 2), (-30, 0), (-30, 14), (-80, 10)], dk(c, 0.1), 4)
        shape(ctx, [(-86, -16), (-76, -16), (-72, 6), (-82, 6)], dk(c, 0.1), 2)
        ball(ctx, 0, 6, 46, 30, c)
        ctx.save()
        ctx.arc(20, 2, 26, -1.6, 1.0)
        setc(ctx, lit(GLASS, 0.45), 0.9)
        ctx.fill()
        ctx.restore()
        stroke_line(ctx, [(-34, 40), (40, 40)], STEEL, 3)
        stroke_line(ctx, [(-16, 30), (-18, 40)], STEEL, 2.5)
        stroke_line(ctx, [(20, 32), (22, 40)], STEEL, 2.5)
        stroke_line(ctx, [(0, -22), (0, -30)], STEEL, 4)
        ph = TAU * t * 6.0
        sp = 0.55 + 0.45 * math.cos(ph)
        ell(ctx, 0, -32, 90 * (0.25 + 0.75 * sp), 3)
        fillp(ctx, lit(SLATE, 0.3), 0.32)
        ell(ctx, 0, -32, 96, 4)
        fillp(ctx, lit(SLATE, 0.3), 0.14)
        ball(ctx, -84, 10, 6 * (0.3 + 0.7 * abs(math.sin(ph))), 6, SLATE, a=0.35)


# =========================================================================== PUBLIC API
VARIANTS = {
    "vehicle.motor_scooter": [{"state": "off"}, {"travel": 300.0}],
    "vehicle.city_bus": [{"state": "off"}, {"travel": 500.0}],
    "vehicle.ambulance_generic": [{"travel": 40.0}],
}


def list_items():
    return [{"name": n, "kind": v["kind"], "params": dict(v["params"]), "tags": list(v["tags"]), "desc": v["desc"],
             "anchor": v["anchor"], "size": list(v["size"]), "seat": list(v["seat"]) if "seat" in v else None}
            for n, v in sorted(LIBRARY.items())]


def draw(name, ctx, x, y, **kw):
    """Draw a vehicle by full ("vehicle.motor_scooter") or short name."""
    key = name if name in LIBRARY else "vehicle." + name
    return LIBRARY[key]["fn"](ctx, x, y, **kw)


def run_selftest():
    return run_library_selftest(LIBRARY, VARIANTS)
