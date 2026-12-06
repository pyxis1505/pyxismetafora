"""Location library v17: 22 full multi-plane backdrops (loc.*) with parallax, mood and ambient motion."""
# PyxisMetafora v17.0.0
import math
import cairo
import numpy as np
import style_dna as sd
import world_builder as wb

SH = (0.05, 0.06, 0.15)
HI = (1.0, 0.92, 0.72)
TAU = math.tau


def mx(a, b, k):
    return tuple(a[i] + (b[i] - a[i]) * k for i in range(3))


def dk(c, k=0.3):
    return mx(c, SH, k)


def lt(c, k=0.3):
    return mx(c, HI, k)


def hv(a, b=0):
    """Deterministic 0..1 pseudo-random from two ints (no global RNG)."""
    v = math.sin(a * 127.1 + b * 311.7 + 19.19) * 43758.5453
    return v - math.floor(v)


def lum(c):
    return 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]


def box(ctx, x, y, w, h, c, a=1.0, r=0.0):
    ctx.set_source_rgba(c[0], c[1], c[2], a)
    if r > 0:
        r = min(r, w / 2, h / 2)
        ctx.new_sub_path()
        ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
        ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
        ctx.arc(x + r, y + r, r, math.pi, 1.5 * math.pi)
        ctx.close_path()
    else:
        ctx.rectangle(x, y, w, h)
    ctx.fill()


def vg(ctx, x, y, w, h, c0, c1, a=1.0):
    p = cairo.LinearGradient(0, y, 0, y + h)
    p.add_color_stop_rgba(0, c0[0], c0[1], c0[2], a)
    p.add_color_stop_rgba(1, c1[0], c1[1], c1[2], a)
    ctx.set_source(p)
    ctx.rectangle(x, y, w, h)
    ctx.fill()


def hg(ctx, x, y, w, h, c0, c1, a=1.0):
    p = cairo.LinearGradient(x, 0, x + w, 0)
    p.add_color_stop_rgba(0, c0[0], c0[1], c0[2], a)
    p.add_color_stop_rgba(1, c1[0], c1[1], c1[2], a)
    ctx.set_source(p)
    ctx.rectangle(x, y, w, h)
    ctx.fill()


def glow(ctx, x, y, r, c, a=0.5):
    p = cairo.RadialGradient(x, y, 0, x, y, r)
    p.add_color_stop_rgba(0, c[0], c[1], c[2], a)
    p.add_color_stop_rgba(1, c[0], c[1], c[2], 0.0)
    ctx.set_source(p)
    ctx.arc(x, y, r, 0, TAU)
    ctx.fill()


def ell(ctx, cx, cy, rx, ry, c, a=1.0):
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(max(rx, 0.01), max(ry, 0.01))
    ctx.set_source_rgba(c[0], c[1], c[2], a)
    ctx.arc(0, 0, 1, 0, TAU)
    ctx.fill()
    ctx.restore()


def poly(ctx, pts, c, a=1.0):
    ctx.set_source_rgba(c[0], c[1], c[2], a)
    ctx.move_to(*pts[0])
    for p in pts[1:]:
        ctx.line_to(*p)
    ctx.close_path()
    ctx.fill()


def ridge(ctx, W, base, amp, c0, c1, off=0.0, fr=0.011, ph=0.0, bot=None, step=10, sharp=False):
    """Layered silhouette ridge filled with a vertical tonal gradient (no outline)."""
    bot = base + amp * 2.0 if bot is None else bot
    pts = []
    for x in range(-30, int(W) + 41, step):
        u = (x + off) * fr + ph
        s = 0.55 * math.sin(u) + 0.30 * math.sin(2.3 * u + 1.3) + 0.15 * math.sin(5.1 * u + 0.4)
        if sharp:
            s = 1.0 - 2.0 * abs(math.sin(u * 0.8 + ph)) * 0.5 - 0.35 * abs(math.sin(2.7 * u)) + 0.1 * s
        pts.append((x, base - amp * s))
    p = cairo.LinearGradient(0, base - amp * 1.4, 0, bot)
    p.add_color_stop_rgb(0, *c0)
    p.add_color_stop_rgb(1, *c1)
    ctx.set_source(p)
    ctx.move_to(-30, bot)
    for q in pts:
        ctx.line_to(*q)
    ctx.line_to(W + 40, bot)
    ctx.close_path()
    ctx.fill()
    return pts


def qc(ctx, cx, cy, x, y):
    """Quadratic curve from the current point (pycairo has no quad_curve_to)."""
    x0, y0 = ctx.get_current_point()
    ctx.curve_to(x0 + 2 / 3 * (cx - x0), y0 + 2 / 3 * (cy - y0), x + 2 / 3 * (cx - x), y + 2 / 3 * (cy - y), x, y)


def lighting(mood, default):
    if isinstance(mood, dict):
        return mood
    if mood in wb.MOOD_LIGHTING_PRESETS:
        return wb.MOOD_LIGHTING_PRESETS[mood]
    return wb.MOOD_LIGHTING_PRESETS[default]


def sky(ctx, W, gy, L, top=None, bot=None):
    p = cairo.LinearGradient(0, 0, 0, gy)
    p.add_color_stop_rgb(0.0, *(top or L["sky_top"]))
    p.add_color_stop_rgb(0.55, *L["sky_mid"])
    p.add_color_stop_rgb(1.0, *(bot or L["sky_bot"]))
    ctx.set_source(p)
    ctx.rectangle(-40, -40, W + 80, gy + 44)
    ctx.fill()


def stars(ctx, W, ymax, t, n=60, seed=1, a=0.85):
    for i in range(n):
        x = hv(seed, i) * W
        y = hv(seed + 7, i) * ymax
        tw = 0.55 + 0.45 * math.sin(t * (0.8 + hv(i, seed) * 1.6) + i * 1.9)
        r = 0.9 + hv(i, seed + 3) * 1.6
        glow(ctx, x, y, r * 3.2, (0.80, 0.90, 1.0), a * 0.35 * tw)
        ell(ctx, x, y, r, r, (1.0, 0.97, 0.88), a * (0.5 + 0.5 * tw))


def sun_disc(ctx, x, y, r, L, a=1.0):
    glow(ctx, x, y, r * 4.2, L["rim"], 0.40 * a)
    glow(ctx, x, y, r * 2.0, lt(L["rim"], 0.35), 0.55 * a)
    ell(ctx, x, y, r, r, lt(L["rim"], 0.55), a)
    ell(ctx, x - r * 0.18, y - r * 0.18, r * 0.72, r * 0.72, lt(L["rim"], 0.8), 0.55 * a)


def moon(ctx, x, y, r, a=1.0):
    glow(ctx, x, y, r * 3.6, (0.55, 0.72, 1.0), 0.28 * a)
    ell(ctx, x, y, r, r, (0.93, 0.93, 0.86), a)
    for dx, dy, rr_ in ((-0.3, -0.2, 0.22), (0.25, 0.25, 0.17), (0.1, -0.4, 0.12)):
        ell(ctx, x + dx * r, y + dy * r, rr_ * r, rr_ * r, (0.80, 0.82, 0.80), 0.7 * a)
    ell(ctx, x + r * 0.22, y + r * 0.1, r * 0.94, r * 0.98, (0.12, 0.16, 0.34), 0.18 * a)


def ground(ctx, W, H, gy, c0, c1):
    vg(ctx, -40, gy, W + 80, H - gy + 40, c0, c1)


def contact(ctx, x, y, rx, a=0.28, ry=None):
    ell(ctx, x, y, rx, ry or rx * 0.16, SH, a)


def figure(ctx, x, gy, s, c, t=0.0, ph=0.0, a=1.0, speed=0.0):
    """Faceless walking silhouette (background extras) with a soft head rim."""
    sw = math.sin(t * 4.0 + ph) * 5.0 * s if speed else 0.0
    box(ctx, x - 8 * s + sw * 0.4, gy - 78 * s, 16 * s, 46 * s, c, a, 7 * s)
    ell(ctx, x + sw * 0.3, gy - 90 * s, 8 * s, 8.8 * s, lt(c, 0.12), a)
    box(ctx, x - 7 * s + sw, gy - 34 * s, 6 * s, 34 * s, dk(c, 0.2), a, 3 * s)
    box(ctx, x + 1 * s - sw, gy - 34 * s, 6 * s, 34 * s, dk(c, 0.2), a, 3 * s)


def pine(ctx, x, gy, s, c, snow=False, t=0.0, ph=0.0):
    sw = math.sin(t * 0.9 + ph) * 2.5 * s
    box(ctx, x - 5 * s, gy - 30 * s, 10 * s, 30 * s, dk((0.35, 0.22, 0.18), 0.3))
    for i in range(4):
        w = (62 - i * 13) * s
        y = gy - (34 + i * 38) * s
        poly(ctx, [(x + sw * i * 0.3, y - 56 * s), (x - w, y), (x + w, y)], mx(c, SH, 0.1 * (3 - i)))
        poly(ctx, [(x + sw * i * 0.3, y - 56 * s), (x + w * 0.05, y), (x + w, y)], dk(c, 0.22), 0.55)
        if snow:
            poly(ctx, [(x + sw * i * 0.3, y - 56 * s), (x - w * 0.42, y - 22 * s), (x + w * 0.42, y - 22 * s)], (0.92, 0.96, 1.0), 0.95)


def palm(ctx, x, gy, s, t, ph=0.0, lean=0.0, c=(0.12, 0.52, 0.40)):
    """Swaying palm: curved trunk, 7 shaded fronds."""
    top = (x + lean * s + math.sin(t * 0.8 + ph) * 3 * s, gy - 250 * s)
    ctx.set_source_rgb(0.42, 0.28, 0.20)
    ctx.move_to(x - 7 * s, gy)
    ctx.curve_to(x - 5 * s, gy - 120 * s, top[0] - 4 * s, gy - 180 * s, top[0] - 3 * s, top[1])
    ctx.line_to(top[0] + 3 * s, top[1])
    ctx.curve_to(top[0] + 6 * s, gy - 180 * s, x + 9 * s, gy - 120 * s, x + 7 * s, gy)
    ctx.fill()
    for i in range(7):
        ang = -math.pi + i * math.pi / 6.0 + math.sin(t * 1.1 + ph + i) * 0.05
        L = (92 + 18 * math.sin(i * 1.7)) * s
        ex, ey = top[0] + math.cos(ang) * L, top[1] + math.sin(ang) * L * 0.55 + L * 0.35
        mxp, myp = top[0] + math.cos(ang) * L * 0.55, top[1] + math.sin(ang) * L * 0.9 - 14 * s
        ctx.set_source_rgb(*mx(c, SH, 0.12 * (i % 3)))
        ctx.move_to(*top)
        ctx.curve_to(mxp, myp - 10 * s, ex, ey - 22 * s, ex, ey)
        ctx.curve_to(ex, ey - 6 * s, mxp, myp + 14 * s, top[0], top[1] + 4 * s)
        ctx.fill()


def lantern(ctx, x, y, s, c, t=0.0, ph=0.0, drop=0.0):
    sw = math.sin(t * 1.3 + ph) * 3 * s
    ctx.set_source_rgba(0.9, 0.82, 0.62, 0.6)
    ctx.set_line_width(1.4)
    ctx.move_to(x, y - drop)
    ctx.line_to(x + sw, y)
    ctx.stroke()
    fl = 0.85 + 0.15 * math.sin(t * 6 + ph * 3)
    glow(ctx, x + sw, y + 16 * s, 46 * s, lt(c, 0.4), 0.38 * fl)
    ell(ctx, x + sw, y + 16 * s, 12 * s, 16 * s, c)
    ell(ctx, x + sw - 3 * s, y + 12 * s, 5 * s, 8 * s, lt(c, 0.5), 0.6)
    box(ctx, x + sw - 6 * s, y - 1 * s, 12 * s, 4 * s, dk(c, 0.5), 1.0, 2 * s)
    box(ctx, x + sw - 6 * s, y + 31 * s, 12 * s, 4 * s, dk(c, 0.5), 1.0, 2 * s)


def rays(ctx, x, y, gy, t, c, a=0.14, n=4, spread=90.0, wid=46.0):
    for i in range(n):
        x0 = x + i * spread * 0.8
        w = wid * (0.7 + 0.5 * hv(i, 3)) * (0.9 + 0.1 * math.sin(t * 0.6 + i))
        p = cairo.LinearGradient(x0, y, x0 + 120, gy)
        p.add_color_stop_rgba(0, c[0], c[1], c[2], a)
        p.add_color_stop_rgba(1, c[0], c[1], c[2], 0.0)
        ctx.set_source(p)
        ctx.move_to(x0, y)
        ctx.line_to(x0 + w, y)
        ctx.line_to(x0 + 190 + w, gy)
        ctx.line_to(x0 + 150, gy)
        ctx.close_path()
        ctx.fill()


def steam(ctx, x, y, t, c=(1, 1, 1), a=0.35, n=3, h=70.0, s=1.0):
    """Rising wisps (one continuous stroke each, vertically faded) — never a column of separate translucent balls."""
    ph0 = t * 0.35 * math.tau
    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.push_group()
    for i in range(max(1, min(3, n))):
        x0 = x + (i - (min(3, n) - 1) / 2) * 9 * s
        for w, al in ((11 * s, 0.35), (5 * s, 0.75)):
            ctx.new_path()
            for k in range(25):
                q = k / 24
                ctx.line_to(x0 + math.sin(q * 4.5 - ph0 + i * 2.3) * 7 * s * (0.4 + q), y - q * h * s)
            ctx.set_source_rgba(*c, al)
            ctx.set_line_width(w)
            ctx.stroke()
    src = ctx.pop_group()
    fade = cairo.LinearGradient(0, y, 0, y - h * s)
    fade.add_color_stop_rgba(0.0, 0, 0, 0, 0.0)
    fade.add_color_stop_rgba(0.18, 0, 0, 0, a)
    fade.add_color_stop_rgba(1.0, 0, 0, 0, 0.0)
    ctx.set_source(src)
    ctx.mask(fade)
    ctx.restore()


def veil(ctx, W, H, L, mood):
    """Tint a finished scene by the chosen mood (no-op when mood is None)."""
    if mood is None:
        return
    d = max(0.0, min(0.6, 0.55 - lum(L["sky_mid"])))
    ctx.set_source_rgba(*L["shadow"], d * 0.75)
    ctx.rectangle(-40, -40, W + 80, H + 80)
    ctx.fill()
    ctx.set_source_rgba(*L["rim"], 0.06)
    ctx.rectangle(-40, -40, W + 80, H + 80)
    ctx.fill()


def vignette(ctx, W, H, a=0.30):
    p = cairo.RadialGradient(W / 2, H * 0.45, H * 0.28, W / 2, H * 0.45, H * 0.80)
    p.add_color_stop_rgba(0, SH[0], SH[1], SH[2], 0.0)
    p.add_color_stop_rgba(1, SH[0], SH[1], SH[2], a)
    ctx.set_source(p)
    ctx.rectangle(-40, -40, W + 80, H + 80)
    ctx.fill()


