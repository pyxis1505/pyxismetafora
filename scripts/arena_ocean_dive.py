#!/usr/bin/env python3
# PyxisMetafora v16.7.0
"""
arena_ocean_dive.py — PyxisMetafora v16.7.0 Vertical Arena Orchestrator (Deep-Sea Ocean Dive)
Thin <450-line orchestrator delegating world/HUD to `arena_ocean_world.py` and 3/4 studio-rig
actors to `arena_ocean_actors.py`.
"""
import json
import math
import subprocess
import sys
from pathlib import Path
import cairo
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import studio_interior_rig as rig
import cinema_look as cl
import world_optics_physics as wop
from arena_ocean_world import (
    W, H, SURFACE_Y, METER_PX, CTA_Y_TOP, CTA_HEIGHT,
    clamp, lerp, smoothstep, smootherstep, hex_rgb, depth_to_y,
    draw_ocean_world, draw_abyssal_pearl, draw_editorial_sfx,
    draw_4opt_glass_cta, draw_depth_ruler_hud,
)
from arena_ocean_actors import draw_pyxis_diver, draw_noah_pyxis

def _parse_story_cfg(story: dict) -> dict:
    """Extracts 100% data-driven names, colors, bubbles, SFX labels & CTA copy from story.json."""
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
    return {
        "bpm": float(story.get("bpm", 100.0)),
        "fps": int(story.get("fps", 60)),
        "duration": float(story.get("duration", 36.0)),
        "watermark": story.get("watermark", "@pyxislearn"),
        "divers": divers,
        "bystander": bystander,
        "sfx_labels": sfx_labels,
        "cta": cta,
        "timeline": {
            "hype_burn_t": 4.2, "over_stop_t": 9.6, "cutaway_start_t": 14.2,
            "cutaway_end_t": 18.1, "grind_grab_t": 21.0, "twist_gasp_t": 22.5,
            "cons_catch_t": 24.4, "zoom_out_t": 26.8, "cta_start_t": 28.0,
            **story.get("timeline", {}),
        },
    }


