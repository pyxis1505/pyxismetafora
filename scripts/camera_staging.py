#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
camera_staging.py — PyxisMetafora v17.0.0 generic multi-lane camera staging (any vertical arena).

Input : "focus beats" (time, target id | list of ids | "all", shot wide|medium|close) + a world anchor function.
Output: camera (x, y, zoom) + `char_scale` so a hero is >= 12 % of screen height at wide, 15 % medium, 22 % close.
Method: each beat defines a target pose (single hero -> shot zoom; group -> fit extents inside the 12 % top /
        18 % bottom safe band); a critically-damped spring follows the target pose, so the camera path is C1
        (position AND velocity continuous: no 1-frame jumps, lesson L02) and adds a slow breathing drift
        so no hold is ever static (lesson L08). Tracks are baked once (120 Hz) and sampled with cubic Hermite.
"""
import math
import numpy as np
import world_optics_physics as wop

SAFE_TOP_FRAC = 0.12
SAFE_BOTTOM_FRAC = 0.82
HERO_REF_H = 184.0          # world px of an upright hero at char_scale 1.0 (calibrated: measured alpha height of the posed diver)
HERO_UP, HERO_DOWN = 0.7, 0.3   # hero anchor sits 70 % up from the feet / 30 % above the bottom edge
HERO_ASPECT = 46.0 / 110.0
LABEL_PX = 40.0
# Targets sit ~13 % above min_ratio: treading/floatie silhouettes measure ~12 % shorter than HERO_REF_H.
SHOTS = {
    "wide":   {"zoom": 1.00, "min_zoom": 0.38, "ratio": 0.145, "min_ratio": 0.12},
    "medium": {"zoom": 1.00, "min_zoom": 0.60, "ratio": 0.190, "min_ratio": 0.15},
    "close":  {"zoom": 1.20, "min_zoom": 0.90, "ratio": 0.265, "min_ratio": 0.22},
}


def shot_min_ratio(shot: str) -> float:
    return SHOTS[shot]["min_ratio"]


def char_scale_for(zoom: float, ratio: float, screen_h: int = 1280, ref_h: float = HERO_REF_H) -> float:
    """char_scale that makes a hero `ratio` of the screen height at camera `zoom`."""
    return ratio * screen_h / (max(1e-3, zoom) * ref_h)


def hero_screen_box(sx: float, sy: float, ratio: float, screen_h: int = 1280) -> tuple:
    hp = ratio * screen_h
    hw = hp * HERO_ASPECT
    return (sx - hw * 0.5, sy - hp * HERO_UP, sx + hw * 0.5, sy + hp * HERO_DOWN)


def validate_framing_box(box: tuple, screen_h: int = 1280, label_px: float = LABEL_PX) -> dict:
    """Safe-area check of a hero box plus its name label above it (wraps wop.validate_safe_area_box)."""
    y0 = box[1] - label_px
    return wop.validate_safe_area_box(y0, box[3] - y0, screen_h=screen_h)


def _resolve_time(entry: dict, timeline: dict):
    if "t" in entry:
        return float(entry["t"])
    key = entry.get("at") or entry.get("key")
    if key is None or key not in timeline:
        return None
    return float(timeline[key]) + float(entry.get("offset", 0.0))


def beats_from_rules(timeline: dict, rules: list, overrides: list | None = None) -> list:
    """Focus beats from arena rules {key|at, offset, target, shot, ...}; a story `camera_beats` list replaces the rules.
    Entries may use absolute `t` or a timeline key (`at` + `offset`), so beats move with the timeline."""
    out = []
    for entry in (overrides if overrides else rules):
        t = _resolve_time(entry, timeline)
        if t is None:
            continue
        shot = entry.get("shot", "medium")
        if shot not in SHOTS:
            raise ValueError(f"unknown shot '{shot}' (use {sorted(SHOTS)})")
        b = {k: v for k, v in entry.items() if k not in ("at", "key", "offset", "t")}
        b.update({"t": t, "shot": shot, "target": entry.get("target", "all")})
        out.append(b)
    out.sort(key=lambda b: b["t"])
    return out


def validate_beats(beats: list, min_gap: float = 1.0) -> list:
    """Readability issues: beats closer than min_gap seconds cannot settle."""
    return [f"beats at t={a['t']:.2f}s and t={b['t']:.2f}s are < {min_gap}s apart"
            for a, b in zip(beats, beats[1:]) if b["t"] - a["t"] < min_gap]


def active_beat(beats: list, t: float) -> dict:
    cur = beats[0]
    for b in beats:
        if b["t"] - b.get("lead", 0.35) <= t:
            cur = b
        else:
            break
    return cur


def target_pose(beat: dict, anchors: dict, hero_ids, screen_w: int = 720, screen_h: int = 1280) -> dict:
    """Target camera pose (x, y, zoom, ratio) for one beat given world anchors {id: (x, y)}."""
    spec = SHOTS[beat["shot"]]
    tg = beat["target"]
    ids = list(hero_ids) if tg == "all" else ([tg] if isinstance(tg, str) else list(tg))
    pts = [anchors[i] for i in ids if i in anchors]
    ratio = float(beat.get("ratio", spec["ratio"]))
    hp = ratio * screen_h
    top, bot = beat.get("band", (screen_h * SAFE_TOP_FRAC, screen_h * SAFE_BOTTOM_FRAC))
    pad_t, pad_b = hp * HERO_UP + LABEL_PX, hp * HERO_DOWN + 10.0
    zmax = float(beat.get("zoom", spec["zoom"]))
    if len(pts) <= 1:
        x, y = pts[0] if pts else (screen_w * 0.5, screen_h * 0.5)
        zoom = zmax
        scr_y = (top + bot) * 0.5 + 0.2 * hp + LABEL_PX * 0.5
        return {"x": x, "y": y - (scr_y - screen_h * 0.5) / zoom, "zoom": zoom, "ratio": ratio}
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    ext_x, ext_y = max(xs) - min(xs), max(ys) - min(ys)
    z_y = ((bot - top) - pad_t - pad_b) / max(ext_y, 1.0)
    z_x = (screen_w * 0.96 - hp * HERO_ASPECT) / max(ext_x, 1.0)
    zoom = max(float(beat.get("min_zoom", spec["min_zoom"])), min(zmax, z_y, z_x))
    scr_mid = (top + pad_t + bot - pad_b) * 0.5
    y_mid = (min(ys) + max(ys)) * 0.5
    return {"x": (min(xs) + max(xs)) * 0.5, "y": y_mid - (scr_mid - screen_h * 0.5) / zoom, "zoom": zoom, "ratio": ratio}


def breathing(t: float) -> tuple:
    """Always-on slow drift (dx, dy px, zoom factor): no hold is ever perfectly static (L08)."""
    return (7.0 * math.sin(math.tau * t / 6.1 + 0.4), 9.0 * math.sin(math.tau * t / 4.7 + 1.1),
            1.0 + 0.010 * math.sin(math.tau * t / 7.3))


def _spring_step(x, v, g, w, dt):
    """Exact critically damped step toward constant target g."""
    e = math.exp(-w * dt)
    d = x - g
    j = v + w * d
    return g + (d + j * dt) * e, (v - w * j * dt) * e


class StagingTrack:
    """Baked camera + stroke-phase track; `.at(t)` is C1 in camera channels."""

    def __init__(self, dt, pos, vel, shots, phases, screen_h):
        self.dt, self.pos, self.vel, self.shots, self.phases, self.screen_h = dt, pos, vel, shots, phases, screen_h

    def _idx(self, t):
        f = max(0.0, t) / self.dt
        i = min(int(f), len(self.pos) - 2)
        return i, min(1.0, f - i)

    def at(self, t: float) -> dict:
        i, u = self._idx(t)
        h00, h10, h01, h11 = 2 * u**3 - 3 * u**2 + 1, u**3 - 2 * u**2 + u, -2 * u**3 + 3 * u**2, u**3 - u**2
        c = h00 * self.pos[i] + h10 * self.dt * self.vel[i] + h01 * self.pos[i + 1] + h11 * self.dt * self.vel[i + 1]
        bx, by, bz = breathing(t)
        zoom = float(c[2]) * bz
        return {"cam_x": float(c[0]) + bx, "cam_y": float(c[1]) + by, "cam_z": zoom, "ratio": float(c[3]),
                "char_scale": char_scale_for(zoom, float(c[3]), self.screen_h), "shot": self.shots[i if u < 0.5 else i + 1]}

    def phase(self, key: str, t: float) -> float:
        i, u = self._idx(t)
        a = self.phases[key]
        return float(a[i] * (1.0 - u) + a[i + 1] * u)


def bake_track(beats: list, anchors_fn, hero_ids, duration: float, screen_w: int = 720, screen_h: int = 1280,
               rate: float = 120.0, omega: float = 4.8, stroke_ids=(), stroke_len_px: float = 46.0) -> StagingTrack:
    """Integrates the spring over [0, duration]; also integrates stroke phase = travel_px / (stroke_len_px * char_scale)."""
    dt = 1.0 / rate
    n = int(math.ceil(duration * rate)) + 2
    pos, vel, shots = np.zeros((n, 4)), np.zeros((n, 4)), []
    phases = {k: np.zeros(n) for k in stroke_ids}
    prev = None
    state = None
    for i in range(n):
        t = i * dt
        beat = active_beat(beats, t)
        w = float(beat.get("omega", omega))
        goal = target_pose(beat, anchors_fn(t + 1.6 / w), hero_ids, screen_w, screen_h)
        g = np.array([goal["x"], goal["y"], goal["zoom"], goal["ratio"]])
        if state is None:
            state = (g.copy(), np.zeros(4))
        else:
            x, v = state
            for c in range(4):
                x[c], v[c] = _spring_step(x[c], v[c], g[c], w, dt)
        pos[i], vel[i] = state
        shots.append(beat["shot"])
        if stroke_ids:
            cur = anchors_fn(t)
            zoom_f = float(pos[i][2]) * breathing(t)[2]
            cs = char_scale_for(zoom_f, float(pos[i][3]), screen_h)
            for k in stroke_ids:
                step = 0.0 if prev is None else math.hypot(cur[k][0] - prev[k][0], cur[k][1] - prev[k][1])
                phases[k][i] = (phases[k][i - 1] if i else 0.0) + step / (stroke_len_px * cs)
            prev = cur
    return StagingTrack(dt, pos, vel, shots, phases, screen_h)


def sample_times_for_beats(beats: list, settle_s: float = 1.6) -> list:
    """(t, shot) per beat, taken once the camera has settled (or just before the next beat)."""
    out = []
    for i, b in enumerate(beats):
        t = b["t"] + settle_s
        if i + 1 < len(beats):
            t = min(t, beats[i + 1]["t"] - beats[i + 1].get("lead", 0.35) - 0.05)
        out.append((max(t, b["t"]), b["shot"], b["target"]))
    return out
