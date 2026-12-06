#!/usr/bin/env python3
# PyxisMetafora v16.7.0
"""
Action Pose Solver — data-driven, arena-agnostic body poses for studio_interior_rig.draw_studio_character(pose=...).

Space: rig-local units of studio_interior_rig (+x forward, +y down, sole y = 0, standing hip y = -62).
Angles are screen angles in degrees (0 = +x, 90 = down, -90 = up).
Every action is an ActionCycle: per-channel keyframes over phase 0..1 (periodic or one-shot), Hermite/Catmull-Rom
blended (C1), with per-channel phase offsets (alternating limbs, knee/elbow lag, follow-through). Joints come from
FK angles or from two-bone IK targets, so bone lengths never stretch. New actions are added from data with
register_action_cycle(); detectors (audit_pose_cycle / audit_all_action_cycles) are pure numeric, no rendering.
"""
import math
from bisect import bisect_right
from dataclasses import dataclass, field

L_THIGH, L_SHIN, L_UARM, L_FARM = 29.0, 28.0, 19.5, 20.0
HIP_HALF_W = 2.5
SHOULDER_B = (10.0, -48.0)   # torso-frame shoulders, matching studio_interior_rig
SHOULDER_F = (-6.0, -48.0)
HEAD_CENTER = (2.0, -86.0)
HEAD_RADIUS = 23.0
ANKLE_FLOOR_Y = -7.0
MEDIA = ("ground", "water", "air", "wall")

CHANNEL_DEFAULTS = {
    "hip_x": 0.0, "hip_y": -62.0, "lean": 0.0, "head": 0.0,
    "thigh_b": 90.0, "thigh_f": 90.0, "knee_b": 0.0, "knee_f": 0.0, "foot_b": 0.0, "foot_f": 0.0,
    "ax_b": -7.0, "ax_f": 7.0, "ay_b": ANKLE_FLOOR_Y, "ay_f": ANKLE_FLOOR_Y,
    "sh_b": 90.0, "sh_f": 90.0, "el_b": -10.0, "el_f": -10.0,
    "hx_b": 12.0, "hy_b": -10.0, "hx_f": 6.0, "hy_f": -10.0,
}


def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def lerp(a, b, u):
    return a + (b - a) * u


def smootherstep(u):
    u = clamp(u, 0.0, 1.0)
    return u * u * u * (u * (u * 6.0 - 15.0) + 10.0)


