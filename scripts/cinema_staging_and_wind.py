#!/usr/bin/env python3
# PyxisMetafora v16.7.0
"""
PYXISMETAFORA v15.2 — LIVING CINEMA STAGING, WIND FIELD RIG & SPLINE MOTION ENGINE
Clean modular upgrade built on SciPy PCHIP/Cubic splines + Disney-inspired Wind Gust Rigs
+ Professional Animation Staging (Rear Two-Shot Horizon, Character Business, Stillness Contrast)
+ Optional FFmpeg Cinema Color-Grade Finishing Pass.
"""
import math
import subprocess
import cairo
import numpy as np
from scipy.interpolate import PchipInterpolator


# =============================================================================
# 1. SCIPY PCHIP SPLINE MOTION TRACK (BUTTERY-SMOOTH DISNEY/PIXAR MOTION CURVES)
# =============================================================================
class SplineMotionTrack:
    """
    Shape-preserving monotone cubic Hermite spline (SciPy PchipInterpolator) for
    buttery-smooth camera pans, character blocking, head turns, and arm reaches
    with ZERO robotic linear corners and ZERO unwanted overshoot!
    """
    def __init__(self, times: list[float], values: list[float]):
        t_arr = np.asarray(times, dtype=np.float64)
        v_arr = np.asarray(values, dtype=np.float64)
        order = np.argsort(t_arr)
        t_arr, v_arr = t_arr[order], v_arr[order]
        # Deduplicate timestamps safely
        uniq_t, idx = np.unique(t_arr, return_index=True)
        self.t = uniq_t
        self.v = v_arr[idx]
        self._fn = PchipInterpolator(self.t, self.v) if len(self.t) >= 2 else None

    def eval(self, t: float) -> float:
        if self._fn is None:
            return float(self.v[0])
        tc = max(float(self.t[0]), min(float(self.t[-1]), float(t)))
        return float(self._fn(tc))

    def velocity(self, t: float) -> float:
        if self._fn is None:
            return 0.0
        tc = max(float(self.t[0]), min(float(self.t[-1]), float(t)))
        return float(self._fn.derivative()(tc))


# =============================================================================
# 2. DISNEY-INSPIRED WIND FIELD & GUST RIG (UNIFIED HAIR + RIBBONS + LEAVES)
# =============================================================================
class WindFieldRig:
    """
    Single source of truth for atmospheric wind across a scene:
    Combines gentle ambient breeze + organic multi-octave turbulence + story-timed gusts
    so hair, scarves, wind ribbons, and drifting leaves/petals move in 100% physical sync!
    """
    def __init__(self, base: float = 0.22, gusts: list[tuple[float, float, float]] | None = None, direction: float = 1.0):
        # gusts: list of (peak_time_s, width_s, strength)
        self.base = float(base)
        self.gusts = list(gusts or [])
        self.direction = 1.0 if direction >= 0 else -1.0

    def sample(self, t: float) -> float:
        turb = 0.08 * math.sin(t * 1.4) + 0.05 * math.sin(t * 3.1 + 0.7) + 0.03 * math.cos(t * 5.3)
        g_sum = 0.0
        for gt, gw, gs in self.gusts:
            u = (t - gt) / max(0.15, gw)
            g_sum += gs * math.exp(-0.5 * u * u)
        return self.direction * max(0.0, self.base + turb + g_sum)


