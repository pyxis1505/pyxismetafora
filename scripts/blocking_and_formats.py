#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
PYXISMETAFORA v15.1 — PHYSICAL BLOCKING, FOLLOW-THROUGH ACTING & MULTI-FORMAT VARIETY
Clean modular Phase-2 cinema toolkit:
- Physical Blocking: eval_walk_in_to_sit, eval_prop_pickup_setdown, eval_head_turn_back
- Secondary Follow-Through: eval_follow_through (delayed hair/scarf/tie inertia swing)
- Multi-Format Layouts: render_split_screen_frame (Strict vs Calm contrast),
  eval_single_room_timelapse (morning->dusk->midnight->dawn), eval_seamless_loop_blend
"""
import math
import cairo
import numpy as np


def _smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, float(u)))
    return u * u * (3.0 - 2.0 * u)


# =============================================================================
# 1. PHYSICAL BLOCKING & SECONDARY FOLLOW-THROUGH DYNAMICS
# =============================================================================
def eval_walk_in_to_sit(
    t: float,
    t_walk_start: float,
    t_arrive: float,
    t_sit_done: float,
    x_start: float,
    x_chair: float,
    gy: float,
) -> dict:
    """
    Smooth physical blocking: character walks into frame, decelerates with natural anticipation,
    then lowers cleanly onto the chair (`seated=True`) with zero 1-frame snap!
    """
    facing = 1 if x_chair >= x_start else -1
    if t <= t_walk_start:
        return {"x": x_start, "y": gy, "facing": facing, "walk_phase": 0.0, "walk_blend": 0.0,
                "seated": False, "lean_deg": 0.0, "exhale_drop": 0.0, "vel_x": 0.0}
    elif t < t_arrive:
        dur = max(0.2, t_arrive - t_walk_start)
        u = _smoothstep((t - t_walk_start) / dur)
        x = x_start + (x_chair - x_start) * u
        vel_x = ((x_chair - x_start) / dur) * (6.0 * ((t - t_walk_start) / dur) * (1.0 - (t - t_walk_start) / dur))
        dist = abs(x - x_start)
        walk_phase = dist * 0.055
        # Ramp walk_blend down gently in the last 18% before stopping
        w_blend = min(1.0, (t_arrive - t) / max(0.15, dur * 0.18))
        return {"x": x, "y": gy, "facing": facing, "walk_phase": walk_phase, "walk_blend": w_blend,
                "seated": False, "lean_deg": 2.5 * w_blend, "exhale_drop": 0.0, "vel_x": vel_x}
    elif t < t_sit_done:
        u = _smoothstep((t - t_arrive) / max(0.15, t_sit_done - t_arrive))
        # Anticipation lean forward while lowering onto chair, then settle into seated posture
        lean = 8.0 * math.sin(u * math.pi)
        seated = u >= 0.52
        exhale = 2.8 * math.sin(u * math.pi)
        return {"x": x_chair, "y": gy, "facing": facing, "walk_phase": 0.0, "walk_blend": 0.0,
                "seated": seated, "lean_deg": lean, "exhale_drop": exhale, "vel_x": 0.0}
    else:
        return {"x": x_chair, "y": gy, "facing": facing, "walk_phase": 0.0, "walk_blend": 0.0,
                "seated": True, "lean_deg": 0.0, "exhale_drop": 0.0, "vel_x": 0.0}


def eval_prop_pickup_setdown(
    t: float,
    t_start: float,
    t_end: float,
    hand_xy: tuple[float, float],
    table_xy: tuple[float, float],
    mode: str = "setdown",
    arc_h: float = 28.0,
) -> dict:
    """
    Smooth physical arc for picking up or setting down a prop (mug, phone, letter).
    Returns {"x": float, "y": float, "rot": float, "attached_to_hand": bool}.
    """
    if t <= t_start:
        p = hand_xy if mode == "setdown" else table_xy
        return {"x": p[0], "y": p[1], "rot": 0.0, "attached_to_hand": (mode == "setdown")}
    if t >= t_end:
        p = table_xy if mode == "setdown" else hand_xy
        return {"x": p[0], "y": p[1], "rot": 0.0, "attached_to_hand": (mode != "setdown")}
    u = _smoothstep((t - t_start) / max(0.05, t_end - t_start))
    p0, p1 = (hand_xy, table_xy) if mode == "setdown" else (table_xy, hand_xy)
    x = p0[0] + (p1[0] - p0[0]) * u
    y = p0[1] + (p1[1] - p0[1]) * u - arc_h * math.sin(u * math.pi)
    rot = math.sin(u * math.pi) * (0.14 if mode == "setdown" else -0.14)
    return {"x": x, "y": y, "rot": rot, "attached_to_hand": (u < 0.78 if mode == "setdown" else u > 0.22)}


def eval_follow_through(
    impulse: float,
    dt_since_event: float,
    damping: float = 5.2,
    freq: float = 9.5,
) -> float:
    """
    Damped spring follow-through for hair, scarf, necktie, or coat tail inertia after a sudden
    stop, head nod, or turn (returns signed lag displacement/angle).
    """
    if dt_since_event < 0.0:
        return 0.0
    return float(impulse) * math.exp(-damping * dt_since_event) * math.sin(freq * dt_since_event)


# =============================================================================
# 2. MULTI-FORMAT STORYTELLING ENGINE (SPLIT-SCREEN, TIME-LAPSE, SEAMLESS LOOP)
# =============================================================================
def render_split_screen_frame(
    top_surf,
    bot_surf,
    W: int = 720,
    H: int = 1280,
    divider_rgb: tuple = (1.0, 0.86, 0.48),
    top_label: str | None = None,
    bot_label: str | None = None,
    top_accent: tuple = (0.98, 0.42, 0.46),
    bot_accent: tuple = (0.24, 0.90, 0.78),
):
    """
    Composes a crisp top/bottom Split-Screen Contrast frame (e.g., Strict vs Calm, Overthinking vs Action)
    from two Cairo surfaces with glowing divider bar and minimal corner badges.
    """
    import cinema_stage_engine as cse
    out = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(out)
    half = H // 2

    # Top half
    ctx.save(); ctx.rectangle(0, 0, W, half); ctx.clip()
    ctx.set_source_surface(top_surf, 0, 0); ctx.paint(); ctx.restore()

    # Bottom half
    ctx.save(); ctx.rectangle(0, half, W, H - half); ctx.clip()
    ctx.set_source_surface(bot_surf, 0, half); ctx.paint(); ctx.restore()

    # Crisp glowing horizontal split divider
    ctx.set_source_rgba(0.03, 0.04, 0.09, 0.85); ctx.rectangle(0, half - 6, W, 12); ctx.fill()
    ctx.set_source_rgba(divider_rgb[0], divider_rgb[1], divider_rgb[2], 0.92); ctx.rectangle(0, half - 2, W, 4); ctx.fill()

    font = cse.resolve_brand_font("display")
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(16.0)
    for lbl, ly, acc in [(top_label, 118, top_accent), (bot_label, half + 26, bot_accent)]:
        if not lbl:
            continue
        tw = ctx.text_extents(lbl).width
        bw = tw + 28
        bx = 44
        ctx.set_source_rgba(0.06, 0.09, 0.17, 0.86)
        ctx.rectangle(bx, ly, bw, 32); ctx.fill()
        ctx.set_source_rgba(acc[0], acc[1], acc[2], 0.92); ctx.rectangle(bx, ly, 4, 32); ctx.fill()
        ctx.set_source_rgb(0.98, 0.98, 1.0); ctx.move_to(bx + 14, ly + 22); ctx.show_text(lbl)
    return out


def eval_single_room_timelapse(t: float, t0: float, t1: float) -> dict:
    """
    Smoothly interpolates sky/light mood & clock label across a full day-night cycle
    (Morning -> Afternoon -> Sunset -> Midnight -> Golden Dawn) for Single-Room Time-Lapse episodes.
    """
    u = max(0.0, min(1.0, (t - t0) / max(0.1, t1 - t0)))
    stops = [
        (0.00, (0.34, 0.52, 0.78), (0.98, 0.84, 0.62), "08:00 AM"),
        (0.30, (0.24, 0.44, 0.74), (0.88, 0.92, 0.98), "02:30 PM"),
        (0.58, (0.22, 0.16, 0.36), (0.98, 0.56, 0.38), "06:45 PM"),
        (0.82, (0.06, 0.08, 0.18), (0.18, 0.24, 0.40), "11:50 PM"),
        (1.00, (0.22, 0.28, 0.50), (0.99, 0.76, 0.48), "06:15 AM"),
    ]
    idx = 0
    for i in range(len(stops) - 1):
        if stops[i][0] <= u <= stops[i + 1][0]:
            idx = i; break
    s0, s1 = stops[idx], stops[idx + 1]
    f = (u - s0[0]) / max(1e-4, s1[0] - s0[0])
    top_rgb = tuple(s0[1][k] + (s1[1][k] - s0[1][k]) * f for k in range(3))
    bot_rgb = tuple(s0[2][k] + (s1[2][k] - s0[2][k]) * f for k in range(3))
    mid_rgb = tuple((top_rgb[k] + bot_rgb[k]) * 0.5 for k in range(3))
    return {
        "u": u, "time_str": s0[3] if f < 0.5 else s1[3],
        "mood_dict": {"sky_top": top_rgb, "sky_mid": mid_rgb, "sky_bot": bot_rgb, "rim": bot_rgb, "shadow": (0.08, 0.10, 0.20)},
    }


def eval_seamless_loop_blend(frame_end_bgr: np.ndarray, frame_start_bgr: np.ndarray, u: float) -> np.ndarray:
    """Blends the final 0.35s cleanly into frame 0 for true seamless YouTube Shorts looping (MAE < 1.5)."""
    w = _smoothstep(u)
    return np.clip(frame_end_bgr.astype(np.float32) * (1.0 - w) + frame_start_bgr.astype(np.float32) * w, 0, 255).astype(np.uint8)
