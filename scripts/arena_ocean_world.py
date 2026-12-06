#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
arena_ocean_world.py — PyxisMetafora v17.0.0 Deep-Sea 3-Biome Ocean World & HUD Renderer
Split out from arena_ocean_dive.py to enforce the <600-line modular architecture law.
"""
import math
import sys
from pathlib import Path
import cairo
import cv2
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import cinema_stage_engine as cse
import world_optics_physics as wop
import arena_craft_layers as acl

W, H = 720, 1280
SURFACE_Y = 390.0
METER_PX = 16.0
MAX_DEPTH = 102.0
WORLD_H = int(SURFACE_Y + MAX_DEPTH * METER_PX + 240)
BRAND_FONT = cse.resolve_brand_font("display")
CTA_Y_TOP = 156.0
CTA_HEIGHT = 152.0

def clamp(v, a, b):
    return a if v < a else (b if v > b else v)


def lerp(a, b, t):
    return a + (b - a) * clamp(t, 0.0, 1.0)


def lerp_rgb(c1, c2, t):
    u = clamp(t, 0.0, 1.0)
    return (c1[0] + (c2[0] - c1[0]) * u, c1[1] + (c2[1] - c1[1]) * u, c1[2] + (c2[2] - c1[2]) * u)


def smoothstep(t):
    x = clamp(t, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def smootherstep(t):
    x = clamp(t, 0.0, 1.0)
    return x * x * x * (x * (x * 6.0 - 15.0) + 10.0)


def ease_out_back(t):
    x = clamp(t, 0.0, 1.0)
    c1, c3 = 1.70158, 2.70158
    return 1.0 + c3 * ((x - 1.0) ** 3) + c1 * ((x - 1.0) ** 2)


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def depth_to_y(m):
    return SURFACE_Y + m * METER_PX


def round_rect(ctx, x, y, w, h, r):
    r = min(r, w * 0.5, h * 0.5)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi * 0.5, 0.0)
    ctx.arc(x + w - r, y + h - r, r, 0.0, math.pi * 0.5)
    ctx.arc(x + r, y + h - r, r, math.pi * 0.5, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, math.pi * 1.5)
    ctx.close_path()


def _clamp_label_to_screen(ctx, x, y, pw, ph, margin=14.0):
    """Labels live in world space under a camera transform. If the label's anchor is on screen, slide a partly
    clipped pill fully inside the frame; if the anchor itself is off screen, hide it (returns visible=False) so tags
    of off-frame actors never pile onto visible ones."""
    try:
        sw, sh = ctx.get_target().get_width(), ctx.get_target().get_height()
    except Exception:
        return x, y, True
    if sw <= 0 or sh <= 0:
        return x, y, True
    ax, ay = ctx.user_to_device(x, y)
    if not (0 <= ax <= sw and 0 <= ay <= sh):
        return x, y, False
    xs, ys = [], []
    for cx, cy in ((x - pw / 2, y - ph / 2), (x + pw / 2, y - ph / 2), (x - pw / 2, y + ph / 2), (x + pw / 2, y + ph / 2)):
        dx, dy = ctx.user_to_device(cx, cy)
        xs.append(dx)
        ys.append(dy)
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    shx = (margin - x0) if x0 < margin else ((sw - margin - x1) if x1 > sw - margin else 0.0)
    shy = (margin - y0) if y0 < margin else ((sh - margin - y1) if y1 > sh - margin else 0.0)
    if shx == 0.0 and shy == 0.0:
        return x, y, True
    ux, uy = ctx.device_to_user_distance(shx, shy)
    return x + ux, y + uy, True


def draw_editorial_pill_label(ctx, x, y, text, accent_rgb, size=14.0, alpha=1.0):
    """PyxisMetafora clean frosted-glass pill badge."""
    ctx.save()
    ctx.select_font_face(BRAND_FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    ext = ctx.text_extents(text)
    pw = ext.width + 20.0
    ph = size + 11.0
    x, y, visible = _clamp_label_to_screen(ctx, x, y, pw, ph)
    if not visible:
        ctx.restore()
        return
    px = x - pw * 0.5
    py = y - ph * 0.5

    round_rect(ctx, px, py + 2.5, pw, ph, ph * 0.5)
    ctx.set_source_rgba(0.02, 0.04, 0.10, 0.45 * alpha)
    ctx.fill()

    round_rect(ctx, px, py, pw, ph, ph * 0.5)
    ctx.set_source_rgba(0.05, 0.09, 0.18, 0.88 * alpha)
    ctx.fill_preserve()
    ctx.set_source_rgba(accent_rgb[0], accent_rgb[1], accent_rgb[2], 0.92 * alpha)
    ctx.set_line_width(1.7)
    ctx.stroke()

    ctx.set_source_rgba(1.0, 0.99, 0.97, 0.98 * alpha)
    ctx.move_to(x - ext.width * 0.5 - ext.x_bearing, y - ext.y_bearing * 0.5 - 0.5)
    ctx.show_text(text)
    ctx.restore()


def draw_editorial_sfx(ctx, x, y, text, color_rgb, t_local, dur=0.75, tilt=-0.07):
    """Refined PyxisMetafora kinetic typography SFX callout."""
    if t_local < 0.0 or t_local > dur:
        return
    p = ease_out_back(t_local / 0.16)
    if p <= 0.03:
        return
    fade = 1.0 - smoothstep((t_local - dur * 0.62) / (dur * 0.38))
    ctx.save()
    ctx.translate(x, y - t_local * 18.0)
    ctx.rotate(tilt)
    ctx.scale(p, p)
    ctx.select_font_face(BRAND_FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(27.0)
    ext = ctx.text_extents(text)
    tx = -ext.width * 0.5 - ext.x_bearing
    g = cairo.RadialGradient(0, -6, 4, 0, -6, ext.width * 0.65)
    g.add_color_stop_rgba(0.0, color_rgb[0], color_rgb[1], color_rgb[2], 0.34 * fade)
    g.add_color_stop_rgba(1.0, color_rgb[0], color_rgb[1], color_rgb[2], 0.0)
    ctx.set_source(g)
    ctx.arc(0, -6, ext.width * 0.65, 0, math.tau)
    ctx.fill()
    ctx.set_source_rgba(0.03, 0.05, 0.12, 0.82 * fade)
    ctx.move_to(tx + 2.0, 3.0)
    ctx.show_text(text)
    ctx.set_source_rgba(color_rgb[0], color_rgb[1], color_rgb[2], 0.98 * fade)
    ctx.move_to(tx, 0.0)
    ctx.show_text(text)
    ctx.restore()


def draw_4opt_glass_cta(ctx, W, headline, options, eyebrow, brand, alpha=1.0, y_top=CTA_Y_TOP):
    """Compact 4-option 2x2 PyxisMetafora frosted-glass CTA card framed cleanly in the sunset sky."""
    if alpha <= 0.01:
        return
    ctx.save()
    cw, ch = W - 116.0, CTA_HEIGHT
    cx0 = (W - cw) * 0.5
    round_rect(ctx, cx0, y_top + 6, cw, ch, 22)
    ctx.set_source_rgba(0.01, 0.03, 0.08, 0.42 * alpha)
    ctx.fill()

    round_rect(ctx, cx0, y_top, cw, ch, 22)
    g = cairo.LinearGradient(cx0, y_top, cx0, y_top + ch)
    g.add_color_stop_rgba(0.0, 0.07, 0.11, 0.22, 0.88 * alpha)
    g.add_color_stop_rgba(1.0, 0.04, 0.07, 0.15, 0.92 * alpha)
    ctx.set_source(g)
    ctx.fill_preserve()
    ctx.set_source_rgba(0.85, 0.93, 1.0, 0.24 * alpha)
    ctx.set_line_width(1.5)
    ctx.stroke()

    ctx.select_font_face(BRAND_FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(12.0)
    eb = f"{eyebrow}  •  {brand}"
    ext_eb = ctx.text_extents(eb)
    ctx.set_source_rgba(0.76, 0.86, 0.98, 0.84 * alpha)
    ctx.move_to(W * 0.5 - ext_eb.width * 0.5 - ext_eb.x_bearing, y_top + 25)
    ctx.show_text(eb)

    ctx.set_font_size(25.0)
    ext_h = ctx.text_extents(headline)
    ctx.set_source_rgba(1.0, 0.99, 0.97, 0.98 * alpha)
    ctx.move_to(W * 0.5 - ext_h.width * 0.5 - ext_h.x_bearing, y_top + 50)
    ctx.show_text(headline)

    bw = (cw - 52.0) * 0.5
    bh = 32.0
    for idx, (letter, label, rgb) in enumerate(options[:4]):
        col = idx % 2
        row = idx // 2
        bx = cx0 + 20.0 + col * (bw + 12.0)
        by = y_top + 70.0 + row * (bh + 7.0)

        round_rect(ctx, bx, by, bw, bh, bh * 0.5)
        ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.18 * alpha)
        ctx.fill_preserve()
        ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.84 * alpha)
        ctx.set_line_width(1.5)
        ctx.stroke()

        ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], 0.95 * alpha)
        ctx.arc(bx + 19.0, by + bh * 0.5, 11.5, 0, math.tau)
        ctx.fill()
        ctx.set_font_size(12.5)
        ext_l = ctx.text_extents(letter)
        ctx.set_source_rgba(0.05, 0.08, 0.14, 0.98 * alpha)
        ctx.move_to(bx + 19.0 - ext_l.width * 0.5 - ext_l.x_bearing, by + bh * 0.5 - ext_l.y_bearing * 0.5)
        ctx.show_text(letter)

        ctx.set_font_size(14.5)
        ctx.set_source_rgba(0.98, 0.99, 1.0, 0.96 * alpha)
        ctx.move_to(bx + 40.0, by + bh * 0.5 + 5.0)
        ctx.show_text(label)

    ctx.restore()


# ============================================================
# 1. PYXISMETAFORA 4-LAYER KURZGESAGT OCEAN WORLD (GROUNDED PROPS!)
# ============================================================
def _draw_grounded_coral(ctx, x, y, col, t, scale=1.0):
    """Draws a coral cluster strictly rooted onto an existing rock ledge/seabed."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    # Small rock base pad so coral is visibly rooted
    ctx.set_source_rgba(0.06, 0.14, 0.24, 0.85)
    ctx.arc(0, 3, 12, math.pi, math.tau)
    ctx.close_path()
    ctx.fill()
    # Sculpted rounded coral branches
    ctx.set_source_rgba(col[0], col[1], col[2], 0.82)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for ang, ln, w in [(-0.48, 22, 5.2), (0.0, 28, 6.0), (0.44, 20, 4.8)]:
        sw = math.sin(t * 1.5 + x * 0.05) * 2.5
        ctx.set_line_width(w)
        ctx.move_to(0, 0)
        ctx.curve_to(math.sin(ang) * ln * 0.5, -ln * 0.5,
                     math.sin(ang) * ln + sw, -math.cos(ang) * ln * 0.85,
                     math.sin(ang) * ln + sw, -math.cos(ang) * ln)
        ctx.stroke()
    ctx.restore()