def draw_wind_ribbons(
    ctx,
    W: int,
    H: int,
    gy: float,
    t: float,
    wind_val: float,
    tint_rgb: tuple = (1.0, 0.94, 0.80),
    alpha: float = 0.28,
    count: int = 4,
):
    """
    Graceful Ghibli/Shinkai translucent wind-current ribbons + tiny swept motes/leaves
    that visibly express a breeze blowing across outdoor or balcony/window scenes.
    """
    strength = min(1.5, abs(wind_val))
    if strength < 0.08:
        return
    d = 1.0 if wind_val >= 0 else -1.0
    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(count):
        spd = (135.0 + i * 32.0) * (0.65 + strength * 0.85)
        span = W + 340.0
        x0 = ((i * 215.0 + t * spd * d) % span) - 170.0
        y0 = 285.0 + i * 115.0 + math.sin(t * 1.6 + i * 1.3) * 18.0
        if y0 > gy - 40:
            y0 -= 220.0
        length = 110.0 + (i % 3) * 45.0
        a_r = alpha * min(1.0, strength) * (0.55 + 0.45 * math.sin(t * 2.0 + i * 1.7))
        grad = cairo.LinearGradient(x0, y0, x0 + d * length, y0)
        grad.add_color_stop_rgba(0.0, tint_rgb[0], tint_rgb[1], tint_rgb[2], 0.0)
        grad.add_color_stop_rgba(0.5, tint_rgb[0], tint_rgb[1], tint_rgb[2], a_r)
        grad.add_color_stop_rgba(1.0, tint_rgb[0], tint_rgb[1], tint_rgb[2], 0.0)
        ctx.set_source(grad)
        ctx.set_line_width(2.6 + (i % 2) * 1.0)
        ctx.move_to(x0, y0)
        ctx.curve_to(
            x0 + d * length * 0.35, y0 - 16.0 - (i % 2) * 8.0,
            x0 + d * length * 0.70, y0 + 14.0,
            x0 + d * length, y0 - 6.0,
        )
        ctx.stroke()
        # Subtle curly tail loop on strongest gust ribbon
        if i == 1 and strength > 0.45:
            tx = x0 + d * length
            ty = y0 - 6.0
            ctx.set_source_rgba(tint_rgb[0], tint_rgb[1], tint_rgb[2], a_r * 0.75)
            ctx.arc(tx, ty - 8.0, 8.0, 0.2, math.pi * 1.45); ctx.stroke()
    ctx.restore()


# =============================================================================
# 3. CHARACTER BUSINESS & MOTIVATED STAGING (NATURAL FILM-LIKE MICRO-ACTIONS)
# =============================================================================
def eval_character_business(kind: str, t: float, t0: float = 0.0, dur: float = 2.4) -> dict:
    """
    Natural small physical actions ('Character Business') performed while talking or listening
    so characters feel like living film actors instead of static statues:
    - 'coffee_sip': gently lifts warm cup -> pauses for sip -> lowers smoothly
    - 'rail_lean': leans casually forward onto pier/balcony railing
    - 'pocket_hands': relaxed arms tucked softly near waist/pockets
    - 'horizon_glance': subtly turns head toward companion beside them, then back to horizon
    - 'deep_exhale': slow inhale rise + peaceful shoulder drop
    """
    u = max(0.0, min(1.0, (t - t0) / max(0.15, dur)))
    bell = math.sin(u * math.pi)
    smooth_bell = bell * bell * (3.0 - 2.0 * bell)
    if kind == "coffee_sip":
        # Front arm lifts cup smoothly toward chin/mouth then lowers
        a_sh = 1.45 - 0.62 * smooth_bell
        a_el = -0.35 - 0.78 * smooth_bell
        return {"arm_angles": (1.52, -0.22, a_sh, a_el), "head_nod": -0.06 * smooth_bell,
                "lean_deg": -1.0 * smooth_bell, "exhale_drop": 0.0, "glance": 0.0}
    elif kind == "rail_lean":
        return {"arm_angles": (1.18, -0.64, 1.12, -0.68), "head_nod": 0.03,
                "lean_deg": 4.2 * (0.6 + 0.4 * math.sin(t * 0.7)), "exhale_drop": 1.2, "glance": 0.0}
    elif kind == "pocket_hands":
        return {"arm_angles": (1.58, -0.18, 1.54, -0.22), "head_nod": 0.0,
                "lean_deg": -0.8, "exhale_drop": 0.5, "glance": 0.0}
    elif kind == "horizon_glance":
        return {"arm_angles": (1.46, -0.28, 1.50, -0.25), "head_nod": 0.02 * smooth_bell,
                "lean_deg": 0.0, "exhale_drop": 0.0, "glance": smooth_bell}
    else:  # "deep_exhale"
        inhale = math.sin(min(1.0, u * 2.0) * math.pi * 0.5) if u < 0.45 else math.cos(((u - 0.45) / 0.55) * math.pi * 0.5)
        return {"arm_angles": (1.50, -0.26, 1.56, -0.22), "head_nod": -0.04 * inhale + 0.05 * (1.0 - inhale),
                "lean_deg": -1.6 * inhale, "exhale_drop": 3.4 * max(0.0, 1.0 - inhale), "glance": 0.0}