def center_calm(ctx, W, gy, a=0.10, c=SH):
    """Soft low-contrast wash behind the character band so faces stay readable."""
    p = cairo.LinearGradient(130, 0, 590, 0)
    p.add_color_stop_rgba(0.0, c[0], c[1], c[2], 0.0)
    p.add_color_stop_rgba(0.5, c[0], c[1], c[2], a)
    p.add_color_stop_rgba(1.0, c[0], c[1], c[2], 0.0)
    ctx.set_source(p)
    ctx.rectangle(130, gy - 560, 460, 560)
    ctx.fill()


def scene(default_mood):
    """Decorator: normalises the signature, clips to the frame, applies mood tint + optional weather."""
    def deco(fn):
        def run(ctx, W=720, H=1280, gy=None, t=0.0, cam_x=0.0, mood=None, weather=None, **kw):
            gy = H * 0.78 if gy is None else gy
            L = lighting(mood, default_mood)
            ctx.save()
            ctx.rectangle(0, 0, W, H)
            ctx.clip()
            fn(ctx, W, H, gy, t, cam_x, L, mood, **kw)
            veil(ctx, W, H, L, mood)
            if weather:
                wb.draw_weather_atmosphere(ctx, W, H, gy, t, weather)
            ctx.restore()
        run.__name__ = fn.__name__
        run.__doc__ = fn.__doc__
        return run
    return deco


# ----------------------------------------------------------------------------- OUTDOOR SCENES