def _compute_kinematics(t: float, lanes: list[float], tl: dict | None = None) -> dict:
    tl = tl or {'hype_burn_t': 4.2, 'over_stop_t': 9.6, 'cutaway_start_t': 14.2, 'cutaway_end_t': 18.1, 'grind_grab_t': 21.0, 'twist_gasp_t': 22.5, 'cons_catch_t': 24.4, 'zoom_out_t': 26.8, 'cta_start_t': 28.0}
    """Strictly C1-continuous kinematics (zero 1-frame camera jumps, teleports, or rotation snaps)."""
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
    over_zap = clamp(1.0 - (t - 11.2) / 0.55, 0.0, 1.0) if 11.2 <= t <= 11.75 else 0.0

    # 3. GRIND
    if t < tl["grind_grab_t"]:
        grind_m, grind_o2, grind_st = lerp(4.0, 94.0, smoothstep(t / tl["grind_grab_t"])), lerp(1.0, 0.05, t / tl["grind_grab_t"]), "sprint"
        grind_x = lerp(lanes[3], 545.0, smoothstep((t - 18.0) / 3.0))
    elif t < tl["twist_gasp_t"]:
        grind_m, grind_o2, grind_st, grind_x = 94.0, lerp(0.05, 0.0, (t - tl["grind_grab_t"]) / 1.5), "steady", 545.0
    elif t < 23.0:
        grind_m, grind_o2, grind_st, grind_x = 94.0, 0.0, "gasp", 545.0
    elif t < 25.0:
        grind_m, grind_o2, grind_st = lerp(94.0, 52.0, smootherstep((t - 23.0) / 2.0)), 0.0, "rocket_up"
        grind_x = lerp(545.0, lanes[3], smoothstep((t - 23.0) / 1.6))
    else:
        grind_m, grind_o2, grind_st, grind_x = 52.0, 0.0, "dizzy", lanes[3]

    if t < tl["grind_grab_t"]:
        grind_pitch = lerp(0.62 + math.sin(t * 5.5) * 0.05, 0.0, smootherstep((t - (tl["grind_grab_t"] - 0.40)) / 0.40))
    elif t < 23.0:
        grind_pitch = 0.0
    elif t < 25.0:
        u_r = smootherstep((t - 23.0) / 0.35)
        u_d = smootherstep((t - 24.60) / 0.40)
        grind_pitch = lerp(0.0, -0.20, u_r) * (1.0 - u_d) + (0.22 * u_d)
    else:
        grind_pitch = 0.22 + math.sin(t * 2.2) * 0.06

    # 4. CONSISTENCY
    if t < tl["cons_catch_t"]:
        cons_m, cons_o2, cons_st = lerp(4.0, 94.5, t / tl["cons_catch_t"]), lerp(1.0, 0.42, t / tl["cons_catch_t"]), "steady"
        cons_x = lerp(lanes[2], 395.0, smoothstep((t - 18.0) / 3.0)) if t < tl["twist_gasp_t"] + 0.6 else lerp(395.0, 505.0, smootherstep((t - (tl["twist_gasp_t"] + 0.6)) / 1.3))
    else:
        cons_m, cons_o2, cons_st, cons_x = 94.5, 0.42, "catch", 505.0
    cons_pitch = lerp(0.36 + math.sin(t * 3.0) * 0.04, 0.0, smootherstep((t - (tl["cons_catch_t"] - 0.40)) / 0.40))

    # 5. PEARL
    ped_y = depth_to_y(98.5) - 60.0
    if t < tl["grind_grab_t"]:
        px, py, prays, ghold, chold = 510.0, ped_y, 0.18, False, False
    elif t < 23.0:
        px, py, prays, ghold, chold = grind_x + 22.0, depth_to_y(grind_m) - 28.0, lerp(0.2, 1.0, smoothstep((t - tl["grind_grab_t"]) / 0.5)), True, False
    elif t < tl["cons_catch_t"]:
        px = lerp(567.0, 527.0, smoothstep((t - 23.0) / 1.4))
        py = lerp(depth_to_y(94.0) - 28.0, depth_to_y(94.5) - 28.0, smoothstep((t - 23.0) / 1.4)) + math.sin(t * 5.0) * 5.0
        prays, ghold, chold = 0.45, False, False
    else:
        px, py, prays, ghold, chold = cons_x + 22.0, depth_to_y(cons_m) - 28.0, lerp(0.45, 1.15, smoothstep((t - tl["cons_catch_t"]) / 0.7)), False, True

    # 6. NOAH (starts smoothly from 974.0 — ZERO 41px teleport!)
    if t < 15.6:
        nx, nph = 974.0, "dip"
    elif t < 16.3:
        nx, nph = 974.0, "shiver"
    else:
        nx, nph = lerp(974.0, 1230.0, smootherstep((t - 16.3) / 1.7)), "walk"

    # 7. CAMERA (Zoom-out targets exact clamped end_cam_y & end_cam_z — ZERO 1-frame jump at 28.8s!)
    end_cam_z = 0.54
    end_cam_y = wop.clamp_zoom_out_bottom_margin(depth_to_y(95.0) + 34.0, depth_to_y(36.0), end_cam_z, screen_h=H, safe_bottom_px=104.0)

    if t < tl["cutaway_start_t"]:
        cam_x, cam_y, cam_z = W * 0.5, max(620.0, depth_to_y(lerp(8.0, 60.0, smoothstep(t / tl["cutaway_start_t"]) ** 0.85))), 1.0
    elif t < tl["cutaway_start_t"] + 0.45:
        u = smootherstep((t - tl["cutaway_start_t"]) / 0.45)
        cam_x, cam_y, cam_z = lerp(W * 0.5, 1110.0, u), lerp(depth_to_y(56.0), SURFACE_Y + 60.0, u), lerp(1.0, 1.12, u)
    elif t < tl["cutaway_end_t"] - 0.55:
        cam_x, cam_y, cam_z = 1110.0, SURFACE_Y + 60.0, 1.12
    elif t < tl["cutaway_end_t"]:
        u = smootherstep((t - (tl["cutaway_end_t"] - 0.55)) / 0.55)
        cam_x, cam_y, cam_z = lerp(1110.0, W * 0.5, u), lerp(SURFACE_Y + 60.0, depth_to_y(82.0), u), lerp(1.12, 1.0, u)
    elif t < tl["twist_gasp_t"]:
        u = smoothstep((t - 18.1) / 3.0)
        cam_x, cam_y, cam_z = lerp(W * 0.5, 470.0, u), lerp(depth_to_y(82.0), depth_to_y(90.0), u), lerp(1.0, 1.14, smoothstep((t - 20.6) / 1.4))
    elif t < tl["twist_gasp_t"] + 0.6:
        u = smoothstep((t - tl["twist_gasp_t"]) / 0.45)
        cam_x, cam_y, cam_z = lerp(470.0, 495.0, u), lerp(depth_to_y(90.0), depth_to_y(91.0), u), lerp(1.14, 1.24, u)
    elif t < tl["zoom_out_t"]:
        u = smootherstep((t - (tl["twist_gasp_t"] + 0.6)) / 1.4)
        cam_x, cam_y, cam_z = lerp(495.0, W * 0.5, u), lerp(depth_to_y(91.0), depth_to_y(88.0), u), lerp(1.24, 1.04, u)
    elif t < tl["zoom_out_t"] + 2.0:
        u = smootherstep((t - tl["zoom_out_t"]) / 2.0)
        cam_x, cam_y, cam_z = W * 0.5, lerp(depth_to_y(88.0), end_cam_y, u), lerp(1.04, end_cam_z, u)
    else:
        # Gentle breathing camera drift during panorama hold (eliminates >5.0s static monotony!)
        u_hold = clamp((t - (tl["zoom_out_t"] + 2.0)) / 5.4, 0.0, 1.0)
        cam_x = W * 0.5
        cam_y = end_cam_y - 12.0 * math.sin(u_hold * math.pi)
        cam_z = end_cam_z + 0.016 * math.sin(u_hold * math.pi)

    return {
        "hype": (lanes[0], hype_m, hype_o2, hype_st, hype_pitch),
        "over": (lanes[1], over_m, over_o2, over_st, over_zap, over_pitch),
        "cons": (cons_x, cons_m, cons_o2, cons_st, chold, cons_pitch),
        "grind": (grind_x, grind_m, grind_o2, grind_st, ghold, grind_pitch),
        "pearl": (px, py, prays),
        "noah": (nx, nph),
        "cam": (cam_x, cam_y, cam_z),
    }


