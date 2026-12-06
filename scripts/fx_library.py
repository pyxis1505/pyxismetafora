#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""fx_library.py — 50+ animated, deterministic, lineless vector effects (namespace "fx.").

Signature of every effect: fn(ctx, x, y, t=0.0, progress=0.5, scale=1.0, seed=0, color=None, **kw)
  progress 0..1 = the effect's own life (spawn -> peak -> fade); t (seconds) drives secondary motion/loops.
  Draws centred on (x, y). Use spawn_fx(...) to schedule effects from absolute time (story.json friendly).
Kinds: impact, atmosphere, emote, magic, ui.  FX_PRESETS_BY_MOOD maps beat moods to recommended effects.
"""
import math
import sys
import zlib
from pathlib import Path

import cairo
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import style_dna as sd

TAU = math.tau
GOLD, MINT, CORAL, SKY, VIOLET = "#FFD166", "#2CE6B8", "#FF4D6D", "#38BDF8", "#A855F7"
MIST, SLATE, SNOW, BLUSH, AMBER = "#CBD5E1", "#94A3B8", "#E2E8F0", "#F472B6", "#FFB347"
BRAND5 = (GOLD, MINT, CORAL, SKY, VIOLET)

LIBRARY: dict = {}


def _rgb(color, default):
    c = default if color is None else color
    if isinstance(c, str):
        return sd.hex_to_rgb(c)
    c = tuple(float(v) for v in c[:3])
    return tuple(v / 255.0 for v in c) if max(c) > 1.0 else c


def _mix(a, b, k):
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))


def _tint(c, k):
    return _mix(c, (1.0, 1.0, 1.0), k)


def _shade(c, k):
    return _mix(c, (0.0, 0.0, 0.0), k)


def _clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


def _ease_out(p):
    return 1.0 - (1.0 - _clamp(p)) ** 3


def _ease_in(p):
    return _clamp(p) ** 3


def _env(p, a=0.12, f=0.4):
    """Alpha envelope: ease-out spawn over [0,a], plateau, ease-in fade over the last `f`."""
    up = _ease_out(p / a) if a > 0 else 1.0
    dn = 1.0 - _ease_in((p - (1.0 - f)) / f) if f > 0 else 1.0
    return _clamp(up * dn)


def _pop(p, span=0.25):
    q = _clamp(p / span)
    return 1.0 + 2.70158 * (q - 1.0) ** 3 + 1.70158 * (q - 1.0) ** 2


def _glow(c, x, y, rad, rgb, a):
    pat = cairo.RadialGradient(x, y, 0, x, y, rad)
    pat.add_color_stop_rgba(0, *_tint(rgb, 0.35), a)
    pat.add_color_stop_rgba(0.45, *rgb, a * 0.5)
    pat.add_color_stop_rgba(1, *rgb, 0)
    c.set_source(pat)
    c.arc(x, y, rad, 0, TAU)
    c.fill()


def _blob(c, x, y, rad, rgb, a=1.0):
    """Flat sphere: tint highlight up-left, base, darker rim down-right."""
    if rad <= 0.05:
        return
    pat = cairo.RadialGradient(x - rad * 0.3, y - rad * 0.35, rad * 0.1, x, y, rad * 1.05)
    pat.add_color_stop_rgba(0, *_tint(rgb, 0.5), a)
    pat.add_color_stop_rgba(0.6, *rgb, a)
    pat.add_color_stop_rgba(1, *_shade(rgb, 0.25), a)
    c.set_source(pat)
    c.arc(x, y, rad, 0, TAU)
    c.fill()


def _star_n(c, x, y, ro, ri, n, rot=0.0):
    for i in range(n * 2):
        rr = ro if i % 2 == 0 else ri
        a = rot + i * math.pi / n - math.pi / 2
        (c.move_to if i == 0 else c.line_to)(x + rr * math.cos(a), y + rr * math.sin(a))
    c.close_path()


def _heart(c, x, y, s):
    c.move_to(x, y + 0.85 * s)
    c.curve_to(x - 1.25 * s, y, x - 0.8 * s, y - s, x, y - 0.35 * s)
    c.curve_to(x + 0.8 * s, y - s, x + 1.25 * s, y, x, y + 0.85 * s)
    c.close_path()


def _drop(c, x, y, s):
    """Teardrop with round belly centred (x, y) and tip above."""
    c.move_to(x, y - 1.7 * s)
    c.curve_to(x + 0.3 * s, y - 0.9 * s, x + s, y - 0.55 * s, x + s, y)
    c.arc(x, y, s, 0, math.pi)
    c.curve_to(x - s, y - 0.55 * s, x - 0.3 * s, y - 0.9 * s, x, y - 1.7 * s)
    c.close_path()


def _taper(c, x0, y0, x1, y1, w0, w1):
    """Tapered quad from (x0,y0) width w0 to (x1,y1) width w1."""
    dx, dy = x1 - x0, y1 - y0
    d = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / d, dx / d
    c.move_to(x0 + nx * w0 / 2, y0 + ny * w0 / 2)
    c.line_to(x1 + nx * w1 / 2, y1 + ny * w1 / 2)
    c.line_to(x1 - nx * w1 / 2, y1 - ny * w1 / 2)
    c.line_to(x0 - nx * w0 / 2, y0 - ny * w0 / 2)
    c.close_path()


def _leaf(c, ln, wd):
    c.move_to(0, -ln / 2)
    c.curve_to(wd, -ln / 4, wd, ln / 4, 0, ln / 2)
    c.curve_to(-wd, ln / 4, -wd, -ln / 4, 0, -ln / 2)
    c.close_path()


def _lin(x0, y0, x1, y1, stops):
    pat = cairo.LinearGradient(x0, y0, x1, y1)
    for off, rgb, a in stops:
        pat.add_color_stop_rgba(off, *rgb, a)
    return pat


def fx(name, box=(320, 320), color=GOLD, kind="impact", tags=(), desc="", params=None, layer="fx"):
    """Registers an effect body body(c, g, t, p, rgb, **kw) drawn in local space (origin = effect centre)."""
    def deco(body):
        full = "fx." + name

        def draw(ctx, x, y, t=0.0, progress=0.5, scale=1.0, seed=0, color=None, **kw):
            p = _clamp(float(progress))
            g = np.random.default_rng(zlib.crc32(f"{full}:{seed}".encode()))
            ctx.save()
            ctx.translate(x, y)
            ctx.scale(scale, scale)
            body(ctx, g, float(t), p, _rgb(color, globals()["_DEFAULTS"][name]), **kw)
            ctx.restore()

        draw.__name__ = name
        draw.__doc__ = desc
        _DEFAULTS[name] = color
        LIBRARY[full] = {"fn": draw, "kind": kind, "params": dict(params or {}), "tags": list(tags) + [kind],
                         "desc": desc}
        sd.register_component(full, layer=layer, box=box, tags=tuple(tags) + (kind,),
                              sample_kwargs={"progress": 0.45, "t": 1.0})(draw)
        return draw
    return deco


_DEFAULTS: dict = {}


# ───────────────────────── IMPACT & MOTION ─────────────────────────

@fx("dust_puff", (320, 240), MIST, "impact", ("landing", "footstep", "ground"),
    "Kepulan debu di tanah saat mendarat, berlari, atau jatuh.", {"spread": 1.0})
def dust_puff(c, g, t, p, rgb, spread=1.0):
    e, a = _ease_out(p), _env(p, 0.08, 0.5)
    for i in range(9):
        side = -1 if i % 2 else 1
        d = (0.3 + 0.7 * g.random()) * 105 * spread * e
        rise = (0.2 + g.random()) * 38 * e
        rad = (14 + 16 * g.random()) * (0.5 + 0.9 * e)
        shade = 0.12 * g.random()
        _blob(c, side * d, -rise * (0.4 + 0.6 * g.random()) + 20, rad, _shade(rgb, shade), a * 0.95)
    _blob(c, 0, 8 - 14 * e, 26 * (0.6 + e), _tint(rgb, 0.2), a)


@fx("impact_burst", (360, 360), GOLD, "impact", ("hit", "punch", "comic"),
    "Ledakan bintang datar bergaya komik untuk pukulan atau tabrakan.", {"spikes": 11})
def impact_burst(c, g, t, p, rgb, spikes=11):
    e, a = _ease_out(p * 1.4), _env(p, 0.05, 0.5)
    n = int(spikes)
    jit = 0.7 + 0.5 * g.random(n)
    rot = 0.2 * g.random()
    for scale_k, col in ((1.0, _shade(rgb, 0.12)), (0.76, rgb), (0.5, _tint(rgb, 0.45)), (0.26, (1, 1, 1))):
        R = 120 * e * scale_k
        for i in range(n * 2):
            rr = R * jit[(i // 2) % n] if i % 2 == 0 else R * 0.52
            ang = rot + i * math.pi / n
            (c.move_to if i == 0 else c.line_to)(rr * math.cos(ang), rr * math.sin(ang))
        c.close_path()
        c.set_source_rgba(*col, a)
        c.fill()
    for i in range(10):
        ang = TAU * (i + g.random() * 0.6) / 10
        d0, d1 = 110 * e, 110 * e + 40 * e
        _taper(c, d0 * math.cos(ang), d0 * math.sin(ang), d1 * math.cos(ang), d1 * math.sin(ang), 8, 2)
        c.set_source_rgba(*_tint(rgb, 0.6), a)
        c.fill()


@fx("shockwave_ring", (360, 360), SKY, "impact", ("hit", "slam", "reveal"),
    "Cincin gelombang kejut melebar dengan kilau tipis.", {"squash": 1.0, "rings": 3})
def shockwave_ring(c, g, t, p, rgb, squash=1.0, rings=3):
    for k in range(int(rings)):
        q = _clamp(p * 1.35 - k * 0.14)
        if q <= 0:
            continue
        R, a = 150 * _ease_out(q), _env(q, 0.05, 0.7)
        wd = 20 * (1 - q) + 3
        c.save()
        c.scale(1.0, squash)
        pat = cairo.RadialGradient(0, 0, max(R - wd * 1.6, 0), 0, 0, R + wd * 0.3)
        pat.add_color_stop_rgba(0, *rgb, 0)
        pat.add_color_stop_rgba(0.7, *rgb, a * 0.85)
        pat.add_color_stop_rgba(0.9, *_tint(rgb, 0.7), a)
        pat.add_color_stop_rgba(1, *rgb, 0)
        c.set_source(pat)
        c.arc(0, 0, R + wd * 0.3, 0, TAU)
        c.fill()
        c.restore()


@fx("speed_lines", (460, 460), SNOW, "impact", ("speed", "dash", "focus"),
    "Garis kecepatan: radial untuk fokus/kejutan atau searah untuk lari.", {"mode": "radial", "angle": 0.0})
def speed_lines(c, g, t, p, rgb, mode="radial", angle=0.0):
    a = _env(p, 0.1, 0.35)
    if mode == "radial":
        for i in range(24):
            ang = TAU * (i + g.random() * 0.8) / 24
            r0 = 60 + 50 * g.random() + 14 * math.sin(t * 9 + i)
            r1 = r0 + 55 + 60 * g.random()
            _taper(c, r0 * math.cos(ang), r0 * math.sin(ang), r1 * math.cos(ang), r1 * math.sin(ang), 1.5, 7)
            c.set_source_rgba(*rgb, a * (0.55 + 0.45 * g.random()))
            c.fill()
        return
    c.rotate(angle)
    for i in range(14):
        yy = (g.random() - 0.5) * 300
        ln = 60 + 120 * g.random()
        ph = (t * (1.6 + g.random()) + g.random()) % 1.0
        xx = 190 - ph * 380
        _taper(c, xx, yy, xx + ln, yy, 5, 1)
        c.set_source_rgba(*rgb, a * _clamp(1 - abs(ph - 0.5) * 2.2) + 0.15 * a)
        c.fill()


@fx("motion_smear_trail", (400, 260), CORAL, "impact", ("speed", "dash", "throw"),
    "Bola bergerak dengan jejak bayangan memudar searah gerak.", {"angle": math.pi})
def motion_smear_trail(c, g, t, p, rgb, angle=math.pi):
    a = _env(p, 0.1, 0.4)
    dx, dy = math.cos(angle), math.sin(angle)
    for i in range(10, 0, -1):
        d = i * 15 * (0.4 + 0.6 * _ease_out(p))
        _blob(c, dx * d, dy * d, 30 - i * 1.7, _shade(rgb, 0.05 * i / 3), a * (1 - i / 11) * 0.85)
    for k in (-14, 0, 14):
        nx, ny = -dy, dx
        _taper(c, nx * k + dx * 35, ny * k + dy * 35, nx * k + dx * (95 + 40 * abs(k) / 14), ny * k + dy * (95 + 40 * abs(k) / 14), 4, 1)
        c.set_source_rgba(*_tint(rgb, 0.7), a * 0.8)
        c.fill()
    _blob(c, 0, 0, 32, rgb, a)


@fx("ground_crack_spread", (480, 260), SLATE, "impact", ("slam", "ground", "heavy"),
    "Retakan tanah menyebar dari titik hantaman, dengan kerikil terlempar.", {"branches": 7})
def ground_crack_spread(c, g, t, p, rgb, branches=7):
    e, a = _ease_out(p * 1.3), _env(p, 0.05, 0.35)
    for i in range(int(branches)):
        ang = math.pi * (0.08 + 0.84 * (i + g.random() * 0.5) / branches) - math.pi
        ang = -ang if i % 2 else ang
        pts, x, y = [(0.0, 0.0)], 0.0, 0.0
        steps = 7
        for k in range(steps):
            ang += (g.random() - 0.5) * 0.9
            ln = (14 + 16 * g.random()) * e * (1.2 if i % 3 == 0 else 0.9)
            x += math.cos(ang) * ln * 1.5
            y += math.sin(ang) * ln * 0.45
            pts.append((x, y))
        for dark, off, col in ((6, 1.6, _tint(rgb, 0.55)), (5, 0, _shade(rgb, 0.62))):
            for k in range(len(pts) - 1):
                w0 = dark * (1 - k / steps)
                _taper(c, pts[k][0], pts[k][1] + off, pts[k + 1][0], pts[k + 1][1] + off, w0, max(w0 - 0.7, 0.5))
                c.set_source_rgba(*col, a)
                c.fill()
    for i in range(6):
        sx = (g.random() - 0.5) * 2
        tt = _clamp(p * 1.2)
        px, py = sx * 120 * tt, -(60 + 40 * g.random()) * 4 * tt * (1 - tt) - 6
        _blob(c, px, py, 5 + 4 * g.random(), _shade(rgb, 0.1), a)


@fx("debris_chunks", (480, 420), SLATE, "impact", ("explosion", "smash", "gravity"),
    "Pecahan batu/kayu terlempar membentuk busur gravitasi sambil berputar.", {"chunks": 10})
def debris_chunks(c, g, t, p, rgb, chunks=10):
    a = _env(p, 0.04, 0.35)
    for i in range(int(chunks)):
        vx, vy = (g.random() - 0.5) * 300, -(150 + 230 * g.random())
        rot0, spin = g.random() * TAU, (g.random() - 0.5) * 12
        sz = 9 + 12 * g.random()
        tau = p * 1.1
        x, y = vx * tau, vy * tau + 520 * tau * tau
        c.save()
        c.translate(x, y + 40)
        c.rotate(rot0 + spin * p)
        pts = [(sz * (0.7 + 0.5 * g.random()) * math.cos(k * TAU / 5), sz * (0.7 + 0.5 * g.random()) * math.sin(k * TAU / 5)) for k in range(5)]
        for j, col in enumerate((_shade(rgb, 0.15), _tint(rgb, 0.25))):
            for k, (px, py) in enumerate(pts):
                if j == 1 and k > 2:
                    break
                (c.move_to if k == 0 else c.line_to)(px * (1 if j == 0 else 0.7), py * (1 if j == 0 else 0.7))
            c.close_path()
            c.set_source_rgba(*col, a)
            c.fill()
        c.restore()


@fx("splash_droplets", (360, 320), SKY, "impact", ("water", "splash", "drop"),
    "Cipratan air berbentuk mahkota dengan butiran berkilau.", {"drops": 14})
def splash_droplets(c, g, t, p, rgb, drops=14):
    a = _env(p, 0.06, 0.4)
    q = _clamp(p * 1.15)
    c.save()
    c.scale(1, 0.32)
    pat = cairo.RadialGradient(0, 0, 10, 0, 0, 120 * _ease_out(q) + 10)
    pat.add_color_stop_rgba(0, *rgb, 0)
    pat.add_color_stop_rgba(0.8, *_tint(rgb, 0.4), a * 0.8)
    pat.add_color_stop_rgba(1, *rgb, 0)
    c.set_source(pat)
    c.arc(0, 0, 130, 0, TAU)
    c.fill()
    c.restore()
    h = 150 * math.sin(math.pi * _clamp(p * 1.1) ** 0.8) * 0.9
    _taper(c, 0, 10, 0, 10 - h, 34 * (1 - q * 0.5), 12)
    c.set_source_rgba(*rgb, a)
    c.fill()
    for i in range(int(drops)):
        ang = -math.pi * (0.1 + 0.8 * g.random())
        sp = 120 + 160 * g.random()
        x, y = math.cos(ang) * sp * q, math.sin(ang) * sp * q * 1.2 + 420 * q * q * 0.5
        _drop(c, x, y, 3 + 5 * g.random())
        c.set_source_rgba(*_tint(rgb, 0.25 * g.random() + 0.1), a)
        c.fill()


@fx("water_ripple_rings", (360, 200), SKY, "impact", ("water", "calm", "ripple"),
    "Riak air konsentris di permukaan, cocok untuk tetesan atau pijakan.", {"rings": 3})
def water_ripple_rings(c, g, t, p, rgb, rings=3):
    for k in range(int(rings)):
        q = _clamp(p * 1.4 - k * 0.2)
        if q <= 0:
            continue
        R, a = 150 * _ease_out(q), _env(q, 0.08, 0.6)
        c.save()
        c.scale(1, 0.34)
        c.set_source_rgba(*_tint(rgb, 0.1), a * 0.3)
        c.arc(0, 0, R, 0, TAU)
        c.fill()
        c.set_source_rgba(*_tint(rgb, 0.65), a)
        c.set_line_width(7 * (1 - q) + 2)
        c.arc(0, 0, R, 0, TAU)
        c.stroke()
        c.restore()


@fx("bubble_stream", (240, 360), SKY, "atmosphere", ("underwater", "water", "loop"),
    "Aliran gelembung naik bergoyang untuk adegan bawah air.", {"count": 12})
def bubble_stream(c, g, t, p, rgb, count=12):
    a = _env(p, 0.15, 0.2)
    for i in range(int(count)):
        sp, ph, sz = 0.18 + 0.2 * g.random(), g.random(), 5 + 11 * g.random()
        q = (t * sp + ph) % 1.0
        x = (g.random() - 0.5) * 50 + math.sin(t * 2 + i) * 14 * q
        y = 160 - q * 330
        al = a * _clamp(q * 6) * _clamp((1 - q) * 4)
        c.set_source_rgba(*_tint(rgb, 0.35), al * 0.5)
        c.arc(x, y, sz, 0, TAU)
        c.fill()
        c.set_source_rgba(*_tint(rgb, 0.8), al)
        c.set_line_width(max(sz * 0.2, 1.2))
        c.arc(x, y, sz, 0, TAU)
        c.stroke()
        c.set_source_rgba(1, 1, 1, al)
        c.arc(x - sz * 0.35, y - sz * 0.35, max(sz * 0.22, 1.2), 0, TAU)
        c.fill()


@fx("sand_kickup", (440, 280), "#E8C27A", "impact", ("desert", "dash", "ground"),
    "Pasir terlempar ke belakang saat berlari atau mengerem.", {"dir": 1})
def sand_kickup(c, g, t, p, rgb, dir=1):
    a, q = _env(p, 0.06, 0.45), _clamp(p * 1.1)
    for i in range(26):
        ang = -math.pi * (0.1 + 0.4 * g.random())
        sp = 100 + 190 * g.random()
        x = -dir * math.cos(ang) * sp * q * -1
        y = math.sin(ang) * sp * q * 1.1 + 330 * q * q * 0.5
        _blob(c, x * 0.9, y + 20, 2.5 + 4.5 * g.random(), _shade(rgb, 0.1 * g.random()), a)
    for k in range(4):
        _blob(c, dir * (20 + k * 30) * q * 1.3, 18 - k * 5 * q, 16 + 8 * k * q, _tint(rgb, 0.15), a * 0.8)


@fx("spark_shower", (460, 420), GOLD, "impact", ("spark", "weld", "celebration"),
    "Hujan percikan api emas dengan jejak cahaya pendek.", {"sparks": 22})
def spark_shower(c, g, t, p, rgb, sparks=22):
    a = _env(p, 0.04, 0.4)
    _glow(c, 0, 0, 70 * (1 - _clamp(p * 1.5)), rgb, a * 0.9)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(int(sparks)):
        ang = -math.pi * (0.05 + 0.9 * g.random())
        sp = 140 + 200 * g.random()
        def pos(q):
            return math.cos(ang) * sp * q, math.sin(ang) * sp * q + 380 * q * q
        q = _clamp(p * 1.1)
        (x, y), (x0, y0) = pos(q), pos(max(q - 0.07, 0))
        c.set_source_rgba(*_tint(rgb, 0.7), a * _clamp(1.4 - q))
        c.set_line_width(3.2)
        c.move_to(x0, y0)
        c.line_to(x, y)
        c.stroke()
        c.set_source_rgba(1, 1, 1, a)
        c.arc(x, y, 2.2, 0, TAU)
        c.fill()


@fx("ember_rise", (260, 380), AMBER, "atmosphere", ("fire", "warm", "loop"),
    "Bara api melayang naik sambil mengecil dan berubah warna.", {"count": 16})
def ember_rise(c, g, t, p, rgb, count=16):
    a = _env(p, 0.15, 0.25)
    for i in range(int(count)):
        sp, ph = 0.14 + 0.16 * g.random(), g.random()
        q = (t * sp + ph) % 1.0
        x = (g.random() - 0.5) * 120 + math.sin(t * 1.7 + i * 2.1) * 22 * q
        y = 170 - q * 340
        col = _mix(rgb, sd.hex_to_rgb(CORAL), q)
        r = (2.5 + 4 * g.random()) * (1 - q * 0.7)
        _glow(c, x, y, r * 4.5, col, a * 0.6 * (1 - q))
        c.set_source_rgba(*_tint(col, 0.5), a * _clamp((1 - q) * 3))
        c.arc(x, y, r, 0, TAU)
        c.fill()


def _puff_cluster(c, puffs, rgb, a):
    """Flat 2-tone cloud: all puffs are filled as ONE silhouette (no per-ball gradients or alpha stacking), then a
    lighter cap offset up-left and a darker belly are clipped inside it. Use for smoke, steam clouds and dust."""
    if a <= 0.003 or not puffs:
        return

    def path(dx=0.0, dy=0.0, k=1.0):
        c.new_path()
        for x, y, r in puffs:
            c.new_sub_path()
            c.arc(x + dx * r, y + dy * r, max(0.1, r * k), 0, TAU)
    c.push_group()
    path(); c.set_source_rgb(*rgb); c.fill()
    path(); c.clip()
    path(0.10, 0.30, 0.95); c.set_source_rgb(*_shade(rgb, 0.16)); c.fill()   # belly
    path(-0.16, -0.24, 0.74); c.set_source_rgb(*_tint(rgb, 0.22)); c.fill()  # lit cap
    c.reset_clip()
    c.pop_group_to_source()
    c.paint_with_alpha(a)


@fx("smoke_plume", (260, 400), SLATE, "impact", ("smoke", "fire", "aftermath"),
    "Asap tebal yang naik, melebar, dan terseret angin.", {"wind": 0.4})
def smoke_plume(c, g, t, p, rgb, wind=0.4):
    a = _env(p, 0.1, 0.4)
    rise = _ease_out(_clamp(p * 1.3))
    top = 160 - 300 * rise
    puffs = []
    # Billow: 2-3 overlapping lobes per level that widen and drift with height, fused into one silhouette.
    for i in range(9):
        q = i / 8.0
        if _clamp(p * 1.25 - q * 0.35) <= 0:
            continue
        cx = math.sin(q * 3.6 + t * 0.9) * 10 * q + wind * 90 * q * q * (0.4 + p)
        cy = 160 - 300 * q * rise
        base = 22 + 30 * q
        for j in range(3 if q > 0.2 else 2):
            off = (j - 1) * base * (0.55 + 0.25 * g.random())
            puffs.append((cx + off, cy + (g.random() - 0.5) * base * 0.5, base * (0.72 + 0.28 * g.random())))
    c.push_group()
    _puff_cluster(c, puffs, rgb, 1.0)
    src = c.pop_group()
    fade = cairo.LinearGradient(0, 190, 0, top - 60)  # dense at the source, thinning as it disperses
    fade.add_color_stop_rgba(0.0, 0, 0, 0, a * 0.95)
    fade.add_color_stop_rgba(0.6, 0, 0, 0, a * 0.75)
    fade.add_color_stop_rgba(1.0, 0, 0, 0, a * 0.25)
    c.set_source(src)
    c.mask(fade)


@fx("steam_wisps", (240, 340), SNOW, "atmosphere", ("steam", "hot", "loop"),
    "Uap tipis meliuk naik, cocok untuk minuman panas atau mesin.", {"wisps": 3})
def steam_wisps(c, g, t, p, rgb, wisps=3):
    a = _env(p, 0.15, 0.3)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.push_group()
    for i in range(int(wisps)):
        x0, ph = (i - (wisps - 1) / 2) * 52, g.random() * TAU

        def pt(q):
            return x0 + math.sin(q * 6 + t * 1.8 + ph) * (10 + 20 * q), 150 - q * 290
        # Each wisp is ONE continuous path stroked once per layer, so there are no overlapping caps (beads).
        for w, al in ((15, 0.30), (8, 0.55), (3.5, 0.85)):
            c.new_path()
            for k in range(41):
                c.line_to(*pt(k / 40))
            c.set_source_rgba(*rgb, al)
            c.set_line_width(w)
            c.stroke()
    src = c.pop_group()
    fade = cairo.LinearGradient(0, 160, 0, -150)  # strong near the cup, gone at the top
    fade.add_color_stop_rgba(0.0, 0, 0, 0, 0.0)
    fade.add_color_stop_rgba(0.12, 0, 0, 0, a)
    fade.add_color_stop_rgba(0.55, 0, 0, 0, a * 0.6)
    fade.add_color_stop_rgba(1.0, 0, 0, 0, 0.0)
    c.set_source(src)
    c.mask(fade)


# ───────────────────────── ATMOSPHERE ─────────────────────────

def _fall_particles(c, g, t, p, rgb, n, sway, speed, shape, palette=None, h=360.0, w=360.0):
    a = _env(p, 0.15, 0.2)
    for i in range(n):
        sp, ph, sz = speed * (0.7 + 0.6 * g.random()), g.random(), 0.7 + 0.6 * g.random()
        q = (t * sp + ph) % 1.0
        x = (g.random() - 0.5) * w + math.sin(t * (0.9 + g.random()) + i * 1.7) * sway
        y = -h / 2 + q * h
        al = a * _clamp(q * 8) * _clamp((1 - q) * 8)
        col = rgb if palette is None else palette[i % len(palette)]
        c.save()
        c.translate(x, y)
        shape(c, g, t, i, sz, col, al)
        c.restore()


@fx("falling_leaves", (360, 380), GOLD, "atmosphere", ("autumn", "loop", "calm"),
    "Daun berguguran berputar lembut; warna bisa diganti lewat color.", {"count": 10})
def falling_leaves(c, g, t, p, rgb, count=10):
    pal = (rgb, _mix(rgb, sd.hex_to_rgb(CORAL), 0.0), sd.hex_to_rgb(AMBER), sd.hex_to_rgb(MINT))

    def leaf(c, g, t, i, sz, col, al):
        c.rotate(math.sin(t * 1.3 + i) * 1.1 + i)
        c.scale(sz, sz * (0.4 + 0.6 * abs(math.cos(t * 2 + i))))
        _leaf(c, 30, 12)
        c.set_source(_lin(0, -15, 0, 15, [(0, _tint(col, 0.25), al), (1, _shade(col, 0.18), al)]))
        c.fill()
        c.set_source_rgba(*_tint(col, 0.55), al)
        c.set_line_width(1.6)
        c.move_to(0, -14)
        c.line_to(0, 14)
        c.stroke()
    _fall_particles(c, g, t, p, rgb, int(count), 40, 0.12, leaf, pal)


@fx("cherry_petals", (440, 400), BLUSH, "atmosphere", ("spring", "romance", "loop"),
    "Kelopak sakura beterbangan, melambangkan musim semi atau romansa.", {"count": 14})
def cherry_petals(c, g, t, p, rgb, count=14):
    def petal(c, g, t, i, sz, col, al):
        c.rotate(t * (0.8 + 0.1 * i % 1) + i)
        c.scale(sz * (0.35 + 0.65 * abs(math.cos(t * 1.7 + i * 1.3))), sz)
        c.move_to(0, 11)
        c.curve_to(10, 6, 9, -9, 3, -12)
        c.line_to(0, -8)
        c.line_to(-3, -12)
        c.curve_to(-9, -9, -10, 6, 0, 11)
        c.close_path()
        c.set_source(_lin(0, -12, 0, 12, [(0, _tint(col, 0.5), al), (1, col, al)]))
        c.fill()
    _fall_particles(c, g, t, p, rgb, int(count), 50, 0.1, petal)


@fx("snowfall_flakes", (360, 380), SNOW, "atmosphere", ("winter", "loop", "calm"),
    "Salju turun pelan: bulatan lembut dan beberapa kristal kecil.", {"count": 28})
def snowfall_flakes(c, g, t, p, rgb, count=28):
    def flake(c, g, t, i, sz, col, al):
        if i % 6 == 0:
            c.rotate(t * 0.5 + i)
            c.set_source_rgba(*col, al)
            c.set_line_width(1.6)
            for k in range(3):
                c.move_to(-8 * sz, 0)
                c.line_to(8 * sz, 0)
                c.rotate(math.pi / 3)
            c.stroke()
        else:
            _glow(c, 0, 0, 6 * sz, col, al * 0.7)
            c.set_source_rgba(*_tint(col, 0.6), al)
            c.arc(0, 0, 2.6 * sz, 0, TAU)
            c.fill()
    _fall_particles(c, g, t, p, rgb, int(count), 22, 0.1, flake)


@fx("rain_streaks_with_splashes", (360, 380), SKY, "atmosphere", ("rain", "sad", "loop"),
    "Hujan miring dengan percikan kecil di tanah.", {"count": 30})
def rain_streaks_with_splashes(c, g, t, p, rgb, count=30):
    a = _env(p, 0.15, 0.2)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    slant = 0.28
    for i in range(int(count)):
        sp, ph = 0.9 + 0.5 * g.random(), g.random()
        q = (t * sp + ph) % 1.0
        gx, gy = (g.random() - 0.5) * 340, 120 + g.random() * 50
        top = gy - 330
        y = top + q * (gy - top)
        x = gx - (gy - y) * slant
        if q < 0.93:
            c.set_source_rgba(*_tint(rgb, 0.55), a * 0.9)
            c.set_line_width(2.4)
            c.move_to(x - slant * 20, y - 20)
            c.line_to(x, y)
            c.stroke()
        else:
            k = (q - 0.93) / 0.07
            c.set_source_rgba(*_tint(rgb, 0.6), a * (1 - k))
            c.save()
            c.translate(gx, gy)
            c.scale(1, 0.35)
            c.set_line_width(2.2)
            c.arc(0, 0, 3 + 12 * k, 0, TAU)
            c.stroke()
            c.restore()
            for s in (-1, 1):
                c.arc(gx + s * 10 * k, gy - 12 * math.sin(k * math.pi), 2, 0, TAU)
                c.fill()


@fx("fog_bank_drift", (480, 300), SNOW, "atmosphere", ("mist", "mystery", "loop"),
    "Kabut tebal melayang pelan menutupi dasar adegan.", {"layers": 6})
def fog_bank_drift(c, g, t, p, rgb, layers=6):
    a = _env(p, 0.2, 0.25)
    for i in range(int(layers)):
        ph, sp, yy = g.random(), 0.02 + 0.03 * g.random(), (g.random() - 0.4) * 130
        x = ((t * sp + ph) % 1.0 - 0.5) * 520
        rw, rh = 130 + 60 * g.random(), 38 + 24 * g.random()
        for off in (-480, 0, 480):
            c.save()
            c.translate(x + off, yy)
            c.scale(1, rh / rw)
            pat = cairo.RadialGradient(0, 0, 0, 0, 0, rw)
            pat.add_color_stop_rgba(0, *rgb, a * 0.85)
            pat.add_color_stop_rgba(0.55, *rgb, a * 0.6)
            pat.add_color_stop_rgba(1, *rgb, 0)
            c.set_source(pat)
            c.arc(0, 0, rw, 0, TAU)
            c.fill()
            c.restore()


@fx("god_rays", (380, 380), GOLD, "atmosphere", ("light", "hope", "forest"),
    "Berkas cahaya diagonal dari sudut atas, memberi kesan harapan.", {"rays": 6})
def god_rays(c, g, t, p, rgb, rays=6):
    a = _env(p, 0.2, 0.25)
    ox, oy = -150, -170
    for i in range(int(rays)):
        ang = math.radians(32 + i * 11 + math.sin(t * 0.5 + i) * 2.5)
        wd = 0.05 + 0.05 * g.random()
        ln = 520
        pat = cairo.LinearGradient(ox, oy, ox + ln * math.cos(ang), oy + ln * math.sin(ang))
        pat.add_color_stop_rgba(0, *_tint(rgb, 0.4), a * (0.7 + 0.2 * math.sin(t * 1.4 + i)))
        pat.add_color_stop_rgba(1, *rgb, 0)
        c.set_source(pat)
        c.move_to(ox, oy)
        c.line_to(ox + ln * math.cos(ang - wd), oy + ln * math.sin(ang - wd))
        c.line_to(ox + ln * math.cos(ang + wd), oy + ln * math.sin(ang + wd))
        c.close_path()
        c.fill()
    _glow(c, ox, oy, 80, rgb, a)
    c.set_source_rgba(*_tint(rgb, 0.7), a)
    c.arc(ox, oy, 14, 0, TAU)
    c.fill()


@fx("floating_dust_motes", (320, 320), SNOW, "atmosphere", ("cozy", "light", "loop"),
    "Butiran debu berkilau melayang pelan di berkas cahaya.", {"count": 28})
def floating_dust_motes(c, g, t, p, rgb, count=28):
    a = _env(p, 0.2, 0.25)
    for i in range(int(count)):
        bx, by, ph, sp = (g.random() - 0.5) * 300, (g.random() - 0.5) * 300, g.random() * TAU, 0.4 + g.random()
        x, y = bx + math.sin(t * 0.5 * sp + ph) * 14, by - ((t * 6 * sp) % 40) + math.cos(t * 0.4 + ph) * 8
        tw = 0.45 + 0.55 * math.sin(t * 1.6 * sp + ph) ** 2
        r = 1.6 + 2.2 * g.random()
        _glow(c, x, y, r * 4, rgb, a * tw * 0.5)
        c.set_source_rgba(*_tint(rgb, 0.5), a * tw)
        c.arc(x, y, r, 0, TAU)
        c.fill()


@fx("fireflies", (340, 300), MINT, "atmosphere", ("night", "magic", "loop"),
    "Kunang-kunang berpendar berkelok di malam hari.", {"count": 8})
def fireflies(c, g, t, p, rgb, count=8):
    a = _env(p, 0.2, 0.25)
    for i in range(int(count)):
        cx, cy = (g.random() - 0.5) * 240, (g.random() - 0.5) * 200
        fa, fb, ph = 0.3 + 0.4 * g.random(), 0.4 + 0.4 * g.random(), g.random() * TAU
        x, y = cx + math.sin(t * fa + ph) * 40, cy + math.sin(t * fb * 1.3 + ph * 2) * 30
        pulse = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 2.2 + ph)) ** 1.5
        _glow(c, x, y, 28, rgb, a * pulse * 0.8)
        c.set_source_rgba(*_tint(rgb, 0.75), a * (0.5 + 0.5 * pulse))
        c.arc(x, y, 3.8, 0, TAU)
        c.fill()


@fx("bokeh_orbs", (360, 320), GOLD, "atmosphere", ("dreamy", "night", "loop"),
    "Lingkaran bokeh lembut melayang untuk suasana mimpi atau kota malam.", {"count": 12})
def bokeh_orbs(c, g, t, p, rgb, count=12):
    a = _env(p, 0.2, 0.25)
    cols = (rgb, sd.hex_to_rgb(SKY), sd.hex_to_rgb(BLUSH), sd.hex_to_rgb(MINT))
    for i in range(int(count)):
        bx, by, r, ph = (g.random() - 0.5) * 320, (g.random() - 0.5) * 280, 12 + 30 * g.random(), g.random() * TAU
        x, y = bx + math.sin(t * 0.3 + ph) * 12, by + math.cos(t * 0.25 + ph) * 10
        col, al = cols[i % 4], a * (0.55 + 0.25 * math.sin(t * 0.9 + ph))
        c.set_source_rgba(*col, al * 0.7)
        c.arc(x, y, r, 0, TAU)
        c.fill()
        c.set_source_rgba(*_tint(col, 0.5), al)
        c.set_line_width(2.5)
        c.arc(x, y, r - 1.2, 0, TAU)
        c.stroke()


@fx("lens_flare_soft", (440, 320), GOLD, "atmosphere", ("light", "sun", "cinematic"),
    "Kilau lensa lembut dengan garis horizontal dan lingkaran hantu.", {"axis": 0.35})
def lens_flare_soft(c, g, t, p, rgb, axis=0.35):
    a = _env(p, 0.15, 0.35) * (0.9 + 0.1 * math.sin(t * 2))
    _glow(c, 0, 0, 120, rgb, a * 0.9)
    pat = cairo.LinearGradient(-190, 0, 190, 0)
    pat.add_color_stop_rgba(0, *rgb, 0)
    pat.add_color_stop_rgba(0.5, *_tint(rgb, 0.7), a)
    pat.add_color_stop_rgba(1, *rgb, 0)
    c.set_source(pat)
    c.move_to(-190, 0)
    c.line_to(0, -5)
    c.line_to(190, 0)
    c.line_to(0, 5)
    c.close_path()
    c.fill()
    _star_n(c, 0, 0, 62, 5, 4, math.pi / 4)
    c.set_source_rgba(*_tint(rgb, 0.8), a * 0.6)
    c.fill()
    c.set_source_rgba(1, 1, 1, a)
    c.arc(0, 0, 14, 0, TAU)
    c.fill()
    for k, (d, r, col) in enumerate(((0.8, 16, SKY), (1.3, 26, MINT), (1.9, 10, BLUSH), (-0.7, 20, GOLD))):
        gx, gy = d * 110, d * 110 * axis
        cc = sd.hex_to_rgb(col)
        c.set_source_rgba(*cc, a * 0.6)
        c.arc(gx, gy, r, 0, TAU)
        c.fill()
        c.set_source_rgba(*_tint(cc, 0.5), a * 0.9)
        c.set_line_width(2)
        c.arc(gx, gy, r - 1, 0, TAU)
        c.stroke()


@fx("aurora_ribbon", (440, 280), MINT, "atmosphere", ("night", "magic", "sky"),
    "Pita aurora hijau-biru-ungu bergelombang di langit malam.", {"bands": 2})
def aurora_ribbon(c, g, t, p, rgb, bands=2):
    a = _env(p, 0.2, 0.25)
    stops = (rgb, sd.hex_to_rgb(SKY), sd.hex_to_rgb(VIOLET))
    for b in range(int(bands)):
        ph, base = g.random() * TAU, -40 + b * 50
        for i in range(44):
            x0 = -220 + i * 10.0
            u = i / 43.0
            top = base + math.sin(u * 5 + t * 0.7 + ph) * 28 + math.sin(u * 11 - t) * 8
            hgt = 120 + 40 * math.sin(u * 3 + ph)
            col = _mix(stops[min(int(u * 2), 1)], stops[min(int(u * 2) + 1, 2)], (u * 2) % 1.0)
            c.set_source(_lin(0, top, 0, top + hgt, [(0, col, 0), (0.2, _tint(col, 0.25), a * 0.85), (1, col, 0)]))
            c.rectangle(x0, top, 11, hgt)
            c.fill()


@fx("heat_haze_shimmer", (360, 240), SNOW, "atmosphere", ("hot", "desert", "loop"),
    "Pita tipis bergoyang naik meniru riak udara panas.", {"bands": 5})
def heat_haze_shimmer(c, g, t, p, rgb, bands=5):
    a = _env(p, 0.2, 0.25)
    for i in range(int(bands)):
        ph, y0 = g.random() * TAU, 100 - ((t * 14 + i * 50) % 250)
        k = _clamp(1 - abs(y0) / 140)
        c.move_to(-170, y0)
        for s in range(0, 341, 20):
            c.line_to(-170 + s, y0 + math.sin(s * 0.04 + t * 2.2 + ph) * 7)
        for s in range(340, -1, -20):
            c.line_to(-170 + s, y0 + 12 + math.sin(s * 0.04 + t * 2.2 + ph) * 7)
        c.close_path()
        c.set_source_rgba(*rgb, a * 0.6 * k)
        c.fill()


@fx("shooting_star", (400, 300), GOLD, "magic", ("night", "wish", "sky"),
    "Bintang jatuh meluncur diagonal dengan ekor bercahaya.", {"angle": 0.5})
def shooting_star(c, g, t, p, rgb, angle=0.5):
    q, a = _ease_out(p) * 0.85 + 0.075, _env(p, 0.08, 0.35)
    dx, dy = math.cos(angle), math.sin(angle)
    hx, hy = (q - 0.5) * 380 * dx, (q - 0.5) * 380 * dy
    pat = cairo.LinearGradient(hx, hy, hx - dx * 190, hy - dy * 190)
    pat.add_color_stop_rgba(0, *_tint(rgb, 0.6), a)
    pat.add_color_stop_rgba(1, *rgb, 0)
    c.set_source(pat)
    _taper(c, hx, hy, hx - dx * 190, hy - dy * 190, 12, 1)
    c.fill()
    _glow(c, hx, hy, 34, rgb, a)
    _star_n(c, hx, hy, 15, 5, 4, t * 2)
    c.set_source_rgba(1, 1, 1, a)
    c.fill()
    for i in range(6):
        d = 30 + 150 * g.random()
        _glow(c, hx - dx * d + (g.random() - 0.5) * 16, hy - dy * d + (g.random() - 0.5) * 16, 6, rgb, a * (1 - d / 190))


# ───────────────────────── EMOTES ─────────────────────────

@fx("sweat_drop", (200, 200), SKY, "emote", ("nervous", "awkward", "head"),
    "Tetes keringat gugup di dekat kepala.", {})
def sweat_drop(c, g, t, p, rgb, **_):
    a, s = _env(p, 0.08, 0.3), _pop(p)
    fall = _ease_in(_clamp((p - 0.4) / 0.6)) * 45
    c.translate(0, fall - 10)
    c.scale(s, s)
    _drop(c, 0, 12, 22)
    c.set_source(_lin(-20, -20, 22, 34, [(0, _tint(rgb, 0.3), a), (1, _shade(rgb, 0.12), a)]))
    c.fill()
    c.set_source_rgba(1, 1, 1, a * 0.9)
    c.save()
    c.translate(-8, 12)
    c.rotate(-0.4)
    c.scale(0.45, 1)
    c.arc(0, 0, 8, 0, TAU)
    c.fill()
    c.restore()
    for sgn in (-1, 1):
        _drop(c, sgn * 36, -14 - 6 * math.sin(t * 6), 5)
        c.set_source_rgba(*_tint(rgb, 0.2), a)
        c.fill()


@fx("anger_vein_pop", (200, 200), CORAL, "emote", ("angry", "comic", "head"),
    "Urat marah berbentuk empat lengkung yang berdenyut.", {})
def anger_vein_pop(c, g, t, p, rgb, **_):
    a, s = _env(p, 0.06, 0.25), _pop(p, 0.2) * (1 + 0.07 * math.sin(t * 16))
    c.scale(s, s)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    # Manga cross-vein: four rounded corner pieces hugging the axes with a gap, so the empty "+" between them
    # is what reads as the vein. (Arcs that meet on the axes read as a red star.)
    gap, reach = 11.0, 46.0
    c.push_group()
    for k in range(4):
        c.save()
        c.rotate(k * math.pi / 2)
        for w, col in ((20, (1, 1, 1)), (14, _shade(rgb, 0.10)), (9, rgb), (3.2, _tint(rgb, 0.45))):
            c.set_source_rgb(*col)
            c.set_line_width(w)
            c.move_to(gap, reach)
            c.curve_to(gap, gap + 6, gap + 6, gap, reach, gap)
            c.stroke()
        c.restore()
    c.pop_group_to_source()
    c.paint_with_alpha(a)


@fx("heart_pop", (220, 260), CORAL, "emote", ("love", "happy", "romance"),
    "Hati besar muncul membal dengan hati kecil melayang naik.", {})
def heart_pop(c, g, t, p, rgb, **_):
    a, s = _env(p, 0.08, 0.35), _pop(p, 0.3)
    c.save()
    c.translate(0, -_ease_out(p) * 10)
    c.scale(s * (1 + 0.04 * math.sin(t * 8)), s * (1 + 0.04 * math.sin(t * 8)))
    _heart(c, 0, 0, 44)
    pat = cairo.RadialGradient(-14, -22, 4, 0, 0, 62)
    pat.add_color_stop_rgba(0, *_tint(rgb, 0.4), a)
    pat.add_color_stop_rgba(0.55, *rgb, a)
    pat.add_color_stop_rgba(1, *_shade(rgb, 0.22), a)
    c.set_source(pat)
    c.fill()
    c.set_source_rgba(1, 1, 1, a * 0.85)
    c.save()
    c.translate(-22, -20)
    c.rotate(-0.8)
    c.scale(1, 0.5)
    c.arc(0, 0, 8, 0, TAU)
    c.fill()
    c.restore()
    c.restore()
    for i in range(3):
        q = _clamp(p * 1.2 - 0.15 - i * 0.12)
        _heart(c, (i - 1) * 55 + math.sin(t * 3 + i) * 6, 50 - q * 120, 10 + 3 * i)
        c.set_source_rgba(*_tint(rgb, 0.25 * i), a * _clamp(1 - q) * _clamp(q * 5))
        c.fill()


@fx("sparkle_twinkles", (260, 260), GOLD, "emote", ("magic", "shiny", "happy"),
    "Bintang-bintang kecil berkedip bergantian untuk kesan berkilau.", {"count": 6})
def sparkle_twinkles(c, g, t, p, rgb, count=6):
    a = _env(p, 0.1, 0.25)
    for i in range(int(count)):
        x, y = (g.random() - 0.5) * 200, (g.random() - 0.5) * 200
        ph = (t * (0.8 + 0.5 * g.random()) + g.random()) % 1.0
        s = math.sin(math.pi * ph) ** 2 * (16 + 24 * g.random())
        _glow(c, x, y, s * 1.5, rgb, a * 0.4)
        _star_n(c, x, y, s, s * 0.22, 4, 0)
        c.set_source_rgba(*_tint(rgb, 0.35), a)
        c.fill()
        c.set_source_rgba(1, 1, 1, a)
        c.arc(x, y, s * 0.16, 0, TAU)
        c.fill()


@fx("idea_bulb_glow", (260, 280), GOLD, "emote", ("realization", "idea", "head"),
    "Bola lampu ide menyala dengan sinar berdenyut.", {})
def idea_bulb_glow(c, g, t, p, rgb, **_):
    a, s = _env(p, 0.08, 0.3), _pop(p, 0.3)
    glow = 0.75 + 0.25 * math.sin(t * 7)
    _glow(c, 0, -10, 120 * s, rgb, a * 0.55 * glow)
    c.save()
    c.scale(s, s)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(9):
        ang = -math.pi * (0.05 + 0.9 * i / 8)
        r0, r1 = 58, 76 + 8 * math.sin(t * 8 + i)
        c.set_source_rgba(*_tint(rgb, 0.4), a * glow)
        c.set_line_width(5)
        c.move_to(r0 * math.cos(ang), -10 + r0 * math.sin(ang))
        c.line_to(r1 * math.cos(ang), -10 + r1 * math.sin(ang))
        c.stroke()
    base = sd.hex_to_rgb(SLATE)
    c.set_source(_lin(-14, 0, 14, 0, [(0, _tint(base, 0.3), a), (1, _shade(base, 0.2), a)]))
    c.rectangle(-14, 30, 28, 22)
    c.fill()
    c.set_source_rgba(*_tint(base, 0.5), a)
    c.rectangle(-14, 38, 28, 3)
    c.fill()
    c.arc(0, 54, 8, 0, math.pi)
    c.set_source_rgba(*_shade(base, 0.2), a)
    c.fill()
    c.move_to(-16, 32)
    c.curve_to(-30, 14, -44, -4, -44, -18)
    c.arc(0, -18, 44, math.pi, 0)
    c.curve_to(44, -4, 30, 14, 16, 32)
    c.close_path()
    pat = cairo.RadialGradient(-12, -30, 4, 0, -10, 56)
    pat.add_color_stop_rgba(0, 1, 1, 1, a)
    pat.add_color_stop_rgba(0.35, *_tint(rgb, 0.45), a)
    pat.add_color_stop_rgba(1, *rgb, a)
    c.set_source(pat)
    c.fill()
    c.set_source_rgba(*_shade(rgb, 0.1), a)
    c.set_line_width(3)
    c.move_to(-9, 32)
    c.curve_to(-9, 8, 9, 8, 9, 32)
    c.stroke()
    c.restore()


@fx("question_marks_bob", (260, 220), SKY, "emote", ("confused", "curious", "head"),
    "Tanda tanya melayang naik-turun saat bingung.", {})
def question_marks_bob(c, g, t, p, rgb, **_):
    a = _env(p, 0.1, 0.3)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    for i, (x, y, s) in enumerate(((-62, 14, 0.8), (0, -22, 1.25), (64, 10, 0.9))):
        q = _pop(_clamp(p * 1.3 - i * 0.12), 0.3)
        bob = math.sin(t * 3.2 + i * 1.9) * 6
        c.save()
        c.translate(x, y + bob)
        c.rotate(math.sin(t * 2 + i) * 0.14 + (i - 1) * 0.15)
        c.scale(s * q, s * q)
        for w, col in ((10, _shade(rgb, 0.06)), (9, rgb), (3.5, _tint(rgb, 0.45))):
            c.set_source_rgba(*col, a)
            c.set_line_width(w)
            c.arc(0, -14, 15, math.pi * 1.05, math.pi * 2.45)
            c.line_to(0, 10)
            c.stroke()
        _blob(c, 0, 28, 6.5, rgb, a)
        c.restore()


@fx("exclamation_pop", (200, 220), CORAL, "emote", ("surprise", "alert", "head"),
    "Tanda seru muncul mengejut disertai garis kejut.", {})
def exclamation_pop(c, g, t, p, rgb, **_):
    a, s = _env(p, 0.05, 0.3), _pop(p, 0.2)
    c.save()
    c.translate(math.sin(t * 40) * 2 * (1 - p), 0)
    c.scale(s, s)
    c.move_to(-14, -52)
    c.curve_to(-14, -62, 14, -62, 14, -52)
    c.line_to(7, 14)
    c.curve_to(6, 20, -6, 20, -7, 14)
    c.close_path()
    c.set_source(_lin(-14, 0, 14, 0, [(0, _tint(rgb, 0.3), a), (0.5, rgb, a), (1, _shade(rgb, 0.2), a)]))
    c.fill()
    _blob(c, 0, 40, 11, rgb, a)
    c.restore()
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_source_rgba(*_tint(rgb, 0.65), a * 0.9)
    c.set_line_width(5)
    for sgn in (-1, 1):
        for k in range(3):
            ang = -math.pi / 2 + sgn * (0.7 + k * 0.28)
            r0, r1 = 52 + 8 * s, 70 + 10 * s
            c.move_to(r0 * math.cos(ang), -10 + r0 * math.sin(ang))
            c.line_to(r1 * math.cos(ang), -10 + r1 * math.sin(ang))
            c.stroke()


@fx("zzz_sleep", (240, 260), SKY, "emote", ("sleep", "tired", "head"),
    "Huruf Z membesar naik pelan untuk karakter yang tertidur.", {})
def zzz_sleep(c, g, t, p, rgb, **_):
    a = _env(p, 0.1, 0.25)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    cols = (rgb, _tint(rgb, 0.2), sd.hex_to_rgb(VIOLET))
    for i in range(3):
        q = (t * 0.45 + i / 3.0) % 1.0
        s = 10 + 20 * q
        x, y = -50 + q * 90 + math.sin(t * 2 + i) * 5, 70 - q * 140
        al = a * _clamp(q * 5) * _clamp((1 - q) * 4)
        for w, col in ((s * 0.42, _shade(cols[i], 0.15)), (s * 0.26, cols[i])):
            c.set_source_rgba(*col, al)
            c.set_line_width(w)
            c.move_to(x - s, y - s)
            c.line_to(x + s, y - s)
            c.line_to(x - s, y + s)
            c.line_to(x + s, y + s)
            c.stroke()


@fx("tear_drop_trail", (200, 260), SKY, "emote", ("sad", "cry", "head"),
    "Air mata menetes dengan jejak basah tipis di pipi.", {})
def tear_drop_trail(c, g, t, p, rgb, **_):
    a = _env(p, 0.1, 0.3)
    y = -60 + _ease_in(p) * 140
    pat = cairo.LinearGradient(0, y - 80, 0, y)
    pat.add_color_stop_rgba(0, *rgb, 0)
    pat.add_color_stop_rgba(1, *_tint(rgb, 0.5), a * 0.85)
    c.set_source(pat)
    _taper(c, 0, y - 80, 0, y, 1, 9)
    c.fill()
    _drop(c, 0, y, 13)
    c.set_source(_lin(-12, y - 20, 12, y + 14, [(0, _tint(rgb, 0.35), a), (1, _shade(rgb, 0.1), a)]))
    c.fill()
    c.set_source_rgba(1, 1, 1, a * 0.9)
    c.arc(-4, y - 2, 3, 0, TAU)
    c.fill()
    if p > 0.75:
        k = (p - 0.75) / 0.25
        c.save()
        c.translate(0, 85)
        c.scale(1, 0.35)
        c.set_source_rgba(*_tint(rgb, 0.5), a * (1 - k))
        c.set_line_width(4)
        c.arc(0, 0, 8 + 26 * k, 0, TAU)
        c.stroke()
        c.restore()


@fx("blush_glow", (260, 170), CORAL, "emote", ("shy", "love", "face"),
    "Pipi merona dengan garis diagonal kecil khas komik.", {"gap": 60})
def blush_glow(c, g, t, p, rgb, gap=60):
    a = _env(p, 0.15, 0.3) * (0.88 + 0.12 * math.sin(t * 3))
    cc = _tint(rgb, 0.15)
    for sgn in (-1, 1):
        c.save()
        c.translate(sgn * gap, 0)
        c.scale(1.5, 1)
        pat = cairo.RadialGradient(0, 0, 0, 0, 0, 36)
        pat.add_color_stop_rgba(0, *cc, a * 0.95)
        pat.add_color_stop_rgba(0.7, *rgb, a * 0.75)
        pat.add_color_stop_rgba(1, *rgb, 0)
        c.set_source(pat)
        c.arc(0, 0, 36, 0, TAU)
        c.fill()
        c.restore()
        c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_source_rgba(*_tint(rgb, 0.65), a)
        c.set_line_width(4)
        for k in (-1, 0, 1):
            c.move_to(sgn * gap + k * 14 - 5, 8)
            c.line_to(sgn * gap + k * 14 + 5, -8)
            c.stroke()


@fx("dizzy_stars_orbit", (240, 160), GOLD, "emote", ("dizzy", "hit", "head"),
    "Bintang berputar mengitari kepala setelah terpukul atau pusing.", {})
def dizzy_stars_orbit(c, g, t, p, rgb, **_):
    a = _env(p, 0.1, 0.25)
    items = []
    for i in range(5):
        ang = t * 3.6 + i * TAU / 5
        items.append((math.sin(ang), ang))
    for depth, ang in sorted(items):
        x, y = math.cos(ang) * 78, depth * 20
        s = 13 + 4 * depth
        _star_n(c, x, y, s, s * 0.45, 5, ang * 0.7)
        c.set_source(_lin(x - s, y - s, x + s, y + s, [(0, _tint(rgb, 0.45), a), (1, _shade(rgb, 0.1), a)]))
        c.fill()


@fx("thought_cloud_puffs", (260, 260), SNOW, "emote", ("thinking", "daydream", "head"),
    "Awan pikiran dengan gelembung kecil yang muncul berurutan; isi dengan ikon.", {})
def thought_cloud_puffs(c, g, t, p, rgb, **_):
    a = _env(p, 0.05, 0.25)
    for i, (x, y, r) in enumerate(((-70, 90, 7), (-52, 62, 11), (-28, 30, 16))):
        q = _pop(_clamp(p * 4 - i * 0.7), 0.5)
        _blob(c, x, y + math.sin(t * 2 + i) * 2, r * q, rgb, a)
    q = _pop(_clamp(p * 3 - 1.4), 0.5)
    c.save()
    c.translate(10, -30 + math.sin(t * 1.5) * 3)
    c.scale(q, q)
    for dx, dy, r in ((-50, 12, 32), (-18, -14, 40), (28, -10, 38), (56, 18, 30), (6, 22, 40)):
        _blob(c, dx, dy, r, rgb, a)
    c.restore()


@fx("sigh_breath_puff", (240, 180), SNOW, "emote", ("relief", "cold", "head"),
    "Hembusan napas atau helaan lega yang mengembang dan memudar.", {"dir": 1})
def sigh_breath_puff(c, g, t, p, rgb, dir=1):
    a, e = _env(p, 0.1, 0.5), _ease_out(p)
    for i in range(5):
        k = _clamp(e * 1.2 - i * 0.1)
        _blob(c, dir * (10 + i * 22) * (0.4 + k), -i * 4 * k - 12 * e + math.sin(t * 2 + i) * 3,
              8 + (10 + 4 * i) * k, _tint(rgb, 0.1 * i), a * (1 - i * 0.12))


@fx("music_notes_float", (260, 300), VIOLET, "emote", ("music", "happy", "singing"),
    "Nada musik melayang naik bergoyang, cocok untuk bersenandung.", {})
def music_notes_float(c, g, t, p, rgb, **_):
    a = _env(p, 0.1, 0.25)
    cols = (rgb, sd.hex_to_rgb(MINT), sd.hex_to_rgb(GOLD))
    for i in range(3):
        q = (t * 0.32 + i / 3.0) % 1.0
        x, y = (i - 1) * 62 + math.sin(q * TAU + i) * 18, 100 - q * 220
        al = a * _clamp(q * 5) * _clamp((1 - q) * 4)
        col = cols[i]
        c.save()
        c.translate(x, y)
        c.rotate(math.sin(t * 2 + i) * 0.15)
        c.scale(1 + 0.15 * i, 1 + 0.15 * i)
        c.set_source_rgba(*_shade(col, 0.1), al)
        c.rectangle(10, -42, 5, 44)
        c.fill()
        c.move_to(15, -42)
        c.curve_to(34, -32, 34, -14, 24, -4)
        c.curve_to(30, -18, 20, -26, 15, -28)
        c.close_path()
        c.fill()
        c.save()
        c.translate(2, 2)
        c.rotate(-0.4)
        c.scale(1.25, 0.9)
        pat = cairo.RadialGradient(-4, -4, 1, 0, 0, 14)
        pat.add_color_stop_rgba(0, *_tint(col, 0.4), al)
        pat.add_color_stop_rgba(1, *col, al)
        c.set_source(pat)
        c.arc(0, 0, 12, 0, TAU)
        c.fill()
        c.restore()
        c.restore()


# ───────────────────────── MAGIC / METAPHOR / UI ─────────────────────────

@fx("magic_swirl_trail", (340, 340), VIOLET, "magic", ("magic", "spell", "energy"),
    "Pusaran partikel spiral bercahaya yang menutup ke pusat.", {"arms": 3})
def magic_swirl_trail(c, g, t, p, rgb, arms=3):
    a = _env(p, 0.1, 0.35)
    cols = (rgb, sd.hex_to_rgb(SKY), _tint(rgb, 0.35))
    for k in range(int(arms)):
        for i in range(26):
            u = i / 25.0
            ang = t * 2.4 + k * TAU / arms + u * 5.0
            rad = (20 + 120 * u) * (0.55 + 0.45 * _ease_out(p * 1.4))
            x, y = rad * math.cos(ang), rad * math.sin(ang) * 0.9
            al = a * (1 - u) ** 0.8
            r = 2 + 6 * (1 - u)
            _glow(c, x, y, r * 3, cols[k % 3], al * 0.6)
            c.set_source_rgba(*_tint(cols[k % 3], 0.5), al)
            c.arc(x, y, r, 0, TAU)
            c.fill()
    _glow(c, 0, 0, 40, rgb, a)


@fx("energy_charge_orb", (320, 320), SKY, "magic", ("power", "charge", "tension"),
    "Bola energi membesar sambil menyedot partikel sekitar.", {})
def energy_charge_orb(c, g, t, p, rgb, **_):
    a, s = _env(p, 0.1, 0.3), 0.4 + 0.6 * _ease_out(p * 1.2)
    _glow(c, 0, 0, 140 * s * (1 + 0.06 * math.sin(t * 12)), rgb, a * 0.65)
    for i in range(16):
        ph, ang = g.random(), g.random() * TAU + t * 0.8
        q = (t * 0.7 + ph) % 1.0
        rad = 150 * (1 - q) + 30
        x, y = rad * math.cos(ang + q * 2), rad * math.sin(ang + q * 2)
        c.set_source_rgba(*_tint(rgb, 0.6), a * _clamp(q * 4) * _clamp((1 - q) * 6))
        c.arc(x, y, 3.2 * (1 - q * 0.6) + 1, 0, TAU)
        c.fill()
    _blob(c, 0, 0, 48 * s, rgb, a)
    c.set_source_rgba(1, 1, 1, a * 0.9)
    c.arc(-12 * s, -14 * s, 9 * s, 0, TAU)
    c.fill()
    c.set_source_rgba(*_tint(rgb, 0.6), a * 0.8)
    c.set_line_width(3)
    c.save()
    c.scale(1, 0.4)
    c.arc(0, 0, 66 * s, t * 4, t * 4 + 4.2)
    c.stroke()
    c.restore()


@fx("confetti_burst", (520, 520), GOLD, "magic", ("victory", "party", "celebration"),
    "Konfeti warna-warni meledak ke atas lalu jatuh berputar.", {"pieces": 34})
def confetti_burst(c, g, t, p, rgb, pieces=34):
    a = _env(p, 0.03, 0.3)
    cols = [sd.hex_to_rgb(h) for h in BRAND5]
    cols[0] = rgb
    for i in range(int(pieces)):
        ang = -math.pi * (0.12 + 0.76 * g.random())
        sp = 160 + 300 * g.random()
        q = _clamp(p * 1.15)
        x = math.cos(ang) * sp * q * (1 - 0.35 * q)
        y = math.sin(ang) * sp * q + 400 * q * q + 20
        rot, spin = g.random() * TAU, (g.random() - 0.5) * 20
        w, h = 6 + 8 * g.random(), 10 + 8 * g.random()
        c.save()
        c.translate(x, y - 60)
        c.rotate(rot + spin * p)
        c.scale(1, math.cos(spin * 0.9 * p + i))
        col = cols[i % 5]
        c.rectangle(-w / 2, -h / 2, w, h)
        c.set_source(_lin(0, -h / 2, 0, h / 2, [(0, _tint(col, 0.25), a), (1, col, a)]))
        c.fill()
        c.restore()


@fx("coin_pop_shine", (240, 280), GOLD, "magic", ("reward", "money", "game"),
    "Koin emas melompat sambil berputar dan berkilau.", {})
def coin_pop_shine(c, g, t, p, rgb, **_):
    a = _env(p, 0.05, 0.25)
    y = -4 * 90 * (p - 0.5) ** 2 + 90 - 50
    wd = abs(math.cos(t * 7 + p * 6)) * 0.85 + 0.15
    c.save()
    c.translate(0, -y)
    c.scale(wd, 1)
    _blob(c, 0, 0, 40, _shade(rgb, 0.18), a)
    pat = cairo.RadialGradient(-12, -14, 4, 0, 0, 40)
    pat.add_color_stop_rgba(0, *_tint(rgb, 0.55), a)
    pat.add_color_stop_rgba(0.6, *rgb, a)
    pat.add_color_stop_rgba(1, *_shade(rgb, 0.12), a)
    c.set_source(pat)
    c.arc(0, 0, 34, 0, TAU)
    c.fill()
    c.set_source_rgba(*_shade(rgb, 0.14), a)
    c.set_line_width(5)
    c.arc(0, 0, 22, 0, TAU)
    c.stroke()
    _star_n(c, 0, 0, 14, 6, 5, 0)
    c.set_source_rgba(*_tint(rgb, 0.5), a)
    c.fill()
    c.restore()
    k = math.sin(math.pi * _clamp((p - 0.25) / 0.5)) ** 2
    _star_n(c, 24, -y - 22, 30 * k, 4 * k, 4, 0)
    c.set_source_rgba(1, 1, 1, a)
    c.fill()
    _glow(c, 24, -y - 22, 40 * k, rgb, a * 0.6)


@fx("level_up_ring", (280, 340), MINT, "ui", ("progress", "game", "success"),
    "Cincin naik berlapis dengan panah untuk momen naik level.", {})
def level_up_ring(c, g, t, p, rgb, **_):
    a = _env(p, 0.08, 0.35)
    for i in range(4):
        q = _clamp(p * 1.5 - i * 0.12)
        if q <= 0:
            continue
        y = 90 - _ease_out(q) * 190
        al = a * _clamp(1 - q * 0.8)
        c.save()
        c.translate(0, y)
        c.scale(1, 0.32)
        c.set_source_rgba(*_tint(rgb, 0.1), al * 0.5)
        c.arc(0, 0, 95, 0, TAU)
        c.fill()
        c.set_source_rgba(*_tint(rgb, 0.45), al)
        c.set_line_width(12)
        c.arc(0, 0, 95, 0, TAU)
        c.stroke()
        c.restore()
    for k in range(2):
        q = (t * 0.9 + k * 0.5) % 1.0
        y = 60 - q * 120
        c.move_to(-26, y + 14)
        c.line_to(0, y - 14)
        c.line_to(26, y + 14)
        c.line_to(14, y + 20)
        c.line_to(0, y + 2)
        c.line_to(-14, y + 20)
        c.close_path()
        c.set_source_rgba(*_tint(rgb, 0.3), a * _clamp(q * 5) * _clamp((1 - q) * 4))
        c.fill()


@fx("checkmark_success_pop", (260, 260), MINT, "ui", ("success", "correct", "quiz"),
    "Lingkaran mint dengan centang putih yang muncul membal.", {})
def checkmark_success_pop(c, g, t, p, rgb, **_):
    a, s = _env(p, 0.05, 0.3), _pop(p, 0.28)
    q = _ease_out(p * 1.3)
    c.save()
    c.scale(0.5 + q, 0.5 + q)
    c.set_source_rgba(*_tint(rgb, 0.4), a * 0.5 * (1 - q))
    c.arc(0, 0, 100, 0, TAU)
    c.fill()
    c.restore()
    c.save()
    c.scale(s, s)
    _blob(c, 0, 0, 68, rgb, a)
    c.move_to(-34, 2)
    c.line_to(-20, -12)
    c.line_to(-8, 0)
    c.line_to(24, -34)
    c.line_to(38, -20)
    c.line_to(-8, 30)
    c.close_path()
    c.set_source_rgba(1, 1, 1, a)
    c.fill()
    c.restore()
    for i in range(6):
        ang = TAU * i / 6 + 0.3
        d = 80 + 40 * _ease_out(p * 1.4)
        _star_n(c, d * math.cos(ang), d * math.sin(ang), 8 * (1 - p), 2, 4, 0)
        c.set_source_rgba(*_tint(rgb, 0.5), a)
        c.fill()


@fx("cross_fail_pop", (260, 260), CORAL, "ui", ("fail", "wrong", "quiz"),
    "Lingkaran koral dengan silang putih yang bergetar saat salah.", {})
def cross_fail_pop(c, g, t, p, rgb, **_):
    a, s = _env(p, 0.05, 0.3), _pop(p, 0.28)
    c.save()
    c.translate(math.sin(t * 38) * 4 * _clamp(1 - p * 1.6), 0)
    c.scale(s, s)
    _blob(c, 0, 0, 68, rgb, a)
    c.set_source_rgba(1, 1, 1, a)
    for rot in (math.pi / 4, -math.pi / 4):
        c.save()
        c.rotate(rot)
        c.move_to(-34, -8)
        c.arc(-30, 0, 8, math.pi / 2, 1.5 * math.pi)
        c.line_to(30, -8)
        c.arc(30, 0, 8, -math.pi / 2, math.pi / 2)
        c.close_path()
        c.fill()
        c.restore()
    c.restore()


@fx("progress_glow_pulse", (380, 120), MINT, "ui", ("progress", "loading", "hud"),
    "Bar progres yang terisi dengan ujung bercahaya berdenyut; atur value 0..1.", {"value": 0.7}, layer="hud")
def progress_glow_pulse(c, g, t, p, rgb, value=0.7):
    a = _env(p, 0.08, 0.3)
    w, h = 300.0, 30.0
    track = sd.hex_to_rgb(SLATE)
    c.save()
    c.set_source_rgba(*_shade(track, 0.45), a * 0.9)
    c.arc(-w / 2 + h / 2, 0, h / 2, math.pi / 2, 1.5 * math.pi)
    c.arc(w / 2 - h / 2, 0, h / 2, -math.pi / 2, math.pi / 2)
    c.close_path()
    c.fill()
    fw = max(h, w * float(value) * _ease_out(p * 2.2))
    c.set_source(_lin(0, -h / 2, 0, h / 2, [(0, _tint(rgb, 0.4), a), (0.5, rgb, a), (1, _shade(rgb, 0.18), a)]))
    c.arc(-w / 2 + h / 2, 0, h / 2, math.pi / 2, 1.5 * math.pi)
    c.arc(-w / 2 + fw - h / 2, 0, h / 2, -math.pi / 2, math.pi / 2)
    c.close_path()
    c.fill()
    c.restore()
    pulse = 0.65 + 0.35 * math.sin(t * 5)
    _glow(c, -w / 2 + fw - h / 2, 0, 38, rgb, a * pulse)
    c.set_source_rgba(1, 1, 1, a * 0.8)
    c.arc(-w / 2 + fw - h / 2, -4, 5, 0, TAU)
    c.fill()


@fx("portal_ring", (340, 380), VIOLET, "magic", ("portal", "transition", "fantasy"),
    "Portal oval berputar dengan percikan melayang dan bagian dalam gelap.", {})
def portal_ring(c, g, t, p, rgb, **_):
    a, s = _env(p, 0.15, 0.25), _ease_out(p * 2.2)
    c.save()
    c.scale(s, s)
    _glow(c, 0, 0, 160, rgb, a * 0.5)
    c.save()
    c.scale(0.62, 1)
    pat = cairo.RadialGradient(0, 0, 0, 0, 0, 130)
    pat.add_color_stop_rgba(0, *_shade(rgb, 0.78), a)
    pat.add_color_stop_rgba(0.7, *_shade(rgb, 0.5), a)
    pat.add_color_stop_rgba(1, *_shade(rgb, 0.25), a)
    c.set_source(pat)
    c.arc(0, 0, 128, 0, TAU)
    c.fill()
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    sk = sd.hex_to_rgb(SKY)
    for k in range(4):
        c.set_source_rgba(*sk, a * 0.7)
        c.set_line_width(4)
        c.arc(0, 0, 30 + k * 24, t * (2 + k * 0.3) + k, t * (2 + k * 0.3) + k + 1.6)
        c.stroke()
    c.set_line_width(22)
    c.set_source(_lin(-120, -120, 120, 120, [(0, _tint(rgb, 0.45), a), (0.5, rgb, a), (1, sk, a)]))
    c.arc(0, 0, 132, 0, TAU)
    c.stroke()
    c.restore()
    c.restore()
    for i in range(10):
        ph = g.random()
        q = (t * 0.5 + ph) % 1.0
        ang = g.random() * TAU + t
        rd = (95 + 40 * q) * s
        c.set_source_rgba(*_tint(rgb, 0.6), a * (1 - q))
        c.arc(rd * math.cos(ang) * 0.62, rd * math.sin(ang), 3 * (1 - q) + 1, 0, TAU)
        c.fill()


@fx("chain_link_snap", (360, 240), GOLD, "magic", ("chain", "break", "tension"),
    "Dua mata rantai terputus lalu terpental disertai percikan.", {})
def chain_link_snap(c, g, t, p, rgb, **_):
    a, e = _env(p, 0.05, 0.3), _ease_out(_clamp((p - 0.25) * 2))
    steel = sd.hex_to_rgb(SLATE)

    def link(x, rot, col):
        c.save()
        c.translate(x, 0)
        c.rotate(rot)
        for w, cc in ((12, _shade(col, 0.08)), (11, col), (3.5, _tint(col, 0.5))):
            c.set_source_rgba(*cc, a)
            c.set_line_width(w)
            c.new_path()
            c.arc(-24, 0, 18, math.pi / 2, 1.5 * math.pi)
            c.arc(24, 0, 18, -math.pi / 2, math.pi / 2)
            c.close_path()
            c.stroke()
        c.restore()

    shake = math.sin(t * 50) * 3 * (1 - e) * _clamp(p * 4)
    link(-52 - 62 * e + shake, -0.5 * e, rgb)
    link(52 + 62 * e - shake, 0.5 * e, steel)
    if p < 0.25:
        link(0, 0, _tint(rgb, 0.1))
    if p > 0.22:
        k = _clamp((p - 0.22) * 3)
        _star_n(c, 0, 0, 52 * k * (1 - k * 0.4), 12 * k, 8, 0.3)
        c.set_source_rgba(*_tint(rgb, 0.6), a * (1 - k * 0.6))
        c.fill()
        for i in range(8):
            ang = TAU * i / 8 + 0.2
            _blob(c, math.cos(ang) * 70 * k, math.sin(ang) * 60 * k + 30 * k * k, 4, _tint(rgb, 0.2), a * (1 - k))


@fx("domino_tap_ripple", (360, 300), SKY, "interaction", ("chain_reaction", "domino", "trigger"),
    "Domino terdorong miring dengan riak ketukan di lantai, pemicu reaksi berantai.", {}, layer="fx")
def domino_tap_ripple(c, g, t, p, rgb, **_):
    a, e = _env(p, 0.05, 0.3), _ease_in(_clamp(p * 1.3))
    for k in range(3):
        q = _clamp(p * 1.5 - 0.2 - k * 0.14)
        if q > 0:
            c.save()
            c.translate(-30, 110)
            c.scale(1, 0.3)
            c.set_source_rgba(*_tint(rgb, 0.5), a * (1 - q))
            c.set_line_width(6 * (1 - q) + 1.5)
            c.arc(0, 0, 30 + 120 * _ease_out(q), 0, TAU)
            c.stroke()
            c.restore()
    snow = sd.hex_to_rgb(SNOW)
    for i, rot in enumerate((e * 0.9, 0.0)):
        c.save()
        c.translate(-30 + i * 78 + 40 * e * (1 - i), 110)
        c.rotate(rot)
        c.translate(0, -50)
        c.set_source_rgba(*_tint(_shade(snow, 0.25), 0.0), a * 0.5)
        c.rectangle(-26 + 3, -50 + 3, 52, 100)
        c.fill()
        c.set_source(_lin(-26, 0, 26, 0, [(0, _tint(snow, 0.4), a), (1, snow, a)]))
        c.rectangle(-26, -50, 52, 100)
        c.fill()
        c.set_source_rgba(*_shade(rgb, 0.2), a)
        c.rectangle(-26, -2, 52, 4)
        c.fill()
        for dy in (-26, 26):
            for dx in ((-10, 10) if i == 0 else (0,)):
                _blob(c, dx, dy, 6, rgb, a)
        c.restore()


@fx("growth_sprout_burst", (300, 340), MINT, "magic", ("growth", "time_lapse", "plant"),
    "Tunas tumbuh dari tanah dengan daun membuka dan kilau, untuk adegan time-lapse.", {})
def growth_sprout_burst(c, g, t, p, rgb, **_):
    a, e = _env(p, 0.05, 0.3), _ease_out(_clamp(p * 1.4))
    soil = sd.hex_to_rgb(SLATE)
    c.save()
    c.translate(0, 120)
    c.scale(1, 0.3)
    _blob(c, 0, 0, 60, _shade(soil, 0.45), a)
    c.restore()
    h = 190 * e
    sway = math.sin(t * 2.4) * 6 * e
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    tip = (sway, 120 - h)
    for w, col in ((12, _shade(rgb, 0.15)), (7, rgb), (2.5, _tint(rgb, 0.5))):
        c.set_source_rgba(*col, a)
        c.set_line_width(w)
        c.move_to(0, 118)
        c.curve_to(0, 120 - h * 0.5, sway, 120 - h * 0.6, *tip)
        c.stroke()
    for sgn, k in ((-1, 0.45), (1, 0.7)):
        lk = _ease_out(_clamp((p - 0.1) * 2.2 - k * 0.6))
        if lk <= 0:
            continue
        c.save()
        c.translate(sway * k, 120 - h * k)
        c.rotate(sgn * (1.0 - 0.15 * math.sin(t * 2.4)))
        c.translate(0, -34 * lk)
        c.scale(lk, lk)
        _leaf(c, 68, 22)
        c.set_source(_lin(0, -34, 0, 34, [(0, _tint(rgb, 0.4), a), (1, _shade(rgb, 0.15), a)]))
        c.fill()
        c.restore()
    for i in range(7):
        ang = -math.pi * (0.1 + 0.8 * i / 6)
        d = 70 + 50 * ((i * 37) % 7) / 7
        q = _ease_out(_clamp(p * 1.3 - 0.3))
        _star_n(c, tip[0] + math.cos(ang) * d * q, tip[1] + math.sin(ang) * d * q, 8 * (1 - q) + 2, 2, 4, 0)
        c.set_source_rgba(*_tint(rgb, 0.55), a * (1 - q))
        c.fill()


# ───────────────────────── API ─────────────────────────

FX_PRESETS_BY_MOOD = {
    "impact": ["fx.impact_burst", "fx.shockwave_ring", "fx.dust_puff", "fx.debris_chunks", "fx.ground_crack_spread", "fx.speed_lines"],
    "realization": ["fx.idea_bulb_glow", "fx.exclamation_pop", "fx.sparkle_twinkles", "fx.god_rays", "fx.lens_flare_soft"],
    "sadness": ["fx.rain_streaks_with_splashes", "fx.tear_drop_trail", "fx.fog_bank_drift", "fx.sigh_breath_puff", "fx.falling_leaves"],
    "victory": ["fx.confetti_burst", "fx.spark_shower", "fx.checkmark_success_pop", "fx.level_up_ring", "fx.coin_pop_shine", "fx.sparkle_twinkles"],
    "tension": ["fx.energy_charge_orb", "fx.sweat_drop", "fx.fog_bank_drift", "fx.chain_link_snap", "fx.speed_lines"],
    "calm": ["fx.floating_dust_motes", "fx.fireflies", "fx.god_rays", "fx.cherry_petals", "fx.water_ripple_rings", "fx.bokeh_orbs"],
    "anger": ["fx.anger_vein_pop", "fx.smoke_plume", "fx.shockwave_ring", "fx.ember_rise"],
    "love": ["fx.heart_pop", "fx.blush_glow", "fx.cherry_petals", "fx.sparkle_twinkles", "fx.bokeh_orbs"],
    "confusion": ["fx.question_marks_bob", "fx.sweat_drop", "fx.dizzy_stars_orbit", "fx.thought_cloud_puffs"],
    "magic": ["fx.magic_swirl_trail", "fx.portal_ring", "fx.aurora_ribbon", "fx.shooting_star", "fx.energy_charge_orb"],
    "fail": ["fx.cross_fail_pop", "fx.dizzy_stars_orbit", "fx.dust_puff", "fx.sweat_drop"],
    "chain_reaction": ["fx.domino_tap_ripple", "fx.shockwave_ring", "fx.chain_link_snap", "fx.spark_shower"],
    "time_lapse": ["fx.growth_sprout_burst", "fx.level_up_ring", "fx.progress_glow_pulse", "fx.floating_dust_motes"],
    "underwater": ["fx.bubble_stream", "fx.water_ripple_rings", "fx.god_rays", "fx.splash_droplets"],
    "speed": ["fx.speed_lines", "fx.motion_smear_trail", "fx.sand_kickup", "fx.dust_puff"],
    "night": ["fx.fireflies", "fx.shooting_star", "fx.aurora_ribbon", "fx.bokeh_orbs"],
    "fire": ["fx.ember_rise", "fx.smoke_plume", "fx.heat_haze_shimmer", "fx.spark_shower"],
}


def spawn_fx(ctx, name, x, y, t, t0, duration, **kw):
    """Draws effect `name` (with or without the 'fx.' prefix) scheduled at absolute time t0 for `duration` s.
    progress = (t - t0) / duration; nothing is drawn outside [t0, t0 + duration]. t passed on is local (t - t0).
    Returns True if drawn."""
    key = name if name.startswith("fx.") else "fx." + name
    if key not in LIBRARY:
        raise KeyError(f"Unknown effect '{name}'")
    if duration <= 0 or t < t0 or t > t0 + duration:
        return False
    LIBRARY[key]["fn"](ctx, x, y, t=t - t0, progress=(t - t0) / duration, **kw)
    return True


def list_items() -> list[dict]:
    return [{"name": n, "kind": v["kind"], "params": dict(v["params"]), "tags": list(v["tags"]), "desc": v["desc"]}
            for n, v in sorted(LIBRARY.items())]


def run_selftest() -> dict:
    failures = []
    for name, item in LIBRARY.items():
        try:
            imgs = []
            for prog, tt in ((0.2, 0.3), (0.45, 1.0), (0.8, 2.1)):
                surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 480, 480)
                cx = cairo.Context(surf)
                item["fn"](cx, 240, 240, t=tt, progress=prog, scale=0.8, seed=3)
                surf.flush()
                imgs.append(bytes(surf.get_data()))
            if not any(any(b) for b in imgs[1:2]):
                failures.append(f"{name}: draws nothing")
            surf2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, 480, 480)
            item["fn"](cairo.Context(surf2), 240, 240, t=1.0, progress=0.45, scale=0.8, seed=3)
            surf2.flush()
            if bytes(surf2.get_data()) != imgs[1]:
                failures.append(f"{name}: non-deterministic")
            res = sd.audit_component(name)
            if not res["passed"]:
                failures.append(f"{name}: audit {res}")
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{name}: {type(exc).__name__}: {exc}")
    for mood, names in FX_PRESETS_BY_MOOD.items():
        for n in names:
            if n not in LIBRARY:
                failures.append(f"preset {mood}: unknown {n}")
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 200, 200)
    cx = cairo.Context(surf)
    if spawn_fx(cx, "dust_puff", 100, 100, 5.0, 1.0, 2.0) or not spawn_fx(cx, "fx.dust_puff", 100, 100, 1.5, 1.0, 2.0):
        failures.append("spawn_fx scheduling wrong")
    return {"ok": not failures, "count": len(LIBRARY), "failures": failures}


if __name__ == "__main__":
    r = run_selftest()
    print(f"fx_library: {r['count']} effects, ok={r['ok']}")
    for f in r["failures"]:
        print("  FAIL", f)
