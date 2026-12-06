#!/usr/bin/env python3
# PyxisMetafora v16.7.0
"""
arena_ocean_actors.py — PyxisMetafora v16.7.0 Deep-Sea 3/4 Studio-Rig Divers & Pier Bystander
Uses anatomically locked `glasses="dive_mask"` and ankle-attached `footwear="flippers"` built
directly into `studio_interior_rig.py` (ZERO detached/floating accessories!).
"""
import math
import sys
from pathlib import Path
import cairo

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import studio_interior_rig as rig
from arena_ocean_world import (
    BRAND_FONT, SURFACE_Y, clamp, lerp, lerp_rgb, hex_rgb, round_rect, draw_editorial_pill_label,
)

DIVER_PRESETS = {
    "hype": {
        "shirt": "#F59E0B", "dark": "#B45309", "cuff": "#92400E",
        "hair": "#271815", "hair_style": "spiky_neat",
        "pants": "#0F172A", "shoe": "#F59E0B",
        "skin": "#F4C9A8", "skin_shade": "#D6A17E",
        "outfit": "turtleneck", "glasses": "dive_mask", "freckles": True,
    },
    "over": {
        "shirt": "#14B8A6", "dark": "#0F766E", "cuff": "#115E59",
        "hair": "#1F1C30", "hair_style": "side_part",
        "pants": "#0F172A", "shoe": "#14B8A6",
        "skin": "#FFE0C4", "skin_shade": "#DFB492",
        "outfit": "turtleneck", "glasses": "dive_mask", "freckles": False,
    },
    "cons": {
        "shirt": "#3B82F6", "dark": "#1D4ED8", "cuff": "#1E40AF",
        "hair": "#3B231E", "hair_style": "ponytail",
        "pants": "#0F172A", "shoe": "#3B82F6",
        "skin": "#F0C39E", "skin_shade": "#D09B74",
        "outfit": "turtleneck", "glasses": "dive_mask", "freckles": False,
    },
    "grind": {
        "shirt": "#EF4444", "dark": "#B91C1C", "cuff": "#991B1B",
        "hair": "#1C1917", "hair_style": "buzz_clean",
        "pants": "#0F172A", "shoe": "#EF4444",
        "skin": "#D99B72", "skin_shade": "#B87A54",
        "outfit": "turtleneck", "glasses": "dive_mask", "freckles": False,
    },
    "noah": {
        "shirt": "#22C55E", "dark": "#15803D", "cuff": "#166534",
        "hair": "#1E1B2E", "hair_style": "curly",
        "pants": "#334155", "shoe": "#4ADE80",
        "skin": "#E8B994", "skin_shade": "#C8936C",
        "outfit": "hoodie", "glasses": "none", "freckles": False,
    },
}


def _draw_phone_prop(ctx, px, py, rot, sc, facing):
    """Crisp glowing smartphone held directly in HYPE's hand while lounging on the donut floatie."""
    ctx.save()
    ctx.translate(px, py)
    ctx.rotate(rot - 0.15)
    # Soft blue screen glow
    g = cairo.RadialGradient(0, 0, 2, 0, 0, 22)
    g.add_color_stop_rgba(0.0, 0.72, 0.94, 1.0, 0.45)
    g.add_color_stop_rgba(1.0, 0.45, 0.85, 1.0, 0.0)
    ctx.set_source(g)
    ctx.arc(0, 0, 22, 0, math.tau)
    ctx.fill()
    # Phone chassis + lit screen
    round_rect(ctx, -6, -11, 13, 21, 3.0)
    ctx.set_source_rgb(0.10, 0.14, 0.22)
    ctx.fill()
    round_rect(ctx, -4.5, -9, 10, 17, 2.0)
    ctx.set_source_rgb(0.88, 0.96, 1.0)
    ctx.fill()
    ctx.restore()