def draw_ocean_world(ctx, t, cam_x, cam_y, cam_zoom, diver_depths=None, noah_dip=False, lights=None, events=None):
    # --- Layer 1: Warm Golden-Hour Twilight Sky ---
    g_sky = cairo.LinearGradient(0, -240, 0, SURFACE_Y)
    g_sky.add_color_stop_rgb(0.00, 0.08, 0.10, 0.24)
    g_sky.add_color_stop_rgb(0.38, 0.28, 0.20, 0.42)
    g_sky.add_color_stop_rgb(0.74, 0.85, 0.46, 0.38)
    g_sky.add_color_stop_rgb(1.00, 0.99, 0.78, 0.50)
    ctx.set_source(g_sky)
    ctx.rectangle(-520, -560, 2400, SURFACE_Y + 565)
    ctx.fill()

    sun_x, sun_y = 530.0 + cam_x * 0.10, SURFACE_Y - 118.0
    g_sun = cairo.RadialGradient(sun_x, sun_y, 16, sun_x, sun_y, 210)
    g_sun.add_color_stop_rgba(0.0, 1.0, 0.96, 0.82, 0.95)
    g_sun.add_color_stop_rgba(0.28, 1.0, 0.76, 0.46, 0.48)
    g_sun.add_color_stop_rgba(0.65, 0.96, 0.52, 0.42, 0.16)
    g_sun.add_color_stop_rgba(1.0, 0.92, 0.45, 0.38, 0.0)
    ctx.set_source(g_sun)
    ctx.arc(sun_x, sun_y, 210, 0, math.tau)
    ctx.fill()
    ctx.set_source_rgb(1.0, 0.95, 0.80)
    ctx.arc(sun_x, sun_y, 40, 0, math.tau)
    ctx.fill()

    # Distant coastal hills & lighthouse
    ctx.set_source_rgba(0.26, 0.18, 0.34, 0.55)
    ctx.move_to(-320, SURFACE_Y)
    ctx.curve_to(40, SURFACE_Y - 82, 220, SURFACE_Y - 72, 430, SURFACE_Y)
    ctx.close_path()
    ctx.fill()
    ctx.set_source_rgba(0.16, 0.13, 0.27, 0.80)
    ctx.move_to(-220, SURFACE_Y)
    ctx.curve_to(-20, SURFACE_Y - 46, 150, SURFACE_Y - 58, 300, SURFACE_Y)
    ctx.close_path()
    ctx.fill()

    lh_x, lh_y = 112.0, SURFACE_Y - 46.0
    ctx.set_source_rgb(0.20, 0.16, 0.30)
    ctx.move_to(lh_x - 7, lh_y + 10)
    ctx.line_to(lh_x - 4, lh_y - 26)
    ctx.line_to(lh_x + 4, lh_y - 26)
    ctx.line_to(lh_x + 7, lh_y + 10)
    ctx.close_path()
    ctx.fill()
    ctx.set_source_rgba(1.0, 0.92, 0.62, 0.92)
    ctx.arc(lh_x, lh_y - 28, 3.8, 0, math.tau)
    ctx.fill()

    for cx0, cy0, cw, ch, al in [(110, 140, 170, 20, 0.24), (410, 108, 220, 24, 0.20), (980, 150, 210, 22, 0.25)]:
        cx = cx0 + math.sin(t * 0.16 + cy0) * 14.0
        round_rect(ctx, cx, cy0, cw, ch, ch * 0.5)
        ctx.set_source_rgba(1.0, 0.84, 0.68, al)
        ctx.fill()

    # --- Layer 2: Painterly Wooden Pier on Right (x = 960..1460) ---
    pier_y = SURFACE_Y - 34.0
    for px in (990, 1090, 1190, 1290):
        g_pil = cairo.LinearGradient(px, pier_y, px + 16, pier_y)
        g_pil.add_color_stop_rgb(0.0, 0.20, 0.13, 0.12)
        g_pil.add_color_stop_rgb(1.0, 0.34, 0.22, 0.18)
        ctx.set_source(g_pil)
        ctx.rectangle(px, pier_y + 10, 15, 62)
        ctx.fill()
    ctx.set_source_rgb(0.38, 0.24, 0.19)
    ctx.rectangle(960, pier_y, 480, 16)
    ctx.fill()
    ctx.set_source_rgb(0.76, 0.54, 0.36)
    ctx.rectangle(960, pier_y, 480, 4.5)
    ctx.fill()

    # Striped beach umbrella on pier
    ctx.set_source_rgb(0.24, 0.20, 0.28)
    ctx.rectangle(1278, pier_y - 96, 4.5, 96)
    ctx.fill()
    ctx.set_source_rgb(0.95, 0.44, 0.38)
    ctx.arc(1280, pier_y - 92, 46, math.pi * 1.04, math.pi * 1.96)
    ctx.close_path()
    ctx.fill()
    ctx.set_source_rgb(1.0, 0.92, 0.78)
    ctx.arc(1280, pier_y - 92, 46, math.pi * 1.35, math.pi * 1.65)
    ctx.line_to(1280, pier_y - 92)
    ctx.close_path()
    ctx.fill()

    # --- Layer 3: Rich 3-Biome Deep Ocean Water Gradient ---
    g_sea = cairo.LinearGradient(0, SURFACE_Y, 0, depth_to_y(104.0))
    g_sea.add_color_stop_rgb(0.00, 0.11, 0.52, 0.60)
    g_sea.add_color_stop_rgb(0.22, 0.09, 0.36, 0.52)
    g_sea.add_color_stop_rgb(0.46, 0.08, 0.19, 0.37)
    g_sea.add_color_stop_rgb(0.72, 0.04, 0.08, 0.23)
    g_sea.add_color_stop_rgb(1.00, 0.02, 0.03, 0.12)
    ctx.set_source(g_sea)
    ctx.rectangle(-520, SURFACE_Y, 2400, WORLD_H - SURFACE_Y + 340)
    ctx.fill()

    draw_canyon_backdrop(ctx, cam_x)

    # Shimmering underwater wooden piling reflections + Noah toe-dip concentric ripples!
    for px in (990, 1090, 1190, 1290):
        g_ref = cairo.LinearGradient(px, SURFACE_Y, px, SURFACE_Y + 150)
        g_ref.add_color_stop_rgba(0.0, 0.14, 0.11, 0.16, 0.42)
        g_ref.add_color_stop_rgba(1.0, 0.06, 0.22, 0.32, 0.0)
        ctx.set_source(g_ref)
        for seg in range(7):
            sy = SURFACE_Y + 6 + seg * 18
            sw = math.sin(t * 3.8 + seg + px) * 5.0
            ctx.rectangle(px + sw, sy, 14, 12)
            ctx.fill()
    if noah_dip:
        for ri in range(3):
            rp = ((t * 1.4 + ri * 0.33) % 1.0)
            rx = 16.0 + rp * 54.0
            ctx.save()
            ctx.translate(954.0, SURFACE_Y + 4.0)
            ctx.scale(1.0, 0.28)
            ctx.set_source_rgba(0.92, 0.99, 1.0, 0.65 * (1.0 - rp))
            ctx.set_line_width(2.4)
            ctx.arc(0, 0, rx, 0, math.tau)
            ctx.stroke()
            ctx.restore()

    # Living underwater life beneath Noah's pier (x=820..1420): golden caustics, shoal, seagrass & fish!
    for pi_r in range(4):
        rx_p = 860.0 + pi_r * 135.0 + math.sin(t * 0.8 + pi_r) * 14.0
        g_pr = cairo.LinearGradient(rx_p, SURFACE_Y, rx_p - 65, SURFACE_Y + 380)
        g_pr.add_color_stop_rgba(0.0, 0.94, 0.98, 0.84, 0.18)
        g_pr.add_color_stop_rgba(1.0, 0.16, 0.66, 0.78, 0.0)
        ctx.set_source(g_pr)
        ctx.move_to(rx_p, SURFACE_Y)
        ctx.line_to(rx_p + 46, SURFACE_Y)
        ctx.line_to(rx_p - 34, SURFACE_Y + 380)
        ctx.line_to(rx_p - 80, SURFACE_Y + 380)
        ctx.close_path()
        ctx.fill()
    # Shallow sandy shoal & rooted seagrass below pier
    shoal_y = SURFACE_Y + 310.0
    ctx.set_source_rgba(0.06, 0.30, 0.44, 0.58)
    ctx.move_to(820, shoal_y + 20)
    ctx.curve_to(980, shoal_y - 26, 1180, shoal_y - 14, 1440, shoal_y + 12)
    ctx.line_to(1440, shoal_y + 260)
    ctx.line_to(820, shoal_y + 260)
    ctx.close_path()
    ctx.fill()
    for sg_i, sg_x in enumerate((915, 965, 1140, 1195, 1260)):
        sw = math.sin(t * 2.1 + sg_i) * 8.0
        ctx.set_source_rgba(0.10, 0.48, 0.46, 0.65)
        ctx.set_line_width(4.5)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(sg_x, shoal_y + 4)
        ctx.curve_to(sg_x + sw, shoal_y - 24, sg_x - sw * 0.5, shoal_y - 46, sg_x + sw * 0.8, shoal_y - 62)
        ctx.stroke()
    # Darting shallow fish below Noah's dipping foot
    for pf_i in range(5):
        pfx = 840.0 + ((pf_i * 110.0 + t * (34.0 + pf_i * 6.0)) % 520.0)
        pfy = SURFACE_Y + 95.0 + (pf_i % 3) * 58.0 + math.sin(t * 2.8 + pf_i) * 6.0
        ctx.save()
        ctx.translate(pfx, pfy)
        ctx.set_source_rgba(0.08, 0.34, 0.48, 0.50)
        ctx.scale(1.0, 0.52)
        ctx.arc(0, 0, 9.0, 0, math.tau)
        ctx.fill()
        ctx.move_to(-7, 0); ctx.line_to(-16, -6); ctx.line_to(-16, 6); ctx.close_path(); ctx.fill()
        ctx.restore()

    # Volumetric golden-teal caustic light shafts (0m..38m)
    for i in range(8):
        rx = -40.0 + i * 118.0 + math.sin(t * 0.75 + i * 1.3) * 16.0
        rw = 40.0 + (i % 3) * 18.0
        g_ray = cairo.LinearGradient(rx, SURFACE_Y, rx - 85, depth_to_y(38.0))
        g_ray.add_color_stop_rgba(0.0, 0.86, 0.98, 0.92, 0.20)
        g_ray.add_color_stop_rgba(0.55, 0.36, 0.84, 0.90, 0.07)
        g_ray.add_color_stop_rgba(1.0, 0.14, 0.56, 0.78, 0.0)
        ctx.set_source(g_ray)
        ctx.move_to(rx, SURFACE_Y)
        ctx.line_to(rx + rw, SURFACE_Y)
        ctx.line_to(rx + rw - 105, depth_to_y(38.0))
        ctx.line_to(rx - 105, depth_to_y(38.0))
        ctx.close_path()
        ctx.fill()

    # --- Layer 2: textured canyon walls (value-noise strata + cracks, lit by diver torches) ---
    draw_canyon_walls(ctx, lights or [])
    acl.draw_caustics(ctx, t, -520.0, 1520.0, SURFACE_Y, depth_to_y(34.0), strength=0.34)

    # Sculpted Abyssal Seabed at 98.5m
    floor_y = depth_to_y(98.5)
    g_fl = cairo.LinearGradient(0, floor_y - 24, 0, floor_y + 180)
    g_fl.add_color_stop_rgb(0.0, 0.08, 0.11, 0.24)
    g_fl.add_color_stop_rgb(1.0, 0.03, 0.04, 0.10)
    ctx.set_source(g_fl)
    ctx.move_to(-520, floor_y + 10)
    ctx.curve_to(140, floor_y - 20, 360, floor_y + 8, 560, floor_y - 14)
    ctx.curve_to(740, floor_y - 22, 960, floor_y + 14, 1520, floor_y)
    ctx.line_to(1520, WORLD_H + 260)
    ctx.line_to(-520, WORLD_H + 260)
    ctx.close_path()
    ctx.fill()

    # GROUNDED Props: Sunken shipwreck hull resting firmly on left shelf (58m) + anchor on right shelf (70m)
    ship_y = depth_to_y(58.0)
    ctx.save()
    ctx.translate(18.0, ship_y)
    ctx.rotate(-0.14)
    ctx.set_source_rgba(0.03, 0.09, 0.21, 0.72)
    ctx.move_to(-52, 0)
    ctx.line_to(50, 0)
    ctx.line_to(34, 22)
    ctx.line_to(-42, 22)
    ctx.close_path()
    ctx.fill()
    ctx.set_line_width(4.2)
    ctx.move_to(6, 0)
    ctx.line_to(14, -38)
    ctx.stroke()
    ctx.restore()

    anc_x, anc_y = 692.0, depth_to_y(70.0)
    ctx.save()
    ctx.translate(anc_x, anc_y)
    ctx.rotate(0.24)
    ctx.set_source_rgba(0.03, 0.08, 0.20, 0.74)
    ctx.set_line_width(4.0)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(0, -22)
    ctx.line_to(0, 18)
    ctx.move_to(-11, -12)
    ctx.line_to(11, -12)
    ctx.stroke()
    ctx.arc(0, 6, 16, 0.15 * math.pi, 0.85 * math.pi)
    ctx.stroke()
    ctx.restore()

    # GROUNDED Coral Clusters snapped mathematically to seabed surface via wop.snap_prop_to_surface (ZERO floating props!)
    def _seabed_y(xx):
        return floor_y - 6.0 * math.sin(xx * 0.008)
    for cx_c, col_c, sc_c in [
        (96.0, (0.58, 0.42, 0.96), 1.15),
        (188.0, (0.28, 0.88, 0.94), 0.95),
        (330.0, (0.34, 0.86, 0.78), 0.88),
        (648.0, (0.94, 0.44, 0.52), 1.05),
    ]:
        gx_c, gy_c = wop.snap_prop_to_surface(cx_c, _seabed_y, embed_px=2.0)
        _draw_grounded_coral(ctx, gx_c, gy_c, col_c, t, scale=sc_c)

    # --- ORGANIC RISING BUBBLE-STREAM WAKE (Zero straight spotlight columns!) ---
    if diver_depths:
        for lx, dm, col_rgb in diver_depths:
            y0 = SURFACE_Y + 14.0
            y1 = depth_to_y(dm) - 24.0
            span = y1 - y0
            if span > 18.0:
                # Subtle meandering dashed current line + organic rising bubble beads
                ctx.save()
                ctx.set_line_width(2.0)
                ctx.set_dash([5.0, 11.0])
                ctx.set_source_rgba(col_rgb[0], col_rgb[1], col_rgb[2], 0.24)
                ctx.move_to(lx, y0)
                for si in range(1, 16):
                    u = si / 15.0
                    sw = math.sin(u * 9.0 - t * 2.4 + lx * 0.03) * lerp(4.0, 14.0, u)
                    ctx.line_to(lx + sw, lerp(y0, y1, u))
                ctx.stroke()
                ctx.restore()

                n_dots = min(22, max(6, int(span / 58.0)))
                for bi in range(n_dots):
                    bt = (t * 0.26 + bi / float(n_dots) + lx * 0.007) % 1.0
                    by = lerp(y1, y0, bt)
                    u_pos = 1.0 - bt
                    sway = math.sin(u_pos * 9.0 - t * 2.4 + lx * 0.03) * lerp(4.0, 14.0, u_pos)
                    bx = lx + sway + math.sin(bt * 15.0 + bi * 1.9) * lerp(4.0, 12.0, u_pos)
                    br = (2.0 + (bi % 3) * 1.35) * (0.55 + 0.45 * u_pos)
                    ctx.set_source_rgba(0.86, 0.98, 1.0, 0.42 * (1.0 - bt * 0.65))
                    ctx.arc(bx, by, br, 0, math.tau)
                    ctx.fill()

    # Graceful silhouette fish schools (8m..28m)
    for fi in range(10):
        fx = ((fi * 93.0 + t * (26.0 + (fi % 3) * 9.0)) % (W + 160)) - 80.0
        fy = depth_to_y(9.0 + (fi % 5) * 4.4) + math.sin(t * 2.3 + fi) * 5.0
        ctx.save()
        ctx.translate(fx, fy)
        ctx.set_source_rgba(0.05, 0.24, 0.38, 0.36)
        ctx.scale(1.0, 0.52)
        ctx.arc(0, 0, 9.5, 0, math.tau)
        ctx.fill()
        ctx.move_to(-8, 0)
        ctx.line_to(-17, -6.5)
        ctx.line_to(-17, 6.5)
        ctx.close_path()
        ctx.fill()
        ctx.restore()

    # Bioluminescent plankton motes (42m..98m)
    for pi in range(44):
        px = (pi * 137.5) % W
        py = depth_to_y(42.0 + ((pi * 23.7) % 56.0)) + math.sin(t * 1.2 + pi) * 9.0
        pulse = 0.22 + 0.52 * (0.5 + 0.5 * math.sin(t * 2.1 + pi * 0.9))
        r = 1.5 + (pi % 3) * 1.0
        col = (0.34, 0.94, 0.98) if pi % 2 == 0 else (0.72, 0.58, 1.0)
        ctx.set_source_rgba(col[0], col[1], col[2], pulse)
        ctx.arc(px, py, r, 0, math.tau)
        ctx.fill()

    # Dense 5-Jellyfish Bioluminescent Curtain Barrier (37m..43m)
    for jx0, jm, jsc, jph in [
        (196.0, 38.6, 1.05, 0.0),
        (264.0, 41.2, 0.92, 1.1),
        (344.0, 39.2, 0.98, 2.2),
        (468.0, 41.8, 0.88, 3.0),
        (542.0, 39.0, 0.96, 4.1),
    ]:
        jx = jx0 + math.sin(t * 1.1 + jph) * 9.0
        jy = depth_to_y(jm) + math.cos(t * 1.6 + jph) * 6.5
        draw_jellyfish(ctx, jx, jy, jsc, t + jph)

    acl.draw_marine_snow(ctx, t, cam_x, cam_y, cam_zoom, W, H, depth_to_y(14.0), depth_to_y(108.0))

    # Ancient broken temple pillars flanking the Pearl pedestal
    ped_x = 510.0
    ctx.set_source_rgba(0.12, 0.16, 0.30, 0.78)
    round_rect(ctx, ped_x - 115, floor_y - 74, 20, 78, 4)
    ctx.fill()
    round_rect(ctx, ped_x + 92, floor_y - 58, 20, 62, 4)
    ctx.fill()

    # Carved pedestal
    ctx.set_source_rgb(0.14, 0.18, 0.32)
    round_rect(ctx, ped_x - 44, floor_y - 28, 88, 34, 6)
    ctx.fill()
    ctx.set_source_rgb(0.24, 0.30, 0.48)
    round_rect(ctx, ped_x - 32, floor_y - 44, 64, 19, 5)
    ctx.fill()

    # --- Layer 3: interaction (contact particles, wall/pedestal cracks) ---
    if events:
        acl.draw_contact_events(ctx, events, t)

    # Rippling sunlit ocean surface crest
    ctx.save()
    ctx.move_to(-520, SURFACE_Y)
    for wx in range(-520, 1580, 24):
        wy = SURFACE_Y + math.sin(wx * 0.025 + t * 3.0) * 4.0 + math.cos(wx * 0.048 - t * 2.0) * 1.8
        ctx.line_to(wx, wy)
    ctx.set_source_rgba(1.0, 0.94, 0.82, 0.72)
    ctx.set_line_width(3.8)
    ctx.stroke()
    ctx.restore()


