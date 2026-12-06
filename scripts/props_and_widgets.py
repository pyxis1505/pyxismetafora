#!/usr/bin/env python3
# PyxisMetafora v16.7.0
"""
PyxisMetafora v7.0 — Modular Props, Curated Cinema Palettes, Physics & Visual Metaphor Widgets
Includes:
- COLOR_PALETTES & SERIES_CODING (harmonized Kurzgesagt mood palettes & @pyxislearn series colors)
- ARCH_SCALE (architectural scale ratios relative to character height)
- ZDepthQueue (automatic Z-order renderer to eliminate overlap/clipping bugs)
- drop_bounce_y (damped gravity bounce physics for dropped objects)
- phase_wind_sway & beat_pulse (organic phase-offset wind & 96 BPM visual beat sync)
- draw_floor_reflection, draw_env_cast_shadow, draw_foreground_framing, draw_focus_dimming
- Modular Kurzgesagt Props: coffee cup, glass jar, smartphone, hourglass, book
- Visual Metaphor Widgets: sliding curtain, cracking glass overlay, floating thought cloud
"""
import math
import cairo
import kurzgesagt_lighting as kl
import cinema_vfx_engine as vfx

ARCH_SCALE = {
    "char_height": 1.00,
    "door_height": 1.28,
    "bench_seat": 0.25,
    "desk_height": 0.42,
}

SERIES_CODING = {
    "psychology": {"primary": "#FF4D6D", "secondary": "#FFD166"},
    "habits": {"primary": "#2CE6B8", "secondary": "#FFD166"},
    "relationships": {"primary": "#FB7185", "secondary": "#2CE6B8"},
}

COLOR_PALETTES = {
    "storm_to_sunrise": {
        "sky_dark": "#090E20", "sky_mid": "#211A3F", "sky_warm": "#FDE68A",
        "accent": "#FF4D6D", "relief": "#2CE6B8", "gold": "#FFD166", "shadow": "#0B0F1A",
    },
    "cozy_study": {
        "sky_dark": "#1E1B3A", "sky_mid": "#312E59", "sky_warm": "#FEF3C7",
        "accent": "#F59E0B", "relief": "#22B89B", "gold": "#FFD166", "shadow": "#16122B",
    },
    "neon_midnight_mind": {
        "sky_dark": "#070B19", "sky_mid": "#1B1538", "sky_warm": "#A855F7",
        "accent": "#FF4D6D", "relief": "#38BDF8", "gold": "#FFD166", "shadow": "#050712",
    },
    "emerald_growth_lab": {
        "sky_dark": "#06201E", "sky_mid": "#0D4A42", "sky_warm": "#D1FAE5",
        "accent": "#10B981", "relief": "#FFD166", "gold": "#FBBF24", "shadow": "#041614",
    },
    "daylight_boulevard": {
        "sky_dark": "#0284C7", "sky_mid": "#7DD3FC", "sky_warm": "#FEF9C3",
        "accent": "#FF4D6D", "relief": "#2CE6B8", "gold": "#FFD166", "shadow": "#1E293B",
    },
}


class ZDepthQueue:
    """Automatic Z-Depth sorting queue: lower z renders in back, higher z renders in front."""
    def __init__(self):
        self.items = []

    def add(self, z, draw_fn):
        self.items.append((float(z), len(self.items), draw_fn))

    def render_all(self, ctx):
        for _, _, fn in sorted(self.items, key=lambda x: (x[0], x[1])):
            fn(ctx)
        self.items.clear()


def drop_bounce_y(dt, floor_offset, g=1800.0, restitution=0.34):
    """
    Physically damped drop + 2 bounces for falling props (suitcases, cups, books).
    Returns vertical displacement in [0, floor_offset] starting at 0 and landing cleanly at floor_offset.
    """
    if dt <= 0.0 or floor_offset <= 0.0:
        return 0.0
    t_hit1 = math.sqrt(2.0 * floor_offset / g)
    if dt < t_hit1:
        return 0.5 * g * dt * dt
    v1 = g * t_hit1 * restitution
    t_b1 = 2.0 * v1 / g
    dt1 = dt - t_hit1
    if dt1 < t_b1:
        return floor_offset - (v1 * dt1 - 0.5 * g * dt1 * dt1)
    v2 = v1 * restitution
    t_b2 = 2.0 * v2 / g
    dt2 = dt1 - t_b1
    if dt2 < t_b2:
        return floor_offset - (v2 * dt2 - 0.5 * g * dt2 * dt2)
    return floor_offset