def draw_rear_horizon_two_shot(
    surf,
    W: int,
    H: int,
    gy: float,
    t: float,
    rig_module,
    cse_module,
    left_preset: dict,
    right_preset: dict,
    mood_dict: dict,
    wind_val: float = 0.35,
    left_business: dict | None = None,
    right_business: dict | None = None,
    left_x: float = 278.0,
    right_x: float = 442.0,
    scale: float = 1.58,
    right_cup_col: tuple | None = (0.22, 0.76, 0.68),
    shoulder_touch_u: float = 0.0,
):
    """
    v15.2 Signature Cinema Resolution Shot — Rear Two-Shot Facing the Horizon:
    Places two characters side-by-side from BEHIND (`back_view=True`), gazing together
    at the sunrise/sea/mountains with living WindFieldRig hair sway & subtle Character Business!
    """
    lb = left_business or eval_character_business("rail_lean", t)
    rb = right_business or eval_character_business("coffee_sip", t, t0=0.0, dur=3.5)
    rim = mood_dict.get("rim", (1.0, 0.90, 0.62))
    sh = mood_dict.get("shadow", (0.14, 0.14, 0.26))
    sky_bot = mood_dict.get("sky_bot", (0.98, 0.76, 0.48))

    def _d_left(actx):
        rig_module.draw_studio_character(
            actx, left_x, gy + 54.0, "scholar", "neutral", "warm", t, (t * 96 / 60.0) % 1.0,
            facing=1, scale=scale, lean_deg=lb["lean_deg"], exhale_drop=lb["exhale_drop"],
            arm_angles=lb["arm_angles"], head_nod=lb["head_nod"], wind_gust=wind_val,
            eye_dx=lb.get("glance", 0.0), rim_col=rim, light_dir_x=0.35,
            ambient_tint=sky_bot, ambient_mix=0.10, custom_preset=left_preset, back_view=True,
        )

    def _d_right(actx):
        # Compute exact vector from right character to left character's right shoulder for tender hand-on-shoulder!
        dx_sh = (left_x + 24.0 * scale) - right_x
        dy_sh = (gy + 54.0) - (gy + 48.0) - 2.0
        rig_module.draw_studio_character(
            actx, right_x, gy + 48.0, "mentor", "neutral", "warm", t, (t * 96 / 60.0) % 1.0,
            facing=-1, scale=scale * 0.98, lean_deg=rb["lean_deg"] - shoulder_touch_u * 2.2,
            exhale_drop=rb["exhale_drop"], arm_angles=rb["arm_angles"],
            head_nod=rb["head_nod"] + shoulder_touch_u * 0.04, wind_gust=wind_val,
            eye_dx=rb.get("glance", 0.0) - shoulder_touch_u * 0.45, rim_col=rim, light_dir_x=-0.35,
            ambient_tint=sky_bot, ambient_mix=0.10, custom_preset=right_preset, back_view=True,
            rear_reach_side=(-1 if shoulder_touch_u > 0.01 else 0),
            rear_reach_u=shoulder_touch_u, rear_reach_dx=dx_sh, rear_reach_dy=dy_sh,
        )
        if right_cup_col is not None:
            anc = cse_module.get_studio_character_anchors(
                right_x, gy + 48.0, scale * 0.98, facing=-1, seated=False,
                lean_deg=rb["lean_deg"], arm_angles=rb["arm_angles"],
            )
            cse_module.draw_secondary_accessory(actx, anc, scale * 0.98, facing=-1, t=t, kind="coffee_cup_carry", col=right_cup_col)

    if shoulder_touch_u > 0.01:
        cse_module.render_lit_actor(surf, W, H, _d_left, key_rgb=rim, shadow_rgb=sh, light_dir=0.3, shade=0.09)
        cse_module.render_lit_actor(surf, W, H, _d_right, key_rgb=rim, shadow_rgb=sh, light_dir=-0.3, shade=0.09)
    else:
        cse_module.render_lit_actor(surf, W, H, _d_right, key_rgb=rim, shadow_rgb=sh, light_dir=-0.3, shade=0.09)
        cse_module.render_lit_actor(surf, W, H, _d_left, key_rgb=rim, shadow_rgb=sh, light_dir=0.3, shade=0.09)