# ============================================================
# 1b. 4-LAYER CRAFT: backdrop / textured midground walls / interaction / foreground (see arena_craft_layers.py)
# ============================================================
LEFT_WALL_PTS = ((-560.0, 16.0), (-140.0, 18.0), (-60.0, 31.0), (-50.0, 45.0), (-40.0, 57.5), (110.0, 58.7),
                 (100.0, 62.0), (40.0, 84.0), (64.0, 104.0), (-560.0, 112.0))
RIGHT_WALL_PTS = ((1560.0, 33.0), (990.0, 35.0), (800.0, 46.0), (716.0, 62.0), (764.0, 69.5), (672.0, 71.0),
                  (704.0, 84.0), (668.0, 100.0), (1560.0, 112.0))
WALL_INNER_X = {"L": -20.0, "R": 690.0}
BACKDROP_PARALLAX = 0.35
FOREGROUND_PARALLAX = 1.32
FOREGROUND_BLADES = ((-420.0, 360.0, 44.0, 0.0), (-205.0, 280.0, 36.0, 1.3), (160.0, 330.0, 40.0, 2.1),
                     (610.0, 400.0, 48.0, 0.6), (880.0, 300.0, 38.0, 2.9), (1210.0, 350.0, 44.0, 1.7))


def _smooth_closed_path(ctx, pts):
    """Closed quadratic-B-spline outline (stays inside the control polygon: no overshoot)."""
    n = len(pts)
    mid = [((pts[i][0] + pts[(i + 1) % n][0]) * 0.5, (pts[i][1] + pts[(i + 1) % n][1]) * 0.5) for i in range(n)]
    ctx.move_to(*mid[-1])
    for i in range(n):
        s, c, e = mid[i - 1], pts[i], mid[i]
        ctx.curve_to(s[0] + 2.0 / 3.0 * (c[0] - s[0]), s[1] + 2.0 / 3.0 * (c[1] - s[1]),
                     e[0] + 2.0 / 3.0 * (c[0] - e[0]), e[1] + 2.0 / 3.0 * (c[1] - e[1]), e[0], e[1])
    ctx.close_path()


