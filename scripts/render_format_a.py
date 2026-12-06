#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""Climb to the Summit — Global English Master v11 (720x1280, 30fps, 9:16, 30.0s, 96 BPM).
All v11 upgrades + full global English localization:
- 100% English localization: MOTIVATION, PERFECTION, DISCIPLINE, EGO, DAVE + native viral hooks/bubbles/CTA
- Visual Logic: Sculpted rock ledges at 25m, 48m, 62m so standing/sitting/KO poses obey gravity!
- Headlamp beam dynamically follows Discipline's gaze and turns off cleanly at summit
- Dave's cozy 0m basecamp with full folding chair, wooden side table, thermos & warm lantern
- Shading & Lighting: Under-chin crescent AO shadow, biome-adaptive rim lights (warm sunset -> violet -> aurora), frosted snow/ice summit rim
- Character Details: Hoodie drawstrings, gripped fists with thumbs, shrinking-pupil shock reaction on Ego before cracks
- VFX: Progressive 3-branch rock cracks + foreshadowing pebbles, cartoon impact dust puffs, 4-point star glint on Crown
"""
import json, math, os, subprocess, sys
import cairo, cv2
import numpy as np

W, H = 720, 1280
BPM = 96.0
TOTAL_BEATS = 48.0
METER_PX = 16.5
CHAR_SCALE = 1.62
FOOT_GROUND_OFFSET = 64.0

STORY_JSON = sys.argv[1]
AUDIO_WAV = sys.argv[2]
OUT_MP4 = sys.argv[3]

with open(STORY_JSON, "r", encoding="utf-8") as _sf:
    STORY = json.load(_sf)

ARENA_PRESET = str(STORY.get("arena", "cliff_climb")).lower().strip()  # cliff_climb | underground_dig | sky_tower
import arena_registry
arena_registry.assert_script_arena(ARENA_PRESET, "render_format_a.py")  # other arenas are plugins: render_episode.py
FPS = int(STORY.get("fps", 60))
TOTAL_FRAMES = int(round((TOTAL_BEATS * 60.0 / BPM) * FPS))
LANG = STORY.get("lang", "en")
RANK_LABEL = STORY.get("rank_label", "PERINGKAT" if LANG == "id" else "LIVE RANK")
START_LABEL = STORY.get("start_label", "MULAI" if LANG == "id" else "START")
WATERMARK = STORY.get("watermark", "@pyxislearn")
CHARS_CFG = STORY["characters"]
BYSTANDER_CFG = STORY.get("bystander", {"name": "DAVE", "arrive_bubble": "Maybe next Monday...", "chill_bubble": "Ahh~ chill vibes"})
SILHOUETTE_PRESETS = {
    "compact":  {"sx": 0.95, "sy": 0.93, "sh": 9.8,  "hp": 9.5,  "arm_w": 7.0},
    "lean":     {"sx": 0.87, "sy": 1.05, "sh": 8.6,  "hp": 8.2,  "arm_w": 6.2},
    "balanced": {"sx": 1.00, "sy": 1.00, "sh": 10.2, "hp": 9.8,  "arm_w": 7.2},
    "broad":    {"sx": 1.16, "sy": 1.04, "sh": 12.8, "hp": 9.6,  "arm_w": 8.2},
}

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

# ============================================================
# 1. PRE-BAKED OPTICAL DOF MOUNTAINS & PROCEDURAL-GRAIN 3-BIOME CLIFF
# ============================================================
def bake_far_mountains():
    arr = np.zeros((960, W, 4), dtype=np.uint8)
    surf = cairo.ImageSurface.create_for_data(arr, cairo.FORMAT_ARGB32, W, 960)
    c = cairo.Context(surf)
    g1 = cairo.LinearGradient(0, 180, 0, 820)
    g1.add_color_stop_rgba(0, 0.24, 0.18, 0.40, 0.85); g1.add_color_stop_rgba(1, 0.09, 0.07, 0.19, 0.96)
    c.set_source(g1)
    c.move_to(-20, 960); c.line_to(-20, 420); c.line_to(130, 250); c.line_to(270, 380)
    c.line_to(440, 185); c.line_to(600, 340); c.line_to(740, 230); c.line_to(740, 960); c.close_path(); c.fill()
    g2 = cairo.LinearGradient(0, 400, 0, 960)
    g2.add_color_stop_rgba(0, 0.14, 0.10, 0.24, 0.92); g2.add_color_stop_rgba(1, 0.05, 0.04, 0.11, 0.98)
    c.set_source(g2)
    c.move_to(-20, 960); c.line_to(-20, 560); c.line_to(170, 430); c.line_to(360, 540)
    c.line_to(560, 410); c.line_to(740, 520); c.line_to(740, 960); c.close_path(); c.fill()
    for i in range(24):
        c.set_source_rgba(1.0, 0.85, 0.34, 0.45) if i % 2 == 0 else c.set_source_rgba(0.98, 0.58, 0.24, 0.38)
        c.arc(40 + ((i * 73) % (W - 80)), 630 + ((i * 37) % 200), 3.2 + (i % 3), 0, math.tau); c.fill()
    surf.flush()
    blurred = cv2.GaussianBlur(arr, (17, 17), 5.0)
    return cairo.ImageSurface.create_for_data(blurred, cairo.FORMAT_ARGB32, W, 960), blurred

def bake_three_biome_cliff():
    tw, th = 620, 2750
    arr = np.zeros((th, tw, 4), dtype=np.uint8)
    surf = cairo.ImageSurface.create_for_data(arr, cairo.FORMAT_ARGB32, tw, th)
    c = cairo.Context(surf)
    g = cairo.LinearGradient(0, 0, 0, th)
    if ARENA_PRESET == "underground_dig":
        g.add_color_stop_rgb(0.00, 0.16, 0.10, 0.04)
        g.add_color_stop_rgb(0.32, 0.22, 0.13, 0.09)
        g.add_color_stop_rgb(0.65, 0.28, 0.16, 0.11)
        g.add_color_stop_rgb(1.00, 0.34, 0.21, 0.14)
    elif ARENA_PRESET == "sky_tower":
        g.add_color_stop_rgb(0.00, 0.07, 0.13, 0.24)
        g.add_color_stop_rgb(0.38, 0.11, 0.17, 0.30)
        g.add_color_stop_rgb(0.72, 0.16, 0.20, 0.32)
        g.add_color_stop_rgb(1.00, 0.20, 0.22, 0.30)
    else:
        g.add_color_stop_rgb(0.00, 0.05, 0.06, 0.14)
        g.add_color_stop_rgb(0.28, 0.08, 0.08, 0.18)
        g.add_color_stop_rgb(0.36, 0.13, 0.10, 0.20)
        g.add_color_stop_rgb(0.62, 0.16, 0.11, 0.19)
        g.add_color_stop_rgb(0.70, 0.23, 0.13, 0.12)
        g.add_color_stop_rgb(1.00, 0.28, 0.15, 0.11)
    c.set_source(g); c.rectangle(0, 0, tw, th); c.fill()

    for y in range(-120, th, 82):
        c.set_source_rgba(1.0, 0.88, 0.78, 0.045) if (y // 82) % 2 == 0 else c.set_source_rgba(0.01, 0.01, 0.03, 0.16)
        c.move_to(0, y)
        for x in range(0, tw + 40, 48):
            c.line_to(x, y + x * 0.11 + math.sin(x * 0.02 + y * 0.01) * 9)
        c.line_to(tw, y + tw * 0.11 + 42); c.line_to(0, y + 42); c.close_path(); c.fill()

    rgen = np.random.default_rng(101)
    for _ in range(55):
        fx, fy = rgen.uniform(30, tw - 30), rgen.uniform(50, th - 50)
        fw, fh = rgen.uniform(28, 85), rgen.uniform(16, 44)
        c.set_source_rgba(1.0, 0.92, 0.84, 0.035) if rgen.random() > 0.5 else c.set_source_rgba(0.01, 0.01, 0.04, 0.09)
        c.move_to(fx, fy); c.line_to(fx + fw * 0.6, fy - fh * 0.3); c.line_to(fx + fw, fy + fh * 0.4); c.line_to(fx + fw * 0.3, fy + fh); c.close_path(); c.fill()

    for _ in range(28):
        mx, my = rgen.uniform(40, tw - 40), rgen.uniform(th - 900, th - 80)
        c.save(); c.translate(mx, my); c.scale(rgen.uniform(18, 36), rgen.uniform(6, 11))
        c.set_source_rgba(0.18, 0.52, 0.30, 0.32); c.arc(0, 0, 1, 0, math.tau); c.fill(); c.restore()
    c.set_source_rgba(0.38, 0.22, 0.14, 0.40); c.set_line_width(2.8)
    for _ in range(12):
        rx, ry = rgen.uniform(50, tw - 50), rgen.uniform(th - 820, th - 260)
        c.move_to(rx, ry); c.curve_to(rx - 20, ry + 35, rx + 25, ry + 70, rx - 8, ry + 110); c.stroke()

    for i in range(28):
        vx, vy = rgen.uniform(60, tw - 60), rgen.uniform(60, 760)
        c.save(); c.translate(vx, vy); c.rotate(rgen.uniform(-0.4, 0.4))
        col_cr = (0.22, 0.78, 0.98) if i % 2 == 0 else (1.0, 0.86, 0.30)
        c.set_source_rgba(*col_cr, 0.40)
        c.move_to(0, -15); c.line_to(7.5, 0); c.line_to(0, 15); c.line_to(-7.5, 0); c.close_path(); c.fill()
        c.restore()

    surf.flush()
    grain_fine = rgen.normal(0.0, 4.2, (th, tw, 1)).astype(np.float32)
    grain_coarse_small = rgen.normal(0.0, 5.5, (th // 6, tw // 6, 1)).astype(np.float32)
    grain_coarse = cv2.resize(grain_coarse_small, (tw, th), interpolation=cv2.INTER_LINEAR)[:, :, None]
    total_grain = grain_fine + grain_coarse * 0.75
    rgb = arr[:, :, :3].astype(np.float32)
    arr[:, :, :3] = np.clip(rgb + total_grain, 0, 255).astype(np.uint8)
    return cairo.ImageSurface.create_for_data(arr, cairo.FORMAT_ARGB32, tw, th), arr

far_surf, _far_buf = bake_far_mountains()
cliff_surf, _cliff_buf = bake_three_biome_cliff()

def cliff_silhouette_path(ctx, top_y, bot_y):
    pts = [
        (28, bot_y + 360), (34, bot_y - 40), (46, lerp(bot_y, top_y, 0.20)),
        (38, lerp(bot_y, top_y, 0.42)), (56, lerp(bot_y, top_y, 0.65)),
        (68, lerp(bot_y, top_y, 0.86)), (92, top_y + 16), (175, top_y - 4),
        (310, top_y - 14), (445, top_y - 4), (528, top_y + 18),
        (548, lerp(bot_y, top_y, 0.85)), (564, lerp(bot_y, top_y, 0.62)),
        (556, lerp(bot_y, top_y, 0.38)), (576, lerp(bot_y, top_y, 0.16)),
        (582, bot_y - 20), (590, bot_y + 360)
    ]
    ctx.new_path(); ctx.move_to(*pts[0])
    for pt in pts[1:]: ctx.line_to(*pt)
    ctx.close_path()

def draw_summit_snow_cap(ctx, top_y):
    """Frosted snow/ice rim along the 150m summit plateau reflecting golden crown light!"""
    ctx.save()
    ctx.new_path()
    ctx.move_to(90, top_y + 16)
    ctx.line_to(175, top_y - 4)
    ctx.line_to(310, top_y - 14)
    ctx.line_to(445, top_y - 4)
    ctx.line_to(528, top_y + 18)
    ctx.curve_to(490, top_y + 26, 440, top_y + 10, 390, top_y + 18)
    ctx.curve_to(340, top_y + 24, 280, top_y + 8, 225, top_y + 18)
    ctx.curve_to(170, top_y + 26, 130, top_y + 16, 90, top_y + 16)
    ctx.close_path()
    sg = cairo.LinearGradient(0, top_y - 14, 0, top_y + 26)
    sg.add_color_stop_rgba(0, 0.94, 0.96, 1.0, 0.72)
    sg.add_color_stop_rgba(0.6, 0.78, 0.88, 0.98, 0.45)
    sg.add_color_stop_rgba(1, 0.50, 0.65, 0.85, 0.0)
    ctx.set_source(sg); ctx.fill()
    ctx.restore()

def draw_rock_ledge(ctx, lx, ly, width=96, biome_rgb=(0.34, 0.24, 0.28)):
    """Sculpted flat rock ledge protruding from cliff so resting/standing/KO characters obey gravity!"""
    hw = width / 2.0
    ctx.save(); ctx.translate(lx, ly)
    # Soft underside cast shadow
    ctx.new_path()
    ctx.move_to(-hw - 6, 4); ctx.line_to(hw + 4, 4); ctx.line_to(hw - 10, 26); ctx.line_to(-hw + 4, 30); ctx.close_path()
    ctx.set_source_rgba(0.01, 0.01, 0.04, 0.46); ctx.fill()
    # Rock body
    ctx.new_path()
    ctx.move_to(-hw, 0); ctx.line_to(hw, 0); ctx.line_to(hw - 8, 18); ctx.line_to(-hw + 10, 20); ctx.close_path()
    lg = cairo.LinearGradient(0, 0, 0, 20)
    lg.add_color_stop_rgb(0, *biome_rgb)
    lg.add_color_stop_rgb(1, biome_rgb[0] * 0.55, biome_rgb[1] * 0.55, biome_rgb[2] * 0.55)
    ctx.set_source(lg); ctx.fill()
    # Flat sunlit top surface
    ctx.set_source_rgba(1.0, 0.94, 0.86, 0.26)
    round_rect(ctx, -hw, -3, width, 6, 3); ctx.fill()
    ctx.restore()

def draw_rich_ground_and_soil(ctx, bot_y, beat):
    bs = cairo.LinearGradient(0, bot_y + 22, 0, bot_y + 520)
    bs.add_color_stop_rgb(0.0, 0.25, 0.15, 0.11)
    bs.add_color_stop_rgb(0.28, 0.18, 0.10, 0.08)
    bs.add_color_stop_rgb(0.65, 0.11, 0.06, 0.06)
    bs.add_color_stop_rgb(1.0, 0.05, 0.03, 0.04)
    ctx.set_source(bs); ctx.rectangle(-300, bot_y + 18, W + 650, 520); ctx.fill()

    for idx, (dy, col_s) in enumerate([(52, (0.21, 0.12, 0.09, 0.55)), (118, (0.14, 0.08, 0.07, 0.65)), (210, (0.08, 0.05, 0.06, 0.72))]):
        ctx.set_source_rgba(*col_s)
        ctx.move_to(-300, bot_y + dy)
        for x in range(-300, W + 380, 65):
            ctx.line_to(x, bot_y + dy + math.sin(x * 0.015 + idx * 1.7) * 11)
        ctx.line_to(W + 380, bot_y + dy + 48); ctx.line_to(-300, bot_y + dy + 48); ctx.close_path(); ctx.fill()

    for i in range(38):
        px = -220 + ((i * 113) % (W + 520))
        py = bot_y + 42 + ((i * 59) % 240)
        rx = 8 + (i % 5) * 4.5
        ry = 4.5 + (i % 3) * 2.5
        ctx.save(); ctx.translate(px, py); ctx.rotate(((i * 37) % 10 - 5) * 0.08)
        ctx.scale(rx, ry)
        ctx.set_source_rgb(0.32, 0.23, 0.20) if i % 3 == 0 else ctx.set_source_rgb(0.16, 0.11, 0.10)
        ctx.arc(0, 0, 1, 0, math.tau); ctx.fill(); ctx.restore()

    ctx.set_source_rgba(0.34, 0.20, 0.13, 0.55); ctx.set_line_width(3.2); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for rx in (40, 180, 340, 520, 680):
        ctx.move_to(rx, bot_y + 20)
        ctx.curve_to(rx - 22, bot_y + 58, rx + 26, bot_y + 92, rx - 10, bot_y + 135); ctx.stroke()
        ctx.move_to(rx + 4, bot_y + 44)
        ctx.curve_to(rx + 28, bot_y + 68, rx + 36, bot_y + 88, rx + 52, bot_y + 106); ctx.stroke()

    gg = cairo.LinearGradient(0, bot_y - 4, 0, bot_y + 30)
    gg.add_color_stop_rgb(0.0, 0.22, 0.58, 0.34)
    gg.add_color_stop_rgb(0.55, 0.14, 0.42, 0.26)
    gg.add_color_stop_rgb(1.0, 0.09, 0.26, 0.17)
    ctx.set_source(gg)
    ctx.move_to(-300, bot_y); ctx.line_to(W + 360, bot_y); ctx.line_to(W + 360, bot_y + 26)
    for x in range(W + 360, -340, -32):
        ctx.line_to(x, bot_y + 26 + math.sin(x * 0.08) * 6.5)
    ctx.close_path(); ctx.fill()

    ctx.set_source_rgba(0.56, 0.92, 0.58, 0.32); ctx.set_line_width(3.0)
    ctx.move_to(-300, bot_y + 1.5); ctx.line_to(W + 360, bot_y + 1.5); ctx.stroke()

    sway = math.sin(beat * math.pi * 1.2) * 3.0
    for i in range(44):
        gx = -240 + i * 28 + ((i * 19) % 14)
        gh = 10 + (i % 4) * 3.5
        ctx.set_source_rgb(0.24, 0.62, 0.36) if i % 2 == 0 else ctx.set_source_rgb(0.16, 0.48, 0.29)
        ctx.move_to(gx - 3, bot_y + 2); ctx.curve_to(gx - 1, bot_y - gh * 0.6, gx + sway, bot_y - gh, gx + 1 + sway, bot_y - gh)
        ctx.line_to(gx + 3, bot_y + 2); ctx.close_path(); ctx.fill()
        if i % 7 == 0:
            ctx.set_source_rgb(1.0, 0.88, 0.42) if i % 14 == 0 else ctx.set_source_rgb(0.98, 0.66, 0.78)
            ctx.arc(gx + sway, bot_y - gh - 1, 2.6, 0, math.tau); ctx.fill()

    for sx in (590, 626, 662, 698, 734):
        ctx.save(); ctx.translate(sx, bot_y + 8); ctx.scale(14, 4.2)
        ctx.set_source_rgba(0.46, 0.44, 0.48, 0.55); ctx.arc(0, 0, 1, 0, math.tau); ctx.fill(); ctx.restore()

    ctx.set_source_rgb(0.36, 0.22, 0.14); ctx.rectangle(58, bot_y - 46, 6, 48); ctx.fill()
    round_rect(ctx, 44, bot_y - 54, 42, 18, 3); ctx.set_source_rgb(0.48, 0.30, 0.18); ctx.fill()
    ctx.set_source_rgb(0.98, 0.92, 0.76); ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(10); ctx.move_to(50, bot_y - 41); ctx.show_text(START_LABEL)

def draw_dave_camp_table(ctx, tx, bot_y):
    """Cozy wooden camp side-table + thermos beside Dave's folding chair during final chill CTA!"""
    ctx.save(); ctx.translate(tx, bot_y)
    # Table legs
    ctx.set_source_rgb(0.34, 0.22, 0.14); ctx.set_line_width(3.4)
    ctx.move_to(-16, -28); ctx.line_to(-20, 0); ctx.move_to(16, -28); ctx.line_to(20, 0); ctx.stroke()
    # Table top
    round_rect(ctx, -22, -33, 44, 7, 3); ctx.set_source_rgb(0.52, 0.34, 0.20); ctx.fill()
    # Coffee thermos & tiny warm lantern
    round_rect(ctx, -14, -52, 11, 20, 3); ctx.set_source_rgb(0.18, 0.64, 0.44); ctx.fill()
    ctx.set_source_rgb(0.86, 0.90, 0.96); ctx.rectangle(-13, -55, 9, 4); ctx.fill()
    round_rect(ctx, 4, -46, 10, 13, 3); ctx.set_source_rgb(1.0, 0.92, 0.55); ctx.fill()
    ctx.restore()