@scene("golden_hour")
def beach_sunset_pier(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Dermaga kayu menghadap laut saat matahari terbenam: ombak berkilau, camar, perahu layar."""
    hy = gy - 270
    sky(ctx, W, hy + 4, L)
    sun_disc(ctx, 470 - cam_x * 0.03, hy - 30, 54, L)
    wb.draw_layered_clouds(ctx, W, H, gy, t=t, tint_rgb=L["rim"], alpha=0.30, cam_x=cam_x)
    sea_top, sea_bot = mx(L["sky_bot"], (0.05, 0.40, 0.55), 0.55), mx(L["sky_top"], (0.04, 0.30, 0.52), 0.6)
    vg(ctx, -40, hy, W + 80, gy - hy + 40, sea_top, sea_bot)
    for i in range(38):
        u = i / 37.0
        y = hy + 6 + u * u * (gy - hy - 10)
        w = 26 + 90 * u + 40 * hv(i, 2)
        x = ((hv(i, 5) * (W + 200) + t * (6 + 22 * u) * (1 if i % 2 else -1)) % (W + 200)) - 100
        near_sun = max(0.0, 1.0 - abs(x - 470) / 240.0)
        ell(ctx, x - cam_x * 0.05 * u, y, w, 1.5 + 2.5 * u, lt(L["rim"], 0.3), 0.18 + 0.5 * near_sun * (1 - u * 0.4))
    ctx.save()
    ctx.translate(-cam_x * 0.06, 0)
    bx = 150 + math.sin(t * 0.3) * 4
    by = hy + 12
    box(ctx, bx - 20, by - 4, 40, 7, (0.22, 0.20, 0.32), 1, 3)
    poly(ctx, [(bx, by - 52), (bx + 24, by - 6), (bx, by - 6)], (0.98, 0.92, 0.84))
    poly(ctx, [(bx - 4, by - 40), (bx - 20, by - 6), (bx - 4, by - 6)], lt(L["rim"], 0.3), 0.9)
    ctx.restore()
    for i in range(4):
        gx = (90 + i * 150 + t * (14 + i * 3)) % (W + 120) - 60
        gyy = hy - 170 - i * 28 + math.sin(t * 1.5 + i) * 7
        fl = math.sin(t * 4.0 + i * 1.7) * 6
        ctx.set_source_rgba(0.96, 0.94, 0.92, 0.85)
        ctx.set_line_width(2.4)
        ctx.move_to(gx - 11, gyy - fl)
        ctx.curve_to(gx - 5, gyy - 5 - fl * 0.3, gx - 2, gyy - 2, gx, gyy)
        ctx.curve_to(gx + 2, gyy - 2, gx + 5, gyy - 5 - fl * 0.3, gx + 11, gyy - fl)
        ctx.stroke()
    wood0, wood1 = (0.62, 0.40, 0.30), (0.34, 0.22, 0.24)
    ground(ctx, W, H, gy, wood0, wood1)
    ctx.save()
    ctx.translate(-cam_x * 0.9, 0)
    for k in range(-2, 20):
        y = gy + (k + 1) ** 1.35 * 9 if k >= 0 else gy
        box(ctx, -40 - 200, y, W + 1000, 2.5, dk(wood1, 0.55), 0.5)
    for k in range(-6, 16):
        x = k * 64
        box(ctx, x, gy, 2.5, H - gy, dk(wood1, 0.5), 0.28)
    ctx.restore()
    box(ctx, 0, gy - 112, W, 8, lt(wood0, 0.1))
    box(ctx, 0, gy - 104, W, 3, dk(wood0, 0.45), 0.4)
    ctx.save()
    ctx.translate(-cam_x * 0.5, 0)
    for k in range(-2, 12):
        x = k * 84
        box(ctx, x, gy - 112, 9, 112, wood0, 1, 3)
        box(ctx, x + 6, gy - 112, 3, 112, dk(wood0, 0.4), 0.8)
        glow(ctx, x + 4, gy - 112, 7, L["rim"], 0.22)
    for x, ph in ((26, 0.0), (700, 1.6)):
        box(ctx, x - 5, gy - 330, 10, 330, dk(wood0, 0.3), 1, 4)
        fl = 0.9 + 0.1 * math.sin(t * 5 + ph)
        glow(ctx, x, gy - 338, 90, (1.0, 0.78, 0.44), 0.36 * fl)
        ell(ctx, x, gy - 338, 14, 14, (1.0, 0.90, 0.62))
    ctx.restore()
    center_calm(ctx, W, gy, 0.07)


@scene("tropical_high_sun")
def tropical_forest_trail(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Jalur tanah di hutan tropis: kanopi berlapis, palem bergoyang, sinar matahari, kupu-kupu."""
    sky(ctx, W, gy, L, top=(0.08, 0.50, 0.58), bot=(0.70, 0.90, 0.70))
    for k, (base, a, c0, c1) in enumerate(((gy - 300, 80, (0.30, 0.70, 0.62), (0.10, 0.42, 0.44)),
                                           (gy - 210, 70, (0.12, 0.56, 0.46), (0.06, 0.34, 0.36)),
                                           (gy - 120, 60, (0.08, 0.42, 0.34), (0.04, 0.26, 0.28)))):
        ridge(ctx, W, base, a, c0, c1, off=cam_x * (0.08 + 0.1 * k), fr=0.013 + 0.004 * k, ph=k * 2.1, bot=gy)
    for i in range(7):
        palm(ctx, i * 118 + 20 - cam_x * 0.22, gy - 48, 0.62, t, ph=i * 1.3, lean=(-1) ** i * 18, c=(0.10, 0.46, 0.38))
    rays(ctx, 60 - cam_x * 0.1, -20, gy, t, (1.0, 0.96, 0.70), 0.16, n=5, spread=120)
    ground(ctx, W, H, gy, (0.48, 0.34, 0.26), (0.26, 0.18, 0.20))
    ell(ctx, W * 0.5, gy + 4, 380, 38, (0.62, 0.46, 0.32), 0.6)
    for i in range(14):
        x = hv(i, 1) * W
        ell(ctx, x - cam_x * 0.95, gy + 14 + hv(i, 4) * (H - gy) * 0.5, 14 + 14 * hv(i, 2), 3, dk((0.48, 0.34, 0.26), 0.35), 0.5)
    for sx, flip in ((-30, 1), (W + 30, -1)):
        ctx.save()
        ctx.translate(sx - cam_x * 0.7 * flip * 0.2, 0)
        ctx.scale(flip, 1)
        palm(ctx, 20, gy + 40, 1.25, t, ph=flip, lean=34)
        for j in range(6):
            a0 = -0.2 - j * 0.3 + math.sin(t * 1.2 + j) * 0.04
            ctx.set_source_rgb(*mx((0.10, 0.58, 0.36), SH, 0.14 * (j % 3)))
            ctx.move_to(40, gy + 30)
            ctx.curve_to(40 + math.cos(a0) * 70, gy - 30 - j * 14, 40 + math.cos(a0) * 130, gy - 40 - j * 20, 40 + math.cos(a0) * 150, gy + 14)
            ctx.curve_to(40 + math.cos(a0) * 120, gy - 18 - j * 12, 40 + math.cos(a0) * 60, gy - 6 - j * 10, 52, gy + 30)
            ctx.fill()
        ctx.restore()
    for i in range(5):
        bx = (hv(i, 8) * W + math.sin(t * 0.7 + i) * 60 + t * 12 * (1 if i % 2 else -1)) % W
        by = gy - 180 - hv(i, 9) * 260 + math.sin(t * 2.1 + i * 2) * 14
        f = abs(math.sin(t * 9 + i)) * 0.8 + 0.2
        cc = ((1.0, 0.72, 0.30), (0.50, 0.80, 1.0))[i % 2]
        ell(ctx, bx - 4 * f, by, 5 * f, 6, cc, 0.9)
        ell(ctx, bx + 4 * f, by, 5 * f, 6, lt(cc, 0.2), 0.9)
    center_calm(ctx, W, gy, 0.08)


@scene("golden_dawn")
def mountain_summit_dawn(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Puncak gunung saat fajar: lautan awan, deretan puncak bersalju, matahari terbit."""
    sky(ctx, W, gy, L)
    sun_disc(ctx, 360 - cam_x * 0.02, gy - 330, 66, L)
    stars(ctx, W, gy * 0.35, t, 28, 4, 0.45)
    for k, (base, amp, c0, c1) in enumerate(((gy - 260, 150, (0.54, 0.54, 0.74), (0.34, 0.36, 0.60)),
                                             (gy - 170, 140, (0.36, 0.38, 0.62), (0.20, 0.24, 0.46)),
                                             (gy - 80, 110, (0.20, 0.24, 0.42), (0.10, 0.14, 0.30)))):
        pts = ridge(ctx, W, base, amp, c0, c1, off=cam_x * (0.06 + 0.12 * k), fr=0.007 + 0.002 * k, ph=k * 1.7, bot=gy, sharp=True, step=8)
        if k < 2:
            top = sorted(pts, key=lambda q: q[1])[:6]
            for q in top:
                poly(ctx, [(q[0] - 24, q[1] + 28), (q[0], q[1] - 1), (q[0] + 24, q[1] + 28), (q[0] + 4, q[1] + 18), (q[0] - 8, q[1] + 24)],
                     (0.94, 0.90, 0.94), 0.85)
    for i in range(3):
        cx = ((i * 330 + t * (9 + 5 * i) - cam_x * (0.16 + 0.05 * i)) % (W + 500)) - 250
        for j in range(5):
            ell(ctx, cx + j * 52, gy - 120 + i * 34 - j % 2 * 12, 120 + 20 * j % 3, 26, lt(L["sky_bot"], 0.55 + 0.1 * i), 0.55)
    ground(ctx, W, H, gy, (0.46, 0.40, 0.46), (0.22, 0.20, 0.30))
    for sx in (-20, 640):
        poly(ctx, [(sx, gy + 10), (sx + 30, gy - 70), (sx + 60, gy - 40), (sx + 110, gy - 98), (sx + 140, gy + 10)], (0.34, 0.30, 0.40))
        poly(ctx, [(sx + 70, gy - 40), (sx + 110, gy - 98), (sx + 140, gy + 10), (sx + 100, gy + 10)], (0.26, 0.24, 0.34))
    for i in range(10):
        ell(ctx, hv(i, 2) * W, gy + 22 + hv(i, 3) * 170, 20 + 26 * hv(i, 4), 5 + 3 * hv(i, 5), (0.34, 0.30, 0.40), 0.7)
    box(ctx, 650, gy - 120, 3, 120, (0.32, 0.22, 0.22))
    sw = math.sin(t * 2.2)
    poly(ctx, [(653, gy - 120), (700 + sw * 6, gy - 108 + sw * 3), (653, gy - 92)], (0.92, 0.46, 0.38))
    center_calm(ctx, W, gy, 0.06)


@scene("starlit_clarity")
def desert_dunes_night(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Gurun berpasir di malam berbintang: bulan besar, bukit pasir, kaktus, api unggun kecil."""
    sky(ctx, W, gy, L, top=(0.03, 0.05, 0.16), bot=(0.16, 0.22, 0.42))
    stars(ctx, W, gy * 0.7, t, 90, 9)
    moon(ctx, 520 - cam_x * 0.02, gy - 560, 62)
    for k, (base, amp, c0, c1) in enumerate(((gy - 150, 70, (0.36, 0.34, 0.56), (0.20, 0.22, 0.42)),
                                             (gy - 90, 60, (0.50, 0.38, 0.52), (0.28, 0.24, 0.40)),
                                             (gy - 30, 46, (0.64, 0.44, 0.46), (0.36, 0.26, 0.36)))):
        ridge(ctx, W, base, amp, c0, c1, off=cam_x * (0.08 + 0.12 * k), fr=0.006 + 0.002 * k, ph=k * 2.6, bot=gy + 4)
    ground(ctx, W, H, gy, (0.58, 0.40, 0.42), (0.26, 0.20, 0.32))
    for i in range(16):
        y = gy + 14 + i * i * 1.6
        box(ctx, -20, y, W + 40, 2, lt((0.58, 0.40, 0.42), 0.2), 0.12 + 0.02 * (i % 3))
    for x, s in ((60, 1.0), (665, 1.3), (610, 0.7)):
        xx = x - cam_x * 0.5 * s
        g = (0.10, 0.44, 0.38)
        ell(ctx, xx, gy + 6, 34 * s, 5 * s, SH, 0.3)
        box(ctx, xx - 9 * s, gy - 160 * s, 18 * s, 164 * s, g, 1, 9 * s)
        box(ctx, xx + 3 * s, gy - 160 * s, 6 * s, 164 * s, lt(g, 0.18), 0.6, 3 * s)
        box(ctx, xx - 40 * s, gy - 100 * s, 12 * s, 56 * s, g, 1, 6 * s)
        box(ctx, xx - 40 * s, gy - 52 * s, 36 * s, 11 * s, g, 1, 5 * s)
        box(ctx, xx + 28 * s, gy - 120 * s, 12 * s, 56 * s, g, 1, 6 * s)
        box(ctx, xx + 6 * s, gy - 70 * s, 34 * s, 11 * s, g, 1, 5 * s)
    fx, fy = 640, gy + 70
    fl = 0.85 + 0.15 * math.sin(t * 9) + 0.08 * math.sin(t * 13.7)
    glow(ctx, fx, fy - 10, 190, (1.0, 0.62, 0.30), 0.34 * fl)
    box(ctx, fx - 26, fy + 2, 52, 8, (0.30, 0.20, 0.20), 1, 4)
    for j in range(3):
        h = (34 + 10 * math.sin(t * 8 + j * 2)) * (1 - abs(j - 1) * 0.25)
        poly(ctx, [(fx - 14 + j * 14, fy + 2), (fx - 10 + j * 14, fy - h), (fx - 2 + j * 14, fy + 2)], mx((1.0, 0.66, 0.28), (1.0, 0.9, 0.5), j * 0.3))
    for i in range(4):
        u = (t * 0.25 + i * 0.25) % 1.0
        ell(ctx, fx + math.sin(u * 6 + i) * 10, fy - 30 - u * 90, 2, 2, (1.0, 0.8, 0.4), 1 - u)
    center_calm(ctx, W, gy, 0.05)


@scene("winter_pale")
def snowy_village_square(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Alun-alun desa bersalju: rumah berjendela hangat, cerobong berasap, pinus bersalju, lampu jalan."""
    sky(ctx, W, gy, L)
    ridge(ctx, W, gy - 280, 80, (0.78, 0.84, 0.94), (0.58, 0.66, 0.82), off=cam_x * 0.07, fr=0.008, ph=1.0, bot=gy - 100)
    for i in range(7):
        pine(ctx, 40 + i * 112 - cam_x * 0.12, gy - 120, 0.62, (0.18, 0.40, 0.42), snow=True, t=t, ph=i)
    houses = ((-20, 190, 250, (0.72, 0.38, 0.38)), (170, 160, 170, (0.40, 0.52, 0.74)), (500, 230, 230, (0.84, 0.64, 0.42)))
    for x, w, h, c in houses:
        xx = x - cam_x * 0.3
        bw = w
        by = gy - 100 - h
        box(ctx, xx, by + 60, bw, h - 60, c)
        poly(ctx, [(xx - 18, by + 70), (xx + bw / 2, by - 20), (xx + bw + 18, by + 70)], dk(c, 0.45))
        poly(ctx, [(xx - 18, by + 70), (xx + bw / 2, by - 20), (xx + bw + 18, by + 70), (xx + bw + 8, by + 62), (xx + bw / 2, by - 8), (xx + 2, by + 62)], (0.95, 0.97, 1.0))
        box(ctx, xx + bw * 0.7, by - 16, 22, 48, dk(c, 0.5))
        steam(ctx, xx + bw * 0.7 + 11, by - 16, t + x * 0.01, c=(0.9, 0.92, 1.0), a=0.45, n=4, h=90)
        for j in range(2):
            wx, wy = xx + 24 + j * (bw - 70), by + 100
            fl = 0.9 + 0.1 * math.sin(t * 3 + j + x)
            glow(ctx, wx + 14, wy + 18, 56, (1.0, 0.76, 0.40), 0.3 * fl)
            box(ctx, wx, wy, 28, 36, (1.0, 0.82, 0.48), 1, 3)
            box(ctx, wx - 3, wy + 36, 34, 5, (0.95, 0.97, 1.0), 1, 2)
    ground(ctx, W, H, gy - 100, (0.90, 0.94, 1.0), (0.62, 0.70, 0.86))
    ell(ctx, 360, gy + 20, 360, 60, (0.96, 0.98, 1.0), 0.5)
    ell(ctx, 360, gy + 150, 300, 80, (0.72, 0.80, 0.94), 0.35)
    for x, ph in ((52, 0.0), (672, 2.0)):
        box(ctx, x - 4, gy - 250, 8, 250, (0.20, 0.22, 0.34), 1, 3)
        fl = 0.92 + 0.08 * math.sin(t * 4 + ph)
        glow(ctx, x, gy - 256, 130, (1.0, 0.82, 0.50), 0.34 * fl)
        box(ctx, x - 12, gy - 280, 24, 30, (1.0, 0.88, 0.58), 1, 6)
        poly(ctx, [(x - 16, gy - 280), (x, gy - 296), (x + 16, gy - 280)], (0.20, 0.22, 0.34))
        contact(ctx, x, gy + 4, 30, 0.2)
    for i in range(46):
        u = (t * (0.08 + hv(i, 1) * 0.06) + hv(i, 2)) % 1.0
        x = (hv(i, 3) * W + math.sin(t * 0.7 + i) * 14) % W
        r = 1.6 + hv(i, 4) * 2.2
        ell(ctx, x, u * H, r, r, (1, 1, 1), 0.75)
    center_calm(ctx, W, gy, 0.06, (0.35, 0.42, 0.62))


@scene("bright_noon")
def underwater_coral_reef(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Terumbu karang bawah laut: sinar cahaya, rumput laut bergoyang, ikan bergerombol, gelembung."""
    p = cairo.LinearGradient(0, 0, 0, H)
    for s, c in ((0, (0.10, 0.62, 0.74)), (0.45, (0.04, 0.38, 0.56)), (1, (0.02, 0.14, 0.32))):
        p.add_color_stop_rgb(s, *c)
    ctx.set_source(p)
    ctx.rectangle(0, 0, W, H)
    ctx.fill()
    rays(ctx, -40 - cam_x * 0.05, -20, gy, t, (0.72, 0.96, 1.0), 0.16, n=6, spread=130, wid=60)
    ridge(ctx, W, gy - 150, 60, (0.06, 0.34, 0.54), (0.03, 0.20, 0.40), off=cam_x * 0.08, fr=0.01, ph=2.0, bot=gy)
    cols = ((1.0, 0.45, 0.46), (0.98, 0.70, 0.30), (0.62, 0.40, 0.84), (0.30, 0.82, 0.76))
    ground(ctx, W, H, gy - 30, (0.74, 0.66, 0.60), (0.34, 0.30, 0.40))
    ell(ctx, 360, gy + 10, 400, 46, (0.84, 0.76, 0.66), 0.5)
    for i, x in enumerate((20, 80, 150, 600, 665, 710)):
        xx = x - cam_x * 0.45
        c = cols[i % 4]
        s = 0.8 + 0.5 * hv(i, 1)
        if i % 2 == 0:
            for j in range(5):
                a = -math.pi / 2 + (j - 2) * 0.42
                ex, ey = xx + math.cos(a) * 110 * s, gy - 10 + math.sin(a) * 150 * s
                ctx.set_source_rgb(*mx(c, SH, 0.12 * (j % 2)))
                ctx.move_to(xx - 12, gy + 6)
                ctx.curve_to(xx + math.cos(a) * 40 * s - 10, gy - 70 * s, ex - 10, ey + 40, ex, ey)
                ctx.curve_to(ex + 10, ey + 40, xx + math.cos(a) * 40 * s + 14, gy - 70 * s, xx + 12, gy + 6)
                ctx.fill()
                glow(ctx, ex, ey, 14, lt(c, 0.5), 0.5)
        else:
            ell(ctx, xx, gy - 24 * s, 56 * s, 38 * s, c)
            ell(ctx, xx - 12 * s, gy - 34 * s, 36 * s, 22 * s, lt(c, 0.25), 0.7)
            for j in range(7):
                ell(ctx, xx - 36 * s + j * 12 * s, gy - 42 * s + (j % 2) * 8 * s, 5 * s, 5 * s, dk(c, 0.3), 0.8)
    for i, x in enumerate((40, 110, 640, 700)):
        for j in range(3):
            xx = x + j * 14 - cam_x * 0.4
            sw = math.sin(t * 1.2 + i + j * 0.8) * 16
            ctx.set_source_rgb(*mx((0.12, 0.62, 0.40), SH, 0.12 * j))
            ctx.move_to(xx - 5, gy + 6)
            ctx.curve_to(xx - 12 + sw * 0.5, gy - 80, xx + 10 + sw, gy - 160, xx + sw * 1.4, gy - 230 - 40 * j)
            ctx.curve_to(xx + 12 + sw, gy - 150, xx + 14 + sw * 0.5, gy - 80, xx + 5, gy + 6)
            ctx.fill()
    for i in range(3):
        u = (t * (0.06 + 0.02 * i) + i * 0.33) % 1.0
        fx = -90 + u * (W + 180)
        fx = fx if i % 2 == 0 else W - fx
        for j in range(8):
            x = fx + (j % 4) * 22 * (1 if i % 2 == 0 else -1) - 30
            y = gy - 520 + i * 110 + (j // 4) * 20 + math.sin(t * 2 + j) * 6
            f = 1 if i % 2 == 0 else -1
            c = ((1.0, 0.72, 0.34), (0.56, 0.88, 1.0), (1.0, 0.56, 0.62))[i]
            ell(ctx, x, y, 11, 5.5, c)
            poly(ctx, [(x - 9 * f, y), (x - 18 * f, y - 5 + math.sin(t * 9 + j) * 2), (x - 18 * f, y + 5)], dk(c, 0.15))
            ell(ctx, x + 4 * f, y - 1.5, 1.5, 1.5, SH)
    for i in range(22):
        u = (t * (0.07 + hv(i, 1) * 0.05) + hv(i, 2)) % 1.0
        x = hv(i, 3) * W + math.sin(u * 9 + i) * 10
        ell(ctx, x, gy - u * (gy + 40), 3 + 4 * hv(i, 5), 3 + 4 * hv(i, 5), (0.82, 0.97, 1.0), 0.35 * (1 - u * 0.5))
    center_calm(ctx, W, gy, 0.07)


@scene("rainy_dusk")
def rainy_bus_stop_night(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Halte bus malam hujan: lampu jalan, genangan memantulkan lampu, mobil lewat, hujan tipis."""
    sky(ctx, W, gy, L)
    wb.draw_city_skyline_layer(ctx, 0, gy - 520, W, 520 - 40, seed=5, lit_rgb=(1.0, 0.82, 0.50))
    box(ctx, 0, gy - 40, W, 60, (0.10, 0.12, 0.22))
    ground(ctx, W, H, gy, (0.16, 0.18, 0.30), (0.08, 0.09, 0.18))
    ground_sh = (0.12, 0.14, 0.26)
    box(ctx, 0, gy + 90, W, 8, (0.86, 0.80, 0.62), 0.45)
    for k in range(8):
        box(ctx, k * 110 - 20 + (t * 0) , gy + 160, 66, 8, (0.86, 0.84, 0.76), 0.35)
    cx0 = ((t * 120) % (W + 600)) - 300
    box(ctx, cx0, gy + 24, 170, 46, (0.30, 0.34, 0.52), 1, 16)
    box(ctx, cx0 + 36, gy + 6, 94, 30, (0.38, 0.44, 0.62), 1, 12)
    glow(ctx, cx0 + 176, gy + 52, 110, (1.0, 0.92, 0.62), 0.42)
    ell(ctx, cx0 + 166, gy + 50, 8, 6, (1.0, 0.96, 0.78))
    ell(ctx, cx0 + 4, gy + 50, 7, 5, (1.0, 0.36, 0.32))
    ctx.save()
    ctx.translate(-cam_x * 0.6, 0)
    sx = 20
    box(ctx, sx, gy - 270, 6, 270, (0.18, 0.22, 0.34))
    box(ctx, sx + 168, gy - 270, 6, 270, (0.18, 0.22, 0.34))
    box(ctx, sx - 12, gy - 290, 200, 22, (0.24, 0.30, 0.46), 1, 8)
    box(ctx, sx + 6, gy - 268, 162, 200, (0.50, 0.70, 0.82), 0.16)
    box(ctx, sx + 6, gy - 268, 162, 200, (1.0, 0.86, 0.60), 0.08)
    box(ctx, sx + 20, gy - 120, 134, 10, (0.30, 0.38, 0.54), 1, 4)
    fl = 0.94 + 0.06 * math.sin(t * 7)
    box(ctx, sx + 30, gy - 262, 110, 10, (1.0, 0.92, 0.70), fl, 5)
    glow(ctx, sx + 85, gy - 252, 140, (1.0, 0.88, 0.62), 0.28 * fl)
    box(ctx, sx + 200, gy - 340, 12, 340, (0.22, 0.26, 0.40), 1, 5)
    box(ctx, sx + 178, gy - 380, 56, 44, (0.20, 0.44, 0.62), 1, 8)
    box(ctx, sx + 188, gy - 368, 36, 6, (0.9, 0.94, 1.0), 0.9, 3)
    box(ctx, sx + 188, gy - 354, 24, 6, (0.9, 0.94, 1.0), 0.6, 3)
    ctx.restore()
    lx = 664 - cam_x * 0.7
    box(ctx, lx - 5, gy - 380, 10, 380, (0.16, 0.19, 0.30), 1, 4)
    box(ctx, lx - 52, gy - 392, 62, 8, (0.16, 0.19, 0.30), 1, 4)
    fl = 0.95 + 0.05 * math.sin(t * 11) * (1 if int(t * 2) % 7 else 3)
    glow(ctx, lx - 44, gy - 380, 200, (1.0, 0.86, 0.56), 0.36 * fl)
    ell(ctx, lx - 44, gy - 384, 16, 6, (1.0, 0.94, 0.72))
    for dx, a in ((-44, 0.34), (-44, 0.2)):
        ell(ctx, lx + dx, gy + 120, 24, 120, (1.0, 0.86, 0.56), a * 0.5)
    ell(ctx, 360, gy + 120, 300, 40, (0.30, 0.40, 0.62), 0.25)
    for i in range(5):
        u = (t * 0.6 + hv(i, 1)) % 1.0
        r = u * 22
        ctx.set_source_rgba(0.8, 0.9, 1.0, 0.35 * (1 - u))
        ctx.set_line_width(1.2)
        ctx.save()
        ctx.translate(100 + i * 125, gy + 200 + (i % 3) * 40)
        ctx.scale(1, 0.25)
        ctx.arc(0, 0, r, 0, TAU)
        ctx.restore()
        ctx.stroke()
    wb.draw_weather_atmosphere(ctx, W, H, gy, t, "drizzle_mist")
    center_calm(ctx, W, gy, 0.06)


@scene("cafe_warm_night")
def night_market_stalls(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Pasar malam: deretan lapak beratap kain, lampu bohlam, lampion, uap makanan, siluet pengunjung."""
    sky(ctx, W, gy, L, top=(0.07, 0.06, 0.20), bot=(0.30, 0.18, 0.34))
    for i in range(9):
        bx = i * 86 - cam_x * 0.08
        bh = 200 + 90 * hv(i, 1)
        box(ctx, bx, gy - 100 - bh, 80, bh + 100, mx((0.16, 0.14, 0.34), (0.22, 0.14, 0.30), hv(i, 2)))
        for j in range(int(bh // 44)):
            if hv(i, j + 5) > 0.45:
                box(ctx, bx + 12 + (j % 2) * 30, gy - 100 - bh + 16 + j * 40, 14, 18, (1.0, 0.80, 0.46), 0.7, 2)
    ground(ctx, W, H, gy - 20, (0.30, 0.22, 0.34), (0.14, 0.11, 0.22))
    for i in range(7):
        figure(ctx, ((i * 140 + t * (10 + i * 2) * (1 if i % 2 else -1) - cam_x * 0.4) % (W + 160)) - 40, gy - 4, 0.62 + 0.04 * (i % 3),
               mx((0.20, 0.16, 0.30), (0.30, 0.18, 0.28), hv(i, 2)), t, i, 0.88, speed=1)
    awn = ((0.88, 0.34, 0.38), (0.96, 0.72, 0.34), (0.30, 0.66, 0.74))
    for k, (x0, w) in enumerate(((-30, 190), (560, 200))):
        xx = x0 - cam_x * 0.25
        c = awn[k]
        box(ctx, xx + 8, gy - 250, 6, 250, (0.34, 0.24, 0.26))
        box(ctx, xx + w - 14, gy - 250, 6, 250, (0.34, 0.24, 0.26))
        for j in range(8):
            poly(ctx, [(xx + j * w / 8, gy - 276), (xx + (j + 1) * w / 8, gy - 276), (xx + (j + 1) * w / 8, gy - 234 + 4 * math.sin(t * 1.4 + j)),
                       (xx + (j + 0.5) * w / 8, gy - 224), (xx + j * w / 8, gy - 234 - 4 * math.sin(t * 1.4 + j))], c if j % 2 == 0 else lt(c, 0.7), 1.0)
        box(ctx, xx, gy - 100, w, 100, mx((0.40, 0.26, 0.26), SH, 0.2), 1, 6)
        box(ctx, xx - 6, gy - 108, w + 12, 12, (0.62, 0.42, 0.32), 1, 6)
        for j in range(5):
            ell(ctx, xx + 26 + j * 34, gy - 124, 13, 15, mx(c, (1, 0.9, 0.6), 0.2 * (j % 3)))
        steam(ctx, xx + w / 2, gy - 120, t + k, a=0.4, n=4, h=100)
        glow(ctx, xx + w / 2, gy - 190, 150, (1.0, 0.82, 0.50), 0.30)
    for j in range(2):
        yy = gy - 340 + j * 22
        for k in range(15):
            x = k * 52 + 10
            sag = math.sin(k / 14 * math.pi) * 24
            fl = 0.7 + 0.3 * math.sin(t * 5 + k * 1.7 + j)
            glow(ctx, x, yy + sag, 26, (1.0, 0.82, 0.46), 0.42 * fl)
            ell(ctx, x, yy + sag, 4, 5, (1.0, 0.94, 0.7))
    for x, ph in ((140, 0.0), (578, 1.1), (360, 2.2)):
        lantern(ctx, x - cam_x * 0.1, gy - 460, 1.2, (0.92, 0.32, 0.30), t, ph, drop=70)
    center_calm(ctx, W, gy, 0.10)


@scene("golden_hour")
def farm_field_golden_hour(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Ladang saat jam emas: lumbung merah, kincir angin berputar, barisan tanaman, pagar, burung."""
    sky(ctx, W, gy, L)
    sun_disc(ctx, 130 - cam_x * 0.03, gy - 250, 48, L)
    wb.draw_layered_clouds(ctx, W, H, gy, t=t, tint_rgb=L["rim"], alpha=0.30, cam_x=cam_x)
    ridge(ctx, W, gy - 190, 50, (0.50, 0.56, 0.50), (0.34, 0.44, 0.44), off=cam_x * 0.06, fr=0.007, ph=0.5, bot=gy - 80)
    ridge(ctx, W, gy - 130, 40, (0.48, 0.58, 0.34), (0.30, 0.42, 0.30), off=cam_x * 0.12, fr=0.009, ph=1.6, bot=gy - 40)
    bx = 520 - cam_x * 0.15
    box(ctx, bx, gy - 220, 170, 130, (0.74, 0.28, 0.30))
    poly(ctx, [(bx - 12, gy - 216), (bx + 40, gy - 276), (bx + 130, gy - 276), (bx + 182, gy - 216)], (0.46, 0.20, 0.28))
    box(ctx, bx + 58, gy - 180, 54, 90, (0.92, 0.88, 0.80), 1, 3)
    poly(ctx, [(bx + 58, gy - 180), (bx + 112, gy - 90), (bx + 58, gy - 90), (bx + 112, gy - 180)], (0.74, 0.28, 0.30), 0.9)
    box(ctx, bx + 128, gy - 360, 14, 140, (0.58, 0.48, 0.44))
    wx, wy = 60 - cam_x * 0.2, gy - 300
    poly(ctx, [(wx - 18, gy - 100), (wx + 18, gy - 100), (wx + 8, wy), (wx - 8, wy)], (0.84, 0.76, 0.66))
    for i in range(4):
        a = t * 0.5 + i * math.pi / 2
        poly(ctx, [(wx, wy), (wx + math.cos(a) * 96 - math.sin(a) * 8, wy + math.sin(a) * 96 + math.cos(a) * 8),
                   (wx + math.cos(a) * 96 + math.sin(a) * 8, wy + math.sin(a) * 96 - math.cos(a) * 8)], (0.94, 0.90, 0.84))
    ell(ctx, wx, wy, 9, 9, (0.50, 0.38, 0.34))
    ground(ctx, W, H, gy - 90, (0.72, 0.72, 0.30), (0.36, 0.40, 0.26))
    for k in range(14):
        u = k / 13.0
        y = gy - 80 + u * u * 220
        ctx.set_source_rgba(0.90, 0.78, 0.32, 0.5 + 0.2 * (k % 2))
        ctx.move_to(-40, y)
        for x in range(-40, W + 60, 40):
            ctx.line_to(x, y + math.sin(t * 1.1 + x * 0.02 + k) * 1.5 * (1 + u))
        ctx.line_to(W + 40, y + 6 + 8 * u)
        ctx.line_to(-40, y + 6 + 8 * u)
        ctx.close_path()
        ctx.fill()
    ground(ctx, W, H, gy + 10, (0.58, 0.50, 0.32), (0.30, 0.24, 0.26))
    ell(ctx, 360, gy + 16, 380, 20, (0.70, 0.60, 0.38), 0.6)
    for x in range(-20, W + 40, 90):
        xx = x - cam_x * 0.4
        box(ctx, xx, gy - 80, 8, 84, (0.56, 0.40, 0.30), 1, 3)
    box(ctx, 0, gy - 64, W, 6, (0.62, 0.46, 0.34), 1, 3)
    box(ctx, 0, gy - 34, W, 6, (0.62, 0.46, 0.34), 1, 3)
    for hx, hy2 in ((90, gy + 96), (640, gy + 130)):
        ell(ctx, hx, hy2 + 28, 52, 8, SH, 0.28)
        box(ctx, hx - 44, hy2 - 24, 88, 50, (0.90, 0.74, 0.34), 1, 20)
        ell(ctx, hx, hy2 - 24, 44, 14, lt((0.90, 0.74, 0.34), 0.3))
    for i in range(5):
        x = (80 + i * 140 + t * (22 + i * 4)) % (W + 120) - 60
        y = gy - 480 + i * 22 + math.sin(t * 1.3 + i) * 8
        f = math.sin(t * 6 + i) * 5
        ctx.set_source_rgba(0.14, 0.14, 0.26, 0.7)
        ctx.set_line_width(2.2)
        ctx.move_to(x - 9, y - f)
        qc(ctx, x - 3, y - 4, x, y)
        qc(ctx, x + 3, y - 4, x + 9, y - f)
        ctx.stroke()
    center_calm(ctx, W, gy, 0.05)


@scene("warm_afternoon")
def park_playground(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Taman bermain: ayunan bergoyang, perosotan, jungkat-jungkit, bak pasir, pepohonan rindang."""
    sky(ctx, W, gy, L)
    wb.draw_layered_clouds(ctx, W, H, gy, t=t, tint_rgb=(1.0, 0.98, 0.94), alpha=0.5, cam_x=cam_x)
    ridge(ctx, W, gy - 200, 50, (0.40, 0.70, 0.54), (0.22, 0.52, 0.44), off=cam_x * 0.07, fr=0.008, ph=2.0, bot=gy - 40)
    for i, x in enumerate((20, 190, 520, 680)):
        wb.draw_kurzgesagt_tree(ctx, x - cam_x * 0.18, gy - 40, 0.78 + 0.16 * (i % 2))
    ground(ctx, W, H, gy - 40, (0.46, 0.76, 0.40), (0.20, 0.46, 0.34))
    ell(ctx, 360, gy + 20, 420, 36, (0.64, 0.86, 0.50), 0.4)
    ell(ctx, 360, gy + 150, 360, 50, (0.74, 0.60, 0.40), 0.55)
    c1, c2, c3 = (0.92, 0.38, 0.40), (0.98, 0.78, 0.30), (0.30, 0.66, 0.80)
    sx = 40 - cam_x * 0.6
    box(ctx, sx, gy - 250, 10, 250, c3, 1, 4)
    box(ctx, sx + 190, gy - 250, 10, 250, c3, 1, 4)
    box(ctx, sx - 10, gy - 260, 220, 12, dk(c3, 0.2), 1, 6)
    for j, off in enumerate((50, 130)):
        a = math.sin(t * 1.5 + j * 0.6) * 0.28
        ctx.save()
        ctx.translate(sx + off, gy - 254)
        ctx.rotate(a)
        ctx.set_source_rgba(0.9, 0.9, 0.92, 0.7)
        ctx.set_line_width(2)
        ctx.move_to(-14, 0); ctx.line_to(-14, 150); ctx.move_to(14, 0); ctx.line_to(14, 150); ctx.stroke()
        box(ctx, -26, 148, 52, 9, c1 if j == 0 else c2, 1, 4)
        ctx.restore()
    cx = 590 - cam_x * 0.6
    poly(ctx, [(cx - 40, gy - 200), (cx - 10, gy - 200), (cx + 130, gy), (cx + 90, gy)], c1)
    poly(ctx, [(cx - 10, gy - 200), (cx + 4, gy - 200), (cx + 150, gy), (cx + 130, gy)], dk(c1, 0.3))
    box(ctx, cx - 56, gy - 214, 60, 10, c2, 1, 5)
    box(ctx, cx - 50, gy - 204, 8, 204, c3, 1, 3)
    for k in range(6):
        box(ctx, cx - 50, gy - 190 + k * 30, 40, 5, lt(c3, 0.3), 1, 2)
    tilt = math.sin(t * 1.2) * 0.14
    ctx.save()
    ctx.translate(250 - cam_x * 0.5, gy - 30)
    ctx.rotate(tilt)
    box(ctx, -110, -9, 220, 12, c2, 1, 6)
    box(ctx, -108, -9, 40, 5, lt(c2, 0.4), 0.8, 3)
    ctx.restore()
    poly(ctx, [(240 - cam_x * 0.5, gy - 30), (226 - cam_x * 0.5, gy), (254 - cam_x * 0.5, gy)], dk(c3, 0.3))
    for i in range(6):
        bx = (hv(i, 1) * W + t * 20) % W
        by = gy - 380 - 80 * hv(i, 3) + math.sin(t * 1.4 + i) * 12
        ell(ctx, bx, by, 7, 9, (1.0, 0.55 + 0.1 * (i % 3), 0.5), 0.9)
        ctx.set_source_rgba(1, 1, 1, 0.6)
        ctx.set_line_width(1)
        ctx.move_to(bx, by + 9); ctx.line_to(bx, by + 34); ctx.stroke()
    center_calm(ctx, W, gy, 0.06)


@scene("purple_twilight")
def temple_courtyard_lanterns(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Halaman kuil senja: pagoda bertingkat, lampion merah bergoyang, lentera batu, kelopak jatuh."""
    sky(ctx, W, gy, L)
    stars(ctx, W, gy * 0.3, t, 26, 6, 0.5)
    moon(ctx, 560, gy - 700, 36, 0.8)
    ridge(ctx, W, gy - 250, 80, (0.30, 0.26, 0.50), (0.18, 0.18, 0.40), off=cam_x * 0.06, fr=0.008, ph=0.3, bot=gy - 100)
    px = 360 - cam_x * 0.12
    for k in range(4):
        w = 250 - k * 48
        y = gy - 130 - k * 100
        box(ctx, px - w / 2 + 16, y - 70, w - 32, 70, (0.70, 0.34, 0.34) if k % 2 == 0 else (0.62, 0.30, 0.34))
        for j in range(3 - (k > 1)):
            xx = px - w / 2 + 34 + j * (w - 68) / (2 - (k > 1) if k > 1 else 2) if True else 0
            glow(ctx, xx, y - 36, 26, (1.0, 0.78, 0.44), 0.35)
            box(ctx, xx - 7, y - 50, 14, 28, (1.0, 0.84, 0.50), 1, 3)
        poly(ctx, [(px - w / 2 - 34, y - 62), (px - w / 2 + 40, y - 92), (px + w / 2 - 40, y - 92), (px + w / 2 + 34, y - 62), (px + w / 2 + 12, y - 54), (px - w / 2 - 12, y - 54)], (0.26, 0.22, 0.42))
        poly(ctx, [(px - w / 2 - 34, y - 62), (px - w / 2 + 40, y - 92), (px + w / 2 - 40, y - 92), (px + w / 2 + 34, y - 62)], lt((0.26, 0.22, 0.42), 0.12), 0.5)
    poly(ctx, [(px - 10, gy - 560), (px, gy - 610), (px + 10, gy - 560)], (0.26, 0.22, 0.42))
    ground(ctx, W, H, gy, (0.56, 0.50, 0.58), (0.26, 0.22, 0.38))
    for k in range(10):
        y = gy + 10 + k * k * 4.2
        w = 360 + k * 54
        box(ctx, 360 - w / 2, y, w, 3, lt((0.56, 0.50, 0.58), 0.2), 0.25)
    poly(ctx, [(300, gy), (420, gy), (560, H), (160, H)], (0.70, 0.62, 0.66), 0.35)
    for x, s in ((60, 1.0), (665, 1.1)):
        xx = x - cam_x * 0.5
        box(ctx, xx - 16 * s, gy - 30 * s, 32 * s, 30 * s, (0.58, 0.54, 0.62), 1, 3)
        box(ctx, xx - 9 * s, gy - 100 * s, 18 * s, 72 * s, (0.62, 0.58, 0.66))
        box(ctx, xx - 20 * s, gy - 136 * s, 40 * s, 34 * s, (0.66, 0.62, 0.70), 1, 3)
        fl = 0.8 + 0.2 * math.sin(t * 4 + x)
        glow(ctx, xx, gy - 120 * s, 70 * s, (1.0, 0.78, 0.44), 0.4 * fl)
        box(ctx, xx - 9 * s, gy - 128 * s, 18 * s, 18 * s, (1.0, 0.86, 0.52), 1, 3)
        poly(ctx, [(xx - 28 * s, gy - 134 * s), (xx, gy - 164 * s), (xx + 28 * s, gy - 134 * s)], (0.52, 0.48, 0.58))
        contact(ctx, xx, gy + 2, 34 * s, 0.22)
    for i, x in enumerate((80, 220, 360, 500, 640)):
        lantern(ctx, x - cam_x * 0.2, gy - 520 + 14 * (i % 2), 1.0 + 0.2 * (i % 2), (0.92, 0.30, 0.32), t, i * 0.9, drop=90)
    for i in range(18):
        u = (t * (0.05 + hv(i, 1) * 0.03) + hv(i, 2)) % 1.0
        x = (hv(i, 3) * W + math.sin(u * 8 + i) * 30) % W
        ell(ctx, x, u * gy, 4, 2.4, (1.0, 0.72, 0.80), 0.8)
    center_calm(ctx, W, gy, 0.08)


@scene("pink_sunset")
def mosque_courtyard_dusk(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Halaman masjid senja (arsitektur hormat): kubah, menara, lengkung arkade, kolam, ubin geometris."""
    sky(ctx, W, gy, L)
    stars(ctx, W, gy * 0.25, t, 20, 12, 0.4)
    ell(ctx, 620, gy - 640, 22, 22, (0.96, 0.92, 0.80), 0.95)
    ell(ctx, 628, gy - 644, 20, 20, L["sky_top"], 1.0)
    stone = (0.88, 0.78, 0.66)
    dome_c = (0.20, 0.60, 0.64)
    mx0 = 360 - cam_x * 0.1
    box(ctx, mx0 - 150, gy - 300, 300, 200, stone)
    box(ctx, mx0 - 150, gy - 300, 300, 200, SH, 0.12)
    ctx.save()
    ctx.translate(mx0, gy - 300)
    ctx.scale(1, 1.0)
    p = cairo.RadialGradient(-30, -80, 10, 0, -50, 140)
    p.add_color_stop_rgb(0, *lt(dome_c, 0.3))
    p.add_color_stop_rgb(1, *dk(dome_c, 0.25))
    ctx.set_source(p)
    ctx.move_to(-130, 0)
    ctx.curve_to(-130, -150, -60, -190, 0, -200)
    ctx.curve_to(60, -190, 130, -150, 130, 0)
    ctx.close_path()
    ctx.fill()
    ctx.restore()
    box(ctx, mx0 - 3, gy - 520, 6, 26, (0.96, 0.82, 0.46))
    ell(ctx, mx0, gy - 528, 8, 8, (0.96, 0.82, 0.46))
    for sgn in (-1, 1):
        tx = mx0 + sgn * 210
        box(ctx, tx - 22, gy - 480, 44, 380, stone)
        box(ctx, tx + 4 * sgn - 4, gy - 480, 18, 380, SH, 0.12)
        box(ctx, tx - 30, gy - 400, 60, 12, lt(stone, 0.2), 1, 4)
        poly(ctx, [(tx - 28, gy - 480), (tx, gy - 580), (tx + 28, gy - 480)], dome_c)
        for j in range(3):
            box(ctx, tx - 5, gy - 440 + j * 90, 10, 30, (1.0, 0.82, 0.50), 1, 5)
    for j in range(4):
        ax = mx0 - 110 + j * 74
        ctx.set_source_rgb(*dk(stone, 0.55))
        ctx.move_to(ax - 24, gy - 110)
        ctx.line_to(ax - 24, gy - 200)
        ctx.curve_to(ax - 24, gy - 250, ax + 24, gy - 250, ax + 24, gy - 200)
        ctx.line_to(ax + 24, gy - 110)
        ctx.close_path()
        ctx.fill()
        glow(ctx, ax, gy - 190, 40, (1.0, 0.78, 0.44), 0.32 + 0.05 * math.sin(t * 3 + j))
    ground(ctx, W, H, gy - 100, (0.80, 0.70, 0.62), (0.40, 0.32, 0.40))
    for r in range(11):
        for c in range(-1, 14):
            x = c * 64 + (r % 2) * 32
            y = gy + (r + 1) ** 1.5 * 8 if r else gy
            if (r + c) % 2 == 0:
                box(ctx, x - 20, y, 62, 14 + r * 2, dk((0.80, 0.70, 0.62), 0.12 + 0.01 * r), 0.35)
    pw = 240
    ell(ctx, 360, gy + 150, pw, 36, (0.34, 0.58, 0.68))
    ell(ctx, 330, gy + 146, pw * 0.7, 22, (0.50, 0.72, 0.80), 0.7)
    for i in range(4):
        u = (t * 0.2 + i / 4.0) % 1.0
        ctx.set_source_rgba(1, 1, 1, 0.35 * (1 - u))
        ctx.set_line_width(1.4)
        ctx.save()
        ctx.translate(360, gy + 150)
        ctx.scale(1, 0.18)
        ctx.arc(0, 0, 20 + u * 190, 0, TAU)
        ctx.restore()
        ctx.stroke()
    for i in range(7):
        x = (hv(i, 5) * W + t * (24 + 6 * i)) % (W + 80) - 40
        y = gy - 560 + hv(i, 7) * 120 + math.sin(t * 1.4 + i) * 6
        f = math.sin(t * 8 + i) * 4
        ctx.set_source_rgba(0.14, 0.12, 0.26, 0.7)
        ctx.set_line_width(2)
        ctx.move_to(x - 7, y - f); qc(ctx, x - 2, y - 3, x, y); qc(ctx, x + 2, y - 3, x + 7, y - f); ctx.stroke()
    center_calm(ctx, W, gy, 0.05)


@scene("misty_sunrise")
def riverside_rice_terraces(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Sawah terasering tepi sungai: undakan berair memantulkan langit, gunung berkabut, bangau, bambu."""
    sky(ctx, W, gy, L)
    sun_disc(ctx, 540 - cam_x * 0.02, gy - 440, 40, L, 0.8)
    ridge(ctx, W, gy - 350, 110, (0.52, 0.62, 0.70), (0.36, 0.52, 0.60), off=cam_x * 0.05, fr=0.006, ph=1.1, bot=gy - 140)
    ridge(ctx, W, gy - 280, 80, (0.36, 0.58, 0.50), (0.22, 0.46, 0.44), off=cam_x * 0.09, fr=0.008, ph=2.4, bot=gy - 100)
    for i in range(7):
        base = gy - 230 + i * 34
        pts = ridge(ctx, W, base, 14 + i * 2, mx((0.40, 0.70, 0.36), (0.80, 0.84, 0.46), i * 0.1), mx((0.20, 0.50, 0.34), SH, 0.1), off=cam_x * (0.1 + i * 0.03), fr=0.006 + i * 0.001, ph=i * 0.9, bot=base + 40)
        ridge(ctx, W, base + 22, 6, mx(L["sky_bot"], (0.5, 0.8, 0.8), 0.4), mx(L["sky_mid"], (0.4, 0.7, 0.6), 0.3), off=cam_x * (0.1 + i * 0.03), fr=0.006 + i * 0.001, ph=i * 0.9, bot=base + 36)
        ell(ctx, (hv(i, 4) * W + t * 2) % W, base + 28, 50, 2, lt(L["sky_bot"], 0.5), 0.4)
    ctx.save()
    ctx.translate(0, 0)
    for i in range(3):
        cx = ((i * 300 + t * (6 + i * 2) - cam_x * 0.1) % (W + 400)) - 200
        ell(ctx, cx, gy - 230 + i * 50, 200, 22, (0.96, 0.96, 1.0), 0.28)
    ctx.restore()
    ground(ctx, W, H, gy - 30, (0.36, 0.60, 0.64), (0.14, 0.34, 0.46))
    ell(ctx, 360, gy + 60, 400, 70, lt(L["sky_bot"], 0.3), 0.3)
    for i in range(6):
        x = (i * 150 + t * 14) % (W + 200) - 100
        ell(ctx, x, gy + 60 + i * 24, 70, 2.4, (1, 1, 1), 0.35)
    for i, x in enumerate((40, 90, 660, 700)):
        xx = x - cam_x * 0.6
        for j in range(3):
            h = 330 - 40 * j + 30 * hv(i, j)
            sw = math.sin(t * 0.9 + i + j) * 6
            ctx.set_source_rgb(*mx((0.40, 0.70, 0.34), SH, 0.15 * j))
            ctx.move_to(xx + j * 16 - 4, gy + 10)
            ctx.curve_to(xx + j * 16 - 3 + sw * 0.3, gy - h * 0.5, xx + j * 16 + sw * 0.8, gy - h * 0.8, xx + j * 16 + sw, gy - h)
            ctx.curve_to(xx + j * 16 + 4 + sw * 0.8, gy - h * 0.8, xx + j * 16 + 4 + sw * 0.3, gy - h * 0.5, xx + j * 16 + 4, gy + 10)
            ctx.fill()
            for q in range(4):
                ell(ctx, xx + j * 16 + 22 * (1 if q % 2 else -1) + sw * 0.6, gy - h + q * 28, 20, 4, (0.30, 0.64, 0.30), 0.9)
    ex, ey = 600 - cam_x * 0.3, gy + 36
    ell(ctx, ex, ey + 40, 30, 5, SH, 0.2)
    ctx.set_source_rgb(0.98, 0.98, 0.96)
    ctx.move_to(ex - 8, ey + 40); ctx.line_to(ex - 4, ey - 10); ctx.line_to(ex + 4, ey - 10); ctx.line_to(ex + 8, ey + 40); ctx.fill()
    ell(ctx, ex, ey - 12, 14, 8, (0.98, 0.98, 0.96))
    ctx.set_source_rgb(0.98, 0.98, 0.96)
    ctx.move_to(ex + 8, ey - 18); ctx.curve_to(ex + 30, ey - 40 + math.sin(t) * 3, ex + 36, ey - 56, ex + 30, ey - 70); ctx.line_to(ex + 25, ey - 66); ctx.curve_to(ex + 28, ey - 50, ex + 20, ey - 34, ex + 4, ey - 20); ctx.fill()
    poly(ctx, [(ex + 28, ey - 70), (ex + 42, ey - 66), (ex + 28, ey - 62)], (1.0, 0.76, 0.34))
    center_calm(ctx, W, gy, 0.05)


# ----------------------------------------------------------------------------- INDOOR SCENES

def room(ctx, W, H, gy, wall0, wall1, floor0, floor1, base=None):
    vg(ctx, -40, -40, W + 80, gy + 44, wall0, wall1)
    vg(ctx, -40, gy, W + 80, H - gy + 40, floor0, floor1)
    box(ctx, -40, gy - 26, W + 80, 26, base or dk(wall1, 0.25))
    box(ctx, -40, gy - 28, W + 80, 3, lt(wall1, 0.25), 0.6)
    vg(ctx, -40, gy, W + 80, 70, SH, SH, 0.0)
    p = cairo.LinearGradient(0, gy, 0, gy + 90)
    p.add_color_stop_rgba(0, SH[0], SH[1], SH[2], 0.28)
    p.add_color_stop_rgba(1, SH[0], SH[1], SH[2], 0.0)
    ctx.set_source(p)
    ctx.rectangle(-40, gy, W + 80, 90)
    ctx.fill()


def window(ctx, x, y, w, h, L, t, frame=(0.92, 0.88, 0.82), mullions=2, clouds=True, cam_x=0.0):
    box(ctx, x - 9, y - 9, w + 18, h + 18, frame, 1, 8)
    ctx.save()
    ctx.rectangle(x, y, w, h)
    ctx.clip()
    p = cairo.LinearGradient(0, y, 0, y + h)
    p.add_color_stop_rgb(0, *L["sky_top"])
    p.add_color_stop_rgb(0.5, *L["sky_mid"])
    p.add_color_stop_rgb(1, *L["sky_bot"])
    ctx.set_source(p)
    ctx.rectangle(x, y, w, h)
    ctx.fill()
    if clouds:
        for i in range(2):
            cx = x + ((i * w * 0.6 + t * (6 + 3 * i) - cam_x * 0.05) % (w + 140)) - 40
            ell(ctx, cx, y + h * (0.28 + 0.22 * i), 46, 11, lt(L["rim"], 0.5), 0.4)
    ell(ctx, x + w * 0.5, y + h, w * 0.7, h * 0.16, dk(L["sky_mid"], 0.45), 0.7)
    ctx.restore()
    for i in range(1, mullions + 1):
        box(ctx, x + w * i / (mullions + 1) - 3, y, 6, h, frame)
    box(ctx, x, y + h * 0.5 - 3, w, 6, frame)
    poly(ctx, [(x + 8, y + 6), (x + w * 0.4, y + 6), (x + 8, y + h * 0.5)], (1, 1, 1), 0.10)
    box(ctx, x - 14, y + h + 8, w + 28, 10, dk(frame, 0.12), 1, 4)


def ceiling_lights(ctx, W, y, n, t, c=(1.0, 0.96, 0.84), flick=0.0, w=110):
    for i in range(n):
        x = (i + 0.5) * W / n
        fl = 1.0 - flick * max(0.0, math.sin(t * 13 + i * 3.7)) ** 8
        glow(ctx, x, y + 6, w * 1.2, c, 0.20 * fl)
        box(ctx, x - w / 2, y - 3, w, 10, lt(c, 0.5), fl, 5)


@scene("subway_tungsten")
def space_station_window(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Modul stasiun luar angkasa: jendela panorama ke planet & bintang, konsol berkedip, panel logam."""
    room(ctx, W, H, gy, (0.18, 0.22, 0.38), (0.26, 0.31, 0.50), (0.30, 0.34, 0.46), (0.14, 0.16, 0.28))
    for k in range(10):
        box(ctx, k * 76 - 4, 0, 4, gy, SH, 0.25)
    bx, by, bw, bh = 150, gy - 760, 420, 520
    box(ctx, bx - 22, by - 22, bw + 44, bh + 44, (0.52, 0.58, 0.72), 1, 30)
    box(ctx, bx - 22, by - 22, bw + 44, 14, (0.78, 0.84, 0.94), 0.7, 7)
    ctx.save()
    box(ctx, bx, by, bw, bh, (0.02, 0.03, 0.10), 1, 18)
    ctx.rectangle(bx, by, bw, bh)
    ctx.clip()
    stars(ctx, W, gy, t, 70, 21, 0.9)
    px, py = bx + 270 - cam_x * 0.05, by + bh - 120
    p = cairo.RadialGradient(px - 60, py - 60, 20, px, py, 270)
    p.add_color_stop_rgb(0, 0.40, 0.80, 0.92)
    p.add_color_stop_rgb(0.55, 0.12, 0.44, 0.74)
    p.add_color_stop_rgb(1, 0.04, 0.14, 0.40)
    ctx.set_source(p)
    ctx.arc(px, py, 270, 0, TAU)
    ctx.fill()
    for i in range(4):
        cxx = px - 150 + i * 80 + math.sin(t * 0.1 + i) * 6
        ell(ctx, cxx, py - 190 + i * 22, 70, 9, (0.96, 0.98, 1.0), 0.45)
    glow(ctx, px + 200, py - 260, 90, (1.0, 0.92, 0.70), 0.5)
    ell(ctx, bx + 80, by + 120, 20, 7, (0.84, 0.88, 0.96))
    box(ctx, bx + 62 + math.sin(t) * 3, by + 114, 36, 3, (0.5, 0.6, 0.9), 0.9)
    ctx.restore()
    box(ctx, bx + bw / 2 - 4, by, 8, bh, (0.52, 0.58, 0.72))
    for x0 in (-40, 590):
        box(ctx, x0, gy - 520, 170, 490, (0.24, 0.28, 0.46), 1, 14)
        for r in range(6):
            for c in range(2):
                on = math.sin(t * (1.1 + 0.3 * ((r + c) % 3)) + r * 2.1 + c) > 0.1
                cc = ((0.30, 0.86, 0.72), (1.0, 0.72, 0.34), (0.56, 0.60, 0.96))[(r + c) % 3]
                box(ctx, x0 + 40 + c * 60, gy - 480 + r * 70, 36, 22, cc if on else dk(cc, 0.65), 1, 6)
                if on:
                    glow(ctx, x0 + 58 + c * 60, gy - 469 + r * 70, 34, cc, 0.25)
    box(ctx, -40, gy - 110, W + 80, 14, (0.78, 0.86, 0.96), 0.4)
    for i in range(6):
        box(ctx, i * 130 - 20, gy + 28, 90, 3, lt((0.30, 0.34, 0.46), 0.3), 0.3)
    glow(ctx, 360, gy - 20, 280, (0.5, 0.8, 1.0), 0.14)
    ceiling_lights(ctx, W, 30, 3, t, (0.78, 0.90, 1.0), 0.0, 150)
    center_calm(ctx, W, gy, 0.10)


@scene("warm_afternoon")
def school_classroom(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Ruang kelas: papan tulis hijau, jendela besar, jajaran meja, poster, jam dinding."""
    room(ctx, W, H, gy, (0.94, 0.88, 0.76), (0.88, 0.80, 0.68), (0.66, 0.46, 0.34), (0.38, 0.26, 0.28))
    box(ctx, -40, gy - 340, W + 80, 8, (0.60, 0.44, 0.34), 0.5)
    bd = (0.14, 0.44, 0.44)
    box(ctx, 120, gy - 650, 480, 250, (0.64, 0.46, 0.34), 1, 12)
    box(ctx, 132, gy - 638, 456, 226, bd, 1, 6)
    poly(ctx, [(132, gy - 638), (330, gy - 638), (132, gy - 470)], (1, 1, 1), 0.05)
    ctx.set_source_rgba(0.94, 0.96, 0.92, 0.55)
    ctx.set_line_width(3)
    ctx.move_to(160, gy - 590); ctx.curve_to(190, gy - 620, 220, gy - 560, 260, gy - 590)
    ctx.move_to(290, gy - 590); ctx.line_to(420, gy - 590)
    ctx.move_to(160, gy - 540); ctx.line_to(260, gy - 540); ctx.move_to(160, gy - 500); ctx.line_to(340, gy - 500)
    ctx.stroke()
    box(ctx, 140, gy - 410, 440, 8, (0.80, 0.62, 0.40), 1, 4)
    box(ctx, 160, gy - 418, 28, 8, (0.96, 0.96, 0.94), 1, 3)
    box(ctx, 196, gy - 418, 18, 8, (1.0, 0.62, 0.62), 1, 3)
    window(ctx, 616, gy - 640, 110, 330, L, t, frame=(0.96, 0.92, 0.84), mullions=1, cam_x=cam_x)
    ctx.save()
    ctx.translate(-4, 0)
    box(ctx, 14, gy - 620, 90, 120, (0.96, 0.78, 0.38), 1, 6)
    for i in range(3):
        box(ctx, 24, gy - 604 + i * 34, 70, 22, mx((0.40, 0.70, 0.76), (0.94, 0.52, 0.52), i * 0.4), 1, 4)
    ctx.restore()
    cx_, cy_ = 360, gy - 740
    ell(ctx, cx_, cy_, 30, 30, (0.58, 0.44, 0.34))
    ell(ctx, cx_, cy_, 25, 25, (0.98, 0.96, 0.90))
    ang = t * 0.1
    ctx.set_source_rgb(0.20, 0.20, 0.30)
    ctx.set_line_width(3)
    ctx.move_to(cx_, cy_); ctx.line_to(cx_ + math.cos(ang) * 22, cy_ + math.sin(ang) * 22)
    ctx.move_to(cx_, cy_); ctx.line_to(cx_ + math.cos(ang / 12 - 1) * 14, cy_ + math.sin(ang / 12 - 1) * 14); ctx.stroke()
    for k in range(3):
        y = gy + 52 + k * 70
        s = 1.0 + k * 0.28
        for x0 in (22, 590):
            xx = x0 - cam_x * (0.4 + 0.1 * k)
            contact(ctx, xx + 52 * s, y + 64 * s, 62 * s, 0.22)
            box(ctx, xx, y, 106 * s, 14 * s, (0.88, 0.70, 0.46), 1, 5 * s)
            box(ctx, xx + 8 * s, y + 14 * s, 6 * s, 50 * s, (0.36, 0.40, 0.58))
            box(ctx, xx + 92 * s, y + 14 * s, 6 * s, 50 * s, (0.36, 0.40, 0.58))
            box(ctx, xx + 30 * s, y - 6 * s, 28 * s, 6 * s, (0.96, 0.92, 0.84), 1, 2)
    ceiling_lights(ctx, W, 24, 3, t, (1.0, 0.98, 0.88), 0.08, 160)
    rays(ctx, 600, gy - 640, gy + 60, t, (1.0, 0.94, 0.72), 0.12, n=2, spread=-70)
    center_calm(ctx, W, gy, 0.08, (0.4, 0.3, 0.3))


@scene("crisp_morning")
def morning_market_pasar(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Pasar pagi tradisional: atap terpal biru/oranye, meja lapak dengan tumpukan sayur & buah, keranjang,
    timbangan gantung, ruko di belakang, sinar pagi miring, pengunjung lalu-lalang."""
    sky(ctx, W, gy, L)
    sun_disc(ctx, 590 - cam_x * 0.03, gy - 760, 40, L, 0.85)
    for i in range(8):  # ruko (shophouses) backdrop
        bx = i * 96 - 20 - cam_x * 0.08
        bh = 230 + 70 * hv(i, 3)
        c = mx((0.90, 0.80, 0.66), (0.78, 0.84, 0.82), hv(i, 4))
        box(ctx, bx, gy - 120 - bh, 90, bh + 120, c, 1, 4)
        box(ctx, bx - 4, gy - 128 - bh, 98, 12, dk(c, 0.18), 1, 4)
        for j in range(2):
            box(ctx, bx + 14 + j * 36, gy - 90 - bh + 30, 24, 32, lt((0.55, 0.70, 0.80), 0.2), 0.9, 3)
        box(ctx, bx + 8, gy - 200, 74, 80, dk(c, 0.25), 1, 3)  # rolling shutter
        for j in range(6):
            box(ctx, bx + 8, gy - 196 + j * 13, 74, 2, dk(c, 0.35), 0.6)
    ground(ctx, W, H, gy - 20, (0.72, 0.68, 0.62), (0.52, 0.48, 0.46))
    for i in range(5):  # wet patches on the market floor
        ell(ctx, (i * 170 + 60 - cam_x * 0.4) % (W + 100), gy + 60 + (i % 2) * 70, 60, 9, (0.55, 0.62, 0.70), 0.25)
    for i in range(6):
        figure(ctx, ((i * 150 + t * (12 + i * 2) * (1 if i % 2 else -1) - cam_x * 0.4) % (W + 160)) - 40, gy - 6,
               0.6 + 0.04 * (i % 3), mx((0.46, 0.50, 0.62), (0.58, 0.46, 0.50), hv(i, 2)), t, i, 0.55, speed=1)
    tarps = ((0.24, 0.50, 0.78), (0.94, 0.56, 0.24))
    produce = (((0.30, 0.66, 0.34), (0.20, 0.54, 0.30)), ((0.92, 0.46, 0.22), (0.86, 0.28, 0.24)),
               ((0.96, 0.80, 0.30), (0.56, 0.36, 0.62)))
    for k, (x0, w) in enumerate(((-24, 230), (520, 230))):
        xx = x0 - cam_x * 0.25
        tc = tarps[k]
        box(ctx, xx + 10, gy - 280, 7, 280, (0.44, 0.34, 0.28))
        box(ctx, xx + w - 17, gy - 280, 7, 280, (0.44, 0.34, 0.28))
        sag = 6 * math.sin(t * 1.1 + k)
        poly(ctx, [(xx - 18, gy - 300), (xx + w + 18, gy - 300), (xx + w + 24, gy - 252 + sag), (xx - 24, gy - 252 - sag)], tc)
        poly(ctx, [(xx - 24, gy - 252 - sag), (xx + w + 24, gy - 252 + sag), (xx + w + 24, gy - 244 + sag), (xx - 24, gy - 244 - sag)], dk(tc, 0.2))
        # trestle table + produce mounds (2-tone flat mounds, no outlines)
        box(ctx, xx, gy - 96, w, 96, (0.50, 0.38, 0.30), 1, 4)
        box(ctx, xx - 8, gy - 106, w + 16, 14, (0.66, 0.50, 0.36), 1, 5)
        for j in range(3):
            base, alt = produce[(j + k) % 3]
            cx = xx + 40 + j * (w - 80) / 2
            ell(ctx, cx, gy - 112, 34, 22, base)
            ell(ctx, cx - 8, gy - 120, 20, 11, lt(base, 0.25), 0.9)
            for q in range(4):
                ell(ctx, cx - 22 + q * 14, gy - 106 + (q % 2) * 3, 7, 7, alt)
        # woven basket + hanging scale
        bxk = xx + w - 40
        box(ctx, bxk - 22, gy - 40, 44, 40, (0.74, 0.56, 0.32), 1, 8)
        for j in range(3):
            box(ctx, bxk - 22, gy - 34 + j * 12, 44, 3, (0.60, 0.44, 0.24), 0.8)
        hx = xx + w * 0.5
        box(ctx, hx - 1, gy - 244, 2, 50, (0.30, 0.30, 0.34))
        ell(ctx, hx, gy - 188, 13, 13, (0.86, 0.86, 0.84))
        ell(ctx, hx, gy - 188, 9, 9, (0.98, 0.98, 0.96))
        poly(ctx, [(hx - 18, gy - 168), (hx + 18, gy - 168), (hx + 12, gy - 160), (hx - 12, gy - 160)], (0.70, 0.70, 0.72))
    rays(ctx, 640, gy - 820, gy + 40, t, (1.0, 0.92, 0.70), 0.14, n=3, spread=110, wid=80)
    center_calm(ctx, W, gy, 0.06)


@scene("crisp_morning")
def home_kitchen_morning(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Dapur rumah di pagi hari: jendela bermentari, lemari atas, teko beruap, tanaman, ubin lantai."""
    room(ctx, W, H, gy, (0.98, 0.92, 0.80), (0.94, 0.84, 0.70), (0.80, 0.66, 0.52), (0.46, 0.34, 0.34))
    for r in range(5):
        for c in range(14):
            box(ctx, c * 52 - 8, gy - 330 - 0 + r * 52 - 0, 48, 48, (0.98, 0.94, 0.88) if (r + c) % 2 == 0 else (0.90, 0.92, 0.90), 0.55, 4)
    window(ctx, 190, gy - 690, 340, 300, L, t, frame=(1.0, 0.98, 0.92), mullions=2, cam_x=cam_x)
    box(ctx, 190, gy - 650, 340, 3, (1, 1, 1), 0.3)
    rays(ctx, 200, gy - 690, gy + 60, t, (1.0, 0.92, 0.66), 0.20, n=3, spread=90, wid=70)
    for x0, w in ((-30, 210), (540, 220)):
        xx = x0 - cam_x * 0.3
        box(ctx, xx, gy - 880, w, 170, (0.52, 0.66, 0.70), 1, 8)
        for j in range(2):
            box(ctx, xx + 8 + j * (w / 2 - 4), gy - 872, w / 2 - 12, 154, lt((0.52, 0.66, 0.70), 0.12), 1, 6)
            box(ctx, xx + w / 2 - 22 + j * (w / 2 - 4) * 0 + (j * 0), gy - 800, 8, 36, (0.96, 0.92, 0.80), 1, 4)
        box(ctx, xx, gy - 330, w, 330, (0.46, 0.60, 0.66), 1, 6)
        box(ctx, xx - 10, gy - 340, w + 20, 18, (0.86, 0.80, 0.74), 1, 6)
        for j in range(2):
            box(ctx, xx + 10 + j * (w / 2), gy - 310, w / 2 - 16, 280, lt((0.46, 0.60, 0.66), 0.10), 1, 6)
            box(ctx, xx + 20 + j * (w / 2), gy - 190, 8, 40, (0.96, 0.92, 0.80), 1, 4)
    kx = 40 - cam_x * 0.3
    contact(ctx, kx + 46, gy - 340, 40, 0.2)
    box(ctx, kx + 14, gy - 400, 64, 60, (0.84, 0.42, 0.40), 1, 14)
    box(ctx, kx + 22, gy - 410, 48, 10, dk((0.84, 0.42, 0.40), 0.2), 1, 5)
    box(ctx, kx + 74, gy - 384, 30, 8, (0.84, 0.42, 0.40), 1, 4)
    steam(ctx, kx + 104, gy - 388, t, a=0.5, n=4, h=90)
    px = 618 - cam_x * 0.3
    box(ctx, px - 24, gy - 392, 48, 50, (0.90, 0.60, 0.40), 1, 8)
    for j in range(5):
        a = -math.pi / 2 + (j - 2) * 0.55 + math.sin(t * 1.2 + j) * 0.05
        ell(ctx, px + math.cos(a) * 26, gy - 400 + math.sin(a) * 36, 11, 24, (0.30, 0.70, 0.40) if j % 2 else (0.20, 0.58, 0.40))
    box(ctx, 330, gy - 410, 70, 10, (0.80, 0.60, 0.40), 0.9, 4)
    ell(ctx, 100, gy + 40, 26, 6, SH, 0.2)
    ceiling_lights(ctx, W, 24, 2, t, (1.0, 0.94, 0.78), 0.0, 130)
    center_calm(ctx, W, gy, 0.08, (0.5, 0.35, 0.3))


@scene("office_fluorescent")
def hospital_corridor(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Koridor rumah sakit: dinding hijau pucat, pegangan tangan, pintu & papan nomor, lampu langit-langit, lantai mengkilap."""
    room(ctx, W, H, gy, (0.62, 0.86, 0.86), (0.50, 0.80, 0.82), (0.62, 0.76, 0.90), (0.30, 0.44, 0.68), (0.30, 0.62, 0.68))
    box(ctx, -40, gy - 360, W + 80, 18, (0.30, 0.64, 0.68), 1, 6)
    box(ctx, -40, gy - 700, W + 80, 10, (0.30, 0.64, 0.68), 0.5)
    for k, x in enumerate((20, 580)):
        xx = x - cam_x * 0.3
        box(ctx, xx, gy - 620, 130, 620, (0.96, 0.98, 0.98), 1, 4)
        box(ctx, xx + 6, gy - 612, 118, 330, (0.60, 0.86, 0.90), 0.9, 4)
        box(ctx, xx + 6, gy - 612, 118, 330, (1, 1, 1), 0.18, 4)
        box(ctx, xx + 36, gy - 700, 58, 38, (0.30, 0.64, 0.68), 1, 6)
        box(ctx, xx + 46, gy - 688, 38, 6, (1, 1, 1), 0.9, 3)
        box(ctx, xx + 52, gy - 676, 26, 5, (1, 1, 1), 0.6, 2)
        box(ctx, xx + 100, gy - 300, 8, 36, (0.62, 0.70, 0.74), 1, 4)
    wx = 238 - cam_x * 0.1
    box(ctx, wx, gy - 580, 244, 360, (0.64, 0.92, 0.96), 0.55, 8)
    box(ctx, wx, gy - 580, 244, 360, (1, 1, 1), 0.15, 8)
    u = (t * 0.07) % 1.0
    ex = wx + 24 + u * 190
    figure(ctx, ex, gy - 220, 1.5, (0.30, 0.52, 0.60), t, 0.0, 0.5, speed=1)
    box(ctx, wx, gy - 580, 244, 360, (0.96, 0.99, 0.99), 0.30, 8)
    box(ctx, -40, gy - 270, W + 80, 10, (0.74, 0.80, 0.84), 1, 4)
    for x in range(30, W, 120):
        box(ctx, x, gy - 266, 8, 22, (0.62, 0.68, 0.74))
    for x0, c in ((300, (0.30, 0.64, 0.68)), (420, (0.36, 0.70, 0.60))):
        pass
    cx = 604 - cam_x * 0.3
    box(ctx, cx - 28, gy - 120, 56, 94, (0.62, 0.50, 0.40), 1, 8)
    for j in range(5):
        a = -math.pi / 2 + (j - 2) * 0.5 + math.sin(t * 1.0 + j) * 0.03
        ell(ctx, cx + math.cos(a) * 20, gy - 130 + math.sin(a) * 44, 11, 26, (0.28, 0.66, 0.42))
    ceiling_lights(ctx, W, 24, 3, t, (0.94, 1.0, 1.0), 0.12, 170)
    for k in range(3):
        ell(ctx, (k + 0.5) * W / 3, gy + 90 + k * 14, 120, 24, (1, 1, 1), 0.14)
    center_calm(ctx, W, gy, 0.06, (0.3, 0.45, 0.5))


@scene("office_fluorescent")
def gym_locker_room(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Ruang loker olahraga: loker biru-oranye, bangku kayu, handuk, ubin, lampu neon berkedip halus."""
    room(ctx, W, H, gy, (0.78, 0.86, 0.90), (0.70, 0.80, 0.86), (0.58, 0.64, 0.74), (0.30, 0.34, 0.50))
    for r in range(8):
        for c in range(14):
            box(ctx, c * 54 - 6, r * 54 + 40, 50, 50, (1, 1, 1), 0.08 if (r + c) % 2 else 0.0, 3)
    cols = ((0.20, 0.52, 0.80), (0.94, 0.58, 0.26), (0.22, 0.62, 0.66))
    for side, x0 in ((0, -20), (1, 548)):
        n = 3
        for i in range(n):
            xx = x0 + i * 62 - cam_x * 0.3 * (1 if side else 1)
            c = cols[(i + side) % 3]
            for lv in range(2):
                y = gy - 560 + lv * 270
                box(ctx, xx, y, 58, 262, c, 1, 5)
                box(ctx, xx, y, 12, 262, lt(c, 0.2), 0.7, 5)
                box(ctx, xx + 46, y, 12, 262, dk(c, 0.22), 0.7, 5)
                for v in range(5):
                    box(ctx, xx + 14, y + 22 + v * 7, 30, 3, dk(c, 0.5), 0.8, 1)
                box(ctx, xx + 40, y + 130, 6, 22, (0.90, 0.92, 0.94), 1, 3)
        box(ctx, x0 - 6, gy - 20, 196, 12, dk(cols[1], 0.4), 1, 4)
    box(ctx, 600 - cam_x * 0.3, gy - 400, 40, 90, (0.98, 0.94, 0.88), 1, 6)
    box(ctx, 600 - cam_x * 0.3, gy - 400, 40, 20, (0.94, 0.58, 0.26), 1, 6)
    bx = 190 - cam_x * 0.2
    box(ctx, bx, gy + 36, 340, 18, (0.72, 0.50, 0.34), 1, 6)
    box(ctx, bx + 20, gy + 54, 10, 52, (0.40, 0.44, 0.58))
    box(ctx, bx + 310, gy + 54, 10, 52, (0.40, 0.44, 0.58))
    contact(ctx, bx + 170, gy + 106, 190, 0.2)
    box(ctx, bx + 70, gy + 28, 60, 12, (0.94, 0.58, 0.26), 1, 6)
    ell(ctx, bx + 270, gy + 28, 20, 12, (0.20, 0.52, 0.80))
    ell(ctx, bx + 262, gy + 24, 9, 5, lt((0.20, 0.52, 0.80), 0.4), 0.7)
    cx_, cy_ = 360, gy - 740
    box(ctx, cx_ - 90, cy_ - 36, 180, 72, (0.24, 0.30, 0.48), 1, 10)
    on = int(t) % 2 == 0
    box(ctx, cx_ - 70, cy_ - 22, 140, 44, (0.10, 0.14, 0.26), 1, 6)
    for k, x in enumerate((-52, -28, 4, 28)):
        box(ctx, cx_ + x, cy_ - 14, 16, 28, (1.0, 0.62, 0.30), 1, 3)
    if on:
        box(ctx, cx_ - 4, cy_ - 8, 6, 6, (1.0, 0.62, 0.30)); box(ctx, cx_ - 4, cy_ + 4, 6, 6, (1.0, 0.62, 0.30))
    ceiling_lights(ctx, W, 24, 3, t, (0.94, 0.98, 1.0), 0.25, 170)
    center_calm(ctx, W, gy, 0.06)


@scene("cozy_lamp_night")
def cozy_bookstore(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Toko buku hangat: rak tinggi penuh buku warna-warni, tangga geser, lampu meja berkedip, tanda buka."""
    room(ctx, W, H, gy, (0.34, 0.24, 0.30), (0.42, 0.30, 0.32), (0.58, 0.38, 0.28), (0.28, 0.20, 0.24))
    cols = ((0.80, 0.34, 0.36), (0.94, 0.72, 0.32), (0.30, 0.60, 0.70), (0.44, 0.70, 0.52), (0.62, 0.44, 0.76), (0.92, 0.88, 0.76))
    for side, x0, w in ((0, -20, 190), (1, 548, 192), (2, 190, 340)):
        xx = x0 - cam_x * (0.3 if side < 2 else 0.1)
        top = gy - 900 if side < 2 else gy - 640
        box(ctx, xx, top, w, gy - top, (0.48, 0.30, 0.24) if side < 2 else (0.40, 0.26, 0.24), 1, 6)
        rows = int((gy - top) // 124)
        for r in range(rows):
            y = top + 14 + r * 124
            box(ctx, xx + 6, y + 100, w - 12, 8, (0.62, 0.40, 0.30), 1, 3)
            x = xx + 10
            i = 0
            while x < xx + w - 22:
                bw_ = 12 + 10 * hv(r * 17 + side, i)
                bh_ = 70 + 28 * hv(r + side * 5, i + 40)
                c = cols[int(hv(r + side, i) * 6) % 6]
                if side == 2:
                    c = dk(c, 0.42)
                lean = 0 if hv(i, r) < 0.9 else 0.12
                ctx.save()
                ctx.translate(x, y + 100)
                ctx.rotate(lean)
                box(ctx, 0, -bh_, bw_, bh_, c, 1, 2)
                box(ctx, 0, -bh_, 3, bh_, lt(c, 0.25), 0.7)
                box(ctx, 2, -bh_ + 12, bw_ - 4, 3, lt(c, 0.5), 0.7)
                ctx.restore()
                x += bw_ + 1.5
                i += 1
    lx = 600 - cam_x * 0.3
    for x, y, ph in ((70, gy - 360, 0.0), (590, gy - 420, 2.0)):
        pass
    fl = 0.86 + 0.14 * math.sin(t * 6.3) * math.sin(t * 2.1 + 1)
    glow(ctx, 360, gy - 470, 260, (1.0, 0.78, 0.44), 0.28 * fl)
    box(ctx, 354, gy - 700, 6, 140, (0.20, 0.16, 0.24))
    poly(ctx, [(326, gy - 560), (388, gy - 560), (370, gy - 596), (344, gy - 596)], (0.94, 0.62, 0.32))
    ell(ctx, 357, gy - 560, 28, 6, (1.0, 0.92, 0.66))
    lad = 214 - cam_x * 0.2
    poly(ctx, [(lad, gy), (lad + 18, gy), (lad + 60, gy - 600), (lad + 44, gy - 600)], (0.70, 0.46, 0.32))
    poly(ctx, [(lad + 128, gy), (lad + 146, gy), (lad + 64, gy - 600), (lad + 50, gy - 600)], (0.62, 0.40, 0.30))
    for j in range(8):
        box(ctx, lad + 6 + j * 4.5, gy - 70 - j * 70, 130 - j * 10, 7, (0.80, 0.56, 0.38), 1, 3)
    for k, (x, y) in enumerate(((20, 20), (680, 40))):
        pass
    box(ctx, 28, gy - 36, 130, 36, (0.70, 0.46, 0.32), 1, 6)
    for j in range(3):
        box(ctx, 34 + j * 6, gy - 66 + j * 0 - j * 12, 112 - j * 18, 14, cols[(j * 2) % 6], 1, 3)
    sg = 0.8 + 0.2 * math.sin(t * 3.0)
    glow(ctx, 628, gy - 560, 70, (1.0, 0.72, 0.40), 0.4 * sg)
    box(ctx, 590, gy - 584, 76, 36, (0.20, 0.16, 0.24), 1, 8)
    box(ctx, 598, gy - 576, 60, 20, (1.0, 0.82, 0.50), sg, 5)
    center_calm(ctx, W, gy, 0.12, (0.15, 0.08, 0.14))


@scene("purple_twilight")
def science_lab(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Laboratorium sains: meja kerja berisi labu gelembung, monitor data, rak kaca, papan rumus."""
    room(ctx, W, H, gy, (0.86, 0.92, 0.96), (0.76, 0.86, 0.92), (0.52, 0.60, 0.74), (0.26, 0.30, 0.46), (0.40, 0.52, 0.64))
    box(ctx, 140, gy - 760, 440, 280, (0.96, 0.98, 1.0), 1, 8)
    box(ctx, 130, gy - 770, 460, 300, (0.58, 0.68, 0.78), 0.0, 8)
    ctx.set_source_rgba(0.20, 0.34, 0.60, 0.7)
    ctx.set_line_width(3)
    ctx.move_to(170, gy - 700); ctx.line_to(290, gy - 700); ctx.move_to(310, gy - 700); ctx.line_to(350, gy - 700)
    ctx.move_to(310, gy - 692); ctx.line_to(350, gy - 692)
    ctx.move_to(170, gy - 650); ctx.curve_to(220, gy - 720, 270, gy - 580, 320, gy - 650); ctx.curve_to(360, gy - 700, 400, gy - 600, 540, gy - 640)
    ctx.stroke()
    ell(ctx, 480, gy - 700, 28, 28, (0.94, 0.46, 0.46), 0.8)
    for x0 in (-30, 574):
        xx = x0 - cam_x * 0.3
        box(ctx, xx, gy - 640, 176, 12, (0.62, 0.50, 0.40), 1, 4)
        box(ctx, xx, gy - 480, 176, 12, (0.62, 0.50, 0.40), 1, 4)
        for j in range(4):
            c = ((0.40, 0.84, 0.76), (1.0, 0.70, 0.42), (0.54, 0.62, 0.96), (0.94, 0.52, 0.62))[j]
            bxx = xx + 30 + j * 36
            box(ctx, bxx, gy - 690, 18, 50, (0.86, 0.94, 0.98), 0.55, 5)
            box(ctx, bxx, gy - 668, 18, 28, c, 0.9, 5)
            box(ctx, bxx + 3, gy - 686, 3, 40, (1, 1, 1), 0.5, 1)
    bxx = 18 - cam_x * 0.3
    box(ctx, bxx - 10, gy - 150, 700 if False else 260, 18, (0.84, 0.88, 0.92), 1, 6)
    box(ctx, bxx - 4, gy - 132, 248, 132, (0.46, 0.58, 0.72), 1, 6)
    for j in range(2):
        box(ctx, bxx + 8 + j * 122, gy - 120, 110, 108, lt((0.46, 0.58, 0.72), 0.10), 1, 5)
    contact(ctx, bxx + 120, gy - 150, 120, 0.2)
    c = (0.40, 0.84, 0.76)
    fx = bxx + 62
    poly(ctx, [(fx - 8, gy - 232), (fx + 8, gy - 232), (fx + 36, gy - 168), (fx - 36, gy - 168)], (0.86, 0.94, 0.98), 0.6)
    poly(ctx, [(fx - 22, gy - 196), (fx + 22, gy - 196), (fx + 36, gy - 168), (fx - 36, gy - 168)], c, 0.95)
    for i in range(4):
        u = (t * 0.5 + i * 0.25) % 1.0
        ell(ctx, fx + math.sin(u * 7 + i) * 8, gy - 176 - u * 52, 3 + 2 * u, 3 + 2 * u, (0.9, 1.0, 0.98), 0.8 * (1 - u))
    mx_ = 150 + bxx
    box(ctx, mx_ + 20, gy - 330, 90, 66, (0.18, 0.22, 0.38), 1, 8)
    box(ctx, mx_ + 26, gy - 324, 78, 54, (0.10, 0.16, 0.30), 1, 5)
    ctx.set_source_rgba(0.40, 0.90, 0.80, 0.9)
    ctx.set_line_width(2)
    ctx.move_to(mx_ + 30, gy - 290)
    for k in range(14):
        ctx.line_to(mx_ + 30 + k * 5.2, gy - 296 - 12 * math.sin(t * 2.4 + k * 0.7))
    ctx.stroke()
    box(ctx, mx_ + 60, gy - 264, 30, 114, (0.30, 0.34, 0.52))
    ceiling_lights(ctx, W, 24, 3, t, (0.94, 0.98, 1.0), 0.06, 170)
    center_calm(ctx, W, gy, 0.07, (0.3, 0.4, 0.55))


@scene("neon_midnight")
def music_stage_backstage(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Belakang panggung: tirai beludru, lampu sorot menyapu, speaker, amplifier, peti road case, lampu string."""
    room(ctx, W, H, gy, (0.16, 0.12, 0.28), (0.22, 0.14, 0.30), (0.20, 0.16, 0.26), (0.08, 0.07, 0.16), (0.10, 0.08, 0.20))
    for x0, w in ((-30, 220), (520, 230)):
        xx = x0 - cam_x * 0.2
        for j in range(7):
            c = mx((0.60, 0.16, 0.30), (0.34, 0.08, 0.26), 0.5 + 0.5 * math.sin(j * 1.3))
            box(ctx, xx + j * w / 7, 0, w / 7 + 2, gy, c)
            box(ctx, xx + j * w / 7, 0, 5, gy, lt(c, 0.25), 0.55)
        p = cairo.LinearGradient(0, 0, 0, gy)
        p.add_color_stop_rgba(0, SH[0], SH[1], SH[2], 0.0)
        p.add_color_stop_rgba(1, SH[0], SH[1], SH[2], 0.5)
        ctx.set_source(p)
        ctx.rectangle(xx, 0, w, gy)
        ctx.fill()
    for i in range(3):
        sx = 360 + math.sin(t * 0.7 + i * 2.1) * 150 + (i - 1) * 100
        c = ((0.96, 0.62, 0.34), (0.54, 0.62, 0.98), (0.96, 0.46, 0.66))[i]
        p = cairo.LinearGradient(sx, 40, sx + (i - 1) * 90, gy)
        p.add_color_stop_rgba(0, c[0], c[1], c[2], 0.30)
        p.add_color_stop_rgba(1, c[0], c[1], c[2], 0.0)
        ctx.set_source(p)
        ctx.move_to(sx - 16, 40); ctx.line_to(sx + 16, 40); ctx.line_to(sx + (i - 1) * 90 + 90, gy); ctx.line_to(sx + (i - 1) * 90 - 90, gy); ctx.close_path(); ctx.fill()
        ell(ctx, sx, 40, 20, 12, lt(c, 0.4))
    for x0, s in ((20, 1.0), (560, 1.0)):
        xx = x0 - cam_x * 0.35
        box(ctx, xx, gy - 340 * s, 140, 340, (0.14, 0.14, 0.26), 1, 10)
        box(ctx, xx + 6, gy - 332, 8, 324, lt((0.14, 0.14, 0.26), 0.2), 0.5, 4)
        for cy, r in ((gy - 250, 48), (gy - 120, 36)):
            ell(ctx, xx + 70, cy, r, r, (0.24, 0.24, 0.40))
            ell(ctx, xx + 70, cy, r * 0.6, r * 0.6, (0.14, 0.14, 0.26))
            k = 1.0 + 0.04 * math.sin(t * 8 + cy)
            ell(ctx, xx + 70, cy, r * 0.22 * k, r * 0.22 * k, (0.34, 0.34, 0.52))
        contact(ctx, xx + 70, gy, 76, 0.28)
    for k, x in enumerate((156, 390)):
        xx = x - cam_x * 0.2
        box(ctx, xx, gy - 110, 150, 110, (0.30, 0.30, 0.46), 1, 8)
        for e in (0, 130):
            box(ctx, xx + e, gy - 110, 20, 110, (0.74, 0.54, 0.34), 0.0)
        box(ctx, xx, gy - 110, 150, 6, lt((0.30, 0.30, 0.46), 0.3), 0.7, 3)
    for k in range(16):
        x = k * 48
        sag = math.sin(k / 15 * math.pi) * 20
        fl = 0.6 + 0.4 * math.sin(t * 4 + k * 1.3)
        c = ((1.0, 0.82, 0.46), (1.0, 0.62, 0.70), (0.60, 0.74, 1.0))[k % 3]
        glow(ctx, x, 310 + sag, 24, c, 0.45 * fl)
        ell(ctx, x, 310 + sag, 4, 4, lt(c, 0.5))
    for i in range(3):
        box(ctx, 20 + i * 232, gy + 100 + i * 30, 160, 3, lt((0.20, 0.16, 0.26), 0.4), 0.3)
    center_calm(ctx, W, gy, 0.10)


@scene("warm_afternoon")
def cafe_terrace_paris_style(ctx, W, H, gy, t, cam_x, L, mood, **kw):
    """Teras kafe jalan Eropa: fasad krem berbalkon besi tempa, awning bergaris, meja bundar, lampu string, jalan batu."""
    sky(ctx, W, gy, L)
    wb.draw_layered_clouds(ctx, W, H, gy, t=t, tint_rgb=(1.0, 0.96, 0.90), alpha=0.35, cam_x=cam_x)
    cream = ((0.96, 0.88, 0.74), (0.90, 0.80, 0.70), (0.94, 0.84, 0.66))
    for k, x0 in enumerate((-40, 250, 500)):
        xx = x0 - cam_x * (0.14 + 0.02 * k)
        w = 250
        top = gy - 800 + 40 * k
        box(ctx, xx, top, w, gy - top, cream[k])
        box(ctx, xx, top, 12, gy - top, SH, 0.07)
        poly(ctx, [(xx - 10, top + 6), (xx + 30, top - 60), (xx + w - 30, top - 60), (xx + w + 10, top + 6)], (0.36, 0.40, 0.58))
        for r in range(3):
            for c in range(2):
                wx, wy = xx + 34 + c * 108, top + 50 + r * 130
                box(ctx, wx, wy, 70, 100, (0.30, 0.38, 0.58), 1, 4)
                lit = hv(k * 3 + c, r) > 0.5
                if lit:
                    box(ctx, wx + 6, wy + 6, 58, 88, (1.0, 0.86, 0.56), 0.55, 3)
                box(ctx, wx - 6, wy + 96, 82, 6, (0.20, 0.22, 0.34), 1, 3)
                for q in range(6):
                    box(ctx, wx - 4 + q * 14, wy + 78, 2.5, 20, (0.20, 0.22, 0.34))
    awn_y = gy - 330
    for k, (x0, w, c) in enumerate(((-30, 250, (0.82, 0.30, 0.32)), (520, 250, (0.30, 0.52, 0.70)))):
        xx = x0 - cam_x * 0.3
        box(ctx, xx, awn_y - 70, w, 70, dk(cream[k], 0.2))
        for j in range(10):
            poly(ctx, [(xx + j * w / 10, awn_y - 40), (xx + (j + 1) * w / 10, awn_y - 40), (xx + (j + 1) * w / 10, awn_y + 20 + 2 * math.sin(t * 1.6 + j + k)),
                       (xx + j * w / 10, awn_y + 20 - 2 * math.sin(t * 1.6 + j + k))], c if j % 2 == 0 else (0.98, 0.94, 0.88))
        box(ctx, xx + 20, gy - 250, w - 40, 250, (0.24, 0.30, 0.46), 1, 6)
        box(ctx, xx + 34, gy - 236, w - 68, 210, (1.0, 0.84, 0.54), 0.6, 4)
    ground(ctx, W, H, gy, (0.74, 0.66, 0.62), (0.36, 0.32, 0.42))
    for r in range(10):
        for c in range(-1, 16):
            x = c * 54 + (r % 2) * 27
            y = gy + 6 + r * r * 3.4
            box(ctx, x, y, 46, 8 + r * 1.8, (0.82, 0.74, 0.68) if (r + c) % 3 else (0.66, 0.60, 0.58), 0.45, 4)
    for x, s, flip in ((60, 1.0, 1), (640, 1.0, -1)):
        xx = x - cam_x * 0.5
        contact(ctx, xx, gy + 86 * s, 54 * s, 0.25)
        box(ctx, xx - 3, gy + 30 * s, 6, 56 * s, (0.20, 0.22, 0.34))
        ell(ctx, xx, gy + 30 * s, 46 * s, 10 * s, (0.96, 0.92, 0.84))
        ell(ctx, xx - 8, gy + 28 * s, 24 * s, 4 * s, (1, 1, 1), 0.6)
        for e in (-1, 1):
            cx = xx + e * 66 * s
            ell(ctx, cx, gy + 86 * s, 24 * s, 4, SH, 0.2)
            box(ctx, cx - 18 * s, gy + 14 * s, 36 * s, 8 * s, (0.30, 0.22, 0.20), 1, 4)
            ctx.set_source_rgb(0.30, 0.22, 0.20)
            ctx.set_line_width(4)
            ctx.arc(cx, gy - 10 * s, 18 * s, math.pi, TAU)
            ctx.stroke()
            box(ctx, cx - 14 * s, gy + 20 * s, 4, 62 * s, (0.30, 0.22, 0.20))
            box(ctx, cx + 10 * s, gy + 20 * s, 4, 62 * s, (0.30, 0.22, 0.20))
        box(ctx, xx - 12, gy + 10 * s, 24, 4, (0.90, 0.44, 0.40))
    px = ((t * 26) % (W + 100)) - 40
    py = gy + 150
    ell(ctx, px, py, 14, 9, (0.60, 0.64, 0.74))
    ell(ctx, px + 12, py - 8, 7, 6, (0.50, 0.54, 0.66))
    poly(ctx, [(px + 18, py - 8), (px + 26, py - 6), (px + 18, py - 4)], (1.0, 0.76, 0.40))
    for k in range(14):
        x = k * 54
        sag = math.sin(k / 13 * math.pi) * 28
        fl = 0.75 + 0.25 * math.sin(t * 3 + k * 1.1)
        glow(ctx, x, gy - 480 + sag, 26, (1.0, 0.86, 0.54), 0.38 * fl)
        ell(ctx, x, gy - 480 + sag, 4, 4.5, (1.0, 0.95, 0.76))
    center_calm(ctx, W, gy, 0.07)


# ----------------------------------------------------------------------------- REGISTRY

LOCATIONS = {
    "beach_sunset_pier": (beach_sunset_pier, "outdoor", ["pantai", "senja", "laut", "romantis"], "ocean",
                          "Dermaga kayu di tepi laut saat senja, ombak berkilau dan camar terbang."),
    "tropical_forest_trail": (tropical_forest_trail, "outdoor", ["hutan", "tropis", "petualangan", "alam"], None,
                              "Jalur tanah di hutan tropis dengan palem bergoyang dan kupu-kupu."),
    "mountain_summit_dawn": (mountain_summit_dawn, "outdoor", ["gunung", "fajar", "puncak", "inspirasi"], None,
                             "Puncak gunung saat fajar dengan lautan awan dan bendera berkibar."),
    "desert_dunes_night": (desert_dunes_night, "outdoor", ["gurun", "malam", "bintang", "api unggun"], "desert_temple",
                           "Bukit pasir malam hari, bulan besar, kaktus, dan api unggun kecil."),
    "snowy_village_square": (snowy_village_square, "outdoor", ["salju", "desa", "musim dingin", "hangat"], None,
                             "Alun-alun desa bersalju dengan rumah berjendela hangat dan lampu jalan."),
    "space_station_window": (space_station_window, "indoor", ["luar angkasa", "sains", "futuristik"], "cosmic",
                             "Modul stasiun luar angkasa dengan jendela panorama ke planet."),
    "underwater_coral_reef": (underwater_coral_reef, "outdoor", ["laut", "bawah air", "terumbu", "ikan"], "ocean",
                              "Terumbu karang berwarna dengan ikan bergerombol dan gelembung naik."),
    "school_classroom": (school_classroom, "indoor", ["sekolah", "belajar", "kelas"], None,
                         "Ruang kelas dengan papan tulis hijau, meja, jam dinding, dan jendela."),
    "home_kitchen_morning": (home_kitchen_morning, "indoor", ["rumah", "dapur", "pagi", "hangat"], None,
                             "Dapur rumah pagi hari dengan sinar matahari dan teko beruap."),
    "hospital_corridor": (hospital_corridor, "indoor", ["rumah sakit", "koridor", "tenang"], None,
                          "Koridor rumah sakit bersih dengan lampu langit-langit dan siluet lewat."),
    "gym_locker_room": (gym_locker_room, "indoor", ["gym", "olahraga", "loker"], None,
                        "Ruang ganti gym dengan loker biru-oranye, bangku kayu, dan handuk."),
    "cozy_bookstore": (cozy_bookstore, "indoor", ["toko buku", "hangat", "malam", "membaca"], "cozy_studio",
                       "Toko buku hangat dengan rak tinggi, tangga geser, dan tanda buka."),
    "rainy_bus_stop_night": (rainy_bus_stop_night, "outdoor", ["hujan", "malam", "halte", "melankolis"], None,
                             "Halte bus malam hujan dengan lampu jalan, genangan, dan mobil lewat."),
    "night_market_stalls": (night_market_stalls, "outdoor", ["pasar malam", "ramai", "lampion", "kuliner"], None,
                            "Pasar malam penuh lapak, lampu bohlam, lampion, dan uap makanan."),
    "morning_market_pasar": (morning_market_pasar, "outdoor", ["pasar pagi", "pasar tradisional", "sayur", "tawar-menawar"], None,
                             "Pasar pagi tradisional: atap terpal, lapak sayur & buah, keranjang, timbangan, ruko."),
    "farm_field_golden_hour": (farm_field_golden_hour, "outdoor", ["ladang", "pedesaan", "jam emas"], None,
                               "Ladang jam emas dengan lumbung merah, kincir angin, dan jerami."),
    "cafe_terrace_paris_style": (cafe_terrace_paris_style, "outdoor", ["kafe", "eropa", "teras", "romantis"], None,
                                 "Teras kafe jalan Eropa dengan awning bergaris dan lampu string."),
    "science_lab": (science_lab, "indoor", ["lab", "sains", "eksperimen"], None,
                    "Laboratorium dengan labu bergelembung, monitor data, dan papan rumus."),
    "music_stage_backstage": (music_stage_backstage, "indoor", ["musik", "panggung", "konser"], "neon_city",
                              "Belakang panggung dengan tirai, speaker, dan lampu sorot menyapu."),
    "park_playground": (park_playground, "outdoor", ["taman", "anak", "bermain", "ceria"], None,
                        "Taman bermain dengan ayunan, perosotan, jungkat-jungkit, dan balon."),
    "temple_courtyard_lanterns": (temple_courtyard_lanterns, "outdoor", ["kuil", "lampion", "senja", "tenang"], None,
                                  "Halaman kuil senja dengan pagoda, lampion merah, dan kelopak jatuh."),
    "mosque_courtyard_dusk": (mosque_courtyard_dusk, "outdoor", ["masjid", "senja", "arsitektur", "tenang"], "desert_temple",
                              "Halaman masjid senja dengan kubah, menara, arkade, dan kolam (tanpa figur)."),
    "riverside_rice_terraces": (riverside_rice_terraces, "outdoor", ["sawah", "terasering", "sungai", "pagi"], "botanical",
                                "Sawah terasering tepi sungai dengan gunung berkabut dan bangau."),
}

LIBRARY = {}
for _name, (_fn, _kind, _tags, _biome, _desc) in LOCATIONS.items():
    LIBRARY[f"loc.{_name}"] = {
        "fn": _fn, "kind": f"location_{_kind}",
        "params": {"t": 0.0, "cam_x": 0.0, "mood": None, "weather": None},
        "tags": list(_tags), "desc": _desc,
    }
    LIBRARY[_name] = LIBRARY[f"loc.{_name}"]


def draw_location(ctx, W, H, gy, name, t=0.0, cam_x=0.0, mood=None, weather=None, **kw):
    """Draw a full-frame location backdrop by name ('loc.' prefix optional)."""
    key = name if name in LIBRARY else f"loc.{name}"
    if key not in LIBRARY:
        raise KeyError(f"Unknown location '{name}'. Options: {sorted(LOCATIONS)}")
    LIBRARY[key]["fn"](ctx, W, H, gy, t=t, cam_x=cam_x, mood=mood, weather=weather, **kw)


def make_box_wrapper(fn):
    def wrapper(ctx, x, y, t=1.0, cam_x=0.0, mood=None, **kw):
        ctx.save()
        ctx.translate(x - 90, y - 160)
        ctx.scale(0.25, 0.25)
        fn(ctx, 720, 1280, 1280 * 0.78, t=t, cam_x=cam_x, mood=mood)
        ctx.restore()
    return wrapper


for _name, (_fn, _kind, _tags, _biome, _desc) in LOCATIONS.items():
    sd.register_component(f"loc.{_name}", layer="backdrop", box=(180, 320),
                          sample_kwargs={"t": 1.0}, tags=tuple(_tags), biome=_biome)(make_box_wrapper(_fn))


def list_items():
    return [{"name": k, "kind": v["kind"], "params": dict(v["params"]), "tags": list(v["tags"]), "desc": v["desc"]}
            for k, v in LIBRARY.items() if k.startswith("loc.")]


def render_array(name, t=0.0, mood=None, W=720, H=1280, cam_x=0.0, weather=None):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    draw_location(ctx, W, H, H * 0.78, name, t=t, cam_x=cam_x, mood=mood, weather=weather)
    return np.frombuffer(surf.get_data(), dtype=np.uint8).reshape(H, W, 4).copy()


def run_selftest():
    failures = []
    count = 0
    for key in [k for k in LIBRARY if k.startswith("loc.")]:
        count += 1
        try:
            a = render_array(key, 0.0, W=360, H=640)
            b = render_array(key, 0.0, W=360, H=640)
            c = render_array(key, 1.7, mood="purple_twilight", W=360, H=640, cam_x=40.0)
            d = render_array(key, 2.0, W=360, H=640, weather="drizzle_mist")
            if not np.array_equal(a, b):
                failures.append(f"{key}: not deterministic")
            if (a[..., 3] < 255).mean() > 0.001:
                failures.append(f"{key}: backdrop not fully opaque")
            if np.array_equal(a, c) or np.array_equal(a, d):
                failures.append(f"{key}: mood/weather/time has no effect")
            res = sd.audit_component(key)
            if not res["passed"]:
                failures.append(f"{key}: audit failed {res}")
        except Exception as exc:  # report, do not crash the suite
            failures.append(f"{key}: {type(exc).__name__}: {exc}")
    return {"ok": not failures, "count": count, "failures": failures}