def wall_path_fn(side):
    pts = [(x, depth_to_y(d)) for x, d in (LEFT_WALL_PTS if side == "L" else RIGHT_WALL_PTS)]
    return lambda c: _smooth_closed_path(c, pts)


def draw_canyon_backdrop(ctx, cam_x):
    """Layer `backdrop`: hazy far canyon silhouettes at parallax 0.35 (flat fills + soft vertical gradient)."""
    ctx.save()
    ctx.translate((1.0 - BACKDROP_PARALLAX) * (cam_x - W * 0.5), 0.0)
    g = cairo.LinearGradient(0, depth_to_y(12.0), 0, depth_to_y(114.0))
    g.add_color_stop_rgba(0.0, 0.08, 0.34, 0.46, 0.50)
    g.add_color_stop_rgba(0.6, 0.05, 0.16, 0.32, 0.62)
    g.add_color_stop_rgba(1.0, 0.03, 0.07, 0.20, 0.70)
    ctx.set_source(g)
    for pts in (((-700.0, 12.0), (120.0, 16.0), (214.0, 40.0), (158.0, 60.0), (236.0, 86.0), (196.0, 112.0), (-700.0, 114.0)),
                ((1500.0, 12.0), (600.0, 18.0), (512.0, 42.0), (566.0, 64.0), (482.0, 90.0), (524.0, 112.0), (1500.0, 114.0))):
        _smooth_closed_path(ctx, [(x, depth_to_y(d)) for x, d in pts])
        ctx.fill()
    ctx.restore()


