#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
arena_ocean_dive.py — PyxisMetafora v17.0.0 Vertical Arena Orchestrator (Deep-Sea Ocean Dive)
Orchestrator + arena-plugin contract (preflight / render / audit_kinematics / audit_frames) delegating world, HUD and
4-layer craft to `arena_ocean_world.py` / `arena_craft_layers.py`, diver/Noah drawing to `arena_ocean_actors.py` and
all camera work to the generic `camera_staging.py`. Every time and x position derives from the story timeline/layout.
"""
import contextlib
import json
import math
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
import cairo
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import studio_interior_rig as rig
import cinema_look as cl
import world_optics_physics as wop
import camera_staging as cs
import arena_craft_layers as acl
import arena_ocean_actors as actors
from arena_ocean_world import (
    W, H, SURFACE_Y, METER_PX, CTA_Y_TOP, CTA_HEIGHT, WALL_INNER_X,
    clamp, lerp, smoothstep, smootherstep, hex_rgb, depth_to_y,
    draw_ocean_world, draw_abyssal_pearl, draw_editorial_sfx,
    draw_4opt_glass_cta, draw_depth_ruler_hud, draw_ocean_foreground,
)
from arena_ocean_actors import draw_pyxis_diver, draw_noah_pyxis

ARENA_NAME = "ocean_dive"
HERO_IDS = ("hype", "over", "cons", "grind")
BASE_CHAR_SCALE = 0.68
STROKE_LEN_PX = 46.0
KICK_FREQ = {"hype": 10.5, "over": 5.2, "cons": 6.4, "grind": 9.8}
MOVING_STATES = ("sprint", "swim", "steady", "rocket_up")
DEFAULT_LANES = (112.0, 272.0, 444.0, 604.0)
TIMELINE_DEFAULTS = {
    "hype_burn_t": 4.2, "over_stop_t": 9.6, "cutaway_start_t": 14.2, "cutaway_end_t": 18.1, "grind_grab_t": 21.0,
    "twist_gasp_t": 22.5, "cons_catch_t": 24.4, "zoom_out_t": 26.8, "cta_start_t": 28.0,
}
# (derived key, anchor key, offset s) — evaluated in order, only when the story did not set the derived key itself.
DERIVED_TIMELINE = (
    ("over_zap_t", "over_stop_t", 1.6), ("noah_plop_t", "cutaway_start_t", 0.75), ("noah_shiver_t", "cutaway_start_t", 1.4),
    ("noah_walk_t", "cutaway_start_t", 2.1), ("converge_t", "cutaway_end_t", -0.1), ("rocket_t", "twist_gasp_t", 0.5),
    ("rocket_end_t", "rocket_t", 2.0), ("cta_end_t", "cta_start_t", 6.0), ("hype_bubble_t", "hype_burn_t", 0.1),
    ("over_bubble_t", "over_stop_t", 0.2), ("noah_bubble_t", "cutaway_start_t", 0.9),
)
LAYOUT_DEFAULTS = {"pearl_x": 510.0, "noah_x0": 974.0, "noah_x1": 1230.0, "hand_dx": 22.0}
# Timeline-keyed focus beats (camera_staging.beats_from_rules); a story `camera_beats` list replaces them.
CAMERA_RULES = (
    {"t": 0.0, "target": "all", "shot": "wide"},
    {"at": "hype_burn_t", "offset": -0.8, "target": "hype", "shot": "close"},
    {"at": "over_stop_t", "offset": -0.6, "target": "over", "shot": "close"},
    {"at": "cutaway_start_t", "target": "noah", "shot": "medium", "zoom": 1.25, "omega": 5.0},
    {"at": "cutaway_end_t", "offset": -0.3, "target": ["grind", "cons", "pearl"], "shot": "medium", "omega": 4.2},
    {"at": "grind_grab_t", "offset": -0.5, "target": "grind", "shot": "close"},
    {"at": "twist_gasp_t", "offset": 0.3, "target": ["cons", "pearl"], "shot": "medium"},
    {"at": "cons_catch_t", "offset": -0.3, "target": "cons", "shot": "close"},
    {"at": "zoom_out_t", "target": "all", "shot": "wide", "omega": 3.4, "band": (CTA_Y_TOP + CTA_HEIGHT + 22.0, H * cs.SAFE_BOTTOM_FRAC)},
)
# (timeline key, particle kind, target anchor, dx/dy in hero heights) — every action beat must touch something.
ACTION_EVENTS = (
    ("hype_burn_t", "burn", "hype", 0.10, -0.45), ("over_stop_t", "stop", "over", 0.0, 0.0),
    ("over_zap_t", "zap", "over", 0.30, -0.30), ("noah_plop_t", "splash", "noah", -0.124, 0.235),
    ("grind_grab_t", "grab", "pearl", 0.0, 0.10), ("twist_gasp_t", "gasp", "grind", 0.10, -0.55),
    ("rocket_t", "rocket", "grind", 0.0, 0.30), ("cons_catch_t", "catch", "cons", 0.136, -0.173),
)
ROCKET_PUFF_OFFSETS = (0.35, 0.7, 1.05, 1.4)
LIGHT_COLOR = (1.0, 0.93, 0.72)


def _derive_timeline(base: dict) -> dict:
    """Adds derived keys (all relative to base keys) unless the story overrides them."""
    tl = dict(base)
    for key, anchor, off in DERIVED_TIMELINE:
        tl.setdefault(key, round(tl[anchor] + off, 6))
    return tl


def _parse_story_cfg(story: dict) -> dict:
    """Extracts 100% data-driven names, colors, bubbles, SFX labels, timeline, layout & camera beats from story.json."""
    d_def = {
        "hype":  {"name": "HYPE",         "color": "#F59E0B", "bubble": "10 Dive Hacks!"},
        "over":  {"name": "OVERTHINKING", "color": "#14B8A6", "bubble": "Wait... what if?"},
        "cons":  {"name": "CONSISTENCY",  "color": "#3B82F6", "bubble": ""},
        "grind": {"name": "GRIND",        "color": "#EF4444", "bubble": ""},
    }
    d_in = story.get("divers", {})
    divers = {}
    for k, v in d_def.items():
        merged = dict(v)
        if isinstance(d_in.get(k), dict):
            merged.update(d_in[k])
        merged["rgb"] = hex_rgb(merged["color"])
        divers[k] = merged

    by_in = story.get("bystander", {})
    bystander = {
        "name": by_in.get("name", "NOAH"),
        "rgb": hex_rgb(by_in.get("color", "#4ADE80")),
        "bubble": by_in.get("bubble", "Too cold. Next week."),
    }
    sfx_def = {
        "splash": "SPLASH!", "beep": "BEEP!", "zap": "ZAP!", "plop": "PLOP!",
        "ting": "TING!", "gasp": "GASP!", "whoosh": "WHOOSH!", "chime": "CHIME!",
    }
    sfx_labels = dict(sfx_def)
    sfx_labels.update(story.get("sfx_labels", {}))

    cta_in = story.get("cta", {})
    cta = {
        "eyebrow": cta_in.get("eyebrow", "THE ABYSSAL PEARL  •  COMMENT BELOW"),
        "headline": cta_in.get("headline", "Which diver are you?"),
    }
    base_tl = {**TIMELINE_DEFAULTS, **{k: float(v) for k, v in story.get("timeline", {}).items()}}
    return {
        "bpm": float(story.get("bpm", 100.0)),
        "fps": int(story.get("fps", 60)),
        "duration": float(story.get("duration", 36.0)),
        "watermark": story.get("watermark", "@pyxislearn"),
        "divers": divers,
        "bystander": bystander,
        "sfx_labels": sfx_labels,
        "cta": cta,
        "base_timeline": base_tl,
        "timeline": _derive_timeline(base_tl),
        "layout": {**LAYOUT_DEFAULTS, **{k: float(v) for k, v in story.get("layout", {}).items()}},
        "lanes": tuple(float(x) for x in story.get("lanes", DEFAULT_LANES)),
        "camera_beats": story.get("camera_beats"),
    }


@lru_cache(maxsize=8)
def _cfg_for_timeline(tl_json: str) -> dict:
    return _parse_story_cfg({"timeline": json.loads(tl_json)})


def _world_kinematics(t: float, lanes, tl: dict, lay: dict) -> dict:
    """Strictly C0-continuous character/pearl/Noah motion; every time derives from `tl`, every x from lanes/layout."""
    pearl_x, hand_dx = lay["pearl_x"], lay["hand_dx"]
    grab_x, cons_mid_x, cons_catch_x = pearl_x + 35.0, pearl_x - 115.0, pearl_x - 5.0
    tw, rocket_t, rocket_end_t = tl["twist_gasp_t"], tl["rocket_t"], tl["rocket_end_t"]
    rk = rocket_end_t - rocket_t
    conv_t = tl["converge_t"]
    conv_u = smoothstep((t - conv_t) / max(0.5, tl["grind_grab_t"] - conv_t))

    # 1. HYPE
    if t < tl["hype_burn_t"]:
        hype_m, hype_o2, hype_st = lerp(4.0, 32.0, 1.0 - (1.0 - clamp(t / tl["hype_burn_t"], 0.0, 1.0)) ** 2.3), lerp(1.0, 0.0, t / tl["hype_burn_t"]), "sprint"
    elif t < tl["hype_burn_t"] + 2.2:
        hype_m, hype_o2, hype_st = lerp(32.0, 16.0, smootherstep((t - tl["hype_burn_t"]) / 2.2)), 0.0, "floatie"
    else:
        hype_m, hype_o2, hype_st = 16.0, 0.0, "floatie"
    hype_pitch = lerp(0.56 + math.sin(t * 6.2) * 0.07, 0.0, smootherstep((t - (tl["hype_burn_t"] - 0.35)) / 0.35))

    # 2. OVERTHINKING
    if t < tl["over_stop_t"]:
        over_m, over_o2, over_st = lerp(4.0, 36.0, smoothstep(t / tl["over_stop_t"])), lerp(1.0, 0.72, t / tl["over_stop_t"]), "swim"
    else:
        over_m, over_o2, over_st = 36.0, 0.72, "overthink"
    over_pitch = lerp(0.18 + math.sin(t * 2.2) * 0.03, 0.0, smootherstep((t - (tl["over_stop_t"] - 0.35)) / 0.35))
    zap_t = tl["over_zap_t"]
    over_zap = clamp(1.0 - (t - zap_t) / 0.55, 0.0, 1.0) if zap_t <= t <= zap_t + 0.55 else 0.0

    # 3. GRIND
    if t < tl["grind_grab_t"]:
        grind_m, grind_o2, grind_st = lerp(4.0, 94.0, smoothstep(t / tl["grind_grab_t"])), lerp(1.0, 0.05, t / tl["grind_grab_t"]), "sprint"
        grind_x = lerp(lanes[3], grab_x, conv_u)
    elif t < tw:
        grind_m, grind_o2, grind_st, grind_x = 94.0, lerp(0.05, 0.0, (t - tl["grind_grab_t"]) / 1.5), "steady", grab_x
    elif t < rocket_t:
        grind_m, grind_o2, grind_st, grind_x = 94.0, 0.0, "gasp", grab_x
    elif t < rocket_end_t:
        grind_m, grind_o2, grind_st = lerp(94.0, 52.0, smootherstep((t - rocket_t) / rk)), 0.0, "rocket_up"
        grind_x = lerp(grab_x, lanes[3], smoothstep((t - rocket_t) / (0.8 * rk)))
    else:
        grind_m, grind_o2, grind_st, grind_x = 52.0, 0.0, "dizzy", lanes[3]

    if t < tl["grind_grab_t"]:
        grind_pitch = lerp(0.62 + math.sin(t * 5.5) * 0.05, 0.0, smootherstep((t - (tl["grind_grab_t"] - 0.40)) / 0.40))
    elif t < rocket_t:
        grind_pitch = 0.0
    elif t < rocket_end_t:
        u_r = smootherstep((t - rocket_t) / 0.35)
        u_d = smootherstep((t - (rocket_end_t - 0.40)) / 0.40)
        grind_pitch = lerp(0.0, -0.20, u_r) * (1.0 - u_d) + (0.22 * u_d)
    else:
        grind_pitch = 0.22 + math.sin(t * 2.2) * 0.06

    # 4. CONSISTENCY
    if t < tl["cons_catch_t"]:
        cons_m, cons_o2, cons_st = lerp(4.0, 94.5, t / tl["cons_catch_t"]), lerp(1.0, 0.42, t / tl["cons_catch_t"]), "steady"
        cons_x = lerp(lanes[2], cons_mid_x, conv_u) if t < tw + 0.6 else lerp(cons_mid_x, cons_catch_x, smootherstep((t - (tw + 0.6)) / 1.3))
    else:
        cons_m, cons_o2, cons_st, cons_x = 94.5, 0.42, "catch", cons_catch_x
    cons_pitch = lerp(0.36 + math.sin(t * 3.0) * 0.04, 0.0, smootherstep((t - (tl["cons_catch_t"] - 0.40)) / 0.40))

    # 5. PEARL
    ped_y = depth_to_y(98.5) - 60.0
    if t < tl["grind_grab_t"]:
        px, py, prays, ghold, chold = pearl_x, ped_y, 0.18, False, False
    elif t < rocket_t:
        px, py, prays, ghold, chold = grind_x + hand_dx, depth_to_y(grind_m) - 28.0, lerp(0.2, 1.0, smoothstep((t - tl["grind_grab_t"]) / 0.5)), True, False
    elif t < tl["cons_catch_t"]:
        u_p = smoothstep((t - rocket_t) / 1.4)
        px = lerp(grab_x + hand_dx, cons_catch_x + hand_dx, u_p)
        py = lerp(depth_to_y(94.0) - 28.0, depth_to_y(94.5) - 28.0, u_p) + math.sin(t * 5.0) * 5.0
        prays, ghold, chold = 0.45, False, False
    else:
        px, py, prays, ghold, chold = cons_x + hand_dx, depth_to_y(cons_m) - 28.0, lerp(0.45, 1.15, smoothstep((t - tl["cons_catch_t"]) / 0.7)), False, True

    # 6. NOAH (starts exactly at noah_x0: zero teleport)
    if t < tl["noah_shiver_t"]:
        nx, nph = lay["noah_x0"], "dip"
    elif t < tl["noah_walk_t"]:
        nx, nph = lay["noah_x0"], "shiver"
    else:
        nx, nph = lerp(lay["noah_x0"], lay["noah_x1"], smootherstep((t - tl["noah_walk_t"]) / 1.7)), "walk"

    return {
        "hype": (lanes[0], hype_m, hype_o2, hype_st, hype_pitch),
        "over": (lanes[1], over_m, over_o2, over_st, over_zap, over_pitch),
        "cons": (cons_x, cons_m, cons_o2, cons_st, chold, cons_pitch),
        "grind": (grind_x, grind_m, grind_o2, grind_st, ghold, grind_pitch),
        "pearl": (px, py, prays),
        "noah": (nx, nph),
    }


def _anchors(k: dict) -> dict:
    """World anchors {id: (x, y)} used by camera targets, stroke phase and contact events."""
    out = {key: (k[key][0], depth_to_y(k[key][1])) for key in HERO_IDS}
    out["pearl"] = (k["pearl"][0], k["pearl"][1])
    out["noah"] = (k["noah"][0], SURFACE_Y - 34.0)
    return out


def _contact_events(cfg: dict, lanes, track) -> list:
    """Deterministic contact events: periodic flipper kicks of moving divers + one (or more) event per action beat."""
    tl, lay = cfg["timeline"], cfg["layout"]
    ev = []

    def hero_h(t):
        return cs.HERO_REF_H * track.at(t)["char_scale"]

    for key in HERO_IDS:
        period = math.tau / KICK_FREQ[key]
        for i in range(int(cfg["duration"] / period) + 1):
            tk = i * period + 0.13 * (HERO_IDS.index(key) + 1)
            if tk >= cfg["duration"]:
                break
            k = _world_kinematics(tk, lanes, tl, lay)
            if k[key][3] in MOVING_STATES and k[key][1] > 2.0:
                hh = hero_h(tk)
                ev.append({"t": tk, "kind": "kick", "x": k[key][0] - 0.04 * hh, "y": depth_to_y(k[key][1]) + cs.HERO_DOWN * hh,
                           "scale": hh / cs.HERO_REF_H, "strength": 0.8})
    for tkey, kind, target, dxh, dyh in ACTION_EVENTS:
        times = [tl[tkey]] + ([tl[tkey] + o for o in ROCKET_PUFF_OFFSETS] if kind == "rocket" else [])
        for te in times:
            anc = _anchors(_world_kinematics(te, lanes, tl, lay))[target]
            hh = hero_h(te) if target in HERO_IDS else cs.HERO_REF_H
            ev.append({"t": te, "kind": kind, "x": anc[0] + dxh * hh, "y": anc[1] + dyh * hh,
                       "scale": max(1.0, hh / cs.HERO_REF_H), "strength": 1.2})
    ev.sort(key=lambda e: e["t"])
    return ev


def _stage(cfg: dict, lanes) -> dict:
    """Baked camera/stroke track + contact events (cached on cfg per lane set)."""
    cache = cfg.setdefault("_stage", {})
    key = tuple(lanes)
    if key not in cache:
        tl, lay = cfg["timeline"], cfg["layout"]
        beats = cs.beats_from_rules(tl, CAMERA_RULES, cfg.get("camera_beats"))
        track = cs.bake_track(beats, lambda tt: _anchors(_world_kinematics(tt, lanes, tl, lay)), HERO_IDS,
                              cfg["duration"] + 1.0, stroke_ids=HERO_IDS, stroke_len_px=STROKE_LEN_PX)
        cache[key] = {"track": track, "beats": beats, "events": _contact_events(cfg, lanes, track)}
    return cache[key]


def _compute_kinematics(t: float, lanes, tl: dict | None = None, cfg: dict | None = None) -> dict:
    """World kinematics + staged camera (C1) + hero char_scale + distance-driven stroke phase."""
    if cfg is None:
        cfg = _cfg_for_timeline(json.dumps(tl or {}, sort_keys=True))
    k = _world_kinematics(t, lanes, cfg["timeline"], cfg["layout"])
    stage = _stage(cfg, lanes)
    pose = stage["track"].at(t)
    k["cam"] = (pose["cam_x"], pose["cam_y"], pose["cam_z"])
    k["stage"] = {"char_scale": pose["char_scale"], "shot": pose["shot"], "ratio": pose["ratio"],
                  "phase": {key: stage["track"].phase(key, t) for key in HERO_IDS},
                  "heading": _hero_headings(t, lanes, cfg)}
    return k


def _hero_headings(t: float, lanes, cfg: dict, dt: float = 0.04, full_speed_px_s: float = 60.0) -> dict:
    """Travel direction (screen radians, +pi/2 = straight down) per hero, faded out as speed -> 0 so hovering
    divers stay upright; derived from the C1 world kinematics, so it is continuous too."""
    a = _world_kinematics(max(0.0, t - dt), lanes, cfg["timeline"], cfg["layout"])
    b = _world_kinematics(t + dt, lanes, cfg["timeline"], cfg["layout"])
    out = {}
    for key in HERO_IDS:
        vx = (b[key][0] - a[key][0]) / (2.0 * dt)
        vy = (depth_to_y(b[key][1]) - depth_to_y(a[key][1])) / (2.0 * dt)
        w = smootherstep(math.hypot(vx, vy) / full_speed_px_s)
        # Rig faces +x, so leftward travel is mirrored onto the right half-plane instead of flipping upside down.
        out[key] = math.atan2(vy, abs(vx)) * w
    return out


def _sample_times(tl: dict) -> list:
    return [0.5, tl["hype_burn_t"] + 1.3, tl["over_zap_t"] + 0.2, tl["noah_shiver_t"] + 0.2, tl["grind_grab_t"] + 0.5, tl["zoom_out_t"] + 2.7]


def audit_kinematics(story_path: str) -> dict:
    """Audits every frame for 1-frame camera/character/pitch jumps, camera C1 smoothness, scale pops & monotony."""
    import visual_qa_linter as vql
    with open(story_path, "r", encoding="utf-8") as f:
        cfg = _parse_story_cfg(json.load(f))
    lanes = cfg["lanes"]
    total_frames = int(round(cfg["duration"] * cfg["fps"]))
    samples, scales = [], []
    for f in range(total_frames):
        t = f / float(cfg["fps"])
        k = _compute_kinematics(t, lanes, cfg["timeline"], cfg)
        cx, cy, cz = k["cam"]
        scales.append(k["stage"]["char_scale"])
        samples.append({
            "t": t, "cam_x": cx, "cam_y": cy, "cam_z": cz,
            "chars": {
                "hype": (k["hype"][0], depth_to_y(k["hype"][1]), k["hype"][4]),
                "over": (k["over"][0], depth_to_y(k["over"][1]), k["over"][5]),
                "cons": (k["cons"][0], depth_to_y(k["cons"][1]), k["cons"][5]),
                "grind": (k["grind"][0], depth_to_y(k["grind"][1]), k["grind"][5]),
                "noah": (k["noah"][0], SURFACE_Y - 34.0, 0.0),
            },
        })
    mono = vql.audit_camera_monotony(samples, fps=cfg['fps'], max_static_sec=5.0)
    res = wop.audit_motion_continuity(samples, max_cam_px=48.0, max_cam_zoom=0.035, max_char_px=18.0, max_pitch_rad=0.12)
    smooth = wop.audit_camera_smoothness(samples)
    scale_step = float(np.max(np.abs(np.diff(scales)))) if len(scales) > 1 else 0.0
    res.update({"monotony": mono, "camera_smoothness": smooth, "max_char_scale_step": round(scale_step, 4),
                "beats": len(_stage(cfg, lanes)["beats"])})
    res['ok'] = bool(res['ok'] and mono['passed'] and smooth['ok'] and scale_step <= 0.02)
    return res


def audit_timeline_shift(story_path: str, shift_s: float = 1.0, step: float = 0.002) -> dict:
    """Shifting every timeline key by +shift_s must shift every discrete character state change by exactly shift_s."""
    with open(story_path, "r", encoding="utf-8") as f:
        cfg = _parse_story_cfg(json.load(f))
    lanes, lay, base = cfg["lanes"], cfg["layout"], cfg["base_timeline"]
    tl_a = _derive_timeline(base)
    tl_b = _derive_timeline({k: v + shift_s for k, v in base.items()})
    derived_ok = all(abs(tl_b[k] - (tl_a[k] + shift_s)) < 1e-5 for k in tl_a)

    def transitions(tl, t_end):
        chans = {key: [] for key in (*HERO_IDS, "noah")}
        last = {}
        for i in range(int(t_end / step) + 1):
            t = i * step
            k = _world_kinematics(t, lanes, tl, lay)
            sig = {"hype": k["hype"][3], "over": (k["over"][3], k["over"][4] > 0.0), "cons": (k["cons"][3], k["cons"][4]),
                   "grind": (k["grind"][3], k["grind"][4]), "noah": k["noah"][1]}
            for key, v in sig.items():
                if key in last and last[key] != v:
                    chans[key].append((t, v))
                last[key] = v
        return chans

    ca, cb = transitions(tl_a, cfg["duration"]), transitions(tl_b, cfg["duration"] + shift_s)
    max_err, issues = 0.0, []
    for key in ca:
        sa = [(t, v) for t, v in ca[key] if t >= 1.0]
        sb = [(t, v) for t, v in cb[key] if t >= 1.0 + shift_s]
        if [v for _, v in sa] != [v for _, v in sb]:
            issues.append(f"{key}: state sequence differs")
            continue
        for (ta, _), (tb, _) in zip(sa, sb):
            max_err = max(max_err, abs(tb - ta - shift_s))
    if max_err > 2.0 * step:
        issues.append(f"max shift error {max_err:.4f}s")
    return {"ok": bool(not issues and derived_ok), "shift_s": shift_s, "max_error_s": round(max_err, 5),
            "derived_keys_shift_ok": derived_ok, "transitions": {key: len(v) for key, v in ca.items()}, "issues": issues}


def _hero_args(k: dict, key: str, neutral: bool = False) -> dict:
    """draw_pyxis_diver keyword args for one hero from kinematics (neutral: no zap glow / pearl cradle)."""
    v = k[key]
    if key == "hype":
        return dict(state=v[3], dive_pitch_override=v[4])
    if key == "over":
        return dict(state=v[3], zap_flash=0.0 if neutral else v[4], dive_pitch_override=v[5])
    return dict(state=v[3], holding_pearl=False if neutral else v[4], dive_pitch_override=v[5])


def _draw_hero(ctx, key, k, cfg, t, beat, lbl_sc, neutral=False):
    st = k["stage"]
    dv = cfg["divers"][key]
    draw_pyxis_diver(ctx, k[key][0], depth_to_y(k[key][1]), key, dv["rgb"], dv["name"], k[key][1], k[key][2], t, beat,
                     kick_freq=KICK_FREQ[key], label_scale=lbl_sc, stroke_phase=st["phase"][key],
                     char_scale=st["char_scale"], heading_rad=st.get("heading", {}).get(key), **_hero_args(k, key, neutral))


def _diver_lights(k: dict, cfg: dict) -> list:
    """One torch per diver aimed at the nearest canyon wall (fades in with depth) — lights the wall texture it hits."""
    hh = cs.HERO_REF_H * k["stage"]["char_scale"]
    lights = []
    for key in HERO_IDS:
        x, m = k[key][0], k[key][1]
        gain = smootherstep((m - 6.0) / 18.0)
        if gain < 0.05:
            continue
        side = "L" if x - WALL_INNER_X["L"] < WALL_INNER_X["R"] - x else "R"
        sgn = -1.0 if side == "L" else 1.0
        acc = cfg["divers"][key]["rgb"]
        col = tuple(0.65 * LIGHT_COLOR[i] + 0.35 * acc[i] for i in range(3))
        lights.append({
            "origin": (x + sgn * 0.12 * hh, depth_to_y(m) - 0.30 * hh),
            "direction": math.atan2(0.42, sgn), "spread": 0.62, "color": col, "intensity": 0.95 * gain, "side": side,
            "reach": clamp(abs(WALL_INNER_X[side] - x) + 150.0, 240.0, 520.0),
        })
    return lights


def _eval_and_draw_frame(ctx, surf, frame_buf, t, cfg, lanes):
    bpm = cfg["bpm"]
    watermark = cfg["watermark"]
    divers = cfg["divers"]
    by = cfg["bystander"]
    sfx = cfg["sfx_labels"]
    cta = cfg["cta"]
    tl = cfg["timeline"]
    lay = cfg["layout"]
    beat = t * bpm / 60.0

    k = _compute_kinematics(t, lanes, tl, cfg)
    hx, hype_m = k["hype"][0], k["hype"][1]
    ox, over_m = k["over"][0], k["over"][1]
    cons_x, cons_m = k["cons"][0], k["cons"][1]
    grind_x, grind_m = k["grind"][0], k["grind"][1]
    px, py, prays = k["pearl"]
    nx, nph = k["noah"]
    cam_x, cam_y, cam_z = k["cam"]
    cscale = k["stage"]["char_scale"]
    kk = cscale / BASE_CHAR_SCALE

    lbl_sc = clamp(1.0 / cam_z, 1.0, 2.6)

    def world_to_screen(wx, wy):
        return (wx - cam_x) * cam_z + W * 0.5, (wy - cam_y) * cam_z + H * 0.5

    ctx.set_source_rgb(0.02, 0.04, 0.10)
    ctx.rectangle(0, 0, W, H)
    ctx.fill()

    ctx.save()
    ctx.translate(W * 0.5, H * 0.5)
    ctx.scale(cam_z, cam_z)
    ctx.translate(-cam_x, -cam_y)

    diver_depths = [(k[key][0], k[key][1], divers[key]["rgb"]) for key in HERO_IDS]
    draw_ocean_world(ctx, t, cam_x, cam_y, cam_z, diver_depths=diver_depths,
                     noah_dip=(tl["noah_plop_t"] - 0.35 <= t <= tl["noah_walk_t"]),
                     lights=_diver_lights(k, cfg), events=_stage(cfg, lanes)["events"])
    draw_noah_pyxis(ctx, nx, SURFACE_Y - 34.0, t, beat, phase=nph, name=by["name"], color_rgb=by["rgb"])
    draw_abyssal_pearl(ctx, px, py, t, intensity=1.0, rays=prays, scale=clamp(kk * 0.75, 1.0, 1.8))
    for key in HERO_IDS:
        _draw_hero(ctx, key, k, cfg, t, beat, lbl_sc)

    draw_editorial_sfx(ctx, W * 0.5, SURFACE_Y - 54, sfx["splash"], (0.76, 0.98, 1.0), t - 0.15, dur=0.75, tilt=-0.05)
    draw_editorial_sfx(ctx, hx + 48 * kk, depth_to_y(31.0) - 24, sfx["beep"], (1.0, 0.42, 0.42), t - (tl["hype_burn_t"] - 0.05), dur=0.75, tilt=0.07)
    draw_editorial_sfx(ctx, ox + 90 * kk, depth_to_y(35.0) - 2, sfx["zap"], (0.38, 0.98, 1.0), t - tl["over_zap_t"], dur=0.75, tilt=-0.08)
    draw_editorial_sfx(ctx, lay["noah_x0"] - 62.0, SURFACE_Y + 28, sfx["plop"], by["rgb"], t - tl["noah_plop_t"], dur=0.65, tilt=0.06)
    draw_editorial_sfx(ctx, px + 68 * kk, py - 34 * kk, sfx["ting"], (1.0, 0.90, 0.36), t - tl["grind_grab_t"], dur=0.95, tilt=-0.06)
    draw_editorial_sfx(ctx, grind_x + 68 * kk, depth_to_y(92.0) - 62 * kk, sfx["gasp"], (1.0, 0.40, 0.44), t - (tl["twist_gasp_t"] + 0.05), dur=0.75, tilt=0.08)
    draw_editorial_sfx(ctx, grind_x + 68 * kk, depth_to_y(grind_m) + 6, sfx["whoosh"], (0.88, 0.97, 1.0), t - (tl["twist_gasp_t"] + 0.65), dur=0.85, tilt=-0.08)
    draw_editorial_sfx(ctx, cons_x + 92 * kk, depth_to_y(cons_m) - 16 * kk, sfx["chime"], (0.52, 0.86, 1.0), t - (tl["cons_catch_t"] + 0.05), dur=0.95, tilt=0.05)

    ctx.restore()

    draw_ocean_foreground(ctx, t, cam_x, cam_z)

    def bubble(key, sx_src, sy_src, t0, t_end, text, rgb, max_w, rev_dt):
        sx, sy = world_to_screen(sx_src, sy_src)
        sy = max(sy, H * cs.SAFE_TOP_FRAC + 70.0)
        pop = clamp((t - t0) / 0.22, 0.0, 1.0) * (1.0 - smoothstep((t - (t_end - 0.4)) / 0.4))
        rev = clamp((t - t0 - 0.05) / rev_dt, 0.0, 1.0)
        rig.draw_wordpop_bubble(ctx, W, sx, sy, text, rgb, pop, rev, speaker_screen_x=sx, tail_side="bottom", max_bubble_w=max_w, t=t)

    th = tl["hype_bubble_t"]
    if th <= t <= th + 3.1 and divers["hype"]["bubble"]:
        bubble("hype", hx, depth_to_y(hype_m) - 154 * kk, th, th + 3.1, divers["hype"]["bubble"], divers["hype"]["rgb"], 240.0, 0.55)
    to = tl["over_bubble_t"]
    if to <= t <= to + 3.6 and divers["over"]["bubble"]:
        bubble("over", ox, depth_to_y(over_m) - 154 * kk, to, to + 3.6, divers["over"]["bubble"], divers["over"]["rgb"], 250.0, 0.65)
    tn = tl["noah_bubble_t"]
    if tn <= t <= tn + 2.4 and by["bubble"]:
        bubble("noah", nx, SURFACE_Y - 216.0, tn, tn + 2.4, by["bubble"], by["rgb"], 280.0, 0.60)

    draw_depth_ruler_hud(ctx, cam_y, cam_z, t, cta_active=(tl["cta_start_t"] <= t <= tl["cta_end_t"]),
                         hide_window=(tl["cutaway_start_t"] + 0.2, tl["cutaway_end_t"] - 0.3))

    if tl["twist_gasp_t"] <= t <= tl["twist_gasp_t"] + 0.5:
        ctx.set_source_rgba(0.01, 0.02, 0.06, 0.28)
        ctx.rectangle(0, 0, W, H)
        ctx.fill()

    if tl["cta_start_t"] <= t <= tl["cta_end_t"]:
        cta_a = smootherstep((t - tl["cta_start_t"]) / 0.55) * (1.0 - smootherstep((t - (tl["cta_end_t"] - 1.0)) / 0.75))
        draw_4opt_glass_cta(
            ctx, W,
            headline=cta["headline"],
            options=[
                ("A", divers["hype"]["name"].title(), divers["hype"]["rgb"]),
                ("B", divers["over"]["name"].title(), divers["over"]["rgb"]),
                ("C", divers["cons"]["name"].title(), divers["cons"]["rgb"]),
                ("D", divers["grind"]["name"].title(), divers["grind"]["rgb"]),
            ],
            eyebrow=cta["eyebrow"],
            brand=watermark,
            alpha=cta_a,
            y_top=CTA_Y_TOP,
        )

    rig.draw_dynamic_vignette(ctx, W, H, strength=0.25, tint_rgb=(0.02, 0.04, 0.12))
    rig.draw_centered_watermark(ctx, W, H, handle=watermark, alpha=0.62)
    surf.flush()
    cl.post_grade(surf)


def render_ocean_dive_preflight(story_path, out_png, sample_times=None):
    """Fast 6-panel preflight contact sheet with 100% parity to full MP4 render."""
    import cv2
    with open(story_path, "r", encoding="utf-8") as f:
        cfg = _parse_story_cfg(json.load(f))
    lanes = cfg["lanes"]
    sample_times = sample_times or _sample_times(cfg["timeline"])

    frame_buf = np.zeros((H, W, 4), dtype=np.uint8)
    surf = cairo.ImageSurface.create_for_data(frame_buf, cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)

    tiles = []
    for t in sample_times:
        _eval_and_draw_frame(ctx, surf, frame_buf, t, cfg, lanes)
        bgr = frame_buf[:, :, :3].copy()
        sm = cv2.resize(bgr, (360, 640))
        cv2.putText(sm, f"t={t:.1f}s", (14, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (0, 0, 0), 4)
        cv2.putText(sm, f"t={t:.1f}s", (14, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (255, 255, 255), 2)
        tiles.append(sm)

    sheet = np.vstack([np.hstack(tiles[:3]), np.hstack(tiles[3:])])
    cv2.imwrite(out_png, sheet)
    print("PREFLIGHT READY ->", out_png)
    return out_png


def render_ocean_dive(story_path, audio_wav, out_mp4):
    with open(story_path, "r", encoding="utf-8") as f:
        cfg = _parse_story_cfg(json.load(f))
    fps = cfg["fps"]
    dur_sec = cfg["duration"]
    total_frames = int(round(dur_sec * fps))
    lanes = cfg["lanes"]

    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
        "-i", audio_wav,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest",
        out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    frame_buf = np.zeros((H, W, 4), dtype=np.uint8)
    surf = cairo.ImageSurface.create_for_data(frame_buf, cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    first_frame_rgb = None

    for f in range(total_frames):
        t = f / float(fps)
        _eval_and_draw_frame(ctx, surf, frame_buf, t, cfg, lanes)

        if f == 0:
            first_frame_rgb = frame_buf.copy()

        loop_dur = 1.6
        if t >= dur_sec - loop_dur and first_frame_rgb is not None:
            u = smootherstep((t - (dur_sec - loop_dur)) / loop_dur)
            mist = math.sin(u * math.pi) ** 1.4
            base = frame_buf if u < 0.5 else first_frame_rgb
            mist_col = np.array([150.0, 128.0, 38.0, 255.0], dtype=np.float32)
            blended = (base.astype(np.float32) * (1.0 - 0.88 * mist) + mist_col * (0.88 * mist)).astype(np.uint8)
            frame_buf[:] = blended

        if f == total_frames - 1 and first_frame_rgb is not None:
            frame_buf[:] = first_frame_rgb

        proc.stdin.write(frame_buf.tobytes())

    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed with code {proc.returncode}")
    print(f"PYXISMETAFORA OCEAN DIVE ARENA COMPLETE ({total_frames} frames @ {fps}fps) -> {out_mp4}")
    return out_mp4


@contextlib.contextmanager
def _labels_suppressed():
    """Body-only silhouettes for measurement: temporarily mute the actors' pill labels."""
    saved = actors.draw_editorial_pill_label
    actors.draw_editorial_pill_label = lambda *a, **kw: None
    try:
        yield
    finally:
        actors.draw_editorial_pill_label = saved


