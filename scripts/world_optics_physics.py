#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
world_optics_physics.py — PyxisMetafora v17.0.0 World-Space Camera Optics & Physical Logic Laws

Enforces real-world cinematography physics globally across all episodes:
  1. World-Space Foreground Parallax (`project_foreground_object`):
     Foreground objects (lampposts, door frames, trees, railings) stay anchored at fixed world coordinates.
     When the camera zooms/dollies in toward subjects (z > 1.0), foreground elements naturally drift
     outward toward the frame edges, scale up proportionally, and gain deeper shallow-DoF bokeh blur —
     NEVER sticking artificially to screen margins like 2D stickers!
  2. Dynamic Lens DoF Blur (`eval_dynamic_dof_blur`):
     Blur sigma increases smoothly as the lens moves closer to a foreground plane while focus stays locked on actors.
  3. Clean Pre-Transition HUD Fade (`eval_hud_pre_transition_fade`):
     Editorial CTA cards & overlays smoothly dissolve out BEFORE camera loop pans begin so HUDs never
     get sliced mid-frame behind foreground wipes.
"""
import math


def project_foreground_object(
    world_x: float,
    W: int,
    cam_fx: float,
    cam_zoom: float,
    depth_parallax: float = 1.32,
    base_blur: float = 4.2,
    blur_zoom_gain: float = 18.0,
) -> dict:
    """
    Projects a static world-space foreground object (depth_parallax > 1.0 = closer to camera than actors)
    into current screen coordinates given the active camera focus (cam_fx) and zoom (cam_zoom).

    Returns:
      - screen_x : horizontal screen coordinate (drifts outward naturally when zooming in!)
      - scale    : perspective scale multiplier (>= 1.0 as camera approaches)
      - blur_sigma: dynamic shallow-DoF Gaussian blur sigma (increases smoothly as camera gets closer)
      - visible  : True if within generous render bounds [-320, W + 320]
    """
    eff_zoom = 1.0 + (float(cam_zoom) - 1.0) * float(depth_parallax)
    screen_x = (W * 0.5) + (float(world_x) - float(cam_fx)) * eff_zoom
    blur_sigma = max(0.0, float(base_blur) + max(0.0, float(cam_zoom) - 1.0) * float(blur_zoom_gain))
    return {
        "screen_x": screen_x,
        "scale": max(0.5, eff_zoom),
        "blur_sigma": blur_sigma,
        "visible": (-320.0 <= screen_x <= W + 320.0),
    }


def eval_dynamic_dof_blur(cam_zoom: float, base_blur: float = 4.2, gain: float = 18.0) -> float:
    """Computes realistic foreground out-of-focus blur sigma as camera pushes closer."""
    return max(0.0, float(base_blur) + max(0.0, float(cam_zoom) - 1.0) * float(gain))


def eval_hud_pre_transition_fade(t: float, t_in: float, t_loop_start: float, fade_in_s: float = 0.50, fade_out_s: float = 0.55) -> float:
    """
    Smooth 0..1 opacity envelope for ending CTA/HUD cards:
    fades in cleanly at `t_in` and dissolves completely BEFORE `t_loop_start` so the camera pan
    wipe passes over pure, uncluttered cinema scenery.
    """
    if t < t_in:
        return 0.0
    a_in = min(1.0, (t - t_in) / max(0.05, fade_in_s))
    t_out_start = t_loop_start - fade_out_s - 0.12
    if t <= t_out_start:
        return a_in * a_in * (3.0 - 2.0 * a_in)
    if t >= t_loop_start - 0.12:
        return 0.0
    u_out = 1.0 - (t - t_out_start) / max(0.05, fade_out_s)
    return a_in * (u_out * u_out * (3.0 - 2.0 * u_out))


def compute_exact_walk_phase(ground_travel_px: float, char_scale: float) -> float:
    """
    v16.7.0 Exact Zero-Slip Stride Kinematics Law:
    In studio_interior_rig.py, ankle horizontal travel is `sin(walk_phase) * 19.0 * scale`,
    so grounded foot velocity matches `19.0 * scale * d(walk_phase)/dt`.
    Locking `walk_phase = ground_travel_px / (19.0 * scale)` guarantees 0.0 px/s foot slip
    against moving floors/sidewalks — eliminating treadmill/floating walk artifacts permanently!
    """
    denom = max(8.0, 19.0 * float(char_scale))
    return float(ground_travel_px) / denom


def snap_prop_to_surface(x: float, surface_fn, embed_px: float = 2.0) -> tuple[float, float]:
    """Grounded Props Law: snaps any prop (coral, rock, lantern, plant) strictly onto a solid surface curve."""
    return float(x), float(surface_fn(x)) + float(embed_px)


def clamp_zoom_out_bottom_margin(world_bottom_y: float, cam_y: float, cam_z: float, screen_h: int = 1280, safe_bottom_px: float = 110.0) -> float:
    """Bottom Safe-Margin Law: adjusts cam_y so the lowest hero/floor stays safely above watermark & UI."""
    screen_y = (world_bottom_y - cam_y) * cam_z + screen_h * 0.5
    max_screen_y = screen_h - safe_bottom_px
    if screen_y > max_screen_y and cam_z > 1e-4:
        cam_y += (screen_y - max_screen_y) / cam_z
    return cam_y


def audit_motion_continuity(
    frames_data: list[dict],
    max_cam_px: float = 48.0,
    max_cam_zoom: float = 0.035,
    max_char_px: float = 18.0,
    max_pitch_rad: float = 0.12,
    whip_windows: list[tuple[float, float]] | None = None,
) -> dict:
    """Detects 1-frame camera jumps, character teleports, or abrupt rotation snaps across all frames."""
    whip_windows = whip_windows or []
    def _in_whip(t):
        return any(a <= t <= b for a, b in whip_windows)

    issues = []
    max_dcam = 0.0
    max_dz = 0.0
    max_dchar = 0.0
    max_dpitch = 0.0
    for i in range(1, len(frames_data)):
        a, b = frames_data[i - 1], frames_data[i]
        t = b["t"]
        if not _in_whip(t):
            dcam = math.hypot(b["cam_x"] - a["cam_x"], b["cam_y"] - a["cam_y"])
            dz = abs(b["cam_z"] - a["cam_z"])
            max_dcam = max(max_dcam, dcam)
            max_dz = max(max_dz, dz)
            if dcam > max_cam_px:
                issues.append(f"t={t:.3f}s cam jump {dcam:.1f}px")
            if dz > max_cam_zoom:
                issues.append(f"t={t:.3f}s zoom jump {dz:.4f}")
        for k, (x1, y1, p1) in b.get("chars", {}).items():
            if k in a.get("chars", {}):
                x0, y0, p0 = a["chars"][k]
                dc = math.hypot(x1 - x0, y1 - y0)
                dp = abs(p1 - p0)
                max_dchar = max(max_dchar, dc)
                max_dpitch = max(max_dpitch, dp)
                if dc > max_char_px:
                    issues.append(f"t={t:.3f}s {k} teleport {dc:.1f}px")
                if dp > max_pitch_rad:
                    issues.append(f"t={t:.3f}s {k} pitch snap {dp:.3f}rad")
    return {
        "ok": len(issues) == 0,
        "max_cam_px_per_frame": round(max_dcam, 3),
        "max_zoom_per_frame": round(max_dz, 4),
        "max_char_px_per_frame": round(max_dchar, 3),
        "max_pitch_rad_per_frame": round(max_dpitch, 4),
        "issues": issues[:12],
    }


def audit_camera_smoothness(frames_data: list[dict], max_accel_px: float = 12.0, max_zoom_accel: float = 0.01) -> dict:
    """C1 check: a velocity *jump* between consecutive frames (acceleration spike) means a hard cut in camera speed.
    Critically-damped staging keeps acceleration bounded; the numbers returned are px/frame^2 and zoom/frame^2."""
    if len(frames_data) < 3:
        return {"ok": True, "max_cam_accel_px_per_frame2": 0.0, "max_zoom_accel_per_frame2": 0.0}
    pos = [(f["cam_x"], f["cam_y"], f["cam_z"]) for f in frames_data]
    vel = [(b[0] - a[0], b[1] - a[1], b[2] - a[2]) for a, b in zip(pos, pos[1:])]
    acc_px = max(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(vel, vel[1:]))
    acc_z = max(abs(b[2] - a[2]) for a, b in zip(vel, vel[1:]))
    return {"ok": acc_px <= max_accel_px and acc_z <= max_zoom_accel,
            "max_cam_accel_px_per_frame2": round(acc_px, 3), "max_zoom_accel_per_frame2": round(acc_z, 5)}


def validate_safe_area_box(
    y_top: float,
    height: float,
    screen_h: int = 1280,
    top_pct: float = 0.12,
    bot_pct: float = 0.18,
) -> dict:
    """Reels/TikTok/Shorts Safe-Area Validator: enforces 12% top & 18% bottom clear zones."""
    min_y = screen_h * top_pct
    max_y = screen_h * (1.0 - bot_pct)
    y_bot = y_top + height
    ok = (y_top >= min_y) and (y_bot <= max_y)
    return {
        "ok": ok,
        "y_top": round(y_top, 1),
        "y_bot": round(y_bot, 1),
        "safe_min_y": round(min_y, 1),
        "safe_max_y": round(max_y, 1),
    }