def draw_canyon_walls(ctx, lights):
    """Layer `midground_textured`: both canyon walls with procedural rock strata + cracks; diver torches (`lights`,
    each tagged side 'L'/'R') brighten the texture they hit via acl.light_cone."""
    tex = acl.rock_texture(seed=41)
    y0, y1 = depth_to_y(16.0), depth_to_y(112.0)

    def shade(c):
        g = cairo.LinearGradient(0, y0, 0, y1)
        g.add_color_stop_rgba(0.0, 0.20, 0.62, 0.70, 0.24)
        g.add_color_stop_rgba(0.38, 0.12, 0.40, 0.52, 0.04)
        g.add_color_stop_rgba(0.55, 0.02, 0.05, 0.14, 0.12)
        g.add_color_stop_rgba(1.0, 0.01, 0.03, 0.10, 0.62)
        c.set_source(g)
        c.rectangle(-700.0, y0 - 40.0, 2400.0, y1 - y0 + 400.0)
        c.fill()

    for side in ("L", "R"):
        acl.draw_textured_surface(ctx, wall_path_fn(side), tex, [lt for lt in lights if lt.get("side") == side], shade)


def draw_ocean_foreground(ctx, t, cam_x, cam_zoom):
    """Layer `foreground` (screen space, call after the world transform is restored): out-of-focus kelp silhouettes
    hugging the screen edges, projected with wop.project_foreground_object (parallax 1.32, zoom-driven DoF blur)."""
    half_w, half_h = W // 2, H // 2
    layer = cairo.ImageSurface(cairo.FORMAT_ARGB32, half_w, half_h)
    lc = cairo.Context(layer)
    lc.scale(0.5, 0.5)
    blur, any_drawn = 0.0, False
    for wx, hgt, wid, ph in FOREGROUND_BLADES:
        pr = wop.project_foreground_object(wx, W, cam_x, cam_zoom, depth_parallax=FOREGROUND_PARALLAX)
        sx = ((pr["screen_x"] + 360.0) % (W + 720.0)) - 360.0
        a = smoothstep((abs(sx - W * 0.5) - 250.0) / 80.0) * 0.62
        if a < 0.02:
            continue
        sc = pr["scale"]
        blur = pr["blur_sigma"]
        sway = math.sin(t * 1.3 + ph) * 16.0 * sc
        h_px, w_px = hgt * sc, wid * sc
        lc.move_to(sx - w_px * 0.5, H + 20.0)
        lc.curve_to(sx - w_px * 0.4 + sway * 0.2, H - h_px * 0.4, sx + sway * 0.7 - w_px * 0.2, H - h_px * 0.75, sx + sway, H - h_px)
        lc.curve_to(sx + sway * 0.7 + w_px * 0.25, H - h_px * 0.72, sx + w_px * 0.45 + sway * 0.2, H - h_px * 0.38, sx + w_px * 0.5, H + 20.0)
        lc.close_path()
        lc.set_source_rgba(0.01, 0.07, 0.11, a)
        lc.fill()
        any_drawn = True
    if not any_drawn:
        return
    layer.flush()
    arr = np.frombuffer(layer.get_data(), dtype=np.uint8).reshape(half_h, half_w, 4)
    arr[:] = cv2.GaussianBlur(arr, (0, 0), max(0.8, blur * 0.5))
    layer.mark_dirty()
    ctx.save()
    ctx.scale(2.0, 2.0)
    ctx.set_source_surface(layer, 0, 0)
    ctx.paint()
    ctx.restore()


