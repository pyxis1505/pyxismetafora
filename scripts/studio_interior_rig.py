#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
PyxisMetafora v3 — Studio Interior Acting Rig, Diegetic Emotion FX & Dynamic Camera Module
- Zero outdoor backpack; purpose-built for home, classroom, office & clinic storytelling
- Exact Flat-Planted Grounded Feet (origin locked at ground_y = 0.0 for standing, walking & kneeling)
- Articulated arms with contrasting sleeve shadow, wrist cuffs & warm-skin hands (palm, thumb, finger)
- Diverse age/role wardrobe presets (child, teen, strict_parent, calm_parent, mentor, coworker)
- Diegetic Emotion FX (anger vein, glowing lightbulb, sweat drop, active-speaker bubble glow)
- Centered @pyxislearn bottom watermark helper & Dynamic Camera push-in + damped screen shake
"""
import math
import cairo
import kurzgesagt_lighting as kl
import cinema_stage_engine as cse

from speech_bubbles import (  # noqa: F401  re-exported public API (moved in v17 modularisation)
    QA_LEDGER, qa_ledger_reset, qa_ledger_record, _device_bbox, draw_wordpop_bubble,
)

# Diverse Cast & Wardrobe Presets (never recycle identical outfits/skin/hair across episodes)
CAST_PRESETS = {
    "child": {
        "shirt": "#F7A828", "dark": "#C2710E", "cuff": "#D98216",
        "hair": "#2C1B1E", "hair_style": "bob",
        "pants": "#2C3E66", "shoe": "#E0565B",
        "skin": "#FFE1C6", "skin_shade": "#E6B08A", "outfit": "hoodie",
    },
    "strict_parent": {
        "shirt": "#D93B58", "dark": "#8C1D35", "cuff": "#5E1224",
        "hair": "#1F1C30", "hair_style": "glasses",
        "pants": "#222138", "shoe": "#1B192B",
        "skin": "#FFE1C6", "skin_shade": "#E6B08A", "outfit": "blazer",
    },
    "calm_parent": {
        "shirt": "#22B89B", "dark": "#117362", "cuff": "#148571",
        "hair": "#522E24", "hair_style": "bun",
        "pants": "#1F3B52", "shoe": "#35526B",
        "skin": "#FFE1C6", "skin_shade": "#E6B08A", "outfit": "knit",
    },
    "teen": {
        "shirt": "#6366F1", "dark": "#4338CA", "cuff": "#3730A3",
        "hair": "#1E1B2E", "hair_style": "curly",
        "pants": "#1F2937", "shoe": "#F59E0B",
        "skin": "#E8B994", "skin_shade": "#C9926B", "outfit": "hoodie",
    },
    "mentor": {
        "shirt": "#0EA5E9", "dark": "#0369A1", "cuff": "#075985",
        "hair": "#475569", "hair_style": "glasses",
        "pants": "#1E293B", "shoe": "#334155",
        "skin": "#D69E76", "skin_shade": "#B37A54", "outfit": "blazer",
    },
    "coworker": {
        "shirt": "#10B981", "dark": "#047857", "cuff": "#065F46",
        "hair": "#3B231E", "hair_style": "side_part",
        "pants": "#334155", "shoe": "#1E293B",
        "skin": "#F7D0B0", "skin_shade": "#D9A682", "outfit": "knit",
    },
    "creative_protag": {
        "shirt": "#14B8A6", "dark": "#0D7D72", "cuff": "#0A5E56",
        "hair": "#1F1B2E", "hair_style": "spiky_neat",
        "pants": "#1E293B", "shoe": "#F59E0B",
        "skin": "#F0C39E", "skin_shade": "#D49E76", "outfit": "hoodie",
        "glasses": "none", "freckles": True,
    },
    "passerby": {
        "shirt": "#F472B6", "dark": "#BE185D", "cuff": "#9D174D",
        "hair": "#3E241C", "hair_style": "ponytail",
        "pants": "#334155", "shoe": "#1E293B",
        "skin": "#FFE0C4", "skin_shade": "#E0AC88", "outfit": "denim_jacket",
        "glasses": "none",
    },
    "elder_guide": {
        "shirt": "#D97706", "dark": "#9A4E04", "cuff": "#783B03",
        "hair": "#94A3B8", "hair_style": "side_part",
        "pants": "#1E3A5F", "shoe": "#2B4C73",
        "skin": "#C98E68", "skin_shade": "#A36B49", "outfit": "trench_coat",
        "glasses": "rect", "facial_hair": "neat_beard",
    },
    "scholar": {
        "shirt": "#8B5CF6", "dark": "#6D28D9", "cuff": "#5B21B6",
        "hair": "#2E1A16", "hair_style": "wavy_long",
        "pants": "#1F2937", "shoe": "#E2E8F0",
        "skin": "#F4C9A8", "skin_shade": "#D6A17E", "outfit": "scarf_sweater",
        "glasses": "round",
    },
    "commuter": {
        "shirt": "#334155", "dark": "#1E293B", "cuff": "#0F766E",
        "hair": "#1E1B2E", "hair_style": "spiky_neat",
        "pants": "#0F172A", "shoe": "#1E293B",
        "skin": "#E8B490", "skin_shade": "#C68F6B", "outfit": "trench_coat",
        "glasses": "none", "scarf": "#F59E0B",
    },
    "creative": {
        "shirt": "#EC4899", "dark": "#BE185D", "cuff": "#9D174D",
        "hair": "#271815", "hair_style": "curly",
        "pants": "#1E293B", "shoe": "#F8FAFC",
        "skin": "#B97C56", "skin_shade": "#945D3B", "outfit": "cardigan",
        "glasses": "round", "freckles": True,
    },
    "athlete": {
        "shirt": "#EF4444", "dark": "#B91C1C", "cuff": "#F8FAFC",
        "hair": "#1C1917", "hair_style": "buzz_clean",
        "pants": "#111827", "shoe": "#FBBF24",
        "skin": "#D99B72", "skin_shade": "#B57850", "outfit": "bomber_jacket",
        "glasses": "none",
    },
    "doctor": {
        "shirt": "#F1F5F9", "dark": "#CBD5E1", "cuff": "#0284C7",
        "hair": "#334155", "hair_style": "bun",
        "pants": "#0F172A", "shoe": "#334155",
        "skin": "#F8D5B8", "skin_shade": "#D9AF8E", "outfit": "cardigan",
        "glasses": "rect",
    },
    "barista": {
        "shirt": "#334155", "dark": "#1E293B", "cuff": "#0F172A",
        "hair": "#2E1A16", "hair_style": "side_part",
        "pants": "#1E293B", "shoe": "#334155",
        "skin": "#F0C39E", "skin_shade": "#D49E76", "outfit": "apron",
        "accessory": "beanie", "acc_color": "#D97706",
    },
    "artist": {
        "shirt": "#F43F5E", "dark": "#BE123C", "cuff": "#9F1239",
        "hair": "#1E1B2E", "hair_style": "bob",
        "pants": "#1F2937", "shoe": "#F8FAFC",
        "skin": "#FFE1C6", "skin_shade": "#E6B08A", "outfit": "striped_tee",
        "accessory": "beret", "acc_color": "#F59E0B",
    },
    "musician": {
        "shirt": "#6366F1", "dark": "#4338CA", "cuff": "#312E81",
        "hair": "#271815", "hair_style": "spiky_neat",
        "pants": "#111827", "shoe": "#38BDF8",
        "skin": "#E8B490", "skin_shade": "#C68F6B", "outfit": "hoodie",
        "accessory": "headphones", "acc_color": "#F8FAFC",
    },
    "hijabi_friend": {
        "shirt": "#0EA5E9", "dark": "#0369A1", "cuff": "#E0F2FE",
        "hair": "#1E293B", "hair_style": "side_part",
        "pants": "#1E293B", "shoe": "#F8FAFC",
        "skin": "#F2C6A0", "skin_shade": "#D49E76", "outfit": "cardigan",
        "accessory": "headscarf", "acc_color": "#F59E0B",
    },
    "skater": {
        "shirt": "#10B981", "dark": "#047857", "cuff": "#064E3B",
        "hair": "#1C1917", "hair_style": "curly",
        "pants": "#1F2937", "shoe": "#F43F5E",
        "skin": "#D69E76", "skin_shade": "#B37A54", "outfit": "hoodie",
        "accessory": "cap", "acc_color": "#EF4444",
    },
    "exec": {
        "shirt": "#1E293B", "dark": "#0F172A", "cuff": "#F59E0B",
        "hair": "#334155", "hair_style": "side_part",
        "pants": "#0F172A", "shoe": "#1E293B",
        "skin": "#F7D0B0", "skin_shade": "#D9A682", "outfit": "turtleneck",
        "glasses": "rect", "accessory": "earrings",
    },
}


def compute_look_at(char_x, char_head_y, target_x, target_y, facing=1):
    """Return natural (eye_dx, eye_dy, head_pitch_rad) so character naturally looks toward a target object/person."""
    dx = (target_x - char_x) * facing
    dy = target_y - char_head_y
    dist = max(1.0, math.hypot(dx, dy))
    ex = kl.clamp(dx / dist, -0.85, 0.95)
    ey = kl.clamp(dy / dist, -0.85, 0.85)
    pitch = kl.clamp(math.atan2(dy, max(40.0, abs(dx))) * 0.35, -0.24, 0.24)
    return ex, ey, pitch


def draw_centered_watermark(ctx, W, H, handle="@pyxislearn", alpha=0.82):
    """Draw brand watermark strictly at bottom-center (W * 0.5, H - 18)."""
    ctx.save()
    ctx.select_font_face(cse.resolve_brand_font("watermark"), cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(15.0)
    ext = ctx.text_extents(handle)
    x = W * 0.5 - ext.width * 0.5 - ext.x_bearing
    y = H - 16
    ctx.set_source_rgba(0.03, 0.04, 0.08, 0.45 * alpha)
    ctx.move_to(x + 1, y + 1)
    ctx.show_text(handle)
    ctx.set_source_rgba(1.0, 1.0, 1.0, alpha)
    ctx.move_to(x, y)
    ctx.show_text(handle)
    ctx.restore()


def apply_camera_rig(ctx, W, panel_y, panel_h, st, sdur, shake_events=None, t=0.0, zoom_amt=0.085, pan_dir=1.0):
    """Apply smooth Ken Burns push-in + gentle pan + damped conflict screen shake (guarantees 0 FREEZE)."""
    cam_zoom = 1.00 + zoom_amt * kl.clamp(st / max(0.01, sdur), 0.0, 1.0)
    cam_pan_x = math.sin(st * 0.45) * 8.0 * pan_dir
    shake_x, shake_y = 0.0, 0.0
    if shake_events:
        for sh_t, amp in shake_events:
            if sh_t <= t <= sh_t + 0.95:
                decay = math.exp(-(t - sh_t) * 5.0)
                shake_x += math.sin(t * 76.0) * amp * decay
                shake_y += math.cos(t * 68.0) * (amp * 0.65) * decay
    cy = panel_y + panel_h * 0.53
    ctx.rectangle(0, panel_y, W, panel_h)
    ctx.clip()
    ctx.translate(W * 0.5 + cam_pan_x + shake_x, cy + shake_y)
    ctx.scale(cam_zoom, cam_zoom)
    ctx.translate(-W * 0.5, -cy)


def draw_clean_leg(ctx, hx, hy, kx, ky, ax, ay, pants_col, shoe_col, draw_shoe=True, shoe_angle=0.0, footwear="shoes"):
    """
    Anatomically grounded leg:
    When ay = -7.0 and shoe_angle = 0.0, the white rubber sole bottom rests EXACTLY at y = 0.0 (ground_y)!
    """
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgb(*pants_col)
    ctx.set_line_width(13.2)
    ctx.move_to(hx, hy)
    ctx.line_to(kx, ky)
    ctx.line_to(ax, ay)
    ctx.stroke()

    # Crisp trouser cuff line
    ctx.set_source_rgba(1, 1, 1, 0.16)
    ctx.set_line_width(2.0)
    ctx.move_to(ax - 5.5, ay - 5.5)
    ctx.line_to(ax + 5.5, ay - 5.5)
    ctx.stroke()

    if draw_shoe and footwear == "flippers":
        ctx.save()
        ctx.translate(ax, ay + 2)
        ctx.rotate(shoe_angle + 0.14)
        ctx.set_source_rgb(0.06, 0.09, 0.15)
        ctx.arc(0, 0, 5.5, 0, math.tau)
        ctx.fill()
        ctx.set_source_rgb(*shoe_col)
        ctx.move_to(-2, -3.5)
        ctx.line_to(26, -1.5)
        ctx.line_to(28, 5.5)
        ctx.line_to(-2, 4.5)
        ctx.close_path()
        ctx.fill()
        ctx.restore()
    elif draw_shoe:
        ctx.save()
        ctx.translate(ax, ay + 2.0)  # At ay = -7.0, center is y = -5.0; sole bottom (+5.0) == exact 0.0!
        ctx.rotate(shoe_angle)
        # Shoe upper
        ctx.move_to(-8, -5.0)
        ctx.line_to(7, -5.0)
        ctx.curve_to(16, -5.0, 19, 0.0, 18, 2.5)
        ctx.line_to(-9, 2.5)
        ctx.close_path()
        ctx.set_source_rgb(*shoe_col)
        ctx.fill()
        # Flat white rubber sole (y = 1.6 .. 5.0 -> bottom rests flat at y = 0.0!)
        kl.round_rect(ctx, -9.5, 1.6, 28, 3.4, 1.7)
        ctx.set_source_rgb(0.95, 0.96, 0.98)
        ctx.fill()
        # Lace accent
        ctx.set_source_rgba(1, 1, 1, 0.72)
        ctx.set_line_width(1.5)
        ctx.move_to(2, -4.5); ctx.line_to(6, -2.5)
        ctx.stroke()
        ctx.restore()


def draw_clean_arm(ctx, sx, sy, ex, ey, hx, hy, sleeve_col, cuff_col, skin_col, skin_shade, gesture="open", show_hand=True):
    """Articulated arm with contrasting sleeve seam, wrist cuff & warm-skin hand (palm + thumb/finger)."""
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_source_rgba(0.05, 0.03, 0.08, 0.28)
    ctx.set_line_width(13.6)
    ctx.move_to(sx, sy); ctx.line_to(ex, ey); ctx.line_to(hx, hy)
    ctx.stroke()

    ctx.set_source_rgb(*sleeve_col)
    ctx.set_line_width(10.6)
    ctx.move_to(sx, sy); ctx.line_to(ex, ey); ctx.line_to(hx, hy)
    ctx.stroke()

    ang = math.atan2(hy - ey, hx - ex)
    ctx.save()
    ctx.translate(hx, hy)
    ctx.rotate(ang)
    kl.round_rect(ctx, -5, -6.0, 6, 12.0, 2.5)
    ctx.set_source_rgb(*cuff_col)
    ctx.fill()

    if show_hand:
        ctx.arc(4.5, 0, 5.6, 0, math.tau)
        ctx.set_source_rgb(*skin_col)
        ctx.fill()
        ctx.arc(3.0, -5.0, 2.6, 0, math.tau)
        ctx.set_source_rgb(*skin_col)
        ctx.fill()
        if gesture == "point":
            kl.round_rect(ctx, 6.0, -2.1, 9.5, 4.0, 2.0)
            ctx.set_source_rgb(*skin_col)
            ctx.fill()
        elif gesture == "grip":
            ctx.set_source_rgba(*skin_shade, 0.72)
            ctx.set_line_width(1.4)
            ctx.arc(6.5, 1.0, 2.8, -0.5, 1.2)
            ctx.stroke()
    ctx.restore()




def draw_rigid_arm(ctx, sx, sy, L1, L2, shoulder_ang, elbow_bend, sleeve_col, cuff_col, skin_col, skin_shade, gesture="open", show_hand=True):
    """
    v8.0 Rigid Constant-Bone-Length 2-Bone Arm Rig (inspired by pixelfx fixed-length skeletons):
    Guarantees upper-arm (L1) and forearm (L2) NEVER stretch or shrink like rubber during motion!
    Returns (hx, hy) wrist/hand position so held props attach cleanly to the moving hand.
    """
    ex = sx + L1 * math.cos(shoulder_ang)
    ey = sy + L1 * math.sin(shoulder_ang)
    fa = shoulder_ang + elbow_bend
    hx = ex + L2 * math.cos(fa)
    hy = ey + L2 * math.sin(fa)
    draw_clean_arm(ctx, sx, sy, ex, ey, hx, hy, sleeve_col, cuff_col, skin_col, skin_shade, gesture=gesture, show_hand=show_hand)
    return hx, hy


# ---------------------------------------------------------------------------------------------
# v17 Wardrobe extensions (additive): new hair styles, `headwear`, `facial_hair`, torso `accessory`
# values and `outfit` values. Everything below is only reached for NEW key values, so presets
# using the original vocabulary render exactly as before. All geometry is drawn inside the rig's
# own transforms (head-local / torso-local), never in world space.
# ---------------------------------------------------------------------------------------------
NEW_HAIR_STYLES = (
    "afro_puff", "box_braids", "long_straight", "side_part_short", "mohawk_soft", "twin_buns",
    "pixie_cut", "top_knot", "wavy_bob", "slicked_back", "locs_tied", "undercut_quiff",
)
LONG_NEW_HAIR = ("box_braids", "long_straight", "wavy_bob", "locs_tied")
NEW_HEADWEAR = (
    "baseball_cap", "sun_hat", "headband", "hard_hat", "chef_hat", "headphones_over_ear",
    "newsboy_cap", "bucket_hat", "bandana",
)
HEADWEAR_ALIASES = {"beanie": "beanie", "beret": "beret", "cap": "cap", "hijab_wrap": "headscarf", "headscarf": "headscarf"}
NEW_FACIAL_HAIR = ("stubble", "short_beard", "full_beard", "mustache", "neat_beard")
NEW_ACCESSORIES = ("lanyard_badge", "backpack_straps", "stethoscope", "crossbody_bag", "earrings_small")
NEW_OUTFITS = (
    "lab_coat", "kurta", "raincoat", "overalls", "jersey", "varsity_jacket", "polo", "puffer_vest",
    "chef_coat", "scrubs",
)
HEADWEAR_DEFAULT_COLOR = {
    "baseball_cap": "#EF4444", "sun_hat": "#F5D58A", "headband": "#F472B6", "hard_hat": "#F5B841",
    "chef_hat": "#F8FAFC", "headphones_over_ear": "#334155", "newsboy_cap": "#78716C",
    "bucket_hat": "#38BDF8", "bandana": "#EF4444",
}


def _rig_hair_cap(ctx, hair):
    ctx.arc(-6, -23.5, 23.5, 0, math.tau); ctx.set_source_rgb(*hair); ctx.fill()
    ctx.arc(14, -24.5, 14.5, 0, math.tau); ctx.fill()
    ctx.set_source_rgba(1.0, 0.98, 0.94, 0.20); ctx.set_line_width(2.4); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.arc(2, -16, 16.5, math.pi * 1.18, math.pi * 1.56); ctx.stroke()
    ctx.set_source_rgba(0.08, 0.05, 0.14, 0.14)
    ctx.arc(-18, 4, 21.0, 0, math.tau); ctx.fill()


def _rig_hair_strand(ctx, x0, y0, x1, y1, w, col, hl):
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_source_rgb(*col); ctx.set_line_width(w)
    ctx.move_to(x0, y0); ctx.curve_to(x0 - 3, y0 + (y1 - y0) * 0.4, x1 + 2, y0 + (y1 - y0) * 0.7, x1, y1); ctx.stroke()
    ctx.set_source_rgba(*hl, 0.30); ctx.set_line_width(w * 0.28)
    ctx.move_to(x0 + w * 0.2, y0 + 2); ctx.curve_to(x0 - 2, y0 + (y1 - y0) * 0.4, x1 + 3, y0 + (y1 - y0) * 0.7, x1 + w * 0.2, y1 - 3); ctx.stroke()


def _rig_hair_back(ctx, style, hair, t, sway):
    """Hair mass drawn BEHIND the head sphere (head-local coords)."""
    hs = kl.lerp_rgb(hair, (0, 0, 0), 0.22)
    hl = kl.lerp_rgb(hair, (1, 1, 1), 0.22)
    if style == "afro_puff":
        g = cairo.RadialGradient(2, -34, 4, -5, -14, 34)
        g.add_color_stop_rgb(0.0, *hl); g.add_color_stop_rgb(0.55, *hair); g.add_color_stop_rgb(1.0, *hs)
        ctx.arc(-5, -14, 33.0, 0, math.tau); ctx.set_source(g); ctx.fill()
        for px, py, pr_ in ((-24, -30, 10), (10, -41, 9), (-8, -43, 10), (-31, -12, 9)):
            ctx.arc(px, py, pr_, 0, math.tau); ctx.set_source_rgb(*hair); ctx.fill()
    elif style == "box_braids":
        sw = sway * 1.6 + math.sin(t * 2.0) * 1.2
        for i, (x0, x1, y1) in enumerate(((-24, -32, 38), (-19, -24, 44), (-13, -15, 46), (-7, -6, 42))):
            _rig_hair_strand(ctx, x0, -8 + i * 1.5, x1 + sw * (0.6 + i * 0.12), y1, 5.6, hair, hl)
            ctx.arc(x1 + sw * (0.6 + i * 0.12), y1 + 1, 2.4, 0, math.tau); ctx.set_source_rgb(*kl.hex_rgb("#F5B841")); ctx.fill()
    elif style == "long_straight":
        sw = sway * 1.4
        ctx.set_source_rgb(*hair)
        ctx.move_to(-10, -26); ctx.curve_to(-30, -22, -34, 6, -30 + sw * 0.4, 30)
        ctx.curve_to(-29 + sw * 0.7, 44, -14 + sw, 46, -8 + sw, 38)
        ctx.curve_to(-4, 22, -2, 4, 0, -10); ctx.close_path(); ctx.fill()
        ctx.set_source_rgba(*hl, 0.22); ctx.set_line_width(2.0); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(-22, -4); ctx.curve_to(-26, 10, -24 + sw * 0.4, 24, -20 + sw * 0.6, 36); ctx.stroke()
    elif style == "wavy_bob":
        ctx.arc(-4, -2, 28.5, 0, math.tau); ctx.set_source_rgb(*hair); ctx.fill()
        for bx, by, br in ((-26, 12, 8.5), (-17, 22, 8.5), (-5, 25, 7.5), (6, 22, 6)):
            ctx.arc(bx + sway * 0.2, by, br, 0, math.tau); ctx.fill()
    elif style == "twin_buns":
        for bx, by, br in ((-19, -31, 10.5), (1, -37, 10.5)):
            g = cairo.RadialGradient(bx + 3, by - 3, 2, bx, by, br)
            g.add_color_stop_rgb(0.0, *hl); g.add_color_stop_rgb(1.0, *hair)
            ctx.arc(bx, by, br, 0, math.tau); ctx.set_source(g); ctx.fill()
            ctx.set_source_rgb(*kl.hex_rgb("#F472B6")); ctx.set_line_width(2.6)
            ctx.arc(bx, by + 8.5, 6.4, math.pi * 1.05, math.pi * 1.95); ctx.stroke()
    elif style == "top_knot":
        g = cairo.RadialGradient(-1, -43, 1.5, -4, -39, 10.5)
        g.add_color_stop_rgb(0.0, *hl); g.add_color_stop_rgb(1.0, *hair)
        ctx.arc(-4, -39, 10.0, 0, math.tau); ctx.set_source(g); ctx.fill()
        kl.round_rect(ctx, -10, -31, 12, 4.5, 2.2); ctx.set_source_rgb(*kl.hex_rgb("#F5B841")); ctx.fill()
    elif style == "locs_tied":
        sw = sway * 1.2 + math.sin(t * 1.7) * 1.0
        for i, (x0, x1, y1) in enumerate(((-26, -33, 30), (-21, -27, 38), (-15, -19, 40), (-9, -11, 36), (-3, -2, 30))):
            _rig_hair_strand(ctx, x0, -10 + i, x1 + sw * (0.5 + i * 0.1), y1, 4.6, hs, hl)
        ctx.arc(-6, -34, 9.5, 0, math.tau); ctx.set_source_rgb(*hair); ctx.fill()
        kl.round_rect(ctx, -12, -29, 12, 4.5, 2.2); ctx.set_source_rgb(*kl.hex_rgb("#EF8A5B")); ctx.fill()


def _rig_hair_front(ctx, style, hair, skin):
    """Hairline/crown cap drawn inside the head clip (replaces the default bangs)."""
    hs = kl.lerp_rgb(hair, (0, 0, 0), 0.22)
    hl = kl.lerp_rgb(hair, (1, 1, 1), 0.22)
    if style in ("afro_puff", "box_braids", "long_straight", "twin_buns", "top_knot", "wavy_bob", "locs_tied"):
        _rig_hair_cap(ctx, hair)
    elif style == "side_part_short":
        _rig_hair_cap(ctx, hair)
        ctx.set_source_rgba(*hl, 0.45); ctx.set_line_width(1.8); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(8, -26); ctx.curve_to(10, -20, 14, -15, 21, -13); ctx.stroke()
        ctx.move_to(-2, -26); ctx.curve_to(0, -20, 4, -15, 11, -12); ctx.stroke()
    elif style == "mohawk_soft":
        side = kl.lerp_rgb(hair, skin, 0.42)
        ctx.arc(-6, -31.0, 23.0, 0, math.tau); ctx.set_source_rgb(*side); ctx.fill()
    elif style == "pixie_cut":
        ctx.arc(-5, -26.0, 23.0, 0, math.tau); ctx.set_source_rgb(*hair); ctx.fill()
        ctx.arc(13, -27.0, 12.5, 0, math.tau); ctx.fill()
        ctx.move_to(-6, -22); ctx.curve_to(8, -14, 20, -11, 27, -7); ctx.curve_to(26, -16, 20, -24, 8, -28); ctx.close_path(); ctx.fill()
        ctx.set_source_rgba(*hl, 0.30); ctx.set_line_width(2.0); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(-2, -20); ctx.curve_to(8, -15, 16, -13, 22, -11); ctx.stroke()
    elif style == "slicked_back":
        ctx.arc(-9, -27.0, 24.0, 0, math.tau); ctx.set_source_rgb(*hair); ctx.fill()
        ctx.set_source_rgba(*hl, 0.34); ctx.set_line_width(1.8); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for k in range(3):
            ctx.move_to(8 - k * 7, -24 + k * 1.5); ctx.curve_to(0 - k * 7, -22, -10 - k * 6, -16, -16 - k * 4, -8); ctx.stroke()
    elif style == "undercut_quiff":
        side = kl.lerp_rgb(hair, skin, 0.35)
        ctx.arc(-6, -30.0, 23.0, 0, math.tau); ctx.set_source_rgb(*side); ctx.fill()
        ctx.set_source_rgb(*hair)
        ctx.move_to(-14, -24); ctx.curve_to(-6, -34, 16, -34, 26, -16); ctx.curve_to(18, -22, 6, -18, -14, -14); ctx.close_path(); ctx.fill()


def _rig_hair_over(ctx, style, hair):
    """Volume that rises above the head silhouette; drawn after the head sphere, unclipped."""
    hl = kl.lerp_rgb(hair, (1, 1, 1), 0.22)
    if style == "mohawk_soft":
        for px, py, pr_ in ((-16, -26, 7.5), (-9, -31, 8.5), (-1, -34, 9.0), (7, -33, 8.5), (14, -28, 7.0)):
            ctx.arc(px, py, pr_, 0, math.tau); ctx.set_source_rgb(*hair); ctx.fill()
        ctx.set_source_rgba(*hl, 0.30); ctx.set_line_width(2.0); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(-1, -26, 12, math.pi * 1.1, math.pi * 1.7); ctx.stroke()
    elif style == "undercut_quiff":
        g = cairo.LinearGradient(-8, -42, 18, -22)
        g.add_color_stop_rgb(0.0, *hl); g.add_color_stop_rgb(1.0, *hair)
        ctx.move_to(-17, -22); ctx.curve_to(-14, -42, 12, -46, 25, -26); ctx.curve_to(16, -33, 2, -30, -17, -22); ctx.close_path()
        ctx.set_source(g); ctx.fill()


def _rig_facial_hair(ctx, kind, col, mx, my, skin_shade):
    """Beard/stubble drawn over the lower face after the mouth; a carve-out keeps the mouth readable."""
    ctx.save(); ctx.arc(0, 0, 25.8, 0, math.tau); ctx.clip()
    if kind != "mustache":
        # Even-odd clip = big box minus a mouth ellipse, so the already-drawn mouth stays visible.
        ctx.save(); ctx.translate(mx, my + 0.5); ctx.scale(1.4, 1.0)
        ctx.new_sub_path(); ctx.arc(0, 0, 6.6, 0, math.tau); ctx.restore()
        ctx.rectangle(-40, -40, 80, 80)
        ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); ctx.clip()
        ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    # Beards are a jawline band: thickest at the chin, tapering to a thin sideburn at the ear and to nothing at the
    # mouth line, so cheeks, blush and eyes always stay visible (a disc/crescent reads as a mask).
    profile = mx > 10.5
    a0, a1 = (0.10 * math.pi, 0.88 * math.pi) if profile else (0.14 * math.pi, 0.86 * math.pi)
    chin = 0.36 * math.pi if profile else 0.5 * math.pi

    def jaw_band(t_chin, t_front, t_ear):
        n = 40
        angs = [a0 + (a1 - a0) * i / n for i in range(n + 1)]

        def thick(a):
            if a <= chin:
                u = (a - a0) / max(1e-6, chin - a0)
                return t_front + (t_chin - t_front) * (u * u * (3 - 2 * u))
            u = (a - chin) / max(1e-6, a1 - chin)
            return t_chin + (t_ear - t_chin) * (u * u * (3 - 2 * u))
        ctx.new_path()
        ctx.arc(0, 0, 25.8, a0, a1)
        for a in reversed(angs):
            rr = 25.8 - max(0.4, thick(a))
            ctx.line_to(rr * math.cos(a), rr * math.sin(a))
        ctx.close_path()

    dark = kl.lerp_rgb(col, (0, 0, 0), 0.24)
    if kind == "stubble":
        jaw_band(6.0, 2.0, 1.2)
        ctx.set_source_rgba(*kl.lerp_rgb(col, skin_shade, 0.45), 0.34); ctx.fill()
        ctx.set_source_rgba(*col, 0.55)
        for k in range(30):
            a = a0 + (a1 - a0) * ((k * 0.618034) % 1.0)
            rr = 25.0 - ((k * 0.381966) % 1.0) * (4.6 if abs(a - chin) < 0.35 * math.pi else 2.0)
            ctx.arc(rr * math.cos(a), rr * math.sin(a), 0.62, 0, math.tau); ctx.fill()
    elif kind in ("short_beard", "neat_beard"):
        tc = 8.0 if kind == "short_beard" else 9.0
        jaw_band(tc, 3.5, 1.6)
        ctx.set_source_rgba(*col, 0.96); ctx.fill()
        jaw_band(tc * 0.38, 1.0, 0.6)  # under-chin shade (same hue, darker)
        ctx.set_source_rgba(*dark, 0.60); ctx.fill()
    elif kind == "full_beard":
        jaw_band(11.5, 5.0, 2.6)
        ctx.set_source_rgba(*col, 0.97); ctx.fill()
        jaw_band(4.4, 1.4, 0.9)
        ctx.set_source_rgba(*dark, 0.60); ctx.fill()
        # soft lighter tuft on the chin (lineless highlight)
        hx, hy = 21.0 * math.cos(chin - 0.08), 21.0 * math.sin(chin - 0.08)
        ctx.save(); ctx.translate(hx, hy); ctx.rotate(chin - 0.08 + math.pi / 2); ctx.scale(1.0, 0.45)
        ctx.arc(0, 0, 5.5, 0, math.tau); ctx.restore()
        ctx.set_source_rgba(*kl.lerp_rgb(col, (1, 1, 1), 0.25), 0.55); ctx.fill()
    ctx.restore()
    if kind != "stubble":
        _rig_mustache(ctx, col, mx, my)


def _rig_mustache(ctx, col, mx, my):
    ctx.set_fill_rule(cairo.FILL_RULE_WINDING)
    ctx.move_to(mx - 8.5, my - 3.0)
    ctx.curve_to(mx - 5.5, my - 8.2, mx + 3.0, my - 8.2, mx + 9.5, my - 5.5)
    ctx.curve_to(mx + 4.5, my - 2.0, mx - 3.0, my - 2.4, mx - 8.5, my - 3.0)
    ctx.close_path(); ctx.set_source_rgba(*col, 0.97); ctx.fill()


def _rig_headwear(ctx, kind, col, t):
    """Hats and headgear in head-local coords, drawn last on the head."""
    d = kl.lerp_rgb(col, (0, 0, 0), 0.22)
    l = kl.lerp_rgb(col, (1, 1, 1), 0.20)
    if kind == "baseball_cap":
        g = cairo.LinearGradient(-14, -38, 14, -10)
        g.add_color_stop_rgb(0.0, *l); g.add_color_stop_rgb(1.0, *col)
        ctx.arc(-1, -11, 26.0, math.pi, 0); ctx.close_path(); ctx.set_source(g); ctx.fill()
        ctx.set_source_rgba(*d, 0.55); ctx.set_line_width(1.4)
        ctx.move_to(-1, -37); ctx.curve_to(8, -30, 12, -22, 12, -12); ctx.stroke()
        ctx.move_to(-1, -37); ctx.curve_to(-10, -30, -14, -22, -14, -12); ctx.stroke()
        ctx.arc(-1, -37, 2.6, 0, math.tau); ctx.set_source_rgb(*d); ctx.fill()
        ctx.arc(8, -22, 3.2, 0, math.tau); ctx.set_source_rgba(1, 1, 1, 0.85); ctx.fill()
        ctx.move_to(2, -15); ctx.curve_to(18, -18, 32, -15, 37, -9); ctx.curve_to(30, -6, 12, -9, 2, -10); ctx.close_path()
        ctx.set_source_rgb(*d); ctx.fill()
    elif kind == "sun_hat":
        ctx.save(); ctx.translate(-2, -17)
        ctx.save(); ctx.scale(1.0, 0.26); ctx.arc(0, 0, 44, 0, math.tau); ctx.restore()
        ctx.set_source_rgb(*d); ctx.fill()
        ctx.save(); ctx.translate(0, -1.5); ctx.scale(1.0, 0.24); ctx.arc(0, 0, 43, 0, math.tau); ctx.restore()
        ctx.set_source_rgb(*col); ctx.fill()
        g = cairo.LinearGradient(-18, -22, 16, 0)
        g.add_color_stop_rgb(0.0, *l); g.add_color_stop_rgb(1.0, *col)
        ctx.arc(0, -2, 19.5, math.pi, 0); ctx.curve_to(14, -16, -14, -16, -19.5, -2); ctx.close_path(); ctx.set_source(g); ctx.fill()
        kl.round_rect(ctx, -19.5, -8, 39, 5.5, 2.2); ctx.set_source_rgb(*kl.hex_rgb("#E0565B")); ctx.fill()
        ctx.restore()
    elif kind == "headband":
        ctx.set_source_rgb(*col); ctx.set_line_width(5.2); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(-2, 3, 25.6, math.pi * 1.28, math.pi * 1.86); ctx.stroke()
        ctx.set_source_rgba(*l, 0.55); ctx.set_line_width(1.5)
        ctx.arc(-2, 3, 24.0, math.pi * 1.30, math.pi * 1.84); ctx.stroke()
        ctx.arc(-17, -17, 4.0, 0, math.tau); ctx.set_source_rgb(*d); ctx.fill()
    elif kind == "hard_hat":
        g = cairo.LinearGradient(-14, -38, 14, -10)
        g.add_color_stop_rgb(0.0, *l); g.add_color_stop_rgb(1.0, *col)
        ctx.arc(-1, -11, 26.5, math.pi, 0); ctx.close_path(); ctx.set_source(g); ctx.fill()
        kl.round_rect(ctx, -4.5, -38, 7.5, 28, 3.4); ctx.set_source_rgb(*d); ctx.fill()
        kl.round_rect(ctx, -30, -12.5, 66, 5.5, 2.6); ctx.set_source_rgb(*d); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.30); ctx.set_line_width(2.0); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(-1, -11, 20, math.pi * 1.1, math.pi * 1.4); ctx.stroke()
    elif kind == "chef_hat":
        kl.round_rect(ctx, -23, -26, 46, 12, 4.5); ctx.set_source_rgb(*kl.lerp_rgb(col, (0.55, 0.60, 0.70), 0.18)); ctx.fill()
        for px, py, pr_ in ((-14, -34, 11), (-1, -44, 12.5), (13, -35, 11), (-2, -32, 12)):
            g = cairo.RadialGradient(px + 3, py - 3, 2, px, py, pr_)
            g.add_color_stop_rgb(0.0, *kl.lerp_rgb(col, (1, 1, 1), 0.6)); g.add_color_stop_rgb(1.0, *kl.lerp_rgb(col, (0.55, 0.60, 0.70), 0.22))
            ctx.arc(px, py, pr_, 0, math.tau); ctx.set_source(g); ctx.fill()
        kl.round_rect(ctx, -23, -26, 46, 5, 3.0); ctx.set_source_rgba(0.55, 0.60, 0.70, 0.30); ctx.fill()
    elif kind == "headphones_over_ear":
        ctx.set_source_rgb(*d); ctx.set_line_width(4.4); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(-2, -2, 27.5, math.pi * 0.98, math.pi * 1.62); ctx.stroke()
        ctx.set_source_rgba(*l, 0.5); ctx.set_line_width(1.4)
        ctx.arc(-2, -2, 28.4, math.pi * 1.08, math.pi * 1.5); ctx.stroke()
        ctx.save(); ctx.translate(-21, 3); ctx.scale(0.8, 1.0)
        ctx.arc(0, 0, 11.5, 0, math.tau); ctx.set_source_rgb(*col); ctx.fill()
        ctx.arc(1.5, 0, 7.0, 0, math.tau); ctx.set_source_rgb(*d); ctx.fill()
        ctx.arc(-3, -4, 4.0, 0, math.tau); ctx.set_source_rgba(1, 1, 1, 0.18); ctx.fill(); ctx.restore()
    elif kind == "newsboy_cap":
        g = cairo.LinearGradient(-20, -34, 20, -10)
        g.add_color_stop_rgb(0.0, *l); g.add_color_stop_rgb(1.0, *col)
        ctx.move_to(-27, -11); ctx.curve_to(-28, -30, -10, -37, 8, -33); ctx.curve_to(20, -30, 28, -20, 30, -12); ctx.close_path()
        ctx.set_source(g); ctx.fill()
        ctx.arc(-1, -36, 2.4, 0, math.tau); ctx.set_source_rgb(*d); ctx.fill()
        ctx.set_source_rgba(*d, 0.5); ctx.set_line_width(1.4)
        ctx.move_to(-1, -35); ctx.curve_to(8, -28, 14, -20, 20, -12); ctx.stroke()
        ctx.move_to(14, -14); ctx.curve_to(24, -15, 33, -12, 35, -8); ctx.curve_to(26, -7, 18, -9, 12, -10); ctx.close_path()
        ctx.set_source_rgb(*d); ctx.fill()
    elif kind == "bucket_hat":
        g = cairo.LinearGradient(-18, -34, 18, -8)
        g.add_color_stop_rgb(0.0, *l); g.add_color_stop_rgb(1.0, *col)
        ctx.move_to(-24, -12); ctx.curve_to(-24, -32, -8, -36, 2, -35); ctx.curve_to(16, -34, 24, -26, 26, -12); ctx.close_path()
        ctx.set_source(g); ctx.fill()
        ctx.save(); ctx.translate(-1, -11.5); ctx.scale(1.0, 0.22); ctx.arc(0, 0, 34, 0, math.tau); ctx.restore()
        ctx.set_source_rgb(*d); ctx.fill()
        ctx.save(); ctx.translate(-1, -13.5); ctx.scale(1.0, 0.20); ctx.arc(0, 0, 32, 0, math.tau); ctx.restore()
        ctx.set_source_rgb(*col); ctx.fill()
    elif kind == "bandana":
        ctx.move_to(-26, -9); ctx.curve_to(-24, -32, 6, -38, 24, -18); ctx.curve_to(26, -14, 25, -11, 24, -9)
        ctx.curve_to(10, -17, -12, -17, -26, -9); ctx.close_path()
        g = cairo.LinearGradient(-20, -34, 20, -10)
        g.add_color_stop_rgb(0.0, *l); g.add_color_stop_rgb(1.0, *col)
        ctx.set_source(g); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.55)
        for px, py in ((-14, -20), (-4, -25), (7, -23), (15, -17), (-20, -14)):
            ctx.arc(px, py, 1.5, 0, math.tau); ctx.fill()
        ctx.save(); ctx.translate(-27, -9); ctx.rotate(0.5 + math.sin(t * 3.0) * 0.08)
        ctx.move_to(0, 0); ctx.line_to(-12, 5); ctx.line_to(-7, -3); ctx.close_path(); ctx.set_source_rgb(*d); ctx.fill(); ctx.restore()


def _rig_torso_accessory(ctx, kind, col, cx_f, tw_half, is_profile, t):
    """Chest/back accessories in torso-local coords; callers clip to the torso where needed."""
    d = kl.lerp_rgb(col, (0, 0, 0), 0.22)
    l = kl.lerp_rgb(col, (1, 1, 1), 0.2)
    ctx.save()
    kl.round_rect(ctx, -tw_half, -60, tw_half * 2.0, 64, 17); ctx.clip()
    if kind == "lanyard_badge":
        ctx.set_source_rgb(*col)
        ctx.move_to(cx_f - 7, -60); ctx.line_to(cx_f + 1, -31); ctx.line_to(cx_f + 3.2, -31); ctx.line_to(cx_f - 3.5, -60); ctx.close_path(); ctx.fill()
        ctx.move_to(cx_f + 7, -60); ctx.line_to(cx_f + 1.6, -31); ctx.line_to(cx_f - 0.6, -31); ctx.line_to(cx_f + 3.5, -60); ctx.close_path(); ctx.fill()
        kl.round_rect(ctx, cx_f - 5, -32, 10, 13, 2.2); ctx.set_source_rgb(0.97, 0.97, 0.99); ctx.fill()
        kl.round_rect(ctx, cx_f - 5, -32, 10, 4, 2.0); ctx.set_source_rgb(*d); ctx.fill()
        ctx.arc(cx_f, -25, 2.1, 0, math.tau); ctx.set_source_rgb(*l); ctx.fill()
    elif kind == "backpack_straps":
        for sx_ in ((cx_f - 11.5, 5.0), (cx_f + 4.5, 5.0)) if not is_profile else ((cx_f - 10.5, 5.5),):
            g = cairo.LinearGradient(sx_[0], 0, sx_[0] + sx_[1], 0)
            g.add_color_stop_rgb(0.0, *l); g.add_color_stop_rgb(1.0, *d)
            kl.round_rect(ctx, sx_[0], -62, sx_[1], 50, 2.2); ctx.set_source(g); ctx.fill()
            kl.round_rect(ctx, sx_[0] - 0.5, -26, sx_[1] + 1, 4.2, 1.2); ctx.set_source_rgb(0.85, 0.87, 0.92); ctx.fill()
    elif kind == "stethoscope":
        ctx.set_source_rgb(*col); ctx.set_line_width(2.4); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(cx_f - 8, -61); ctx.curve_to(cx_f - 10, -42, cx_f - 3, -30, cx_f + 1, -30); ctx.stroke()
        ctx.move_to(cx_f + 9, -61); ctx.curve_to(cx_f + 10, -42, cx_f + 5, -30, cx_f + 1, -30); ctx.stroke()
        ctx.arc(cx_f + 1, -27.5, 4.0, 0, math.tau); ctx.set_source_rgb(0.80, 0.84, 0.90); ctx.fill()
        ctx.arc(cx_f + 0.2, -28.3, 1.6, 0, math.tau); ctx.set_source_rgba(1, 1, 1, 0.7); ctx.fill()
    elif kind == "crossbody_bag":
        ctx.set_source_rgb(*d)
        ctx.move_to(cx_f - 12, -60); ctx.line_to(cx_f - 6, -60); ctx.line_to(cx_f + 17, -4); ctx.line_to(cx_f + 11, -4); ctx.close_path(); ctx.fill()
        ctx.set_source_rgba(*l, 0.35); ctx.set_line_width(1.2)
        ctx.move_to(cx_f - 9, -58); ctx.line_to(cx_f + 14, -6); ctx.stroke()
    ctx.restore()
    if kind == "crossbody_bag":
        g = cairo.LinearGradient(cx_f + 6, -22, cx_f + 20, 0)
        g.add_color_stop_rgb(0.0, *col); g.add_color_stop_rgb(1.0, *d)
        kl.round_rect(ctx, cx_f + 4, -18, 17, 18, 4.0); ctx.set_source(g); ctx.fill()
        ctx.move_to(cx_f + 4, -12); ctx.curve_to(cx_f + 9, -9, cx_f + 16, -9, cx_f + 21, -12); ctx.line_to(cx_f + 21, -18); ctx.line_to(cx_f + 4, -18); ctx.close_path()
        ctx.set_source_rgb(*d); ctx.fill()
        ctx.arc(cx_f + 12.5, -11, 1.8, 0, math.tau); ctx.set_source_rgb(*kl.hex_rgb("#F5B841")); ctx.fill()
    elif kind == "backpack_straps" and is_profile:
        g = cairo.LinearGradient(-tw_half - 11, -48, -tw_half, -20)
        g.add_color_stop_rgb(0.0, *d); g.add_color_stop_rgb(1.0, *col)
        kl.round_rect(ctx, -tw_half - 10, -52, 15, 40, 6.5); ctx.set_source(g); ctx.fill()
        kl.round_rect(ctx, -tw_half - 7.5, -30, 9, 11, 3.0); ctx.set_source_rgb(*d); ctx.fill()


def _rig_outfit_detail(ctx, outfit, shirt, dark, cuff, pants, cx_f, tw_half, is_profile):
    """Torso-local outfit detail; the caller has already clipped to the torso capsule."""
    white = (0.97, 0.97, 0.99)
    if outfit == "lab_coat":
        ctx.set_source_rgb(*kl.lerp_rgb(cuff, (1, 1, 1), 0.25)); ctx.rectangle(cx_f - 5, -60, 10, 60); ctx.fill()
        ctx.move_to(cx_f - 9, -60); ctx.line_to(cx_f - 1, -30); ctx.line_to(cx_f - 5, -60); ctx.close_path(); ctx.set_source_rgb(*dark); ctx.fill()
        ctx.move_to(cx_f + 11, -60); ctx.line_to(cx_f + 3, -30); ctx.line_to(cx_f + 7, -60); ctx.close_path(); ctx.fill()
        kl.round_rect(ctx, cx_f + 7, -32, 9, 11, 2.0); ctx.set_source_rgba(0, 0, 0, 0.10); ctx.fill()
        ctx.set_source_rgb(*kl.hex_rgb("#38BDF8")); ctx.rectangle(cx_f + 10, -35, 1.8, 6); ctx.fill()
    elif outfit == "kurta":
        ctx.set_source_rgb(*cuff); kl.round_rect(ctx, cx_f - 9, -62, 18, 7, 3.0); ctx.fill()
        ctx.set_source_rgba(1, 0.96, 0.85, 0.85); ctx.set_line_width(2.0)
        ctx.move_to(cx_f, -56); ctx.line_to(cx_f, -22); ctx.stroke()
        ctx.set_source_rgb(*kl.hex_rgb("#F5D58A"))
        for by_ in (-48, -40, -32):
            ctx.arc(cx_f, by_, 1.7, 0, math.tau); ctx.fill()
        ctx.set_source_rgba(1, 0.96, 0.85, 0.5); ctx.rectangle(-tw_half - 1, -9, tw_half * 2.0 + 2, 3.0); ctx.fill()
    elif outfit == "raincoat":
        ctx.set_source_rgba(0, 0, 0, 0.14); kl.round_rect(ctx, cx_f - 10, -62, 20, 12, 5); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.45); ctx.set_line_width(1.8)
        ctx.move_to(cx_f, -52); ctx.line_to(cx_f, 2); ctx.stroke()
        ctx.set_source_rgb(*cuff)
        for by_ in (-40, -26, -12):
            kl.round_rect(ctx, cx_f + 1.5, by_, 8, 3.4, 1.6); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.20); ctx.set_line_width(2.4); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(cx_f + 12, -50); ctx.line_to(cx_f + 6, -22); ctx.stroke()
    elif outfit == "overalls":
        ctx.set_source_rgb(*pants)
        kl.round_rect(ctx, cx_f - 12, -42, 24, 48, 4); ctx.fill()
        ctx.rectangle(cx_f - 12, -62, 4.5, 22); ctx.fill()
        ctx.rectangle(cx_f + 7.5, -62, 4.5, 22); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.12); kl.round_rect(ctx, cx_f - 12, -42, 24, 8, 3); ctx.fill()
        ctx.set_source_rgb(*kl.hex_rgb("#F5B841"))
        ctx.arc(cx_f - 10, -40, 1.7, 0, math.tau); ctx.arc(cx_f + 10, -40, 1.7, 0, math.tau); ctx.fill()
        ctx.set_source_rgba(0, 0, 0, 0.14); kl.round_rect(ctx, cx_f - 6, -30, 12, 9, 2.5); ctx.fill()
    elif outfit == "jersey":
        ctx.set_source_rgb(*cuff)
        ctx.move_to(cx_f - 8, -60); ctx.line_to(cx_f + 1, -45); ctx.line_to(cx_f + 10, -60); ctx.line_to(cx_f + 6.5, -60); ctx.line_to(cx_f + 1, -50.5); ctx.line_to(cx_f - 4.5, -60); ctx.close_path(); ctx.fill()
        ctx.rectangle(-tw_half - 1, -9, tw_half * 2.0 + 2, 4.0); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.55)
        ctx.rectangle(cx_f - 5, -40, 3.2, 14); ctx.rectangle(cx_f - 1.5, -40, 7, 3.2); ctx.rectangle(cx_f + 3.4, -40, 3.2, 14); ctx.rectangle(cx_f - 1.5, -29.5, 7, 3.2); ctx.fill()
    elif outfit == "varsity_jacket":
        ctx.set_source_rgb(*cuff); ctx.rectangle(-tw_half - 1, -60, tw_half * 2.0 + 2, 6); ctx.fill()
        ctx.rectangle(-tw_half - 1, -5, tw_half * 2.0 + 2, 9); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.6); ctx.set_line_width(1.8)
        ctx.move_to(cx_f, -54); ctx.line_to(cx_f, -5); ctx.stroke()
        ctx.set_source_rgb(*white)
        for by_ in (-44, -34, -24, -14):
            ctx.arc(cx_f + 4.5, by_, 1.6, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(*kl.hex_rgb("#F5B841")); ctx.arc(cx_f + 11, -38, 5.5, 0, math.tau); ctx.fill()
        ctx.set_source_rgba(0, 0, 0, 0.18); ctx.arc(cx_f + 11, -38, 2.4, 0, math.tau); ctx.fill()
    elif outfit == "polo":
        ctx.move_to(cx_f - 9, -62); ctx.line_to(cx_f - 1, -50); ctx.line_to(cx_f + 1, -58); ctx.close_path(); ctx.set_source_rgb(*kl.lerp_rgb(shirt, (1, 1, 1), 0.22)); ctx.fill()
        ctx.move_to(cx_f + 11, -62); ctx.line_to(cx_f + 3, -50); ctx.line_to(cx_f + 1, -58); ctx.close_path(); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.55); ctx.set_line_width(1.8)
        ctx.move_to(cx_f + 1, -52); ctx.line_to(cx_f + 1, -38); ctx.stroke()
        ctx.set_source_rgb(*dark); ctx.arc(cx_f + 1, -47, 1.3, 0, math.tau); ctx.arc(cx_f + 1, -41, 1.3, 0, math.tau); ctx.fill()
    elif outfit == "puffer_vest":
        ctx.set_source_rgb(*dark); ctx.rectangle(-tw_half - 1, -60, tw_half * 2.0 + 2, 5); ctx.fill()
        ctx.set_source_rgba(0, 0, 0, 0.12)
        for sy_ in (-46, -35, -24, -13, -2):
            ctx.rectangle(-tw_half - 1, sy_, tw_half * 2.0 + 2, 1.6); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.16)
        for sy_ in (-48, -37, -26, -15):
            ctx.rectangle(-tw_half - 1, sy_, tw_half * 2.0 + 2, 1.4); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.5); ctx.set_line_width(1.8)
        ctx.move_to(cx_f, -56); ctx.line_to(cx_f, 2); ctx.stroke()
    elif outfit == "chef_coat":
        ctx.set_source_rgb(*white); ctx.move_to(cx_f - 8, -60); ctx.line_to(cx_f + 6, -8); ctx.line_to(cx_f + 14, -8); ctx.line_to(cx_f + 10, -60); ctx.close_path(); ctx.fill()
        ctx.set_source_rgba(0, 0, 0, 0.10); ctx.set_line_width(1.6)
        ctx.move_to(cx_f - 8, -60); ctx.line_to(cx_f + 6, -8); ctx.stroke()
        ctx.set_source_rgb(*cuff)
        for by_, bx_ in ((-46, -2.5), (-36, 0.2), (-26, 2.9), (-16, 5.6)):
            ctx.arc(cx_f + bx_ + 1, by_, 2.0, 0, math.tau); ctx.arc(cx_f + bx_ + 8, by_, 2.0, 0, math.tau); ctx.fill()
    elif outfit == "scrubs":
        ctx.move_to(cx_f - 8, -60); ctx.line_to(cx_f + 1, -42); ctx.line_to(cx_f + 10, -60); ctx.close_path(); ctx.set_source_rgb(*kl.lerp_rgb(cuff, (1, 1, 1), 0.35)); ctx.fill()
        kl.round_rect(ctx, cx_f + 6, -30, 10, 11, 2.4); ctx.set_source_rgba(0, 0, 0, 0.13); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.45); ctx.set_line_width(1.5)
        ctx.move_to(cx_f + 6, -30); ctx.line_to(cx_f + 16, -30); ctx.stroke()


def draw_studio_character(
    ctx, cx, ground_y, role, action, expr, t, beat,
    facing=1, scale=1.0, mouth_open=0.0, seated=False,
    lean_deg=0.0, hop_y=0.0, rim_col=(1.0, 0.85, 0.55),
    eye_dx=0.0, eye_dy=0.0, prop_fn=None, custom_preset=None, walk_phase=None, squash_x=1.0, squash_y=1.0, vel_x=0.0, torso_stain=0.0, light_dir_x=0.0, front_view=False, eyelid=0.0, head_nod=0.0, wind_gust=0.0, dark_bg=0.0, smile_val=None, brow_val=None, turn_scale=1.0, force_blink=False, walk_blend=1.0, exhale_drop=0.0, ambient_tint=None, ambient_mix=0.0, smear_vx=0.0, arm_angles=None, sip_prog=0.0, active_listen=0.0, mouth_vowel=0, build="average", back_view=False, rear_reach_side=0, rear_reach_u=0.0, rear_reach_dx=0.0, rear_reach_dy=0.0, footwear="shoes", mask_col=None, pose=None, medium="ground"
):
    """
    Studio Interior Acting Character Rig (v3):
    - Origin locked strictly at (cx, ground_y - hop_y) so soles ALWAYS plant flat at ground_y (y = 0.0)!
    - Supports kneeling without shifting feet below the floor (lowers hip_y instead of ground_y).
    """
    pr = custom_preset or CAST_PRESETS.get(role, CAST_PRESETS["child"])
    shirt = kl.hex_rgb(pr["shirt"])
    dark = kl.hex_rgb(pr["dark"])
    cuff = kl.hex_rgb(pr["cuff"])
    hair = kl.hex_rgb(pr["hair"])
    hair_style = pr["hair_style"]
    pants = kl.hex_rgb(pr["pants"])
    shoe = kl.hex_rgb(pr["shoe"])
    skin = kl.hex_rgb(pr["skin"])
    skin_shade = kl.hex_rgb(pr["skin_shade"])
    if ambient_tint is not None and ambient_mix > 0.01:
        am = kl.clamp(ambient_mix, 0.0, 0.35)
        shirt = kl.lerp_rgb(shirt, ambient_tint, am)
        dark = kl.lerp_rgb(dark, ambient_tint, am)
        pants = kl.lerp_rgb(pants, ambient_tint, am * 0.8)
        # v14.27 Warm Living Skin Protection Law: NEVER turn human skin grey/blue/zombie under night lighting!
        skin = kl.lerp_rgb(skin, ambient_tint, am * 0.12)
        skin_shade = kl.lerp_rgb(skin_shade, ambient_tint, am * 0.16)
        skin = (min(1.0, skin[0] + 0.025), skin[1], max(0.0, skin[2] - 0.015))
        skin_shade = (min(1.0, skin_shade[0] + 0.020), skin_shade[1], max(0.0, skin_shade[2] - 0.012))
    outfit = pr.get("outfit", "knit")
    if pr.get("headwear") in HEADWEAR_ALIASES and pr.get("accessory", "none") == "none":
        pr = dict(pr, accessory=HEADWEAR_ALIASES[pr["headwear"]],
                  acc_color=pr.get("headwear_color", pr.get("acc_color", "#F8FAFC")))

    # v15.2 DEDICATED TRUE REAR-VIEW ANATOMY (back_view=True):
    # Symmetrical rear-facing heels, natural left/right shoulders & arms, clean back torso, wind-swept back hair!
    if back_view:
        ctx.save()
        ctx.translate(cx, ground_y)
        ctx.scale(scale, scale)
        # Soft grounded shadow
        ctx.save(); ctx.translate(0, 2); ctx.scale(1.0, 0.25)
        ctx.arc(0, 0, 29, 0, math.tau); ctx.set_source_rgba(0.04, 0.05, 0.10, 0.24); ctx.fill(); ctx.restore()

        breathe_b = math.sin(t * 2.2 + (0.0 if facing > 0 else 1.2)) * 1.1
        lean_rad = math.radians(lean_deg * 0.45)
        # Rear legs & forward-facing heels (tampak tumit belakang — ZERO sideways crab shoes!)
        leg_sep = 10.5
        for side in (-1, 1):
            lx = side * leg_sep
            # Pants leg
            ctx.set_source_rgb(*pants)
            kl.round_rect(ctx, lx - 6.8, -56, 13.6, 48, 6.0); ctx.fill()
            # Subtle inner leg shading
            ctx.set_source_rgba(0.0, 0.0, 0.0, 0.14)
            kl.round_rect(ctx, lx - (1.0 if side < 0 else 6.8), -56, 6.8, 48, 4.0); ctx.fill()
            # Rear heel of shoe (rounded back heel + crisp sole!)
            ctx.set_source_rgb(*shoe)
            kl.round_rect(ctx, lx - 7.8, -11, 15.6, 11.5, 5.2); ctx.fill()
            ctx.set_source_rgb(0.95, 0.96, 0.98)
            kl.round_rect(ctx, lx - 8.2, -3.2, 16.4, 3.6, 1.8); ctx.fill()

        # Upper body with subtle breathing & exhale drop
        ctx.save()
        ctx.translate(0, -52 + breathe_b * 0.5 + exhale_drop * 0.65)
        ctx.rotate(lean_rad)
        tw_b = 22.5 * (0.94 if build == "slim" else (1.08 if build == "broad" else 1.0))

        # Symmetrical left & right rear arms (with optional heartfelt shoulder-touch reach!)
        sh_y = -50.0
        for side in (-1, 1):
            sx = side * (tw_b - 1.5)
            spread = 0.16 if (abs(lean_deg) > 2.0) else 0.08
            ang = side * (spread + math.sin(t * 1.4 + side) * 0.025)
            arm_len = 40.0
            ex = sx + math.sin(ang) * (arm_len * 0.55)
            ey = sh_y + math.cos(ang) * (arm_len * 0.55)
            hx = ex + math.sin(ang * 0.5) * (arm_len * 0.45)
            hy = ey + math.cos(ang * 0.5) * (arm_len * 0.45)
            # If this arm is gently reaching out to comfort a companion's shoulder, blend smoothly!
            if rear_reach_side == side and rear_reach_u > 0.01:
                ru = kl.clamp(rear_reach_u, 0.0, 1.0)
                ru = ru * ru * (3.0 - 2.0 * ru)
                tx_r = rear_reach_dx / max(0.1, scale)
                ty_r = sh_y + (rear_reach_dy / max(0.1, scale))
                # Gentle arched elbow midpoint
                ex_t = (sx + tx_r) * 0.52
                ey_t = max(sh_y + 10.0, (sh_y + ty_r) * 0.5 + 14.0)
                ex = ex + (ex_t - ex) * ru
                ey = ey + (ey_t - ey) * ru
                hx = hx + (tx_r - hx) * ru
                hy = hy + (ty_r - hy) * ru
            ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
            ctx.set_source_rgb(*kl.lerp_rgb(shirt, (0, 0, 0), 0.10 if side < 0 else 0.06))
            ctx.set_line_width(11.5)
            ctx.move_to(sx, sh_y + 3); ctx.line_to(ex, ey); ctx.line_to(hx, hy); ctx.stroke()
            # Cuff
            dx_c, dy_c = hx - ex, hy - ey
            dl_c = max(1e-4, math.hypot(dx_c, dy_c))
            ctx.set_source_rgb(*cuff); ctx.set_line_width(11.8)
            ctx.move_to(hx - (dx_c / dl_c) * 4.2, hy - (dy_c / dl_c) * 4.2); ctx.line_to(hx, hy); ctx.stroke()
            # Warm hand resting softly on shoulder (or hanging naturally)
            ctx.set_source_rgb(*skin)
            if rear_reach_side == side and rear_reach_u > 0.35:
                ctx.save(); ctx.translate(hx, hy); ctx.scale(1.25, 0.85)
                ctx.arc(0, 0, 5.2, 0, math.tau); ctx.fill(); ctx.restore()
            else:
                ctx.set_source_rgb(*skin_shade); ctx.arc(hx, hy + 3.5, 4.4, 0, math.tau); ctx.fill()

        # Clean back of torso (sweater / blazer / jacket — ZERO front buttons/tie!)
        tg = cairo.LinearGradient(-tw_b, -58, tw_b, -58)
        tg.add_color_stop_rgb(0.0, *kl.lerp_rgb(shirt, (0, 0, 0), 0.12))
        tg.add_color_stop_rgb(0.5, *shirt)
        tg.add_color_stop_rgb(1.0, *kl.lerp_rgb(shirt, (0, 0, 0), 0.08))
        ctx.set_source(tg)
        kl.round_rect(ctx, -tw_b, -58, tw_b * 2.0, 62, 16.0); ctx.fill()
        # Subtle back center seam & warm top shoulder rim
        ctx.set_source_rgba(0.0, 0.0, 0.0, 0.12); ctx.set_line_width(1.8)
        ctx.move_to(0, -54); ctx.line_to(0, -4); ctx.stroke()
        ctx.set_source_rgba(*rim_col, 0.34); ctx.set_line_width(2.4)
        ctx.arc(0, -42, tw_b - 1.5, math.pi * 1.15, math.pi * 1.85); ctx.stroke()

        # Optional scarf collar wrapped cleanly around back of neck
        if outfit == "scarf_sweater" or pr.get("scarf"):
            sc_col = kl.hex_rgb(pr.get("scarf", "#F59E0B"))
            kl.round_rect(ctx, -tw_b + 3, -61, (tw_b - 3) * 2.0, 10, 5); ctx.set_source_rgb(*sc_col); ctx.fill()

        # Back of neck (firmly anchored!)
        kl.round_rect(ctx, -6.5, -73, 13.0, 17.0, 5.0)
        ctx.set_source_rgb(*skin_shade); ctx.fill()

        # Back of head + flowing wind-swept hair (ZERO stray 3/4 lines or bumps!)
        ctx.save()
        ctx.translate(0, -86 + breathe_b * 0.35)
        ctx.rotate(head_nod * 0.6)
        sway_h = wind_gust * 10.0 + math.sin(t * 2.6 + (0.0 if facing > 0 else 1.4)) * (1.5 + abs(wind_gust) * 3.0)
        glance_x = kl.clamp(eye_dx, -1.0, 1.0) * 3.0
        # Base scalp/hair sphere
        ctx.set_source_rgb(*hair)
        ctx.arc(glance_x * 0.3, -1.5, 25.8, 0, math.tau); ctx.fill()
        # Subtle symmetrical ears peeking slightly from back of head
        for side in (-1, 1):
            ctx.set_source_rgb(*skin_shade)
            ctx.arc(side * 24.5, 3.0, 3.8, 0, math.tau); ctx.fill()
        # Re-fill hair crown over upper ears cleanly
        ctx.set_source_rgb(*hair)
        ctx.arc(glance_x * 0.3, -2.0, 25.6, math.pi * 0.92, math.pi * 2.08); ctx.close_path(); ctx.fill()
        # Flowing wind-swept back hair for long/bob/wavy styles
        if hair_style in ("wavy_long", "bob", "ponytail", "bun") or hair_style in LONG_NEW_HAIR:
            ctx.set_source_rgb(*hair)
            ctx.move_to(-23, -2)
            ctx.curve_to(-26 + sway_h * 0.35, 18, -16 + sway_h * 0.95, 34, 2 + sway_h * 0.9, 32)
            ctx.curve_to(18 + sway_h * 0.5, 30, 26 + sway_h * 0.25, 16, 23, -2)
            ctx.close_path(); ctx.fill()
            # Subtle flowing hair highlight ribbon
            ctx.set_source_rgba(1.0, 0.96, 0.90, 0.14); ctx.set_line_width(2.2); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(-10, -14); ctx.curve_to(-8 + sway_h * 0.25, 4, -2 + sway_h * 0.6, 18, 4 + sway_h * 0.7, 24); ctx.stroke()
        else:
            # Clean rounded nape hair cut for short styles (zero asymmetric notch!)
            ctx.set_source_rgb(*hair)
            kl.round_rect(ctx, -23.5, -10, 47.0, 26.0, 14.0); ctx.fill()
        # Warm sunrise rim-light arc on crown
        ctx.set_source_rgba(*rim_col, 0.36); ctx.set_line_width(2.6); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(0, -3.5, 22.8, math.pi * 1.15, math.pi * 1.85); ctx.stroke()
        ctx.restore()
        ctx.restore()
        ctx.restore()
        return

    talking = mouth_open > 0.04
    # v16.7.0 Seated Grounding Lock: hips & legs NEVER float or sway horizontally on chairs!
    breathe = math.sin(t * 2.1 + (0.0 if role == "child" else 1.3)) * (0.95 if seated else 1.6)
    talk_bob = mouth_open * (1.8 if seated else 3.0)
    hunch_drop = (10.0 if action in ("hunch_hide", "recoil") else 0.0) + exhale_drop * (3.2 if seated else 6.0)
    idle_shift = 0.0 if seated else ((math.sin(t * 1.45) * 1.8) if action in ("neutral", "chest_relief") else 0.0)
    if seated:
        hop_y = 0.0

    # v16.7.0 Action-pose rig: `pose` (action_pose_solver.Pose) drives legs/arms/lean/head from explicit joints (swim, climb,
    # dig...). Seated lock stays absolute; medium != "ground" drops the floor shadow (nothing to stand on).
    pose_on = pose is not None and not seated
    medium_eff = medium if medium != "ground" else (getattr(pose, "medium", "ground") if pose_on else "ground")
    pose_hip_x = pose.hip[0] if pose_on else 0.0

    # Directional light-aware ground shadow + tight contact shadow (stays planted on ground_y even during leaps!)
    if not seated and medium_eff == "ground":
        h_atten = kl.clamp(1.0 - hop_y / 140.0, 0.25, 1.0)
        base_rx = (48.0 if action == "kneel_comfort" else (30.0 if action in ("walk", "walk_hold", "leap") else 34.0)) * scale
        if abs(light_dir_x) > 0.05:
            ctx.save()
            cast_dx = -light_dir_x * (18.0 + hop_y * 0.22) * scale
            cast_rx = base_rx * (1.18 + abs(light_dir_x) * 0.35) * (0.75 + 0.25 * h_atten)
            ctx.translate(cx + cast_dx, ground_y + 2.0)
            ctx.scale(1.0, 0.17)
            ctx.arc(0, 0, cast_rx, 0, math.tau)
            ctx.set_source_rgba(0.03, 0.02, 0.08, 0.26 * h_atten)
            ctx.fill()
            ctx.restore()
        ctx.save()
        sh_cx = cx - (6.0 * facing * scale if action == "kneel_comfort" else 0.0) - light_dir_x * 4.5 * scale
        sh_rx = base_rx * (0.72 + 0.28 * h_atten)
        ctx.translate(sh_cx, ground_y + 1.0)
        ctx.scale(1.0, 0.19)
        ctx.arc(0, 0, sh_rx, 0, math.tau)
        ctx.set_source_rgba(0.03, 0.02, 0.07, 0.42 * h_atten)
        ctx.fill()
        ctx.restore()

    if abs(smear_vx) > 120.0:
        # Subtle 1-frame directional smear silhouette behind fast motion!
        ctx.save()
        sm_dx = -kl.clamp(smear_vx * 0.055, -22.0, 22.0)
        ctx.translate(cx + sm_dx, ground_y - hop_y - 75.0 * scale)
        ctx.set_source_rgba(*shirt, 0.22)
        kl.round_rect(ctx, -20 * scale, -55 * scale, 40 * scale, 95 * scale, 18 * scale); ctx.fill()
        ctx.restore()

    ctx.save()
    ctx.translate(cx + idle_shift, ground_y - hop_y)
    eff_turn = 1.0 if abs(turn_scale) < 0.92 else abs(turn_scale)  # v14.13 Anti-Pancake Engine Guard!
    _bmap = {"slim": (0.91, 1.02), "average": (1.0, 1.0), "broad": (1.10, 1.01), "tall": (0.97, 1.08), "petite": (0.93, 0.91)}
    bx_m, by_m = _bmap.get(build, (1.0, 1.0))
    ctx.scale(facing * scale * squash_x * eff_turn * bx_m, scale * squash_y * by_m)

    # EXACT FLOOR-PLANTED LEGS (ay = -7.0 -> sole bottom rests flat at y = 0.0!)
    if pose_on:
        # Joint-explicit legs (swim/climb/dig): back leg darker & first, flippers follow the shin direction.
        hip_y = pose.hip[1]
        fl_off = 0.14 if footwear == "flippers" else 0.0
        draw_clean_leg(ctx, *pose.hip_b, *pose.knee_b, *pose.ankle_b, kl.lerp_rgb(pants, (0, 0, 0), 0.24), kl.lerp_rgb(shoe, (0, 0, 0), 0.16), shoe_angle=math.radians(pose.foot_b_deg) - fl_off, footwear=footwear)
        draw_clean_leg(ctx, *pose.hip_f, *pose.knee_f, *pose.ankle_f, pants, shoe, shoe_angle=math.radians(pose.foot_f_deg) - fl_off, footwear=footwear)
    elif not seated:
        if action in ("walk", "walk_hold", "run") or (walk_phase is not None and walk_blend > 0.02 and action not in ("leap", "kneel")):
            wp_rad = walk_phase if walk_phase is not None else (t * 8.5)
            # Natural vertical walk bounce (contact low -> passing high)
            wb = kl.clamp(walk_blend, 0.0, 1.0)
            walk_bounce = abs(math.cos(wp_rad)) * 4.0 * wb
            hip_y = -62.0 - walk_bounce
            ph_b = wp_rad + math.pi
            ax_b = kl.lerp(-6.5, math.sin(ph_b) * 19.0, wb)
            lift_b = max(0.0, math.cos(ph_b)) * 9.0 * wb
            kx_b = (-2.0 + ax_b) * 0.5 + 7.5 + max(0.0, math.cos(ph_b)) * 5.5
            ky_b = (hip_y - 7.0 - lift_b) * 0.5 - max(0.0, math.cos(ph_b)) * 4.0
            draw_clean_leg(ctx, -2.0, hip_y, kx_b, ky_b, ax_b, -7.0 - lift_b, kl.lerp_rgb(pants, (0, 0, 0), 0.22), kl.lerp_rgb(shoe, (0, 0, 0), 0.15), shoe_angle=-max(0.0, math.cos(ph_b)) * 0.18, footwear=footwear)
            # Front leg (phase wp_rad) — clean forward knee bend & foot roll!
            ph_f = wp_rad
            ax_f = kl.lerp(7.0, math.sin(ph_f) * 19.0, wb)
            lift_f = max(0.0, math.cos(ph_f)) * 9.0 * wb
            kx_f = (2.0 + ax_f) * 0.5 + 7.5 + max(0.0, math.cos(ph_f)) * 5.5
            ky_f = (hip_y - 7.0 - lift_f) * 0.5 - max(0.0, math.cos(ph_f)) * 4.0
            draw_clean_leg(ctx, 2.0, hip_y, kx_f, ky_f, ax_f, -7.0 - lift_f, pants, shoe, shoe_angle=-max(0.0, math.cos(ph_f)) * 0.18, footwear=footwear)
        elif action == "leap":
            # Dynamic athletic mid-air leap pose: front knee tucked high forward, rear leg extended back!
            hip_y = -66.0
            draw_clean_leg(ctx, -4.0, hip_y, -18.0, -34.0, -32.0, -14.0, kl.lerp_rgb(pants, (0, 0, 0), 0.22), kl.lerp_rgb(shoe, (0, 0, 0), 0.15), shoe_angle=0.45, footwear=footwear)
            draw_clean_leg(ctx, 5.0, hip_y, 24.0, -44.0, 16.0, -18.0, pants, shoe, shoe_angle=-0.35, footwear=footwear)
        elif action == "kneel_comfort":
            # TRUE FLOOR-PLANTED KNEEL: lower hip_y ONLY, back knee + shin rest on floor with toe planted, front foot flat!
            hip_y = -40.0
            # Back leg: thigh to knee (-14, -6.5), shin to ankle (-34, -8.5), toe-planted shoe
            draw_clean_leg(ctx, -6, hip_y, -14, -6.5, -34, -8.5, kl.lerp_rgb(pants, (0, 0, 0), 0.18), shoe, draw_shoe=False, footwear=footwear)
            # Draw toe-planted kneeling back shoe cleanly resting on ball of foot at y = 0.0
            ctx.save()
            ctx.translate(-35, -7.5)
            ctx.rotate(1.18)  # Toe down on floor, sole facing backward-up
            ctx.move_to(-6, -4.5); ctx.line_to(7, -4.5); ctx.curve_to(13, -4.5, 14, 1.0, 13, 2.5); ctx.line_to(-7, 2.5); ctx.close_path()
            ctx.set_source_rgb(*shoe); ctx.fill()
            kl.round_rect(ctx, -7.5, 1.5, 21, 3.0, 1.5)
            ctx.set_source_rgb(0.95, 0.96, 0.98); ctx.fill()
            ctx.restore()
            # Front leg: knee forward at (21, -32), foot planted FLAT on floor at (19, -7.0)!
            draw_clean_leg(ctx, 6, hip_y, 21, -32.0, 19, -7.0, pants, shoe, draw_shoe=True, shoe_angle=0.0, footwear=footwear)
        else:
            hip_y = -62.0
            if action == "carry_heavy":
                hip_y = -58.0
                draw_clean_leg(ctx, -6.5, hip_y, -2.0, -30.0, -7.5, -7.0, kl.lerp_rgb(pants, (0, 0, 0), 0.24), kl.lerp_rgb(shoe, (0, 0, 0), 0.16), footwear=footwear)
                draw_clean_leg(ctx, 6.0, hip_y, 12.5, -30.0, 8.0, -7.0, pants, shoe, footwear=footwear)
            elif front_view:
                stance = 10.0 if action == "recoil" else 8.5
                draw_clean_leg(ctx, -stance, hip_y, -stance + 0.5, hip_y * 0.5, -stance, -7.0, kl.lerp_rgb(pants, (0, 0, 0), 0.15), shoe, footwear=footwear)
                draw_clean_leg(ctx, stance, hip_y, stance + 0.5, hip_y * 0.5, stance, -7.0, pants, shoe, footwear=footwear)
            else:
                # Natural 3/4 side-profile staggered stance: rear leg darker & slightly back, front leg forward!
                st_b = -9.5 if action == "recoil" else -6.5
                st_f = 9.0 if action == "recoil" else 7.0
                draw_clean_leg(ctx, st_b + 1.5, hip_y, st_b + 3.0, hip_y * 0.5, st_b, -7.0, kl.lerp_rgb(pants, (0, 0, 0), 0.24), kl.lerp_rgb(shoe, (0, 0, 0), 0.16), footwear=footwear)
                draw_clean_leg(ctx, st_f - 1.5, hip_y, st_f + 2.5, hip_y * 0.5, st_f, -7.0, pants, shoe, footwear=footwear)
    else:
        # v9.0 Proper 2-Leg Seated Posture: hip rests on chair seat (-52), thighs forward, calves vertical to flat soles at y=0.0!
        hip_y = -52.0
        draw_clean_leg(ctx, 2.0, hip_y, 26.0, hip_y + 4.0, 29.0, -7.0, kl.lerp_rgb(pants, (0, 0, 0), 0.24), kl.lerp_rgb(shoe, (0, 0, 0), 0.16), draw_shoe=True, footwear=footwear)
        draw_clean_leg(ctx, -3.0, hip_y + 1.0, 20.0, hip_y + 5.0, 21.0, -7.0, pants, shoe, draw_shoe=True, footwear=footwear)

    # TORSO + ARMS + HEAD
    ctx.save()
    ctx.translate(pose_hip_x, hip_y if seated else (hip_y + hunch_drop * 0.35))
    listen_lean = active_listen * 4.5
    body_lean = lean_deg + listen_lean + (8 if action == "kneel_comfort" else 0) + (12 if action == "hunch_hide" else 0) - (8 if action == "recoil" else 0)
    if pose_on:
        body_lean += pose.torso_lean_deg
        pose_cos, pose_sin = math.cos(math.radians(body_lean)), math.sin(math.radians(body_lean))
        pose_ty = hip_y + hunch_drop * 0.35
        # rig-local joint -> torso frame (arms are drawn inside the rotated torso transform)
        to_torso = lambda p: ((p[0] - pose_hip_x) * pose_cos + (p[1] - pose_ty) * pose_sin, -(p[0] - pose_hip_x) * pose_sin + (p[1] - pose_ty) * pose_cos)
    ctx.rotate(math.radians(body_lean))

    sh_y = -50 + breathe * 0.45 + (hunch_drop * 0.28 if seated else 0.0)

    if action == "hide_behind" and prop_fn:
        prop_fn(ctx, -36, -24, 0.32, 0.84 / scale, facing)

    back_sleeve = kl.lerp_rgb(dark, (0, 0, 0), 0.12)
    if pose_on:
        draw_clean_arm(ctx, *to_torso(pose.shoulder_b), *to_torso(pose.elbow_b), *to_torso(pose.hand_b), back_sleeve, cuff, skin, skin_shade, gesture=pose.gesture_b)
    elif arm_angles is not None:
        draw_rigid_arm(ctx, 10, sh_y + 2, 19.5, 20.0, arm_angles[0], arm_angles[1], back_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "seated_idle":
        draw_rigid_arm(ctx, 10, sh_y + 2, 18.5, 19.0, 1.15, -0.65, back_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "seated_sip":
        draw_rigid_arm(ctx, 10, sh_y + 2, 18.5, 19.0, 1.12, -0.70, back_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "seated_type":
        tj = math.sin(t * 14.0) * 0.08
        draw_rigid_arm(ctx, 10, sh_y + 2, 18.5, 19.0, 0.92 + tj, -0.95 - tj, back_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "seated_clap":
        cp = math.sin(t * 11.0) * 0.16
        draw_rigid_arm(ctx, 10, sh_y + 2, 18.5, 19.0, 0.65 + cp, -1.15 - cp * 0.5, back_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "hand_chin":
        draw_rigid_arm(ctx, 10, sh_y + 2, 19.0, 19.5, 1.38, -0.35, back_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "rub_neck":
        draw_rigid_arm(ctx, 10, sh_y + 2, 19.0, 19.5, 1.45, -0.15, back_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "pat_shoulder":
        pt = math.sin(t * 7.5) * 0.08
        draw_rigid_arm(ctx, 12, sh_y + 2, 20.5, 20.5, 0.05 + pt, -0.25 - pt, back_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "shrug_soft":
        draw_rigid_arm(ctx, 11, sh_y, 19.0, 19.5, 0.65, -0.85, back_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "crossed_arms":
        draw_clean_arm(ctx, 11, sh_y + 5, 19, sh_y + 22, 6, sh_y + 22, back_sleeve, cuff, skin, skin_shade, gesture="open", show_hand=False)
    elif action == "carry_heavy":
        draw_clean_arm(ctx, 11, sh_y + 4, 24, sh_y + 22, 34, sh_y + 18, back_sleeve, cuff, skin, skin_shade, gesture="grip")
    elif action == "hold_paper":
        draw_clean_arm(ctx, 12, sh_y, 28, sh_y + 16, 46, sh_y + 14, back_sleeve, cuff, skin, skin_shade, gesture="grip")
    elif action == "celebrate_paper":
        sw = math.sin(t * 8.5) * 0.16
        draw_rigid_arm(ctx, 10, sh_y + 2, 19.0, 20.0, 0.25 + sw, -1.38 - sw * 0.6, back_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "cheer_joy":
        sw = math.sin(t * 9.5) * 0.18
        draw_rigid_arm(ctx, 11, sh_y + 2, 19.5, 20.0, -0.35 + sw, -1.12 - sw * 0.5, back_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "kneel_comfort":
        draw_clean_arm(ctx, 12, sh_y, 34, sh_y + 6, 56, sh_y + 2, back_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "point_angry":
        draw_clean_arm(ctx, -12, sh_y, -28, sh_y + 18, -16, sh_y + 34, back_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "study_point":
        draw_clean_arm(ctx, 12, sh_y, 28, sh_y + 16, 46, sh_y + 24, back_sleeve, cuff, skin, skin_shade, gesture="point")
    elif action == "hide_behind":
        draw_clean_arm(ctx, -10, sh_y, -24, sh_y + 18, -32, sh_y + 28, back_sleeve, cuff, skin, skin_shade, gesture="grip")
    elif action in ("walk", "walk_hold"):
        sw_b = -math.sin(walk_phase if walk_phase is not None else (t * 8.5)) * 13.0
        draw_clean_arm(ctx, 8, sh_y + 4, 10 + sw_b * 0.5, sh_y + 22, 12 + sw_b, sh_y + 36, back_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "leap":
        draw_clean_arm(ctx, 10, sh_y + 2, 26, sh_y - 10, 44, sh_y - 20, back_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "beckon":
        wv = math.sin(t * 9.5) * 0.28
        draw_rigid_arm(ctx, 12, sh_y + 2, 20.0, 20.0, -0.32, -0.95 + wv, back_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "reach_out":
        re = math.sin(t * 6.5) * 0.08
        draw_rigid_arm(ctx, 12, sh_y + 2, 20.5, 20.5, 0.18 - re, -0.40 + re * 0.6, back_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "shrug_unsure":
        draw_clean_arm(ctx, 12, sh_y, 26, sh_y + 12, 38, sh_y + 4, back_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "run":
        sw_r = -math.sin(walk_phase if walk_phase is not None else (t * 13.0)) * 18.0
        draw_clean_arm(ctx, 8, sh_y + 4, 14 + sw_r * 0.6, sh_y + 18, 22 + sw_r, sh_y + 12, back_sleeve, cuff, skin, skin_shade, gesture="grip")

    # TRUE 3/4 SIDE-PROFILE BY DEFAULT for all side-facing poses (standing, talking, walking, leaping) unless front_view=True!
    is_moving_prof = action in ("walk", "walk_hold", "leap", "run")
    is_profile = not front_view
    tw_half = 16.5 if is_moving_prof else (18.5 if is_profile else 22.0)
    t_rad = 15 if is_moving_prof else (17 if is_profile else 19)
    cx_f = 9.5 if is_moving_prof else (8.0 if is_profile else 0.0)  # Local +x is ALWAYS forward!
    tg = cairo.LinearGradient(-tw_half, -60, tw_half + 2, 6)
    tg.add_color_stop_rgb(0.0, *kl.lerp_rgb(shirt, (1, 1, 1), 0.14))
    tg.add_color_stop_rgb(0.65, *shirt)
    tg.add_color_stop_rgb(1.0, *dark)
    kl.round_rect(ctx, -tw_half, -60, tw_half * 2.0, 64, t_rad)
    ctx.set_source(tg)
    ctx.fill()

    # Clip all outfit details strictly inside torso capsule (ZERO protruding belts/collars!)
    ctx.save()
    kl.round_rect(ctx, -tw_half, -60, tw_half * 2.0, 64, t_rad)
    ctx.clip()
    if back_view:
        # v15.2 Clean Back-of-Coat / Back-of-Sweater silhouette (NO front buttons, V-neck, or necktie on back!)
        ctx.set_source_rgba(0.0, 0.0, 0.0, 0.14); ctx.set_line_width(2.0)
        ctx.move_to(0, -56); ctx.line_to(0, -6); ctx.stroke()
        ctx.set_source_rgba(1.0, 0.98, 0.94, 0.12); ctx.set_line_width(2.2)
        ctx.arc(0, -56, 12, 0.2, math.pi - 0.2); ctx.stroke()
    elif outfit == "hoodie":
        kl.round_rect(ctx, cx_f - 11, -24, 22, 16, 6)
        ctx.set_source_rgba(0, 0, 0, 0.12); ctx.fill()
        ctx.set_source_rgba(1, 0.98, 0.92, 0.88); ctx.set_line_width(2.4)
        ctx.move_to(cx_f - 4, -50); ctx.line_to(cx_f - 5, -34)
        ctx.move_to(cx_f + 4, -50); ctx.line_to(cx_f + 5, -34); ctx.stroke()
    elif outfit == "blazer":
        ctx.move_to(cx_f - 7, -60); ctx.line_to(cx_f + 1, -33); ctx.line_to(cx_f + 9, -60); ctx.close_path()
        ctx.set_source_rgb(0.96, 0.96, 0.99); ctx.fill()
        ctx.set_source_rgb(*cuff)
        ctx.arc(cx_f + 1, -20, 2.2, 0, math.tau); ctx.arc(cx_f + 1, -10, 2.2, 0, math.tau); ctx.fill()
    elif outfit == "trench_coat":
        # Collared trench coat with torso-clipped waist belt & side-shifted front lapel/buckle!
        ctx.move_to(cx_f - 7, -60); ctx.line_to(cx_f + 2, -35); ctx.line_to(cx_f + 10, -60); ctx.close_path()
        ctx.set_source_rgb(0.95, 0.94, 0.90); ctx.fill()
        ctx.set_source_rgb(*cuff); ctx.rectangle(-tw_half - 1, -22, tw_half * 2.0 + 2, 6); ctx.fill()
        kl.round_rect(ctx, cx_f - 3.5, -23, 7.5, 8, 2); ctx.set_source_rgb(*kl.hex_rgb("#F5B841")); ctx.fill()
        ctx.set_source_rgb(*cuff)
        if is_profile:
            ctx.arc(cx_f - 2.5, -34, 2.2, 0, math.tau); ctx.arc(cx_f + 4.5, -34, 2.2, 0, math.tau); ctx.fill()
        else:
            ctx.arc(-6, -34, 2.2, 0, math.tau); ctx.arc(6, -34, 2.2, 0, math.tau); ctx.fill()
    elif outfit == "denim_jacket":
        ctx.rectangle(cx_f - 6, -58, 12, 58); ctx.set_source_rgb(0.96, 0.97, 0.99); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.28); ctx.set_line_width(1.8)
        kl.round_rect(ctx, cx_f + 8, -44, 8, 10, 2); ctx.stroke()
        if not is_profile:
            kl.round_rect(ctx, -19, -44, 9, 10, 2); ctx.stroke()
    elif outfit == "striped_tee":
        ctx.set_source_rgba(1, 0.98, 0.94, 0.42)
        for sy_s in (-46, -34, -22, -10):
            ctx.rectangle(-tw_half - 1, sy_s, tw_half * 2.0 + 2, 4.5); ctx.fill()
    elif outfit == "scarf_sweater":
        kl.round_rect(ctx, -tw_half, -60, tw_half * 2.0, 12, 6); ctx.set_source_rgb(*kl.hex_rgb("#F59E0B")); ctx.fill()
    elif outfit == "cardigan":
        ctx.rectangle(cx_f - 5, -58, 10, 58); ctx.set_source_rgb(0.97, 0.97, 0.99); ctx.fill()
        ctx.set_source_rgb(*cuff)
        for by_c in (-40, -28, -16):
            ctx.arc(cx_f + 7, by_c, 2.0, 0, math.tau); ctx.fill()
    elif outfit == "bomber_jacket":
        ctx.set_source_rgb(*cuff); ctx.rectangle(-tw_half - 1, -60, tw_half * 2.0 + 2, 7); ctx.fill()
        ctx.rectangle(-tw_half - 1, -4, tw_half * 2.0 + 2, 8); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.35); ctx.set_line_width(2.0)
        ctx.move_to(cx_f, -53); ctx.line_to(cx_f, -4); ctx.stroke()
    elif outfit == "apron":
        kl.round_rect(ctx, cx_f - 13, -44, 26, 48, 4); ctx.set_source_rgb(*kl.hex_rgb("#78350F")); ctx.fill()
        ctx.set_source_rgba(0.95, 0.85, 0.65, 0.55); ctx.set_line_width(2.0)
        ctx.move_to(cx_f - 8, -58); ctx.line_to(cx_f - 8, -44)
        ctx.move_to(cx_f + 8, -58); ctx.line_to(cx_f + 8, -44); ctx.stroke()
    elif outfit == "turtleneck":
        kl.round_rect(ctx, cx_f - 9, -62, 18, 12, 4); ctx.set_source_rgb(*dark); ctx.fill()
    elif outfit in NEW_OUTFITS:
        _rig_outfit_detail(ctx, outfit, shirt, dark, cuff, pants, cx_f, tw_half, is_profile)
    else:
        ctx.arc(cx_f, -56, 10, 0.15, math.pi - 0.15)
        ctx.set_source_rgba(1, 0.96, 0.88, 0.55); ctx.set_line_width(3.0); ctx.stroke()
    ctx.restore()

    # v15.1 Native Chest-Layer Necktie (drawn ON torso, strictly BEHIND front arm -> ZERO arm-clipping!)
    if pr.get("necktie") and not back_view:
        t_col = kl.hex_rgb(pr["necktie"]) if isinstance(pr["necktie"], str) else tuple(pr["necktie"])
        t_dark = kl.lerp_rgb(t_col, (0, 0, 0), 0.22)
        tx_c = cx_f
        ctx.set_source_rgb(*t_dark)
        kl.round_rect(ctx, tx_c - 3.2, -56, 6.4, 5.2, 2.0); ctx.fill()
        ctx.set_source_rgb(*t_col)
        ctx.move_to(tx_c - 2.2, -51); ctx.line_to(tx_c + 2.2, -51)
        ctx.line_to(tx_c + 4.4, -22); ctx.line_to(tx_c, -16); ctx.line_to(tx_c - 4.4, -22)
        ctx.close_path(); ctx.fill()

    # Optional flowing scarf tail outside clip (for scarf_sweater or custom preset "scarf" color!)
    if outfit == "scarf_sweater" or pr.get("scarf"):
        sc_col = kl.hex_rgb(pr.get("scarf", "#F59E0B"))
        sc_dark = kl.lerp_rgb(sc_col, (0, 0, 0), 0.18)
        kl.round_rect(ctx, -tw_half + 1, -60, tw_half * 2.0 - 2, 10, 5); ctx.set_source_rgb(*sc_col); ctx.fill()
        ctx.save()
        tail_x = (-tw_half + 4) if is_profile else 9
        ctx.translate(tail_x, -53)
        trail_ang = kl.clamp(-vel_x * facing * 0.0038 + wind_gust * 0.65, -0.95, 0.95) + math.sin(t * (4.5 + abs(wind_gust) * 6.0)) * (0.05 + abs(wind_gust) * 0.08)
        if is_profile and abs(vel_x) > 30:
            trail_ang = kl.clamp(abs(vel_x) * 0.0042, 0.25, 0.95) + math.sin(t * 7.0) * 0.06
        ctx.rotate(trail_ang)
        kl.round_rect(ctx, -4.5, 0, 9, 25, 4); ctx.set_source_rgb(*sc_dark); ctx.fill()
        ctx.restore()

    # Optional natural fabric-soaked stain (clipped cleanly inside torso, BEHIND front arms!)
    if torso_stain > 0.02:
        ctx.save()
        kl.round_rect(ctx, -22, -60, 44, 64, 19); ctx.clip()
        # Soft outer soak halo (translucent warm espresso darkening the sweater fabric naturally)
        sg_st = cairo.RadialGradient(6, -30, 2, 6, -28, 17)
        sg_st.add_color_stop_rgba(0.0, 0.18, 0.08, 0.04, 0.56 * torso_stain)
        sg_st.add_color_stop_rgba(0.55, 0.24, 0.11, 0.05, 0.36 * torso_stain)
        sg_st.add_color_stop_rgba(1.0, 0.24, 0.11, 0.05, 0.0)
        ctx.arc(6, -28, 17, 0, math.tau); ctx.set_source(sg_st); ctx.fill()
        # Subtle organic secondary splashes & gravity drip
        ctx.set_source_rgba(0.20, 0.09, 0.04, 0.42 * torso_stain)
        ctx.save(); ctx.translate(10, -20); ctx.scale(1.2, 0.85); ctx.arc(0, 0, 5.5, 0, math.tau); ctx.fill(); ctx.restore()
        ctx.save(); ctx.translate(1, -22); ctx.scale(0.9, 1.3); ctx.arc(0, 0, 4.2, 0, math.tau); ctx.fill(); ctx.restore()
        ctx.set_line_width(2.4); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(7, -24); ctx.line_to(7.5, -11); ctx.stroke()
        ctx.restore()

    acc = pr.get("accessory", "none")
    acc_col = kl.hex_rgb(pr.get("acc_color", "#F8FAFC"))
    if acc == "headphones":
        # v10.3 Sculpted Over-Ear Headphones resting naturally around neck with cushioned earcups & metallic ring
        ctx.set_source_rgb(*kl.lerp_rgb(acc_col, (0.10, 0.12, 0.18), 0.20)); ctx.set_line_width(3.6)
        ctx.arc(cx_f, -56, 13.5, 0.18, math.pi - 0.18); ctx.stroke()
        for ex_h in (cx_f - 15.5, cx_f + 7.5):
            kl.round_rect(ctx, ex_h, -57, 8.5, 12.5, 4.0); ctx.set_source_rgb(*acc_col); ctx.fill()
            kl.round_rect(ctx, ex_h + 1.8, -55, 4.8, 8.5, 2.4); ctx.set_source_rgb(0.16, 0.18, 0.26); ctx.fill()
    elif acc == "headscarf":
        # v10.3 Graceful Hijab Chest/Shoulder Drape (connects seamlessly to head wrap with soft fold shadow!)
        hj_d = kl.lerp_rgb(acc_col, (0, 0, 0), 0.16)
        ctx.move_to(-tw_half - 1, -60)
        ctx.curve_to(-tw_half - 2, -40, cx_f - 8, -28, cx_f + 13, -36)
        ctx.curve_to(tw_half + 1, -44, tw_half + 1, -56, tw_half - 2, -62)
        ctx.close_path()
        ctx.set_source_rgb(*acc_col); ctx.fill()
        ctx.set_source_rgba(*hj_d, 0.45); ctx.set_line_width(2.0)
        ctx.move_to(-tw_half + 4, -52); ctx.curve_to(cx_f - 4, -40, cx_f + 4, -38, cx_f + 10, -44); ctx.stroke()

    if acc in NEW_ACCESSORIES and acc != "earrings_small" and not back_view:
        _rig_torso_accessory(ctx, acc, acc_col, cx_f, tw_half, is_profile, t)

    rim_a = 0.42 + 0.38 * kl.clamp(dark_bg, 0.0, 1.0)
    rim_w = 2.6 + 1.2 * kl.clamp(dark_bg, 0.0, 1.0)
    ctx.set_source_rgba(*rim_col, rim_a); ctx.set_line_width(rim_w)
    ctx.move_to(tw_half - 1.5, -50); ctx.line_to(tw_half - 1.5, -8); ctx.stroke()

    # v15.1 TORSO-ANCHORED NECK (stays planted solidly on shoulders while head nods/bobs during speech!)
    neck_y = -73.0 + breathe * 0.35
    kl.round_rect(ctx, -4.5, neck_y, 13.0, 19.0, 5.0)
    ctx.set_source_rgb(*skin_shade); ctx.fill()
    ctx.arc(2.0, neck_y + 4.5, 8.2, 0, math.pi)
    ctx.set_source_rgba(0.15, 0.08, 0.14, 0.20); ctx.fill()

    # HEAD (pivots cleanly on top of the anchored neck!)
    head_y = -86 + breathe * 0.5 - talk_bob * 0.45
    ctx.save()
    ctx.translate(2, head_y)
    qa_ledger_record("face", f"face:{role}", _device_bbox(ctx, -22.0, -24.0, 24.0, 24.0))
    head_tilt = head_nod + ((mouth_open * 0.045) if talking else (0.10 if expr == "sad" else (-0.07 if expr == "angry" else 0.0)))
    if pose_on:
        head_tilt += math.radians(pose.head_tilt_deg)
    ctx.rotate(head_tilt)

    if hair_style == "bun":
        ctx.arc(-21, -22, 14.5, 0, math.tau); ctx.set_source_rgb(*hair); ctx.fill()
        ctx.set_source_rgb(*kl.hex_rgb("#FFD166")); ctx.set_line_width(3.2)
        ctx.arc(-14, -17, 7, 1.8, 3.8); ctx.stroke()
    elif hair_style == "bob":
        ctx.arc(-3, -2, 28.5, 0, math.tau); ctx.set_source_rgb(*hair); ctx.fill()
    elif hair_style == "curly":
        for cx_c, cy_c, cr in [(-18, -16, 12), (-6, -24, 13), (8, -23, 12), (18, -15, 10)]:
            ctx.arc(cx_c, cy_c, cr, 0, math.tau); ctx.set_source_rgb(*hair); ctx.fill()
    elif hair_style == "ponytail":
        ctx.save(); ctx.translate(-22, -10); ctx.rotate(0.25 + math.sin(t * (2.4 + abs(wind_gust) * 5.0)) * (0.06 + abs(wind_gust) * 0.07) + kl.clamp(vel_x * facing * 0.0022 + wind_gust * 0.45, -0.55, 0.55))
        ctx.move_to(0, -6); ctx.curve_to(-16, -2, -20, 18, -10, 28); ctx.curve_to(-2, 18, 2, 6, 4, -4); ctx.close_path()
        ctx.set_source_rgb(*hair); ctx.fill(); ctx.restore()
        ctx.arc(-20, -10, 4.2, 0, math.tau); ctx.set_source_rgb(*kl.hex_rgb("#FFD166")); ctx.fill()
    elif hair_style == "wavy_long":
        # v14.35 Sculpted flowing back hair (stays BEHIND head & shoulder — NEVER wraps under front chin!)
        ctx.set_source_rgb(*hair)
        ctx.move_to(-12, -26)
        ctx.curve_to(-29, -22, -32, 2, -28, 22)
        ctx.curve_to(-25, 32, -14, 34, -9, 25)
        ctx.curve_to(-5, 16, -2, 4, 0, -10)
        ctx.close_path(); ctx.fill()
    elif hair_style == "spiky_neat":
        ctx.move_to(-16, -16); ctx.line_to(-8, -33); ctx.line_to(2, -25); ctx.line_to(11, -34); ctx.line_to(18, -22); ctx.line_to(22, -12); ctx.close_path()
        ctx.set_source_rgb(*hair); ctx.fill()
    elif hair_style in NEW_HAIR_STYLES:
        _rig_hair_back(ctx, hair_style, hair, t, kl.clamp(vel_x * facing * 0.0022 + wind_gust * 0.45, -0.55, 0.55) * 6.0)

    # Ear
    ctx.arc(-21, 3, 5.8, 0, math.tau); ctx.set_source_rgb(*skin_shade); ctx.fill()
    ctx.arc(-20, 3, 3.8, 0, math.tau); ctx.set_source_rgb(*skin); ctx.fill()

    # v14.35 Subtle natural top hair crown volume (eliminates flat swim-cap silhouette!)
    if hair_style in ("glasses", "side_part", "wavy_long", "bob", "bun", "ponytail"):
        ctx.set_source_rgb(*hair)
        ctx.save(); ctx.translate(-2.5, -14.5); ctx.scale(1.04, 0.72)
        ctx.arc(0, 0, 23.5, math.pi * 0.96, math.pi * 2.04); ctx.close_path(); ctx.fill(); ctx.restore()

    # Head sphere
    hg = cairo.RadialGradient(8, -8, 4, 0, 0, 29)
    hg.add_color_stop_rgb(0.0, *kl.lerp_rgb(skin, (1, 1, 1), 0.16))
    hg.add_color_stop_rgb(0.76, *skin)
    hg.add_color_stop_rgb(1.0, *skin_shade)
    ctx.arc(0, 0, 25.5, 0, math.tau); ctx.set_source(hg); ctx.fill()

    # Sculpted neat front hair bangs (varies cleanly by hair_style)
    ctx.save()
    ctx.arc(0, 0, 26.5, 0, math.tau); ctx.clip()
    if hair_style == "buzz_clean":
        ctx.arc(-2, -26.5, 23.0, 0, math.tau); ctx.set_source_rgb(*hair); ctx.fill()
    elif hair_style in NEW_HAIR_STYLES:
        _rig_hair_front(ctx, hair_style, hair, skin)
    else:
        ctx.arc(-6, -23.5, 23.5, 0, math.tau); ctx.set_source_rgb(*hair); ctx.fill()
        ctx.arc(14, -24.5, 14.5, 0, math.tau); ctx.fill()
        # v10.4 Soft specular highlight arc on hair crown + subtle crescent cheek form shadow
        ctx.set_source_rgba(1.0, 0.98, 0.94, 0.20); ctx.set_line_width(2.4); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(2, -16, 16.5, math.pi * 1.18, math.pi * 1.56); ctx.stroke()
        ctx.set_source_rgba(0.08, 0.05, 0.14, 0.14)
        ctx.arc(-18, 4, 21.0, 0, math.tau); ctx.fill()
    ctx.restore()
    if hair_style in NEW_HAIR_STYLES:
        _rig_hair_over(ctx, hair_style, hair)

    if back_view:
        # v15.2 Living Back-View / Rear Horizon Head: wind-swept hair strands + subtle companion glance + warm rim!
        sway_h = wind_gust * 10.5 + math.sin(t * 2.8 + (0.0 if facing > 0 else 1.4)) * (1.8 + abs(wind_gust) * 3.5)
        glance_x = kl.clamp(eye_dx, -1.0, 1.0) * 3.2
        ctx.set_source_rgb(*hair)
        # Back-of-head crown
        ctx.arc(glance_x * 0.4, -1.5, 26.2, 0, math.tau); ctx.fill()
        # Flowing wind-swept hair tail for long/bob/wavy styles
        if hair_style in ("wavy_long", "bob", "ponytail", "bun") or hair_style in LONG_NEW_HAIR:
            ctx.move_to(-22, 4)
            ctx.curve_to(-24 + sway_h * 0.4, 22, -14 + sway_h, 36, 4 + sway_h * 0.9, 34)
            ctx.curve_to(18 + sway_h * 0.5, 32, 24 + sway_h * 0.2, 16, 22, 2)
            ctx.close_path(); ctx.fill()
        # Subtle ear peek when glancing toward companion beside them
        if abs(eye_dx) > 0.25:
            ep_x = (24.5 if eye_dx > 0 else -24.5)
            ctx.set_source_rgb(*skin_shade); ctx.arc(ep_x, 3, 4.2, 0, math.tau); ctx.fill()
        # Soft top crown specular highlight
        ctx.set_source_rgba(1.0, 0.98, 0.94, 0.20); ctx.set_line_width(2.6); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(glance_x * 0.3, -4, 20.5, math.pi * 1.15, math.pi * 1.85); ctx.stroke()
        ctx.restore()
        ctx.restore()
        return

    # Cheek blush
    blush_a = 0.40 if expr in ("happy", "awe", "relieved", "excited") else (0.26 if expr in ("angry", "stressed") else 0.16)
    ctx.set_source_rgba(1.0, 0.45, 0.54, blush_a)
    ctx.arc(14.5, 6.5, 4.8, 0, math.tau); ctx.arc(-3.5, 6.5, 4.2, 0, math.tau); ctx.fill()

    blink_phase = (t + (0.0 if role == "child" else 1.7)) % 3.4
    blinking = force_blink or (2.94 < blink_phase < 3.05) or (3.18 < blink_phase < 3.27 and expr in ("shock", "stressed", "scared"))
    dart_x = math.sin(t * 3.7) * 0.45 if expr in ("stressed", "scared", "sad") else 0.0
    ex1, ex2, ey = (6.8, 17.8, -1.5) if is_profile else (2.5, 16.0, -1.5)

    if (expr in ("happy", "relieved")) and not talking and (smile_val is None or smile_val >= 0.85):
        ctx.set_source_rgb(0.10, 0.09, 0.16); ctx.set_line_width(2.9); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for ex in (ex1, ex2):
            if expr == "relieved":
                ctx.arc(ex, ey - 1, 4.4, 0.15, math.pi - 0.15); ctx.stroke()
            else:
                ctx.arc(ex, ey + 2, 4.4, math.pi * 1.15, math.pi * 1.85); ctx.stroke()
    elif eyelid >= 0.90:
        ctx.set_source_rgb(0.10, 0.09, 0.16); ctx.set_line_width(2.7); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for ex in (ex1, ex2):
            ctx.arc(ex, ey - 1.5, 4.3, 0.18, math.pi - 0.18); ctx.stroke()
    elif blinking:
        ctx.set_source_rgb(0.10, 0.09, 0.16); ctx.set_line_width(2.5); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for ex in (ex1, ex2):
            ctx.move_to(ex - 4, ey); ctx.line_to(ex + 4, ey); ctx.stroke()
    else:
        for ex in (ex1, ex2):
            er_x = (3.8 if (is_profile and ex == ex2) else (5.2 if expr in ("scared", "shock", "shocked", "excited", "pleading") else 4.6))
            ctx.arc(ex, ey, er_x, 0, math.tau)
            ctx.set_source_rgb(1, 1, 1); ctx.fill()
            trem = math.sin(t * 36.0) * 0.45 if expr in ("scared", "stressed") else 0.0
            pupil_r = 2.1 if expr in ("scared", "shock", "shocked", "stressed") else (3.0 if expr in ("excited", "pleading") else 2.8)
            # v14.36 Strict Eyeball Clip + Safe Pupil Clamp (NEVER pops outside sclera!)
            max_off = max(0.6, (er_x - pupil_r) * 0.82)
            raw_px = 0.55 + (eye_dx + dart_x) * 0.95 + trem
            raw_py = eye_dy * 0.78
            dist_p = math.hypot(raw_px, raw_py)
            if dist_p > max_off:
                raw_px *= max_off / dist_p
                raw_py *= max_off / dist_p
            px_c, py_c = ex + raw_px, ey + raw_py
            ctx.save()
            ctx.arc(ex, ey, er_x - 0.1, 0, math.tau); ctx.clip()
            ctx.arc(px_c, py_c, pupil_r, 0, math.tau)
            ctx.set_source_rgb(0.08, 0.07, 0.14); ctx.fill()
            ctx.arc(px_c + 0.85, py_c - 1.05, 1.25 if expr == "excited" else 1.1, 0, math.tau)
            ctx.set_source_rgb(1, 1, 1); ctx.fill()
            if expr in ("excited", "determined", "pleading"):
                ctx.arc(px_c - 0.8, py_c + 1.0, 0.65, 0, math.tau)
                ctx.set_source_rgb(1, 1, 1); ctx.fill()
            ctx.restore()
            if eyelid > 0.05:
                lid_h = er_x * 1.45 * kl.clamp(eyelid, 0.0, 0.85)
                ctx.save()
                ctx.arc(ex, ey, er_x + 0.5, 0, math.tau); ctx.clip()
                ctx.set_source_rgb(*skin); ctx.rectangle(ex - er_x - 1, ey - er_x - 1, (er_x + 1) * 2.0, lid_h); ctx.fill()
                ctx.set_source_rgb(0.12, 0.10, 0.18); ctx.set_line_width(1.6)
                ctx.move_to(ex - er_x - 0.5, ey - er_x - 1 + lid_h); ctx.line_to(ex + er_x + 0.5, ey - er_x - 1 + lid_h); ctx.stroke()
                ctx.restore()

    # Optional subtle freckles (neat_beard is drawn with the jawline beards after the mouth)
    if pr.get("freckles"):
        ctx.set_source_rgba(0.72, 0.36, 0.28, 0.45)
        for fx, fy in [(12, 4), (16, 5), (14, 7.5), (-4, 5), (-1, 7)]:
            ctx.arc(fx, fy, 1.1, 0, math.tau); ctx.fill()

    g_style = pr.get("glasses", "round" if hair_style == "glasses" else "none")
    if g_style == "dive_mask":
        mcol = mask_col if mask_col is not None else shirt
        x_lo = min(ex1, ex2) - 7.5
        x_hi = max(ex1, ex2) + 7.5
        ctx.save()
        # Head strap wrapping cleanly behind head
        ctx.set_source_rgba(0.08, 0.11, 0.18, 0.88)
        ctx.set_line_width(3.4)
        ctx.move_to(-22.5, ey)
        ctx.line_to(x_lo + 1.0, ey)
        ctx.stroke()
        # Panoramic scuba lens mathematically locked over ex1..ex2, ey!
        kl.round_rect(ctx, x_lo, ey - 7.8, x_hi - x_lo, 15.6, 5.8)
        ctx.set_source_rgba(0.58, 0.95, 1.0, 0.34)
        ctx.fill_preserve()
        ctx.set_source_rgb(*mcol)
        ctx.set_line_width(2.6)
        ctx.stroke()
        # Crisp white specular glass highlight
        ctx.set_source_rgba(1.0, 1.0, 1.0, 0.72)
        ctx.set_line_width(1.8)
        ctx.move_to(x_lo + 3.5, ey - 4.5)
        ctx.line_to(x_lo + 9.5, ey - 5.8)
        ctx.stroke()
        ctx.restore()
    elif g_style != "none":
        # v14.36 Realistic Glasses with subtle lens tint + full temple arm hooking naturally over the ear!
        frame_col = kl.hex_rgb("#334155")
        lw_g = 2.0 / max(0.45, eff_turn)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        # Temple arm extending from rear lens edge to ear top & curving slightly behind ear
        ctx.set_source_rgb(*frame_col); ctx.set_line_width(lw_g * 0.95)
        ctx.move_to(ex1 - 6.6, ey - 0.6)
        ctx.line_to(-19.5, 0.2)
        ctx.curve_to(-22.2, 0.2, -23.4, 1.8, -23.0, 4.2)
        ctx.stroke()
        # Lenses (soft glass tint + crisp frame + diagonal glare)
        for ex in (ex1, ex2):
            if g_style == "rect":
                kl.round_rect(ctx, ex - 6.8, ey - 5.2, 13.6, 10.4, 3.0)
                ctx.set_source_rgba(0.86, 0.94, 1.0, 0.14); ctx.fill_preserve()
                ctx.set_source_rgb(*frame_col); ctx.set_line_width(lw_g); ctx.stroke()
            else:
                ctx.arc(ex, ey, 6.6, 0, math.tau)
                ctx.set_source_rgba(0.86, 0.94, 1.0, 0.14); ctx.fill_preserve()
                ctx.set_source_rgb(*frame_col); ctx.set_line_width(lw_g); ctx.stroke()
            ctx.set_source_rgba(1, 1, 1, 0.34); ctx.set_line_width(1.3)
            ctx.move_to(ex - 3.2, ey - 2.6); ctx.line_to(ex - 0.8, ey - 4.2); ctx.stroke()
        # Nose bridge
        ctx.set_source_rgb(*frame_col); ctx.set_line_width(lw_g)
        ctx.move_to(ex1 + 6.4, ey - 0.4); ctx.line_to(ex2 - 6.4, ey - 0.4); ctx.stroke()

    brow_lift = 2.6 if g_style != "none" else 0.0
    ey_b = ey - brow_lift
    ctx.set_source_rgb(*hair); ctx.set_line_width(3.0); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    if brow_val is not None:
        # Smooth continuous eyebrow morph (-1.0 worried/sad .. 0.0 relaxed .. +1.0 determined/angry)
        bv = kl.clamp(brow_val, -1.0, 1.0)
        in_y = ey_b - 10.0 + bv * 2.2
        out_y = ey_b - 10.0 - bv * 1.8
        ctx.move_to(ex1 - 4.5, out_y); ctx.line_to(ex1 + 4.5, in_y)
        ctx.move_to(ex2 - 4.5, in_y); ctx.line_to(ex2 + 4.5, out_y); ctx.stroke()
    elif expr in ("angry", "determined", "tense"):
        drop = 7.5 if expr == "angry" else 8.5
        ctx.move_to(ex1 - 4.5, ey_b - 11.5); ctx.line_to(ex1 + 4.5, ey_b - drop)
        ctx.move_to(ex2 - 4.5, ey_b - drop); ctx.line_to(ex2 + 4.5, ey_b - 11.5); ctx.stroke()
    elif expr in ("scared", "sad", "concerned", "shock", "shocked", "stressed", "pleading"):
        ctx.move_to(ex1 - 4.5, ey_b - 7.5); ctx.line_to(ex1 + 4.5, ey_b - 11.5)
        ctx.move_to(ex2 - 4.5, ey_b - 11.5); ctx.line_to(ex2 + 4.5, ey_b - 7.5); ctx.stroke()
    else:
        ctx.move_to(ex1 - 4, ey_b - 10); ctx.line_to(ex1 + 4, ey_b - 10)
        ctx.move_to(ex2 - 4, ey_b - 10); ctx.line_to(ex2 + 4, ey_b - 10); ctx.stroke()

    mx, my = (12.5, 11.5) if is_profile else (9.0, 11.5)
    if mouth_open > 0.04:
        oh = 2.0 + 7.5 * mouth_open
        if expr in ("angry", "determined", "tense"):
            kl.round_rect(ctx, mx - 7, my - oh * 0.5, 14, oh + 2.5, 4)
            ctx.set_source_rgb(0.45, 0.08, 0.14); ctx.fill()
            ctx.set_source_rgb(1, 1, 1); ctx.rectangle(mx - 5, my - oh * 0.5, 10, 2.4); ctx.fill()
        elif expr in ("happy", "excited", "relieved"):
            # Joyful open D-smile with crisp upper teeth!
            ctx.save(); ctx.translate(mx, my - 1.5)
            ctx.arc(0, 0, 5.6 + mouth_open * 1.8, 0.02, math.pi - 0.02); ctx.close_path()
            ctx.set_source_rgb(0.45, 0.12, 0.18); ctx.fill()
            ctx.set_source_rgb(1, 1, 1); ctx.rectangle(-4.8, 0.0, 9.6, 2.0); ctx.fill()
            ctx.restore()
        elif expr in ("stressed", "sad", "pleading"):
            # Slightly downturned tense open mouth
            ctx.save(); ctx.translate(mx, my + 1.0); ctx.scale(1.15, max(0.35, oh / 7.5))
            ctx.arc(0, 0, 4.8, 0, math.tau); ctx.set_source_rgb(0.38, 0.12, 0.18); ctx.fill(); ctx.restore()
        else:
            # v10.0 Vowel-matched mouth geometry (0=ah open, 1=eh/4=ih wide, 2=oh/3=uh rounded)
            vw_x = 1.18 if mouth_vowel in (1, 4) else (0.76 if mouth_vowel in (2, 3) else 1.0)
            vw_y = 0.78 if mouth_vowel in (1, 4) else (1.12 if mouth_vowel in (2, 3) else 1.0)
            ctx.save(); ctx.translate(mx, my); ctx.scale(vw_x, max(0.32, (oh / 7.0) * vw_y))
            ctx.arc(0, 0, 5.4, 0, math.tau); ctx.set_source_rgb(0.42, 0.12, 0.18); ctx.fill(); ctx.restore()
    else:
        ctx.set_source_rgb(0.18, 0.10, 0.14); ctx.set_line_width(2.5)
        if smile_val is not None:
            sv = kl.clamp(smile_val, -1.0, 1.0)
            w_m = 5.4 + abs(sv) * 1.0
            y_end = my - sv * 1.6
            y_ctrl = my + sv * 5.2
            ctx.move_to(mx - w_m, y_end)
            ctx.curve_to(mx - w_m * 0.4, y_ctrl, mx + w_m * 0.4, y_ctrl, mx + w_m, y_end)
            ctx.stroke()
        elif expr in ("happy", "relieved", "warm"):
            ctx.arc(mx, my - (2.0 if expr != "warm" else 3.2), 6.0 if expr != "warm" else 5.2, 0.20, math.pi - 0.20); ctx.stroke()
        elif expr in ("concerned", "thoughtful"):
            # Subtle pensive/worried curve (never a dead straight '-' line!)
            ctx.move_to(mx - 4.8, my + 1.2)
            ctx.curve_to(mx - 1.5, my - 0.8, mx + 2.0, my - 0.4, mx + 4.8, my + 1.6); ctx.stroke()
        elif expr == "serious":
            ctx.move_to(mx - 5.0, my + 0.6)
            ctx.curve_to(mx - 1.0, my - 0.3, mx + 2.5, my - 0.3, mx + 5.2, my + 0.4); ctx.stroke()
        elif expr == "excited":
            ctx.arc(mx, my - 2, 6.5, 0.05, math.pi - 0.05); ctx.close_path()
            ctx.set_source_rgb(0.45, 0.12, 0.18); ctx.fill()
            ctx.set_source_rgb(1, 1, 1); ctx.rectangle(mx - 4.5, my - 2, 9.0, 2.0); ctx.fill()
        elif expr == "determined":
            ctx.move_to(mx - 4.5, my + 1); ctx.curve_to(mx, my + 1, mx + 3.5, my - 0.5, mx + 6.0, my - 2.5); ctx.stroke()
        elif expr == "stressed":
            ctx.move_to(mx - 5.5, my + 1); ctx.curve_to(mx - 2, my - 1.5, mx + 2, my + 3.5, mx + 5.5, my + 0.5); ctx.stroke()
        elif expr in ("scared", "shock", "shocked", "pleading"):
            ctx.arc(mx, my + 1, 3.8, 0, math.tau); ctx.fill()
        elif expr == "sad":
            ctx.arc(mx, my + 5, 5.2, math.pi + 0.35, math.tau - 0.35); ctx.stroke()
        else:
            ctx.move_to(mx - 4.8, my); ctx.line_to(mx + 4.8, my); ctx.stroke()

    if expr in ("scared", "shock") and role == "child":
        sw_y = -10 + ((t * 26) % 15)
        ctx.set_source_rgba(0.55, 0.88, 1.0, 0.92)
        ctx.move_to(-14, sw_y - 5.5)
        ctx.curve_to(-10.5, sw_y, -10.5, sw_y + 5.5, -14, sw_y + 5.5)
        ctx.curve_to(-17.5, sw_y + 5.5, -17.5, sw_y, -14, sw_y - 5.5); ctx.fill()

    if pr.get("facial_hair") in NEW_FACIAL_HAIR:
        _rig_facial_hair(ctx, pr["facial_hair"], kl.hex_rgb(pr.get("facial_hair_color", pr["hair"])),
                         12.5 if is_profile else 9.0, 11.5, skin_shade)

    # v10.3 Sculpted Kurzgesagt Character Accessories (layered fabric shading, natural fit — ZERO basic flat blobs!)
    acc_d = kl.lerp_rgb(acc_col, (0, 0, 0), 0.20)
    acc_l = kl.lerp_rgb(acc_col, (1, 1, 1), 0.18)
    if acc == "beanie":
        bg_b = cairo.LinearGradient(-12, -36, 14, -10)
        bg_b.add_color_stop_rgb(0.0, *acc_l); bg_b.add_color_stop_rgb(1.0, *acc_col)
        ctx.arc(-1, -11, 26.2, math.pi * 1.02, math.pi * 1.98); ctx.close_path()
        ctx.set_source(bg_b); ctx.fill()
        # Ribbed knit cuff band
        kl.round_rect(ctx, -27, -17, 52, 9.5, 4.5); ctx.set_source_rgb(*acc_d); ctx.fill()
        ctx.set_source_rgba(1, 1, 1, 0.16); ctx.set_line_width(1.6)
        for rx_b in (-18, -8, 2, 12, 20):
            ctx.move_to(rx_b, -16); ctx.line_to(rx_b, -9); ctx.stroke()
        ctx.arc(-2, -37.5, 5.8, 0, math.tau); ctx.set_source_rgb(*acc_l); ctx.fill()
    elif acc == "cap":
        ctx.arc(-1, -11, 26.0, math.pi, 0); ctx.close_path()
        ctx.set_source_rgb(*acc_col); ctx.fill()
        # Panel highlight + top button
        ctx.arc(5, -21, 12, math.pi * 1.15, math.pi * 1.85); ctx.set_source_rgba(*acc_l, 0.45); ctx.fill()
        ctx.arc(-1, -37, 2.8, 0, math.tau); ctx.set_source_rgb(*acc_d); ctx.fill()
        # Curved stitched visor brim
        ctx.move_to(2, -15); ctx.curve_to(18, -17, 30, -14, 34, -10); ctx.curve_to(28, -8, 12, -10, 2, -10); ctx.close_path()
        ctx.set_source_rgb(*acc_d); ctx.fill()
    elif acc == "beret":
        # Sculpted Parisian beret with snug headband rim + soft puffy angled crown + curved stem!
        ctx.save(); ctx.translate(-3, -21); ctx.rotate(-0.14)
        # Snug rim hugging forehead cleanly
        kl.round_rect(ctx, -21, 1, 40, 6.5, 3.2); ctx.set_source_rgb(*acc_d); ctx.fill()
        # Soft sculpted crown dome
        bg_br = cairo.LinearGradient(-16, -16, 14, 6)
        bg_br.add_color_stop_rgb(0.0, *acc_l); bg_br.add_color_stop_rgb(0.7, *acc_col); bg_br.add_color_stop_rgb(1.0, *acc_d)
        ctx.move_to(-22, 2); ctx.curve_to(-28, -10, -14, -18, 2, -16); ctx.curve_to(18, -15, 25, -6, 18, 2); ctx.close_path()
        ctx.set_source(bg_br); ctx.fill()
        # Curved little beret stem
        ctx.set_source_rgb(*acc_d); ctx.set_line_width(2.4); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(-2, -15); ctx.curve_to(-3, -20, -6, -21, -8, -19); ctx.stroke()
        ctx.restore()
    elif acc == "headscarf":
        # v10.3 Sculpted Draped Hijab (snug inner cap + smooth layered crown-to-chin wrap + soft fabric fold!)
        # 1) Subtle inner under-cap framing the forehead
        ctx.save(); ctx.arc(0, 0, 26.2, 0, math.tau); ctx.clip()
        ctx.arc(-8, -16, 25.0, 0, math.tau); ctx.set_source_rgb(*acc_d); ctx.fill(); ctx.restore()
        # 2) Outer sculpted hijab hood wrapping smoothly around crown, back of head & tucked cleanly under chin!
        hg_hj = cairo.LinearGradient(-22, -26, 12, 22)
        hg_hj.add_color_stop_rgb(0.0, *acc_l); hg_hj.add_color_stop_rgb(0.65, *acc_col); hg_hj.add_color_stop_rgb(1.0, *acc_d)
        ctx.move_to(15, -21)
        ctx.curve_to(2, -31, -24, -26, -28, -4)
        ctx.curve_to(-31, 14, -22, 27, -4, 27)
        ctx.curve_to(12, 27, 20, 22, 22, 16)
        ctx.curve_to(12, 20, -2, 20, -10, 12)
        ctx.curve_to(-16, 4, -14, -14, 15, -21)
        ctx.close_path()
        ctx.set_source(hg_hj); ctx.fill()
        # 3) Delicate draped fabric fold line along the cheek/neck curve
        ctx.set_source_rgba(1, 1, 1, 0.24); ctx.set_line_width(1.8); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(-20, -10); ctx.curve_to(-22, 6, -12, 20, 6, 22); ctx.stroke()
    elif acc == "earrings":
        ctx.set_source_rgb(*kl.hex_rgb("#FFD166")); ctx.set_line_width(2.0)
        ctx.arc(-20.5, 10.5, 3.6, 0, math.tau); ctx.stroke()
        ctx.arc(-19.5, 9.0, 1.1, 0, math.tau); ctx.set_source_rgb(1, 1, 1); ctx.fill()
    elif acc == "earrings_small":
        ctx.arc(-20.0, 9.6, 2.0, 0, math.tau); ctx.set_source_rgb(*acc_col); ctx.fill()
        ctx.arc(-20.5, 9.0, 0.7, 0, math.tau); ctx.set_source_rgba(1, 1, 1, 0.85); ctx.fill()
    if pr.get("headwear") in NEW_HEADWEAR:
        hw_k = pr["headwear"]
        _rig_headwear(ctx, hw_k, kl.hex_rgb(pr.get("headwear_color", HEADWEAR_DEFAULT_COLOR[hw_k])), t)

    ctx.restore()  # End Head

    # FRONT ARM + HELD PROP
    front_sleeve = kl.lerp_rgb(shirt, (1, 1, 1), 0.08)
    if pose_on:
        hx_p, hy_p = to_torso(pose.hand_f)
        draw_clean_arm(ctx, *to_torso(pose.shoulder_f), *to_torso(pose.elbow_f), hx_p, hy_p, front_sleeve, cuff, skin, skin_shade, gesture=("grip" if prop_fn else pose.gesture_f))
        if prop_fn:
            prop_fn(ctx, hx_p + 10, hy_p - 4, -0.06, 0.90 / scale, facing)
    elif arm_angles is not None:
        hx_a, hy_a = draw_rigid_arm(ctx, -6, sh_y + 2, 20.5, 20.0, arm_angles[2], arm_angles[3], front_sleeve, cuff, skin, skin_shade, gesture=("grip" if prop_fn else "open"))
        if prop_fn:
            prop_fn(ctx, hx_a + 10, hy_a - 4, -0.06, 0.90 / scale, facing)
    elif action == "seated_idle":
        draw_rigid_arm(ctx, -6, sh_y + 2, 19.0, 19.5, 1.25, -0.75, front_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "seated_sip":
        su = kl.ease_in_out(kl.clamp(sip_prog, 0.0, 1.0))
        sh_s = kl.lerp(1.18, 0.48, su)
        el_s = kl.lerp(-0.78, -1.88, su)
        hx_s, hy_s = draw_rigid_arm(ctx, -6, sh_y + 2, 19.0, 19.5, sh_s, el_s, front_sleeve, cuff, skin, skin_shade, gesture="grip")
        if prop_fn:
            prop_fn(ctx, hx_s + 6, hy_s - 4, -0.15 * su, 0.85 / scale, facing)
    elif action == "seated_type":
        tj = math.sin(t * 14.0 + 1.5) * 0.08
        draw_rigid_arm(ctx, -6, sh_y + 2, 19.0, 19.5, 1.02 + tj, -1.05 - tj, front_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "seated_clap":
        cp = math.sin(t * 11.0 + 0.5) * 0.16
        draw_rigid_arm(ctx, -6, sh_y + 2, 19.0, 19.5, 0.82 - cp, -1.25 + cp * 0.5, front_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "hand_chin":
        draw_rigid_arm(ctx, -6, sh_y + 2, 19.5, 20.0, 0.72, -2.18, front_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "rub_neck":
        rb = math.sin(t * 9.0) * 0.06
        draw_rigid_arm(ctx, -8, sh_y + 2, 19.5, 20.0, -2.05 + rb, 1.95 - rb, front_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "pat_shoulder":
        pt = math.sin(t * 7.5) * 0.08
        draw_rigid_arm(ctx, -6, sh_y + 2, 20.5, 20.5, 0.14 + pt, -0.22 - pt, front_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "shrug_soft":
        draw_rigid_arm(ctx, -11, sh_y, 19.0, 19.5, math.pi - 0.65, 0.85, front_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "carry_heavy":
        tr = math.sin(t * 20.0) * 1.4 if expr in ("stressed", "scared") else 0.0
        if prop_fn:
            prop_fn(ctx, 26 + tr, sh_y + 20, 0.08, 0.92 / scale, facing)
        draw_clean_arm(ctx, -8, sh_y + 5, 4, sh_y + 28, 22 + tr, sh_y + 24, front_sleeve, cuff, skin, skin_shade, gesture="grip")
    elif action == "hold_paper":
        tr = math.sin(t * 24.0) * 1.8 if expr in ("scared", "shock") else 0.0
        if prop_fn:
            prop_fn(ctx, 44 + tr, sh_y + 12, -0.10, 0.88 / scale, facing)
        draw_clean_arm(ctx, -8, sh_y + 2, 12, sh_y + 24, 30 + tr, sh_y + 16, front_sleeve, cuff, skin, skin_shade, gesture="grip")
        # Front thumb wrapping cleanly over prop edge
        ctx.arc(33 + tr, sh_y + 14, 3.2, 0, math.tau); ctx.set_source_rgb(*skin); ctx.fill()
    elif action == "celebrate_paper":
        sw = math.sin(t * 8.5 + 0.5) * 0.14
        sh_a, el_b = 0.08 + sw, -1.18 - sw * 0.5
        hx_p = -6 + 21.0 * math.cos(sh_a) + 20.0 * math.cos(sh_a + el_b)
        hy_p = (sh_y + 2) + 21.0 * math.sin(sh_a) + 20.0 * math.sin(sh_a + el_b)
        if prop_fn:
            prop_fn(ctx, hx_p + 10, hy_p - 12, -0.08 + sw * 0.4, 0.92 / scale, facing)
        draw_rigid_arm(ctx, -6, sh_y + 2, 21.0, 20.0, sh_a, el_b, front_sleeve, cuff, skin, skin_shade, gesture="grip")
    elif action == "cheer_joy":
        sw = math.sin(t * 9.5 + 0.4) * 0.18
        draw_rigid_arm(ctx, -8, sh_y + 2, 19.5, 20.0, math.pi + 0.38 - sw, 1.12 + sw * 0.5, front_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "point_angry":
        jab = math.sin(t * 16.0) * 5.0
        draw_clean_arm(ctx, -6, sh_y + 2, 24, sh_y + 4, 54 + jab, sh_y - 4, front_sleeve, cuff, skin, skin_shade, gesture="point")
    elif action == "kneel_comfort":
        draw_clean_arm(ctx, -6, sh_y + 2, 22, sh_y + 14, 48, sh_y + 8, front_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "crossed_arms":
        # v10.3 Clean 3/4 Side-Profile Crossed Arms (far arm tucked naturally behind/under, front arm folded crisply across chest!)
        draw_clean_arm(ctx, -10, sh_y + 4, -13, sh_y + 24, 15, sh_y + 21, front_sleeve, cuff, skin, skin_shade, gesture="open", show_hand=True)
    elif action == "hunch_hide":
        draw_clean_arm(ctx, -6, sh_y + 4, 16, sh_y + 24, 34, sh_y + 28, front_sleeve, cuff, skin, skin_shade, gesture="grip")
    elif action == "study_point":
        draw_clean_arm(ctx, -6, sh_y + 4, 18, sh_y + 20, 38, sh_y + 24, front_sleeve, cuff, skin, skin_shade, gesture="point")
    elif action == "recoil":
        if prop_fn:
            prop_fn(ctx, 36, sh_y + 14, -0.35, 0.84 / scale, facing)
        draw_clean_arm(ctx, -8, sh_y + 4, 10, sh_y + 18, 24, sh_y + 8, front_sleeve, cuff, skin, skin_shade, gesture="grip")
    elif action == "hide_behind":
        draw_clean_arm(ctx, -8, sh_y + 4, -22, sh_y + 20, -28, sh_y + 28, front_sleeve, cuff, skin, skin_shade, gesture="grip")
    elif action == "walk_hold":
        # Front arm bent forward cleanly gripping the carried cup/prop!
        bob_c = abs(math.cos(walk_phase if walk_phase is not None else (t * 8.5))) * 2.5
        if prop_fn:
            prop_fn(ctx, 34, sh_y + 12 - bob_c, 0.04, 0.90 / scale, facing)
        draw_clean_arm(ctx, -6, sh_y + 4, 8, sh_y + 22, 26, sh_y + 15 - bob_c, front_sleeve, cuff, skin, skin_shade, gesture="grip")
    elif action == "leap":
        draw_clean_arm(ctx, -6, sh_y + 2, -22, sh_y + 12, -36, sh_y + 4, front_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "beckon":
        draw_clean_arm(ctx, -10, sh_y + 4, -14, sh_y + 24, -10, sh_y + 40, front_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "chest_relief":
        draw_clean_arm(ctx, -10, sh_y + 4, -12, sh_y + 24, 10, sh_y + 14, front_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "reach_out":
        re = math.sin(t * 6.5) * 0.08
        draw_rigid_arm(ctx, -6, sh_y + 2, 21.0, 20.5, 0.28 - re, -0.42 + re * 0.6, front_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "shrug_unsure":
        draw_clean_arm(ctx, -12, sh_y, -26, sh_y + 12, -38, sh_y + 4, front_sleeve, cuff, skin, skin_shade, gesture="open")
    elif action == "run":
        sw_r = math.sin(walk_phase if walk_phase is not None else (t * 13.0)) * 18.0
        draw_clean_arm(ctx, -8, sh_y + 4, -4 + sw_r * 0.6, sh_y + 18, 8 + sw_r, sh_y + 12, front_sleeve, cuff, skin, skin_shade, gesture="grip")
    else:
        sw = math.sin(walk_phase if walk_phase is not None else (t * 8.5)) * 14.0 if action == "walk" else 0.0
        draw_clean_arm(ctx, -8, sh_y + 4, -10 + sw * 0.5, sh_y + 22, -6 + sw, sh_y + 38, front_sleeve, cuff, skin, skin_shade, gesture="open")

    ctx.restore()
    ctx.restore()


# --- DIEGETIC EMOTION FX LIBRARY ---
def draw_anger_vein(ctx, x, y, t, rgb=(1.0, 0.30, 0.43)):
    sc = 0.85 + 0.22 * math.sin(t * 12.0)
    ctx.save(); ctx.translate(x, y); ctx.scale(sc, sc)
    ctx.set_source_rgb(*rgb); ctx.set_line_width(3.2); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for ang in (0, math.pi * 0.5, math.pi, math.pi * 1.5):
        ctx.save(); ctx.rotate(ang)
        ctx.move_to(3.5, -9); ctx.curve_to(3.5, -4, 4, -3.5, 9, -3.5); ctx.stroke()
        ctx.restore()
    ctx.restore()




def draw_jealousy_aura(ctx, cx, cy, alpha, t, color_rgb=(0.95, 0.18, 0.36)):
    """
    v8.0 Clean Behind-Character Cold Envy / Tension Aura:
    Replaces messy face-covering crack lines with a sleek Kurzgesagt moody crimson aura + rising dark embers BEHIND the character!
    """
    if alpha <= 0.02:
        return
    ctx.save()
    pulse = 1.0 + 0.06 * math.sin(t * 5.2)
    rx, ry = 56.0 * pulse, 92.0 * pulse
    ctx.save()
    ctx.translate(cx, cy)
    ctx.scale(1.0, ry / rx)
    g = cairo.RadialGradient(0, 0, 8, 0, 0, rx)
    g.add_color_stop_rgba(0.0, *color_rgb, 0.36 * alpha)
    g.add_color_stop_rgba(0.55, color_rgb[0] * 0.45, 0.04, 0.14, 0.24 * alpha)
    g.add_color_stop_rgba(1.0, 0.08, 0.02, 0.08, 0.0)
    ctx.arc(0, 0, rx, 0, math.tau)
    ctx.set_source(g)
    ctx.fill()
    ctx.restore()
    # Subtle moody rising wisps strictly outside silhouette
    for i in range(6):
        prog = ((t * 0.55 + i * 0.17) % 1.0)
        ang = -math.pi * 0.85 + (i / 5.0) * math.pi * 0.70
        wx = cx + math.cos(ang) * (36 + prog * 18) + math.sin(t * 3.0 + i) * 5.0
        wy = cy + 35 - prog * 135
        wa = math.sin(prog * math.pi) * 0.42 * alpha
        r = 3.2 + (1.0 - prog) * 3.5
        ctx.arc(wx, wy, r, 0, math.tau)
        ctx.set_source_rgba(*color_rgb, wa)
        ctx.fill()
    ctx.restore()


def draw_lightbulb_fx(ctx, x, y, prog, t):
    if prog <= 0.01:
        return
    sc = kl.ease_out_back(kl.clamp(prog, 0.0, 1.0))
    ctx.save(); ctx.translate(x, y - 5.0 * math.sin(t * 4.0)); ctx.scale(sc, sc)
    g = cairo.RadialGradient(0, 0, 4, 0, 0, 46)
    g.add_color_stop_rgba(0.0, 1.0, 0.94, 0.52, 0.72)
    g.add_color_stop_rgba(1.0, 1.0, 0.82, 0.30, 0.0)
    ctx.arc(0, 0, 46, 0, math.tau); ctx.set_source(g); ctx.fill()
    ctx.set_source_rgba(1.0, 0.92, 0.50, 0.92); ctx.set_line_width(2.6); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(6):
        ang = -math.pi * 0.85 + i * (math.pi * 0.7 / 5.0)
        r0, r1 = 18, 26 + 3 * math.sin(t * 8.0 + i)
        ctx.move_to(math.cos(ang) * r0, math.sin(ang) * r0); ctx.line_to(math.cos(ang) * r1, math.sin(ang) * r1); ctx.stroke()
    ctx.arc(0, -2, 12, 0, math.tau); ctx.set_source_rgb(1.0, 0.92, 0.42); ctx.fill()
    kl.round_rect(ctx, -5, 8, 10, 7, 2); ctx.set_source_rgb(0.65, 0.70, 0.78); ctx.fill()
    ctx.restore()


def draw_live_bubble(ctx, W, cx, y, text, accent_rgb, prog, tail_dx=0, active_amp=0.0):
    if prog <= 0.01:
        return
    sc = kl.ease_out_back(kl.clamp(prog, 0.0, 1.0)) * (1.0 + 0.025 * active_amp)
    ctx.select_font_face(cse.resolve_brand_font("display"), cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(21.5)
    bw = ctx.text_extents(text).width + 38
    bh = 46
    cx_clamped = kl.clamp(cx, 24 + bw * 0.5, W - 24 - bw * 0.5)
    ctx.save(); ctx.translate(cx_clamped, y); ctx.scale(sc, sc)
    if active_amp > 0.05:
        pad_g = 7 if mood in ("calm", "whisper") else 4
        kl.round_rect(ctx, -bw * 0.5 - pad_g, -bh * 0.5 - pad_g, bw + pad_g * 2, bh + pad_g * 2, 18 + pad_g * 0.4)
        ctx.set_source_rgba(*accent_rgb, (0.34 if mood in ("calm", "whisper") else 0.28) * active_amp); ctx.fill()
    if mood in ("angry", "shock") and active_amp > 0.25:
        # Expressive radial tension ticks at outer bubble corners
        ctx.set_source_rgba(*accent_rgb, 0.88 * active_amp); ctx.set_line_width(2.6); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for sx in (-1, 1):
            for ang in (-0.65, -0.25):
                x0 = sx * (bw * 0.5 + 6); y0 = -bh * 0.45
                ctx.move_to(x0, y0); ctx.line_to(x0 + sx * 12 * math.cos(ang), y0 + 12 * math.sin(ang))
        ctx.stroke()
    kl.round_rect(ctx, -bw * 0.5, -bh * 0.5 + 4, bw, bh, 16)
    ctx.set_source_rgba(0, 0, 0, 0.36); ctx.fill()
    tx = kl.clamp(tail_dx, -bw * 0.32, bw * 0.32)
    ctx.move_to(tx - 10, bh * 0.5 - 2); ctx.line_to(tx + 10, bh * 0.5 - 2); ctx.line_to(tx, bh * 0.5 + 13); ctx.close_path()
    ctx.set_source_rgb(0.99, 0.99, 1.0); ctx.fill()
    kl.round_rect(ctx, -bw * 0.5, -bh * 0.5, bw, bh, 16)
    ctx.set_source_rgb(0.99, 0.99, 1.0); ctx.fill()
    kl.round_rect(ctx, -bw * 0.5, -bh * 0.5, bw, bh, 16)
    ctx.set_source_rgb(*accent_rgb); ctx.set_line_width(3.0 + 1.2 * active_amp); ctx.stroke()
    kl.draw_stroked_text(ctx, 0, 7, text, 21.0, kl.hex_rgb("#111827"), stroke_w=0, family="Quicksand")
    ctx.restore()


# --- v3.1 CINEMA UPGRADES: REACTION PUNCH-IN, WORD-POP, REACTIVE DIVIDER & SYMMETRICAL CTA ---

def apply_camera_rig_v2(ctx, W, panel_y, panel_h, st, sdur, shake_events=None, punch_shots=None, t=0.0, zoom_amt=0.085, pan_dir=1.0):
    """Smooth Ken Burns push-in + damped shake + optional close-up reaction punch-ins [(t0, t1, tx, ty, zoom), ...]."""
    cam_zoom = 1.00 + zoom_amt * kl.clamp(st / max(0.01, sdur), 0.0, 1.0)
    cam_pan_x = math.sin(st * 0.45) * 8.0 * pan_dir
    cx_focus = W * 0.5
    cy_focus = panel_y + panel_h * 0.53

    if punch_shots:
        for t0, t1, tx, ty, pzoom in punch_shots:
            if t0 <= t <= t1:
                u_in = kl.ease_out_cubic(kl.clamp((t - t0) / 0.25, 0.0, 1.0))
                u_out = kl.ease_in_out(kl.clamp((t1 - t) / 0.25, 0.0, 1.0))
                w = min(u_in, u_out)
                cam_zoom = kl.lerp(cam_zoom, pzoom, w)
                cx_focus = kl.lerp(cx_focus, tx, w)
                cy_focus = kl.lerp(cy_focus, ty, w)

    shake_x, shake_y = 0.0, 0.0
    if shake_events:
        for sh_t, amp in shake_events:
            if sh_t <= t <= sh_t + 0.95:
                decay = math.exp(-(t - sh_t) * 5.0)
                shake_x += math.sin(t * 76.0) * amp * decay
                shake_y += math.cos(t * 68.0) * (amp * 0.65) * decay

    ctx.rectangle(0, panel_y, W, panel_h)
    ctx.clip()
    ctx.translate(W * 0.5 + cam_pan_x + shake_x, panel_y + panel_h * 0.53 + shake_y)
    ctx.scale(cam_zoom, cam_zoom)
    ctx.translate(-cx_focus, -cy_focus)


def draw_reactive_divider(ctx, W, mid_y=640, top_pulse=0.0, bot_pulse=0.0, top_col=(1.0, 0.30, 0.43), bot_col=(0.17, 0.90, 0.72)):
    """Split divider that pulses crimson on conflict or warm emerald/gold on trust gain."""
    ctx.set_source_rgb(*kl.hex_rgb("#0B101D"))
    ctx.rectangle(0, mid_y - 4, W, 8); ctx.fill()
    if top_pulse > 0.02:
        ctx.set_source_rgba(*top_col, 0.75 * top_pulse)
        ctx.rectangle(0, mid_y - 5, W, 2.5); ctx.fill()
    if bot_pulse > 0.02:
        ctx.set_source_rgba(*bot_col, 0.80 * bot_pulse)
        ctx.rectangle(0, mid_y + 2.5, W, 2.5); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, 0.16)
    ctx.rectangle(0, mid_y - 4, W, 1.2); ctx.rectangle(0, mid_y + 2.8, W, 1.2); ctx.fill()


def draw_symmetrical_moral_cta(ctx, W, mid_y, mode, alpha, sc, top_line, top_bold, bot_line, bot_bold, question, left_btn, right_btn, footer_txt, left_col, right_col):
    """Guaranteed symmetrical 196px Moral Card or 210px Poll CTA Card with generous vertical padding."""
    ctx.save()
    ctx.translate(W * 0.5, mid_y); ctx.scale(sc, sc)
    if mode == "moral":
        kl.round_rect(ctx, -324, -98, 648, 196, 26)
        ctx.set_source_rgba(0.05, 0.07, 0.13, 0.96 * alpha); ctx.fill()
        kl.round_rect(ctx, -324, -98, 648, 196, 26)
        ctx.set_source_rgba(1, 1, 1, 0.24 * alpha); ctx.set_line_width(2.2); ctx.stroke()
        kl.draw_stroked_text(ctx, 0, -46, top_line, 23, (0.94, 0.95, 0.98), stroke_w=0, family="Quicksand")
        kl.draw_stroked_text(ctx, 0, -12, top_bold, 31, left_col, stroke_w=0, family="Quicksand")
        kl.draw_stroked_text(ctx, 0, 30, bot_line, 23, (0.94, 0.95, 0.98), stroke_w=0, family="Quicksand")
        kl.draw_stroked_text(ctx, 0, 64, bot_bold, 31, right_col, stroke_w=0, family="Quicksand")
    else:
        kl.round_rect(ctx, -315, -105, 630, 210, 26)
        ctx.set_source_rgba(0.05, 0.07, 0.13, 0.96 * alpha); ctx.fill()
        kl.round_rect(ctx, -315, -105, 630, 210, 26)
        ctx.set_source_rgba(1.0, 0.84, 0.42, 0.88 * alpha); ctx.set_line_width(2.5); ctx.stroke()
        kl.draw_stroked_text(ctx, 0, -44, question, 26, (1.0, 1.0, 1.0), stroke_w=0, family="Quicksand")
        kl.round_rect(ctx, -218, -14, 196, 50, 16)
        ctx.set_source_rgba(*left_col, 0.94 * alpha); ctx.fill()
        kl.draw_stroked_text(ctx, -120, 19, left_btn, 23, (1, 1, 1), stroke_w=0, family="Quicksand")
        kl.round_rect(ctx, 22, -14, 196, 50, 16)
        ctx.set_source_rgba(*right_col, 0.94 * alpha); ctx.fill()
        kl.draw_stroked_text(ctx, 120, 19, right_btn, 23, kl.hex_rgb("#07221B"), stroke_w=0, family="Quicksand")
        kl.draw_stroked_text(ctx, 0, 74, footer_txt, 18, kl.hex_rgb("#FFD166"), stroke_w=0, family="Quicksand")
    ctx.restore()


def draw_ambient_wall_clock(ctx, x, y, t, r=20.0):
    """Animated ticking wall clock prop for interior rooms."""
    ctx.save(); ctx.translate(x, y)
    ctx.arc(0, 0, r + 3, 0, math.tau); ctx.set_source_rgba(0.08, 0.06, 0.14, 0.65); ctx.fill()
    ctx.arc(0, 0, r, 0, math.tau); ctx.set_source_rgb(0.97, 0.96, 0.94); ctx.fill()
    ctx.set_source_rgb(0.18, 0.20, 0.30); ctx.set_line_width(2.2); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    sec_a = (t * 0.8) % math.tau
    ctx.move_to(0, 0); ctx.line_to(0, -r * 0.55)
    ctx.move_to(0, 0); ctx.line_to(math.sin(sec_a) * r * 0.70, -math.cos(sec_a) * r * 0.70)
    ctx.stroke()
    ctx.restore()


# --- v3.4 CINEMA HELPERS: ZERO-MOONWALK STRIDE, FOREGROUND BOKEH & LIVING BACKGROUND ---

def stride_phase(dist_traveled, stride_px=24.0):
    """Always pass monotonically INCREASING cumulative travel distance abs(x - x_start) -> ZERO moonwalk!"""
    return abs(dist_traveled) / max(1.0, stride_px)


def draw_foreground_bokeh(ctx, W, H, pan_x, sun_a, u_loop):
    """Out-of-focus foreground light bokeh orbs gliding at 1.5x parallax for 3D cinema depth (exact periodic wrap)."""
    if sun_a <= 0.05:
        return
    orbs = [(95, 1140, 38), (620, 1185, 44), (310, 1215, 28), (520, 145, 32)]
    for oi, (ox0, oy0, r) in enumerate(orbs):
        ox = ((ox0 - pan_x * 1.5 - u_loop * W) % (W + 160)) - 80
        g = cairo.RadialGradient(ox, oy0, r * 0.1, ox, oy0, r)
        col = (1.0, 0.93, 0.68) if oi % 2 == 0 else (0.55, 0.95, 0.85)
        g.add_color_stop_rgba(0.0, *col, 0.16 * sun_a)
        g.add_color_stop_rgba(0.7, *col, 0.08 * sun_a)
        g.add_color_stop_rgba(1.0, *col, 0.0)
        ctx.arc(ox, oy0, r, 0, math.tau); ctx.set_source(g); ctx.fill()


def draw_flying_birds(ctx, W, u_loop, alpha):
    """Minimalist Kurzgesagt birds gliding peacefully across the sky (exact 1-period wrap!)."""
    if alpha <= 0.05:
        return
    ctx.set_source_rgba(0.14, 0.24, 0.36, 0.52 * alpha)
    ctx.set_line_width(2.2); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for bi, (bx0, by0, sc) in enumerate([(140, 290, 1.0), (175, 272, 0.82), (205, 298, 0.72)]):
        bx = ((bx0 + u_loop * (W + 240)) % (W + 240)) - 120
        by = by0 + math.sin(u_loop * math.tau * 6.0 + bi) * 8.0
        flap = math.sin(u_loop * math.tau * 22.0 + bi * 1.4) * 5.5 * sc
        ctx.move_to(bx - 10 * sc, by + flap)
        ctx.curve_to(bx - 4 * sc, by - 5 * sc, bx - 1 * sc, by - 2 * sc, bx, by)
        ctx.curve_to(bx + 1 * sc, by - 2 * sc, bx + 4 * sc, by - 5 * sc, bx + 10 * sc, by + flap)
        ctx.stroke()


def draw_window_cat(ctx, x, y, t, alpha):
    """Cozy curled-up cat silhouette sitting in a shop window with blinking eyes & gently wagging tail."""
    if alpha <= 0.10:
        return
    ctx.save(); ctx.translate(x, y)
    # Cat body & head
    ctx.set_source_rgba(0.16, 0.14, 0.22, 0.88 * alpha)
    ctx.save(); ctx.scale(1.25, 0.85); ctx.arc(0, 0, 10, 0, math.tau); ctx.fill(); ctx.restore()
    ctx.arc(-8, -9, 7.2, 0, math.tau); ctx.fill()
    # Pointy ears
    ctx.move_to(-14, -13); ctx.line_to(-12, -21); ctx.line_to(-8, -15); ctx.close_path(); ctx.fill()
    ctx.move_to(-8, -15); ctx.line_to(-4, -21); ctx.line_to(-2, -13); ctx.close_path(); ctx.fill()
    # Gentle tail curl
    ctx.set_line_width(3.0); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    tw = math.sin(t * 2.5) * 4.0
    ctx.move_to(10, 2); ctx.curve_to(18, -2 + tw, 20, -10 + tw, 15, -12 + tw); ctx.stroke()
    # Tiny glowing golden eyes (blink every 4s)
    if (t % 4.0) < 3.85:
        ctx.set_source_rgba(1.0, 0.86, 0.40, alpha)
        ctx.arc(-10.5, -9.5, 1.3, 0, math.tau); ctx.arc(-5.8, -9.5, 1.3, 0, math.tau); ctx.fill()
    ctx.restore()


# --- v4.0 CINEMA STUDIO: POSE BLENDER, 3-LAYER REAL OPTICAL DOF & COLD-OPEN HOOK ---

class PoseBlender:
    """Smooth spring-damped state interpolator so pose transitions never snap in 1 frame."""
    def __init__(self, **defaults):
        self.state = dict(defaults)

    def step(self, dt, speed=9.5, **targets):
        alpha = 1.0 - math.exp(-speed * max(1e-4, dt))
        for k, v in targets.items():
            cur = self.state.get(k, v)
            self.state[k] = cur + (v - cur) * alpha
        return self.state


class CinemaDepthCompositor:
    """
    Real 3-Layer Optical Depth-of-Field (Rack Focus) Compositor:
    - far_surf: distant sky, clouds, haze skyline (blurred via cv2.GaussianBlur)
    - mid_surf: main architecture, characters, props (razor sharp or rack-focused)
    - fg_surf: foreground bokeh, reeds, HUD overlays (soft optical foreground blur)
    """
    def __init__(self, W, H):
        import cv2, numpy as np
        self.W, self.H = W, H
        self._cv2, self._np = cv2, np
        self.far_surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        self.mid_surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        self.fg_surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)

    def clear_all(self):
        for s in (self.far_surf, self.mid_surf, self.fg_surf):
            c = cairo.Context(s)
            c.set_operator(cairo.OPERATOR_CLEAR)
            c.paint()

    def _to_bgra(self, surf):
        return self._np.frombuffer(surf.get_data(), dtype=self._np.uint8).reshape((self.H, self.W, 4)).copy()

    def _alpha_over(self, dst_bgr, src_bgra):
        a = src_bgra[:, :, 3:4].astype(self._np.float32) / 255.0
        # Cairo ARGB32 is premultiplied alpha
        return self._np.clip(dst_bgr.astype(self._np.float32) * (1.0 - a) + src_bgra[:, :, :3].astype(self._np.float32), 0, 255).astype(self._np.uint8)

    def composite_bgr(self, far_sigma=2.0, mid_sigma=0.0, fg_sigma=3.5):
        cv2 = self._cv2
        far = self._to_bgra(self.far_surf)[:, :, :3]
        mid = self._to_bgra(self.mid_surf)
        fg = self._to_bgra(self.fg_surf)
        if far_sigma > 0.2:
            far = cv2.GaussianBlur(far, (0, 0), far_sigma)
        if mid_sigma > 0.2:
            mid = cv2.GaussianBlur(mid, (0, 0), mid_sigma)
        if fg_sigma > 0.2:
            fg = cv2.GaussianBlur(fg, (0, 0), fg_sigma)
        out = self._alpha_over(far, mid)
        out = self._alpha_over(out, fg)
        return out


def draw_cold_open_hook(ctx, W, y, headline, subline, accent_rgb, t, dur=1.75):
    """Loop-safe, auto-sized <1.8s kinetic Cold-Open hook banner (zero-morph Frame 0 safe when started at t>=0.05s)."""
    if t < 0.0 or t > dur:
        return
    a = min(kl.clamp(t / 0.16, 0.0, 1.0), kl.clamp((dur - t) / 0.22, 0.0, 1.0))
    if a <= 0.02:
        return
    sc = kl.ease_out_back(kl.clamp(t / 0.22, 0.0, 1.0))
    ctx.select_font_face(cse.resolve_brand_font("display"), cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(29.0)
    w_h = ctx.text_extents(headline).width
    ctx.set_font_size(17.5)
    w_s = ctx.text_extents(subline).width if subline else 0.0
    bw = kl.clamp(max(w_h, w_s, 300.0) + 68.0, 360.0, W - 48.0)
    bh = 102.0 if subline else 70.0
    ctx.save(); ctx.translate(W * 0.5, y); ctx.scale(sc, sc)
    kl.round_rect(ctx, -bw * 0.5, -bh * 0.5 + 6, bw, bh, 20); ctx.set_source_rgba(0.0, 0.0, 0.0, 0.40 * a); ctx.fill()
    kl.round_rect(ctx, -bw * 0.5, -bh * 0.5, bw, bh, 20); ctx.set_source_rgba(0.04, 0.06, 0.12, 0.94 * a); ctx.fill()
    kl.round_rect(ctx, -bw * 0.5, -bh * 0.5, bw, bh, 20); ctx.set_source_rgba(*accent_rgb, 0.92 * a); ctx.set_line_width(2.6); ctx.stroke()
    if subline:
        kl.draw_stroked_text(ctx, 0, -6, headline, 29.0, (1.0, 1.0, 1.0), stroke_w=0, family="Quicksand")
        kl.draw_stroked_text(ctx, 0, 29, subline, 17.5, kl.hex_rgb("#FFD166"), stroke_w=0, family="Quicksand")
    else:
        kl.draw_stroked_text(ctx, 0, 10, headline, 29.0, (1.0, 1.0, 1.0), stroke_w=0, family="Quicksand")
    ctx.restore()


# --- v4.1 PYXISLEARN UNIVERSE EASTER EGGS (Cross-Episode Continuity!) ---

def draw_easter_egg_roots_book(ctx, x, y, alpha=1.0):
    """Subtle featured book display referencing Episode 'Invisible Roots'."""
    if alpha <= 0.1:
        return
    ctx.save(); ctx.translate(x, y)
    kl.round_rect(ctx, -11, -16, 22, 30, 3)
    ctx.set_source_rgba(0.08, 0.22, 0.28, 0.92 * alpha); ctx.fill()
    kl.round_rect(ctx, -11, -16, 22, 30, 3)
    ctx.set_source_rgba(0.96, 0.82, 0.40, 0.85 * alpha); ctx.set_line_width(1.2); ctx.stroke()
    # Tiny glowing green tree crown + golden roots icon
    ctx.arc(0, -7, 5.5, 0, math.tau); ctx.set_source_rgba(0.18, 0.88, 0.68, alpha); ctx.fill()
    ctx.set_source_rgba(0.96, 0.82, 0.40, 0.9 * alpha); ctx.set_line_width(1.3)
    ctx.move_to(0, -1); ctx.line_to(0, 9); ctx.move_to(0, 4); ctx.line_to(-4, 9); ctx.move_to(0, 4); ctx.line_to(4, 9); ctx.stroke()
    ctx.restore()


def draw_easter_egg_jar_poster(ctx, x, y, alpha=1.0):
    """Tiny framed café wall art teasing upcoming 'The Compound Jar' episode."""
    if alpha <= 0.1:
        return
    ctx.save(); ctx.translate(x, y)
    kl.round_rect(ctx, -14, -18, 28, 36, 3)
    ctx.set_source_rgba(0.16, 0.12, 0.24, 0.88 * alpha); ctx.fill()
    kl.round_rect(ctx, -11, -15, 22, 30, 2)
    ctx.set_source_rgba(0.98, 0.94, 0.86, 0.90 * alpha); ctx.fill()
    # Tiny golden jar silhouette
    kl.round_rect(ctx, -6, -6, 12, 16, 3)
    ctx.set_source_rgba(0.96, 0.74, 0.24, 0.85 * alpha); ctx.fill()
    kl.round_rect(ctx, -5, -10, 10, 4, 1)
    ctx.set_source_rgba(0.45, 0.30, 0.20, 0.90 * alpha); ctx.fill()
    ctx.restore()


def draw_easter_egg_distant_plane(ctx, W, u_loop, alpha=1.0):
    """Subtle distant golden paper airplane from 'The Invisible Weight' gliding high across the sky (exact 1-period wrap!)."""
    if alpha <= 0.08:
        return
    px = ((360 + u_loop * (W + 260)) % (W + 260)) - 130
    py = 185 + math.sin(u_loop * math.tau * 2.0) * 18.0
    ctx.save(); ctx.translate(px, py); ctx.rotate(-0.12)
    ctx.move_to(13, 0); ctx.line_to(-10, -7); ctx.line_to(-5, 0); ctx.line_to(-10, 7); ctx.close_path()
    ctx.set_source_rgba(1.0, 0.96, 0.80, 0.80 * alpha); ctx.fill()
    ctx.restore()


def draw_editorial_card(ctx, W, cy, kicker, headline, subline, accent_rgb, alpha=1.0, sc=1.0, cta_pill=None):
    """
    Auto-sized high-contrast editorial Moral/CTA card (never too big, never cramped!):
    - Measures exact text widths to size box cleanly with balanced 28px padding
    - Enforces crisp 3-tier typographic hierarchy (muted kicker -> bold Inter Display hero -> gold/mint subline or CTA pill)
    """
    if alpha <= 0.02:
        return
    # Measure widths
    ctx.select_font_face(cse.resolve_brand_font("display"), cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(20.0)
    w_k = ctx.text_extents(kicker).width if kicker else 0.0
    ctx.select_font_face(cse.resolve_brand_font("display"), cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(28.5)
    w_h = ctx.text_extents(headline).width if headline else 0.0
    ctx.select_font_face(cse.resolve_brand_font("display"), cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(18.5)
    w_s = ctx.text_extents(subline).width if subline else 0.0

    w_p = 0.0
    if cta_pill:
        ctx.select_font_face(cse.resolve_brand_font("display"), cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(19.0)
        w_p = ctx.text_extents(cta_pill).width + 52.0
    box_w = kl.clamp(max(w_k, w_h, w_s, w_p, 300.0) + 76.0, 380.0, W - 56.0)
    box_h = 166.0 if not cta_pill else 174.0

    ctx.save()
    ctx.translate(W * 0.5, cy)
    ctx.scale(sc, sc)

    # Soft elevated drop shadow
    kl.round_rect(ctx, -box_w * 0.5, -box_h * 0.5 + 8, box_w, box_h, 22)
    ctx.set_source_rgba(0.0, 0.0, 0.0, 0.42 * alpha); ctx.fill()

    # Frosted deep-obsidian glass body
    kl.round_rect(ctx, -box_w * 0.5, -box_h * 0.5, box_w, box_h, 22)
    ctx.set_source_rgba(0.04, 0.06, 0.12, 0.94 * alpha); ctx.fill()

    # Crisp accent border + subtle top inner highlight hairline
    kl.round_rect(ctx, -box_w * 0.5, -box_h * 0.5, box_w, box_h, 22)
    ctx.set_source_rgba(*accent_rgb, 0.85 * alpha); ctx.set_line_width(2.2); ctx.stroke()
    ctx.set_source_rgba(1.0, 1.0, 1.0, 0.14 * alpha); ctx.set_line_width(1.2)
    ctx.move_to(-box_w * 0.42, -box_h * 0.5 + 1.5); ctx.line_to(box_w * 0.42, -box_h * 0.5 + 1.5); ctx.stroke()

    if not cta_pill:
        # 3-Tier Editorial Moral Hierarchy
        kl.draw_stroked_text(ctx, 0, -34, kicker, 20.0, (0.86, 0.90, 0.96), stroke_w=0, family="Quicksand")
        kl.draw_stroked_text(ctx, 0, 8, headline, 28.5, (1.0, 1.0, 1.0), stroke_w=0, family="Quicksand")
        kl.draw_stroked_text(ctx, 0, 48, subline, 18.5, accent_rgb, stroke_w=0, family="Quicksand")
    else:
        # Clean CTA Hierarchy with crisp pill badge
        kl.draw_stroked_text(ctx, 0, -38, headline, 23.5, (1.0, 1.0, 1.0), stroke_w=0, family="Quicksand")
        ctx.select_font_face(cse.resolve_brand_font("display"), cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(19.0)
        pw = max(210.0, ctx.text_extents(cta_pill).width + 44.0)
        kl.round_rect(ctx, -pw * 0.5, -10, pw, 42, 14)
        ctx.set_source_rgba(*accent_rgb, 0.95 * alpha); ctx.fill()
        kl.draw_stroked_text(ctx, 0, 18, cta_pill, 18.5, kl.hex_rgb("#071E18"), stroke_w=0, family="Quicksand")
        if subline:
            kl.draw_stroked_text(ctx, 0, 62, subline, 15.5, kl.hex_rgb("#FFD166"), stroke_w=0, family="Quicksand")
    ctx.restore()


# --- v4.5 NATURAL MULTI-DEPTH CINEMATIC RAIN ENGINE ---

def draw_natural_rain(ctx, x0, x1, y_top, y_bot, u_loop, alpha=1.0, wind_angle=-0.18, roof_y=None, roof_x1=None):
    """
    Organic 2-depth cinematic rain with tapered translucent gradient streaks (ZERO grid look, exact u_loop wrap!):
    - Clipped cleanly to exterior open-air region [x0..x1, y_top..y_bot] so rain NEVER falls through solid roofs!
    - Optional roof_y/roof_x1 adds tiny natural splash arcs bouncing off an exposed train/building roof.
    """
    if alpha <= 0.03:
        return
    ctx.save()
    ctx.rectangle(x0, y_top, x1 - x0, y_bot - y_top)
    ctx.clip()
    span_x = max(1.0, x1 - x0)
    span_y = max(1.0, y_bot - y_top)
    dx_unit = math.sin(wind_angle)
    dy_unit = math.cos(wind_angle)

    # Layer A (Far soft mist rain — thinner, slower 2x periodic wrap) & Layer B (Near crisp streaks — 4x periodic wrap)
    for layer, count, speed_mult, min_len, max_len, lw, base_a in [
        (0, 68, 2.0, 18.0, 34.0, 0.95, 0.16),
        (1, 52, 4.0, 32.0, 62.0, 1.35, 0.28),
    ]:
        ctx.set_line_width(lw)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(count):
            # Deterministic non-grid hash
            h1 = math.sin(i * 127.1 + layer * 311.7) * 43758.5453
            h2 = math.sin(i * 269.5 + layer * 183.3) * 43758.5453
            h3 = math.sin(i * 419.2 + layer * 97.1) * 43758.5453
            fx = h1 - math.floor(h1)
            fy = h2 - math.floor(h2)
            fl = h3 - math.floor(h3)

            length = min_len + fl * (max_len - min_len)
            # Exact integer loop wrap along slanted fall vector
            travel = u_loop * speed_mult
            ry = y_top + ((fy + travel) % 1.0) * (span_y + 80.0) - 40.0
            rx = x0 + ((fx + travel * dx_unit * (span_y / span_x)) % 1.0) * (span_x + 120.0) - 60.0

            x_tail = rx - dx_unit * length
            y_tail = ry - dy_unit * length
            g = cairo.LinearGradient(x_tail, y_tail, rx, ry)
            g.add_color_stop_rgba(0.0, 0.78, 0.88, 1.0, 0.0)
            g.add_color_stop_rgba(0.65, 0.80, 0.90, 1.0, base_a * alpha * 0.55)
            g.add_color_stop_rgba(1.0, 0.92, 0.96, 1.0, base_a * alpha)
            ctx.set_source(g)
            ctx.move_to(x_tail, y_tail)
            ctx.line_to(rx, ry)
            ctx.stroke()

    # Subtle micro-splashes bouncing off exposed train roof!
    if roof_y is not None and roof_x1 is not None:
        ctx.set_line_width(1.1)
        for si in range(14):
            hs = math.sin(si * 73.1) * 43758.5453
            fs = hs - math.floor(hs)
            sx = x0 + fs * max(10.0, roof_x1 - x0)
            phase = (u_loop * 12.0 + fs * 5.0) % 1.0
            if phase < 0.45:
                pu = phase / 0.45
                ctx.set_source_rgba(0.85, 0.92, 1.0, 0.35 * (1.0 - pu) * alpha)
                ctx.move_to(sx - 4 * pu, roof_y - 6 * math.sin(pu * math.pi))
                ctx.line_to(sx - 7 * pu, roof_y - 2 * pu)
                ctx.move_to(sx + 4 * pu, roof_y - 6 * math.sin(pu * math.pi))
                ctx.line_to(sx + 7 * pu, roof_y - 2 * pu)
                ctx.stroke()
    ctx.restore()


# --- v5.0 MULTI-SHOT CINEMA CAMERA ENGINE (Wide / Medium Close-Up / Dynamic Tracking) ---

class MultiShotCamera:
    """
    Smooth spring-damped cinema camera supporting multi-shot framing:
    - Wide Shot (zoom=1.0, fx=W*0.5, fy=H*0.58)
    - Medium Close-Up (zoom=1.38..1.50, fx=char_x, fy=char_head_y)
    - Dynamic Tracking Pan following character leaps or runs
    """
    def __init__(self, W, H, zoom=1.0, fx=None, fy=None):
        self.W, self.H = W, H
        self.zoom = zoom
        self.fx = W * 0.5 if fx is None else fx
        self.fy = H * 0.58 if fy is None else fy

    def step(self, dt, target_zoom, target_fx, target_fy, speed=7.5, snap=False):
        if snap:
            self.zoom, self.fx, self.fy = target_zoom, target_fx, target_fy
        else:
            a = 1.0 - math.exp(-speed * max(1e-4, dt))
            self.zoom += (target_zoom - self.zoom) * a
            self.fx += (target_fx - self.fx) * a
            self.fy += (target_fy - self.fy) * a
        return self.zoom, self.fx, self.fy

    def apply(self, ctx, shake_x=0.0, shake_y=0.0, drift_t=None, drift_amp=0.0):
        dx_d = math.sin(drift_t * 1.9) * drift_amp if (drift_t is not None and drift_amp > 0.0) else 0.0
        dy_d = math.cos(drift_t * 1.4) * drift_amp * 0.7 if (drift_t is not None and drift_amp > 0.0) else 0.0
        ctx.translate(self.W * 0.5 + shake_x + dx_d, self.H * 0.56 + shake_y + dy_d)
        ctx.scale(self.zoom, self.zoom)
        ctx.translate(-self.fx, -self.fy)

    def project_to_screen(self, wx, wy):
        """Convert world (wx, wy) to screen-space (sx, sy) for exact speech-bubble tail targeting!"""
        sx = self.W * 0.5 + (wx - self.fx) * self.zoom
        sy = self.H * 0.56 + (wy - self.fy) * self.zoom
        return sx, sy


def draw_dynamic_vignette(ctx, W, H, strength=0.35, tint_rgb=(0.03, 0.02, 0.08)):
    """Smooth tension-reactive radial vignette (tightens cold during peak drama, opens warm on relief)."""
    if strength <= 0.02:
        return
    cx, cy = W * 0.5, H * 0.52
    g = cairo.RadialGradient(cx, cy, W * 0.28, cx, cy, max(W, H) * 0.72)
    g.add_color_stop_rgba(0.0, *tint_rgb, 0.0)
    g.add_color_stop_rgba(0.65, *tint_rgb, 0.18 * strength)
    g.add_color_stop_rgba(1.0, *tint_rgb, 0.72 * strength)
    ctx.set_source(g); ctx.rectangle(0, 0, W, H); ctx.fill()


def anticipation_squash(t, action_t, ant_dur=0.16, mag=0.12):
    """Disney/Pixar anticipation dip (0.16s before leap/run) -> crisp stretch on launch -> damped settle."""
    dt = t - action_t
    if -ant_dur <= dt < 0.0:
        u = (dt + ant_dur) / ant_dur
        s = math.sin(u * math.pi) * mag
        return 1.0 + s, 1.0 - s, s * 18.0
    elif 0.0 <= dt <= 0.45:
        u = dt / 0.45
        w = -math.sin(u * math.pi * 2.0) * math.exp(-u * 4.5) * mag
        return 1.0 + w, 1.0 - w, 0.0
    return 1.0, 1.0, 0.0


def draw_living_crowd(ctx, W, ground_y, t, beat, count=3, u_loop=0.0, light_dir_x=0.5, ambient_tint=None, ambient_mix=0.0):
    """Smart v7.0 background crowd generator (auto-diverse presets, 3/4 side-profile, Zero-Moonwalk!)."""
    roles = ["passerby", "teen", "creative", "athlete", "scholar", "coworker"]
    for i in range(count):
        role = roles[i % len(roles)]
        direction = 1 if i % 2 == 0 else -1
        speed = 95.0 + (i % 3) * 18.0
        span = W + 240.0
        prog = (u_loop + i * (1.0 / max(1, count))) % 1.0
        cx = (-120.0 + prog * span) if direction == 1 else (W + 120.0 - prog * span)
        dist = prog * span
        draw_studio_character(
            ctx, cx, ground_y, role, "walk", "neutral", t, beat,
            facing=direction, scale=1.18 + (i % 2) * 0.06,
            walk_phase=stride_phase(dist, 24.0), vel_x=direction * speed,
            light_dir_x=light_dir_x, ambient_tint=ambient_tint, ambient_mix=ambient_mix
        )


def draw_bg_character_from_rig(
    ctx, cx, ground_y, role, action, expr, t, beat,
    facing=1, scale=0.74, seated=True, custom_preset=None,
    depth_tint=(0.18, 0.16, 0.30), depth_mix=0.32,
    eye_dx=0.0, eye_dy=0.0, head_nod=0.0, sip_prog=0.0, prop_fn=None
):
    """
    v9.0 Style-Unified Background Character Helper:
    Renders background patrons using the EXACT same `draw_studio_character` rig (consistent Kurzgesagt proportions,
    hairstyles, outfits & grounded seated posture) softly blended into room depth atmosphere!
    """
    draw_studio_character(
        ctx, cx, ground_y, role, action, expr, t, beat,
        facing=facing, scale=scale, seated=seated,
        custom_preset=custom_preset,
        eye_dx=eye_dx, eye_dy=eye_dy, head_nod=head_nod,
        sip_prog=sip_prog, prop_fn=prop_fn,
        ambient_tint=depth_tint, ambient_mix=depth_mix,
        dark_bg=0.25,
    )