# =============================================================================
# 4. OPTIONAL FFMPEG CINEMA COLOR-GRADE FINISHING PASS (WARM HIGHLIGHTS + CRISP EDGES)
# =============================================================================
def apply_cinema_color_grade_mp4(in_mp4: str, out_mp4: str, warmth: float = 0.04, contrast: float = 1.03):
    """
    Subtle, zero-grain FFmpeg cinema finishing pass using native `colorbalance` + mild `unsharp`
    (warm golden highlights, rich deep shadows, razor-sharp Kurzgesagt vector edges).
    """
    vf = (
        f"colorbalance=rs={-warmth*0.5:.3f}:bs={warmth*0.6:.3f}:"
        f"rh={warmth:.3f}:gh={warmth*0.4:.3f}:bh={-warmth*0.5:.3f},"
        f"eq=contrast={contrast:.3f}:saturation=1.05,"
        f"unsharp=3:3:0.35:3:3:0.0"
    )
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", in_mp4, "-vf", vf,
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart", out_mp4,
    ], check=True)
    return out_mp4


def eval_comfort_shoulder_touch(t: float, t_reach_start: float, t_reach_full: float, t_hold_end: float, t_release_end: float) -> float:
    """
    Smooth 0..1 curve for a heartfelt comforting hand-on-shoulder gesture:
    gently lifts and reaches -> rests tenderly on friend's shoulder -> releases softly.
    """
    if t <= t_reach_start or t >= t_release_end:
        return 0.0
    if t < t_reach_full:
        u = (t - t_reach_start) / max(0.1, t_reach_full - t_reach_start)
        return u * u * (3.0 - 2.0 * u)
    if t <= t_hold_end:
        return 1.0
    u = 1.0 - (t - t_hold_end) / max(0.1, t_release_end - t_hold_end)
    return u * u * (3.0 - 2.0 * u)

# =============================================================================
# 5. v15.5 EXPANDED MICRO-GESTURE REPERTOIRE (16 VARIATIONS IN 4 CATEGORIES)
# =============================================================================
MICRO_GESTURE_CATALOG = {
    "relational":  ["shoulder_touch", "arm_lean_together", "shared_toast_clink", "subtle_wave_goodbye"],
    "empathy":     ["gentle_head_tilt", "silent_nod_empathy", "double_nod_encourage", "glance_to_friend"],
    "reflection":  ["warm_hand_heart", "deep_relief_exhale", "chin_thoughtful_rest", "look_up_hope"],
    "everyday":    ["phone_or_book_close", "coffee_sip_pause", "pocket_hands_calm", "shoulder_shrug_honest"],
}