acl.register_layers("ocean_dive", {
    "backdrop": {"parallax": BACKDROP_PARALLAX, "draw": draw_canyon_backdrop},
    "midground_textured": {"parallax": 1.0, "draw": draw_canyon_walls},
    "interaction": {"parallax": 1.0, "draw": acl.draw_contact_events},
    "foreground": {"parallax": FOREGROUND_PARALLAX, "draw": draw_ocean_foreground},
})


def draw_jellyfish(ctx, x, y, sc, t):
    # Brand cosmic pink (#F472B6) + violet glow (#5B21B6) — audited by style_dna (palette adherence).
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(sc, sc)
    pulse = 1.0 + 0.08 * math.sin(t * 3.2)
    g = cairo.RadialGradient(0, 0, 4, 0, 0, 46)
    g.add_color_stop_rgba(0.0, 0.957, 0.447, 0.714, 0.42)
    g.add_color_stop_rgba(1.0, 0.357, 0.129, 0.714, 0.0)
    ctx.set_source(g)
    ctx.arc(0, 0, 46, 0, math.tau)
    ctx.fill()
    ctx.set_line_width(2.0)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for ti in (-11, -4, 3, 10):
        ctx.set_source_rgba(1.0, 0.70, 0.80, 0.74)
        ctx.move_to(ti, 4)
        w1 = math.sin(t * 3.8 + ti) * 5.5
        w2 = math.cos(t * 3.2 + ti) * 7.5
        ctx.curve_to(ti + w1, 20, ti + w2, 34, ti + w1 * 0.7, 46)
        ctx.stroke()
    ctx.scale(pulse, 1.0 / pulse)
    ctx.arc(0, 4, 19, math.pi, math.tau)
    ctx.close_path()
    ctx.set_source_rgba(0.957, 0.447, 0.714, 0.84)
    ctx.fill()
    ctx.arc(-5, -4, 5.5, 0, math.tau)
    ctx.set_source_rgba(1.0, 0.90, 0.95, 0.55)
    ctx.fill()
    ctx.restore()