def draw_summit_flag(ctx, fx, fy, beat, start_beat=38.55):
    if beat < start_beat: return
    prog = clamp((beat - start_beat) / 0.45, 0.0, 1.0)
    sc = ease_out_back(prog)
    ctx.save(); ctx.translate(fx, fy); ctx.scale(1.0, sc)
    ctx.save(); ctx.translate(-4, 2); ctx.scale(12, 3.2)
    ctx.set_source_rgba(0.01, 0.02, 0.05, 0.42); ctx.arc(0, 0, 1, 0, math.tau); ctx.fill(); ctx.restore()
    ctx.set_source_rgb(0.88, 0.92, 0.98); ctx.set_line_width(3.6); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(0, 0); ctx.line_to(0, -108); ctx.stroke()
    ctx.set_source_rgb(1.0, 0.86, 0.30); ctx.arc(0, -110, 4.5, 0, math.tau); ctx.fill()
    w1 = math.sin(beat * math.pi * 4.5) * 7.0
    w2 = math.sin((beat - 0.2) * math.pi * 4.5) * 11.0
    ctx.new_path()
    ctx.move_to(1, -105)
    ctx.curve_to(26, -106 + w1, 46, -98 + w2, 68, -90 + w2)
    ctx.line_to(54, -78 + w2 * 0.8)
    ctx.curve_to(34, -74 + w1, 18, -76, 1, -72)
    ctx.close_path()
    fg = cairo.LinearGradient(0, -105, 68, -72)
    fg.add_color_stop_rgb(0, 0.22, 0.74, 0.97); fg.add_color_stop_rgb(1, 1.0, 0.84, 0.29)
    ctx.set_source(fg); ctx.fill()
    ctx.restore()

def draw_star_glint(ctx, x, y, size, alpha):
    """Crisp 4-point star glint sparkling on the Summit Crown!"""
    if alpha <= 0.02 or size <= 0.5: return
    ctx.save(); ctx.translate(x, y)
    ctx.set_source_rgba(1.0, 1.0, 0.92, alpha)
    ctx.new_path()
    for i in range(8):
        r = size if i % 2 == 0 else size * 0.22
        a = i * math.pi / 4.0
        px, py = math.cos(a) * r, math.sin(a) * r
        if i == 0: ctx.move_to(px, py)
        else: ctx.line_to(px, py)
    ctx.close_path(); ctx.fill(); ctx.restore()

yy, xx = np.mgrid[0:H, 0:W]
dist = np.sqrt(((xx - W / 2) / (W * 0.65)) ** 2 + ((yy - H / 2) / (H * 0.65)) ** 2)
vig_mask = np.clip(1.0 - np.clip((dist - 0.65) * 0.58, 0.0, 0.38), 0.62, 1.0).astype(np.float32)[:, :, None]

rng = np.random.default_rng(2026)
BOKEH = [
    (rng.uniform(30, W - 30), rng.uniform(0, H + 500), rng.uniform(18, 36),
     [(1.0, 0.88, 0.51), (0.49, 0.83, 0.99), (0.96, 0.64, 0.77)][i % 3],
     rng.uniform(0.05, 0.09), rng.uniform(0.5, 1.1))
    for i in range(11)
]
FIREFLIES = [(rng.uniform(20, W - 20), rng.uniform(40, 2600), rng.uniform(1.5, 2.8), rng.uniform(0, math.tau), rng.uniform(0.6, 1.5)) for _ in range(36)]
SNOW_CRYSTALS = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(1.8, 3.6), rng.uniform(0.6, 1.6)) for _ in range(32)]
WIND_STREAKS = [(rng.uniform(0, W), rng.uniform(120, H - 200), rng.uniform(65, 145), rng.uniform(220, 380)) for _ in range(12)]
particles, shockwaves, chalk_marks, dust_puffs = [], [], [], []

def spawn_particles(x, y, rgb, count, speed=200.0, gravity=480.0, size=5.2):
    for _ in range(count):
        ang = rng.uniform(0, math.tau); sp = speed * rng.uniform(0.35, 1.15)
        particles.append([x, y, math.cos(ang) * sp, math.sin(ang) * sp - speed * 0.35,
                          rng.uniform(0.45, 0.95), rgb, size * rng.uniform(0.6, 1.25), gravity])

def spawn_dust_puff(x, y, count=7, spread=36.0):
    """Spawns cartoon cloud puffs on heavy impact/landing!"""
    for i in range(count):
        ang = rng.uniform(-math.pi, 0.0)
        sp = rng.uniform(25.0, 90.0)
        dust_puffs.append([x + rng.uniform(-spread, spread), y, math.cos(ang) * sp, math.sin(ang) * sp * 0.45 - 15.0,
                           rng.uniform(10.0, 18.0), 0.75])

LANES = (140, 252, 364, 476)
def hold_offset_x(lane_idx, m_idx):
    return ((m_idx * (lane_idx + 5) * 13) % 24) - 12

# ============================================================
# 2. PROGRESSIVE BOULDERS, CHARACTERS & ENGLISH LEADERBOARD
# ============================================================
INK = (0.04, 0.05, 0.09)

def draw_smooth_limb(ctx, ax, ay, tx, ty, l1, l2, bend, width, rgb, alpha=1.0):
    jx, jy = solve_ik(ax, ay, tx, ty, l1, l2, bend)
    ctx.set_source_rgba(rgb[0], rgb[1], rgb[2], alpha)
    ctx.set_line_width(width)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.move_to(ax, ay)
    ctx.curve_to(jx, jy, jx, jy, tx, ty)
    ctx.stroke()

def draw_gripped_hand(ctx, hx, hy, skin_rgb, thumb_dir=1.0):
    """Crisp small gripped fist with subtle thumb silhouette (better than plain circle on zoom!)."""
    ctx.set_source_rgb(*skin_rgb)
    ctx.arc(hx, hy, 4.1, 0, math.tau); ctx.fill()
    ctx.arc(hx + thumb_dir * 3.1, hy + 1.5, 2.0, 0, math.tau); ctx.fill()

def draw_boulder_obstacle(ctx, bx, by, beat, crack_start, break_beat, fall_dur=2.4):
    """Boulder with progressive 3-branch cracks during crack_start -> break_beat!"""
    if beat > break_beat + fall_dur: return
    ctx.save()
    if beat < break_beat:
        cr_p = clamp((beat - crack_start) / max(0.01, break_beat - crack_start), 0.0, 1.0)
        shake = math.sin(beat * 48) * (1.5 + 2.5 * cr_p) if beat >= crack_start else 0.0
        ctx.translate(bx + shake, by)
        ctx.save(); ctx.translate(-6, 9)
        ctx.new_path()
        ctx.move_to(-42, 10); ctx.line_to(-34, -22); ctx.line_to(4, -30); ctx.line_to(40, -16); ctx.line_to(44, 14); ctx.line_to(8, 24); ctx.line_to(-32, 22); ctx.close_path()
        ctx.set_source_rgba(0.01, 0.01, 0.04, 0.42); ctx.fill(); ctx.restore()
        ctx.new_path()
        ctx.move_to(-42, 10); ctx.line_to(-34, -22); ctx.line_to(4, -30); ctx.line_to(40, -16); ctx.line_to(44, 14); ctx.line_to(8, 24); ctx.line_to(-32, 22); ctx.close_path()
        bg = cairo.LinearGradient(-35, -30, 35, 24)
        bg.add_color_stop_rgb(0, 0.54, 0.46, 0.56); bg.add_color_stop_rgb(1, 0.30, 0.24, 0.34)
        ctx.set_source(bg); ctx.fill()
        ctx.set_source_rgba(1, 0.94, 0.88, 0.24)
        ctx.move_to(-32, -18); ctx.line_to(4, -26); ctx.line_to(34, -14); ctx.line_to(4, -10); ctx.close_path(); ctx.fill()
        # Progressive 3-branch fracture lines!
        if beat >= crack_start:
            ctx.set_source_rgb(1.0, 0.42, 0.35); ctx.set_line_width(2.6 + 1.2 * cr_p); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            # Branch 1 (starts immediately)
            ctx.move_to(2, -28); ctx.line_to(-5, -10)
            if cr_p > 0.30:
                ctx.line_to(7, 4)
            if cr_p > 0.60:
                ctx.line_to(-2, 22)
            ctx.stroke()
            # Branch 2 (left fracture)
            if cr_p > 0.45:
                ctx.set_line_width(2.2)
                ctx.move_to(-5, -10); ctx.line_to(-24, -2)
                if cr_p > 0.72: ctx.line_to(-34, 8)
                ctx.stroke()
            # Branch 3 (right fracture)
            if cr_p > 0.58:
                ctx.move_to(7, 4); ctx.line_to(28, -4)
                ctx.stroke()
    else:
        t_fall = (beat - break_beat) / fall_dur
        dy = (t_fall ** 2) * 760.0
        alpha = clamp(1.0 - max(0.0, t_fall - 0.65) / 0.35, 0.0, 1.0)
        for side in (-1, 1):
            ctx.save()
            ctx.translate(bx + side * (16 + t_fall * 75), by + dy)
            ctx.rotate(side * t_fall * 5.2)
            ctx.new_path()
            ctx.move_to(0, -24); ctx.line_to(side * 38, -14); ctx.line_to(side * 40, 14); ctx.line_to(0, 20); ctx.close_path()
            ctx.set_source_rgba(0.46, 0.38, 0.48, alpha); ctx.fill()
            ctx.restore()
    ctx.restore()