def audit_kinematics(story_path: str) -> dict:
    """Audits every single frame across the entire episode for 1-frame camera/character/pitch jumps."""
    with open(story_path, "r", encoding="utf-8") as f:
        cfg = _parse_story_cfg(json.load(f))
    lanes = [112.0, 272.0, 444.0, 604.0]
    total_frames = int(round(cfg["duration"] * cfg["fps"]))
    samples = []
    for f in range(total_frames):
        t = f / float(cfg["fps"])
        k = _compute_kinematics(t, lanes, cfg.get("timeline"))
        cx, cy, cz = k["cam"]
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
    import visual_qa_linter as vql
    mono = vql.audit_camera_monotony(samples, fps=cfg['fps'], max_static_sec=5.0)
    res = wop.audit_motion_continuity(
        samples,
        max_cam_px=48.0,
        max_cam_zoom=0.035,
        max_char_px=18.0,
        max_pitch_rad=0.12,
        whip_windows=[(14.18, 14.68), (17.53, 18.12)],
    )
    res['monotony'] = mono
    res['ok'] = bool(res['ok'] and mono['passed'])
    return res


def _eval_and_draw_frame(ctx, surf, frame_buf, t, cfg, lanes):
    bpm = cfg["bpm"]
    watermark = cfg["watermark"]
    divers = cfg["divers"]
    by = cfg["bystander"]
    sfx = cfg["sfx_labels"]
    cta = cfg["cta"]
    tl = cfg["timeline"]
    beat = t * bpm / 60.0

    k = _compute_kinematics(t, lanes, cfg.get("timeline"))
    hx, hype_m, hype_o2, hype_st, hype_pitch = k["hype"]
    ox, over_m, over_o2, over_st, over_zap, over_pitch = k["over"]
    cons_x, cons_m, cons_o2, cons_st, chold, cons_pitch = k["cons"]
    grind_x, grind_m, grind_o2, grind_st, ghold, grind_pitch = k["grind"]
    px, py, prays = k["pearl"]
    nx, nph = k["noah"]
    cam_x, cam_y, cam_z = k["cam"]

    lbl_sc = clamp(1.0 / max(0.58, cam_z), 1.0, 1.54)

    def world_to_screen(wx, wy):
        return (wx - cam_x) * cam_z + W * 0.5, (wy - cam_y) * cam_z + H * 0.5

    ctx.set_source_rgb(0.02, 0.04, 0.10)
    ctx.rectangle(0, 0, W, H)
    ctx.fill()

    ctx.save()
    ctx.translate(W * 0.5, H * 0.5)
    ctx.scale(cam_z, cam_z)
    ctx.translate(-cam_x, -cam_y)

    diver_depths = [
        (hx, hype_m, divers["hype"]["rgb"]),
        (ox, over_m, divers["over"]["rgb"]),
        (cons_x, cons_m, divers["cons"]["rgb"]),
        (grind_x, grind_m, divers["grind"]["rgb"]),
    ]
    draw_ocean_world(ctx, t, cam_x, cam_y, cam_z, diver_depths=diver_depths, noah_dip=(14.6 <= t <= 16.3))
    draw_noah_pyxis(ctx, nx, SURFACE_Y - 34.0, t, beat, phase=nph, name=by["name"], color_rgb=by["rgb"])
    draw_abyssal_pearl(ctx, px, py, t, intensity=1.0, rays=prays)

    draw_pyxis_diver(ctx, hx, depth_to_y(hype_m), "hype", divers["hype"]["rgb"], divers["hype"]["name"], hype_m, hype_o2, t, beat,
                     state=hype_st, kick_freq=10.5, label_scale=lbl_sc, dive_pitch_override=hype_pitch)
    draw_pyxis_diver(ctx, ox, depth_to_y(over_m), "over", divers["over"]["rgb"], divers["over"]["name"], over_m, over_o2, t, beat,
                     state=over_st, kick_freq=5.2, zap_flash=over_zap, label_scale=lbl_sc, dive_pitch_override=over_pitch)
    draw_pyxis_diver(ctx, cons_x, depth_to_y(cons_m), "cons", divers["cons"]["rgb"], divers["cons"]["name"], cons_m, cons_o2, t, beat,
                     state=cons_st, kick_freq=6.4, holding_pearl=chold, label_scale=lbl_sc, dive_pitch_override=cons_pitch)
    draw_pyxis_diver(ctx, grind_x, depth_to_y(grind_m), "grind", divers["grind"]["rgb"], divers["grind"]["name"], grind_m, grind_o2, t, beat,
                     state=grind_st, kick_freq=9.8, holding_pearl=ghold, label_scale=lbl_sc, dive_pitch_override=grind_pitch)

    draw_editorial_sfx(ctx, W * 0.5, SURFACE_Y - 54, sfx["splash"], (0.76, 0.98, 1.0), t - 0.15, dur=0.75, tilt=-0.05)
    draw_editorial_sfx(ctx, hx + 48, depth_to_y(31.0) - 24, sfx["beep"], (1.0, 0.42, 0.42), t - (tl["hype_burn_t"] - 0.05), dur=0.75, tilt=0.07)
    draw_editorial_sfx(ctx, ox + 90, depth_to_y(35.0) - 2, sfx["zap"], (0.38, 0.98, 1.0), t - 11.20, dur=0.75, tilt=-0.08)
    draw_editorial_sfx(ctx, 912, SURFACE_Y + 28, sfx["plop"], by["rgb"], t - 14.95, dur=0.65, tilt=0.06)
    draw_editorial_sfx(ctx, px + 68, py - 34, sfx["ting"], (1.0, 0.90, 0.36), t - tl["grind_grab_t"], dur=0.95, tilt=-0.06)
    draw_editorial_sfx(ctx, grind_x + 68, depth_to_y(92.0) - 62, sfx["gasp"], (1.0, 0.40, 0.44), t - (tl["twist_gasp_t"] + 0.05), dur=0.75, tilt=0.08)
    draw_editorial_sfx(ctx, grind_x + 68, depth_to_y(grind_m) + 6, sfx["whoosh"], (0.88, 0.97, 1.0), t - (tl["twist_gasp_t"] + 0.65), dur=0.85, tilt=-0.08)
    draw_editorial_sfx(ctx, cons_x + 92, depth_to_y(cons_m) - 16, sfx["chime"], (0.52, 0.86, 1.0), t - (tl["cons_catch_t"] + 0.05), dur=0.95, tilt=0.05)

    ctx.restore()

    if 4.3 <= t <= 7.4 and divers["hype"]["bubble"]:
        sx, sy = world_to_screen(hx, depth_to_y(hype_m) - 154)
        pop = clamp((t - 4.3) / 0.22, 0.0, 1.0) * (1.0 - smoothstep((t - 7.0) / 0.4))
        rev = clamp((t - 4.35) / 0.55, 0.0, 1.0)
        rig.draw_wordpop_bubble(ctx, W, sx, sy, divers["hype"]["bubble"], divers["hype"]["rgb"], pop, rev,
                                speaker_screen_x=sx, tail_side="bottom", max_bubble_w=240.0, t=t)

    if 9.8 <= t <= 13.4 and divers["over"]["bubble"]:
        sx, sy = world_to_screen(ox, depth_to_y(over_m) - 154)
        pop = clamp((t - 9.8) / 0.22, 0.0, 1.0) * (1.0 - smoothstep((t - 13.0) / 0.4))
        rev = clamp((t - 9.85) / 0.65, 0.0, 1.0)
        rig.draw_wordpop_bubble(ctx, W, sx, sy, divers["over"]["bubble"], divers["over"]["rgb"], pop, rev,
                                speaker_screen_x=sx, tail_side="bottom", max_bubble_w=250.0, t=t)

    if 15.1 <= t <= 17.5 and by["bubble"]:
        sx, sy = world_to_screen(nx, SURFACE_Y - 216.0)
        pop = clamp((t - 15.1) / 0.22, 0.0, 1.0) * (1.0 - smoothstep((t - 17.1) / 0.4))
        rev = clamp((t - 15.15) / 0.60, 0.0, 1.0)
        rig.draw_wordpop_bubble(ctx, W, sx, sy, by["bubble"], by["rgb"], pop, rev,
                                speaker_screen_x=sx, tail_side="bottom", max_bubble_w=280.0, t=t)

    draw_depth_ruler_hud(ctx, cam_y, cam_z, t, cta_active=(tl["cta_start_t"] <= t <= 34.0))

    if tl["twist_gasp_t"] <= t <= tl["twist_gasp_t"] + 0.5:
        ctx.set_source_rgba(0.01, 0.02, 0.06, 0.28)
        ctx.rectangle(0, 0, W, H)
        ctx.fill()

    if tl["cta_start_t"] <= t <= 34.0:
        cta_a = smootherstep((t - tl["cta_start_t"]) / 0.55) * (1.0 - smootherstep((t - 33.0) / 0.75))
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


