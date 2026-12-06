#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""PyxisMetafora Shared Kurzgesagt Pro Lighting & Natural Articulated Character Engine.
Provides:
- OpenCV selective bright-pass optical bloom, stipple grain & vignette
- Pre-baked aerial-perspective domes & saturated colored soil strata (ZERO muddy black)
- Wind-reactive curved sunlit grass framing, volumetric god-rays, cosmic halos, lightning bolts
- Natural articulated 3/4 character rig with torso lean, anticipation crouch, squash-stretch,
  gaze-tracking pupils, dynamic eyebrows, expressive mouths, wind-swept hair & interactive props
- Circular radial ring gauges, infographic callout pointers & spring-eased speech bubbles
"""
import math
import cairo, cv2
import numpy as np

INK = (0.04, 0.03, 0.12)

def clamp(v, a, b): return a if v < a else (b if v > b else v)
def lerp(a, b, t): return a + (b - a) * t
def lerp_rgb(c1, c2, t):
    t = clamp(t, 0.0, 1.0)
    return (lerp(c1[0], c2[0], t), lerp(c1[1], c2[1], t), lerp(c1[2], c2[2], t))
def ease_out_cubic(t): x = clamp(t, 0.0, 1.0); return 1.0 - (1.0 - x) ** 3
def ease_in_out(t): x = clamp(t, 0.0, 1.0); return x * x * (3.0 - 2.0 * x)
def ease_out_back(t):
    x = clamp(t, 0.0, 1.0); c1, c3 = 1.70158, 2.70158
    return 1.0 + c3 * ((x - 1.0) ** 3) + c1 * ((x - 1.0) ** 2)
def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

def solve_ik(ax, ay, tx, ty, l1, l2, bend=1.0):
    dx, dy = tx - ax, ty - ay
    d = math.hypot(dx, dy)
    if d < 1e-4: return ax + l1 * 0.5, ay + l1 * 0.5
    d = clamp(d, abs(l1 - l2) + 0.5, (l1 + l2) * 0.994)
    cos_a = clamp((l1 * l1 + d * d - l2 * l2) / (2.0 * l1 * d), -1.0, 1.0)
    ang = math.atan2(dy, dx) + bend * math.acos(cos_a)
    return ax + math.cos(ang) * l1, ay + math.sin(ang) * l1

def round_rect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()

def draw_smooth_limb(ctx, ax, ay, tx, ty, l1, l2, bend, width, rgb):
    jx, jy = solve_ik(ax, ay, tx, ty, l1, l2, bend)
    ctx.set_source_rgb(*rgb); ctx.set_line_width(width)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.move_to(ax, ay); ctx.curve_to(jx, jy, jx, jy, tx, ty); ctx.stroke()

def draw_stroked_text(ctx, x, y, text, size, rgb, stroke_w=5.0, align="center", family="Quicksand"):
    ctx.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    ext = ctx.text_extents(text)
    tx = x - ext.width / 2 - ext.x_bearing if align == "center" else x
    ctx.move_to(tx, y); ctx.text_path(text)
    ctx.set_source_rgb(*INK); ctx.set_line_width(stroke_w); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
    ctx.set_source_rgb(*rgb); ctx.fill()

def apply_stipple_grain(arr, strength=0.0, seed=101):
    rgen = np.random.default_rng(seed)
    h, w = arr.shape[:2]
    noise = rgen.normal(0.0, strength, (h, w, 1)).astype(np.float32)
    alpha_mask = (arr[:, :, 3:4].astype(np.float32) / 255.0)
    arr[:, :, :3] = np.clip(arr[:, :, :3].astype(np.float32) + noise * alpha_mask, 0, 255).astype(np.uint8)
    return arr

def bake_kurz_hills(W, c_far, c_mid, rim_col, seed=11):
    hw, hh = W + 200, 290
    arr = np.zeros((hh, hw, 4), dtype=np.uint8)
    surf = cairo.ImageSurface.create_for_data(arr, cairo.FORMAT_ARGB32, hw, hh)
    c = cairo.Context(surf)
    g1 = cairo.LinearGradient(0, 35, 0, hh)
    g1.add_color_stop_rgba(0, *c_far[0], 0.90); g1.add_color_stop_rgba(1, *c_far[1], 0.98)
    c.set_source(g1)
    for cx, cy, r in [(140, 255, 195), (430, 270, 230), (740, 250, 200)]:
        c.arc(cx, cy, r, math.pi, math.tau); c.fill()
    g2 = cairo.LinearGradient(0, 105, 0, hh)
    g2.add_color_stop_rgba(0, *c_mid[0], 0.96); g2.add_color_stop_rgba(1, *c_mid[1], 1.0)
    for cx, cy, r in [(60, 295, 165), (310, 300, 185), (580, 295, 175), (840, 295, 165)]:
        c.set_source(g2); c.arc(cx, cy, r, math.pi, math.tau); c.fill()
        c.set_source_rgba(*rim_col, 0.44); c.set_line_width(3.2)
        c.arc(cx, cy, r - 1.5, math.pi * 1.12, math.pi * 1.88); c.stroke()
    surf.flush()
    apply_stipple_grain(arr, strength=0.0, seed=seed)
    return cairo.ImageSurface.create_for_data(arr, cairo.FORMAT_ARGB32, hw, hh), arr

def bake_kurz_strata(W, palette, seed=22):
    sw, sh = W + 160, 235
    arr = np.zeros((sh, sw, 4), dtype=np.uint8)
    surf = cairo.ImageSurface.create_for_data(arr, cairo.FORMAT_ARGB32, sw, sh)
    c = cairo.Context(surf)
    c.set_source_rgb(*palette[0]); c.rectangle(0, 0, sw, sh); c.fill()
    for idx, (dy, col_s) in enumerate([(34, palette[1]), (92, palette[2]), (154, palette[3])]):
        c.set_source_rgb(*col_s)
        c.move_to(0, dy)
        for x in range(0, sw + 40, 40): c.line_to(x, dy + math.sin(x * 0.016 + idx * 1.4) * 10.0)
        c.line_to(sw, sh); c.line_to(0, sh); c.close_path(); c.fill()
    rgen = np.random.default_rng(seed)
    for i in range(44):
        px, py = rgen.uniform(20, sw - 20), rgen.uniform(24, sh - 16)
        rad = rgen.uniform(3.5, 9.5)
        c.set_source_rgba(1.0, 0.88, 0.96, 0.14) if i % 2 == 0 else c.set_source_rgba(0.06, 0.02, 0.14, 0.30)
        c.arc(px, py, rad, 0, math.tau); c.fill()
    surf.flush()
    apply_stipple_grain(arr, strength=0.0, seed=seed)
    return cairo.ImageSurface.create_for_data(arr, cairo.FORMAT_ARGB32, sw, sh), arr

def make_postprocess_maps(W, H, seed=999):
    rng = np.random.default_rng(seed)
    stipple = rng.normal(0.0, 2.2, (H, W, 1)).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    dist = np.sqrt(((xx - W / 2) / (W * 0.65)) ** 2 + ((yy - H / 2) / (H * 0.65)) ** 2)
    vig = np.clip(1.0 - np.clip((dist - 0.68) * 0.55, 0.0, 0.32), 0.68, 1.0).astype(np.float32)[:, :, None]
    return vig, stipple

def apply_optical_bloom_post(frame, vig_mask, stipple_overlay, thresh=175.0, gain=1.45, strength=0.42):
    H, W = frame.shape[:2]
    bgr = frame[:, :, :3].astype(np.float32)
    bright = np.maximum(0.0, bgr - thresh) * gain
    small_b = cv2.resize(bright, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    bloom_s = cv2.GaussianBlur(small_b, (21, 21), 6.5)
    bloom = cv2.resize(bloom_s, (W, H), interpolation=cv2.INTER_LINEAR)
    out_bgr = bgr * vig_mask + bloom * strength + stipple_overlay
    frame[:, :, :3] = np.clip(out_bgr, 0, 255).astype(np.uint8)
    return frame

def draw_curved_grass_framing(ctx, W, y_ground, beat, storm, tint_lime, tint_em, tint_dark):
    sw = math.sin(beat * math.pi * (1.1 + storm * 2.4)) * (5.0 + storm * 14.0) - storm * 12.0
    ctx.save(); ctx.new_path()
    ctx.move_to(-25, y_ground + 26)
    ctx.curve_to(10, y_ground - 52 + sw, 68, y_ground - 68 + sw * 1.2, 118 + sw * 0.4, y_ground - 18 + sw)
    ctx.curve_to(65, y_ground - 36 + sw, 22, y_ground - 12, 16, y_ground + 26); ctx.close_path()
    bg = cairo.LinearGradient(0, y_ground - 65, 80, y_ground + 20)
    bg.add_color_stop_rgb(0, *tint_lime); bg.add_color_stop_rgb(0.45, *tint_em); bg.add_color_stop_rgb(1, *tint_dark)
    ctx.set_source(bg); ctx.fill()
    ctx.set_source_rgba(*tint_lime, 0.92); ctx.set_line_width(3.4); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(-15, y_ground + 10); ctx.curve_to(16, y_ground - 50 + sw, 70, y_ground - 64 + sw * 1.2, 115 + sw * 0.4, y_ground - 19 + sw); ctx.stroke()
    ctx.restore()

    sw_r = math.sin(beat * math.pi * (1.2 + storm * 2.4) + 1.1) * (5.0 + storm * 14.0) - storm * 10.0
    ctx.save(); ctx.new_path()
    ctx.move_to(W + 25, y_ground + 26)
    ctx.curve_to(W - 14, y_ground - 58 + sw_r, W - 76, y_ground - 72 + sw_r * 1.2, W - 126 + sw_r * 0.4, y_ground - 16 + sw_r)
    ctx.curve_to(W - 72, y_ground - 38 + sw_r, W - 26, y_ground - 10, W - 18, y_ground + 26); ctx.close_path()
    bg2 = cairo.LinearGradient(W, y_ground - 65, W - 90, y_ground + 20)
    bg2.add_color_stop_rgb(0, *tint_lime); bg2.add_color_stop_rgb(0.45, *tint_em); bg2.add_color_stop_rgb(1, *tint_dark)
    ctx.set_source(bg2); ctx.fill()
    ctx.set_source_rgba(*tint_lime, 0.92); ctx.set_line_width(3.4); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(W + 15, y_ground + 10); ctx.curve_to(W - 18, y_ground - 54 + sw_r, W - 74, y_ground - 68 + sw_r * 1.2, W - 122 + sw_r * 0.4, y_ground - 17 + sw_r); ctx.stroke()
    ctx.restore()

def draw_cosmic_halo(ctx, cx, cy, base_r, rgb, beat, alpha=0.34):
    pulse = 1.0 + 0.05 * math.sin(beat * math.pi * 1.5)
    for k, mult in enumerate((0.62, 1.0, 1.48, 2.02)):
        ctx.set_source_rgba(*rgb, alpha / (k + 1.0))
        ctx.arc(cx, cy, base_r * mult * pulse, 0, math.tau); ctx.fill()

def draw_volumetric_shafts(ctx, x0, y0, h_span, rgb, alpha, beat):
    drift = math.sin(beat * 0.35) * 32.0
    for i in range(4):
        sx = x0 + i * 185 + drift
        lg = cairo.LinearGradient(sx, y0, sx - 130, y0 + h_span)
        lg.add_color_stop_rgba(0, *rgb, alpha); lg.add_color_stop_rgba(1, *rgb, 0.0)
        ctx.set_source(lg)
        ctx.move_to(sx, y0); ctx.line_to(sx + 82, y0); ctx.line_to(sx - 55, y0 + h_span); ctx.line_to(sx - 138, y0 + h_span); ctx.close_path(); ctx.fill()

def draw_kurz_cloud(ctx, cx, cy, scale, col_top, col_bot, alpha=0.88):
    ctx.save(); ctx.translate(cx, cy); ctx.scale(scale, scale)
    ctx.new_path()
    ctx.arc(-28, 0, 18, math.pi * 0.5, math.pi * 1.5)
    ctx.arc(-10, -14, 24, math.pi * 1.05, math.pi * 1.95)
    ctx.arc(18, -8, 20, math.pi * 1.1, math.pi * 1.9)
    ctx.arc(32, 2, 16, -math.pi * 0.5, math.pi * 0.5)
    ctx.close_path()
    cg = cairo.LinearGradient(0, -38, 0, 18)
    cg.add_color_stop_rgba(0, *col_top, alpha); cg.add_color_stop_rgba(1, *col_bot, alpha)
    ctx.set_source(cg); ctx.fill(); ctx.restore()

def draw_radial_ring_gauge(ctx, cx, cy, pct, label, accent_rgb):
    r = 31.0
    ctx.save(); ctx.translate(cx, cy)
    ctx.set_source_rgba(0.05, 0.04, 0.16, 0.86); ctx.arc(0, 0, r + 9, 0, math.tau); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, 0.16); ctx.set_line_width(6.5); ctx.arc(0, 0, r, 0, math.tau); ctx.stroke()
    frac = clamp(pct / 100.0, 0.0, 1.0)
    if frac > 0.01:
        a0, a1 = -math.pi / 2.0, -math.pi / 2.0 + frac * math.tau
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgba(*accent_rgb, 0.42); ctx.set_line_width(13.0); ctx.arc(0, 0, r, a0, a1); ctx.stroke()
        ctx.set_source_rgb(*accent_rgb); ctx.set_line_width(6.5); ctx.arc(0, 0, r, a0, a1); ctx.stroke()
    draw_stroked_text(ctx, 0, 5, f"{int(round(pct))}%", 15, (1, 1, 1), 3.0)
    draw_stroked_text(ctx, 0, r + 24, label, 11.5, accent_rgb, 3.0)
    ctx.restore()

def draw_bubble(ctx, x, y, text, accent_rgb, prog):
    if prog <= 0.0 or prog >= 1.0: return
    sc = ease_out_back(prog / 0.20) if prog < 0.20 else 1.0
    al = (1.0 - (prog - 0.80) / 0.20) if prog > 0.80 else 1.0
    if al <= 0.02: return
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
    ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(19)
    ext = ctx.text_extents(text)
    bw, bh = ext.width + 28, 42
    round_rect(ctx, -bw / 2, -bh + 5, bw, bh, 21)
    ctx.set_source_rgba(0.08, 0.02, 0.16, 0.42 * al); ctx.fill()
    round_rect(ctx, -bw / 2, -bh, bw, bh, 21)
    ctx.set_source_rgba(0.05, 0.07, 0.18, 0.95 * al); ctx.fill_preserve()
    ctx.set_source_rgba(*accent_rgb, al); ctx.set_line_width(2.5); ctx.stroke()
    ctx.move_to(-6, 0); ctx.line_to(6, 0); ctx.line_to(0, 8); ctx.close_path()
    ctx.set_source_rgba(*accent_rgb, al); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, al)
    ctx.move_to(-ext.width / 2 - ext.x_bearing, -bh / 2 + ext.height / 2 - 2); ctx.show_text(text)
    ctx.restore()

def draw_natural_kurz_character(
    ctx, cx, ground_y, col, dark, hair, style, expr, pose, beat,
    rim_col, sh_rgb, pack_glow, walking=False, storm=0.0,
    hop_y=0.0, squash_x=1.0, squash_y=1.0, gaze=(1.0, 0.0), flash_boost=0.0
):
    SC = 1.62
    breath = math.sin(beat * math.pi * 1.4)
    stride = math.sin(beat * math.pi * 3.0) if walking else 0.0
    bob = abs(math.cos(beat * math.pi * 3.0)) * 5.0 if walking else 0.0

    body_lean = hip_drop = head_tilt = sh_slump = 0.0
    l_foot, r_foot = (-6.5, 36.0), (6.5, 36.0)
    l_hand, r_hand = (-15.0, -8.0), (18.0, -12.0)

    if walking:
        body_lean = 0.08 + abs(stride) * 0.04
        head_tilt = 0.04 * math.sin(beat * math.pi * 3.0)
        l_foot = (-6.5 - stride * 13.0, 36.0 - max(0.0, -stride) * 6.0)
        r_foot = (6.5 + stride * 13.0, 36.0 - max(0.0, stride) * 6.0)
        l_hand = (-15.0 - stride * 12.0, -6.0 + abs(stride) * 3.0)
        r_hand = (18.0 + stride * 12.0, -8.0 + abs(stride) * 3.0)
    elif pose == "angry":
        gest = math.sin(beat * math.pi * 4.0)
        body_lean = 0.14 + gest * 0.03
        head_tilt = 0.06
        l_foot, r_foot = (-10.0, 36.0), (11.0, 36.0)
        l_hand = (-18.0, -24.0 + gest * 6.0)
        r_hand = (26.0, -34.0 - gest * 9.0)
    elif pose == "selfie":
        sway = math.sin(beat * math.pi * 1.2)
        body_lean = -0.09 + sway * 0.025
        head_tilt = -0.10 + sway * 0.04
        l_foot, r_foot = (-8.5, 36.0), (8.0, 36.0)
        l_hand = (-16.0, -4.0 + breath * 1.5)
        r_hand = (25.0, -45.0 + math.sin(beat * 2.5) * 2.5)
    elif pose == "water":
        pour = math.sin(beat * math.pi * 2.0)
        body_lean = 0.13 + pour * 0.02
        hip_drop = 2.5
        head_tilt = 0.12 + pour * 0.03
        l_foot, r_foot = (-9.0, 36.0), (10.0, 36.0)
        l_hand = (6.0, -16.0 + pour * 1.5)
        r_hand = (25.0, -16.0 + pour * 3.5)
    elif pose == "brace":
        shiver = math.sin(beat * 22.0) * 1.5 * storm
        body_lean = 0.18 * storm + 0.05
        hip_drop = 5.0 * storm
        l_foot, r_foot = (-12.0, 36.0), (13.0, 36.0)
        l_hand = (-10.0 + shiver, -34.0)
        r_hand = (24.0 + shiver, -26.0)
    elif pose == "recoil":
        jolt = math.sin(beat * 18.0) * 2.5
        body_lean = -0.22; hip_drop = 4.0; head_tilt = -0.14
        l_foot, r_foot = (-11.0, 36.0), (12.0, 35.0)
        l_hand = (-22.0 + jolt, -48.0); r_hand = (22.0 - jolt, -48.0)
    elif pose in ("defeat", "exhausted"):
        sigh = math.sin(beat * math.pi * 1.1)
        body_lean = 0.10; hip_drop = 4.5 + sigh * 1.2; sh_slump = 4.0
        head_tilt = 0.24 + sigh * 0.04
        l_foot, r_foot = (-7.0, 36.0), (7.5, 36.0)
        l_hand = (-14.0, 6.0 + sigh * 1.5); r_hand = (13.0, 8.0 + sigh * 1.5)
    elif pose == "celebrate":
        wave = math.sin(beat * math.pi * 3.2)
        body_lean = wave * 0.04; head_tilt = -0.08 + wave * 0.05
        l_foot, r_foot = (-8.5, 36.0), (8.5, 36.0)
        l_hand = (-23.0 + wave * 4.0, -68.0 + abs(wave) * 3.0)
        r_hand = (23.0 - wave * 4.0, -68.0 + abs(wave) * 3.0)
    else:  # idle / calm talking
        sway = math.sin(beat * math.pi * 1.3)
        body_lean = sway * 0.025
        l_hand = (-15.0, -10.0 + sway * 2.5)
        r_hand = (22.0, -18.0 - sway * 3.5)

    ctx.save()
    ctx.translate(cx, ground_y)
    ctx.scale(SC * squash_x, SC * squash_y)
    ctx.translate(0, -39.5 - (bob + hop_y))

    sh_s = clamp(1.0 - (hop_y + bob) / 42.0, 0.52, 1.0)
    ctx.save(); ctx.translate(-2, 39.5 + bob + hop_y); ctx.scale(22.0 * sh_s, 4.6 * sh_s)
    ctx.set_source_rgba(*sh_rgb, 0.52 * sh_s); ctx.arc(0, 0, 1, 0, math.tau); ctx.fill(); ctx.restore()

    pelvis_y = 4.0 + hip_drop
    draw_smooth_limb(ctx, -5.5, pelvis_y, l_foot[0], l_foot[1], 18, 18, -0.35 if hip_drop > 5 else -0.22, 8.8, (0.14, 0.10, 0.28))
    draw_smooth_limb(ctx, 5.5, pelvis_y, r_foot[0], r_foot[1], 18, 18, 0.35 if hip_drop > 5 else 0.22, 8.8, (0.20, 0.16, 0.38))
    for bx, by in (l_foot, r_foot):
        round_rect(ctx, bx - 7.0, by - 1.5, 14.0, 7.2, 3.6); ctx.set_source_rgb(0.11, 0.08, 0.26); ctx.fill()
        ctx.set_source_rgb(*col); ctx.rectangle(bx - 5.2, by + 3.8, 10.4, 2.0); ctx.fill()

    ctx.save(); ctx.translate(0, pelvis_y); ctx.rotate(body_lean); ctx.translate(0, -4.0)

    pack_pulse = 0.85 + 0.15 * math.sin(beat * math.pi * 2.5)
    round_rect(ctx, -19.5, -31.0 + sh_slump, 8.5, 21.0, 4.2)
    ctx.set_source_rgb(*lerp_rgb(pack_glow, (1, 1, 1), 0.18 * pack_pulse)); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, 0.78); round_rect(ctx, -17.5, -28.0 + sh_slump, 2.5, 12.0, 1.2); ctx.fill()

    draw_smooth_limb(ctx, -11, -28 + sh_slump, l_hand[0], l_hand[1], 18, 17, -0.5, 7.6, dark)
    ctx.set_source_rgb(0.95, 0.78, 0.64); ctx.arc(l_hand[0], l_hand[1], 4.2, 0, math.tau); ctx.fill()

    ctx.save(); ctx.scale(1.0, 1.0 + breath * 0.018)
    round_rect(ctx, -14.0, -37.0 + sh_slump, 28.0, 44.0 - sh_slump * 0.4, 13.0)
    tg = cairo.RadialGradient(6, -26, 4, 0, -14, 34)
    tg.add_color_stop_rgb(0.0, *lerp_rgb(col, (1, 1, 1), 0.26 + flash_boost * 0.25))
    tg.add_color_stop_rgb(0.55, *col); tg.add_color_stop_rgb(1.0, *dark)
    ctx.set_source(tg); ctx.fill_preserve()
    ctx.save(); ctx.clip()
    eff_rim = lerp_rgb(rim_col, (0.85, 0.98, 1.0), flash_boost)
    ctx.set_source_rgba(*eff_rim, clamp(0.85 + flash_boost * 0.15, 0, 1)); ctx.set_line_width(2.6 + flash_boost * 1.4)
    ctx.move_to(11.5, -33 + sh_slump); ctx.curve_to(14.5, -20, 14.0, -6, 11.0, 4); ctx.stroke()
    ctx.restore(); ctx.restore()

    draw_smooth_limb(ctx, 11, -28 + sh_slump, r_hand[0], r_hand[1], 18, 17, 0.5, 7.6, col)
    ctx.set_source_rgb(0.98, 0.83, 0.70); ctx.arc(r_hand[0], r_hand[1], 4.2, 0, math.tau); ctx.fill()

    ctx.save(); ctx.translate(0, -56 + sh_slump); ctx.rotate(head_tilt)
    hg = cairo.RadialGradient(5, -6, 3, 0, 0, 19)
    hg.add_color_stop_rgb(0, 1.0, 0.88, 0.76); hg.add_color_stop_rgb(0.75, 0.97, 0.80, 0.65); hg.add_color_stop_rgb(1.0, 0.84, 0.62, 0.54)
    ctx.set_source(hg); ctx.arc(0, 0, 16.5, 0, math.tau); ctx.fill()
    ctx.set_source_rgb(*hair); ctx.arc(0, -2, 17.2, math.pi * 0.95, math.pi * 2.05); ctx.fill()
    if style == "spiky":
        w_hair = -storm * 7.5 + math.sin(beat * 16.0) * storm * 3.0
        ctx.move_to(-10, -14); ctx.line_to(-4 + w_hair, -29); ctx.line_to(3 + w_hair * 0.5, -17)
        ctx.line_to(11 + w_hair, -27); ctx.line_to(14, -12); ctx.fill()
    ctx.set_source_rgba(*eff_rim, 0.72); ctx.set_line_width(2.2); ctx.arc(0, -2, 14.5, math.pi * 1.25, math.pi * 1.82); ctx.stroke()

    gx = 4.2 + clamp(gaze[0], -1.0, 1.0) * 1.3
    gy = clamp(gaze[1], -1.0, 1.0) * 1.5
    ctx.set_source_rgba(1.0, 0.36, 0.54, 0.34 if expr in ("happy", "smug") else 0.24)
    ctx.arc(gx - 6.5, 4.5, 3.0, 0, math.tau); ctx.fill(); ctx.arc(gx + 6.5, 4.5, 3.0, 0, math.tau); ctx.fill()

    b_mod = (beat + (0.9 if style == "glasses" else 0.0)) % 3.6
    blink = (b_mod < 0.13) or (0.28 < b_mod < 0.39 and (int(beat / 3.6) % 3 == 0))
    el, er = (gx - 4.4, 0.5), (gx + 4.4, 0.5)
    if expr == "happy":
        ctx.set_source_rgb(*INK); ctx.set_line_width(2.4); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for ex, ey in (el, er): ctx.arc(ex, ey + 1.2, 3.2, math.pi * 1.15, math.pi * 1.85); ctx.stroke()
    elif expr == "shock":
        ctx.set_source_rgb(1, 1, 1); ctx.arc(el[0], el[1], 4.2, 0, math.tau); ctx.fill(); ctx.arc(er[0], er[1], 4.2, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(*INK); ctx.arc(el[0] + gaze[0] * 1.2, el[1] + gy, 1.4, 0, math.tau); ctx.fill()
        ctx.arc(er[0] + gaze[0] * 1.2, er[1] + gy, 1.4, 0, math.tau); ctx.fill()
    elif blink:
        ctx.set_source_rgb(*INK); ctx.set_line_width(2.2)
        for ex, ey in (el, er): ctx.move_to(ex - 3.0, ey); ctx.line_to(ex + 3.0, ey); ctx.stroke()
    else:
        ctx.set_source_rgb(*INK)
        ctx.arc(el[0] + gaze[0] * 0.9, el[1] + gy, 3.0, 0, math.tau); ctx.fill()
        ctx.arc(er[0] + gaze[0] * 0.9, er[1] + gy, 3.0, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(1, 1, 1)
        ctx.arc(el[0] + 1.0 + gaze[0] * 0.9, el[1] - 1.0 + gy, 1.15, 0, math.tau); ctx.fill()
        ctx.arc(er[0] + 1.0 + gaze[0] * 0.9, er[1] - 1.0 + gy, 1.15, 0, math.tau); ctx.fill()

    ctx.set_source_rgb(*hair); ctx.set_line_width(1.9); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    if expr in ("worried", "defeat", "exhausted", "shock"):
        ctx.move_to(el[0] - 2.8, el[1] - 4.5); ctx.line_to(el[0] + 2.4, el[1] - 6.2); ctx.stroke()
        ctx.move_to(er[0] - 2.4, er[1] - 6.2); ctx.line_to(er[0] + 2.8, er[1] - 4.5); ctx.stroke()
    elif expr in ("determined", "angry"):
        ctx.move_to(el[0] - 2.6, el[1] - 5.6); ctx.line_to(el[0] + 2.4, el[1] - 4.0); ctx.stroke()
        ctx.move_to(er[0] - 2.4, er[1] - 4.0); ctx.line_to(er[0] + 2.6, er[1] - 5.6); ctx.stroke()

    if style == "glasses":
        ctx.set_source_rgb(0.78, 0.98, 1.0); ctx.set_line_width(1.7)
        ctx.arc(el[0], el[1], 4.8, 0, math.tau); ctx.stroke(); ctx.arc(er[0], er[1], 4.8, 0, math.tau); ctx.stroke()
        ctx.move_to(el[0] + 4.8, el[1]); ctx.line_to(er[0] - 4.8, er[1]); ctx.stroke()

    ctx.set_source_rgb(0.28, 0.10, 0.14); ctx.set_line_width(1.9); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    if expr == "shock": ctx.arc(gx, 7.6, 3.4, 0, math.tau); ctx.fill()
    elif expr == "happy":
        ctx.arc(gx, 5.8, 4.4, 0.08 * math.pi, 0.92 * math.pi); ctx.fill()
        ctx.set_source_rgb(1.0, 0.56, 0.64); ctx.arc(gx, 8.6, 2.0, math.pi, math.tau); ctx.fill()
    elif expr in ("worried", "defeat", "exhausted", "angry"):
        ctx.arc(gx, 10.2, 3.4, math.pi * 1.18, math.pi * 1.82); ctx.stroke()
    else:
        ctx.move_to(gx - 2.4, 7.4); ctx.line_to(gx + 2.4, 7.0); ctx.stroke()

    ctx.restore(); ctx.restore(); ctx.restore()

# ============================================================
# CREATIVE STUDIO UPGRADES: ORGANIC FOLIAGE, SEAMLESS DAWN LOOP,
# X-RAY LENS & KINETIC WORD POP
# ============================================================
def draw_timelapse_celestial_smooth(ctx, W, y_base, beat, storm, sun_rgb):
    """Seamless celestial sun/moon arc: moon sets cleanly below horizon well before
    the loop seam, and morning sun rises smoothly with horizon fade (ZERO pop!)."""
    cycle = (beat / 8.0) % 1.0
    vis = clamp(1.0 - storm * 1.2, 0.0, 1.0)
    if cycle < 0.62:
        u = cycle / 0.62
        ang = lerp(math.pi * 1.04, -math.pi * 0.04, u)
        cx = W * 0.5 + math.cos(ang) * 310.0
        cy = y_base + 235.0 + math.sin(ang) * 190.0
        h_fade = math.sin(u * math.pi) ** 0.55
        if vis * h_fade > 0.02:
            draw_cosmic_halo(ctx, cx, cy, 24, sun_rgb, beat, alpha=0.30 * vis * h_fade)
            ctx.set_source_rgba(1.0, 0.96, 0.78, 0.88 * vis * h_fade); ctx.arc(cx, cy, 15.5, 0, math.tau); ctx.fill()
        return math.cos(ang)
    else:
        u = clamp((cycle - 0.66) / 0.28, 0.0, 1.0)
        ang = lerp(math.pi * 1.04, -math.pi * 0.04, u)
        cx = W * 0.5 + math.cos(ang) * 305.0
        cy = y_base + 235.0 + math.sin(ang) * 185.0
        h_fade = math.sin(u * math.pi) ** 0.75 if (0.66 < cycle < 0.94) else 0.0
        if vis * h_fade > 0.02:
            ctx.save(); ctx.translate(cx, cy)
            ctx.set_source_rgba(0.85, 0.95, 1.0, 0.76 * vis * h_fade); ctx.arc(0, 0, 12.5, 0, math.tau); ctx.fill()
            ctx.set_source_rgba(0.08, 0.10, 0.28, 0.85 * vis * h_fade); ctx.arc(5, -3, 10.5, 0, math.tau); ctx.fill()
            ctx.restore()
        return -0.6

def draw_organic_foliage_tufts(ctx, W, y_ground, beat, storm, pan_reset, tint_lit, tint_mid, tint_dark, sh_rgb):
    """Asymmetrical rooted grass/fern tufts blended into panel lighting & parallax (never pasted stickers)."""
    sw = math.sin(beat * math.pi * 1.0) * (4.0 + storm * 12.0) - storm * 9.0
    span = W + 160.0
    tufts = [
        (42.0,  1.00,  1, [(-28, 46, -14, 14), (-8, 62, 16, 16), (14, 38, 28, 12)]),
        (678.0, 0.92, -1, [(-24, 42, -12, 13), (-4, 58, 18, 15), (16, 34, 26, 11)]),
        (165.0, 0.55,  1, [(-14, 24, -8, 8), (2, 32, 10, 9)]),
        (560.0, 0.52, -1, [(-12, 22, -6, 8), (4, 28, 12, 8)]),
    ]
    for bx0, sc, flp, blades in tufts:
        bx = ((bx0 - pan_reset) % span) - 80.0
        for draw_x in (bx, bx + span):
            if draw_x < -120 or draw_x > W + 120: continue
            ctx.save(); ctx.translate(draw_x, y_ground + 3.0); ctx.scale(flp * sc, sc)
            ctx.save(); ctx.translate(0, 3.0); ctx.scale(34, 5.5)
            ctx.set_source_rgba(*sh_rgb, 0.42); ctx.arc(0, 0, 1, 0, math.tau); ctx.fill(); ctx.restore()
            for idx_b, (dx, bh, lean, bw) in enumerate(blades):
                tip_x = dx + lean + sw * (bh / 55.0); tip_y = -bh
                ctx.new_path(); ctx.move_to(dx - bw * 0.55, 4)
                ctx.curve_to(dx - bw * 0.2, -bh * 0.48, tip_x - bw * 0.25, tip_y + bh * 0.14, tip_x, tip_y)
                ctx.curve_to(tip_x + bw * 0.12, tip_y + bh * 0.28, dx + bw * 0.55, -bh * 0.35, dx + bw * 0.55, 4); ctx.close_path()
                bg = cairo.LinearGradient(dx, tip_y, dx, 6)
                bg.add_color_stop_rgb(0.0, *(tint_lit if idx_b == 1 else lerp_rgb(tint_lit, tint_mid, 0.35)))
                bg.add_color_stop_rgb(0.55, *tint_mid); bg.add_color_stop_rgb(1.0, *tint_dark)
                ctx.set_source(bg); ctx.fill()
                ctx.set_source_rgba(*tint_lit, 0.55); ctx.set_line_width(1.6); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
                ctx.move_to(dx, 2); ctx.curve_to(dx + lean * 0.3, -bh * 0.45, tip_x - lean * 0.15, tip_y + bh * 0.2, tip_x, tip_y); ctx.stroke()
            ctx.save(); ctx.scale(26, 7.0); ctx.set_source_rgb(*tint_dark); ctx.arc(0, 0.4, 1, math.pi, math.tau); ctx.fill(); ctx.restore()
            ctx.restore()

def draw_xray_lens_frame(ctx, cx, cy, rad, accent_rgb, alpha=1.0):
    """Draws the luminous X-Ray / Cutaway Lens ring rim (clip to ctx.arc(cx, cy, rad, 0, tau) before drawing inner hidden layer)."""
    if alpha <= 0.02: return
    ctx.save()
    ctx.set_source_rgba(*accent_rgb, 0.28 * alpha); ctx.set_line_width(10.0)
    ctx.arc(cx, cy, rad, 0, math.tau); ctx.stroke()
    ctx.set_source_rgba(1, 1, 1, 0.90 * alpha); ctx.set_line_width(2.6)
    ctx.arc(cx, cy, rad, 0, math.tau); ctx.stroke()
    ctx.restore()

def draw_kinetic_phrase(ctx, cx, y, words, highlight_idx, size, base_rgb, accent_rgb, prog, font_family="DejaVu Sans"):
    """Restrained beat-synced word-by-word kinetic phrase with 1 highlighted key word."""
    ctx.save()
    ctx.select_font_face(font_family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    widths = [ctx.text_extents(w + " ").x_advance for w in words]
    total_w = sum(widths) - ctx.text_extents(" ").x_advance
    cur_x = cx - total_w / 2.0
    for i, w in enumerate(words):
        wp = clamp((prog * len(words) - i), 0.0, 1.0)
        if wp > 0.02:
            sc = ease_out_back(wp)
            col = accent_rgb if i == highlight_idx else base_rgb
            ctx.save()
            wx = cur_x + widths[i] * 0.42
            ctx.translate(wx, y); ctx.scale(sc, sc)
            draw_stroked_text(ctx, 0, 0, w, size, col, stroke_w=size * 0.16)
            ctx.restore()
        cur_x += widths[i]
    ctx.restore()

# ============================================================
# MANDATORY QUALITY-FLOOR CINEMA CHARACTER RIG (INVISIBLE ROOTS STANDARD)
# Always use this rig (with customized costume/hair/silhouette/props/palette)
# so every episode preserves radial shading, glowing energy pack, rim lights,
# dynamic brows/blinks, gripped hands, and spring-damped 60fps acting!
# ============================================================
def target_pose_kinematics(pose, beat, walking=False, storm=0.0):
    breath = math.sin(beat * math.pi * 1.5)
    walk_spd = 5.0 if pose == "chase" else 3.0
    stride = math.sin(beat * math.pi * walk_spd) if (walking or pose == "chase") else 0.0
    bob = abs(math.cos(beat * math.pi * walk_spd)) * (7.0 if pose == "chase" else 5.0) if (walking or pose == "chase") else 0.0
    k = {"lean": 0.0, "hip": 0.0, "head": 0.0, "slump": 0.0, "bob": bob,
         "lfx": -6.5, "lfy": 36.0, "rfx": 6.5, "rfy": 36.0,
         "lhx": -15.0, "lhy": -8.0, "rhx": 18.0, "rhy": -12.0}
    if pose == "chase":
        k.update(lean=0.28 + abs(stride) * 0.05, head=-0.10,
                 lfx=-8.0 - stride * 18.0, lfy=36.0 - max(0.0, -stride) * 9.0,
                 rfx=8.0 + stride * 18.0, rfy=36.0 - max(0.0, stride) * 9.0,
                 lhx=24.0 + stride * 6.0, lhy=-32.0, rhx=32.0 - stride * 6.0, rhy=-26.0)
    elif pose == "slip_antic":
        k.update(lean=-0.22, hip=4.0, head=-0.06, lfx=-6.0, lfy=36.0, rfx=20.0, rfy=32.0, lhx=-20.0, lhy=-26.0, rhx=22.0, rhy=-30.0)
    elif pose == "slip":
        k.update(lean=-0.72, hip=14.0, head=-0.18, lfx=14.0, lfy=20.0, rfx=22.0, rfy=10.0, lhx=-22.0, lhy=-38.0, rhx=18.0, rhy=-46.0)
    elif pose == "sit_defeat":
        sigh = math.sin(beat * math.pi * 1.0)
        k.update(lean=0.14, hip=26.0, slump=4.5, head=0.28 + sigh * 0.04, lfx=16.0, lfy=36.0, rfx=28.0, rfy=35.0, lhx=-6.0, lhy=12.0, rhx=18.0, rhy=-6.0 + sigh * 1.5)
    elif walking:
        k.update(lean=0.08 + abs(stride) * 0.04, head=0.04 * math.sin(beat * math.pi * 3.0),
                 lfx=-6.5 - stride * 13.0, lfy=36.0 - max(0.0, -stride) * 6.0,
                 rfx=6.5 + stride * 13.0, rfy=36.0 - max(0.0, stride) * 6.0,
                 lhx=-15.0 - stride * 12.0, lhy=-6.0 + abs(stride) * 3.0,
                 rhx=18.0 + stride * 10.0, rhy=-10.0 + abs(stride) * 3.0)
    elif pose == "work":
        w = math.sin(beat * math.pi * 5.0)
        k.update(lean=0.14 + w * 0.02, hip=3.0, head=0.12, lfx=-9.0, lfy=36.0, rfx=9.5, rfy=36.0, lhx=12.0, lhy=-22.0 + w * 4.0, rhx=26.0, rhy=-24.0 - w * 6.0)
    elif pose == "crouch":
        k.update(lean=0.18, hip=10.0, head=0.14, lfx=-10.0, lfy=36.0, rfx=10.0, rfy=36.0, lhx=-14.0, lhy=-2.0, rhx=18.0, rhy=4.0)
    elif pose == "celebrate":
        wave = math.sin(beat * math.pi * 2.0)
        k.update(lean=wave * 0.04, head=-0.08 + wave * 0.05, lfx=-8.5, lfy=36.0, rfx=8.5, rfy=36.0, lhx=-23.0 + wave * 4.0, lhy=-68.0 + abs(wave) * 3.0, rhx=23.0 - wave * 4.0, rhy=-68.0 + abs(wave) * 3.0)
    elif pose == "awe":
        k.update(lean=-0.04, head=-0.16, lfx=-8.0, lfy=36.0, rfx=8.0, rfy=36.0, lhx=-16.0, lhy=-24.0, rhx=22.0, rhy=-30.0)
    return k

def smooth_kin(state, target, dt, snap=False):
    if snap or state is None:
        return dict(target)
    a = 1.0 - math.exp(-dt * 16.0)
    return {key: lerp(state[key], target[key], a) for key in target}

def draw_cinema_character(
    ctx, cx, ground_y, col, dark, hair, style, expr, pose, kin, beat,
    rim_col, sh_rgb, pack_glow, facing=1, storm=0.0, hop_y=0.0,
    squash_x=1.0, squash_y=1.0, gaze=(1.0, 0.0), flash_boost=0.0,
    dizzy=False, sun_dir=0.5, costume="jacket", sil_x=1.0, scale=1.62
):
    """Flagship Invisible-Roots-Standard Cinema Character Rig.
    Supports rich costume variants (jacket, apron, hoodie, blazer, explorer),
    hair/accessories (spiky, glasses, bun, bob, cap, headlamp), sun-driven rim light,
    glowing energy capsule pack, gripped hands with thumb, dynamic brows & double-blinks."""
    breath = math.sin(beat * math.pi * 1.5)
    body_lean, hip_drop, head_tilt, sh_slump, bob = kin["lean"], kin["hip"], kin["head"], kin["slump"], kin["bob"]
    l_foot, r_foot = (kin["lfx"], kin["lfy"]), (kin["rfx"], kin["rfy"])
    l_hand, r_hand = (kin["lhx"], kin["lhy"]), (kin["rhx"], kin["rhy"])

    ctx.save()
    ctx.translate(cx, ground_y)
    ctx.scale(facing * scale * sil_x * squash_x, scale * squash_y)
    ctx.translate(0, -39.5 - (bob + hop_y))

    sh_s = clamp(1.0 - (hop_y + bob) / 42.0, 0.52, 1.0)
    sh_w = 28.0 if pose == "sit_defeat" else 22.0
    ctx.save(); ctx.translate(4 if pose == "sit_defeat" else -2, 39.5 + bob + hop_y); ctx.scale(sh_w * sh_s, 4.6 * sh_s)
    ctx.set_source_rgba(*sh_rgb, 0.52 * sh_s); ctx.arc(0, 0, 1, 0, math.tau); ctx.fill(); ctx.restore()

    pelvis_y = 4.0 + hip_drop
    leg_bend_l = -0.55 if pose == "sit_defeat" else (-0.35 if hip_drop > 5 else -0.22)
    leg_bend_r = -0.45 if pose == "sit_defeat" else (0.35 if hip_drop > 5 else 0.22)
    draw_smooth_limb(ctx, -5.5, pelvis_y, l_foot[0], l_foot[1], 18, 18, leg_bend_l, 8.8, (0.22, 0.18, 0.42))
    draw_smooth_limb(ctx, 5.5, pelvis_y, r_foot[0], r_foot[1], 18, 18, leg_bend_r, 8.8, (0.28, 0.24, 0.50))
    for bx, by in (l_foot, r_foot):
        round_rect(ctx, bx - 7.0, by - 1.5, 14.0, 7.2, 3.6); ctx.set_source_rgb(0.11, 0.08, 0.26); ctx.fill()
        ctx.set_source_rgb(*col); ctx.rectangle(bx - 5.2, by + 3.8, 10.4, 2.0); ctx.fill()

    ctx.save(); ctx.translate(0, pelvis_y); ctx.rotate(body_lean); ctx.translate(0, -4.0)

    if costume in ("jacket", "explorer"):
        fl1 = math.sin((beat - 0.12) * math.pi * (3.0 + storm * 6.0)) * (3.0 + storm * 7.0)
        ctx.set_source_rgb(*rim_col); ctx.set_line_width(4.2); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(-8, -32 + sh_slump); ctx.curve_to(-18, -30 + fl1, -26 - storm * 8, -22 + fl1 * 1.4, -32 - storm * 12, -16 + fl1); ctx.stroke()

    pack_pulse = 0.85 + 0.15 * math.sin(beat * math.pi * 2.0)
    round_rect(ctx, -19.5, -31.0 + sh_slump, 8.5, 21.0, 4.2)
    ctx.set_source_rgb(*lerp_rgb(pack_glow, (1, 1, 1), 0.18 * pack_pulse)); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, 0.78); round_rect(ctx, -17.5, -28.0 + sh_slump, 2.5, 12.0, 1.2); ctx.fill()

    draw_smooth_limb(ctx, -11, -28 + sh_slump, l_hand[0], l_hand[1], 18, 17, -0.5, 7.6, dark)
    ctx.set_source_rgb(0.95, 0.78, 0.64); ctx.arc(l_hand[0], l_hand[1], 4.2, 0, math.tau); ctx.fill()

    ctx.save(); ctx.scale(1.0, 1.0 + breath * 0.018)
    round_rect(ctx, -14.0, -37.0 + sh_slump, 28.0, 44.0 - sh_slump * 0.4, 13.0)
    tg = cairo.RadialGradient(6 * clamp(sun_dir, -1, 1), -26, 4, 0, -14, 34)
    tg.add_color_stop_rgb(0.0, *lerp_rgb(col, (1, 1, 1), 0.26 + flash_boost * 0.25))
    tg.add_color_stop_rgb(0.55, *col); tg.add_color_stop_rgb(1.0, *dark)
    ctx.set_source(tg); ctx.fill_preserve()
    ctx.save(); ctx.clip()
    if costume == "apron":
        ctx.set_source_rgba(0.06, 0.28, 0.46, 0.82); round_rect(ctx, -9.0, -24.0 + sh_slump, 18.0, 32.0, 4.0); ctx.fill()
        ctx.set_source_rgba(0.0, 0.96, 0.88, 0.75); round_rect(ctx, -5.0, -12.0 + sh_slump, 10.0, 7.0, 2.5); ctx.fill()
    elif costume == "blazer":
        ctx.set_source_rgb(0.96, 0.94, 0.88); ctx.move_to(-6, -37 + sh_slump); ctx.line_to(1, -18 + sh_slump); ctx.line_to(8, -37 + sh_slump); ctx.close_path(); ctx.fill()
    elif costume == "hoodie":
        ctx.set_source_rgba(1, 1, 1, 0.85); ctx.set_line_width(1.6); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(-2.5, -35 + sh_slump); ctx.line_to(-3, -22 + sh_slump); ctx.move_to(3.5, -35 + sh_slump); ctx.line_to(4, -22 + sh_slump); ctx.stroke()
    else:
        ctx.set_source_rgba(1, 1, 1, 0.35); ctx.rectangle(2.5, -37 + sh_slump, 2.4, 44); ctx.fill()
    eff_rim = lerp_rgb(rim_col, (0.85, 0.98, 1.0), flash_boost)
    rim_side = 1.0 if sun_dir >= -0.1 else -1.0
    ctx.set_source_rgba(*eff_rim, clamp(0.85 + flash_boost * 0.15, 0, 1)); ctx.set_line_width(2.6 + flash_boost * 1.4)
    ctx.move_to(rim_side * 11.5, -33 + sh_slump); ctx.curve_to(rim_side * 14.5, -20, rim_side * 14.0, -6, rim_side * 11.0, 4); ctx.stroke()
    ctx.restore(); ctx.restore()

    draw_smooth_limb(ctx, 11, -28 + sh_slump, r_hand[0], r_hand[1], 18, 17, 0.5, 7.6, col)
    ctx.set_source_rgb(0.98, 0.83, 0.70); ctx.arc(r_hand[0], r_hand[1], 4.2, 0, math.tau); ctx.fill()
    ctx.arc(r_hand[0] - 2.6, r_hand[1] - 2.2, 1.9, 0, math.tau); ctx.fill()

    ctx.save(); ctx.translate(0, -56 + sh_slump); ctx.rotate(head_tilt)
    if style == "bun":
        ctx.set_source_rgb(*hair); ctx.arc(-9, -18, 7.5, 0, math.tau); ctx.fill()
    hg = cairo.RadialGradient(5 * clamp(sun_dir, -1, 1), -6, 3, 0, 0, 19)
    hg.add_color_stop_rgb(0, 1.0, 0.88, 0.76); hg.add_color_stop_rgb(0.75, 0.97, 0.80, 0.65); hg.add_color_stop_rgb(1.0, 0.84, 0.62, 0.54)
    ctx.set_source(hg); ctx.arc(0, 0, 16.5, 0, math.tau); ctx.fill()
    ctx.set_source_rgb(*hair); ctx.arc(0, -2, 17.2, math.pi * 0.95, math.pi * 2.05); ctx.fill()
    if style == "spiky":
        w_hair = -storm * 7.5 + math.sin(beat * 16.0) * storm * 3.0
        ctx.move_to(-10, -14); ctx.line_to(-4 + w_hair, -29); ctx.line_to(3 + w_hair * 0.5, -17)
        ctx.line_to(11 + w_hair, -27); ctx.line_to(14, -12); ctx.fill()
    elif style == "bob":
        ctx.arc(-13, 3, 6.5, 0, math.tau); ctx.fill()
    elif style == "cap":
        ctx.set_source_rgb(*col); ctx.arc(0, -4, 17.5, math.pi * 1.0, math.pi * 2.0); ctx.fill()
        round_rect(ctx, 2, -8, 19, 4.5, 2.2); ctx.fill()
    ctx.set_source_rgba(*eff_rim, 0.72); ctx.set_line_width(2.2); ctx.arc(0, -2, 14.5, math.pi * 1.25, math.pi * 1.82); ctx.stroke()

    if dizzy:
        for di in range(3):
            da = beat * 6.5 + di * math.tau / 3.0
            ctx.set_source_rgb(1.0, 0.90, 0.35); ctx.arc(math.cos(da) * 18.0, -24.0 + math.sin(da) * 5.0, 2.8, 0, math.tau); ctx.fill()

    gx = 4.2 + clamp(gaze[0], -1.0, 1.0) * 1.3; gy = clamp(gaze[1], -1.0, 1.0) * 1.5
    ctx.set_source_rgba(1.0, 0.36, 0.54, 0.34 if expr in ("happy", "smug", "awe") else 0.24)
    ctx.arc(gx - 6.5, 4.5, 3.0, 0, math.tau); ctx.fill(); ctx.arc(gx + 6.5, 4.5, 3.0, 0, math.tau); ctx.fill()

    b_mod = (beat + (1.0 if style == "glasses" else 0.0)) % 4.0
    blink = (b_mod < 0.13)
    el, er = (gx - 4.4, 0.5), (gx + 4.4, 0.5)
    if expr == "happy":
        ctx.set_source_rgb(*INK); ctx.set_line_width(2.4); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for ex, ey in (el, er): ctx.arc(ex, ey + 1.2, 3.2, math.pi * 1.15, math.pi * 1.85); ctx.stroke()
    elif expr == "shock":
        ctx.set_source_rgb(1, 1, 1); ctx.arc(el[0], el[1], 4.2, 0, math.tau); ctx.fill(); ctx.arc(er[0], er[1], 4.2, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(*INK); ctx.arc(el[0] + gaze[0] * 1.2, el[1] + gy, 1.4, 0, math.tau); ctx.fill(); ctx.arc(er[0] + gaze[0] * 1.2, er[1] + gy, 1.4, 0, math.tau); ctx.fill()
    elif expr == "awe":
        ctx.set_source_rgb(*INK); ctx.arc(el[0], el[1], 3.4, 0, math.tau); ctx.fill(); ctx.arc(er[0], er[1], 3.4, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(1.0, 0.96, 0.55); ctx.arc(el[0] + 1.0, el[1] - 1.0, 1.6, 0, math.tau); ctx.fill(); ctx.arc(er[0] + 1.0, er[1] - 1.0, 1.6, 0, math.tau); ctx.fill()
    elif blink:
        ctx.set_source_rgb(*INK); ctx.set_line_width(2.2)
        for ex, ey in (el, er): ctx.move_to(ex - 3.0, ey); ctx.line_to(ex + 3.0, ey); ctx.stroke()
    else:
        ctx.set_source_rgb(*INK); ctx.arc(el[0] + gaze[0] * 0.9, el[1] + gy, 3.0, 0, math.tau); ctx.fill(); ctx.arc(er[0] + gaze[0] * 0.9, er[1] + gy, 3.0, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(1, 1, 1); ctx.arc(el[0] + 1.0 + gaze[0] * 0.9, el[1] - 1.0 + gy, 1.15, 0, math.tau); ctx.fill(); ctx.arc(er[0] + 1.0 + gaze[0] * 0.9, er[1] - 1.0 + gy, 1.15, 0, math.tau); ctx.fill()

    if style == "glasses":
        ctx.set_source_rgb(0.78, 0.98, 1.0); ctx.set_line_width(1.7)
        ctx.arc(el[0], el[1], 4.8, 0, math.tau); ctx.stroke(); ctx.arc(er[0], er[1], 4.8, 0, math.tau); ctx.stroke()
        ctx.move_to(el[0] + 4.8, el[1]); ctx.line_to(er[0] - 4.8, er[1]); ctx.stroke()

    ctx.set_source_rgb(0.28, 0.10, 0.14); ctx.set_line_width(1.9); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    if expr == "shock": ctx.arc(gx, 7.6, 3.4, 0, math.tau); ctx.fill()
    elif expr in ("happy", "awe"):
        ctx.arc(gx, 5.8, 4.4, 0.08 * math.pi, 0.92 * math.pi); ctx.fill()
        ctx.set_source_rgb(1.0, 0.56, 0.64); ctx.arc(gx, 8.6, 2.0, math.pi, math.tau); ctx.fill()
    elif expr in ("worried", "defeat"):
        ctx.arc(gx, 10.2, 3.4, math.pi * 1.18, math.pi * 1.82); ctx.stroke()
    else:
        ctx.move_to(gx - 2.4, 7.4); ctx.line_to(gx + 2.4, 7.0); ctx.stroke()
    ctx.restore(); ctx.restore(); ctx.restore()

# ============================================================
# 6 BESPOKE BIOME PALETTES (HONORED BY FORMAT B & BESPOKE SCRIPTS)
# ============================================================
BIOME_PRESETS = {
    "botanical": {
        "sky": ("#041538", "#086E8C", "#00D4C8"),
        "hill_far": ("#0F9EB8", "#0A3875"), "hill_mid": ("#0F7094", "#082452"), "hill_rim": "#5CE1E6",
        "strata": ("#3D1E5E", "#281244", "#180A30", "#0B041E"),
        "rim": "#A3E635", "shadow": "#071436", "pack": "#FFD166", "sun": "#00F5D4",
    },
    "rose_dusk": {
        "sky": ("#1A0A32", "#8B225A", "#FF6B8B"),
        "hill_far": ("#A83375", "#471447"), "hill_mid": ("#752161", "#2E0D38"), "hill_rim": "#FF8FA3",
        "strata": ("#681E48", "#4B143A", "#310B2C", "#1B051D"),
        "rim": "#FFD166", "shadow": "#360A36", "pack": "#00F0FF", "sun": "#FF8FA3",
    },
    "cosmic": {
        "sky": ("#09041E", "#3B1266", "#FF6B9D"),
        "hill_far": ("#5B21B6", "#1E1B4B"), "hill_mid": ("#3B0764", "#12052E"), "hill_rim": "#F472B6",
        "strata": ("#2E1065", "#1E0B4A", "#130730", "#09031C"),
        "rim": "#38BDF8", "shadow": "#180636", "pack": "#FFD166", "sun": "#F472B6",
    },
    "ocean": {
        "sky": ("#02182B", "#0A5C75", "#48CAE4"),
        "hill_far": ("#0077B6", "#03045E"), "hill_mid": ("#023E8A", "#02183A"), "hill_rim": "#90E0EF",
        "strata": ("#0A2E4D", "#072038", "#041426", "#020B17"),
        "rim": "#90E0EF", "shadow": "#021836", "pack": "#FFD166", "sun": "#48CAE4",
    },
    "neon_city": {
        "sky": ("#0B1026", "#1E2952", "#38BDF8"),
        "hill_far": ("#334155", "#0F172A"), "hill_mid": ("#1E293B", "#090D1A"), "hill_rim": "#38BDF8",
        "strata": ("#1E1B4B", "#141236", "#0D0B24", "#060514"),
        "rim": "#38BDF8", "shadow": "#090D24", "pack": "#FF4D8D", "sun": "#38BDF8",
    },
    "cozy_studio": {
        "sky": ("#24112B", "#6E2B4B", "#FFB703"),
        "hill_far": ("#9D4E6C", "#3D182F"), "hill_mid": ("#6D2E46", "#26101E"), "hill_rim": "#FFD166",
        "strata": ("#4A1D33", "#361425", "#240C18", "#14060E"),
        "rim": "#FFD166", "shadow": "#2B0C1F", "pack": "#00F5D4", "sun": "#FFB703",
    },
    "desert_temple": {
        "sky": ("#1F0D2E", "#B5384B", "#FFD166"),
        "hill_far": ("#C44555", "#4A152C"), "hill_mid": ("#8B2942", "#2C0B1E"), "hill_rim": "#FFD166",
        "strata": ("#5A1D3D", "#40132C", "#2A0B1E", "#160510"),
        "rim": "#FFD166", "shadow": "#2E0A20", "pack": "#00F5D4", "sun": "#FFD166",
    },
}

def resolve_panel_biome(panel, default_key="botanical"):
    b = dict(BIOME_PRESETS.get(panel.get("biome", default_key), BIOME_PRESETS[default_key]))
    # Allow explicit story.json color overrides (bg_top, bg_mid, bg_bot, rim_color, pack_color)!
    sky0 = panel.get("bg_top", b["sky"][0])
    sky2 = panel.get("bg_bot", b["sky"][2])
    sky1 = panel.get("bg_mid", b["sky"][1] if "bg_top" not in panel else sky0)
    b["sky"] = (sky0, sky1, sky2)
    if "rim_color" in panel: b["rim"] = panel["rim_color"]
    if "pack_color" in panel: b["pack"] = panel["pack_color"]
    return b