def draw_stroked_text(ctx, x, y, text, size, rgb, stroke_w=5.5, align="center"):
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(size)
    ext = ctx.text_extents(text)
    tx = x - ext.width / 2 - ext.x_bearing if align == "center" else x
    ctx.move_to(tx, y); ctx.text_path(text)
    ctx.set_source_rgb(*INK); ctx.set_line_width(stroke_w); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
    ctx.set_source_rgb(*rgb); ctx.fill()

def draw_bubble(ctx, x, y, text, accent_rgb, prog, tail_dx=0.0, scale_mult=1.0):
    if prog <= 0.0 or prog >= 1.0: return
    sc = (ease_out_back(prog / 0.22) if prog < 0.22 else 1.0) * scale_mult
    alpha = (1.0 - (prog - 0.78) / 0.22) if prog > 0.78 else 1.0
    if alpha <= 0.02: return
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(20)
    ext = ctx.text_extents(text)
    bw, bh = ext.width + 30, 44
    round_rect(ctx, -bw / 2, -bh + 5, bw, bh, 14)
    ctx.set_source_rgba(0, 0, 0, 0.45 * alpha); ctx.fill()
    round_rect(ctx, -bw / 2, -bh, bw, bh, 14)
    ctx.set_source_rgba(0.05, 0.08, 0.14, 0.97 * alpha); ctx.fill_preserve()
    ctx.set_source_rgba(*accent_rgb, alpha); ctx.set_line_width(2.6); ctx.stroke()
    ctx.move_to(tail_dx - 6, 0); ctx.line_to(tail_dx + 6, 0); ctx.line_to(tail_dx, 9); ctx.close_path()
    ctx.set_source_rgba(*accent_rgb, alpha); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, alpha)
    ctx.move_to(-ext.width / 2 - ext.x_bearing, -bh / 2 + ext.height / 2 - 2)
    ctx.show_text(text); ctx.restore()

def draw_comic_sfx(ctx, x, y, text, rgb, prog):
    if prog <= 0.0 or prog >= 1.0: return
    sc = ease_out_back(prog / 0.24) if prog < 0.24 else 1.0
    alpha = (1.0 - (prog - 0.72) / 0.28) if prog > 0.72 else 1.0
    ctx.save(); ctx.translate(x, y - prog * 26); ctx.rotate(-0.08); ctx.scale(sc, sc)
    ctx.new_path()
    for i in range(12):
        r = 54 if i % 2 == 0 else 26; a = i * math.pi / 6
        px, py = math.cos(a) * r, math.sin(a) * r - 10
        if i == 0: ctx.move_to(px, py)
        else: ctx.line_to(px, py)
    ctx.close_path(); ctx.set_source_rgba(*rgb, 0.30 * alpha); ctx.fill()
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(46)
    ext = ctx.text_extents(text)
    ctx.move_to(-ext.width / 2 - ext.x_bearing, 0); ctx.text_path(text)
    ctx.set_source_rgba(*INK, alpha); ctx.set_line_width(8.5); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke_preserve()
    ctx.set_source_rgba(*rgb, alpha); ctx.fill(); ctx.restore()

def draw_micro_battery(ctx, x, y, beat):
    blink_on = (math.sin(beat * math.pi * 6.0) > -0.2)
    ctx.save(); ctx.translate(x, y + math.sin(beat * 6) * 3.0)
    round_rect(ctx, -18, -11, 34, 22, 5)
    ctx.set_source_rgba(0.05, 0.07, 0.12, 0.92); ctx.fill_preserve()
    ctx.set_source_rgb(1.0, 0.32, 0.36); ctx.set_line_width(2.2); ctx.stroke()
    ctx.set_source_rgb(1.0, 0.32, 0.36); ctx.rectangle(16, -5, 4, 10); ctx.fill()
    if blink_on:
        ctx.set_source_rgb(1.0, 0.28, 0.32); ctx.rectangle(-13, -6, 6, 12); ctx.fill()
    ctx.restore()

def draw_micro_alert(ctx, x, y, beat):
    sc = 1.0 + 0.18 * abs(math.sin(beat * math.pi * 6.0))
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
    ctx.set_source_rgb(1.0, 0.25, 0.32); ctx.arc(0, 0, 17, 0, math.tau); ctx.fill()
    ctx.set_source_rgb(1, 1, 1)
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(24); ctx.move_to(-4.5, 8.5); ctx.show_text("!")
    ctx.restore()

def draw_milestone_pop(ctx, x, y, text, prog):
    if prog <= 0.0 or prog >= 1.0: return
    sc = ease_out_back(prog / 0.25) if prog < 0.25 else 1.0
    al = (1.0 - (prog - 0.70) / 0.30) if prog > 0.70 else 1.0
    ctx.save(); ctx.translate(x + 48, y - 80 - prog * 34); ctx.scale(sc, sc)
    round_rect(ctx, -42, -18, 84, 32, 16)
    ctx.set_source_rgba(0.06, 0.12, 0.22, 0.90 * al); ctx.fill_preserve()
    ctx.set_source_rgba(1.0, 0.86, 0.32, al); ctx.set_line_width(2.0); ctx.stroke()
    ctx.set_source_rgba(1.0, 0.92, 0.45, al)
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(15); ctx.move_to(-30, 3); ctx.show_text(text)
    ctx.restore()

def draw_live_leaderboard(ctx, items, alpha, rank_deltas, beat):
    """Wide clean LIVE RANK #1-#4 card showing full English names without truncation!"""
    if alpha <= 0.02: return
    ranked = sorted(items, key=lambda d: d["m"], reverse=True)
    ctx.save()
    bx, by, bw, bh = W - 216, 76, 198, 134
    round_rect(ctx, bx, by, bw, bh, 14)
    ctx.set_source_rgba(0.04, 0.06, 0.12, 0.85 * alpha); ctx.fill_preserve()
    ctx.set_source_rgba(1.0, 1.0, 1.0, 0.22 * alpha); ctx.set_line_width(1.4); ctx.stroke()

    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(11)
    ctx.set_source_rgba(1.0, 0.86, 0.35, 0.95 * alpha)
    ctx.move_to(bx + 12, by + 20); ctx.show_text(RANK_LABEL)
    ctx.set_source_rgba(1.0, 0.30, 0.35, alpha); ctx.arc(bx + bw - 16, by + 16, 4.0, 0, math.tau); ctx.fill()

    for idx, d in enumerate(ranked):
        ry = by + 42 + idx * 24
        col = hex_rgb(d["color"])
        ctx.set_font_size(12)
        ctx.set_source_rgba(1, 1, 1, (0.95 if idx == 0 else 0.65) * alpha)
        ctx.move_to(bx + 11, ry); ctx.show_text(f"#{idx + 1}")
        ctx.set_source_rgba(*col, alpha); ctx.arc(bx + 36, ry - 4, 4.5, 0, math.tau); ctx.fill()
        ctx.set_font_size(11.0)
        ctx.set_source_rgba(1, 1, 1, 0.92 * alpha)
        ctx.move_to(bx + 46, ry); ctx.show_text(d["id"])

        delta_dir, exp_b = rank_deltas.get(d["id"], (0, -1.0))
        if delta_dir != 0 and beat < exp_b:
            fl = 0.6 + 0.4 * abs(math.sin(beat * math.pi * 6.0))
            ax, ay = bx + 138, ry - 4
            if delta_dir > 0:
                ctx.set_source_rgba(0.29, 0.92, 0.52, fl * alpha)
                ctx.move_to(ax, ay - 4.5); ctx.line_to(ax + 4.5, ay + 3.5); ctx.line_to(ax - 4.5, ay + 3.5); ctx.close_path(); ctx.fill()
            else:
                ctx.set_source_rgba(1.0, 0.32, 0.38, fl * alpha)
                ctx.move_to(ax, ay + 4.5); ctx.line_to(ax + 4.5, ay - 3.5); ctx.line_to(ax - 4.5, ay - 3.5); ctx.close_path(); ctx.fill()

        m_str = f"{int(round(d['m']))}m"
        ext = ctx.text_extents(m_str)
        ctx.set_source_rgba(*col, alpha)
        ctx.move_to(bx + bw - 10 - ext.width, ry); ctx.show_text(m_str)
    ctx.restore()

def draw_anger_vein(ctx, x, y, beat):
    sc = 1.0 + 0.14 * math.sin(beat * math.pi * 6)
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
    ctx.set_source_rgb(1.0, 0.30, 0.36); ctx.set_line_width(2.4); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        ctx.move_to(sx * 2, sy * 8); ctx.curve_to(sx * 2, sy * 2, sx * 2, sy * 2, sx * 8, sy * 2); ctx.stroke()
    ctx.restore()

def draw_stamina_bar(ctx, x, y, frac):
    ctx.save(); ctx.translate(x, y)
    round_rect(ctx, -7, -36, 14, 72, 6)
    ctx.set_source_rgba(0.04, 0.06, 0.11, 0.88); ctx.fill()
    fh = max(3.5, 62.0 * clamp(frac, 0.0, 1.0))
    col = (0.29, 0.87, 0.50) if frac > 0.5 else ((1.0, 0.84, 0.29) if frac > 0.22 else (1.0, 0.30, 0.34))
    round_rect(ctx, -4, 31 - fh, 8, fh, 3)
    ctx.set_source_rgb(*col); ctx.fill()
    ctx.restore()

def biome_rim_color(ch_m):
    """Biome-adaptive rim light: warm sunset (0-50m) -> lavender-silver (50-105m) -> aurora-gold (105-150m)!"""
    if ch_m < 52.0:
        return (1.0, 0.86, 0.62)
    elif ch_m < 104.0:
        return lerp_rgb((1.0, 0.86, 0.62), (0.86, 0.80, 1.0), (ch_m - 52.0) / 52.0)
    else:
        return lerp_rgb((0.72, 0.94, 1.0), (1.0, 0.94, 0.62), clamp((ch_m - 104.0) / 46.0, 0.0, 1.0))