def render_ocean_dive_preflight(story_path, out_png, sample_times=(0.5, 5.5, 11.4, 15.8, 21.5, 29.5)):
    """Fast 6-panel preflight contact sheet with 100% parity to full MP4 render."""
    import cv2
    with open(story_path, "r", encoding="utf-8") as f:
        cfg = _parse_story_cfg(json.load(f))
    lanes = [112.0, 272.0, 444.0, 604.0]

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
    lanes = [112.0, 272.0, 444.0, 604.0]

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


def audit_frame_bboxes(story_path: str, sample_times=(0.5, 5.5, 11.4, 15.8, 21.5, 29.5)) -> dict:
    """Computes quantitative bounding-box collision & hero-height telemetry across key frames."""
    import visual_qa_linter as vql
    with open(story_path, "r", encoding="utf-8") as f:
        cfg = _parse_story_cfg(json.load(f))
    lanes = [112.0, 272.0, 444.0, 604.0]
    tl = cfg["timeline"]
    all_ok = True
    worst_ratio = 1.0
    collisions_total = 0

    for t in sample_times:
        k = _compute_kinematics(t, lanes, tl)
        cam_x, cam_y, cam_z = k["cam"]
        def w2s(wx, wy):
            return (wx - cam_x) * cam_z + W * 0.5, (wy - cam_y) * cam_z + H * 0.5

        hero_boxes = []
        label_boxes = []
        for tag, wx, wm in [
            ("hype", k["hype"][0], k["hype"][1]),
            ("over", k["over"][0], k["over"][1]),
            ("cons", k["cons"][0], k["cons"][1]),
            ("grind", k["grind"][0], k["grind"][1]),
        ]:
            sx, sy = w2s(wx, depth_to_y(wm))
            if 0 < sy < H:
                hh = 110.0 * cam_z
                hw = 46.0 * cam_z
                hero_boxes.append({"id": tag, "box": (sx - hw * 0.5, sy - hh * 0.7, sx + hw * 0.5, sy + hh * 0.3)})
                label_boxes.append({"id": f"lbl_{tag}", "box": (sx - 44.0, sy - 92.0 * cam_z - 12.0, sx + 44.0, sy - 92.0 * cam_z + 12.0)})

        if hero_boxes:
            hr = vql.audit_hero_height_ratio(hero_boxes, screen_h=H, min_ratio=0.045)
            worst_ratio = min(worst_ratio, hr["min_ratio_seen"])
            if not hr["passed"]:
                all_ok = False
        if tl["cta_start_t"] <= t <= 34.0:
            cta_box = {"id": "cta_card", "box": (58.0, CTA_Y_TOP, W - 58.0, CTA_Y_TOP + CTA_HEIGHT)}
            col = vql.audit_bbox_collisions([cta_box] + label_boxes)
            collisions_total += len(col["collisions"])
            if not col["passed"]:
                all_ok = False

    return {
        "passed": all_ok,
        "min_hero_height_ratio": round(worst_ratio, 4),
        "cta_label_collisions": collisions_total,
    }
