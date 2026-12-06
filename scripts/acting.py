#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""v16.4 performance layer for the 3/4 rig. Pure math (no drawing): returns kwargs for draw_studio_character.

Arm angles are radians: 0 = forward, +pi/2 = down. (back_shoulder, back_elbow, front_shoulder, front_elbow)
Principles: anticipation + overshoot between poses, forearm drags behind upper arm, breathing and
weight shift never stop, eyes lead the head, squash/stretch on jumps and impacts, no foot sliding."""
import math

TAU = math.tau
STRIDE = 76.0          # local units travelled per full walk cycle (foot swing is +/-19)
DRAG = 0.09            # seconds the forearm lags behind the upper arm
WALK_IN_DUR = 1.5      # sunrise entrance, also used by fusion_audio for footsteps
JUMP_T = 6.9           # sunrise celebration jump

REST = (1.45, -0.15, 1.62, -0.22)
PRESENT = (1.30, -0.50, 0.55, -1.00)
CARRY = (-0.85, -0.75, -2.28, 0.72)
HAPPY_CARRY = (0.70, -1.10, 0.35, -1.20)
CHIN = (1.45, -0.20, 0.75, -2.20)
CLUTCH_HEAD = (0.10, -1.90, -0.55, -2.00)
HAND_HEART = (1.45, -0.20, 1.05, -2.35)
STOP = (1.45, -0.20, 0.05, -1.15)
HIPS = (1.15, 1.20, 1.95, -1.35)
CHEER = (-0.75, -0.55, -2.15, 0.55)
PHONE = (0.85, -0.45, 0.95, -0.58)
STRETCH = (-1.15, -0.30, -1.80, 0.25)


def clamp01(x):
    return 0.0 if x < 0 else (1.0 if x > 1 else x)


def smooth(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def snap(u, back=1.5):
    """Ease with a small pull-back first and an overshoot at the end."""
    u = clamp01(u)
    c = back * 1.525
    if u < 0.5:
        return ((2 * u) ** 2 * ((c + 1) * 2 * u - c)) / 2
    return ((2 * u - 2) ** 2 * ((c + 1) * (2 * u - 2) + c) + 2) / 2


def pulse(t, t0, dur):
    u = (t - t0) / dur
    return math.sin(math.pi * u) if 0 < u < 1 else 0.0


def spring(t, t0, amp, freq=16.0, damp=7.0):
    d = t - t0
    return amp * math.exp(-damp * d) * math.sin(freq * d) if d > 0 else 0.0


def track(keys, t):
    """keys: [(start_time, transition_seconds, pose)]. Poses blend from the previous key."""
    pose = keys[0][2]
    for start, dur, target in keys[1:]:
        if t <= start:
            break
        u = snap((t - start) / dur)
        pose = tuple(a + (b - a) * u for a, b in zip(pose, target))
    return pose


def arms(keys, t, life=1.0):
    now, late = track(keys, t), track(keys, t - DRAG)
    sway = math.sin(t * 2.3) * 0.035 * life
    return (now[0] + sway, late[1] + sway * 0.6, now[2] - sway * 0.7, late[3] - sway)


def talk_env(shot, t):
    """0..1 envelope while a line is being spoken (estimated from word count)."""
    env = 0.0
    for ln in shot.get("lines", []):
        a = float(ln["t"])
        b = a + 0.32 * len(ln["text"].split()) + 0.35
        env = max(env, smooth((t - a) / 0.2) * (1 - smooth((t - b) / 0.3)))
    return env


def gesture(pose, env, t):
    """Beat gestures with the front hand while talking."""
    beat = math.sin(t * 7.4) * env
    return (pose[0], pose[1], pose[2] - 0.22 * env + 0.13 * beat, pose[3] - 0.25 * env + 0.24 * beat)


def gaze(t, targets):
    """targets: [(time, x, y)]. Returns eyes (fast) and a head nod that follows 0.12 s later."""
    def at(tt, speed):
        x, y = targets[0][1], targets[0][2]
        for start, tx, ty in targets[1:]:
            u = smooth((tt - start) / speed)
            x, y = x + (tx - x) * u, y + (ty - y) * u
        return x, y
    ex, ey = at(t, 0.10)
    _, hy = at(t - 0.12, 0.35)
    return ex, ey, hy * 0.16


def bedroom(shot, t, drain):
    keys = [(0, 0, PHONE), (2.3, 0.55, STRETCH), (3.5, 0.55, PHONE), (7.6, 0.8, (1.05, -0.40, 1.20, -0.50))]
    yawn = pulse(t, 2.45, 1.15)
    ex, ey, nod = gaze(t, [(0, -0.55, 0.28), (2.35, 0.1, -0.6), (3.5, -0.6, 0.4), (6.2, 0.5, -0.1), (7.1, -0.6, 0.45)])
    scroll = math.sin(t * 5.2) * 0.05 * smooth((t - 3.8) / 0.4)
    p = arms(keys, t, 0.6)
    return dict(arm_angles=(p[0], p[1], p[2] + scroll * 0.4, p[3] + scroll),
                lean_deg=-3 - 8 * drain + 9 * yawn, eye_dx=ex, eye_dy=ey, head_nod=nod + 0.12 * drain - 0.20 * yawn,
                eyelid=min(0.9, 0.15 + 0.4 * drain + 0.55 * yawn), squash_y=1 + 0.035 * yawn - 0.02 * drain,
                squash_x=1 - 0.02 * yawn, exhale_drop=0.5 * drain + pulse(t, 3.6, 0.9))


def monoliths(shot, t, drops, load):
    first = drops[0] if drops else 99
    keys = [(0, 0, REST), (0.45, 0.45, PRESENT), (first - 0.25, 0.45, CARRY)]
    if not drops:
        keys = keys[:2]
    hit = sum(spring(t, d + 0.32, 0.075) for d in drops)
    tremble = math.sin(t * 31) * 0.035 * load * load
    p = arms(keys, t, 0.3)
    if t < first - 0.25:
        p = gesture(p, talk_env(shot, t), t)
    else:
        p = (p[0] + tremble, p[1] - tremble, p[2] - tremble, p[3] + tremble)
    ex, ey, nod = gaze(t, [(0, 0.3, 0.0), (first - 0.15, 0.0, -0.8), (first + 1.0, 0.4, 0.1),
                           (first + 2.2, 0.0, -0.8), (first + 3.4, 0.2, 0.6)])
    return dict(arm_angles=p, eye_dx=ex, eye_dy=ey, head_nod=nod + 0.10 * load, lean_deg=7 * load + tremble * 25,
                squash_x=1 + 0.08 * load + hit * 0.8, squash_y=1 - 0.10 * load - hit,
                eyelid=0.30 * smooth((load - 0.7) / 0.3), exhale_drop=load)


def mind(shot, t, dur, tight, rel):
    keys = [(0, 0, CHIN), (2.2, 0.55, CLUTCH_HEAD), (3.7, 0.5, CHIN), (5.0, 0.45, CLUTCH_HEAD),
            (dur * 0.62, 0.7, HAND_HEART), (dur * 0.84, 0.8, REST)]
    inhale = pulse(t, dur * 0.60, 1.3)
    exhale = pulse(t, dur * 0.60 + 1.2, 1.4)
    ex, ey, nod = gaze(t, [(0, -0.9, 0.2), (1.1, 0.9, -0.3), (2.0, -0.8, -0.5), (2.9, 0.9, 0.4),
                           (4.4, -0.9, 0.1), (5.4, 0.8, -0.4), (dur * 0.62, 0.0, 0.2)])
    shiver = math.sin(t * 23) * 0.4 * tight * (1 - rel)
    p = gesture(arms(keys, t, 0.4), talk_env(shot, t) * 0.7, t)
    return dict(arm_angles=p, eye_dx=ex, eye_dy=ey, head_nod=nod - 0.10 * inhale + 0.08 * exhale,
                lean_deg=5 * tight * (1 - rel) + shiver - 4 * inhale,
                squash_y=1 + 0.04 * inhale - 0.025 * exhale, squash_x=1 - 0.015 * inhale + 0.02 * exhale,
                eyelid=0.75 * smooth((t - dur * 0.60) / 0.4) * (1 - smooth((t - dur * 0.82) / 0.4)),
                exhale_drop=exhale)


def sunrise(shot, t, scale):
    """Walk in, refuse firmly, relax, jump, settle. Returns (x_offset, kwargs)."""
    u = clamp01(t / WALK_IN_DUR)
    travelled = 150.0 * (1 - (1 - u) ** 2)           # decelerating entrance
    dx = travelled - 150.0
    blend = 1 - smooth((t - WALK_IN_DUR + 0.35) / 0.35)
    keys = [(0, 0, REST), (1.15, 0.4, STOP), (2.7, 0.55, HIPS), (3.8, 0.7, REST),
            (JUMP_T - 0.45, 0.3, (1.8, -0.4, 1.0, -0.6)), (JUMP_T - 0.12, 0.5, CHEER), (JUMP_T + 1.2, 0.6, REST)]
    p = gesture(arms(keys, t), talk_env(shot, t), t)
    if blend > 0:
        swing = math.sin(travelled / scale / STRIDE * TAU) * 0.55 * blend
        p = (p[0] + swing, p[1], p[2] - swing, p[3])
    crouch = pulse(t, JUMP_T - 0.28, 0.28)
    air = clamp01((t - JUMP_T) / 0.6)
    hop = 4 * air * (1 - air) * 34
    stretch = 0.09 * pulse(t, JUMP_T, 0.22)
    land = spring(t, JUMP_T + 0.6, 0.11)
    ex, ey, nod = gaze(t, [(0, 0.4, 0.0), (3.6, 0.6, -0.5), (5.4, 0.0, 0.1)])
    shake = math.sin((t - 1.4) * 13) * 0.07 * pulse(t, 1.4, 0.9)          # "no" head shake
    kw = dict(arm_angles=p, eye_dx=ex + shake * 6, eye_dy=ey, head_nod=nod + shake,
              hop_y=hop, squash_x=1 + 0.10 * crouch - stretch * 0.6 + land,
              squash_y=1 - 0.11 * crouch + stretch - land,
              lean_deg=5 * blend - 3 * smooth((t - 3.8) / 1.0), walk_blend=blend)
    if blend > 0.02:
        kw["walk_phase"] = travelled / scale / STRIDE * TAU
    return dx, kw