def draw_3q_head_expression(ctx, style, hair, expr, face_dir, beat, alt_wind=0.0, crown_glow=0.0, rim_col=(1, 1, 1)):
    ctx.save()
    ctx.translate(0, -58)
    ctx.scale(1.14, 1.14)
    ctx.translate(0, 56)
    gx = face_dir * 4.2

    if face_dir != 0:
        ctx.set_source_rgb(0.92, 0.75, 0.60)
        ctx.arc(-face_dir * 12.6, -54, 3.3, 0, math.tau); ctx.fill()

    ctx.save(); ctx.translate(0, -56); ctx.scale(13.5, 15.1)
    ctx.set_source_rgb(0.97, 0.81, 0.66); ctx.arc(0, 0, 1, 0, math.tau); ctx.fill(); ctx.restore()

    if crown_glow > 0.02:
        ctx.save(); ctx.translate(0, -56); ctx.scale(13.5, 15.1)
        cg = cairo.LinearGradient(0, -1, 0, 0.7)
        cg.add_color_stop_rgba(0, 1.0, 0.92, 0.48, 0.45 * crown_glow)
        cg.add_color_stop_rgba(1, 1.0, 0.92, 0.48, 0.0)
        ctx.set_source(cg); ctx.arc(0, 0, 1, 0, math.tau); ctx.fill(); ctx.restore()

    if face_dir != 0:
        ctx.set_source_rgb(0.92, 0.72, 0.56)
        ctx.move_to(gx + face_dir * 3.8, -55); ctx.line_to(gx + face_dir * 6.0, -52); ctx.line_to(gx + face_dir * 3.6, -51); ctx.close_path(); ctx.fill()

    ctx.set_source_rgba(0.96, 0.45, 0.52, 0.25)
    ctx.arc(gx - 5.2, -50, 2.7, 0, math.tau); ctx.fill()
    ctx.arc(gx + 5.2, -50, 2.7, 0, math.tau); ctx.fill()

    ctx.set_source_rgb(*hair)
    ctx.move_to(-14.0, -58); ctx.curve_to(-15.0, -75, 15.0, -75, 14.0, -58)
    ctx.line_to(9.5, -63); ctx.line_to(3.5 + gx * 0.3, -57.5); ctx.line_to(-2.5 + gx * 0.3, -63); ctx.line_to(-9.0, -58.5); ctx.close_path(); ctx.fill()
    if face_dir != 0:
        ctx.arc(-face_dir * 7.5, -58, 7.6, 0, math.tau); ctx.fill()
    ctx.set_source_rgba(*rim_col, 0.36); ctx.set_line_width(1.6)
    ctx.arc(0, -58, 12.2, math.pi * 1.18, math.pi * 1.82); ctx.stroke()

    if style == "spiky":
        ctx.set_source_rgb(*hair)
        ctx.move_to(-10, -69); ctx.line_to(-4, -84); ctx.line_to(3, -72); ctx.line_to(10, -83); ctx.line_to(13, -67); ctx.fill()
    elif style == "band":
        ctx.set_source_rgb(0.96, 0.62, 0.04); ctx.rectangle(-13.8, -65, 27.6, 4.2); ctx.fill()
        wind_amp = 0.8 if expr == "exhausted" else (6.5 + alt_wind * 5.0)
        flap1 = math.sin(beat * math.pi * 6.5) * wind_amp
        flap2 = math.sin((beat - 0.18) * math.pi * 6.5) * (wind_amp * 1.45)
        tail_dir = -1.0 if face_dir >= 0 else 1.0
        drop_y = 14.0 if expr == "exhausted" else 4.0
        draw_smooth_limb(ctx, tail_dir * 12, -63, tail_dir * 26, -60 + drop_y + flap1, 10, 10, tail_dir * 0.3, 3.6, (0.96, 0.62, 0.04))
        draw_smooth_limb(ctx, tail_dir * 11, -61, tail_dir * 23, -53 + drop_y + flap2, 9, 9, tail_dir * 0.4, 3.0, (0.85, 0.46, 0.02))
    elif style == "headlamp":
        ctx.set_source_rgb(0.20, 0.25, 0.33); ctx.rectangle(-13.8, -66, 27.6, 3.8); ctx.fill()
        ctx.set_source_rgb(0.92, 0.97, 1.0); ctx.arc(gx * 0.9, -64, 4.0, 0, math.tau); ctx.fill()

    blink = ((beat + (0.7 if style == "glasses" else (1.4 if style == "headlamp" else 0.0))) % 3.8) < 0.14
    eye_l, eye_r = (gx - 4.1, -54.0), (gx + 4.1, -54.0)

    if expr == "knocked_out":
        ctx.set_source_rgb(*INK); ctx.set_line_width(2.0); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for ex, ey in (eye_l, eye_r):
            ctx.move_to(ex - 2.4, ey - 2.4); ctx.line_to(ex + 2.4, ey + 2.4)
            ctx.move_to(ex + 2.4, ey - 2.4); ctx.line_to(ex - 2.4, ey + 2.4); ctx.stroke()
    elif expr == "happy_win":
        ctx.set_source_rgb(*INK); ctx.set_line_width(2.2); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for ex, ey in (eye_l, eye_r):
            ctx.arc(ex, ey + 1.0, 3.0, math.pi * 1.15, math.pi * 1.85); ctx.stroke()
    elif expr == "shock_shrink":
        # Classic comic wide-white eyes with tiny shrunken pinpoint pupils right before boulder breaks!
        ctx.set_source_rgb(1, 1, 1)
        ctx.arc(eye_l[0], eye_l[1], 3.5, 0, math.tau); ctx.fill()
        ctx.arc(eye_r[0], eye_r[1], 3.5, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(*INK)
        ctx.arc(eye_l[0], eye_l[1], 1.2, 0, math.tau); ctx.fill()
        ctx.arc(eye_r[0], eye_r[1], 1.2, 0, math.tau); ctx.fill()
    elif blink or expr == "exhausted":
        ctx.set_source_rgb(*INK); ctx.set_line_width(2.0); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for ex, ey in (eye_l, eye_r):
            ctx.move_to(ex - 2.8, ey); ctx.line_to(ex + 2.8, ey); ctx.stroke()
    else:
        eye_r_sz = 3.0 if expr == "shocked" else 2.5
        ctx.set_source_rgb(*INK)
        ctx.arc(eye_l[0], eye_l[1], eye_r_sz, 0, math.tau); ctx.fill()
        ctx.arc(eye_r[0], eye_r[1], eye_r_sz, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(1, 1, 1)
        ctx.arc(eye_l[0] + 0.8, eye_l[1] - 0.9, 1.0, 0, math.tau); ctx.fill()
        ctx.arc(eye_r[0] + 0.8, eye_r[1] - 0.9, 1.0, 0, math.tau); ctx.fill()

    if style == "glasses":
        ctx.set_source_rgb(0.92, 0.85, 1.0); ctx.set_line_width(1.6)
        ctx.arc(eye_l[0], eye_l[1], 4.2, 0, math.tau); ctx.stroke()
        ctx.arc(eye_r[0], eye_r[1], 4.2, 0, math.tau); ctx.stroke()
        ctx.move_to(eye_l[0] + 4.2, eye_l[1]); ctx.line_to(eye_r[0] - 4.2, eye_r[1]); ctx.stroke()

    ctx.set_source_rgb(*hair); ctx.set_line_width(2.0); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    if expr in ("fierce", "angry"):
        ctx.move_to(eye_l[0] - 2.8, eye_l[1] - 4.7); ctx.line_to(eye_l[0] + 2.4, eye_l[1] - 2.7); ctx.stroke()
        ctx.move_to(eye_r[0] - 2.4, eye_r[1] - 2.7); ctx.line_to(eye_r[0] + 2.8, eye_r[1] - 4.7); ctx.stroke()
    elif expr in ("worried", "shocked", "shock_shrink", "exhausted"):
        ctx.move_to(eye_l[0] - 2.6, eye_l[1] - 3.3); ctx.line_to(eye_l[0] + 2.2, eye_l[1] - 5.2); ctx.stroke()
        ctx.move_to(eye_r[0] - 2.2, eye_r[1] - 5.2); ctx.line_to(eye_r[0] + 2.6, eye_r[1] - 3.3); ctx.stroke()
    elif expr == "focused":
        ctx.move_to(eye_l[0] - 2.4, eye_l[1] - 4.1); ctx.line_to(eye_l[0] + 2.4, eye_l[1] - 3.7); ctx.stroke()
        ctx.move_to(eye_r[0] - 2.4, eye_r[1] - 3.7); ctx.line_to(eye_r[0] + 2.4, eye_r[1] - 4.1); ctx.stroke()

    mx, my = gx, -47.0
    ctx.set_source_rgb(0.32, 0.14, 0.14); ctx.set_line_width(1.8); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    if expr in ("shocked", "shock_shrink"):
        ctx.arc(mx, my + 0.6, 3.1, 0, math.tau); ctx.fill()
    elif expr == "exhausted":
        ctx.arc(mx, my + 1.0, 2.6, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(0.95, 0.45, 0.52); ctx.arc(mx, my + 2.9, 1.9, 0, math.pi); ctx.fill()
    elif expr in ("happy_win", "selfie_grin"):
        ctx.arc(mx, my - 1.0, 3.8, 0.1 * math.pi, 0.9 * math.pi); ctx.stroke()
    elif expr == "fierce":
        round_rect(ctx, mx - 3.4, my - 1.5, 6.8, 3.6, 1.5); ctx.fill()
        ctx.set_source_rgb(1, 1, 1); ctx.rectangle(mx - 2.4, my - 1.2, 4.8, 1.3); ctx.fill()
    elif expr in ("worried", "angry"):
        ctx.arc(mx, my + 2.7, 3.2, math.pi * 1.15, math.pi * 1.85); ctx.stroke()
    else:
        ctx.move_to(mx - 2.3, my); ctx.line_to(mx + 2.3, my - 0.5); ctx.stroke()

    if expr in ("shocked", "shock_shrink", "exhausted", "worried"):
        ctx.set_source_rgb(0.22, 0.74, 0.97)
        ctx.arc(-16, -59 + ((beat * 28) % 14), 2.5, 0, math.tau); ctx.fill()
        if expr in ("shocked", "shock_shrink"):
            ctx.arc(16, -55 + (((beat + 0.4) * 28) % 14), 2.3, 0, math.tau); ctx.fill()

    ctx.restore()


C0, C1, C2, C3 = CHARS_CFG[0], CHARS_CFG[1], CHARS_CFG[2], CHARS_CFG[3]
SILHOUETTES = {c["id"]: SILHOUETTE_PRESETS.get(c.get("silhouette", "balanced"), SILHOUETTE_PRESETS["balanced"]) for c in CHARS_CFG}

def compute_snappy_hold_limbs(ch_m, lane_idx):
    step_m = 6.0
    m_cell = ch_m / step_m
    idx = int(math.floor(m_cell))

    def limb_y_hand(phase_val):
        p = phase_val % 1.0
        if p < 0.26:
            u = ease_out_back(p / 0.26)
            return lerp(-30.0, -69.0, clamp(u, 0.0, 1.06))
        else:
            u = (p - 0.26) / 0.74
            return lerp(-69.0, -30.0, u)

    def limb_y_foot(phase_val):
        p = phase_val % 1.0
        if p < 0.24:
            u = ease_out_cubic(p / 0.24)
            return lerp(36.0, 17.0, u)
        else:
            u = (p - 0.24) / 0.76
            return lerp(17.0, 36.0, u)

    lh_y = limb_y_hand(m_cell)
    rh_y = limb_y_hand(m_cell + 0.5)
    lf_y = limb_y_foot(m_cell + 0.5)
    rf_y = limb_y_foot(m_cell)
    ox_l = clamp(hold_offset_x(lane_idx, idx) * 0.4, -5, 5)
    ox_r = clamp(hold_offset_x(lane_idx, idx + 1) * 0.4, -5, 5)
    bounce = math.sin(m_cell * math.pi * 2.0)
    scy = 1.0 + 0.065 * bounce
    scx = 1.0 - 0.05 * bounce
    return (-13.5 + ox_l, lh_y), (13.5 + ox_r, rh_y), (-6.2, lf_y), (6.2, rf_y), scx, scy


def draw_true_silhouette_shadow(ctx, sil, l_hand, r_hand, l_foot, r_foot, l_arm_bend, r_arm_bend, l_leg_bend, r_leg_bend):
    sh_col = (0.01, 0.01, 0.04)
    sh_a = 0.23
    ctx.save()
    ctx.translate(-5.5, 6.5)
    draw_smooth_limb(ctx, -sil["sh"], -31, l_hand[0], l_hand[1], 19, 18, l_arm_bend, sil["arm_w"], sh_col, sh_a)
    draw_smooth_limb(ctx, sil["sh"], -31, r_hand[0], r_hand[1], 19, 18, r_arm_bend, sil["arm_w"], sh_col, sh_a)
    draw_smooth_limb(ctx, -5.4, 3, l_foot[0], l_foot[1], 18, 18, l_leg_bend, 8.4, sh_col, sh_a)
    draw_smooth_limb(ctx, 5.4, 3, r_foot[0], r_foot[1], 18, 18, r_leg_bend, 8.4, sh_col, sh_a)
    sh, hp = sil["sh"], sil["hp"]
    ctx.new_path()
    ctx.move_to(-sh, -37); ctx.curve_to(-(sh + 5.2), -34, -(hp + 4.2), -14, -hp, 5)
    ctx.line_to(hp, 5); ctx.curve_to(hp + 4.2, -14, sh + 5.2, -34, sh, -37); ctx.close_path()
    ctx.set_source_rgba(*sh_col, sh_a); ctx.fill()
    ctx.save(); ctx.translate(0, -58); ctx.scale(15.2, 17.0)
    ctx.set_source_rgba(*sh_col, sh_a); ctx.arc(0, 0, 1, 0, math.tau); ctx.fill(); ctx.restore()
    ctx.restore()


def draw_lineless_climber(ctx, ch, beat, alt_wind=0.0):
    cid, sx, sy, ch_m, lane_idx, col, dark, hair, mode, face_dir, style, expr = (
        ch["id"], ch["x"], ch["y"], ch["m"], ch["lane_idx"], hex_rgb(ch["color"]), hex_rgb(ch["dark"]),
        hex_rgb(ch["hair"]), ch["mode"], ch["face_dir"], ch["style"], ch["expr"]
    )
    sil = SILHOUETTES[cid]
    rim_col = biome_rim_color(ch_m)
    lag_beat = beat - 0.14
    off_x = off_y = rot = 0.0
    scx = scy = 1.0
    hop_y = 0.0

    l_hand, r_hand = (-14, -54), (14, -54)
    l_foot, r_foot = (-6.2, 36), (6.2, 36)
    l_leg_bend, r_leg_bend = -0.32, 0.32
    l_arm_bend, r_arm_bend = -0.60, 0.60
    breath = math.sin(beat * math.pi * 1.4)

    if mode in ("sprint", "steady_climb", "aggressive_climb"):
        l_hand, r_hand, l_foot, r_foot, scx, scy = compute_snappy_hold_limbs(ch_m, lane_idx)
        if mode == "sprint":
            rot = math.sin(beat * math.pi * 4.2) * 0.065
            off_y = -abs(math.sin(beat * math.pi * 4.2)) * 5.0
        elif mode == "aggressive_climb":
            rot = -0.04 + math.sin(beat * math.pi * 3.4) * 0.07
            off_x = math.cos(beat * math.pi * 3.4) * 2.4
        else:
            rot = math.sin(lag_beat * math.pi) * 0.045
    elif mode == "collapse":
        p = math.sin(beat * math.pi * 4.0)
        off_y, rot, scy = 4 + p * 1.4, 0.12, 0.94 + p * 0.03
        l_hand, r_hand = (-15, 2), (15, 4)
        l_foot, r_foot = (-8, 34), (8, 34)
    elif mode == "selfie":
        swing = math.sin(beat * math.pi * 1.6) * 4.5
        off_y, rot = 2 + breath * 1.2, -0.05
        scy = 1.0 + breath * 0.018
        l_hand = (-15, -2)
        r_hand = (24, -48 + math.sin(beat * 2) * 2.0)
        l_foot, r_foot = (-8, 34), (7 + swing, 36 - abs(swing) * 0.25)
    elif mode == "hesitate":
        reach = max(0.0, math.sin(beat * math.pi * 1.4))
        off_y = -reach * 2.5
        l_hand = (-14, -48 - reach * 16)
        r_hand = (14, -34)
        l_foot, r_foot = (-6.2, 35 - reach * 4), (6.2, 36)
    elif mode == "brush_dust":
        sw = math.sin(beat * math.pi * 7.0)
        off_y = 1.5; rot = 0.05
        l_hand = (-14, -46)
        r_hand = (-8 + sw * 9.0, -35 + abs(sw) * 4.0)
        l_foot, r_foot = (-6.2, 36), (6.2, 36)
    elif mode == "laser_measure":
        scan = math.sin(beat * math.pi * 1.5)
        off_x = scan * 2.0
        scy = 1.0 + breath * 0.018
        l_hand = (-15, -24 + scan * 2)
        r_hand = (15, -24 - scan * 2)
        l_foot, r_foot = (-6.2, 36), (6.2, 36)
    elif mode == "reach_help":
        pul = math.sin(beat * math.pi * 4.0) * 3.0
        rot = 0.10; off_x = 3.0
        l_hand = (-12, -64)
        r_hand = (34 + pul, -32 + pul * 0.4)
        r_arm_bend = 0.25
        l_foot, r_foot = (-6.5, 34), (7.5, 35)
    elif mode == "win_crown":
        if 38.25 <= beat < 39.25:
            hp_t = (beat - 38.25) / 1.0
            hop_y = -math.sin(hp_t * math.pi) * 22.0
            scy = 1.0 + math.sin(hp_t * math.pi) * 0.07
            scx = 1.0 - math.sin(hp_t * math.pi) * 0.05
            l_hand, r_hand = (-22, -74), (22, -74)
        else:
            p = math.sin(beat * math.pi * 1.8)
            scy = 1.0 + p * 0.02
            l_hand, r_hand = (-20, -70 - p * 3), (20, -70 - p * 3)
        l_foot, r_foot = (-7, 36), (7, 36)
    elif mode == "hang_one_hand":
        kick = math.sin(beat * math.pi * 8.0)
        rot, off_y = math.sin(lag_beat * math.pi * 3.0) * 0.14, 12
        l_hand, r_hand = (-4, -74), (22, -20 + kick * 10)
        l_foot, r_foot = (-8 + kick * 10, 38), (8 - kick * 10, 38)
    elif mode == "midair_freeze":
        off_y = math.sin(beat * 40) * 1.5
        l_hand, r_hand = (-24, -50), (24, -50)
        l_foot, r_foot = (-10, 32), (10, 28)
    elif mode == "tumble_fall":
        rot = (beat - 34.4) * 6.5
        l_hand, r_hand = (-24, -38), (24, -18)
        l_foot, r_foot = (-12, 30), (12, 22)
    elif mode == "knocked_out":
        # Lying horizontally right on top of the 62m rock ledge!
        twitch = 0.06 * math.sin(beat * 35.0) if (beat % 2.4) < 0.25 else 0.0
        rot, off_y = 1.52 + twitch, 26.0
        l_hand, r_hand = (-16, -8), (18, -4)
        l_foot, r_foot = (-7, 35), (7, 34)

    if ch_m < 1.5 and off_y > 0:
        off_y = 0.0

    crown_glow = clamp((ch_m - 120.0) / 30.0, 0.0, 1.0) if cid == C2["id"] else 0.0

    ctx.save()
    ctx.translate(sx + off_x * CHAR_SCALE, sy + (off_y + hop_y) * CHAR_SCALE)

    if mode == "sprint" and beat < 7.8:
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for sl_i in range(4):
            lx_s = (-32 + sl_i * 21) + math.sin(beat * 12 + sl_i) * 4
            ly_s = 32 + ((beat * 90 + sl_i * 37) % 55)
            ctx.set_source_rgba(*col, 0.36); ctx.set_line_width(2.4)
            ctx.move_to(lx_s, ly_s); ctx.line_to(lx_s, ly_s + 42); ctx.stroke()
    elif mode == "tumble_fall":
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for sl_i in range(5):
            lx_s = -38 + sl_i * 19
            ly_s = -110 - ((beat * 120 + sl_i * 29) % 50)
            ctx.set_source_rgba(1.0, 0.45, 0.50, 0.45); ctx.set_line_width(2.8)
            ctx.move_to(lx_s, ly_s); ctx.line_to(lx_s, ly_s + 58); ctx.stroke()

    ctx.scale(CHAR_SCALE * sil["sx"], CHAR_SCALE * sil["sy"])

    rad = 102 if mode == "win_crown" else 68
    lp_bg = cairo.RadialGradient(0, -24, 6, 0, -24, rad)
    lp_bg.add_color_stop_rgba(0, *col, 0.24 if mode != "win_crown" else 0.34)
    lp_bg.add_color_stop_rgba(0.55, *col, 0.08); lp_bg.add_color_stop_rgba(1, *col, 0.0)
    ctx.set_source(lp_bg); ctx.arc(0, -24, rad, 0, math.tau); ctx.fill()

    # Headlamp beam tracks Discipline's gaze direction (swings right to Ego during reach_help; off at summit!)
    if cid == C2["id"] and mode in ("steady_climb", "reach_help"):
        if mode == "reach_help":
            lg = cairo.LinearGradient(4, -66, 115, -125)
            lg.add_color_stop_rgba(0, 0.78, 0.94, 1.0, 0.26); lg.add_color_stop_rgba(1, 0.78, 0.94, 1.0, 0.0)
            ctx.set_source(lg); ctx.move_to(4, -70); ctx.line_to(118, -162); ctx.line_to(125, -72); ctx.line_to(4, -60); ctx.close_path(); ctx.fill()
        else:
            lg = cairo.LinearGradient(-4, -66, -34, -185)
            lg.add_color_stop_rgba(0, 0.73, 0.90, 0.99, 0.22); lg.add_color_stop_rgba(1, 0.73, 0.90, 0.99, 0.0)
            ctx.set_source(lg); ctx.move_to(-8, -66); ctx.line_to(-75, -185); ctx.line_to(15, -185); ctx.line_to(4, -66); ctx.close_path(); ctx.fill()

    # Flat ground shadow when standing on summit plateau OR on a rock ledge (win_crown, selfie, laser_measure, knocked_out)
    if mode == "win_crown":
        sh_scale = clamp(1.0 + hop_y / 45.0, 0.55, 1.0)
        ctx.save(); ctx.translate(-3, 40.5 - hop_y); ctx.scale(19.0 * sh_scale, 4.2 * sh_scale)
        ctx.set_source_rgba(0.01, 0.02, 0.05, 0.44 * sh_scale); ctx.arc(0, 0, 1, 0, math.tau); ctx.fill(); ctx.restore()

    ctx.rotate(rot); ctx.scale(scx, scy)

    if mode not in ("tumble_fall", "midair_freeze", "win_crown", "knocked_out"):
        draw_true_silhouette_shadow(ctx, sil, l_hand, r_hand, l_foot, r_foot, l_arm_bend, r_arm_bend, l_leg_bend, r_leg_bend)

    if cid == C2["id"]:
        pack_x = 9.0 if face_dir < 0 else -19.0
        round_rect(ctx, pack_x, -34, 11, 26, 4.5)
        ctx.set_source_rgb(0.11, 0.24, 0.36); ctx.fill()
        ctx.set_source_rgb(0.38, 0.78, 0.96); ctx.rectangle(pack_x + 2, -26, 7, 3.2); ctx.fill()

    draw_smooth_limb(ctx, -sil["sh"], -31, l_hand[0], l_hand[1], 19, 18, l_arm_bend, sil["arm_w"], dark)
    draw_gripped_hand(ctx, l_hand[0], l_hand[1], (0.92, 0.74, 0.58), thumb_dir=1.0)

    pants_c = (0.14, 0.18, 0.28) if cid != C1["id"] else (0.19, 0.16, 0.28)
    pants_d = (0.10, 0.13, 0.21)
    draw_smooth_limb(ctx, -5.4, 3, l_foot[0], l_foot[1], 18, 18, l_leg_bend, 8.4, pants_d)
    draw_smooth_limb(ctx, 5.4, 3, r_foot[0], r_foot[1], 18, 18, r_leg_bend, 8.4, pants_c)
    for bx, by in (l_foot, r_foot):
        ctx.save(); ctx.translate(bx, by + 2.2); ctx.scale(7.2, 4.0)
        ctx.set_source_rgb(0.08, 0.10, 0.17); ctx.arc(0, 0, 1, 0, math.tau); ctx.fill(); ctx.restore()
        ctx.set_source_rgb(*col); ctx.rectangle(bx - 4.8, by + 3.8, 9.6, 2.0); ctx.fill()

    if cid == C2["id"]:
        w_mult = 1.0 + alt_wind * 0.95
        fl1 = math.sin(lag_beat * math.pi * 4.2) * 5.5 * w_mult
        fl2 = math.sin((lag_beat - 0.18) * math.pi * 4.2) * 9.5 * w_mult
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgb(0.49, 0.83, 0.99); ctx.set_line_width(5.4)
        ctx.move_to(-6, -34); ctx.curve_to(-22, -28 + fl1, -34, -18 + fl2, -48 - alt_wind * 6, -12 + fl2); ctx.stroke()

    sh, hp = sil["sh"], sil["hp"]
    ctx.new_path()
    ctx.move_to(-sh, -37); ctx.curve_to(-(sh + 5.2), -34, -(hp + 4.2), -14, -hp, 5)
    ctx.line_to(hp, 5); ctx.curve_to(hp + 4.2, -14, sh + 5.2, -34, sh, -37); ctx.close_path()
    tg = cairo.LinearGradient(-sh - 4, -36, sh + 4, 6)
    tg.add_color_stop_rgb(0, *col); tg.add_color_stop_rgb(1, *lerp_rgb(col, dark, 0.45))
    ctx.set_source(tg); ctx.fill_preserve()
    ctx.save(); ctx.clip()
    ctx.set_source_rgba(*dark, 0.35)
    ctx.move_to(-20, -40); ctx.line_to(-4, -40); ctx.curve_to(-6, -14, -2, 7, 16, 7); ctx.line_to(-20, 7); ctx.close_path(); ctx.fill()
    if cid == C1["id"]:
        ctx.set_source_rgb(0.96, 0.97, 1.0); ctx.move_to(-5.5 + face_dir * 2, -37); ctx.line_to(face_dir * 2, -21); ctx.line_to(5.5 + face_dir * 2, -37); ctx.close_path(); ctx.fill()
        ctx.set_source_rgb(0.45, 0.16, 0.72); ctx.move_to(face_dir * 2, -35); ctx.line_to(face_dir * 2 + 2.2, -25); ctx.line_to(face_dir * 2, -22); ctx.line_to(face_dir * 2 - 2.2, -25); ctx.close_path(); ctx.fill()
    elif cid == C3["id"]:
        ctx.set_source_rgb(0.14, 0.08, 0.14); ctx.rectangle(-18, 0, 36, 6); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.35); ctx.rectangle(-18, -32, 36, 2.4); ctx.fill()
    elif cid == C0["id"]:
        ctx.set_source_rgba(1, 0.98, 0.85, 0.35)
        ctx.move_to(-14, -22); ctx.line_to(14, -30); ctx.line_to(14, -24); ctx.line_to(-14, -16); ctx.close_path(); ctx.fill()
        # Cute hoodie drawstrings
        ctx.set_source_rgba(1, 1, 1, 0.78); ctx.set_line_width(1.3); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(-2.2, -35); ctx.line_to(-2.8, -24); ctx.move_to(2.8, -35); ctx.line_to(3.2, -25); ctx.stroke()
    ctx.set_source_rgba(0.05, 0.08, 0.14, 0.28); ctx.set_line_width(2.0)
    ctx.move_to(-7, -36); ctx.line_to(-5, 3); ctx.stroke()
    # Biome-adaptive rim light!
    ctx.set_source_rgba(*rim_col, 0.60 + 0.30 * crown_glow); ctx.set_line_width(2.4)
    ctx.move_to(sh - 0.6, -36); ctx.curve_to(sh + 3.8, -32, hp + 3.0, -14, hp - 0.5, 4); ctx.stroke()
    ctx.restore()

    round_rect(ctx, hp - 1.5, -9, 6.2, 9.2, 3); ctx.set_source_rgb(1, 1, 1); ctx.fill()

    # Subtle inner-arm AO crease before front arm
    ctx.set_source_rgba(0.02, 0.02, 0.06, 0.22); ctx.arc(sil["sh"] - 1.5, -30, 3.8, 0, math.tau); ctx.fill()
    draw_smooth_limb(ctx, sil["sh"], -31, r_hand[0], r_hand[1], 19, 18, r_arm_bend, sil["arm_w"], col)
    draw_gripped_hand(ctx, r_hand[0], r_hand[1], (0.97, 0.81, 0.66), thumb_dir=-1.0)

    if mode == "selfie":
        ctx.save(); ctx.translate(r_hand[0] + 3, r_hand[1] - 5); ctx.rotate(0.2)
        round_rect(ctx, -5.5, -9.5, 11, 19, 3); ctx.set_source_rgb(0.07, 0.10, 0.18); ctx.fill()
        ctx.set_source_rgb(0.73, 0.90, 0.99); ctx.rectangle(-3.8, -7.5, 7.6, 15); ctx.fill()
        fl = max(0.0, 1.0 - abs(beat - 11.0) * 4.5)
        if fl > 0.05:
            fp = cairo.RadialGradient(0, -4, 2, 0, -4, 65 * fl)
            fp.add_color_stop_rgba(0, 1, 1, 1, fl * 0.85); fp.add_color_stop_rgba(1, 1, 1, 1, 0)
            ctx.set_source(fp); ctx.arc(0, -4, 65 * fl, 0, math.tau); ctx.fill()
        ctx.restore()

    if mode == "laser_measure":
        scan_wave = math.sin(beat * math.pi * 2.0)
        alert_red = abs(scan_wave) > 0.68
        round_rect(ctx, -14, -29, 28, 11, 3); ctx.set_source_rgb(0.16, 0.14, 0.26); ctx.fill()
        if alert_red:
            ctx.set_source_rgb(1.0, 0.28, 0.34); ctx.rectangle(-10.5, -26.5, 21, 5.5); ctx.fill()
            ctx.set_source_rgb(1, 1, 1); ctx.arc(0, -23.8, 1.6, 0, math.tau); ctx.fill()
        else:
            ctx.set_source_rgb(0.75, 0.95, 0.82); ctx.rectangle(-10.5, -26.5, 21, 5.5); ctx.fill()
            ctx.set_source_rgb(0.14, 0.62, 0.34); ctx.arc(scan_wave * 6.5, -23.8, 1.8, 0, math.tau); ctx.fill()
        sy_scan = -60 + scan_wave * 14
        box_col = (1.0, 0.34, 0.40) if alert_red else (0.85, 0.71, 0.99)
        ctx.set_source_rgba(*box_col, 0.80); ctx.set_line_width(1.6); ctx.rectangle(-36, -82, 72, 44); ctx.stroke()
        ctx.set_source_rgb(*box_col); ctx.move_to(-36, sy_scan); ctx.line_to(36, sy_scan); ctx.stroke()
        if beat >= 18.5:
            ctx.save(); ctx.translate(40, -52); ctx.rotate(0.11)
            ctx.set_source_rgb(0.99, 0.88, 0.28); ctx.rectangle(-18, -11, 36, 22); ctx.fill()
            ctx.set_source_rgb(0.12, 0.16, 0.23)
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(8.5); ctx.move_to(-14, 3); ctx.show_text(C1.get("sticky_note", "FIX IT"))
            ctx.restore()

    # Neck + under-chin crescent Ambient Occlusion shadow (instant 3D volume!)
    ctx.set_source_rgb(0.88, 0.68, 0.54); ctx.rectangle(-3.8, -42, 7.6, 8); ctx.fill()
    ctx.set_source_rgba(0.42, 0.22, 0.14, 0.34)
    ctx.arc(0, -42.5, 5.2, 0.1 * math.pi, 0.9 * math.pi); ctx.fill()

    draw_3q_head_expression(ctx, style, hair, expr, face_dir, beat, alt_wind=alt_wind, crown_glow=crown_glow, rim_col=rim_col)

    if cid == C3["id"] and expr == "angry":
        draw_anger_vein(ctx, 18, -68, beat)

    if mode == "knocked_out":
        ctx.save(); ctx.rotate(-rot)
        for i in range(3):
            a = beat * 4 + i * math.tau / 3
            ctx.set_source_rgb(0.99, 0.88, 0.28)
            ctx.arc(math.cos(a) * 24 - 26, -24 + math.sin(a) * 8, 3.6, 0, math.tau); ctx.fill()
        ctx.restore()

    ctx.restore()

    if cid == C0["id"] and beat < 10.5:
        draw_stamina_bar(ctx, sx - 46, sy - 42, clamp(1.0 - beat / 8.5, 0.0, 1.0))

    label_y_off = 176 if mode == "win_crown" else (112 if mode == "knocked_out" else 144 * sil["sy"])
    draw_stroked_text(ctx, sx + off_x * CHAR_SCALE, sy + (off_y + hop_y) * CHAR_SCALE - label_y_off, cid, 19, col, 6.0)


def draw_dave_lineless(ctx, rx, ry, beat, walking, facing_dir=-1, head_tilt=0.0, sitting=False, sip_prog=0.0, yawn_prog=0.0):
    stride = math.sin(beat * math.pi * 2.8) if walking else 0.0
    bob = abs(math.cos(beat * math.pi * 2.8)) * 4.5 if walking else math.sin(beat * 2.0) * 0.8
    ctx.save()
    ctx.translate(rx, ry - bob * CHAR_SCALE)
    ctx.scale(CHAR_SCALE, CHAR_SCALE)

    pat = cairo.RadialGradient(0, -24, 6, 0, -24, 60)
    pat.add_color_stop_rgba(0, 0.29, 0.87, 0.50, 0.20); pat.add_color_stop_rgba(1, 0.29, 0.87, 0.50, 0.0)
    ctx.set_source(pat); ctx.arc(0, -24, 60, 0, math.tau); ctx.fill()

    ctx.save(); ctx.translate(-3, 39.5); ctx.scale(22, 4.4)
    ctx.set_source_rgba(0.01, 0.02, 0.05, 0.42); ctx.arc(0, 0, 1, 0, math.tau); ctx.fill(); ctx.restore()

    ctx.save(); ctx.scale(facing_dir, 1.0)
    if sitting:
        # Full detailed folding camp chair (fabric back + seat + crossed metallic legs)
        ctx.set_source_rgb(0.24, 0.30, 0.42); ctx.set_line_width(4.8); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(-16, -24); ctx.line_to(-12, 6); ctx.line_to(14, 6); ctx.stroke()
        ctx.set_source_rgb(0.62, 0.68, 0.78); ctx.set_line_width(2.6)
        ctx.move_to(-13, 6); ctx.line_to(14, 38); ctx.move_to(13, 6); ctx.line_to(-12, 38); ctx.stroke()
        draw_smooth_limb(ctx, 2, 4, 20, 34, 18, 18, 0.7, 8.2, (0.14, 0.19, 0.29))
    else:
        draw_smooth_limb(ctx, 0, 4, -stride * 15, 36 - max(0.0, -stride) * 5, 18, 18, 0.45, 8.4, (0.10, 0.13, 0.22))
        draw_smooth_limb(ctx, -2, -26, -stride * 14, 0, 16, 16, -0.5, 6.8, (0.08, 0.50, 0.24))

    ctx.new_path()
    ctx.move_to(-10.5, -37); ctx.curve_to(-16, -34, -16, -10, -13, 7); ctx.line_to(13, 7); ctx.curve_to(16, -10, 16, -34, 10.5, -37); ctx.close_path()
    hg = cairo.LinearGradient(-15, -36, 15, 8)
    hg.add_color_stop_rgb(0, 0.29, 0.87, 0.50); hg.add_color_stop_rgb(1, 0.14, 0.62, 0.34)
    ctx.set_source(hg); ctx.fill()
    # Hoodie drawstrings on Dave
    ctx.set_source_rgba(1, 1, 1, 0.75); ctx.set_line_width(1.3); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(6.0, -35); ctx.line_to(7.5, -24); ctx.stroke()

    if not sitting:
        draw_smooth_limb(ctx, 0, 4, stride * 15, 36 - max(0.0, stride) * 5, 18, 18, 0.45, 8.4, (0.15, 0.20, 0.30))

    yawn_tilt = -0.18 * math.sin(yawn_prog * math.pi) if 0 < yawn_prog < 1 else 0.0
    ctx.save(); ctx.translate(2, -55); ctx.scale(1.12, 1.12); ctx.rotate(head_tilt + yawn_tilt)
    ctx.save(); ctx.scale(13.0, 15.0)
    ctx.set_source_rgb(0.97, 0.81, 0.66); ctx.arc(0, 0, 1, 0, math.tau); ctx.fill(); ctx.restore()
    ctx.set_source_rgb(0.97, 0.81, 0.66); ctx.move_to(12, -2); ctx.line_to(17, 2); ctx.line_to(12, 4); ctx.fill()
    ctx.set_source_rgb(0.09, 0.15, 0.13); ctx.arc(-2, -3, 14.2, math.pi * 0.72, math.pi * 1.98); ctx.fill()
    ctx.set_source_rgb(0.13, 0.77, 0.37); ctx.arc(-3, -7, 13.2, math.pi * 0.95, math.pi * 1.95); ctx.fill()

    if (0.15 < sip_prog < 0.85) or (0.15 < yawn_prog < 0.85):
        ctx.set_source_rgb(*INK); ctx.set_line_width(1.9); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(7.5, -1.5, 2.5, math.pi * 1.15, math.pi * 1.85); ctx.stroke()
    else:
        ctx.set_source_rgb(*INK); ctx.arc(7.5, -2, 2.2, 0, math.tau); ctx.fill()

    ctx.set_source_rgb(0.27, 0.10, 0.08); ctx.set_line_width(1.6)
    if 0.12 < yawn_prog < 0.88:
        ya = math.sin(yawn_prog * math.pi)
        ctx.save(); ctx.translate(8.5, 5.2); ctx.scale(2.8 * ya + 1.0, 4.2 * ya + 1.0)
        ctx.arc(0, 0, 1, 0, math.tau); ctx.fill(); ctx.restore()
    elif 0.15 < sip_prog < 0.85:
        ctx.arc(8.5, 5.0, 1.8, 0, math.tau); ctx.fill()
    elif abs(head_tilt) > 0.2:
        ctx.arc(7.5, 5.5, 2.2, 0, math.tau); ctx.stroke()
    else:
        ctx.arc(7.5, 4.5, 3.4, 0.1 * math.pi, 0.7 * math.pi); ctx.stroke()
    ctx.restore()

    sip_lift = math.sin(sip_prog * math.pi) if 0 < sip_prog < 1 else 0.0
    hand_x = lerp(22, 16, sip_lift)
    hand_y = lerp(-24, -44, sip_lift)
    draw_smooth_limb(ctx, 4, -26, hand_x, hand_y, 15, 14, -0.5, 6.8, (0.29, 0.87, 0.50))

    ctx.save(); ctx.translate(hand_x - 2, hand_y + 2); ctx.rotate(-0.22 * sip_lift)
    round_rect(ctx, 0, -15, 13, 19, 3.5); ctx.set_source_rgb(0.85, 0.47, 0.02); ctx.fill()
    ctx.set_source_rgb(1.0, 0.95, 0.78); ctx.rectangle(1, -14, 11, 4.5); ctx.fill()
    ctx.set_source_rgb(1, 1, 1); ctx.rectangle(6, -26, 2.2, 11); ctx.fill()
    ctx.restore()

    ctx.restore()
    ctx.restore()
    draw_stroked_text(ctx, rx, ry - 140 - bob * CHAR_SCALE, BYSTANDER_CFG.get("name", "DAVE"), 20, (0.29, 0.87, 0.50), 6.0)

# ============================================================
# 3. 900-FRAME RENDER PIPELINE
# ============================================================
cmd = [
    "ffmpeg", "-y",
    "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
    "-i", AUDIO_WAV,
    "-map", "0:v:0", "-map", "1:a:0",
    "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "192k",
    "-movflags", "+faststart", "-shortest", OUT_MP4
]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

SKY_LOW = ((0.08, 0.09, 0.24), (0.48, 0.19, 0.35), (0.92, 0.54, 0.32))
SKY_MID = ((0.04, 0.05, 0.16), (0.24, 0.12, 0.32), (0.52, 0.24, 0.38))
SKY_TOP = ((0.02, 0.02, 0.08), (0.09, 0.08, 0.24), (0.22, 0.13, 0.30))

triggered = set()
dt = 1.0 / FPS
frame = np.empty((H, W, 4), dtype=np.uint8)
first_frame_copy = None
last_frame_bytes = None
prev_ranks = {}
rank_deltas = {}

HITSTOP_FRAMES = {
    int(round((22.6 * 60.0 / BPM) * FPS)) + 1,
    int(round((33.0 * 60.0 / BPM) * FPS)) + 1,
    int(round((36.2 * 60.0 / BPM) * FPS)) + 1,
}

for f in range(TOTAL_FRAMES):
    t_sec = f / FPS
    beat = (t_sec * BPM) / 60.0

    if f in HITSTOP_FRAMES and last_frame_bytes is not None:
        proc.stdin.write(last_frame_bytes)
        continue

    for p in particles[:]:
        p[0] += p[2] * dt; p[1] += p[3] * dt; p[3] += p[7] * dt; p[4] -= dt
        if p[4] <= 0: particles.remove(p)
    for sw in shockwaves[:]:
        sw[2] += sw[3] * dt; sw[4] -= dt * 1.35
        if sw[4] <= 0: shockwaves.remove(sw)
    for dp in dust_puffs[:]:
        dp[0] += dp[2] * dt; dp[1] += dp[3] * dt; dp[4] += 18.0 * dt; dp[5] -= dt * 1.35
        if dp[5] <= 0: dust_puffs.remove(dp)

    sem_m = 48.0 * ease_out_cubic(beat / 8.5) if beat < 8.5 else 48.0
    if beat < 14.0:
        perf_m = (math.floor(beat / 2.5) + ease_in_out(clamp(((beat % 2.5) / 2.5 - 0.35) / 0.5, 0, 1))) * 4.5
    else:
        perf_m = 25.0
    kons_m = 150.0 * clamp(beat / 38.25, 0.0, 1.0)
    if beat < 22.6: geng_m = 92.0 * ease_in_out(beat / 22.6)
    elif beat < 26.0: geng_m = 90.0
    elif beat < 33.2: geng_m = lerp(90.0, 136.0, ease_out_cubic((beat - 26.0) / 7.2))
    elif beat < 34.4: geng_m = 140.0
    elif beat < 36.2: geng_m = lerp(140.0, 62.0, ease_in_out((beat - 34.4) / 1.8))
    else: geng_m = 62.0

    cur_list = [(C0["id"], sem_m), (C1["id"], perf_m), (C2["id"], kons_m), (C3["id"], geng_m)]
    cur_sorted = sorted(cur_list, key=lambda kv: kv[1], reverse=True)
    for r_idx, (cid_r, _) in enumerate(cur_sorted):
        if cid_r in prev_ranks and prev_ranks[cid_r] != r_idx and beat > 3.0:
            rank_deltas[cid_r] = (1 if r_idx < prev_ranks[cid_r] else -1, beat + 2.6)
        prev_ranks[cid_r] = r_idx

    cam_x = 0.0
    cam_rot = 0.0
    if 33.0 <= beat < 36.8:
        cam_rot = 0.044 * math.sin(clamp((beat - 33.0) / 3.8, 0.0, 1.0) * math.pi)

    if beat < 8.0:
        cam_m = lerp(18.0, 26.0, ease_in_out(beat / 8.0)); zoom = 0.96
    elif beat < 15.0:
        u = ease_out_cubic((beat - 8.0) / 1.4)
        cam_m = lerp(26.0, 48.0, u)
        punch = math.sin(clamp((beat - 8.0) / 7.0, 0, 1) * math.pi)
        cam_x = lerp(0.0, 52.0, punch)
        zoom = lerp(0.96, 1.12, punch)
    elif beat < 20.5:
        u = ease_out_cubic(clamp((beat - 15.0) / 1.2, 0, 1))
        cam_m = lerp(48.0, 31.0, u)
        punch = math.sin(clamp((beat - 15.0) / 5.5, 0, 1) * math.pi)
        cam_x = lerp(0.0, 26.0, punch)
        zoom = lerp(0.96, 1.14, punch)
    elif beat < 38.25:
        u = ease_out_cubic(clamp((beat - 20.5) / 2.2, 0, 1))
        target_m = clamp(max(kons_m, geng_m) - 8.0, 31.0, 138.0)
        cam_m = lerp(31.0, target_m, u)
        zoom = 0.96
        if 22.6 <= beat < 25.8:
            zoom += 0.14 * math.sin(clamp((beat - 22.6) / 3.2, 0, 1) * math.pi)
            cam_x = -26.0 * math.sin(clamp((beat - 22.6) / 3.2, 0, 1) * math.pi)
        if beat >= 36.5:
            zoom = lerp(0.96, 1.10, ease_in_out((beat - 36.5) / 1.75))
    elif beat < 40.5:
        cam_m = lerp(138.0, 146.0, ease_out_cubic((beat - 38.25) / 0.9))
        zoom = lerp(1.10, 1.18, ease_out_back((beat - 38.25) / 0.8))
    else:
        zt = ease_in_out((beat - 40.5) / 2.2)
        cam_m = lerp(146.0, 74.0, zt); zoom = lerp(1.18, 0.50, zt)

    world_y = lambda m: H * 0.56 - (m - cam_m) * METER_PX
    climber_y = lambda m: world_y(m) - FOOT_GROUND_OFFSET

    if beat < 38.0 and (f % 15 == 0):
        spawn_particles(LANES[2], climber_y(kons_m) - 82, (0.95, 0.97, 1.0), 5, 52, 85, 3.2)
        chalk_marks.append((LANES[2] + (12 if (f // 15) % 2 == 0 else -12), kons_m + 1.8))
    if beat < 8.4 and (f % 10 == 0):
        chalk_marks.append((LANES[0] + (10 if (f // 10) % 2 == 0 else -10), sem_m + 1.5))

    if 4.5 <= beat <= 7.4 and (f % 7 == 0):
        particles.append([LANES[0] + 22, climber_y(sem_m) + 45, 78.0 + rng.uniform(-12, 22), 140.0, 0.72, (0.72, 0.56, 0.44), 3.8, 220.0])

    # Foreshadowing falling pebbles during progressive rock cracking!
    if ((21.6 <= beat < 22.6) or (32.0 <= beat < 33.0)) and (f % 5 == 0):
        b_m = 92.0 if beat < 25.0 else 136.0
        particles.append([LANES[3] + rng.uniform(-24, 24), climber_y(b_m) + 12, rng.uniform(-25, 25), 75.0, 0.65, (0.58, 0.50, 0.60), 3.4, 340.0])

    for cue_b, kind in [(22.6, "krak"), (33.0, "krak"), (36.2, "gubrak"), (38.25, "ting"), (38.45, "fw1"), (39.25, "hop_land"), (39.4, "fw2")]:
        if cue_b not in triggered and beat >= cue_b:
            triggered.add(cue_b)
            if kind == "krak":
                spawn_particles(LANES[3], climber_y(geng_m), (0.56, 0.46, 0.58), 26, 280, 520, 6.2)
                spawn_particles(LANES[3], climber_y(geng_m), (0.99, 0.88, 0.52), 12, 185, 350, 4.0)
            elif kind == "gubrak":
                spawn_particles(LANES[3], world_y(62.0), (0.56, 0.46, 0.58), 24, 260, 480, 5.8)
                spawn_dust_puff(LANES[3], world_y(62.0) - 4, count=8, spread=42.0)
            elif kind == "ting":
                shockwaves.append([LANES[2], world_y(150) - 120, 24.0, 520.0, 0.88, hex_rgb("#FFD54A")])
                shockwaves.append([LANES[2], world_y(150) - 120, 12.0, 350.0, 0.78, hex_rgb("#38BDF8")])
                spawn_particles(LANES[2], world_y(150) - 120, (1.0, 0.84, 0.29), 42, 300, 130, 5.5)
                spawn_particles(LANES[2], world_y(150) - 120, (0.22, 0.74, 0.97), 24, 240, 110, 4.5)
            elif kind == "hop_land":
                spawn_dust_puff(LANES[2], world_y(150.0) - 4, count=5, spread=24.0)
            elif kind == "fw1":
                spawn_particles(165, world_y(150) - 245, (1.0, 0.88, 0.42), 28, 175, 95, 4.2)
                spawn_particles(165, world_y(150) - 245, (0.96, 0.52, 0.72), 16, 130, 95, 3.6)
            elif kind == "fw2":
                spawn_particles(535, world_y(150) - 225, (0.38, 0.86, 1.0), 28, 175, 95, 4.2)
                spawn_particles(535, world_y(150) - 225, (1.0, 0.92, 0.52), 16, 130, 95, 3.6)

    shake = 12 if (22.6 <= beat < 23.2) else (14 if 33.0 <= beat < 33.5 else (19 if 36.2 <= beat < 36.8 else 0))
    sx_sh = math.sin(f * 2.7) * shake if shake else 0.0
    sy_sh = math.cos(f * 3.3) * shake if shake else 0.0

    surf = cairo.ImageSurface.create_for_data(frame, cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)

    alt = clamp((cam_m - 18.0) / 124.0, 0.0, 1.0)
    if alt < 0.5:
        u = ease_in_out(alt * 2.0)
        c_top, c_mid, c_bot = lerp_rgb(SKY_LOW[0], SKY_MID[0], u), lerp_rgb(SKY_LOW[1], SKY_MID[1], u), lerp_rgb(SKY_LOW[2], SKY_MID[2], u)
    else:
        u = ease_in_out((alt - 0.5) * 2.0)
        c_top, c_mid, c_bot = lerp_rgb(SKY_MID[0], SKY_TOP[0], u), lerp_rgb(SKY_MID[1], SKY_TOP[1], u), lerp_rgb(SKY_MID[2], SKY_TOP[2], u)

    sky = cairo.LinearGradient(0, 0, 0, H)
    sky.add_color_stop_rgb(0.0, *c_top); sky.add_color_stop_rgb(0.5, *c_mid); sky.add_color_stop_rgb(1.0, *c_bot)
    ctx.set_source(sky); ctx.rectangle(0, 0, W, H); ctx.fill()

    if alt > 0.25:
        aa = ease_in_out(clamp((alt - 0.25) / 0.55, 0.0, 1.0)) * 0.28
        for band in range(2):
            ag = cairo.LinearGradient(0, 60 + band * 90, W, 280 + band * 90)
            ag.add_color_stop_rgba(0, 0.22, 0.74, 0.97, 0.0)
            ag.add_color_stop_rgba(0.35, 0.20, 0.83, 0.60, aa) if band == 0 else ag.add_color_stop_rgba(0.35, 0.65, 0.55, 0.98, aa)
            ag.add_color_stop_rgba(0.7, 0.22, 0.74, 0.97, aa * 0.85); ag.add_color_stop_rgba(1, 0.22, 0.74, 0.97, 0.0)
            ctx.set_source(ag); ctx.move_to(0, 180 + band * 70)
            for x in range(0, W + 60, 60):
                ctx.line_to(x, 130 + band * 75 + math.sin(x * 0.008 + beat * 0.45 + band) * 40)
            ctx.line_to(W, 290 + band * 80); ctx.line_to(0, 290 + band * 80); ctx.close_path(); ctx.fill()

    star_boost = lerp(0.45, 1.0, alt)
    for i in range(56):
        ctx.set_source_rgba(1, 1, 1, (0.24 + 0.52 * abs(math.sin(beat * 0.9 + i))) * star_boost)
        ctx.arc((i * 137) % W, (i * 73 + cam_m * 1.8) % (H * 0.78), 2.1 if i % 5 == 0 else 1.2, 0, math.tau); ctx.fill()

    moon_y = 175 + cam_m * 1.3
    mp = cairo.RadialGradient(620, moon_y, 14, 620, moon_y, 110)
    mp.add_color_stop_rgba(0, 1.0, 0.98, 0.78, 0.92); mp.add_color_stop_rgba(0.38, 0.99, 0.88, 0.28, 0.18); mp.add_color_stop_rgba(1, 0.99, 0.88, 0.28, 0.0)
    ctx.set_source(mp); ctx.arc(620, moon_y, 110, 0, math.tau); ctx.fill()
    ctx.set_source_surface(far_surf, 0, 260 + cam_m * 3.8); ctx.paint()

    ctx.save()
    ctx.translate(W / 2 + sx_sh + cam_x, H * 0.56 + sy_sh)
    ctx.rotate(cam_rot)
    ctx.scale(zoom, zoom)
    ctx.translate(-W / 2, -(H * 0.56))

    top_y, bot_y = world_y(150.0), world_y(0.0)

    # Village house & warm streetlamp at 0m
    ctx.set_source_rgb(0.11, 0.09, 0.19)
    ctx.rectangle(625, bot_y - 120, 130, 122); ctx.fill()
    ctx.move_to(610, bot_y - 120); ctx.line_to(690, bot_y - 178); ctx.line_to(770, bot_y - 120); ctx.fill()
    ctx.set_source_rgb(0.98, 0.75, 0.14); ctx.rectangle(668, bot_y - 88, 28, 30); ctx.fill()
    ctx.set_source_rgb(0.07, 0.09, 0.15); ctx.rectangle(600, bot_y - 195, 6, 197); ctx.rectangle(584, bot_y - 195, 22, 5); ctx.fill()
    cone = cairo.LinearGradient(588, bot_y - 190, 588, bot_y)
    cone.add_color_stop_rgba(0, 1.0, 0.94, 0.54, 0.22); cone.add_color_stop_rgba(1, 1.0, 0.94, 0.54, 0.0)
    ctx.set_source(cone); ctx.move_to(582, bot_y - 190); ctx.line_to(535, bot_y); ctx.line_to(645, bot_y); ctx.line_to(594, bot_y - 190); ctx.close_path(); ctx.fill()

    # WIDE 3-BIOME PROCEDURAL-GRAIN CLIFF
    ctx.save()
    cliff_silhouette_path(ctx, top_y, bot_y)
    ctx.clip()
    ctx.set_source_surface(cliff_surf, 10, top_y - 25); ctx.paint()
    for mist_m in (52.0, 104.0):
        my = world_y(mist_m)
        mg = cairo.LinearGradient(0, my - 55, 0, my + 55)
        mg.add_color_stop_rgba(0, 0.78, 0.72, 0.92, 0.0)
        mg.add_color_stop_rgba(0.5, 0.78, 0.72, 0.92, 0.12)
        mg.add_color_stop_rgba(1, 0.78, 0.72, 0.92, 0.0)
        ctx.set_source(mg); ctx.rectangle(0, my - 55, 620, 110); ctx.fill()
    ctx.restore()
    cliff_silhouette_path(ctx, top_y, bot_y)
    ctx.set_source_rgba(1.0, 0.88, 0.65, 0.25); ctx.set_line_width(2.4); ctx.stroke()
    draw_summit_snow_cap(ctx, top_y)

    # Glowing colored climb trails
    for tr_x, tr_m, tr_hex in [(LANES[0], sem_m, "#FFD54A"), (LANES[1], perf_m, "#C084FC"), (LANES[2], kons_m, "#38BDF8"), (LANES[3], geng_m, "#FF5C6C")]:
        if tr_m > 2.0:
            tr_col = hex_rgb(tr_hex)
            y_cur = climber_y(tr_m)
            tg = cairo.LinearGradient(tr_x, y_cur, tr_x, bot_y)
            tg.add_color_stop_rgba(0.0, *tr_col, 0.30)
            tg.add_color_stop_rgba(0.5, *tr_col, 0.10)
            tg.add_color_stop_rgba(1.0, *tr_col, 0.0)
            ctx.set_source(tg); ctx.set_line_width(14.0); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(tr_x, y_cur + 20); ctx.line_to(tr_x, bot_y - 10); ctx.stroke()

    for cm_x, cm_m in chalk_marks[-80:]:
        cy_m = climber_y(cm_m)
        if -120 < cy_m < H + 120:
            ctx.set_source_rgba(0.96, 0.98, 1.0, 0.34)
            ctx.arc(cm_x, cy_m, 5.2, 0, math.tau); ctx.fill()

    # Rock holds
    for m_idx in range(1, 25):
        m_val = m_idx * 6.0
        ry = world_y(m_val)
        for idx, lx in enumerate(LANES):
            ox = hold_offset_x(idx, m_idx)
            ctx.save(); ctx.translate(lx + ox - 3, ry + 4.5); ctx.scale(15, 5.5)
            ctx.set_source_rgba(0.02, 0.01, 0.05, 0.42); ctx.arc(0, 0, 1, 0, math.tau); ctx.fill(); ctx.restore()
            ctx.save(); ctx.translate(lx + ox, ry); ctx.scale(15, 6)
            ctx.set_source_rgb(0.28, 0.23, 0.32); ctx.arc(0, 0, 1, 0, math.tau); ctx.fill(); ctx.restore()

    # PHYSICAL ROCK LEDGES at 25m (Perfection), 48m (Motivation), and 62m (Ego KO landing)!
    draw_rock_ledge(ctx, LANES[1], world_y(25.0), width=86, biome_rgb=(0.36, 0.23, 0.20))
    draw_rock_ledge(ctx, LANES[0], world_y(48.0), width=92, biome_rgb=(0.35, 0.22, 0.22))
    draw_rock_ledge(ctx, LANES[3], world_y(62.0), width=112, biome_rgb=(0.30, 0.22, 0.32))

    draw_boulder_obstacle(ctx, LANES[3], climber_y(92.0) - 42, beat, crack_start=21.6, break_beat=22.6)
    draw_boulder_obstacle(ctx, LANES[3], climber_y(136.0) + 18, beat, crack_start=32.0, break_beat=33.0)

    if kons_m > 3.0:
        ctx.set_source_rgba(0.73, 0.90, 0.99, 0.55); ctx.set_line_width(2.4)
        pts_m = list(range(0, int(kons_m), 24)) + [kons_m]
        for i_p in range(len(pts_m) - 1):
            m1, m2 = pts_m[i_p], pts_m[i_p + 1]
            y1 = bot_y - 6 if m1 == 0 else climber_y(m1)
            y2 = climber_y(m2)
            sway = math.sin(beat * 2.6 + i_p * 1.1) * (8.0 + alt * 9.0)
            ctx.move_to(LANES[2], y1)
            ctx.curve_to(LANES[2] + sway, lerp(y1, y2, 0.35), LANES[2] + sway * 1.15, lerp(y1, y2, 0.72), LANES[2], y2)
            ctx.stroke()
            if m1 > 0:
                ctx.set_source_rgb(0.82, 0.92, 1.0)
                ctx.arc(LANES[2], y1, 3.6, 0, math.tau); ctx.fill()

    draw_rich_ground_and_soil(ctx, bot_y, beat)

    sum_y = world_y(150.0) - 96
    pulse = 1.0 + math.sin(beat * math.pi) * 0.07
    boost = 1.45 if beat >= 38.25 else 1.0
    aura_x = lerp(310, LANES[2], ease_out_cubic((beat - 38.25) / 0.8)) if beat >= 38.25 else 310
    sg = cairo.RadialGradient(aura_x, sum_y, 8, aura_x, sum_y, 145 * pulse * boost)
    sg.add_color_stop_rgba(0, 1.0, 0.96, 0.65, 0.65); sg.add_color_stop_rgba(0.45, 1.0, 0.78, 0.29, 0.20); sg.add_color_stop_rgba(1, 1.0, 0.71, 0.20, 0.0)
    ctx.set_source(sg); ctx.arc(aura_x, sum_y, 145 * pulse * boost, 0, math.tau); ctx.fill()

    if beat >= 38.25:
        ctx.save(); ctx.translate(aura_x, sum_y); ctx.rotate(beat * 0.18)
        for _ in range(12):
            ctx.rotate(math.tau / 12)
            rg = cairo.LinearGradient(0, 0, 0, -290)
            rg.add_color_stop_rgba(0, 1.0, 0.93, 0.59, 0.22); rg.add_color_stop_rgba(1, 1.0, 0.93, 0.59, 0.0)
            ctx.set_source(rg); ctx.move_to(0, 0); ctx.line_to(-20, -290); ctx.line_to(20, -290); ctx.close_path(); ctx.fill()
        ctx.restore()

    draw_summit_flag(ctx, LANES[2] + 46, top_y - 2, beat, start_beat=38.55)

    for sw in shockwaves:
        ctx.set_source_rgba(*sw[5], clamp(sw[4], 0, 1)); ctx.set_line_width(5 * clamp(sw[4], 0, 1))
        ctx.arc(sw[0], sw[1], sw[2], 0, math.tau); ctx.stroke()
    for ffx, ffy, ffr, ffp, ffs in FIREFLIES:
        ctx.set_source_rgba(1.0, 0.92, 0.63, 0.44)
        ctx.arc(ffx + math.sin(t_sec * ffs + ffp) * 24, bot_y - ffy, ffr, 0, math.tau); ctx.fill()

    # ONE-SHOT DAVE
    dave_y = bot_y - FOOT_GROUND_OFFSET
    dave_bubble_info = None
    if 0.4 <= beat < 3.0:
        rx = lerp(780, 625, ease_in_out((beat - 0.4) / 2.6))
        draw_dave_lineless(ctx, rx, dave_y, beat, walking=True, facing_dir=-1, head_tilt=0.0)
    elif 3.0 <= beat < 5.5:
        tilt_p = ease_in_out(clamp((beat - 3.0) / 0.5, 0.0, 1.0))
        draw_dave_lineless(ctx, 625, dave_y, beat, walking=False, facing_dir=-1, head_tilt=-0.52 * tilt_p)
        dave_bubble_info = (585, dave_y - 202, BYSTANDER_CFG.get("arrive_bubble", "Maybe next Monday..."), (0.29, 0.87, 0.50), (beat - 3.4) / 2.6, 26.0, 1.0)
    elif 5.5 <= beat < 8.4:
        rx = lerp(625, 790, ease_in_out((beat - 5.5) / 2.9))
        draw_dave_lineless(ctx, rx, dave_y, beat, walking=True, facing_dir=1, head_tilt=0.0)
        dave_bubble_info = (min(rx - 20, 598), dave_y - 202, BYSTANDER_CFG.get("arrive_bubble", "Maybe next Monday..."), (0.29, 0.87, 0.50), (beat - 3.4) / 2.6, 20.0, 1.0)
    elif beat >= 39.0:
        draw_dave_camp_table(ctx, 704, bot_y)
        sip_p = clamp((beat - 40.5) / 2.5, 0.0, 1.0) if 40.5 <= beat < 43.0 else 0.0
        yawn_p = clamp((beat - 43.2) / 2.6, 0.0, 1.0) if 43.2 <= beat < 45.8 else 0.0
        draw_dave_lineless(ctx, 646, dave_y, beat, walking=False, facing_dir=-1, head_tilt=-0.18, sitting=True, sip_prog=sip_p, yawn_prog=yawn_p)
        if 43.2 <= beat < 46.5:
            dave_bubble_info = (576, dave_y - 210, BYSTANDER_CFG.get("chill_bubble", "Ahh~ chill vibes"), (0.29, 0.87, 0.50), (beat - 43.2) / 3.3, 45.0, 1.45)

    kons_helping = (33.2 <= beat < 35.4)
    perf_brushing = (6.0 <= beat < 7.8)
    ego_pre_shock = (22.0 <= beat < 22.6) or (32.4 <= beat < 33.0)
    chars = [
        {
            "id": C0["id"], "x": LANES[0], "y": climber_y(sem_m), "m": sem_m, "lane_idx": 0,
            "color": C0["color"], "dark": C0["dark"], "hair": C0.get("hair", "#1e1b2e"),
            "mode": "sprint" if beat < 8.5 else ("collapse" if beat < 10.5 else "selfie"),
            "face_dir": 1 if beat < 8.5 else 0,
            "expr": "fierce" if beat < 8.5 else ("exhausted" if beat < 10.5 else "selfie_grin"),
            "style": C0.get("style", "band"),
        },
        {
            "id": C1["id"], "x": LANES[1], "y": climber_y(perf_m), "m": perf_m, "lane_idx": 1,
            "color": C1["color"], "dark": C1["dark"], "hair": C1.get("hair", "#261c3a"),
            "mode": "brush_dust" if perf_brushing else ("hesitate" if beat < 14.0 else "laser_measure"),
            "face_dir": -1 if perf_brushing else (1 if beat < 14.0 else -1),
            "expr": "angry" if perf_brushing else "focused",
            "style": C1.get("style", "glasses"),
        },
        {
            "id": C2["id"], "x": LANES[2], "y": climber_y(kons_m), "m": kons_m, "lane_idx": 2,
            "color": C2["color"], "dark": C2["dark"], "hair": C2.get("hair", "#162033"),
            "mode": "win_crown" if beat >= 38.25 else ("reach_help" if kons_helping else "steady_climb"),
            "face_dir": 0 if beat >= 38.25 else (1 if kons_helping else -1),
            "expr": "happy_win" if beat >= 38.25 else ("worried" if kons_helping else "focused"),
            "style": C2.get("style", "headlamp"),
        },
        {
            "id": C3["id"], "x": LANES[3], "y": climber_y(geng_m), "m": geng_m, "lane_idx": 3,
            "color": C3["color"], "dark": C3["dark"], "hair": C3.get("hair", "#23121b"),
            "mode": "aggressive_climb" if beat < 22.6 else ("hang_one_hand" if beat < 26.0 else ("aggressive_climb" if beat < 33.2 else ("midair_freeze" if beat < 34.4 else ("tumble_fall" if beat < 36.2 else "knocked_out")))),
            "face_dir": 0 if (ego_pre_shock or (22.6 <= beat < 26.0) or beat >= 33.2) else -1,
            "expr": "knocked_out" if beat >= 36.2 else ("shock_shrink" if ego_pre_shock else ("shocked" if ((22.6 <= beat < 26.0) or (33.2 <= beat < 36.2)) else ("angry" if ((12 < beat < 16) or (30.5 < beat < 32.4)) else "fierce"))),
            "style": C3.get("style", "spiky"),
        },
    ]
    for ch in chars:
        draw_lineless_climber(ctx, ch, beat, alt_wind=alt)

    # Cartoon Impact Dust Puffs!
    for dp in dust_puffs:
        al = clamp(dp[5] / 0.75, 0.0, 1.0)
        ctx.set_source_rgba(0.92, 0.90, 0.95, 0.55 * al)
        ctx.arc(dp[0], dp[1], dp[4], 0, math.tau); ctx.fill()

    # Summit Crown + 4-point star glint!
    kons_hop = -math.sin(clamp((beat - 38.25) / 1.0, 0.0, 1.0) * math.pi) * 22.0 * CHAR_SCALE if 38.25 <= beat < 39.25 else 0.0
    if beat >= 38.25:
        land_u = ease_out_back(clamp((beat - 38.25) / 0.85, 0.0, 1.0))
        crown_x = lerp(310, LANES[2], clamp(land_u, 0.0, 1.0))
        crown_y = lerp(sum_y - 30, climber_y(150.0) - 134 + kons_hop, land_u)
        crown_sc = lerp(1.2, 0.78, clamp(land_u, 0.0, 1.0))
    else:
        crown_x, crown_y, crown_sc = 310, sum_y, pulse * 1.15
    ctx.save(); ctx.translate(crown_x, crown_y); ctx.scale(crown_sc, crown_sc)
    ctx.set_source_rgb(1.0, 0.94, 0.52)
    ctx.move_to(-24, 14); ctx.line_to(-30, -12); ctx.line_to(-9, -2); ctx.line_to(0, -24)
    ctx.line_to(9, -2); ctx.line_to(30, -12); ctx.line_to(24, 14); ctx.close_path(); ctx.fill()
    ctx.set_source_rgb(1.0, 0.80, 0.18); ctx.rectangle(-24, 10, 48, 5); ctx.fill()
    ctx.restore()
    if beat >= 39.0:
        gl_pulse = max(0.0, math.sin((beat - 39.0) * math.pi * 1.5))
        draw_star_glint(ctx, crown_x + 19, crown_y - 10, 18.0 * gl_pulse, gl_pulse)

    # Micro Pop-up Indicators
    if 8.5 <= beat < 10.5:
        draw_micro_battery(ctx, chars[0]["x"], chars[0]["y"] - 175, beat)
    if (21.5 <= beat < 22.6) or (31.9 <= beat < 33.0):
        draw_micro_alert(ctx, chars[3]["x"] + 34, chars[3]["y"] - 145, beat)
    draw_milestone_pop(ctx, chars[2]["x"], chars[2]["y"], "* 50m!", (beat - 12.75) / 1.8)
    draw_milestone_pop(ctx, chars[2]["x"], chars[2]["y"], "* 100m!", (beat - 25.5) / 1.8)

    for p in particles:
        ctx.set_source_rgba(*p[5], clamp(p[4], 0, 1))
        ctx.arc(p[0], p[1], p[6], 0, math.tau); ctx.fill()

    # TOPMOST SPEECH BUBBLE & COMIC SFX LAYER (Global English!)
    if dave_bubble_info is not None:
        draw_bubble(ctx, *dave_bubble_info)

    for ci, ch_cfg in enumerate(CHARS_CFG):
        ox_b = 48 if ci == 0 else (20 if ci == 1 else (-16 if ci == 3 else 0))
        for b_item in ch_cfg.get("bubbles", []):
            draw_bubble(ctx, chars[ci]["x"] + ox_b, chars[ci]["y"] - 174, b_item["text"], hex_rgb(ch_cfg["color"]), (beat - b_item["beat"]) / b_item["dur"])

    draw_comic_sfx(ctx, LANES[3] + 10, climber_y(92.0) + 25, STORY.get("crack_sfx", "CRACK!"), hex_rgb("#fb923c"), (beat - 22.6) / 1.3)
    draw_comic_sfx(ctx, LANES[3] + 10, climber_y(136.0) + 46, STORY.get("crack_sfx", "CRACK!"), hex_rgb("#ff5c6c"), (beat - 33.0) / 1.2)
    draw_comic_sfx(ctx, LANES[3], climber_y(62.0) + 24, STORY.get("crash_sfx", "CRASH!"), hex_rgb("#ff5c6c"), (beat - 36.2) / 1.6)
    draw_comic_sfx(ctx, LANES[2], climber_y(150.0) - 226, STORY.get("climax_sfx", "SUMMIT!"), hex_rgb("#FFD54A"), (beat - 38.25) / 2.6)
    ctx.restore()

    weather_alpha = ease_in_out(clamp((cam_m - 92.0) / 32.0, 0.0, 1.0))
    if weather_alpha > 0.02:
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for wx0, wy0, wlen, wspd in WIND_STREAKS:
            wx = (wx0 - t_sec * wspd) % (W + 220) - 110
            wy = (wy0 + t_sec * 35) % H
            wg = cairo.LinearGradient(wx, wy, wx + wlen, wy - 14)
            wg.add_color_stop_rgba(0, 0.80, 0.94, 1.0, 0.0)
            wg.add_color_stop_rgba(0.5, 0.80, 0.94, 1.0, 0.22 * weather_alpha)
            wg.add_color_stop_rgba(1, 0.80, 0.94, 1.0, 0.0)
            ctx.set_source(wg); ctx.set_line_width(2.0)
            ctx.move_to(wx, wy); ctx.line_to(wx + wlen, wy - 14); ctx.stroke()
        for cx0, cy0, cr, cspd in SNOW_CRYSTALS:
            cx = (cx0 - t_sec * 75 * cspd) % W
            cy = (cy0 + t_sec * 55 * cspd) % H
            ctx.set_source_rgba(0.88, 0.96, 1.0, 0.50 * weather_alpha)
            ctx.arc(cx, cy, cr, 0, math.tau); ctx.fill()

    for m in range(0, 155, 25):
        sy_r = H * 0.56 - (m - cam_m) * METER_PX * zoom
        if 130 < sy_r < H - 190:
            major = (m % 50 == 0)
            ctx.set_source_rgba(1, 1, 1, 0.80 if major else 0.32)
            ctx.rectangle(10, sy_r, 18 if major else 9, 2.5 if major else 1.8); ctx.fill()
            if major:
                draw_stroked_text(ctx, 34, sy_r + 5, f"{m}m", 14, (1, 1, 1), 3.0, align="left")

    if 2.4 <= beat < 40.6:
        lb_a = clamp((beat - 2.4) / 0.5, 0.0, 1.0) * clamp((40.6 - beat) / 0.6, 0.0, 1.0)
        draw_live_leaderboard(ctx, chars, lb_a, rank_deltas, beat)

    for bx, by, br, brgb, balpha, bdrift in BOKEH:
        sy_b = ((by + cam_m * METER_PX * 1.45) % (H + 200)) - 100
        sx_b = bx + math.sin(beat * bdrift + by) * 16
        bp = cairo.RadialGradient(sx_b, sy_b, br * 0.15, sx_b, sy_b, br)
        bp.add_color_stop_rgba(0, *brgb, balpha); bp.add_color_stop_rgba(0.7, *brgb, balpha * 0.5); bp.add_color_stop_rgba(1, *brgb, 0.0)
        ctx.set_source(bp); ctx.arc(sx_b, sy_b, br, 0, math.tau); ctx.fill()

    # 2-SECOND OPENING TITLE HOOK (English!)
    if beat < 2.6:
        hook_in = ease_out_back(clamp(beat / 0.45, 0.0, 1.0))
        hook_out = 1.0 - clamp((beat - 2.0) / 0.6, 0.0, 1.0)
        if hook_out > 0.02:
            ctx.save(); ctx.translate(W / 2, 165); ctx.scale(hook_in, hook_in)
            round_rect(ctx, -228, -50, 456, 86, 20)
            ctx.set_source_rgba(0.04, 0.06, 0.12, 0.72 * hook_out); ctx.fill()
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(30)
            txt1 = STORY.get("hook_line1", "WHO REACHES")
            e1 = ctx.text_extents(txt1)
            ctx.move_to(-e1.width / 2 - e1.x_bearing, -10); ctx.text_path(txt1)
            ctx.set_source_rgba(*INK, hook_out); ctx.set_line_width(6.5); ctx.stroke_preserve()
            ctx.set_source_rgba(1, 1, 1, hook_out); ctx.fill()
            ctx.set_font_size(34)
            txt2 = STORY.get("hook_line2", "THE SUMMIT?")
            e2 = ctx.text_extents(txt2)
            ctx.move_to(-e2.width / 2 - e2.x_bearing, 26); ctx.text_path(txt2)
            ctx.set_source_rgba(*INK, hook_out); ctx.set_line_width(7.0); ctx.stroke_preserve()
            ctx.set_source_rgba(1.0, 0.84, 0.29, hook_out); ctx.fill()
            ctx.restore()

    if (22.6 <= beat < 22.72) or (33.0 <= beat < 33.12) or (36.2 <= beat < 36.32):
        ctx.set_source_rgba(1.0, 0.96, 0.88, 0.28); ctx.rectangle(0, 0, W, H); ctx.fill()

    if 37.5 <= beat < 38.25:
        ctx.set_source_rgba(0.02, 0.03, 0.06, 0.34); ctx.rectangle(0, 0, W, H); ctx.fill()
    if 38.25 <= beat < 39.0:
        fl_a = max(0.0, 1.0 - (beat - 38.25) / 0.75) * 0.34
        ctx.set_source_rgba(1.0, 0.96, 0.75, fl_a); ctx.rectangle(0, 0, W, H); ctx.fill()

    # FINAL CTA (English!)
    if beat >= 40.8:
        p = ease_out_back((beat - 40.8) / 0.8)
        fade_cta = 1.0 - clamp((beat - 46.6) / 1.0, 0.0, 1.0)
        if fade_cta > 0.02:
            ctx.save(); ctx.translate(W / 2, 235); ctx.scale(p, p)
            draw_stroked_text(ctx, 0, 0, STORY.get("cta_line1", "WHICH ONE"), 64, (1.0, 1.0, 1.0), 10.0)
            draw_stroked_text(ctx, 0, 72, STORY.get("cta_line2", "ARE YOU?"), 68, hex_rgb("#FFD54A"), 10.0)
            ctx.restore()
            round_rect(ctx, W / 2 - 175, 344, 350, 48, 24)
            ctx.set_source_rgba(0.04, 0.06, 0.11, 0.92 * fade_cta); ctx.fill_preserve()
            ctx.set_source_rgba(*hex_rgb("#FFD54A"), fade_cta); ctx.set_line_width(2.4); ctx.stroke()
            draw_stroked_text(ctx, W / 2, 375, STORY.get("cta_sub", "Comment your pick below"), 20, (1.0, 1.0, 1.0), 3.0)

    # Subtle bottom-center channel watermark (@pyxislearn)
    ctx.save()
    ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(17)
    wm_txt = WATERMARK
    wext = ctx.text_extents(wm_txt)
    wx = W / 2 - wext.width / 2 - wext.x_bearing
    wy = H - 46
    ctx.set_source_rgba(0.0, 0.0, 0.0, 0.45)
    ctx.move_to(wx + 1.5, wy + 1.5); ctx.show_text(wm_txt)
    ctx.set_source_rgba(1.0, 1.0, 1.0, 0.52)
    ctx.move_to(wx, wy); ctx.show_text(wm_txt)
    ctx.restore()

    surf.flush()

    out_rgb = np.clip(frame[:, :, :3].astype(np.float32) * vig_mask, 0, 255).astype(np.uint8)
    frame[:, :, :3] = out_rgb

    if f == 0:
        first_frame_copy = frame.copy()

    raw_bytes = frame.tobytes()  # Zero-morph clean ending (no cv2.addWeighted ghosting!)
    last_frame_bytes = raw_bytes
    proc.stdin.write(raw_bytes)

proc.stdin.close()
proc.wait()
if proc.returncode != 0:
    sys.exit(f"FFmpeg failed with code {proc.returncode}")
print("GLOBAL ENGLISH MASTER V11 MP4 COMPLETE ->", OUT_MP4)