def phase_wind_sway(t, x_pos, amp=1.0, freq=1.8):
    """Organic phase-offset wind wave so trees, lamps, and cables sway naturally out of sync."""
    return math.sin(t * freq + x_pos * 0.012) * amp + math.sin(t * freq * 0.63 + x_pos * 0.007) * (amp * 0.45)


def beat_pulse(beat, strength=0.06):
    """Subtle rhythmic visual pulse synced to 96 BPM music grid."""
    f = beat % 1.0
    return 1.0 + strength * math.exp(-f * 7.5)


def draw_floor_reflection(ctx, cx, ground_y, width, height, color_rgb, alpha=0.14):
    """Soft inverted reflection on wet platforms, glossy floors, or water surfaces."""
    if alpha <= 0.01:
        return
    ctx.save()
    g = cairo.LinearGradient(cx, ground_y + 2, cx, ground_y + height)
    g.add_color_stop_rgba(0.0, *color_rgb, alpha)
    g.add_color_stop_rgba(1.0, *color_rgb, 0.0)
    ctx.set_source(g)
    kl.round_rect(ctx, cx - width * 0.5, ground_y + 2, width, height, width * 0.35)
    ctx.fill()
    ctx.restore()


def draw_env_cast_shadow(ctx, x, ground_y, width, light_dir_x=0.85, alpha=0.22):
    """Uniform directional ground cast shadow for benches, pillars, lamps & trees matching character light_dir_x."""
    ctx.save()
    dx = -light_dir_x * width * 0.32
    ctx.translate(x + dx, ground_y + 2.0)
    ctx.scale(1.0, 0.16)
    ctx.arc(0, 0, width * (0.62 + abs(light_dir_x) * 0.20), 0, math.tau)
    ctx.set_source_rgba(0.03, 0.02, 0.08, alpha)
    ctx.fill()
    ctx.restore()


def draw_foreground_framing(ctx, W, H, style="station_pillar", alpha=0.50):
    """Subtle out-of-focus foreground framing silhouettes at screen edges for cinema depth."""
    ctx.save()
    if style == "station_pillar":
        ctx.set_source_rgba(0.03, 0.04, 0.09, alpha)
        ctx.rectangle(0, 0, 18, H)
        ctx.rectangle(W - 16, 0, 16, H)
        ctx.fill()
    elif style == "foliage":
        ctx.set_source_rgba(0.05, 0.14, 0.12, alpha)
        for cx, cy, r in [(14, 180, 44), (36, 140, 34), (W - 18, 220, 48), (W - 42, 175, 32)]:
            ctx.arc(cx, cy, r, 0, math.tau); ctx.fill()
    ctx.restore()


def draw_focus_dimming(ctx, W, H, strength=0.16):
    """Soft 12-18% background dimming behind Moral/CTA cards or emotional peaks."""
    if strength <= 0.01:
        return
    ctx.set_source_rgba(0.02, 0.03, 0.07, kl.clamp(strength, 0.0, 0.45))
    ctx.rectangle(0, 0, W, H); ctx.fill()


# --- MODULAR KURZGESAGT PROPS ---

