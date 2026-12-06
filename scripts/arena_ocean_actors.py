#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
arena_ocean_actors.py — PyxisMetafora v17.0.0 Deep-Sea 3/4 Studio-Rig Divers & Pier Bystander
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
import action_pose_solver as asp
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


PEARL_HOLD_OFFSET = (22.0, -28.0)   # pearl centre relative to a holding diver (diver-local px)
SWIM_STROKE_LEN = 70.0               # rig units travelled per full stroke cycle (phase_from_travel)
RIG_GROUND_Y = 36.0                  # rig sole line in diver-local px at char_scale 0.68 (hip ~ diver origin)
SWIM_STATES = ("sprint", "swim", "steady")
DEFAULT_PITCH = {"sprint": 0.50, "swim": 0.42, "steady": 0.42, "rocket_up": -0.22, "dizzy": 0.24}
SWIM_INTENSITY = {"sprint": 1.25, "swim": 0.95, "steady": 0.8}


def draw_pyxis_diver(ctx, x, y, key, accent_rgb, name, depth_m, o2_frac, t, beat,
                     state="swim", kick_freq=6.5, holding_pearl=False, zap_flash=0.0,
                     label_scale=1.0, dive_pitch_override=None, stroke_phase=None, char_scale=0.68, heading_rad=None):
    """Authentic PyxisMetafora 3/4 character with rig-attached dive_mask, flippers & hand-held props.
    Swimming/holding poses come from action_pose_solver (horizontal flutter-kick swimmer, treading float, pearl
    cradle) instead of tilting a standing walker. stroke_phase (cycles) drives the limbs when given, otherwise a
    phase_from_travel-style idle drift from t/kick_freq; dive_pitch_override only blends swim<->upright posture and
    adds a small extra pitch."""
    preset = dict(DIVER_PRESETS[key])
    bob = math.sin(t * 2.8 + x * 0.01) * 3.5

    depth_u = clamp(depth_m / 95.0, 0.0, 1.0)
    amb_tint = lerp_rgb((0.12, 0.56, 0.68), (0.04, 0.09, 0.26), depth_u)
    amb_mix = lerp(0.10, 0.26, depth_u)
    rim_col = lerp_rgb((1.0, 0.90, 0.65), accent_rgb, clamp(depth_u * 1.1, 0.25, 0.92))

    pitch = float(dive_pitch_override) if dive_pitch_override is not None else DEFAULT_PITCH.get(state, 0.0)
    if holding_pearl:
        pitch = 0.0 if dive_pitch_override is None else float(dive_pitch_override)
    phase = stroke_phase if stroke_phase is not None else asp.phase_from_travel(
        0.0, SWIM_STROKE_LEN, char_scale, "water", t=t, idle_hz=kick_freq / math.tau * 0.7)

    # 1. Pose from the action solver (rig-local joints) + diver-local placement of the rig origin
    swim_w, pose, cx = 0.0, None, 0.0
    if state != "floatie":
        gy_rig = RIG_GROUND_Y
        pearl_rig = lambda dx, dy: ((PEARL_HOLD_OFFSET[0] + dx) / char_scale, (PEARL_HOLD_OFFSET[1] + dy - gy_rig) / char_scale)
        water = {"medium": "water"}
        if holding_pearl or state == "catch":
            pose = asp.eval_action_pose("hold_carry", phase, 0.8, dict(
                water, legs_from="float_idle", hand_target_b=pearl_rig(6.0, 6.0), hand_target_f=pearl_rig(-3.0, 7.0)))
        elif state in SWIM_STATES:
            swim_w = asp.smootherstep(pitch / 0.16)
            pose = asp.blend_poses(asp.eval_action_pose("float_idle", phase, 0.7, water),
                                   asp.eval_action_pose("swim_flutter", phase, SWIM_INTENSITY[state], water), swim_w)
            cx = -10.0 * swim_w
        elif state == "rocket_up":
            pose = asp.eval_action_pose("kick_off", phase, 1.2, water)
        elif state == "dizzy":
            pose = asp.eval_action_pose("float_idle", phase, 0.5, dict(water, lean_deg=16.0))
            pose.head_tilt_deg += 12.0
        elif state == "overthink":
            pose = asp.eval_action_pose("float_idle", phase, 0.6, dict(
                water, hand_target_f_torso=(14.0, -58.0), hand_target_b_torso=(26.0, -34.0)))
        elif state == "gasp":
            pose = asp.eval_action_pose("float_idle", phase, 1.0, dict(
                water, lean_deg=-12.0, hand_target_b_torso=(38.0, -86.0), hand_target_f_torso=(-30.0, -84.0)))
        else:
            pose = asp.eval_action_pose("float_idle", phase, 0.7, water)
    if swim_w > 0.0 or state in SWIM_STATES:
        extra_pitch = clamp((pitch - 0.45) * 0.20, -0.07, 0.07) * swim_w
    else:
        extra_pitch = clamp(pitch * 0.12, -0.05, 0.05)
    # Swimmers point along their travel direction (diving down = head down); upright poses ignore heading.
    body_rot = extra_pitch
    if heading_rad is not None and swim_w > 0.0:
        # Capped at ~52 deg: steeper reads as a falling ragdoll, not a diver (seen in ep20 preflight).
        body_rot += clamp(float(heading_rad), -0.9, 0.9) * swim_w
    piv = (cx + pose.hip[0] * char_scale, RIG_GROUND_Y + pose.hip[1] * char_scale) if pose is not None else (0.0, 0.0)
    cos_r, sin_r = math.cos(body_rot), math.sin(body_rot)

    def to_diver(p):
        """rig-local point -> diver-local px (rotated about the hip), shared by torch, bubbles, tank, props and labels."""
        lx, ly = cx + p[0] * char_scale - piv[0], RIG_GROUND_Y + p[1] * char_scale - piv[1]
        return piv[0] + lx * cos_r - ly * sin_r, piv[1] + lx * sin_r + ly * cos_r

    # 2. Volumetric dive-torch cone: head-lamp on the posed head, aimed along the body heading, tilted slightly down
    if state in ("swim", "steady", "sprint", "catch"):
        darkness = clamp((depth_m - 10.0) / 52.0, 0.14, 0.92)
        tx, ty = to_diver(asp.torso_point(pose, 16.0, -84.0))
        heading = pose.torso_lean_deg - 90.0 + math.degrees(body_rot) + 32.0
        beam_deg = lerp(80.0, heading, swim_w)
        ctx.save()
        ctx.translate(x + tx, y + bob + ty)
        ctx.rotate(math.radians(beam_deg - 90.0))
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

    # 3. Rising regulator bubbles from the posed mouth
    if state != "floatie":
        mx, my = to_diver(asp.torso_point(pose, 14.0, -78.0))
        n_bub = 7 if state in ("sprint", "rocket_up") else 4
        for bi in range(n_bub):
            bt = (t * (1.7 if state == "sprint" else 1.1) + bi * 0.29) % 1.0
            bx = x + mx + math.sin(bt * 8.0 + bi) * 6.0
            by = y + bob + my - 4.0 - bt * (92.0 if state == "rocket_up" else 56.0)
            br = (2.0 + (bi % 3) * 1.3) * (1.0 - bt * 0.35)
            ctx.set_source_rgba(0.84, 0.97, 1.0, 0.65 * (1.0 - bt))
            ctx.arc(bx, by, br, 0, math.tau)
            ctx.fill()

    ctx.save()
    ctx.translate(x, y + bob)
    if state == "floatie":
        ctx.rotate(dive_pitch_override if dive_pitch_override is not None else extra_pitch)
    else:
        ctx.translate(piv[0], piv[1])
        ctx.rotate(body_rot)
        ctx.translate(-piv[0], -piv[1])

    if state == "floatie":
        preset["glasses"] = "none"
        # Floatie geometry is authored at the reference 0.68 scale; scale the whole group so close-ups enlarge it too.
        ctx.save()
        fl_k = char_scale / 0.68
        ctx.scale(fl_k, fl_k)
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
            t=t, beat=beat, facing=1, scale=0.68, seated=True, lean_deg=-4.0,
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
        ctx.restore()
    else:
        # Scuba tank strapped to the posed torso (torso frame: behind the shoulders, follows lean)
        hx0, hy0 = pose.hip
        ctx.save()
        ctx.translate(cx + hx0 * char_scale, RIG_GROUND_Y + hy0 * char_scale)
        ctx.rotate(math.radians(pose.torso_lean_deg))
        ctx.scale(char_scale, char_scale)
        g_tk = cairo.LinearGradient(-26, 0, -14, 0)
        g_tk.add_color_stop_rgb(0.0, 0.56, 0.64, 0.74)
        g_tk.add_color_stop_rgb(0.5, 0.88, 0.92, 0.97)
        g_tk.add_color_stop_rgb(1.0, 0.44, 0.50, 0.60)
        ctx.set_source(g_tk)
        round_rect(ctx, -27, -58, 13, 40, 6.0)
        ctx.fill()
        ctx.set_source_rgb(*accent_rgb)
        ctx.rectangle(-27, -45, 13, 8)
        ctx.fill()
        ctx.set_source_rgb(0.22, 0.26, 0.34)
        round_rect(ctx, -23, -64, 7, 6, 2.2)
        ctx.fill()
        ctx.restore()

        expr = "neutral"
        if state == "overthink":
            expr = "worried" if zap_flash < 0.05 else "shocked"
        elif state == "sprint":
            expr = "happy" if key == "hype" else "determined"
        elif state == "swim" and key == "over":
            expr = "worried"
        elif state in ("gasp", "rocket_up"):
            expr = "shocked"
        elif state == "dizzy":
            expr = "sad"
        elif state == "catch":
            expr = "happy"

        rig.draw_studio_character(
            ctx, cx=cx, ground_y=RIG_GROUND_Y, role=key, action="idle", expr=expr,
            t=t, beat=beat, facing=1, scale=char_scale, seated=False,
            rim_col=rim_col, custom_preset=preset, ambient_tint=amb_tint, ambient_mix=amb_mix,
            build="broad" if key == "grind" else "average", dark_bg=depth_u,
            footwear="flippers", mask_col=accent_rgb, pose=pose, medium="water",
        )

        # OVERTHINKING Waterproof Clipboard held in the back hand + ASCII-SAFE Floating Symbols (?, P=?, 12%) ABOVE-RIGHT
        if state == "overthink":
            hxc, hyc = to_diver(pose.hand_b)
            ctx.save()
            ctx.translate(hxc + 6.0, hyc - 3.0)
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

    # Silhouette extent of the (rotated) posed body: labels and gauges hug it whatever the heading.
    if pose is not None:
        pts = [to_diver(p) for p in (pose.hip, pose.knee_b, pose.knee_f, pose.ankle_b, pose.ankle_f, pose.hand_b,
                                     pose.hand_f, asp.torso_point(pose, 0.0, -112.0), asp.torso_point(pose, 0.0, -50.0))]
        body_top = min(p[1] for p in pts)
        body_left = min(p[0] for p in pts)
    else:
        body_top, body_left = -76.0, -44.0

    # 4. Sleek Vertical O2 Bar beside diver (+ Pulsing "O2 LOW!" Alert when critical!)
    if state != "floatie":
        low_o2 = (o2_frac <= 0.16)
        gx = x + min(-44.0, body_left - 16.0)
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

    # 5. Crisp Frosted-Glass Trait Label cleanly above the silhouette
    lbl_y = y + bob + (min(-76.0, body_top - 24.0) if state != "floatie" else -98.0 * char_scale / 0.68)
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