def draw_pyxis_diver(ctx, x, y, key, accent_rgb, name, depth_m, o2_frac, t, beat,
                     state="swim", kick_freq=6.5, holding_pearl=False, zap_flash=0.0,
                     label_scale=1.0, dive_pitch_override=None):
    """Authentic PyxisMetafora 3/4 character with rig-attached dive_mask, flippers & hand-held props."""
    preset = dict(DIVER_PRESETS[key])
    bob = math.sin(t * 2.8 + x * 0.01) * 3.5

    depth_u = clamp(depth_m / 95.0, 0.0, 1.0)
    amb_tint = lerp_rgb((0.12, 0.56, 0.68), (0.04, 0.09, 0.26), depth_u)
    amb_mix = lerp(0.10, 0.26, depth_u)
    rim_col = lerp_rgb((1.0, 0.90, 0.65), accent_rgb, clamp(depth_u * 1.1, 0.25, 0.92))

    # 1. Volumetric dive-torch cone pointing down-forward
    if state in ("swim", "steady", "sprint", "catch"):
        darkness = clamp((depth_m - 10.0) / 52.0, 0.14, 0.92)
        ctx.save()
        ctx.translate(x + 14, y - 16 + bob)
        ctx.rotate(-0.18 if state in ("swim", "steady", "sprint") else 0.0)
        g_beam = cairo.LinearGradient(0, 0, 0, 165)
        g_beam.add_color_stop_rgba(0.0, 0.78, 0.96, 1.0, 0.32 * darkness)
        g_beam.add_color_stop_rgba(1.0, accent_rgb[0], accent_rgb[1], 1.0, 0.0)
        ctx.set_source(g_beam)
        ctx.move_to(-6, 0)
        ctx.line_to(6, 0)
        ctx.line_to(56, 165)
        ctx.line_to(-56, 165)
        ctx.close_path()
        ctx.fill()
        ctx.restore()

    # 2. Rising regulator bubbles
    if state != "floatie":
        n_bub = 7 if state in ("sprint", "rocket_up") else 4
        for bi in range(n_bub):
            bt = (t * (1.7 if state == "sprint" else 1.1) + bi * 0.29) % 1.0
            bx = x + 6 + math.sin(bt * 8.0 + bi) * 6.0
            by = y - 48 - bt * (92.0 if state == "rocket_up" else 56.0)
            br = (2.0 + (bi % 3) * 1.3) * (1.0 - bt * 0.35)
            ctx.set_source_rgba(0.84, 0.97, 1.0, 0.65 * (1.0 - bt))
            ctx.arc(bx, by, br, 0, math.tau)
            ctx.fill()

    # 3. Underwater Pitch & Explicit Swimming / Pearl-Hold Arm Angles
    dive_pitch = 0.0
    swim_arms = None
    if state == "sprint":
        dive_pitch = 0.50 + math.sin(t * kick_freq * 0.5) * 0.06
        sw = math.sin(t * kick_freq * 0.75) * 0.48
        swim_arms = (-0.55 + sw, 0.35, -0.35 - sw, 0.25)
    elif state in ("swim", "steady"):
        dive_pitch = 0.42 + math.sin(t * kick_freq * 0.5) * 0.05
        sw = math.sin(t * kick_freq * 0.7) * 0.36
        swim_arms = (-0.48 + sw, 0.30, -0.30 - sw, 0.22)
    elif state == "rocket_up":
        dive_pitch = -0.22 + math.sin(t * 20.0) * 0.12
        swim_arms = (-2.4, 0.2, -2.1, 0.2)
    elif state == "dizzy":
        dive_pitch = 0.24 + math.sin(t * 2.2) * 0.08
    if holding_pearl:
        dive_pitch = 0.0
        # Both arms reach forward-upward directly cradling the glowing Pearl at (x + 22, y - 16)!
        swim_arms = (-0.62, -0.38, -0.45, -0.32)
    if dive_pitch_override is not None:
        dive_pitch = float(dive_pitch_override)

    char_scale = 0.68
    ctx.save()
    ctx.translate(x, y + bob)
    ctx.rotate(dive_pitch)

    if state == "floatie":
        preset["glasses"] = "none"
        # Back half of donut floatie
        ctx.save()
        ctx.translate(0, 6)
        ctx.set_source_rgb(0.96, 0.44, 0.56)
        ctx.scale(1.0, 0.40)
        ctx.arc(0, 0, 44, 0, math.tau)
        ctx.fill()
        ctx.set_source_rgb(0.08, 0.46, 0.60)
        ctx.arc(0, 0, 20, 0, math.tau)
        ctx.fill()
        ctx.restore()

        # Clip cleanly below waist (y <= +12) so HYPE's torso, BOTH ARMS, and glowing PHONE are 100% visible!
        ctx.save()
        ctx.rectangle(-80, -140, 160, 152)
        ctx.clip()
        rig.draw_studio_character(
            ctx, cx=0.0, ground_y=36.0, role=key, action="idle", expr="happy",
            t=t, beat=beat, facing=1, scale=char_scale, seated=True, lean_deg=-4.0,
            arm_angles=(0.45, -0.65, 0.25, -0.82), prop_fn=_draw_phone_prop,
            rim_col=rim_col, custom_preset=preset, ambient_tint=amb_tint,
            ambient_mix=amb_mix, dark_bg=depth_u,
        )
        ctx.restore()

        # Front rim of donut floatie + subtle water ripple
        ctx.save()
        ctx.translate(0, 6)
        ctx.set_source_rgb(1.0, 0.58, 0.68)
        ctx.set_line_width(9.5)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(-38, 4)
        ctx.curve_to(-15, 18, 15, 18, 38, 4)
        ctx.stroke()
        ctx.set_source_rgba(0.84, 0.98, 1.0, 0.45)
        ctx.set_line_width(2.0)
        ctx.move_to(-46, 15)
        ctx.curve_to(-18, 24, 18, 24, 46, 15)
        ctx.stroke()
        ctx.restore()
    else:
        # Sleek metallic scuba tank tucked neatly behind shoulders
        ctx.save()
        ctx.translate(-15, -24)
        g_tk = cairo.LinearGradient(-6, 0, 6, 0)
        g_tk.add_color_stop_rgb(0.0, 0.56, 0.64, 0.74)
        g_tk.add_color_stop_rgb(0.5, 0.88, 0.92, 0.97)
        g_tk.add_color_stop_rgb(1.0, 0.44, 0.50, 0.60)
        ctx.set_source(g_tk)
        round_rect(ctx, -6, 0, 12, 34, 5.5)
        ctx.fill()
        ctx.set_source_rgb(*accent_rgb)
        ctx.rectangle(-6, 11, 12, 7)
        ctx.fill()
        ctx.set_source_rgb(0.22, 0.26, 0.34)
        round_rect(ctx, -3, -5, 6, 5, 2)
        ctx.fill()
        ctx.restore()

        action = "walk" if state in ("swim", "steady", "sprint", "rocket_up") else "idle"
        expr = "neutral"
        if state == "overthink":
            action, expr = "think", ("worried" if zap_flash < 0.05 else "shocked")
        elif state == "sprint":
            expr = "happy" if key == "hype" else "determined"
        elif state == "swim" and key == "over":
            expr = "worried"
        elif state in ("gasp", "rocket_up"):
            expr = "shocked"
        elif state == "dizzy":
            action, expr = "slump", "sad"
        elif state == "catch":
            action, expr = "idle", "happy"

        walk_ph = t * kick_freq if action == "walk" else None
        rig.draw_studio_character(
            ctx, cx=0.0, ground_y=36.0, role=key, action=action, expr=expr,
            t=t, beat=beat, facing=1, scale=char_scale, seated=False,
            lean_deg=8.0 if state in ("swim", "steady", "sprint") else 0.0,
            rim_col=rim_col, custom_preset=preset, walk_phase=walk_ph,
            arm_angles=swim_arms, ambient_tint=amb_tint, ambient_mix=amb_mix,
            build="broad" if key == "grind" else "average", dark_bg=depth_u,
            footwear="flippers", mask_col=accent_rgb,
        )

        # OVERTHINKING Waterproof Clipboard + ASCII-SAFE Floating Symbols (?, P=?, 12%) clearly ABOVE-RIGHT (zero O2/ZAP collision!)
        if state == "overthink":
            ctx.save()
            ctx.translate(22, -6)
            ctx.rotate(-0.10)
            round_rect(ctx, -8, -11, 16, 22, 3)
            ctx.set_source_rgb(0.94, 0.97, 1.0)
            ctx.fill_preserve()
            ctx.set_source_rgb(0.18, 0.42, 0.56)
            ctx.set_line_width(1.6)
            ctx.stroke()
            for ly in (-4, 1, 6):
                ctx.move_to(-4.5, ly)
                ctx.line_to(4.5, ly)
            ctx.stroke()
            ctx.restore()

            ctx.select_font_face(BRAND_FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(13.5)
            for sym, sx0, sy0, ph in [("?", 26, -54, 0.0), ("P=?", 38, -38, 1.6), ("12%", 28, -22, 3.1)]:
                dy_f = math.sin(t * 2.8 + ph) * 3.0
                ctx.set_source_rgba(0.55, 0.96, 1.0, 0.90)
                ctx.move_to(sx0, sy0 + dy_f)
                ctx.show_text(sym)

    ctx.restore()  # End diver pitch transform

    # Electric zap arcs if Overthinking was just zapped
    if zap_flash > 0.02:
        ctx.save()
        ctx.translate(x, y - 10 + bob)
        ctx.set_source_rgba(0.45, 0.96, 1.0, zap_flash)
        ctx.set_line_width(2.4)
        for zi in range(5):
            ang = zi * 1.25 + t * 14.0
            ctx.move_to(math.cos(ang) * 24, math.sin(ang) * 24)
            ctx.line_to(math.cos(ang + 0.25) * 40, math.sin(ang + 0.25) * 40)
        ctx.stroke()
        ctx.restore()

    # 4. Sleek Vertical O2 Bar beside diver (+ Pulsing "O2 LOW!" Alert when critical!)
    if state != "floatie":
        low_o2 = (o2_frac <= 0.16)
        gx = x - 44.0
        gy = y - 34.0 + bob
        gw, gh = (10.0, 48.0) if low_o2 else (7.5, 40.0)
        ctx.save()
        round_rect(ctx, gx - 1.5, gy - 1.5, gw + 3, gh + 3, 4)
        ctx.set_source_rgba(0.03, 0.06, 0.12, 0.88)
        ctx.fill()
        fill_h = gh * clamp(o2_frac, 0.0, 1.0)
        blink = 0.55 + 0.45 * math.sin(t * 22.0)
        bar_col = (0.20, 0.90, 0.64) if o2_frac > 0.40 else ((1.0, 0.78, 0.24) if o2_frac > 0.18 else (1.0, 0.22 * blink, 0.26 * blink))
        if fill_h > 1.0:
            round_rect(ctx, gx, gy + (gh - fill_h), gw, fill_h, 3)
            ctx.set_source_rgb(*bar_col)
            ctx.fill()
        if low_o2 and state in ("sprint", "steady", "gasp"):
            draw_editorial_pill_label(ctx, gx - 28.0, gy + 24.0, "O2 LOW!", (1.0, 0.28, 0.34), size=11.5, alpha=0.65 + 0.35 * blink)
        ctx.restore()

    # 5. Crisp Frosted-Glass Trait Label cleanly above head
    lbl_y = y - 98.0 + bob
    draw_editorial_pill_label(ctx, x, lbl_y, name, accent_rgb, size=14.5 * label_scale)


def draw_noah_pyxis(ctx, x, pier_y, t, beat, phase="dip", name="NOAH", color_rgb=(0.29, 0.87, 0.50)):
    """Authentic PyxisMetafora 3/4 NOAH — real rig legs dangle cleanly over pier edge into water (ZERO fake 3rd leg!)."""
    shiver_x = math.sin(t * 34.0) * 1.8 if phase == "shiver" else 0.0
    if phase in ("dip", "shiver"):
        edge_x = x + shiver_x
        # Seated right on the pier edge so real rig legs hang cleanly down to touch the water ripple!
        rig.draw_studio_character(
            ctx, cx=edge_x, ground_y=pier_y + 34.0, role="noah",
            action="idle", expr="worried" if phase == "shiver" else "neutral",
            t=t, beat=beat, facing=-1, scale=0.68, seated=True,
            rim_col=(1.0, 0.86, 0.58), custom_preset=DIVER_PRESETS["noah"],
        )
        draw_editorial_pill_label(ctx, edge_x, pier_y - 98.0, name, color_rgb, size=14.5)
    else:
        walk_ph = max(0.0, (x - 974.0) / 14.0)
        rig.draw_studio_character(
            ctx, cx=x, ground_y=pier_y + 2.0, role="noah",
            action="walk", expr="neutral", t=t, beat=beat, facing=1, scale=0.68,
            rim_col=(1.0, 0.86, 0.58), custom_preset=DIVER_PRESETS["noah"], walk_phase=walk_ph,
        )
        draw_editorial_pill_label(ctx, x, pier_y - 122.0, name, color_rgb, size=14.5)