def draw_prop_glass_jar(ctx, cx, cy, w=130, h=190, fill_prog=0.5, fill_rgb=(1.0, 0.82, 0.32), glow=0.6):
    """Sculpted transparent glass jar with glowing fill level, halftone shading & specular reflections."""
    ctx.save(); ctx.translate(cx, cy)
    # Jar fill
    if fill_prog > 0.01:
        fh = (h - 24) * kl.clamp(fill_prog, 0.0, 1.0)
        ctx.save()
        kl.round_rect(ctx, -w * 0.46, -h * 0.45, w * 0.92, h * 0.92, 22); ctx.clip()
        if glow > 0.05:
            g = cairo.RadialGradient(0, h * 0.45 - fh * 0.5, 8, 0, h * 0.45 - fh * 0.5, w * 0.85)
            g.add_color_stop_rgba(0.0, *fill_rgb, 0.45 * glow); g.add_color_stop_rgba(1.0, *fill_rgb, 0.0)
            ctx.arc(0, h * 0.45 - fh * 0.5, w * 0.85, 0, math.tau); ctx.set_source(g); ctx.fill()
        ctx.set_source_rgba(*fill_rgb, 0.88)
        ctx.rectangle(-w * 0.5, h * 0.47 - fh, w, fh + 6); ctx.fill()
        vfx.draw_halftone_dots(ctx, -w * 0.5, h * 0.47 - fh, w, fh, (0.15, 0.08, 0.02), alpha=0.18, spacing=10, max_r=2.4, grad_dir="bottom")
        ctx.restore()
    # Glass body & metallic lid
    kl.round_rect(ctx, -w * 0.48, -h * 0.46, w * 0.96, h * 0.94, 24)
    ctx.set_source_rgba(0.85, 0.95, 1.0, 0.14); ctx.fill()
    kl.round_rect(ctx, -w * 0.48, -h * 0.46, w * 0.96, h * 0.94, 24)
    ctx.set_source_rgba(0.88, 0.96, 1.0, 0.65); ctx.set_line_width(3.0); ctx.stroke()
    kl.round_rect(ctx, -w * 0.36, -h * 0.56, w * 0.72, h * 0.12, 8)
    ctx.set_source_rgb(0.28, 0.32, 0.44); ctx.fill()
    # Glass specular highlight
    ctx.set_source_rgba(1.0, 1.0, 1.0, 0.34); ctx.set_line_width(5.0); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(-w * 0.34, -h * 0.30); ctx.line_to(-w * 0.34, h * 0.25); ctx.stroke()
    ctx.restore()


def draw_prop_smartphone(ctx, cx, cy, scale=1.0, notif_count=0):
    """Sleek handheld smartphone with glowing screen & optional red notification badge."""
    ctx.save(); ctx.translate(cx, cy); ctx.scale(scale, scale)
    kl.round_rect(ctx, -16, -28, 32, 56, 6); ctx.set_source_rgb(0.10, 0.13, 0.22); ctx.fill()
    kl.round_rect(ctx, -13, -23, 26, 44, 3); ctx.set_source_rgb(0.22, 0.78, 0.96); ctx.fill()
    if notif_count > 0:
        ctx.arc(12, -24, 8, 0, math.tau); ctx.set_source_rgb(*kl.hex_rgb("#FF4D6D")); ctx.fill()
        kl.draw_stroked_text(ctx, 12, -20.5, str(notif_count), 9.5, (1, 1, 1), stroke_w=0, family="Quicksand")
    ctx.restore()


# --- VISUAL METAPHOR WIDGETS ---

def draw_cracking_glass_overlay(ctx, cx, cy, radius, prog=1.0, color_rgb=(1.0, 1.0, 1.0)):
    """Procedural shattering glass crack web for expectation-vs-reality breaks."""
    if prog <= 0.02:
        return
    ctx.save(); ctx.translate(cx, cy)
    ctx.set_source_rgba(*color_rgb, 0.75 * kl.clamp(prog, 0.0, 1.0))
    ctx.set_line_width(2.0); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(7):
        ang = i * (math.tau / 7.0) + 0.2
        r_len = radius * kl.clamp(prog, 0.0, 1.0)
        x1, y1 = math.cos(ang) * r_len * 0.45, math.sin(ang) * r_len * 0.45
        x2, y2 = math.cos(ang + 0.12) * r_len, math.sin(ang + 0.12) * r_len
        ctx.move_to(0, 0); ctx.line_to(x1, y1); ctx.line_to(x2, y2); ctx.stroke()
    ctx.restore()