def eval_micro_gesture(
    kind: str,
    t: float,
    t_start: float,
    t_peak: float,
    t_hold_end: float,
    t_end: float,
) -> dict:
    """
    Universal emotional micro-gesture evaluator (16 expressive variations across 4 categories)
    adaptable to any episode, character mood, or camera angle (3/4 seated/standing or rear-view).
    """
    u = eval_comfort_shoulder_touch(t, t_start, t_peak, t_hold_end, t_end)
    res = {
        "u": u,
        "lean_deg": 0.0,
        "head_nod": 0.0,
        "exhale_drop": 0.0,
        "shoulder_touch_u": 0.0,
        "arm_delta": (0.0, 0.0, 0.0, 0.0),
        "expression_hint": None,
        "eye_shift": (0.0, 0.0),
    }
    if u <= 0.001:
        return res

    # --- A. Relational / Connection ---
    if kind == "shoulder_touch":
        res["shoulder_touch_u"] = u; res["lean_deg"] = -2.4 * u; res["head_nod"] = 0.03 * u
    elif kind == "arm_lean_together":
        res["lean_deg"] = -3.8 * u; res["head_nod"] = 0.04 * u; res["expression_hint"] = "warm"
    elif kind == "shared_toast_clink":
        res["lean_deg"] = 3.5 * u; res["arm_delta"] = (-0.42 * u, -0.35 * u, 0.0, 0.0); res["expression_hint"] = "happy"
    elif kind == "subtle_wave_goodbye":
        wave = math.sin(t * 7.5) * 0.14 * u
        res["arm_delta"] = (-0.65 * u, -0.55 * u + wave, 0.0, 0.0); res["expression_hint"] = "warm"
    # --- B. Empathy & Active Listening ---
    elif kind == "gentle_head_tilt":
        res["lean_deg"] = 2.8 * u; res["head_nod"] = -0.04 * u; res["expression_hint"] = "warm"
    elif kind == "silent_nod_empathy":
        res["head_nod"] = 0.08 * max(0.0, math.sin(u * math.pi * 2.0)); res["lean_deg"] = 1.6 * u
    elif kind == "double_nod_encourage":
        res["head_nod"] = 0.07 * max(0.0, math.sin(u * math.pi * 4.0)); res["lean_deg"] = 2.2 * u; res["expression_hint"] = "warm"
    elif kind == "glance_to_friend":
        res["head_nod"] = -0.02 * u; res["eye_shift"] = (1.6 * u, -0.2 * u); res["lean_deg"] = 1.4 * u
    # --- C. Reflection, Relief & Hope ---
    elif kind == "warm_hand_heart":
        res["exhale_drop"] = 3.2 * u; res["head_nod"] = 0.05 * u; res["arm_delta"] = (-0.32 * u, -0.45 * u, 0.0, 0.0); res["expression_hint"] = "relieved"
    elif kind == "deep_relief_exhale":
        res["exhale_drop"] = 6.5 * u; res["head_nod"] = 0.06 * u; res["expression_hint"] = "relieved"
    elif kind == "chin_thoughtful_rest":
        res["lean_deg"] = 2.4 * u; res["arm_delta"] = (-0.38 * u, -0.62 * u, 0.0, 0.0); res["expression_hint"] = "thoughtful"
    elif kind == "look_up_hope":
        res["head_nod"] = -0.10 * u; res["exhale_drop"] = -2.2 * u; res["eye_shift"] = (0.0, -1.5 * u); res["expression_hint"] = "calm"
    # --- D. Natural Everyday Human Business ---
    elif kind == "phone_or_book_close":
        res["exhale_drop"] = 4.0 * u; res["arm_delta"] = (0.18 * u, 0.14 * u, 0.16 * u, 0.12 * u); res["expression_hint"] = "calm"
    elif kind == "coffee_sip_pause":
        res["arm_delta"] = (-0.30 * u, -0.48 * u, 0.0, 0.0); res["head_nod"] = 0.03 * u
    elif kind == "pocket_hands_calm":
        res["lean_deg"] = -1.2 * u; res["exhale_drop"] = 2.4 * u; res["arm_delta"] = (0.12 * u, 0.08 * u, 0.12 * u, 0.08 * u)
    elif kind == "shoulder_shrug_honest":
        res["exhale_drop"] = -5.2 * math.sin(u * math.pi); res["arm_delta"] = (-0.18 * u, -0.14 * u, -0.18 * u, -0.14 * u); res["expression_hint"] = "thoughtful"
    return res


# =============================================================================
# 6. v15.5 MULTI-STYLE DRAMATIC CINEMA ENDINGS (6 VARIATIONS)
# =============================================================================
DRAMATIC_ENDING_STYLES = (
    "intimate_push_in",
    "grand_pull_back",
    "horizon_tilt_up",
    "cinema_letterbox_push",
    "dutch_settle_resolve",
    "breathing_stillness",
)


def eval_dramatic_ending(
    kind: str,
    t: float,
    t_start: float,
    t_end: float,
    zoom_base: float = 1.05,
) -> dict:
    """
    Evaluates one of 6 distinct cinema ending camera & atmosphere moves so episodes never feel repetitive.
    Returns dict: zoom, pan_x, pan_y, tilt_deg, letterbox_px, warm_glow, vignette_boost.
    """
    if t <= t_start:
        return {"zoom": zoom_base, "pan_x": 0.0, "pan_y": 0.0, "tilt_deg": 0.0,
                "letterbox_px": 0.0, "warm_glow": 0.0, "vignette_boost": 0.0}
    u = max(0.0, min(1.0, (t - t_start) / max(0.2, t_end - t_start)))
    e = u * u * (3.0 - 2.0 * u)

    if kind == "grand_pull_back":
        return {"zoom": zoom_base * (1.14 - 0.16 * e), "pan_x": 0.0, "pan_y": -18.0 * e,
                "tilt_deg": 0.0, "letterbox_px": 0.0, "warm_glow": 0.12 * e, "vignette_boost": 0.04 * e}
    if kind == "horizon_tilt_up":
        return {"zoom": zoom_base + 0.06 * e, "pan_x": 0.0, "pan_y": -92.0 * e,
                "tilt_deg": 0.0, "letterbox_px": 0.0, "warm_glow": 0.18 * e, "vignette_boost": 0.05 * e}
    if kind == "cinema_letterbox_push":
        return {"zoom": zoom_base + 0.17 * e, "pan_x": 0.0, "pan_y": -26.0 * e,
                "tilt_deg": 0.0, "letterbox_px": 74.0 * e, "warm_glow": 0.10 * e, "vignette_boost": 0.09 * e}
    if kind == "dutch_settle_resolve":
        return {"zoom": zoom_base + 0.10 * e, "pan_x": 0.0, "pan_y": -16.0 * e,
                "tilt_deg": 2.4 * (1.0 - e), "letterbox_px": 0.0, "warm_glow": 0.14 * e, "vignette_boost": 0.06 * e}
    if kind == "breathing_stillness":
        return {"zoom": zoom_base + 0.025 * math.sin(e * math.pi * 0.5), "pan_x": 0.0, "pan_y": -8.0 * e,
                "tilt_deg": 0.0, "letterbox_px": 0.0, "warm_glow": 0.22 * e, "vignette_boost": 0.07 * e}
    # Default: intimate_push_in
    return {"zoom": zoom_base + 0.19 * e, "pan_x": 0.0, "pan_y": -32.0 * e,
            "tilt_deg": 0.0, "letterbox_px": 0.0, "warm_glow": 0.10 * e, "vignette_boost": 0.08 * e}