def draw_abyssal_pearl(ctx, x, y, t, intensity=1.0, rays=0.0, scale=1.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    if rays > 0.01:
        for ri in range(12):
            ang = ri * (math.tau / 12.0) + t * 0.38
            g = cairo.LinearGradient(0, 0, math.cos(ang) * 260, math.sin(ang) * 260)
            g.add_color_stop_rgba(0.0, 1.0, 0.92, 0.52, 0.34 * rays)
            g.add_color_stop_rgba(1.0, 1.0, 0.76, 0.24, 0.0)
            ctx.set_source(g)
            ctx.move_to(0, 0)
            ctx.line_to(math.cos(ang - 0.08) * 260, math.sin(ang - 0.08) * 260)
            ctx.line_to(math.cos(ang + 0.08) * 260, math.sin(ang + 0.08) * 260)
            ctx.close_path()
            ctx.fill()

    r_glow = 56.0 + 36.0 * rays
    g_aura = cairo.RadialGradient(0, 0, 5, 0, 0, r_glow)
    g_aura.add_color_stop_rgba(0.0, 1.0, 0.96, 0.76, 0.88 * intensity)
    g_aura.add_color_stop_rgba(0.45, 1.0, 0.78, 0.28, 0.38 * intensity)
    g_aura.add_color_stop_rgba(1.0, 1.0, 0.65, 0.15, 0.0)
    ctx.set_source(g_aura)
    ctx.arc(0, 0, r_glow, 0, math.tau)
    ctx.fill()

    gp = cairo.RadialGradient(-5, -5, 2, 0, 0, 17)
    gp.add_color_stop_rgb(0.0, 1.0, 0.99, 0.90)
    gp.add_color_stop_rgb(0.48, 1.0, 0.82, 0.30)
    gp.add_color_stop_rgb(1.0, 0.80, 0.48, 0.10)
    ctx.set_source(gp)
    ctx.arc(0, 0, 16.5, 0, math.tau)
    ctx.fill()

    gl = 0.65 + 0.35 * math.sin(t * 6.0)
    ctx.set_source_rgba(1.0, 1.0, 0.92, 0.92 * gl)
    for ang in (0.0, math.pi * 0.5):
        ctx.save()
        ctx.rotate(ang)
        ctx.move_to(-15 * gl, 0)
        ctx.line_to(0, -3.0)
        ctx.line_to(15 * gl, 0)
        ctx.line_to(0, 3.0)
        ctx.close_path()
        ctx.fill()
        ctx.restore()
    ctx.restore()


# ============================================================
# 2. AUTHENTIC PYXISMETAFORA 3/4 STUDIO-RIG DIVERS (TRUE SWIMMING!)
# ============================================================

def draw_depth_ruler_hud(ctx, cam_y, cam_z, t, cta_active=False, hide_window=(14.4, 17.8)):
    """Crisp Quicksand Depth Ruler (0m..100m) rendered in screen-space."""
    if hide_window[0] <= t <= hide_window[1]:
        return
    ctx.save()
    ctx.select_font_face(BRAND_FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(14.5)
    for dm in range(0, 105, 10):
        wy = depth_to_y(dm)
        sy = (wy - cam_y) * cam_z + H * 0.5
        if 110 < sy < H - 140 and not (cta_active and (CTA_Y_TOP - 16.0 <= sy <= CTA_Y_TOP + CTA_HEIGHT + 18.0)):
            major = (dm % 20 == 0)
            ctx.set_source_rgba(0.88, 0.96, 1.0, 0.68 if major else 0.28)
            ctx.set_line_width(2.2 if major else 1.2)
            ctx.move_to(0, sy)
            ctx.line_to(22 if major else 11, sy)
            ctx.stroke()
            if major:
                ctx.set_source_rgba(0.03, 0.06, 0.14, 0.72)
                ctx.move_to(29, sy + 6)
                ctx.show_text(f"{dm}m")
                ctx.set_source_rgba(0.94, 0.98, 1.0, 0.88)
                ctx.move_to(28, sy + 5)
                ctx.show_text(f"{dm}m")
    ctx.restore()


# ============================================================
# SHARED FRAME EVALUATOR & RENDERER (100% Parity Between Preflight & Final MP4)
# ============================================================