def measure_hero_boxes(k: dict, cfg: dict, t: float) -> dict:
    """Real on-screen alpha bbox (x0, y0, x1, y1) of each diver drawn alone into an in-memory surface (no disk I/O)."""
    cam_x, cam_y, cam_z = k["cam"]
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    beat = t * cfg["bpm"] / 60.0
    out = {}
    with _labels_suppressed():
        for key in HERO_IDS:
            ctx.save()
            ctx.set_operator(cairo.OPERATOR_CLEAR)
            ctx.paint()
            ctx.restore()
            ctx.save()
            ctx.translate(W * 0.5, H * 0.5)
            ctx.scale(cam_z, cam_z)
            ctx.translate(-cam_x, -cam_y)
            _draw_hero(ctx, key, k, cfg, t, beat, 1.0, neutral=True)
            ctx.restore()
            surf.flush()
            alpha = np.frombuffer(surf.get_data(), dtype=np.uint8).reshape(H, W, 4)[:, :, 3]
            ys, xs = np.where(alpha > 96)
            out[key] = None if len(xs) == 0 else (float(xs.min()), float(ys.min()), float(xs.max() + 1), float(ys.max() + 1))
    return out


def audit_frame_bboxes(story_path: str, sample_times=None) -> dict:
    """Per-shot hero-size telemetry from real draws (wide >= 12 %, medium >= 15 %, close >= 22 % of screen height),
    safe-area framing of the focus hero + label, and CTA/label collisions."""
    import visual_qa_linter as vql
    with open(story_path, "r", encoding="utf-8") as f:
        cfg = _parse_story_cfg(json.load(f))
    lanes, tl = cfg["lanes"], cfg["timeline"]
    stage = _stage(cfg, lanes)
    if sample_times is None:
        samples = cs.sample_times_for_beats(stage["beats"])
    else:
        samples = [(t, stage["track"].at(t)["shot"], "all") for t in sample_times]
    all_ok, collisions_total, worst = True, 0, 1.0
    per_shot, rows = {}, []
    for t, shot, target in samples:
        k = _compute_kinematics(t, lanes, tl, cfg)
        boxes = measure_hero_boxes(k, cfg, t)
        focus = HERO_IDS if target == "all" else [i for i in ([target] if isinstance(target, str) else target) if i in HERO_IDS]
        hero_items, label_boxes, safe_ok = [], [], True
        for key, bb in boxes.items():
            if bb is None or bb[0] <= 1.0 or bb[2] >= W - 1.0 or bb[1] <= 1.0 or bb[3] >= H - 1.0:
                continue
            ext = max(bb[3] - bb[1], bb[2] - bb[0])
            hero_items.append({"id": key, "box": (bb[0], bb[3] - ext, bb[2], bb[3])})
            cx = (bb[0] + bb[2]) * 0.5
            label_boxes.append({"id": f"lbl_{key}", "box": (cx - 70.0, bb[1] - 42.0, cx + 70.0, bb[1] - 4.0)})
            if key in focus and not cs.validate_framing_box(bb)["ok"]:
                safe_ok = False
        min_ratio = cs.shot_min_ratio(shot)
        hr = vql.audit_hero_height_by_shot(hero_items, shot, screen_h=H) if hero_items else {"passed": True, "min_ratio_seen": 1.0}
        if tl["cta_start_t"] <= t <= tl["cta_end_t"]:
            col = vql.audit_bbox_collisions([{"id": "cta_card", "box": (58.0, CTA_Y_TOP, W - 58.0, CTA_Y_TOP + CTA_HEIGHT)}] + label_boxes)
            collisions_total += len(col["collisions"])
            if not col["passed"]:
                all_ok = False
        all_ok = all_ok and hr["passed"] and safe_ok
        worst = min(worst, hr["min_ratio_seen"])
        ps = per_shot.setdefault(shot, {"min_required": min_ratio, "min_seen": 1.0, "samples": 0})
        ps["min_seen"] = round(min(ps["min_seen"], hr["min_ratio_seen"]), 4)
        ps["samples"] += 1
        rows.append({"t": round(t, 2), "shot": shot, "heroes_visible": len(hero_items), "min_ratio": hr["min_ratio_seen"], "safe_area_ok": safe_ok})
    return {
        "passed": bool(all_ok),
        "min_hero_height_ratio": round(worst, 4),
        "per_shot": per_shot,
        "cta_label_collisions": collisions_total,
        "safe_area_ok": all(r["safe_area_ok"] for r in rows),
        "samples": rows,
    }


