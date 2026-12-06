#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""v16.5 living details: small things that move in each world. All deterministic in t."""
import math
import cairo

TAU = math.tau


def _c(c, x, y, r, col, a=1.0):
    c.new_sub_path(); c.arc(x, y, r, 0, TAU); c.set_source_rgba(*col, a); c.fill()


def _r(c, x, y, w, h, r, col, a=1.0):
    rr = min(r, w * 0.5, h * 0.5)
    c.new_sub_path()
    c.arc(x + w - rr, y + rr, rr, -math.pi * 0.5, 0)
    c.arc(x + w - rr, y + h - rr, rr, 0, math.pi * 0.5)
    c.arc(x + rr, y + h - rr, rr, math.pi * 0.5, math.pi)
    c.arc(x + rr, y + rr, rr, math.pi, math.pi * 1.5)
    c.close_path()
    c.set_source_rgba(*col, a); c.fill()


def sleeping_cat(c, x, y, t):
    """Curled cat on the windowsill: breathes, flicks its tail."""
    body = (0.09, 0.08, 0.18)
    b = 1 + 0.045 * math.sin(t * 1.9)
    c.save(); c.translate(x, y)
    c.save(); c.scale(1.0, 0.62 * b); _c(c, 0, -30, 34, body); c.restore()
    _c(c, -28, -22, 16, body)
    for ex in (-38, -22):
        c.move_to(ex - 6, -32); c.line_to(ex, -47); c.line_to(ex + 6, -32); c.close_path()
        c.set_source_rgb(*body); c.fill()
    flick = math.sin(t * 2.7) * 9 * max(0, math.sin(t * 0.8))
    c.move_to(28, -8); c.curve_to(52, -4, 40, 16 + flick, 14, 8 + flick * 0.4)
    c.set_line_width(8); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgb(*body); c.stroke()
    for i in range(3):                                   # little sleep bubbles
        u = (t * 0.35 + i / 3) % 1.0
        _c(c, -30 + u * 22, -52 - u * 46, 2 + u * 4, (0.8, 0.86, 1.0), 0.6 * (1 - u))
    c.restore()


def traffic(c, y, t, key):
    """Cars with headlight cones passing behind the hero."""
    for i, (speed, col, off) in enumerate([(150, (0.45, 0.22, 0.52), 0), (-105, (0.66, 0.26, 0.38), 520),
                                           (190, (0.28, 0.20, 0.48), 880)]):
        d = 1 if speed > 0 else -1
        x = (off + speed * t) % 1400 - 340
        c.move_to(x + d * 44, y - 18); c.line_to(x + d * 170, y - 34); c.line_to(x + d * 170, y + 2); c.close_path()
        c.set_source_rgba(*key, 0.14); c.fill()
        _r(c, x - 46, y - 30, 92, 26, 11, col); _r(c, x - 24, y - 48, 50, 24, 11, col)
        _r(c, x - 17, y - 43, 16, 12, 4, key, 0.8); _r(c, x + 4, y - 43, 15, 12, 4, key, 0.8)
        for wx in (-27, 27):
            _c(c, x + wx, y - 3, 10, (0.04, 0.02, 0.08)); _c(c, x + wx, y - 3, 3.5, (0.7, 0.6, 0.7))


def notifications(c, t, load, key):
    """Message bubbles that multiply and rise as the load grows."""
    for i in range(int(round(load * 9))):
        u = (t * 0.16 + i * 0.137) % 1.0
        x = 70 + (i * 173) % 590 + math.sin(t + i) * 12
        y = 960 - u * 520
        a = math.sin(math.pi * u) * 0.85
        _r(c, x - 25, y - 17, 50, 32, 12, (0.98, 0.93, 0.88), a)
        c.move_to(x - 12, y + 13); c.line_to(x - 20, y + 25); c.line_to(x + 1, y + 14); c.close_path()
        c.set_source_rgba(0.98, 0.93, 0.88, a); c.fill()
        for k in (-11, 0, 11):
            _c(c, x + k, y - 1, 3.5, (0.45, 0.18, 0.40), a)
        _c(c, x + 23, y - 16, 8, (1.0, 0.36, 0.36), a)


def shooting_stars(c, t):
    for i, (period, off, x0, y0) in enumerate([(4.3, 0.6, 80, 250), (5.7, 2.9, 420, 160)]):
        u = ((t + off) % period) / 0.7
        if u < 1:
            x, y = x0 + 260 * u, y0 + 150 * u
            g = cairo.LinearGradient(x - 90, y - 52, x, y)
            g.add_color_stop_rgba(0, 0.9, 0.85, 1.0, 0)
            g.add_color_stop_rgba(1, 1.0, 0.97, 1.0, math.sin(math.pi * u))
            c.set_source(g); c.set_line_width(3.2); c.set_line_cap(cairo.LINE_CAP_ROUND)
            c.move_to(x - 90, y - 52); c.line_to(x, y); c.stroke()


def sailboat(c, t, key):
    x, y = 90 + t * 9, 872 + math.sin(t * 1.4) * 3
    c.save(); c.translate(x, y); c.rotate(math.sin(t * 1.4) * 0.035)
    c.move_to(0, -62); c.line_to(0, -8); c.line_to(32, -8); c.close_path(); c.set_source_rgb(0.99, 0.90, 0.76); c.fill()
    c.move_to(-4, -50); c.line_to(-4, -8); c.line_to(-26, -8); c.close_path(); c.set_source_rgb(0.98, 0.62, 0.46); c.fill()
    c.move_to(-34, -5); c.line_to(38, -5); c.line_to(24, 9); c.line_to(-22, 9); c.close_path()
    c.set_source_rgb(0.05, 0.14, 0.25); c.fill()
    c.restore()
    for k in range(4):
        _r(c, x - 30 - k * 26, y + 12 + (k % 2) * 4, 18, 3, 1.5, key, 0.55 - k * 0.12)


def steaming_mug(c, x, y, t):
    for i in range(3):
        u = (t * 0.45 + i / 3) % 1.0
        sx = x - 8 + i * 8
        c.move_to(sx, y - 34 - u * 26)
        c.curve_to(sx - 9, y - 46 - u * 30, sx + 9, y - 56 - u * 34, sx, y - 68 - u * 38)
        c.set_source_rgba(1, 1, 1, 0.55 * math.sin(math.pi * u)); c.set_line_width(3.4)
        c.set_line_cap(cairo.LINE_CAP_ROUND); c.stroke()
    c.arc(x + 17, y - 15, 9, -math.pi / 2, math.pi / 2); c.set_source_rgb(0.98, 0.62, 0.46); c.set_line_width(5); c.stroke()
    _r(c, x - 18, y - 30, 36, 30, 8, (0.98, 0.62, 0.46)); _r(c, x - 18, y - 30, 36, 7, 3, (1.0, 0.82, 0.66))


def butterflies(c, t):
    for i, (x, y, col) in enumerate([(130, 960, (1.0, 0.78, 0.40)), (590, 880, (1.0, 0.56, 0.46))]):
        bx = x + math.sin(t * 0.9 + i * 2) * 48
        by = y + math.sin(t * 2.1 + i) * 26
        f = 0.25 + 0.75 * abs(math.sin(t * 11 + i))
        c.save(); c.translate(bx, by)
        for d in (-1, 1):
            c.save(); c.scale(d * f, 1); _c(c, 9, -5, 9, col, 0.95); _c(c, 7, 7, 6, col, 0.85); c.restore()
        _r(c, -1.5, -10, 3, 20, 1.5, (0.1, 0.06, 0.15))
        c.restore()