def draw_thought_cloud(ctx, cx, cy, text, alpha=1.0, accent_rgb=(1.0, 0.82, 0.40)):
    """Soft floating thought cloud for internal monologue contrast."""
    if alpha <= 0.02:
        return
    ctx.save(); ctx.translate(cx, cy)
    ctx.set_source_rgba(0.98, 0.99, 1.0, 0.94 * alpha)
    for ox, oy, r in [(-46, 0, 22), (-18, -12, 26), (18, -10, 25), (46, 2, 21), (0, 8, 24)]:
        ctx.arc(ox, oy, r, 0, math.tau); ctx.fill()
    ctx.arc(-18, 34, 6.5, 0, math.tau); ctx.arc(-28, 46, 4.0, 0, math.tau); ctx.fill()
    kl.draw_stroked_text(ctx, 0, 4, text, 15.5, kl.hex_rgb("#111827"), stroke_w=0, family="Quicksand")
    ctx.restore()


def draw_prop_laptop(ctx, lctx, x, y, facing=1, scale=1.0):
    """
    v9.1 Facing-Aware Laptop Prop (NEVER backwards!):
    `facing` is the direction the seated user is looking (+1 = sitting on left looking right; -1 = sitting on right looking left).
    The hinge is ALWAYS on the far side away from the user, and the glowing screen ALWAYS opens toward the user!
    """
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(facing * scale, scale)
    # Aluminum base resting flat on table (user sits toward -x, hinge is at +14)
    kl.round_rect(ctx, -14, -3.0, 28, 3.0, 1.2)
    ctx.set_source_rgb(0.66, 0.74, 0.84); ctx.fill()
    # Angled screen lid opening cleanly toward the user (-x)!
    ctx.move_to(11, -2.5); ctx.line_to(15, -2.5); ctx.line_to(21, -21); ctx.line_to(17, -21); ctx.close_path()
    ctx.set_source_rgb(0.56, 0.66, 0.78); ctx.fill()
    # Inner bright screen face pointing directly toward user (-x)
    ctx.set_source_rgba(0.55, 0.88, 1.0, 0.92); ctx.set_line_width(2.0)
    ctx.move_to(11.5, -3.5); ctx.line_to(16.8, -20.0); ctx.stroke()
    ctx.restore()
    if lctx is not None:
        # Soft additive screen glow projected toward the user's face (-facing direction)
        gx = x + facing * 4.0 * scale
        gy = y - 13.0 * scale
        lg = cairo.RadialGradient(gx, gy, 2, gx, gy, 44 * scale)
        lg.add_color_stop_rgba(0.0, 0.35, 0.78, 1.0, 0.28)
        lg.add_color_stop_rgba(1.0, 0.35, 0.78, 1.0, 0.0)
        lctx.arc(gx, gy, 44 * scale, 0, math.tau); lctx.set_source(lg); lctx.fill()


def draw_prop_cafe_mug(ctx, x, y, body_hex="#F8FAFC", handle_dir=-1, scale=1.0, with_saucer=False):
    """v9.1 Detailed Ceramic Café Mug with side handle and warm coffee rim."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    col = kl.hex_rgb(body_hex)
    # Curved ceramic handle
    ctx.set_source_rgb(*kl.lerp_rgb(col, (0, 0, 0), 0.16))
    ctx.set_line_width(2.6)
    if handle_dir < 0:
        ctx.arc(-8, -9, 4.5, math.pi * 0.5, math.pi * 1.5); ctx.stroke()
    else:
        ctx.arc(8, -9, 4.5, -math.pi * 0.5, math.pi * 0.5); ctx.stroke()
    # Mug body
    kl.round_rect(ctx, -8, -18, 16, 18, 3.2)
    ctx.set_source_rgb(*col); ctx.fill()
    # Subtle coffee rim line
    ctx.set_source_rgba(0.32, 0.18, 0.10, 0.55)
    kl.round_rect(ctx, -6.5, -17.2, 13, 2.2, 1.0); ctx.fill()
    if with_saucer:
        kl.round_rect(ctx, -13, -2.5, 26, 3.0, 1.5); ctx.set_source_rgb(0.92, 0.93, 0.96); ctx.fill()
        ctx.set_source_rgba(0.68, 0.72, 0.80, 0.85); ctx.set_line_width(1.6)
        ctx.move_to(8, -2.0); ctx.line_to(14, -4.5); ctx.stroke()
    ctx.restore()