def audit_interaction_events(story_path: str) -> dict:
    """Every action beat in the timeline must spawn >= 1 contact event with live particles."""
    with open(story_path, "r", encoding="utf-8") as f:
        cfg = _parse_story_cfg(json.load(f))
    stage = _stage(cfg, cfg["lanes"])
    beats = {kind: cfg["timeline"][tkey] for tkey, kind, *_ in ACTION_EVENTS}
    res = acl.events_cover_beats(stage["events"], beats)
    res["total_events"] = len(stage["events"])
    return res


def audit_frames(story_path: str) -> dict:
    """Plugin contract: hero size per shot + safe-area, CTA collisions, interaction coverage, 4-layer craft detector."""
    with open(story_path, "r", encoding="utf-8") as f:
        cfg = _parse_story_cfg(json.load(f))
    lanes = cfg["lanes"]
    bb = audit_frame_bboxes(story_path)
    ie = audit_interaction_events(story_path)
    sa = wop.validate_safe_area_box(CTA_Y_TOP, CTA_HEIGHT, screen_h=H)
    frame_buf = np.zeros((H, W, 4), dtype=np.uint8)
    surf = cairo.ImageSurface.create_for_data(frame_buf, cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    tl = cfg["timeline"]
    craft = None
    for t in (tl["grind_grab_t"] + 0.5, tl["over_stop_t"] + 1.8):
        _eval_and_draw_frame(ctx, surf, frame_buf, t, cfg, lanes)
        res = acl.audit_craft_layers(frame_buf[:, :, [2, 1, 0]], ARENA_NAME)
        if craft is None or max(res["texture_hf_std"]) > max(craft["texture_hf_std"]):
            craft = res
    return {
        "passed": bool(bb["passed"] and ie["passed"] and sa["ok"] and craft["passed"]),
        "bboxes": bb, "interaction": ie, "safe_area": sa, "craft_layers": craft,
        "min_hero_ratio": bb["min_hero_height_ratio"], "bbox_collisions": bb["cta_label_collisions"],
        "safe_area_ok": bool(sa["ok"] and bb["safe_area_ok"]),
    }


def preflight(story_path, out_png):
    return render_ocean_dive_preflight(story_path, out_png)


def render(story_path, audio_wav, out_mp4):
    return render_ocean_dive(story_path, audio_wav, out_mp4)