def eval_dramatic_ending_push_in(
    t: float,
    t_start: float,
    t_end: float,
    zoom_start: float = 1.04,
    zoom_end: float = 1.22,
    anchor_y_shift_px: float = -24.0,
) -> tuple[float, float]:
    """Backwards-compatible wrapper around intimate push-in curve."""
    if t <= t_start:
        return zoom_start, 0.0
    u = max(0.0, min(1.0, (t - t_start) / max(0.2, t_end - t_start)))
    e = u * u * (3.0 - 2.0 * u)
    return zoom_start + (zoom_end - zoom_start) * e, anchor_y_shift_px * e


def compute_intimate_bubble_pos(
    W: int,
    speaker_sx: float,
    head_screen_y: float,
    is_left_speaker: bool,
    placement: str = "side",
    max_bubble_w: float = 345.0,
) -> tuple[float, float, str]:
    """
    Computes an intimate, low-profile speech bubble coordinate (bx, by, tail_side) tucked right
    beside or just above the speaker's head — never floating awkwardly high in the ceiling/sky.
    """
    half_w = max_bubble_w * 0.5 + 22.0
    if placement == "side":
        if is_left_speaker:
            bx = min(W - half_w, max(speaker_sx + 205.0, W * 0.54))
            return bx, head_screen_y - 34.0, "left"
        else:
            bx = max(half_w, min(speaker_sx - 205.0, W * 0.46))
            return bx, head_screen_y - 34.0, "right"
    bx = max(half_w, min(W - half_w, speaker_sx + (24.0 if is_left_speaker else -24.0)))
    return bx, head_screen_y - 86.0, "bottom"


# =============================================================================
# 7. v16.7.0 GLOBAL CINEMA CAMERA ANGLE PRESETS (DECLARATIVE PER SCENE)
# =============================================================================
CAMERA_ANGLE_PRESETS = {
    "eye_level":             {"zoom_mul": 1.00, "y_offset":   0.0, "tilt_deg":  0.0},
    "low_angle_hero":        {"zoom_mul": 1.08, "y_offset":  38.0, "tilt_deg": -0.6},
    "high_angle_vulnerable": {"zoom_mul": 1.05, "y_offset": -44.0, "tilt_deg":  0.5},
    "intimate_closeup":      {"zoom_mul": 1.24, "y_offset": -18.0, "tilt_deg":  0.0},
    "wide_establishing":     {"zoom_mul": 0.96, "y_offset":  10.0, "tilt_deg":  0.0},
    "dutch_tension":         {"zoom_mul": 1.12, "y_offset":  -8.0, "tilt_deg":  1.8},
    "rear_horizon":          {"zoom_mul": 1.02, "y_offset":   0.0, "tilt_deg":  0.0},
}


def eval_camera_angle(angle_name: str, base_zoom: float = 1.0) -> dict:
    """Returns normalized zoom, y_offset, and subtle tilt_deg for any declarative scene camera angle."""
    p = CAMERA_ANGLE_PRESETS.get(angle_name, CAMERA_ANGLE_PRESETS["eye_level"])
    return {
        "zoom": base_zoom * p["zoom_mul"],
        "y_offset": p["y_offset"],
        "tilt_deg": p["tilt_deg"],
    }
