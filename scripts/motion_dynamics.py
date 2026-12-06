#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
PyxisMetafora v9.0 — Motion Dynamics, Second-Order Spring Physics, Procedural Noise & Event-Driven Acting
Zero external compile dependencies (100% pure Python + math) for rock-solid reliability:
- SecondOrderDynamics: t3ssel8r / Celeste-style spring physics with natural overshoot & settle
- smooth_noise_1d / fbm_noise_1d: organic procedural noise (replaces robotic sine waves)
- compute_jump_kinematics: anticipation crouch + parabolic arc + elastic landing squash
- eval_patron_schedule: non-repetitive event-driven background character acting
- blend_arm_pose: smooth angle interpolation between rigid-bone arm poses (zero 1-frame snap)
"""
import math


def _clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def _lerp(a, b, t):
    return a + (b - a) * t


def _ease_in_out(t):
    t = _clamp(t, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


class SecondOrderDynamics:
    """
    Pro 2nd-order spring physics (f=natural freq Hz, z=damping ratio, r=initial response).
    Example presets:
      - Snappy UI/bubble: f=3.2, z=0.65, r=1.2
      - Smooth cinema camera: f=1.8, z=0.95, r=0.5
      - Bouncy joyful prop: f=2.6, z=0.45, r=1.5
    """
    def __init__(self, f=2.5, z=0.75, r=1.0, x0=0.0):
        self.k1 = z / (math.pi * f)
        self.k2 = 1.0 / ((2.0 * math.pi * f) ** 2)
        self.k3 = (r * z) / (2.0 * math.pi * f)
        self.xp = float(x0)
        self.y = float(x0)
        self.yd = 0.0

    def reset(self, x0=0.0):
        self.xp = float(x0)
        self.y = float(x0)
        self.yd = 0.0

    def update(self, dt, x):
        if dt <= 1e-6:
            return self.y
        xd = (x - self.xp) / dt
        self.xp = x
        k2_stable = max(self.k2, dt * dt * 0.5 + dt * self.k1 * 0.5, dt * self.k1)
        self.y = self.y + dt * self.yd
        self.yd = self.yd + dt * (x + self.k3 * xd - self.y - self.k1 * self.yd) / k2_stable
        return self.y


def _hash1d(n, seed=0):
    x = math.sin(n * 127.1 + seed * 311.7) * 43758.5453123
    return (x - math.floor(x)) * 2.0 - 1.0


def smooth_noise_1d(x, seed=0):
    """Smooth continuous 1D value noise in [-1, 1] for organic camera drift, leaves & steam."""
    i0 = math.floor(x)
    f = x - i0
    u = f * f * (3.0 - 2.0 * f)
    return _lerp(_hash1d(i0, seed), _hash1d(i0 + 1, seed), u)


def fbm_noise_1d(x, octaves=2, seed=0):
    """Multi-octave 1D fractal Brownian noise in [-1, 1] (organic non-repetitive motion)."""
    val, amp, freq, norm = 0.0, 1.0, 1.0, 0.0
    for o in range(octaves):
        val += smooth_noise_1d(x * freq, seed=seed + o * 17) * amp
        norm += amp
        amp *= 0.5
        freq *= 2.07
    return val / max(1e-6, norm)


def compute_jump_kinematics(t, t_start, jump_dur=0.68, max_h=34.0, antic_dur=0.12, land_dur=0.16):
    """
    Returns (hop_y, squash_x, squash_y) with Disney-grade anticipation crouch,
    mid-air stretch, and elastic landing squash & settle!
    """
    t0 = t_start - antic_dur
    t_air_end = t_start + jump_dur
    t_end = t_air_end + land_dur

    if t < t0 or t > t_end:
        return 0.0, 1.0, 1.0

    if t < t_start:
        # Anticipation crouch before takeoff
        u = math.sin(((t - t0) / max(1e-4, antic_dur)) * math.pi)
        return 0.0, 1.0 + 0.09 * u, 1.0 - 0.10 * u

    if t <= t_air_end:
        # Parabolic arc + slight mid-air upward stretch near takeoff/landing
        u = (t - t_start) / max(1e-4, jump_dur)
        hop_y = math.sin(u * math.pi) * max_h
        stretch = math.sin(u * math.pi) * 0.06
        return hop_y, 1.0 - stretch * 0.8, 1.0 + stretch

    # Elastic landing squash & recovery
    u = (t - t_air_end) / max(1e-4, land_dur)
    sq = math.sin(u * math.pi) * (1.0 - 0.35 * u)
    return 0.0, 1.0 + 0.11 * sq, 1.0 - 0.11 * sq


def eval_patron_schedule(t, events, default_action="seated_idle", default_expr="neutral"):
    """
    Non-repetitive event-driven background patron acting director.
    events: list of dicts like:
      {"t0": 2.4, "t1": 4.2, "action": "seated_sip", "expr": "happy", "look_dx": 0.2, "look_dy": 0.0, "nod": 0.0}
    Returns (action, expr, look_dx, look_dy, head_nod, prog) where prog in [0, 1] is normalized inside the event.
    """
    for ev in events:
        t0, t1 = ev["t0"], ev["t1"]
        if t0 <= t <= t1:
            prog = _clamp((t - t0) / max(1e-4, t1 - t0), 0.0, 1.0)
            env = math.sin(prog * math.pi)
            return (
                ev.get("action", default_action),
                ev.get("expr", default_expr),
                ev.get("look_dx", 0.0) * env,
                ev.get("look_dy", 0.0) * env,
                ev.get("nod", 0.0) * env,
                prog,
            )
    # Subtle organic non-repetitive idle micro-nod (never a robotic sine wave!)
    idle_nod = fbm_noise_1d(t * 0.35, octaves=2, seed=41) * 0.04
    return default_action, default_expr, 0.0, 0.0, idle_nod, 0.0


# Canonical rigid-bone arm angle targets (shoulder_back, elbow_back, shoulder_front, elbow_front) in radians
ARM_POSE_ANGLES = {
    "neutral":         (1.48,  0.08,  1.64, -0.06),
    "hold_paper":      (0.75, -0.82,  0.96, -1.35),
    "celebrate_paper": (0.25, -1.38,  0.08, -1.18),
    "cheer_joy":       (-0.35, -1.12, math.pi + 0.38, 1.12),
    "reach_out":       (0.18, -0.40,  0.28, -0.42),
    "crossed_arms":    (1.05,  1.95,  2.05, -1.95),
    "chest_relief":    (1.45,  0.10,  1.70, -2.10),
    "seated_idle":     (1.15, -0.65,  1.25, -0.75),
    "seated_type":     (0.95, -0.95,  1.05, -1.05),
    "seated_sip":      (1.10, -0.70,  0.55, -1.75),
    "seated_clap":     (0.65, -1.15,  0.85, -1.25),
}


def blend_arm_pose(pose_a, pose_b, blend_u):
    """Smoothly interpolate rigid-bone arm angles between two canonical poses (zero 1-frame snap!)."""
    a = ARM_POSE_ANGLES.get(pose_a, ARM_POSE_ANGLES["neutral"])
    b = ARM_POSE_ANGLES.get(pose_b, ARM_POSE_ANGLES["neutral"])
    u = _ease_in_out(blend_u)
    return tuple(_lerp(a[i], b[i], u) for i in range(4))


def compute_eye_track(t, gaze_keyframes, trans_dur=0.22):
    """
    v9.4 Micro Eye-Contact Tracking:
    gaze_keyframes: sorted list of (t_start, eye_dx, eye_dy), e.g. [(0.0, 0.2, 0.2), (4.4, 0.6, 0.0), (7.2, 0.1, 0.55)]
    Smoothly eases gaze between targets so characters naturally look from prop -> friend -> floor!
    """
    if not gaze_keyframes:
        return 0.0, 0.0
    if t <= gaze_keyframes[0][0]:
        return gaze_keyframes[0][1], gaze_keyframes[0][2]
    for i in range(len(gaze_keyframes) - 1, -1, -1):
        ts, dx, dy = gaze_keyframes[i]
        if t >= ts:
            if i == 0:
                return dx, dy
            _, pdx, pdy = gaze_keyframes[i - 1]
            u = _ease_in_out(_clamp((t - ts) / max(1e-4, trans_dur), 0.0, 1.0))
            return _lerp(pdx, dx, u), _lerp(pdy, dy, u)
    return 0.0, 0.0


# v10.0 Unified 24-Pose Canonical Arm Angles (guarantees smooth zero-snap transitions between ANY two poses!)
ARM_POSE_ANGLES.update({
    "hand_chin":    (1.38, -0.35,  0.72, -2.18),
    "rub_neck":     (1.45, -0.15, -2.05,  1.95),
    "pat_shoulder": (0.05, -0.25,  0.14, -0.22),
    "shrug_soft":   (0.65, -0.85,  math.pi - 0.65, 0.85),
    "shrug_unsure": (0.55, -0.95,  math.pi - 0.55, 0.95),
    "point_angry":  (2.05, -0.85, -0.10,  0.02),
    "beckon":       (-0.32, -0.95, 1.55, -0.10),
    "walk_hold":    (1.35, -0.20,  0.88, -1.22),
    "hunch_hide":   (1.15, -0.55,  1.05, -0.75),
    "recoil":       (1.30, -0.45,  0.95, -1.45),
    "leap":         (-0.55, -0.35, 2.45,  0.40),
    "carry_heavy":  (0.95, -0.75,  1.15, -1.10),
    "kneel_comfort":(0.12, -0.18,  0.22, -0.28),
})


def compute_handoff_pos(ax, ay, bx, by, prog, arc_h=16.0):
    """v10.0 Two-Character Prop Handoff: smooth curved transfer from Character A's hand to Character B's hand."""
    u = _ease_in_out(_clamp(prog, 0.0, 1.0))
    return _lerp(ax, bx, u), _lerp(ay, by, u) - math.sin(u * math.pi) * arc_h


def spring_follow_through(vel_x, t, amp=0.0042, freq=5.2):
    """v10.0 Subtle secondary overlap/follow-through angle for hair, scarf & hoodie strings."""
    return _clamp(-vel_x * amp, -0.75, 0.75) + math.sin(t * freq) * (0.04 + min(0.08, abs(vel_x) * 0.0004))


def compute_prop_pickup_pos(t, t_start, t_end, start_xy, end_xy, arc_h=14.0):
    """
    v11.1 Zero-Teleport Prop Put-Down / Pick-Up Arc:
    Smoothly animates a prop between a character's hands and the floor/table over [t_start, t_end]
    with a natural slight lift arc + returns (x, y, bend_deg) so the character naturally leans to set/lift it!
    """
    if t <= t_start:
        return start_xy[0], start_xy[1], 0.0
    if t >= t_end:
        return end_xy[0], end_xy[1], 0.0
    u = _ease_in_out(_clamp((t - t_start) / max(1e-4, t_end - t_start), 0.0, 1.0))
    px = _lerp(start_xy[0], end_xy[0], u)
    py = _lerp(start_xy[1], end_xy[1], u) - math.sin(u * math.pi) * arc_h
    bend_deg = math.sin(u * math.pi) * 14.0
    return px, py, bend_deg