def rotate_xy(x, y, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return x * c - y * s, x * s + y * c


def solve_two_bone(ax, ay, tx, ty, l1, l2, bend=1.0, min_reach=6.0):
    """Two-bone IK from root (ax, ay) toward target (tx, ty). Reach is clamped so bones never stretch.
    min_reach keeps a folded limb from flipping when the target nears the root. Returns (jx, jy, ex, ey): the joint (elbow/knee) and the reachable end point. bend=+1/-1 picks the joint side;
    arms flex with +1, legs (knee forward) with -1."""
    dx, dy = tx - ax, ty - ay
    d = math.hypot(dx, dy)
    if d < 1e-6:
        dx, dy, d = 1.0, 0.0, 1.0
    d_c = clamp(d, max(abs(l1 - l2) + 0.5, min_reach), (l1 + l2) * 0.998)
    base = math.atan2(dy, dx)
    cos_a = clamp((l1 * l1 + d_c * d_c - l2 * l2) / (2.0 * l1 * d_c), -1.0, 1.0)
    up = base + (1.0 if bend >= 0 else -1.0) * math.acos(cos_a)
    jx, jy = ax + l1 * math.cos(up), ay + l1 * math.sin(up)
    ex, ey = ax + d_c * math.cos(base), ay + d_c * math.sin(base)
    return jx, jy, ex, ey


def limb_bend_sign(root, joint, end):
    """Which IK side (+1/-1) reproduces `joint` for the chain root->joint->end."""
    cross = (end[0] - root[0]) * (joint[1] - root[1]) - (end[1] - root[1]) * (joint[0] - root[0])
    return 1.0 if cross >= 0 else -1.0


@dataclass
class Pose:
    """Joint targets in rig-local units. *_b = back (darker, drawn first) limb, *_f = front limb."""
    hip: tuple = (0.0, -62.0)
    torso_lean_deg: float = 0.0
    head_tilt_deg: float = 0.0
    medium: str = "ground"
    hip_b: tuple = (-HIP_HALF_W, -62.0)
    hip_f: tuple = (HIP_HALF_W, -62.0)
    knee_b: tuple = (0.0, -31.0)
    knee_f: tuple = (0.0, -31.0)
    ankle_b: tuple = (-6.5, ANKLE_FLOOR_Y)
    ankle_f: tuple = (7.0, ANKLE_FLOOR_Y)
    foot_b_deg: float = 0.0
    foot_f_deg: float = 0.0
    shoulder_b: tuple = SHOULDER_B
    shoulder_f: tuple = SHOULDER_F
    elbow_b: tuple = (0.0, 0.0)
    elbow_f: tuple = (0.0, 0.0)
    hand_b: tuple = (0.0, 0.0)
    hand_f: tuple = (0.0, 0.0)
    gesture_b: str = "open"
    gesture_f: str = "open"
    leg_bend: tuple = (-1.0, -1.0)
    arm_bend: tuple = (1.0, 1.0)
    action: str = ""
    phase: float = 0.0
    intensity: float = 1.0
    extras: dict = field(default_factory=dict)

    def joints(self):
        """All joint points (rig-local), for bbox / silhouette detectors."""
        return [self.hip, self.hip_b, self.hip_f, self.knee_b, self.knee_f, self.ankle_b, self.ankle_f,
                self.shoulder_b, self.shoulder_f, self.elbow_b, self.elbow_f, self.hand_b, self.hand_f]

    def to_dict(self):
        return {k: getattr(self, k) for k in self.__dataclass_fields__ if k != "extras"}


def torso_point(pose, x, y):
    """Rig-local position of a torso-frame point (x forward, y down from hip) — attach tanks, torches, props."""
    rx, ry = rotate_xy(x, y, pose.torso_lean_deg)
    return pose.hip[0] + rx, pose.hip[1] + ry


def head_center(pose):
    return torso_point(pose, *HEAD_CENTER)


def _build_pose(hip, lean, head, medium, ankles, knees, foots, hands, elbows, gestures, bends, meta):
    """Assemble a Pose and derive consistent hips/shoulders from hip + lean."""
    hb = (hip[0] + rotate_xy(-HIP_HALF_W, 0.0, lean)[0], hip[1] + rotate_xy(-HIP_HALF_W, 0.0, lean)[1])
    hf = (hip[0] + rotate_xy(HIP_HALF_W, 0.0, lean)[0], hip[1] + rotate_xy(HIP_HALF_W, 0.0, lean)[1])
    p = Pose(hip=hip, torso_lean_deg=lean, head_tilt_deg=head, medium=medium, hip_b=hb, hip_f=hf,
             knee_b=knees[0], knee_f=knees[1], ankle_b=ankles[0], ankle_f=ankles[1],
             foot_b_deg=foots[0], foot_f_deg=foots[1],
             elbow_b=elbows[0], elbow_f=elbows[1], hand_b=hands[0], hand_f=hands[1],
             gesture_b=gestures[0], gesture_f=gestures[1], leg_bend=bends[0], arm_bend=bends[1],
             action=meta[0], phase=meta[1], intensity=meta[2])
    p.shoulder_b = torso_point(p, *SHOULDER_B)
    p.shoulder_f = torso_point(p, *SHOULDER_F)
    return p


def _resolve_limbs(pose, ankle_b, ankle_f, hand_b, hand_f):
    """Re-solve knees/elbows from the pose's own hips/shoulders toward the given end effectors."""
    kb = solve_two_bone(*pose.hip_b, *ankle_b, L_THIGH, L_SHIN, pose.leg_bend[0])
    kf = solve_two_bone(*pose.hip_f, *ankle_f, L_THIGH, L_SHIN, pose.leg_bend[1])
    eb = solve_two_bone(*pose.shoulder_b, *hand_b, L_UARM, L_FARM, pose.arm_bend[0], 15.0)
    ef = solve_two_bone(*pose.shoulder_f, *hand_f, L_UARM, L_FARM, pose.arm_bend[1], 15.0)
    pose.knee_b, pose.ankle_b = kb[:2], kb[2:]
    pose.knee_f, pose.ankle_f = kf[:2], kf[2:]
    pose.elbow_b, pose.hand_b = eb[:2], eb[2:]
    pose.elbow_f, pose.hand_f = ef[:2], ef[2:]
    return pose


def blend_poses(a, b, w, smooth=True):
    """C1-smooth blend of two poses (end effectors, hip, lean lerped; knees/elbows re-solved with IK so bones keep
    their length). smooth=True eases w with smootherstep so velocity is zero at both ends of a state transition."""
    u = smootherstep(w) if smooth else clamp(w, 0.0, 1.0)
    pick = b if u >= 0.5 else a
    mix = lambda p, q: (lerp(p[0], q[0], u), lerp(p[1], q[1], u))
    out = Pose(hip=mix(a.hip, b.hip), torso_lean_deg=lerp(a.torso_lean_deg, b.torso_lean_deg, u),
               head_tilt_deg=lerp(a.head_tilt_deg, b.head_tilt_deg, u), medium=pick.medium,
               foot_b_deg=lerp(a.foot_b_deg, b.foot_b_deg, u), foot_f_deg=lerp(a.foot_f_deg, b.foot_f_deg, u),
               gesture_b=pick.gesture_b, gesture_f=pick.gesture_f, leg_bend=pick.leg_bend, arm_bend=pick.arm_bend,
               action=pick.action, phase=lerp(a.phase, b.phase, u), intensity=lerp(a.intensity, b.intensity, u))
    out.hip_b = torso_point(out, -HIP_HALF_W, 0.0)
    out.hip_f = torso_point(out, HIP_HALF_W, 0.0)
    out.shoulder_b = torso_point(out, *SHOULDER_B)
    out.shoulder_f = torso_point(out, *SHOULDER_F)
    return _resolve_limbs(out, mix(a.ankle_b, b.ankle_b), mix(a.ankle_f, b.ankle_f),
                          mix(a.hand_b, b.hand_b), mix(a.hand_f, b.hand_f))


def compose_pose(base, overlay, parts=("arms",)):
    """Take parts of `overlay` ("arms", "legs", "head", "torso") and graft them on `base`; grafted end effectors
    stay where the overlay put them (hands on the object, feet treading) and joints are re-solved from base."""
    out = Pose(**{k: getattr(base, k) for k in base.__dataclass_fields__})
    if "torso" in parts:
        out.hip, out.torso_lean_deg = overlay.hip, overlay.torso_lean_deg
        out.hip_b, out.hip_f = overlay.hip_b, overlay.hip_f
        out.shoulder_b, out.shoulder_f = overlay.shoulder_b, overlay.shoulder_f
    if "head" in parts:
        out.head_tilt_deg = overlay.head_tilt_deg
    ankles = (out.ankle_b, out.ankle_f)
    hands = (out.hand_b, out.hand_f)
    if "legs" in parts:
        ankles = (overlay.ankle_b, overlay.ankle_f)
        out.foot_b_deg, out.foot_f_deg, out.leg_bend = overlay.foot_b_deg, overlay.foot_f_deg, overlay.leg_bend
    if "arms" in parts:
        hands = (overlay.hand_b, overlay.hand_f)
        out.gesture_b, out.gesture_f, out.arm_bend = overlay.gesture_b, overlay.gesture_f, overlay.arm_bend
    return _resolve_limbs(out, ankles[0], ankles[1], hands[0], hands[1])


# ---------------------------------------------------------------- keyframe tracks
def wave(n, base, amp, shift=0.0, periods=1):
    """n evenly spaced samples of base + amp*sin(2*pi*(periods*u + shift)) — helper for authoring periodic tracks."""
    return [base + amp * math.sin(math.tau * (periods * i / n + shift)) for i in range(n)]


@dataclass
class Track:
    ts: list
    vs: list
    loop: bool
    rest: float

    def sample(self, phase):
        n = len(self.ts)
        if n == 1:
            return self.vs[0]
        u = (phase % 1.0) if self.loop else clamp(phase, 0.0, 1.0)

        def knot(i):
            if self.loop:
                k, r = divmod(i, n)
                return self.ts[r] + k, self.vs[r]
            j = int(clamp(i, 0, n - 1))
            return self.ts[j], self.vs[j]

        i = bisect_right(self.ts, u) - 1
        if i < 0:
            i = n - 1 if self.loop else 0
        if not self.loop and i >= n - 1:
            return self.vs[-1]
        t0, v0 = knot(i)
        t1, v1 = knot(i + 1)
        if self.loop and u < t0:
            u += 1.0
        h = max(1e-9, t1 - t0)
        s = clamp((u - t0) / h, 0.0, 1.0)

        def tangent(j):
            ta, va = knot(j - 1)
            tb, vb = knot(j + 1)
            return (vb - va) / (tb - ta) if tb - ta > 1e-9 else 0.0

        m0, m1 = tangent(i) * h, tangent(i + 1) * h
        s2, s3 = s * s, s * s * s
        return ((2 * s3 - 3 * s2 + 1) * v0 + (s3 - 2 * s2 + s) * m0 +
                (-2 * s3 + 3 * s2) * v1 + (s3 - s2) * m1)


def make_track(data, loop):
    """data: list of values (evenly spaced over the cycle) or list of (phase, value) pairs (uneven timing)."""
    if not data:
        raise ValueError("empty track")
    if isinstance(data[0], (tuple, list)):
        pairs = sorted((float(t), float(v)) for t, v in data)
    else:
        n = len(data)
        pairs = [((i / n) if loop else (i / max(1, n - 1)), float(v)) for i, v in enumerate(data)]
    ts, vs = [p[0] for p in pairs], [p[1] for p in pairs]
    rest = sum(vs) / len(vs) if loop else vs[0]
    return Track(ts, vs, loop, rest)


@dataclass
class ActionCycle:
    name: str
    tracks: dict
    loop: bool = True
    offsets: dict = field(default_factory=dict)
    aliases: dict = field(default_factory=dict)
    medium: str = "ground"
    leg_mode: str = "fk"
    arm_mode: str = "fk"
    leg_frame: str = "body"
    arm_frame: str = "body"
    gestures: tuple = ("open", "open")
    expect_aspect: str = ""
    max_step_jump: float = 7.5
    min_foot_sep: float = 2.0
    description: str = ""


ACTION_CYCLES = {}


def register_action_cycle(name, tracks, loop=True, offsets=None, aliases=None, medium="ground", leg_mode="fk",
                          arm_mode="fk", leg_frame="body", arm_frame="body", gestures=("open", "open"),
                          expect_aspect="", max_step_jump=7.5, min_foot_sep=2.0, description=""):
    """Register (or replace) an action from data.
    tracks: {channel: values | [(phase, value), ...]} over phase 0..1; channels in CHANNEL_DEFAULTS, missing ones keep
      their defaults. FK legs: thigh_*/knee_*/foot_* (angles, foot relative to shin); IK legs: ax_*/ay_* absolute
      ankles + foot_* absolute foot angle. FK arms: sh_*/el_*; IK arms: hx_*/hy_* hand offsets from hip.
    offsets: {channel: phase offset} (alternating limbs, lag); aliases: {channel: source_channel} (share keyframes).
    *_frame: "body" rotates angles/targets with the torso lean (swimming), "world" keeps them unrotated (standing).
    expect_aspect: "wide" | "tall" | "" — silhouette read the audit enforces."""
    for ch in tracks:
        if ch not in CHANNEL_DEFAULTS:
            raise ValueError(f"unknown channel {ch!r} for action {name!r}")
    if medium not in MEDIA or leg_mode not in ("fk", "ik") or arm_mode not in ("fk", "ik"):
        raise ValueError(f"bad medium/mode for action {name!r}")
    cyc = ActionCycle(name, {c: make_track(d, loop) for c, d in tracks.items()}, loop, dict(offsets or {}),
                      dict(aliases or {}), medium, leg_mode, arm_mode, leg_frame, arm_frame, tuple(gestures),
                      expect_aspect, max_step_jump, min_foot_sep, description)
    ACTION_CYCLES[name] = cyc
    return cyc


def list_action_cycles():
    return sorted(ACTION_CYCLES)


def eval_action_pose(action, phase, intensity=1.0, params=None):
    """Pose of `action` at `phase` (any float; looped cycles wrap, one-shot cycles clamp to 0..1).
    intensity scales motion amplitude about each channel rest value (0 = rest pose, 1 = authored; capped at 1.6, or 1.25 for IK-armed cycles).
    params (all optional): medium, lean_deg, hip_dy, hand_target_b/_f (rig-local), hand_target_b_torso/_f_torso
    (torso-frame, follows lean), hand_target_w (0..1), wall_x (lock hands onto a wall line),
    legs_from / arms_from (another action grafted on via compose_pose)."""
    cyc = ACTION_CYCLES.get(action)
    if cyc is None:
        raise ValueError(f"unknown action {action!r}; known: {list_action_cycles()}")
    params = params or {}
    k = clamp(intensity, 0.0, 1.25 if cyc.arm_mode == "ik" else 1.6)
    ch = {}
    for name, default in CHANNEL_DEFAULTS.items():
        src = cyc.tracks.get(cyc.aliases.get(name, name))
        if src is None:
            ch[name] = default
            continue
        v = src.sample(phase + cyc.offsets.get(name, 0.0))
        ch[name] = src.rest + (v - src.rest) * k
    lean = float(params.get("lean_deg", ch["lean"]))
    medium = params.get("medium", cyc.medium)
    hip = (ch["hip_x"], ch["hip_y"] + float(params.get("hip_dy", 0.0)))
    leg_rot = lean if cyc.leg_frame == "body" else 0.0
    arm_rot = lean if cyc.arm_frame == "body" else 0.0

    probe = _build_pose(hip, lean, ch["head"], medium, ((0, 0),) * 2, ((0, 0),) * 2, (0.0, 0.0), ((0, 0),) * 2,
                        ((0, 0),) * 2, cyc.gestures, ((-1.0, -1.0), (1.0, 1.0)), (action, phase, intensity))
    knees, ankles, foots, bends_l = [], [], [], []
    for s, root in (("b", probe.hip_b), ("f", probe.hip_f)):
        if cyc.leg_mode == "fk":
            th = math.radians(ch["thigh_" + s] + leg_rot)
            sh_a = th + math.radians(clamp(ch["knee_" + s], 0.0, 150.0))
            kn = (root[0] + L_THIGH * math.cos(th), root[1] + L_THIGH * math.sin(th))
            an = (kn[0] + L_SHIN * math.cos(sh_a), kn[1] + L_SHIN * math.sin(sh_a))
            foots.append(math.degrees(sh_a) + ch["foot_" + s])
        else:
            kx, ky, ex, ey = solve_two_bone(*root, ch["ax_" + s], ch["ay_" + s], L_THIGH, L_SHIN, -1.0)
            kn, an = (kx, ky), (ex, ey)
            foots.append(ch["foot_" + s] + (leg_rot if cyc.leg_frame == "body" else 0.0))
        knees.append(kn)
        ankles.append(an)
        bends_l.append(limb_bend_sign(root, kn, an))

    elbows, hands, bends_a = [], [], []
    weight = clamp(float(params.get("hand_target_w", 1.0)), 0.0, 1.0)
    for s, root in (("b", probe.shoulder_b), ("f", probe.shoulder_f)):
        if cyc.arm_mode == "fk":
            sa = math.radians(ch["sh_" + s] + arm_rot)
            fa = sa + math.radians(ch["el_" + s])
            el = (root[0] + L_UARM * math.cos(sa), root[1] + L_UARM * math.sin(sa))
            hd = (el[0] + L_FARM * math.cos(fa), el[1] + L_FARM * math.sin(fa))
            target = None
            sign = limb_bend_sign(root, el, hd)
        else:
            ox, oy = rotate_xy(ch["hx_" + s], ch["hy_" + s], arm_rot)
            target, sign = (hip[0] + ox, hip[1] + oy), 1.0
        override = params.get("hand_target_" + s)
        if override is None and params.get("hand_target_" + s + "_torso") is not None:
            override = torso_point(probe, *params["hand_target_" + s + "_torso"])
        if override is not None:
            base_t = target if target is not None else hd
            target = (lerp(base_t[0], override[0], weight), lerp(base_t[1], override[1], weight))
        if "wall_x" in params and target is not None:
            target = (float(params["wall_x"]), target[1])
        if target is not None:
            jx, jy, ex, ey = solve_two_bone(*root, *target, L_UARM, L_FARM, sign, 15.0)
            el, hd = (jx, jy), (ex, ey)
        elbows.append(el)
        hands.append(hd)
        bends_a.append(sign)

    pose = _build_pose(hip, lean, ch["head"], medium, tuple(ankles), tuple(knees), tuple(foots), tuple(hands),
                       tuple(elbows), cyc.gestures, (tuple(bends_l), tuple(bends_a)), (action, phase, intensity))
    for part, key in (("legs", "legs_from"), ("arms", "arms_from")):
        other = params.get(key)
        if other:
            sub = {kk: vv for kk, vv in params.items() if kk not in ("legs_from", "arms_from")}
            pose = compose_pose(pose, eval_action_pose(other, phase, intensity, sub), (part,))
    return pose


def phase_from_travel(travel_px, stroke_len_px, char_scale, medium="ground", t=0.0, idle_hz=0.45):
    """Distance-driven cycle phase (lesson L04 generalised): phase = travel / (stroke_len * scale), in cycles.
    Water/air/wall add idle_hz*t so a hovering character still treads; pass cumulative travel and the clock t."""
    phase = float(travel_px) / max(8.0, float(stroke_len_px) * float(char_scale))
    if medium != "ground":
        phase += float(idle_hz) * float(t)
    return phase


# ---------------------------------------------------------------- built-in cycles
_BODY_TREAD = {
    "thigh_b": wave(12, 60.0, 12.0, 0.0), "knee_b": wave(12, 72.0, 18.0, 0.22),
    "foot_b": wave(12, 4.0, 14.0, 0.05),
}
_TREAD_ALIASES = {"thigh_f": "thigh_b", "knee_f": "knee_b", "foot_f": "foot_b"}
_TREAD_OFFSETS = {"thigh_f": 0.5, "knee_f": 0.5, "foot_f": 0.5}

register_action_cycle(
    "swim_flutter",
    {"lean": wave(16, 76.0, 2.5, 0.0, 2), "hip_y": wave(16, -62.0, 1.5, 0.25, 2), "head": wave(16, -44.0, 3.0, 0.1, 2),
     "thigh_b": wave(16, 92.0, 15.0, 0.0, 2), "knee_b": wave(16, 20.0, 15.0, 0.17, 2),
     "foot_b": wave(16, 6.0, 12.0, 0.05, 2),
     "sh_b": [-82, -55, -10, 35, 52, 25, -30, -66], "el_b": [-8, -22, -38, -25, -30, -70, -75, -35]},
    aliases={"thigh_f": "thigh_b", "knee_f": "knee_b", "foot_f": "foot_b", "sh_f": "sh_b", "el_f": "el_b"},
    offsets={"thigh_f": 0.25, "knee_f": 0.25, "foot_f": 0.25, "sh_f": 0.5, "el_f": 0.5},
    medium="water", expect_aspect="wide", min_foot_sep=1.0,
    description="Horizontal swimmer: alternating flutter kick from the hips with knee lag, alternating arm strokes.")

register_action_cycle(
    "swim_glide",
    {"lean": wave(12, 80.0, 1.5, 0.0), "hip_y": wave(12, -62.0, 1.2, 0.2), "head": wave(12, -48.0, 2.0, 0.15),
     "thigh_b": wave(12, 92.0, 5.0, 0.0), "knee_b": wave(12, 8.0, 6.0, 0.15), "foot_b": wave(12, 8.0, 6.0, 0.05),
     "sh_b": wave(12, -85.0, 3.0, 0.1), "el_b": wave(12, -6.0, 4.0, 0.2)},
    aliases={"thigh_f": "thigh_b", "knee_f": "knee_b", "foot_f": "foot_b", "sh_f": "sh_b", "el_f": "el_b"},
    offsets={"thigh_f": 0.5, "knee_f": 0.5, "foot_f": 0.5, "sh_f": 0.06, "el_f": 0.06},
    medium="water", expect_aspect="wide", min_foot_sep=0.0,
    description="Streamlined glide: arms together ahead of the head, lazy kick, slight body undulation.")

register_action_cycle(
    "float_idle",
    dict(_BODY_TREAD, lean=wave(12, 4.0, 1.5, 0.0), hip_y=wave(12, -62.0, 2.2, 0.0), head=wave(12, 0.0, 3.0, 0.2),
         sh_b=wave(12, 38.0, 20.0, 0.0), el_b=wave(12, -52.0, 22.0, 0.2)),
    aliases=dict(_TREAD_ALIASES, sh_f="sh_b", el_f="el_b"),
    offsets=dict(_TREAD_OFFSETS, sh_f=0.5, el_f=0.5), medium="water", expect_aspect="tall", min_foot_sep=0.0,
    description="Treading water upright: eggbeater legs, sculling arms, gentle bob.")

register_action_cycle(
    "kick_off",
    {"lean": wave(12, 8.0, 3.0, 0.0, 2), "hip_y": wave(12, -62.0, 2.0, 0.25, 2), "head": wave(12, -6.0, 3.0, 0.1, 2),
     "thigh_b": wave(12, 94.0, 22.0, 0.0, 2), "knee_b": wave(12, 28.0, 24.0, 0.17, 2),
     "foot_b": wave(12, 10.0, 14.0, 0.05, 2), "sh_b": wave(12, -168.0, 5.0, 0.0), "el_b": wave(12, -8.0, 5.0, 0.2)},
    aliases={"thigh_f": "thigh_b", "knee_f": "knee_b", "foot_f": "foot_b", "sh_f": "sh_b", "el_f": "el_b"},
    offsets={"thigh_f": 0.06, "knee_f": 0.1, "foot_f": 0.12, "sh_f": 0.04, "el_f": 0.04},
    medium="water", expect_aspect="tall", min_foot_sep=0.0,
    description="Push-off burst: arms stretched overhead, fast whipping kick, body upright and rising.")

_STAND_LEGS = {"ax_b": [-12.0], "ax_f": [13.0], "ay_b": [ANKLE_FLOOR_Y], "ay_f": [ANKLE_FLOOR_Y],
               "foot_b": [0.0], "foot_f": [0.0]}

register_action_cycle(
    "climb",
    {"lean": wave(12, 12.0, 2.0, 0.0, 2), "hip_y": wave(12, -62.0, 3.0, 0.25, 2), "head": wave(12, -6.0, 3.0, 0.2, 2),
     "thigh_b": wave(12, 70.0, 22.0, 0.0), "knee_b": wave(12, 52.0, 38.0, 0.18),
     "foot_b": wave(12, -78.0, 8.0, 0.0),
     "hx_b": [44, 46, 48, 44, 42, 40, 40, 42], "hy_b": [-104, -112, -106, -86, -64, -46, -52, -82]},
    aliases={"thigh_f": "thigh_b", "knee_f": "knee_b", "foot_f": "foot_b", "hx_f": "hx_b", "hy_f": "hy_b"},
    offsets={"thigh_f": 0.5, "knee_f": 0.5, "foot_f": 0.5, "hx_f": 0.5, "hy_f": 0.5},
    medium="wall", arm_mode="ik", leg_frame="world", arm_frame="world", gestures=("grip", "grip"),
    expect_aspect="tall", min_foot_sep=0.0, max_step_jump=9.0,
    description="Alternating reach and pull; hands stay on the wall line (params wall_x), knees drive upward.")

register_action_cycle(
    "dig",
    {"lean": [(0.0, 8), (0.18, 4), (0.38, 12), (0.58, 36), (0.72, 48), (0.86, 28), (1.0, 8)],
     "hip_y": [(0.0, -62), (0.18, -64), (0.38, -62), (0.58, -54), (0.72, -48), (0.86, -56), (1.0, -62)],
     "hip_x": [(0.0, 0), (0.38, -2), (0.72, 5), (1.0, 0)], "head": wave(8, 4.0, 3.0, 0.0),
     "hx_b": [(0.0, 26), (0.18, 22), (0.38, 20), (0.58, 38), (0.72, 54), (0.86, 40), (1.0, 26)],
     "hy_b": [(0.0, -66), (0.18, -92), (0.38, -102), (0.58, -62), (0.72, -26), (0.86, -50), (1.0, -66)],
     "hx_f": [(0.0, 40), (0.18, 36), (0.38, 34), (0.58, 52), (0.72, 68), (0.86, 54), (1.0, 40)],
     "hy_f": [(0.0, -56), (0.18, -80), (0.38, -90), (0.58, -48), (0.72, -14), (0.86, -38), (1.0, -56)],
     **_STAND_LEGS},
    medium="ground", leg_mode="ik", arm_mode="ik", leg_frame="world", arm_frame="world", gestures=("grip", "grip"),
    expect_aspect="", max_step_jump=9.0,
    description="Shovel dig: wind-up, chop, torso pump and hip drop on the drive, recover.")

register_action_cycle(
    "pull_rope",
    {"lean": wave(12, -14.0, 3.0, 0.0, 2), "hip_y": wave(12, -62.0, 2.5, 0.25, 2), "hip_x": wave(12, -3.0, 2.0, 0.0, 2),
     "head": wave(12, 6.0, 3.0, 0.1, 2),
     "hx_b": [56, 48, 36, 26, 24, 34, 46, 54], "hy_b": [-84, -80, -74, -66, -62, -70, -80, -86],
     "ax_b": [-18.0], "ax_f": [16.0], "ay_b": [ANKLE_FLOOR_Y], "ay_f": [ANKLE_FLOOR_Y], "foot_b": [0.0],
     "foot_f": [0.0]},
    aliases={"hx_f": "hx_b", "hy_f": "hy_b"}, offsets={"hx_f": 0.5, "hy_f": 0.5},
    medium="ground", leg_mode="ik", arm_mode="ik", leg_frame="world", arm_frame="world", gestures=("grip", "grip"),
    description="Hand-over-hand haul: braced feet, torso leaning back, hands alternate reach and pull.")

register_action_cycle(
    "strike",
    {"lean": [(0.0, 0), (0.25, -14), (0.35, -16), (0.5, 22), (0.62, 30), (0.8, 16), (1.0, 2)],
     "hip_y": [(0.0, -62), (0.25, -60), (0.35, -58), (0.5, -57), (0.62, -58), (0.8, -60), (1.0, -62)],
     "hip_x": [(0.0, 0), (0.35, -6), (0.5, 3), (0.62, 8), (1.0, 0)], "head": [(0.0, 0), (0.35, 6), (0.62, -6), (1.0, 0)],
     "hx_b": [(0.0, 28), (0.12, 32), (0.25, 0), (0.35, -22), (0.5, 40), (0.62, 62), (0.8, 46), (1.0, 28)],
     "hy_b": [(0.0, -32), (0.12, -72), (0.25, -100), (0.35, -92), (0.5, -62), (0.62, -56), (0.8, -42), (1.0, -32)],
     "hx_f": [(0.0, 26), (0.35, 32), (0.62, 24), (1.0, 26)], "hy_f": [(0.0, -30), (0.35, -42), (0.62, -26), (1.0, -30)],
     "ax_b": [(0.0, -14), (0.35, -22), (0.62, -20), (1.0, -14)], "ax_f": [(0.0, 14), (0.35, 12), (0.62, 24), (1.0, 14)],
     "ay_b": [ANKLE_FLOOR_Y], "ay_f": [ANKLE_FLOOR_Y], "foot_b": [0.0], "foot_f": [0.0]},
    loop=False, medium="ground", leg_mode="ik", arm_mode="ik", leg_frame="world", arm_frame="world",
    gestures=("grip", "grip"), max_step_jump=14.0,
    description="One-shot strike: anticipation (wind-up back), fast strike, follow-through and recover.")

register_action_cycle(
    "hold_carry",
    {"lean": wave(8, 4.0, 1.0), "hip_y": wave(8, -62.0, 1.0, 0.1), "head": wave(8, 3.0, 2.0, 0.2),
     "hx_b": wave(8, 30.0, 1.5, 0.0), "hy_b": wave(8, -42.0, 1.5, 0.15),
     "hx_f": wave(8, 26.0, 1.5, 0.1), "hy_f": wave(8, -38.0, 1.5, 0.25), **_STAND_LEGS},
    medium="ground", leg_mode="ik", arm_mode="ik", leg_frame="world", arm_frame="world", gestures=("open", "open"),
    description="Both hands cradle an object (params hand_target_b/_f or *_torso); legs come from params legs_from.")


# ---------------------------------------------------------------- detectors (pure numeric)
def pose_bbox(pose):
    """Silhouette bbox (x0, y0, x1, y1) of all joints, head circle and toe tips."""
    pts = list(pose.joints())
    hx, hy = head_center(pose)
    pts += [(hx + HEAD_RADIUS * math.cos(a), hy + HEAD_RADIUS * math.sin(a)) for a in (0.0, 1.57, 3.14, 4.71)]
    for an, fd in ((pose.ankle_b, pose.foot_b_deg), (pose.ankle_f, pose.foot_f_deg)):
        pts.append((an[0] + 18.0 * math.cos(math.radians(fd)), an[1] + 18.0 * math.sin(math.radians(fd))))
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def _joint_vector(pose):
    return [c for p in pose.joints() + [head_center(pose)] for c in p]


def audit_pose_cycle(action, steps=60, intensity=1.0, params=None):
    """Numeric audit of one action over its cycle: silhouette spread, continuity (max joint jump per 1/steps of the
    cycle, incl. wrap), foot separation, bone-length drift, and floor behaviour per medium."""
    cyc = ACTION_CYCLES[action]
    poses = [eval_action_pose(action, i / steps, intensity, params) for i in range(steps + 1)]
    cyc_poses = poses[:-1] if cyc.loop else poses
    x0, y0, x1, y1 = 1e9, 1e9, -1e9, -1e9
    for p in cyc_poses:
        bx0, by0, bx1, by1 = pose_bbox(p)
        x0, y0, x1, y1 = min(x0, bx0), min(y0, by0), max(x1, bx1), max(y1, by1)
    w, h = x1 - x0, y1 - y0
    max_jump = 0.0
    for a, b in zip(poses[:-1], poses[1:]):
        va, vb = _joint_vector(a), _joint_vector(b)
        max_jump = max(max_jump, max(math.hypot(va[i] - vb[i], va[i + 1] - vb[i + 1]) for i in range(0, len(va), 2)))
    seps = [math.hypot(p.ankle_b[0] - p.ankle_f[0], p.ankle_b[1] - p.ankle_f[1]) for p in cyc_poses]
    bone_err = 0.0
    for p in cyc_poses:
        for r, j, e, l1, l2 in ((p.hip_b, p.knee_b, p.ankle_b, L_THIGH, L_SHIN), (p.hip_f, p.knee_f, p.ankle_f, L_THIGH, L_SHIN),
                                (p.shoulder_b, p.elbow_b, p.hand_b, L_UARM, L_FARM), (p.shoulder_f, p.elbow_f, p.hand_f, L_UARM, L_FARM)):
            bone_err = max(bone_err, abs(math.hypot(j[0] - r[0], j[1] - r[1]) - l1), abs(math.hypot(e[0] - j[0], e[1] - j[1]) - l2))
    ankle_ys = [a[1] for p in cyc_poses for a in (p.ankle_b, p.ankle_f)]
    pinned = sum(1 for p in cyc_poses if abs(p.ankle_b[1] - ANKLE_FLOOR_Y) < 1.5 and abs(p.ankle_f[1] - ANKLE_FLOOR_Y) < 1.5)
    medium = cyc_poses[0].medium
    floor_locked = (pinned / len(cyc_poses)) > 0.5
    pen = max(ankle_ys) - ANKLE_FLOOR_Y
    issues = []
    if max_jump > cyc.max_step_jump * max(1.0, intensity):
        issues.append(f"joint jump {max_jump:.1f} > {cyc.max_step_jump}")
    if bone_err > 0.6:
        issues.append(f"bone length drift {bone_err:.2f}")
    if max(w, h) < 60.0:
        issues.append("silhouette too small")
    aspect = w / max(1e-6, h)
    if cyc.expect_aspect == "wide" and aspect < 1.4:
        issues.append(f"expected wide silhouette, aspect {aspect:.2f}")
    if cyc.expect_aspect == "tall" and aspect > 1.0:
        issues.append(f"expected tall silhouette, aspect {aspect:.2f}")
    if min(seps) < cyc.min_foot_sep * min(1.0, intensity):
        issues.append(f"feet merge (min sep {min(seps):.1f})")
    if medium != "ground" and floor_locked:
        issues.append("legs floor-locked underwater/in air (ankles pinned at sole y=0)")
    if medium == "ground" and pen > 1.0:
        issues.append(f"foot below floor by {pen:.1f}")
    return {"action": action, "medium": medium, "loop": cyc.loop, "bbox_w": round(w, 1), "bbox_h": round(h, 1),
            "aspect": round(aspect, 2), "max_step_jump": round(max_jump, 2), "jump_limit": cyc.max_step_jump,
            "min_foot_sep": round(min(seps), 1), "max_foot_sep": round(max(seps), 1), "bone_drift": round(bone_err, 3),
            "lean_range_deg": (round(min(p.torso_lean_deg for p in cyc_poses), 1), round(max(p.torso_lean_deg for p in cyc_poses), 1)),
            "ankle_y_range": (round(min(ankle_ys), 1), round(max(ankle_ys), 1)), "floor_locked": floor_locked,
            "issues": issues, "ok": not issues}


def audit_all_action_cycles(intensities=(1.0,)):
    """Audit every registered action (at each intensity). Returns {"ok": bool, "actions": {name: metrics}}."""
    out, ok = {}, True
    for name in list_action_cycles():
        for it in intensities:
            m = audit_pose_cycle(name, intensity=it, params={"medium": ACTION_CYCLES[name].medium})
            out[name if len(intensities) == 1 else f"{name}@{it}"] = m
            ok = ok and m["ok"]
    return {"ok": ok, "actions": out}


def run_selftest():
    """Selftest: audits, IK reach clamp, blend continuity, phase law, registration from data. Returns True or raises."""
    rep = audit_all_action_cycles((0.5, 1.0, 1.25))
    assert rep["ok"], {k: v["issues"] for k, v in rep["actions"].items() if not v["ok"]}
    jx, jy, ex, ey = solve_two_bone(0.0, 0.0, 500.0, 0.0, 20.0, 20.0, 1.0)
    assert abs(math.hypot(ex, ey) - 40.0) < 0.2 and abs(math.hypot(jx, jy) - 20.0) < 1e-6
    a, b = eval_action_pose("float_idle", 0.3), eval_action_pose("swim_flutter", 0.3)
    prev, worst = blend_poses(a, b, 0.0), 0.0
    for i in range(1, 41):
        cur = blend_poses(a, b, i / 40.0)
        worst = max(worst, max(math.hypot(p[0] - q[0], p[1] - q[1]) for p, q in zip(cur.joints(), prev.joints())))
        prev = cur
    assert worst < 14.0, f"blend jump {worst:.1f}"
    assert abs(phase_from_travel(190.0 * 0.5, 190.0, 0.5) - 1.0) < 1e-9
    assert phase_from_travel(0.0, 80.0, 0.7, "water", t=2.0) > 0.5 and phase_from_travel(0.0, 80.0, 0.7) == 0.0
    cyc = register_action_cycle("selftest_wave", {"sh_b": wave(8, 0.0, 40.0), "el_b": [-30.0]}, aliases={"sh_f": "sh_b"},
                                offsets={"sh_f": 0.5}, medium="air", expect_aspect="")
    assert cyc.name in ACTION_CYCLES and audit_pose_cycle("selftest_wave")["max_step_jump"] > 0.0
    del ACTION_CYCLES["selftest_wave"]
    hold = eval_action_pose("hold_carry", 0.2, params={"medium": "water", "legs_from": "float_idle",
                                                        "hand_target_b": (30.0, -40.0), "hand_target_f": (30.0, -40.0)})
    assert hold.medium == "water" and abs(hold.hand_f[0] - 30.0) < 0.6 and hold.ankle_b[1] < ANKLE_FLOOR_Y - 5.0
    return True


if __name__ == "__main__":
    import json
    print(json.dumps(audit_all_action_cycles(), indent=1, default=str))
    print("selftest:", run_selftest())
