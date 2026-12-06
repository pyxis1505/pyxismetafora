#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
render_living_world.py — PyxisMetafora v17.0.0 Universal Data-Driven Living-World Cinema Renderer
Reads declarative `"scenes": [...]` from ANY story.json (zero episode-specific Python required!):
  Supported scene types:
    - "indoor_conversation"   : Any of 10 rooms, 10 moods, 6 weathers, camera angles, spotlight beats, cold-open cards, ghost thoughts
    - "outdoor_conversation"  : Any of 7 outdoor worlds with 3/4 seated/standing characters, wind, extras & atmospheric lighting
    - "macro_phone_insert"    : Data-driven macro smartphone chat cutaway
    - "rear_horizon_two_shot" : Any outdoor world in rear-view two-shot with WindFieldRig, 16 micro-gestures, 6 dramatic endings & glassmorphic CTA
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path
import numpy as np
import cairo
import cv2
from scipy.io import wavfile

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import studio_interior_rig as rig
import cinema_stage_engine as cse
import world_builder as wb
import musical_lipsync_engine as mle
import music_composer as mc
import world_extras as we
import cinema_staging_and_wind as csw
import cinema_transitions as ct
import world_optics_physics as wop
import visual_qa_linter as vql
import blocking_and_formats as baf
import qa_auditor as qa
import auto_director as ad


def _resolve_asset_path(raw_path: str | None, story_path: Path) -> str | None:
    if not raw_path:
        return None
    p = Path(raw_path)
    if p.exists():
        return str(p)
    for base in (SKILL_ROOT, story_path.parent):
        cand = base / raw_path
        if cand.exists():
            return str(cand)
    return None


def build_audio_and_sync(story: dict, story_path: Path, audio_wav: str, tmp_dir: Path) -> dict:
    dur = float(story.get("duration", 46.0))
    fps = int(story.get("fps", 60))
    bpm = float(story.get("bpm", 96.0))
    sr = 44100
    n_tot = int(round(dur * sr))
    lines = story.get("lines", [])
    voice_wav = _resolve_asset_path(story.get("voice_wav"), story_path)

    if voice_wav and os.path.exists(voice_wav):
        synced = mle.build_real_voice_synced_track(
            voice_wav, lines, total_dur=dur, sr=sr, fps=fps, voice_gain=1.18,
        )
    else:
        synced = mle.build_synced_dialogue_track(lines, total_dur=dur, sr=sr, fps=fps)

    sync_audit = qa.audit_dialogue_sync(synced["lines"])
    print("Dialogue 1-to-1 Sync Audit:", sync_audit)
    assert sync_audit["passed"], f"Dialogue sync failed: {sync_audit}"

    mix_L = synced["mix_L"].copy()
    mix_R = synced["mix_R"].copy()

    cw = story.get("climax_window")
    climax_win = (float(cw[0]), float(cw[1])) if cw and len(cw) == 2 else None
    climax_style = story.get("music_climax_style", "string_swell")
    loop_wipe_start = float(story.get("loop_wipe_start", dur - 1.45))

    m_segs = story.get("music_segments") or [(0.0, dur * 0.5, "midnight_lofi"), (dur * 0.5, dur, "golden_uplift")]
    score = mc.compose_cinema_score(
        [(float(a), float(b), str(m)) for a, b, m in m_segs],
        total_dur=dur, bpm=bpm, sr=sr,
        climax_window=climax_win, climax_style=climax_style,
    )
    if len(score) < n_tot:
        score = np.pad(score, (0, n_tot - len(score)))
    score = score[:n_tot]

    amb_cfg = story.get("ambience", {"a": "rainy_cafe", "b": "sunrise_rooftop", "cut_s": dur * 0.68})
    amb_a = mle.synth_world_ambience(amb_cfg.get("a", "rainy_cafe"), dur, sr=sr, seed=18)
    amb_b = mle.synth_world_ambience(amb_cfg.get("b", "sunrise_rooftop"), dur, sr=sr, seed=29)
    amb = mle.apply_j_cut_bridge(amb_a, amb_b, cut_s=float(amb_cfg.get("cut_s", dur * 0.68)), bridge_s=0.45, sr=sr)
    amb = mle.apply_j_cut_bridge(amb, amb_a, cut_s=loop_wipe_start + 0.55, bridge_s=0.55, sr=sr)

    sil_drops = [(float(a), float(b)) for a, b in story.get("silence_drops", [])]
    score_ducked = mle.apply_dynamic_ducking_and_silence_drop(
        score * 0.45, synced["speech_windows"], silence_drops=sil_drops, sr=sr, duck_gain=0.34
    )
    mix_L += score_ducked + amb * 0.56
    mix_R += score_ducked + amb * 0.56

    sfx_list = [
        (0.45, mc.sfx_soft_key_click(1420, sr=sr, amp=0.14)),
        (0.79, mc.sfx_soft_key_click(1380, sr=sr, amp=0.14)),
        (1.25, mc.sfx_soft_key_click(920,  sr=sr, amp=0.16)),
        (1.95, mc.sfx_soft_key_click(1440, sr=sr, amp=0.13)),
        (14.20, mc.sfx_chair_creak(sr=sr, amp=0.12)),
        (20.22, mle.sfx_heartbeat_double(sr=sr, amp=0.34)),
        (25.90, mle.sfx_ui_pop_chime(freq=659.25, sr=sr, amp=0.26)),
        (27.85, mle.sfx_phone_vibrate_ping(sr=sr, amp=0.22)),
        (29.30, mle.sfx_ui_pop_chime(freq=880.00, sr=sr, amp=0.28)),
        (31.70, mc.sfx_paper_plane_whoosh(sr=sr, amp=0.16)),
        (40.15, mc.sfx_cloth_rustle(sr=sr, amp=0.13)),
        (loop_wipe_start + 0.15, mc.sfx_passerby_whoosh(dur=1.15, sr=sr, amp=0.20)),
    ]
    # story.foley_cues: [{"name": "foley.keyboard_typing", "t": 3.2, "dur": 1.5, "gain": 0.8, "pan": -0.3}] (foley_library.py)
    foley_st = None
    if story.get("foley_cues"):
        import foley_library as fol
        foley_st = fol.render_foley_cues(story["foley_cues"], dur, sr=sr)
    for sfx_t, sfx_arr in sfx_list:
        if sfx_t >= dur - 0.1:
            continue
        i0 = int(sfx_t * sr)
        i1 = min(n_tot, i0 + len(sfx_arr))
        if i1 > i0:
            mix_L[i0:i1] += sfx_arr[:i1 - i0]
            mix_R[i0:i1] += sfx_arr[:i1 - i0]
    if foley_st is not None:
        n_f = min(n_tot, foley_st.shape[0])
        mix_L[:n_f] += foley_st[:n_f, 0]
        mix_R[:n_f] += foley_st[:n_f, 1]

    nf = int(0.18 * sr)
    mix_L[:nf] *= np.linspace(0, 1, nf); mix_R[:nf] *= np.linspace(0, 1, nf)
    mix_L[-nf:] *= np.linspace(1, 0, nf); mix_R[-nf:] *= np.linspace(1, 0, nf)
    peak = max(1e-6, float(np.max(np.abs(np.stack([mix_L, mix_R])))))
    if peak > 0.90:
        mix_L *= 0.90 / peak; mix_R *= 0.90 / peak

    tmp_dir.mkdir(parents=True, exist_ok=True)
    raw_wav = str(tmp_dir / "_lw_raw.wav")
    stereo = np.stack([mix_L, mix_R], axis=1)
    wavfile.write(raw_wav, sr, np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16))

    # Exact 2-pass EBU R128 loudnorm (-14.0 LUFS / -1.2 dBTP)
    p1 = subprocess.run([
        "ffmpeg", "-hide_banner", "-i", raw_wav,
        "-af", "loudnorm=I=-14.0:TP=-1.8:LRA=11:print_format=json", "-f", "null", "-"
    ], capture_output=True, text=True, check=True)
    def _g(k, d):
        m = re.search(rf'"{k}"\s*:\s*"([^"]+)"', p1.stderr)
        return m.group(1) if m else d
    ln_af = (
        f"loudnorm=I=-14.0:TP=-1.8:LRA=11:linear=true:"
        f"measured_I={_g('input_i','-16.0')}:measured_TP={_g('input_tp','-1.5')}:"
        f"measured_LRA={_g('input_lra','7.0')}:measured_thresh={_g('input_thresh','-26.0')}:"
        f"offset={_g('target_offset','0.0')}"
    )
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", raw_wav, "-af", ln_af, "-ar", str(sr), audio_wav,
    ], check=True)
    if os.path.exists(raw_wav):
        os.remove(raw_wav)
    return synced


# Multiprocessing worker state
_CFG = None
_ENV_L = _ENV_R = _VOW_L = _VOW_R = _LINES = None
_LAYOUT = _CHAR_L = _CHAR_R = _LEFT_ID = _RIGHT_ID = _FONT = _CAM_FN = _WIND_RIG = _FRAME0_BGR = None


def _get_scenes(cfg: dict) -> list[dict]:
    return cfg.get("scenes", [])


def worker_init(cfg, env_l, env_r, vow_l, vow_r, lines):
    global _CFG, _ENV_L, _ENV_R, _VOW_L, _VOW_R, _LINES
    global _LAYOUT, _CHAR_L, _CHAR_R, _LEFT_ID, _RIGHT_ID, _FONT, _CAM_FN, _WIND_RIG, _FRAME0_BGR
    _CFG = cfg
    _ENV_L, _ENV_R, _VOW_L, _VOW_R, _LINES = env_l, env_r, vow_l, vow_r, lines
    W, H, GY = int(cfg["width"]), int(cfg["height"]), float(cfg["ground_y"])
    scale = ad.STYLE_DNA_LOCK["default_char_scale"]
    _LAYOUT = cse.StageLayout(W, H, gy=GY, char_scale=scale)

    ch = cfg.get("characters", {})
    c_l = ch.get("left", {"id": "aria", "preset": "aria"})
    c_r = ch.get("right", {"id": "kai", "preset": "kai"})
    _LEFT_ID, _RIGHT_ID = c_l.get("id", "aria"), c_r.get("id", "kai")
    _CHAR_L = ad.get_cast_preset(c_l.get("preset", "aria"), rig)
    _CHAR_R = ad.get_cast_preset(c_r.get("preset", "kai"), rig)
    _FONT = cse.resolve_brand_font("display")

    cam_beats = list(lines)
    for sd in cfg.get("silence_drops", []):
        cam_beats.append({"t0": float(sd[0]), "speech_end": float(sd[1]), "sp": _LEFT_ID, "mood": "tense"})
    cam_beats.sort(key=lambda x: x["t0"])
    first_scene_end = float(_get_scenes(cfg)[0]["t1"]) if _get_scenes(cfg) else float(cfg.get("duration", 46.0))
    _CAM_FN = cse.build_close_conversation_camera(
        cam_beats, t_end_scene=first_scene_end + 0.4, x_left=186.0, x_right=534.0,
        left_speaker=_LEFT_ID, anchor_y=GY - 190.0,
        wide_zoom=1.00, focus_zoom=1.09, tight_zoom=1.15, glide_s=1.40,
    )
    _WIND_RIG = csw.WindFieldRig(base=0.38, gusts=[(33.5, 1.8, 0.55), (40.5, 2.2, 0.48)], direction=1.0)
    if _get_scenes(cfg):
        s0, _ = _render_scene_surf(_get_scenes(cfg)[0], 0.0, 0, show_watermark=False)
        _FRAME0_BGR = cse.surf_to_bgr(s0, W, H)



def _eval_declarative_acting(t: float) -> tuple[dict, str, dict, str, tuple[float, float] | None]:
    """
    v16.7.0 Declarative Per-Line Acting Evaluator with 0.55s Smooth Posture Blending:
    Reads `posture`, `expr`, `listener_posture`, `listener_expr`, `gaze_away` from story.json `lines` & `acting_cues`.
    Eliminates abrupt 1-frame posture snaps while allowing directors to script per-line acting in JSON.
    """
    events = []
    for ln in _LINES:
        is_left = (ln["sp"] == _LEFT_ID)
        lp = ln.get("posture" if is_left else "listener_posture")
        rp = ln.get("listener_posture" if is_left else "posture")
        le = ln.get("expr" if is_left else "listener_expr")
        re_ = ln.get("listener_expr" if is_left else "expr")
        gz = ln.get("gaze_away")
        if lp or rp or le or re_:
            events.append((float(ln["t0"]), lp or "slumped_tired", le or "calm", rp or "lean_in_empathy", re_ or "warm", gz if is_left else None))
    for cue in _CFG.get("acting_cues", []):
        events.append((
            float(cue["t0"]),
            cue.get("left_posture", "defensive_recoil"),
            cue.get("left_expr", "shocked"),
            cue.get("right_posture", "comforting_lean"),
            cue.get("right_expr", "serious"),
            cue.get("left_gaze_away"),
        ))
    events.sort(key=lambda x: x[0])
    if not events:
        return cse.POSTURE_PRESETS["slumped_tired"], "calm", cse.POSTURE_PRESETS["lean_in_empathy"], "warm", None

    cur_idx = 0
    for i, ev in enumerate(events):
        if t >= ev[0]:
            cur_idx = i
        else:
            break
    cur = events[cur_idx]
    prev = events[max(0, cur_idx - 1)]
    p_l_cur = cse.POSTURE_PRESETS.get(cur[1], cse.POSTURE_PRESETS["slumped_tired"])
    p_l_prv = cse.POSTURE_PRESETS.get(prev[1], p_l_cur)
    p_r_cur = cse.POSTURE_PRESETS.get(cur[3], cse.POSTURE_PRESETS["lean_in_empathy"])
    p_r_prv = cse.POSTURE_PRESETS.get(prev[3], p_r_cur)

    blend_s = 0.55
    u = max(0.0, min(1.0, (t - cur[0]) / blend_s)) if cur_idx > 0 else 1.0
    u = u * u * (3.0 - 2.0 * u)

    pa = {
        "lean_deg": p_l_prv["lean_deg"] + (p_l_cur["lean_deg"] - p_l_prv["lean_deg"]) * u,
        "exhale_drop": p_l_prv["exhale_drop"] + (p_l_cur["exhale_drop"] - p_l_prv["exhale_drop"]) * u,
    }
    pk = {
        "lean_deg": p_r_prv["lean_deg"] + (p_r_cur["lean_deg"] - p_r_prv["lean_deg"]) * u,
        "exhale_drop": p_r_prv["exhale_drop"] + (p_r_cur["exhale_drop"] - p_r_prv["exhale_drop"]) * u,
    }
    return pa, cur[2], pk, cur[4], cur[5]

def _active_line(t):
    for ln in _LINES:
        if ln["t0"] <= t <= ln["t1"]:
            return ln
    return None


def _draw_cold_open_card(ctx, W, t, cfg_co: dict):
    t_end = float(cfg_co.get("t_end", 3.15))
    if t > t_end:
        return
    alpha = min(1.0, t / 0.28) * (1.0 if t < t_end - 0.50 else max(0.0, (t_end - t) / 0.50))
    if alpha <= 0.02:
        return
    drafts = cfg_co.get("drafts", [])
    shown, draft_n, is_del = "", 1, False
    for dr in drafts:
        if dr["t0"] <= t <= dr["t1"]:
            full = dr["text"]
            draft_n = dr.get("count", 1)
            del_at = float(dr.get("del_at", dr["t1"]))
            if t < del_at:
                u = (t - dr["t0"]) / max(0.1, del_at - dr["t0"] - 0.05)
                shown, is_del = full[:max(1, int(min(1.0, u) * len(full)))], False
            else:
                u = (t - del_at) / max(0.1, dr["t1"] - del_at - 0.05)
                shown, is_del = full[:max(0, int((1.0 - min(1.0, u)) * len(full)))], True
            break

    ctx.save()
    bw, bh = 528, 114
    bx, by = (W - bw) * 0.5, 138
    # Glassmorphic soft shadow + frosted dark gradient
    ctx.set_source_rgba(0.02, 0.03, 0.08, 0.28 * alpha)
    wb._wb_rrect(ctx, bx - 4, by + 8, bw + 8, bh + 4, 24); ctx.fill()
    bg_g = cairo.LinearGradient(bx, by, bx, by + bh)
    bg_g.add_color_stop_rgba(0.0, 0.08, 0.11, 0.22, 0.90 * alpha)
    bg_g.add_color_stop_rgba(1.0, 0.04, 0.06, 0.14, 0.94 * alpha)
    ctx.set_source(bg_g); wb._wb_rrect(ctx, bx, by, bw, bh, 22); ctx.fill()
    border_col = (0.98, 0.44, 0.48) if is_del else (1.0, 0.82, 0.44)
    ctx.set_source_rgba(border_col[0], border_col[1], border_col[2], 0.78 * alpha)
    ctx.set_line_width(2.0); wb._wb_rrect(ctx, bx, by, bw, bh, 22); ctx.stroke()
    ctx.select_font_face(_FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(14.0)
    ctx.set_source_rgba(0.98, 0.50, 0.50, alpha); ctx.move_to(bx + 24, by + 33); ctx.show_text(f"DRAFTS DELETED: {draft_n}")
    ctx.set_source_rgba(0.76, 0.84, 0.96, 0.78 * alpha); ctx.move_to(bx + bw - 98, by + 33); ctx.show_text(cfg_co.get("time_str", "11:47 PM"))
    ctx.set_source_rgba(0.11, 0.15, 0.26, 0.92 * alpha); wb._wb_rrect(ctx, bx + 18, by + 48, bw - 36, 46, 14); ctx.fill()
    ctx.set_font_size(20)
    txt_col = (0.98, 0.62, 0.62) if is_del else (0.99, 0.99, 1.0)
    ctx.set_source_rgba(txt_col[0], txt_col[1], txt_col[2], alpha)
    disp = shown if shown else "Typing..."
    if not shown:
        ctx.set_source_rgba(0.68, 0.76, 0.88, 0.50 * alpha)
    ctx.move_to(bx + 34, by + 78); ctx.show_text(disp)
    if int(t * 5.0) % 2 == 0 or is_del:
        tw = ctx.text_extents(shown).width if shown else 0.0
        ctx.set_source_rgba(border_col[0], border_col[1], border_col[2], alpha)
        ctx.rectangle(bx + 36 + tw, by + 58, 2.8, 25); ctx.fill()
    ctx.restore()


def _draw_ghost_thoughts(ctx, t, gt: dict):
    t0, t1 = float(gt.get("t0", 0)), float(gt.get("t1", 0))
    hw = gt.get("hide_window")
    if t < t0 or t > t1 or (hw and hw[0] <= t < hw[1]):
        return
    fade_in = min(1.0, (t - t0) / 0.55)
    shatter = max(0.0, min(1.0, (t - float(gt.get("shatter_at", t1))) / 0.85))
    alpha_base = fade_in * (1.0 - shatter)
    if alpha_base <= 0.02:
        return
    ctx.save()
    ctx.select_font_face(_FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(14.5)
    for gx, gy_g, txt, rot, ph in gt.get("items", []):
        drift_y = math.sin(t * 2.1 + ph) * 6.0 - shatter * 34.0
        drift_x = math.cos(t * 1.4 + ph) * 4.0 + (shatter * (-28.0 if gx < 280 else 28.0))
        tw = ctx.text_extents(txt).width
        bw, bh = tw + 28, 32
        ctx.save(); ctx.translate(gx + drift_x, gy_g + drift_y); ctx.rotate(rot + shatter * 0.22)
        ctx.set_source_rgba(0.06, 0.09, 0.17, 0.86 * alpha_base); wb._wb_rrect(ctx, -bw * 0.5, -bh * 0.5, bw, bh, 12); ctx.fill()
        ctx.set_source_rgba(0.96, 0.54, 0.54, 0.65 * alpha_base); ctx.set_line_width(1.5); wb._wb_rrect(ctx, -bw * 0.5, -bh * 0.5, bw, bh, 12); ctx.stroke()
        ctx.set_source_rgba(0.90, 0.94, 1.0, 0.86 * alpha_base); ctx.move_to(-tw * 0.5, 5); ctx.show_text(txt)
        ctx.set_source_rgba(0.98, 0.46, 0.50, 0.48 * alpha_base); ctx.set_line_width(1.4)
        ctx.move_to(-tw * 0.52, 0); ctx.line_to(tw * 0.52, 0); ctx.stroke()
        ctx.restore()
    ctx.restore()


def _draw_paper_plane(ctx, W, t, t0: float):
    u = (t - t0) / 5.4
    if not (0.0 <= u <= 1.08):
        return
    ctx.save()
    px = -36.0 + u * (W + 96.0)
    py = 315.0 - 95.0 * math.sin(min(1.0, u) * math.pi * 0.85) - u * 28.0
    for k in range(1, 14):
        tu = u - k * 0.022
        if tu < 0:
            break
        tx = -36.0 + tu * (W + 96.0)
        ty = 315.0 - 95.0 * math.sin(min(1.0, tu) * math.pi * 0.85) - tu * 28.0
        ctx.set_source_rgba(1.0, 0.92, 0.64, max(0.0, (1.0 - k / 14.0) * 0.62))
        ctx.arc(tx, ty, max(1.4, 3.4 - k * 0.18), 0, math.tau); ctx.fill()
    ang = -0.18 + 0.12 * u
    ctx.save(); ctx.translate(px, py); ctx.rotate(ang)
    gg = cairo.RadialGradient(0, 0, 2, 0, 0, 32)
    gg.add_color_stop_rgba(0.0, 1.0, 0.94, 0.66, 0.46); gg.add_color_stop_rgba(1.0, 1.0, 0.88, 0.52, 0.0)
    ctx.set_source(gg); ctx.arc(0, 0, 32, 0, math.tau); ctx.fill()
    ctx.set_source_rgb(1.0, 0.98, 0.94)
    ctx.move_to(18, 0); ctx.line_to(-14, -10); ctx.line_to(-8, 0); ctx.close_path(); ctx.fill()
    ctx.set_source_rgb(0.98, 0.82, 0.48)
    ctx.move_to(18, 0); ctx.line_to(-8, 0); ctx.line_to(-14, 9); ctx.close_path(); ctx.fill()
    ctx.restore()
    ctx.restore()


def _render_conversation_surf(sc: dict, t: float, fi: int, show_dialogue=True, show_watermark=True):
    W, H, GY = int(_CFG["width"]), int(_CFG["height"]), float(_CFG["ground_y"])
    SCALE = ad.STYLE_DNA_LOCK["default_char_scale"]
    cam = dict(_CAM_FN(t, handheld_px=0.65))
    ang = csw.eval_camera_angle(sc.get("angle", "eye_level"), base_zoom=cam["zoom"])
    cam["zoom"] = ang["zoom"]
    zoom, fx = cam["zoom"], cam["fx"]

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    m = wb.draw_mood_sky(ctx, W, H, mood=sc.get("mood", "moonlit_silver"), horizon_frac=0.74)

    x_a, x_b = 186.0, 534.0
    is_outdoor = (sc.get("type") == "outdoor_conversation")
    ctx.save()
    cse.apply_cinema_camera_layer(ctx, W, H, cam, GY - 190.0 + ang["y_offset"], parallax=0.94)
    if is_outdoor:
        wb.draw_outdoor_composition(ctx, W, H, GY, comp=sc.get("world", "autumn_park"), cam_x=0.0, t=t, mood_dict=m)
    else:
        wb.draw_room_architecture(ctx, W, H, GY, arch=sc.get("room", "library_study"), t=t, weather=sc.get("weather", "rain"))
        cse.draw_volumetric_beam(ctx, 360, GY - 650, 185, GY, 535, GY, (0.76, 0.88, 1.0), alpha_start=0.10, alpha_end=0.0, origin_width=130.0)
    _draw_set_props(ctx, sc, t)
    ctx.restore()
    if zoom > 1.24:
        cse.apply_shallow_dof_blur(surf, W, H, sigma=(zoom - 1.22) * 7.5)

    ctx.save()
    cse.apply_cinema_camera_layer(ctx, W, H, cam, GY - 190.0 + ang["y_offset"], parallax=1.0)
    cse.draw_perspective_floor_texture(ctx, W, H, GY, style=sc.get("floor", "hardwood"), cam_x=0.0)
    if not is_outdoor:
        wb.draw_floor_rug_and_grounding(ctx, W, GY, cx=360, rw=470, rh=132, col=(0.24, 0.14, 0.18), accent=(0.92, 0.76, 0.44))
        wb.draw_floor_light_reflections(ctx, W, H, GY, [(360, 260, (0.78, 0.90, 1.0))], alpha=0.10, mullion_bars=False)
        chairs = sc.get("chairs", ["cozy_armchair", "cafe_wood"])
        wb.draw_flush_chair(ctx, x_a, _LAYOUT.seat_y, GY, facing=1, col=(0.36, 0.22, 0.18), style=chairs[0], rim_col=m["rim"])
        wb.draw_flush_chair(ctx, x_b, _LAYOUT.seat_y, GY, facing=-1, col=(0.34, 0.22, 0.17), style=chairs[1], rim_col=m["rim"])
        tbl = sc.get("table", {"style": "study_drafting", "props": "phone_and_keys", "lamp": True})
        wb.draw_flush_table(ctx, 360.0, _LAYOUT.table_top_y, GY, width=212.0, col=(0.38, 0.24, 0.18), rim_col=m["rim"], style=tbl.get("style", "study_drafting"))
        if tbl.get("props"):
            wb.draw_table_props(ctx, 338.0, _LAYOUT.table_top_y, t=t, style=tbl["props"])
        if tbl.get("lamp", True):
            wb.draw_bankers_lamp(ctx, 434.0, _LAYOUT.table_top_y)
    if sc.get("ghost_thoughts"):
        _draw_ghost_thoughts(ctx, t, sc["ghost_thoughts"])
    ctx.restore()

    ln = _active_line(t) if show_dialogue else None
    ma = float(_ENV_L[fi]) if show_dialogue else 0.0
    mk = float(_ENV_R[fi]) if show_dialogue else 0.0
    va = int(_VOW_L[fi]) if show_dialogue else 0
    vk = int(_VOW_R[fi]) if show_dialogue else 0

    pa, ea, pk, ek, gaze_away = _eval_declarative_acting(t)
    al_a = cse.compute_active_listening(x_b, GY - 230, x_a, GY - 230, t=t, speaker_talking=(mk > 0.08), seed=1.1)
    al_k = cse.compute_active_listening(x_a, GY - 230, x_b, GY - 230, t=t, speaker_talking=(ma > 0.08), seed=2.9)
    if gaze_away:
        al_a["eye_dx"] = float(gaze_away[0]); al_a["eye_dy"] = float(gaze_away[1])

    u_a = min(1.0, max(0.0, (t - 14.3) / 0.6))
    u_k = min(1.0, max(0.0, (t - 14.1) / 0.6))
    aria_arms = cse.interp_arm_angles((0.98, -0.96, 0.86, -0.92), (0.90, -0.86, 0.76, -0.82), u_a, talk_amp=ma, t=t)
    kai_arms  = cse.interp_arm_angles((0.96, -0.94, 0.82, -0.88), (0.84, -0.90, 0.66, -0.78), u_k, talk_amp=mk, t=t)

    sp_win = sc.get("spark_window")
    def _da(actx):
        cse.apply_cinema_camera_layer(actx, W, H, cam, GY - 190.0 + ang["y_offset"], parallax=1.0)
        rig.draw_studio_character(actx, x_a, GY, "scholar", "neutral", ea, t, (t * 96 / 60.0) % 1.0,
            facing=1, scale=SCALE, seated=(not is_outdoor), lean_deg=pa["lean_deg"], exhale_drop=pa["exhale_drop"],
            arm_angles=aria_arms, mouth_open=ma, mouth_vowel=va,
            eye_dx=al_a["eye_dx"], eye_dy=al_a["eye_dy"], head_nod=al_a["head_nod"], force_blink=al_a["force_blink"],
            rim_col=(1.0, 0.88, 0.58), light_dir_x=0.6, ambient_tint=m["sky_mid"], ambient_mix=0.10, custom_preset=_CHAR_L)
        if sp_win and sp_win[0] <= t <= sp_win[1]:
            anc = cse.get_studio_character_anchors(x_a, GY, SCALE, facing=1, seated=(not is_outdoor), lean_deg=pa["lean_deg"], arm_angles=aria_arms)
            cse.draw_emotion_micro_fx(actx, anc, SCALE, "spark_realization", t=t, facing=1)

    def _dk(actx):
        cse.apply_cinema_camera_layer(actx, W, H, cam, GY - 190.0 + ang["y_offset"], parallax=1.0)
        rig.draw_studio_character(actx, x_b, GY, "mentor", "neutral", ek, t, (t * 96 / 60.0) % 1.0,
            facing=-1, scale=SCALE, seated=(not is_outdoor), lean_deg=pk["lean_deg"], exhale_drop=pk["exhale_drop"],
            arm_angles=kai_arms, mouth_open=mk, mouth_vowel=vk,
            eye_dx=al_k["eye_dx"], eye_dy=al_k["eye_dy"], head_nod=al_k["head_nod"], force_blink=al_k["force_blink"],
            rim_col=(1.0, 0.88, 0.58), light_dir_x=-0.6, ambient_tint=m["sky_mid"], ambient_mix=0.10, custom_preset=_CHAR_R)

    cse.render_lit_actor(surf, W, H, _da, key_rgb=(1.0, 0.88, 0.58), shadow_rgb=m["shadow"], light_dir=0.7, zoom=zoom, shade=0.11)
    cse.render_lit_actor(surf, W, H, _dk, key_rgb=(1.0, 0.88, 0.58), shadow_rgb=m["shadow"], light_dir=-0.7, zoom=zoom, shade=0.11)

    # v16.7.0 Emotional Beat Atmospheric Spotlight (declarative per scene!)
    for sw in sc.get("spotlight_windows", []):
        st0, st1, side, strength = float(sw[0]), float(sw[1]), sw[2], float(sw[3])
        if st0 <= t <= st1:
            u_s = math.sin(math.pi * (t - st0) / max(0.1, st1 - st0))
            sx = W * 0.5 + ((x_a if side == "left" else x_b) - fx) * zoom
            cse.draw_atmospheric_spotlight(ctx, W, H, sx, GY - 210.0, radius=320.0, tint_rgb=(1.0, 0.88, 0.62), strength=strength * u_s)

    vig_s = 0.28 if (14.3 <= t <= 21.35) else 0.20
    cse.draw_cinematic_depth_vignette(ctx, W, H, m["shadow"], strength=vig_s)

    if show_dialogue and sc.get("cold_open"):
        _draw_cold_open_card(ctx, W, t, sc["cold_open"])

    if ln:
        pop = min(1.0, (t - ln["t0"]) / 0.18)
        rev = mle.get_synced_word_reveal(ln, t)
        is_left = (ln["sp"] == _LEFT_ID)
        sp_wx = x_a if is_left else x_b
        sp_sx = W * 0.5 + (sp_wx - fx) * zoom
        head_wy = GY - 235.0
        head_sy = (GY - 190.0) + (head_wy - (GY - 190.0)) * zoom
        plc = ln.get("placement", "side")
        mbw = 318.0 if plc == "side" else 340.0
        bx_c, by_c, tside = csw.compute_intimate_bubble_pos(
            W, sp_sx, head_sy, is_left_speaker=is_left, placement=plc, max_bubble_w=mbw,
        )
        col = (0.96, 0.68, 0.34) if is_left else ((0.98, 0.42, 0.48) if ln.get("mood") == "question" else (0.36, 0.88, 0.96))
        rig.draw_wordpop_bubble(
            ctx, W, bx_c, by_c, ln["text"], col, pop, rev,
            highlight_words=ln.get("hl", []), active_amp=(ma if is_left else mk),
            mood=ln.get("mood", "calm"), t=t, speaker_screen_x=sp_sx + (18 if is_left else -18),
            tail_side=tside, max_bubble_w=mbw, avoid_faces=True, reveal_smooth=mle.get_synced_word_reveal_smooth(ln, t),
        )

    if show_watermark:
        rig.draw_centered_watermark(ctx, W, H)
    return surf, cam


def _render_phone_macro_surf(sc: dict, t: float):
    W, H = int(_CFG["width"]), int(_CFG["height"])
    t0, t1 = float(sc["t0"]), float(sc["t1"])
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    u_p = max(0.0, min(1.0, (t - t0) / max(0.5, t1 - t0)))
    zp = 1.0 + 0.065 * (u_p * u_p * (3.0 - 2.0 * u_p))
    ctx.save(); ctx.translate(W * 0.5, H * 0.50); ctx.scale(zp, zp); ctx.translate(-W * 0.5, -H * 0.50)
    pop_u = min(1.0, max(0.0, (t - (t0 + 0.25)) / 0.55))
    tw = sc.get("typing_window", [t0 + 2.6, t0 + 4.0])
    typing = sc.get("typing_label", "Typing...") if (tw[0] <= t < tw[1]) else None
    rep_at = float(sc.get("reply_at", t0 + 4.0))
    reply_msg = sc.get("reply_msg") if t >= rep_at else None
    reply_u = min(1.0, max(0.0, (t - rep_at) / 0.45)) if reply_msg else 0.0
    cse.draw_macro_phone_ping_insert(
        ctx, W, H, sc.get("contact", "Friend"), sc.get("sent_msg", ""), pop_u,
        accent_rgb=(0.24, 0.90, 0.78), time_str=sc.get("time_str", "11:49 PM"),
        history_note=sc.get("history_note", ""),
        typing_label=typing, reply_msg=reply_msg, reply_pop_u=reply_u,
        bg_style=sc.get("bg_style", "library_warm"), skin_rgb=(0.94, 0.78, 0.64), sleeve_rgb=(0.88, 0.50, 0.14), t=t
    )
    ctx.restore()
    rig.draw_centered_watermark(ctx, W, H)
    return surf, None


def _render_rear_horizon_surf(sc: dict, t: float, fi: int, show_dialogue=True, show_cta=True, show_edge_anchor=True, show_watermark=True):
    W, H, GY = int(_CFG["width"]), int(_CFG["height"]), float(_CFG["ground_y"])
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    t0 = float(sc["t0"])
    end_t0 = float(sc.get("ending_t0", t0 + 8.7))
    loop_start = float(_CFG.get("loop_wipe_start", float(_CFG["duration"]) - 1.45))

    if t < end_t0:
        u_cam = max(0.0, min(1.0, (t - t0) / max(0.5, end_t0 - t0)))
        z_d = 1.0 + 0.05 * (u_cam * u_cam * (3.0 - 2.0 * u_cam))
        y_shift, lb_px, vig_boost = 0.0, 0.0, 0.0
    else:
        ed = csw.eval_dramatic_ending(
            sc.get("ending_style", "intimate_push_in"),
            t, t_start=end_t0, t_end=loop_start, zoom_base=1.05,
        )
        z_d, y_shift, lb_px, vig_boost = ed["zoom"], ed["pan_y"], ed["letterbox_px"], ed["vignette_boost"]

    anchor_y = GY - 155.0 + y_shift
    ctx.save()
    ctx.translate(W * 0.5, anchor_y); ctx.scale(z_d, z_d); ctx.translate(-W * 0.5, -anchor_y)
    m = wb.draw_mood_sky(ctx, W, H, mood=sc.get("mood", "golden_dawn"), horizon_frac=0.72)
    wb.draw_kurzgesagt_celestial(ctx, 360, 445, r=60, kind=sc.get("celestial", "dawn_sun"), t=t)
    wb.draw_outdoor_composition(ctx, W, H, GY, comp=sc.get("world", "lakeside_boardwalk"), cam_x=0.0, t=t, mood_dict=m)
    _draw_set_props(ctx, sc, t)
    wb.draw_horizon_haze(ctx, W, GY - 232, rgb=m["rim"], band_h=82, alpha=0.22)
    if sc.get("extras"):
        we.draw_background_extras(ctx, W, H, GY, t=t, kind=sc["extras"], tint_rgb=(0.22, 0.24, 0.38), alpha=0.68)
    if sc.get("paper_plane_t0") is not None:
        _draw_paper_plane(ctx, W, t, float(sc["paper_plane_t0"]))
    cse.draw_perspective_floor_texture(ctx, W, H, GY, style="hardwood", cam_x=0.0)
    wb.draw_floor_light_reflections(ctx, W, H, GY, [(360, 240, m["rim"])], alpha=0.16)
    ctx.restore()

    wv = _WIND_RIG.sample(t)
    ma = float(_ENV_L[fi]) if show_dialogue else 0.0
    mk = float(_ENV_R[fi]) if show_dialogue else 0.0

    mg_cfg = sc.get("micro_gesture", {"kind": "shoulder_touch", "t_start": 40.0, "t_peak": 41.15, "t_hold_end": 45.4, "t_end": 46.2})
    mg = csw.eval_micro_gesture(
        mg_cfg["kind"], t, mg_cfg["t_start"], mg_cfg["t_peak"], mg_cfg["t_hold_end"], mg_cfg["t_end"]
    )
    touch_u = mg["shoulder_touch_u"]

    lb = csw.eval_character_business("deep_exhale", t, t0=t0 + 0.5, dur=2.4) if t < t0 + 3.1 else csw.eval_character_business("rail_lean", t)
    rb = csw.eval_character_business("horizon_glance", t, t0=t0 + 5.5, dur=3.2) if (t0 + 5.5 <= t <= t0 + 8.8) else csw.eval_character_business("pocket_hands", t)
    lb["head_nod"] += ma * 0.04 + mg["head_nod"]
    rb["head_nod"] += mk * 0.04
    rb["lean_deg"] += mg["lean_deg"]

    lx = W * 0.5 + (284.0 - W * 0.5) * z_d
    rx = W * 0.5 + (434.0 - W * 0.5) * z_d
    gy_z = anchor_y + (GY - anchor_y) * z_d

    csw.draw_rear_horizon_two_shot(
        surf, W, H, gy_z, t, rig, cse, _CHAR_L, _CHAR_R, m,
        wind_val=wv, left_business=lb, right_business=rb,
        left_x=lx, right_x=rx, scale=1.54 * z_d, right_cup_col=None,
        shoulder_touch_u=touch_u,
    )
    ctx.save()
    ctx.translate(W * 0.5, anchor_y); ctx.scale(z_d, z_d); ctx.translate(-W * 0.5, -anchor_y)
    csw.draw_wind_ribbons(ctx, W, H, GY, t, wv, tint_rgb=(1.0, 0.97, 0.88), alpha=0.52, count=5)
    wb.draw_weather_atmosphere(ctx, W, H, GY, t=t, weather="sun_motes", count=22)
    ctx.restore()
    cse.draw_cinematic_depth_vignette(ctx, W, H, m["shadow"], strength=0.14 + vig_boost)

    if lb_px > 1.0:
        ctx.set_source_rgb(0.03, 0.04, 0.08)
        ctx.rectangle(0, 0, W, lb_px)
        ctx.rectangle(0, H - lb_px, W, lb_px)
        ctx.fill()

    ln = _active_line(t) if show_dialogue else None
    if ln and t < end_t0 + 0.4:
        pop = min(1.0, (t - ln["t0"]) / 0.18)
        rev = mle.get_synced_word_reveal(ln, t)
        is_left = (ln["sp"] == _LEFT_ID)
        sp_sx = lx if is_left else rx
        head_sy = gy_z - 220.0 * z_d
        bx_c, by_c, tside = csw.compute_intimate_bubble_pos(
            W, sp_sx, head_sy, is_left_speaker=is_left, placement="top", max_bubble_w=340.0
        )
        col = (1.0, 0.84, 0.44) if is_left else (0.24, 0.90, 0.78)
        rig.draw_wordpop_bubble(
            ctx, W, bx_c, by_c, ln["text"], col, pop, rev,
            highlight_words=ln.get("hl", []), active_amp=(ma if is_left else mk),
            mood=("calm" if is_left else "happy"), t=t,
            speaker_screen_x=sp_sx, tail_side=tside, max_bubble_w=340.0, avoid_faces=True, reveal_smooth=mle.get_synced_word_reveal_smooth(ln, t),
        )

    cta = sc.get("cta")
    if show_cta and cta and t >= float(cta.get("t_start", 40.6)):
        a_cta = wop.eval_hud_pre_transition_fade(t, float(cta.get("t_start", 40.6)), loop_start, fade_in_s=0.52, fade_out_s=0.58)
        opts = [(o[0], o[1], tuple(o[2])) for o in cta.get("options", [])]
        cse.draw_cinema_cta_card(
            ctx, W, H,
            headline=cta.get("headline", "WHAT WOULD YOU DO?"),
            options=opts,
            eyebrow=cta.get("eyebrow", "REFLECTION"),
            brand=cta.get("brand", "@pyxislearn"),
            alpha=a_cta, t=t, accent_rgb=(1.0, 0.84, 0.46), y_top=142.0,
        )

    ea_cfg = sc.get("edge_anchor")
    if show_edge_anchor and ea_cfg:
        ct.draw_scene_edge_anchor(
            surf, W, H,
            kind=ea_cfg.get("kind", "lamppost"),
            side=ea_cfg.get("side", "right"),
            pole_rgb=tuple(ea_cfg.get("pole_rgb", [0.10, 0.12, 0.19])),
            glow_rgb=tuple(ea_cfg.get("glow_rgb", [1.0, 0.87, 0.56])),
            blur_sigma=float(ea_cfg.get("blur_sigma", 4.5)),
            reveal_px=float(ea_cfg.get("reveal_px", 46.0)),
            cam_zoom=z_d,
            cam_fx=W * 0.5,
            depth_parallax=float(ea_cfg.get("depth_parallax", 1.32)),
        )

    if show_watermark:
        rig.draw_centered_watermark(ctx, W, H)
    return surf, None



def _draw_metaphor_box_stack(ctx, x: float, y: float, items: list[dict], t: float, drop_u: float = 0.0, scale: float = 1.0):
    """v16.7.0 Physical Visual Metaphor: stacked labeled task/favor boxes carried in arms (grows dynamically, drops cleanly!)."""
    active = [it for it in items if t >= float(it.get("t_appear", 0.0))]
    if not active:
        return
    ctx.save()
    # When drop_u > 0, boxes settle smoothly downward onto bench/ground
    dy_drop = drop_u * drop_u * 124.0
    dx_drop = drop_u * 38.0
    ctx.translate(x + dx_drop, y + dy_drop)
    bh = 30.0 * scale
    bw = 104.0 * scale
    cols = [(0.92, 0.52, 0.32), (0.86, 0.42, 0.46), (0.76, 0.48, 0.72), (0.94, 0.68, 0.30)]
    ctx.select_font_face(_FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(11.5 * scale)
    for idx, it in enumerate(active):
        t_app = float(it.get("t_appear", 0.0))
        pop = min(1.0, (t - t_app) / 0.28)
        # Drop-in bounce from above
        fall_y = (1.0 - pop) * (1.0 - pop) * -65.0
        wobble = math.sin(t * 4.2 + idx * 0.9) * (1.4 * idx) * (1.0 - drop_u)
        by = -idx * (bh + 2.5) + fall_y
        r, g, b = cols[idx % len(cols)]
        ctx.save()
        ctx.translate(wobble, by)
        ctx.rotate((0.03 if idx % 2 == 0 else -0.025) * (1.0 - drop_u))
        # Contact shadow
        ctx.set_source_rgba(0.03, 0.04, 0.09, 0.28)
        wb._wb_rrect(ctx, -bw * 0.5 + 3, -bh + 4, bw, bh, 7.0); ctx.fill()
        # Box body with warm studio gradient
        bg = cairo.LinearGradient(-bw * 0.5, -bh, bw * 0.5, 0)
        bg.add_color_stop_rgb(0.0, min(1.0, r * 1.12), min(1.0, g * 1.12), min(1.0, b * 1.12))
        bg.add_color_stop_rgb(1.0, r * 0.78, g * 0.78, b * 0.78)
        ctx.set_source(bg); wb._wb_rrect(ctx, -bw * 0.5, -bh, bw, bh, 7.0); ctx.fill()
        # Tape strip + label
        ctx.set_source_rgba(1.0, 0.96, 0.88, 0.35)
        ctx.rectangle(-14 * scale, -bh, 28 * scale, 8 * scale); ctx.fill()
        lbl = str(it.get("label", "FAVOR")).upper()
        tw = ctx.text_extents(lbl).width
        ctx.set_source_rgba(0.99, 0.99, 1.0, 0.96)
        ctx.move_to(-tw * 0.5, -bh * 0.34); ctx.show_text(lbl)
        ctx.restore()
    ctx.restore()


def _render_walking_metaphor_surf(sc: dict, t: float, fi: int, show_dialogue=True, show_watermark=True):
    """v16.7.0 Dynamic Walking Tracking Shot with synced ground, pedestrians, and growing physical metaphor stack!"""
    W, H, GY = int(_CFG["width"]), int(_CFG["height"]), float(_CFG["ground_y"])
    SCALE = ad.STYLE_DNA_LOCK["default_char_scale"]
    t0 = float(sc["t0"])
    speed = float(sc.get("walk_speed", 88.0))
    stack_items = sc.get("stack_items", [])
    n_boxes = sum(1 for it in stack_items if t >= float(it.get("t_appear", 0.0)))
    cam_x = (t - t0) * speed
    # v16.7.0 Exact Zero-Slip Stride Physics: walk_phase locked mathematically to sidewalk travel!
    walk_ph = wop.compute_exact_walk_phase(cam_x, SCALE)
    step_bob = abs(math.cos(walk_ph)) * 5.0

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    m = wb.draw_mood_sky(ctx, W, H, mood=sc.get("mood", "autumn_amber"), horizon_frac=0.72)
    wb.draw_outdoor_composition(ctx, W, H, GY - 32.0, comp=sc.get("world", "city_street_crosswalk"), cam_x=cam_x * 0.48, t=t, mood_dict=m)
    _draw_set_props(ctx, sc, t)
    # Extended sidewalk plane starting at GY - 32 so background crowd walks strictly ON sidewalk (zero floating!)
    cse.draw_perspective_floor_texture(ctx, W, H, GY - 32.0, style=sc.get("floor", "office_tile"), cam_x=cam_x)
    if sc.get("weather") == "rain":
        we.draw_rain_puddle_reflections(ctx, W, GY, t, cam_x=cam_x)
    we.draw_living_crowd(ctx, W, H, GY, t, rig, ad, m, kind="city_crowd", cam_x=cam_x, hero_scale=SCALE)
    # Soft atmospheric depth veil separating background crowd from Maya & Leo
    ctx.set_source_rgba(m["sky_mid"][0], m["sky_mid"][1], m["sky_mid"][2], 0.14)
    ctx.rectangle(0, GY - 340, W, 340); ctx.fill()

    ln = _active_line(t) if show_dialogue else None
    ma = float(_ENV_L[fi]) if show_dialogue else 0.0
    mk = float(_ENV_R[fi]) if show_dialogue else 0.0
    va = int(_VOW_L[fi]) if show_dialogue else 0
    vk = int(_VOW_R[fi]) if show_dialogue else 0

    x_l, x_r = 250.0, 485.0
    lean_l = 4.0 + n_boxes * 2.4  # visibly hunches forward as physical load increases!
    ea_l = "sad" if n_boxes >= 2 else "concerned"
    ea_r = "concerned" if mk > 0.05 else "warm"

    def _dl(actx):
        # Maya carrying heavy growing stack of favor boxes while walking
        arms_carry = (0.78, -1.25, 0.65, -1.18) if n_boxes > 0 else None
        rig.draw_studio_character(actx, x_l, GY + 14.0, "scholar", "walk_hold" if n_boxes > 0 else "walk", ea_l, t, (t * 92 / 60.0) % 1.0,
            facing=1, scale=SCALE, seated=False, lean_deg=lean_l, walk_phase=walk_ph, walk_blend=1.0,
            arm_angles=arms_carry, mouth_open=ma, mouth_vowel=va,
            rim_col=m["rim"], light_dir_x=0.6, ambient_tint=m["sky_mid"], ambient_mix=0.10, custom_preset=_CHAR_L)
        _draw_metaphor_box_stack(actx, x_l + 78.0, GY - 114.0 - step_bob, stack_items, t, drop_u=0.0, scale=0.95)

    def _dr(actx):
        # Leo walking calmly alongside, looking back toward Maya
        rig.draw_studio_character(actx, x_r, GY + 14.0, "mentor", "walk", ea_r, t, (t * 92 / 60.0) % 1.0,
            facing=1, scale=SCALE, seated=False, lean_deg=-1.0, walk_phase=walk_ph + 1.4, walk_blend=1.0,
            mouth_open=mk, mouth_vowel=vk, eye_dx=-1.4,
            rim_col=m["rim"], light_dir_x=-0.5, ambient_tint=m["sky_mid"], ambient_mix=0.10, custom_preset=_CHAR_R)

    cse.render_lit_actor(surf, W, H, _dr, key_rgb=m["rim"], shadow_rgb=m["shadow"], light_dir=-0.6, shade=0.10)
    cse.render_lit_actor(surf, W, H, _dl, key_rgb=m["rim"], shadow_rgb=m["shadow"], light_dir=0.6, shade=0.10)
    wb.draw_weather_atmosphere(ctx, W, H, GY, t=t, weather=sc.get("weather", "rain"), count=18)
    # v16.7.0 3-Plane Depth: blurred foreground pedestrians walking close past the camera!
    we.draw_foreground_depth_passersby(
        surf, W, H, t,
        pass_windows=[
            (t0 + 4.4, 1.55, -1, (0.12, 0.15, 0.24), (0.94, 0.54, 0.28)),
            (t0 + 12.2, 1.60, 1, (0.18, 0.14, 0.22), (0.34, 0.78, 0.90)),
        ],
        blur_sigma=11.5,
    )
    cse.draw_cinematic_depth_vignette(ctx, W, H, m["shadow"], strength=0.18)

    if ln:
        pop = min(1.0, (t - ln["t0"]) / 0.18)
        rev = mle.get_synced_word_reveal(ln, t)
        is_left = (ln["sp"] == _LEFT_ID)
        sp_sx = x_l if is_left else x_r
        bx_c, by_c, tside = csw.compute_intimate_bubble_pos(W, sp_sx, GY - 275.0, is_left_speaker=is_left, placement="top", max_bubble_w=335.0)
        col = (0.36, 0.78, 0.98) if is_left else (0.28, 0.90, 0.72)
        rig.draw_wordpop_bubble(ctx, W, bx_c, by_c, ln["text"], col, pop, rev,
            highlight_words=ln.get("hl", []), active_amp=(ma if is_left else mk),
            mood=ln.get("mood", "calm"), t=t, speaker_screen_x=sp_sx, tail_side=tside, max_bubble_w=335.0, avoid_faces=True, reveal_smooth=mle.get_synced_word_reveal_smooth(ln, t))

    if show_watermark:
        rig.draw_centered_watermark(ctx, W, H)
    return surf, None


def _render_standing_confrontation_surf(sc: dict, t: float, fi: int, show_dialogue=True, show_watermark=True):
    """v16.7.0 Standing Two-Shot Confrontation at Train Platform / Open Space with physical setdown of the heavy metaphor stack!"""
    W, H, GY = int(_CFG["width"]), int(_CFG["height"]), float(_CFG["ground_y"])
    SCALE = ad.STYLE_DNA_LOCK["default_char_scale"]
    t0, t1 = float(sc["t0"]), float(sc["t1"])
    u_s = max(0.0, min(1.0, (t - t0) / max(0.5, t1 - t0)))
    z = 1.02 + 0.08 * (u_s * u_s * (3.0 - 2.0 * u_s))

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    m = wb.draw_mood_sky(ctx, W, H, mood=sc.get("mood", "rainy_dusk"), horizon_frac=0.72)
    ctx.save()
    ctx.translate(W * 0.5, GY - 180.0); ctx.scale(z, z); ctx.translate(-W * 0.5, -(GY - 180.0))
    wb.draw_outdoor_composition(ctx, W, H, GY - 30.0, comp=sc.get("world", "train_station_platform"), cam_x=0.0, t=t, mood_dict=m)
    _draw_set_props(ctx, sc, t)
    we.draw_passing_commuter_train(ctx, W, GY, t)
    cse.draw_perspective_floor_texture(ctx, W, H, GY - 30.0, style="office_tile", cam_x=0.0)
    if sc.get("weather") == "rain":
        we.draw_rain_puddle_reflections(ctx, W, GY, t, cam_x=0.0)
    we.draw_living_crowd(ctx, W, H, GY, t, rig, ad, m, kind="station_commuters", cam_x=0.0, hero_scale=SCALE)
    ctx.set_source_rgba(m["sky_mid"][0], m["sky_mid"][1], m["sky_mid"][2], 0.14)
    ctx.rectangle(0, GY - 340, W, 340); ctx.fill()
    ctx.restore()

    ln = _active_line(t) if show_dialogue else None
    ma = float(_ENV_L[fi]) if show_dialogue else 0.0
    mk = float(_ENV_R[fi]) if show_dialogue else 0.0
    va = int(_VOW_L[fi]) if show_dialogue else 0
    vk = int(_VOW_R[fi]) if show_dialogue else 0

    drop_t = float(sc.get("drop_stack_at", t0 + 9.0))
    drop_u = max(0.0, min(1.0, (t - drop_t) / 0.85))
    drop_e = drop_u * drop_u * (3.0 - 2.0 * drop_u)
    stack_items = sc.get("stack_items", [])

    x_l, x_r = 225.0, 505.0
    pa, ea, pk, ek, _ = _eval_declarative_acting(t)
    sp_win = sc.get("spark_window")

    def _dl(actx):
        actx.save(); actx.translate(W * 0.5, GY - 180.0); actx.scale(z, z); actx.translate(-W * 0.5, -(GY - 180.0))
        arms_l = cse.interp_arm_angles((0.78, -1.25, 0.65, -1.18), (0.35, -0.25, 0.30, -0.20), drop_e, talk_amp=ma, t=t)
        rig.draw_studio_character(actx, x_l, GY, "scholar", "neutral", ea, t, (t * 92 / 60.0) % 1.0,
            facing=1, scale=SCALE, seated=False, lean_deg=pa["lean_deg"] * (1.0 - 0.6 * drop_e),
            arm_angles=arms_l, mouth_open=ma, mouth_vowel=va,
            rim_col=m["rim"], light_dir_x=0.6, ambient_tint=m["sky_mid"], ambient_mix=0.10, custom_preset=_CHAR_L)
        _draw_metaphor_box_stack(actx, x_l + 82.0, GY - 128.0, stack_items, t, drop_u=drop_e, scale=0.95)
        if sp_win and sp_win[0] <= t <= sp_win[1]:
            anc = cse.get_studio_character_anchors(x_l, GY, SCALE, facing=1, seated=False, lean_deg=pa["lean_deg"], arm_angles=arms_l)
            cse.draw_emotion_micro_fx(actx, anc, SCALE, "spark_realization", t=t, facing=1)
        actx.restore()

    def _dr(actx):
        actx.save(); actx.translate(W * 0.5, GY - 180.0); actx.scale(z, z); actx.translate(-W * 0.5, -(GY - 180.0))
        arms_r = cse.interp_arm_angles((0.65, -0.55, 0.55, -0.45), (0.45, -0.65, 0.35, -0.55), min(1.0, u_s * 1.5), talk_amp=mk, t=t)
        rig.draw_studio_character(actx, x_r, GY, "mentor", "neutral", ek, t, (t * 92 / 60.0) % 1.0,
            facing=-1, scale=SCALE, seated=False, lean_deg=pk["lean_deg"],
            arm_angles=arms_r, mouth_open=mk, mouth_vowel=vk,
            rim_col=m["rim"], light_dir_x=-0.6, ambient_tint=m["sky_mid"], ambient_mix=0.10, custom_preset=_CHAR_R)
        actx.restore()

    cse.render_lit_actor(surf, W, H, _dl, key_rgb=m["rim"], shadow_rgb=m["shadow"], light_dir=0.7, shade=0.11)
    cse.render_lit_actor(surf, W, H, _dr, key_rgb=m["rim"], shadow_rgb=m["shadow"], light_dir=-0.7, shade=0.11)

    for sw in sc.get("spotlight_windows", []):
        st0, st1, side, strength = float(sw[0]), float(sw[1]), sw[2], float(sw[3])
        if st0 <= t <= st1:
            u_sp = math.sin(math.pi * (t - st0) / max(0.1, st1 - st0))
            sx = x_l if side == "left" else x_r
            cse.draw_atmospheric_spotlight(ctx, W, H, sx, GY - 210.0, radius=320.0, tint_rgb=(1.0, 0.88, 0.62), strength=strength * u_sp)

    wb.draw_weather_atmosphere(ctx, W, H, GY, t=t, weather=sc.get("weather", "rain"), count=20)
    we.draw_foreground_depth_passersby(
        surf, W, H, t,
        pass_windows=[(t0 + 7.2, 1.45, -1, (0.10, 0.13, 0.21), (0.88, 0.72, 0.36))],
        blur_sigma=11.0,
    )
    cse.draw_cinematic_depth_vignette(ctx, W, H, m["shadow"], strength=0.22)

    if ln:
        pop = min(1.0, (t - ln["t0"]) / 0.18)
        rev = mle.get_synced_word_reveal(ln, t)
        is_left = (ln["sp"] == _LEFT_ID)
        sp_sx = x_l if is_left else x_r
        bx_c, by_c, tside = csw.compute_intimate_bubble_pos(W, sp_sx, GY - 270.0, is_left_speaker=is_left, placement=ln.get("placement", "side"), max_bubble_w=320.0)
        col = (0.36, 0.78, 0.98) if is_left else ((0.98, 0.44, 0.48) if ln.get("mood") == "question" else (0.28, 0.90, 0.72))
        rig.draw_wordpop_bubble(ctx, W, bx_c, by_c, ln["text"], col, pop, rev,
            highlight_words=ln.get("hl", []), active_amp=(ma if is_left else mk),
            mood=ln.get("mood", "calm"), t=t, speaker_screen_x=sp_sx + (18 if is_left else -18), tail_side=tside, max_bubble_w=320.0, avoid_faces=True, reveal_smooth=mle.get_synced_word_reveal_smooth(ln, t))

    if show_watermark:
        rig.draw_centered_watermark(ctx, W, H)
    return surf, None


def _render_light_walk_catharsis_surf(sc: dict, t: float, fi: int, show_dialogue=True, show_cta=True, show_watermark=True):
    """v16.7.0 Unburdened Free Side-Walk Catharsis across Coastal Cliff / Open Horizon with Grand Pull-Back & Glassmorphic CTA!"""
    W, H, GY = int(_CFG["width"]), int(_CFG["height"]), float(_CFG["ground_y"])
    SCALE = ad.STYLE_DNA_LOCK["default_char_scale"]
    t0 = float(sc["t0"])
    end_t0 = float(sc.get("ending_t0", t0 + 9.0))
    loop_start = float(_CFG.get("loop_wipe_start", float(_CFG["duration"]) - 1.50))

    ed = csw.eval_dramatic_ending(sc.get("ending_style", "grand_pull_back"), t, t_start=end_t0, t_end=loop_start, zoom_base=1.06)
    z_d, y_shift, vig_boost = ed["zoom"], ed["pan_y"], ed["vignette_boost"]

    speed_s3 = float(sc.get("walk_speed", 92.0))
    cam_x = (t - t0) * speed_s3
    # v16.7.0 Exact Zero-Slip Stride Physics: feet match ground pavers 1:1!
    walk_ph = wop.compute_exact_walk_phase(cam_x, SCALE)
    anchor_y = GY - 170.0 + y_shift

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    m = wb.draw_mood_sky(ctx, W, H, mood=sc.get("mood", "golden_hour"), horizon_frac=0.72)

    ctx.save()
    ctx.translate(W * 0.5, anchor_y); ctx.scale(z_d, z_d); ctx.translate(-W * 0.5, -anchor_y)
    wb.draw_kurzgesagt_celestial(ctx, 520, 390, r=54, kind="dawn_sun", t=t)
    wb.draw_outdoor_composition(ctx, W, H, GY - 34.0, comp=sc.get("world", "coastal_cliff_lighthouse"), cam_x=cam_x * 0.35, t=t, mood_dict=m)
    _draw_set_props(ctx, sc, t)
    we.draw_background_extras(ctx, W, H, GY - 34.0, t=t, kind="distant_boat_and_birds", tint_rgb=(0.20, 0.24, 0.36), alpha=0.65)
    # Extended coastal boardwalk promenade starting at GY - 34 with crisp scrolling planks synced 1:1 with cam_x!
    cse.draw_perspective_floor_texture(ctx, W, H, GY - 34.0, style="hardwood", cam_x=cam_x)
    # Subtle scrolling boardwalk plank joints so forward stride contact is 100% visually grounded
    ctx.set_source_rgba(0.14, 0.10, 0.14, 0.24)
    ctx.set_line_width(2.0)
    step_w = 88.0
    off_x = -(cam_x % step_w)
    px_j = off_x - step_w
    while px_j < W + step_w:
        ctx.move_to(px_j, GY - 34.0); ctx.line_to(px_j - 42.0, H); ctx.stroke()
        px_j += step_w
    we.draw_living_crowd(ctx, W, H, GY, t, rig, ad, m, kind="coastal_strollers", cam_x=cam_x, hero_scale=SCALE)
    ctx.restore()

    ln = _active_line(t) if show_dialogue else None
    ma = float(_ENV_L[fi]) if show_dialogue else 0.0
    mk = float(_ENV_R[fi]) if show_dialogue else 0.0
    va = int(_VOW_L[fi]) if show_dialogue else 0
    vk = int(_VOW_R[fi]) if show_dialogue else 0

    x_l, x_r = 285.0, 445.0
    def _dl(actx):
        actx.save(); actx.translate(W * 0.5, anchor_y); actx.scale(z_d, z_d); actx.translate(-W * 0.5, -anchor_y)
        rig.draw_studio_character(actx, x_l, GY + 14.0, "scholar", "walk", "happy", t, (t * 92 / 60.0) % 1.0,
            facing=1, scale=SCALE, seated=False, lean_deg=-1.5, walk_phase=walk_ph, walk_blend=1.0,
            mouth_open=ma, mouth_vowel=va, wind_gust=_WIND_RIG.sample(t),
            rim_col=m["rim"], light_dir_x=0.6, ambient_tint=m["sky_mid"], ambient_mix=0.08, custom_preset=_CHAR_L)
        actx.restore()

    def _dr(actx):
        actx.save(); actx.translate(W * 0.5, anchor_y); actx.scale(z_d, z_d); actx.translate(-W * 0.5, -anchor_y)
        rig.draw_studio_character(actx, x_r, GY + 14.0, "mentor", "walk", "warm", t, (t * 92 / 60.0) % 1.0,
            facing=1, scale=SCALE, seated=False, lean_deg=0.0, walk_phase=walk_ph + 1.1, walk_blend=1.0,
            mouth_open=mk, mouth_vowel=vk, wind_gust=_WIND_RIG.sample(t),
            rim_col=m["rim"], light_dir_x=0.5, ambient_tint=m["sky_mid"], ambient_mix=0.08, custom_preset=_CHAR_R)
        actx.restore()

    cse.render_lit_actor(surf, W, H, _dr, key_rgb=m["rim"], shadow_rgb=m["shadow"], light_dir=0.5, shade=0.09)
    cse.render_lit_actor(surf, W, H, _dl, key_rgb=m["rim"], shadow_rgb=m["shadow"], light_dir=0.6, shade=0.09)

    ctx.save()
    ctx.translate(W * 0.5, anchor_y); ctx.scale(z_d, z_d); ctx.translate(-W * 0.5, -anchor_y)
    csw.draw_wind_ribbons(ctx, W, H, GY, t, _WIND_RIG.sample(t), tint_rgb=(1.0, 0.97, 0.88), alpha=0.48, count=5)
    wb.draw_weather_atmosphere(ctx, W, H, GY, t=t, weather="sun_motes", count=20)
    ctx.restore()
    cse.draw_cinematic_depth_vignette(ctx, W, H, m["shadow"], strength=0.14 + vig_boost)

    if ln and t < end_t0 + 0.3:
        pop = min(1.0, (t - ln["t0"]) / 0.18)
        rev = mle.get_synced_word_reveal(ln, t)
        is_left = (ln["sp"] == _LEFT_ID)
        sp_sx = W * 0.5 + ((x_l if is_left else x_r) - W * 0.5) * z_d
        bx_c, by_c, tside = csw.compute_intimate_bubble_pos(W, sp_sx, GY - 275.0, is_left_speaker=is_left, placement="top", max_bubble_w=340.0)
        col = (1.0, 0.84, 0.44) if is_left else (0.28, 0.90, 0.72)
        rig.draw_wordpop_bubble(ctx, W, bx_c, by_c, ln["text"], col, pop, rev,
            highlight_words=ln.get("hl", []), active_amp=(ma if is_left else mk),
            mood=("calm" if is_left else "happy"), t=t, speaker_screen_x=sp_sx, tail_side=tside, max_bubble_w=340.0, avoid_faces=True, reveal_smooth=mle.get_synced_word_reveal_smooth(ln, t))

    cta = sc.get("cta")
    if show_cta and cta and t >= float(cta.get("t_start", 43.2)):
        a_cta = wop.eval_hud_pre_transition_fade(t, float(cta.get("t_start", 43.2)), loop_start, fade_in_s=0.50, fade_out_s=0.55)
        opts = [(o[0], o[1], tuple(o[2])) for o in cta.get("options", [])]
        cse.draw_cinema_cta_card(
            ctx, W, H, headline=cta.get("headline", "WHAT WOULD YOU DO?"), options=opts,
            eyebrow=cta.get("eyebrow", "REFLECTION"), brand=cta.get("brand", "@pyxislearn"),
            alpha=a_cta, t=t, accent_rgb=(1.0, 0.84, 0.46), y_top=142.0,
        )

    if show_watermark:
        rig.draw_centered_watermark(ctx, W, H)
    return surf, None


def _draw_set_props(ctx, sc: dict, t: float):
    """scene.set_props: world-space set dressing behind the characters, e.g.
    {"name": "prop.potted_monstera" | "vehicle.motor_scooter" | "food.bakso_bowl", "x": 600, "y": 980, "scale": 0.8}
    or a background extra doing a daily action: {"name": "cast.mom_busy", "action": "sweep_floor", "x": 620, "y": 965}.
    Ground items anchor at (x, y) = contact point."""
    items = sc.get("set_props")
    if not items:
        return
    import catalog
    for it in items:
        catalog.draw_set_item(ctx, it, t, rig_module=rig)


def _render_scene_surf(sc: dict, t: float, fi: int, show_dialogue=True, show_cta=True, show_edge_anchor=True, show_watermark=True):
    """Scene render + optional declarative library layers from story.json (absent fields = identical output):
    scene.camera_moves: [{"name": "slow_push_in", "t0": 3.0, "dur": 2.0, "params": {...}}] (camera_moves.py, whole frame)
    scene.fx_cues:      [{"name": "dust_puff", "t0": 5.2, "dur": 0.8, "x": 360, "y": 900, ...}] (fx_library.py, screen space)"""
    moves, fx_cues, ui_cues = sc.get("camera_moves"), sc.get("fx_cues"), sc.get("ui_cues")
    if not moves and not fx_cues and not ui_cues:
        return _render_scene_surf_base(sc, t, fi, show_dialogue, show_cta, show_edge_anchor, show_watermark)
    surf, cam = _render_scene_surf_base(sc, t, fi, show_dialogue, show_cta, show_edge_anchor, show_watermark=False)
    W, H = surf.get_width(), surf.get_height()
    if moves:
        import camera_moves as cmv
        cm = cmv.compose_moves([(m["name"], float(m["t0"]), float(m.get("dur", 1.5)), m.get("params", {})) for m in moves], t)
        cm["zoom"] = max(1.0, float(cm.get("zoom", 1.0)))  # never reveal the canvas edge
        moved = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        mctx = cairo.Context(moved)
        cmv.apply_camera_move(mctx, W, H, cm)
        mctx.set_source_surface(surf, 0, 0)
        mctx.paint()
        surf = moved
    ctx = cairo.Context(surf)
    if fx_cues:
        import fx_library as fxl
        for cue in fx_cues:
            extra = {k: v for k, v in cue.items() if k not in ("name", "t0", "dur", "x", "y")}
            fxl.spawn_fx(ctx, cue["name"], float(cue.get("x", W * 0.5)), float(cue.get("y", H * 0.5)), t,
                         float(cue["t0"]), float(cue.get("dur", 1.0)), **extra)
    if ui_cues:
        # scene.ui_cues: [{"name": "ui.chat_thread", "t0": 4.0, "dur": 3.0, "x": 360, "y": 640, ...}] (ui_widget_library.py)
        import ui_widget_library as uil
        for cue in ui_cues:
            extra = {k: v for k, v in cue.items() if k not in ("name", "t0", "dur", "x", "y")}
            uil.spawn_ui(ctx, cue["name"], float(cue.get("x", W * 0.5)), float(cue.get("y", H * 0.5)), t,
                         float(cue["t0"]), float(cue.get("dur", 2.0)), **extra)
    if show_watermark:
        rig.draw_centered_watermark(ctx, W, H)
    return surf, cam


def _render_scene_surf_base(sc: dict, t: float, fi: int, show_dialogue=True, show_cta=True, show_edge_anchor=True, show_watermark=True):
    rig.qa_ledger_reset(True)  # faces recorded during this scene let bubbles steer clear of them
    stype = sc.get("type", "indoor_conversation")
    if stype in ("indoor_conversation", "outdoor_conversation"):
        return _render_conversation_surf(sc, t, fi, show_dialogue=show_dialogue, show_watermark=show_watermark)
    if stype == "macro_phone_insert":
        return _render_phone_macro_surf(sc, t)
    if stype == "walking_metaphor_track":
        return _render_walking_metaphor_surf(sc, t, fi, show_dialogue=show_dialogue, show_watermark=show_watermark)
    if stype == "standing_confrontation":
        return _render_standing_confrontation_surf(sc, t, fi, show_dialogue=show_dialogue, show_watermark=show_watermark)
    if stype == "light_walk_catharsis":
        return _render_light_walk_catharsis_surf(sc, t, fi, show_dialogue=show_dialogue, show_cta=show_cta, show_watermark=show_watermark)
    if stype == "rear_horizon_two_shot":
        return _render_rear_horizon_surf(sc, t, fi, show_dialogue=show_dialogue, show_cta=show_cta, show_edge_anchor=show_edge_anchor, show_watermark=show_watermark)
    return _render_conversation_surf(sc, t, fi, show_dialogue=show_dialogue, show_watermark=show_watermark)


def render_frame_bgr(fi: int):
    W, H = int(_CFG["width"]), int(_CFG["height"])
    fps = float(_CFG.get("fps", 60))
    dur = float(_CFG.get("duration", 46.0))
    loop_start = float(_CFG.get("loop_wipe_start", dur - 1.45))
    t = fi / fps
    scenes = _get_scenes(_CFG)

    # Seamless loop return to Frame 0 during final calm pan wipe (with world-space handoff & single top watermark!)
    if t >= loop_start and _FRAME0_BGR is not None:
        u = min(1.0, (t - loop_start) / max(0.08, (dur - 0.08) - loop_start))
        last_sc = scenes[-1]
        s_end, _ = _render_scene_surf(last_sc, t, fi, show_edge_anchor=False, show_watermark=False)
        bgr_end = cse.surf_to_bgr(s_end, W, H)
        lt = _CFG.get("loop_transition", {"kind": "lamppost_pan_wipe"})
        kwargs = {k: (tuple(v) if isinstance(v, list) else v) for k, v in lt.items() if k != "kind"}
        if lt.get("kind") == "lamppost_pan_wipe" and last_sc.get("edge_anchor"):
            ea = last_sc["edge_anchor"]
            ed_end = csw.eval_dramatic_ending(last_sc.get("ending_style", "intimate_push_in"), loop_start, float(last_sc.get("ending_t0", 39.8)), loop_start, zoom_base=1.05)
            world_x = W + 156.0 * 0.5 - float(ea.get("reveal_px", 46.0))
            proj = wop.project_foreground_object(
                world_x, W, W * 0.5, ed_end["zoom"],
                depth_parallax=float(ea.get("depth_parallax", 1.32)),
                base_blur=float(ea.get("blur_sigma", 4.5)), blur_zoom_gain=18.0,
            )
            kwargs["start_x"] = proj["screen_x"]
            kwargs["blur_sigma"] = proj["blur_sigma"]
            kwargs["pole_scale"] = proj["scale"]
        out_bgr = ct.apply_cinema_transition(bgr_end, _FRAME0_BGR, u, kind=lt.get("kind", "lamppost_pan_wipe"), **kwargs)
        # Composite single clean stationary watermark on top so it never duplicates during pan!
        bgra = cv2.cvtColor(out_bgr, cv2.COLOR_BGR2BGRA)
        wsurf = cairo.ImageSurface.create_for_data(bgra, cairo.FORMAT_ARGB32, W, H)
        wctx = cairo.Context(wsurf)
        rig.draw_centered_watermark(wctx, W, H)
        wsurf.flush()
        return cv2.cvtColor(bgra, cv2.COLOR_BGRA2BGR)

    # Active scene lookup & automatic inter-scene transition blending
    for idx, sc in enumerate(scenes):
        t0, t1 = float(sc["t0"]), float(sc["t1"])
        tr = sc.get("transition_in")
        tr_dur = float(tr.get("dur", 0.5)) if tr and idx > 0 else 0.0
        if idx > 0 and tr and (t0 <= t < t0 + tr_dur):
            u = (t - t0) / max(0.05, tr_dur)
            s_prev, _ = _render_scene_surf(scenes[idx - 1], t, fi)
            s_curr, _ = _render_scene_surf(sc, t, fi)
            bgr_a = cse.surf_to_bgr(s_prev, W, H)
            bgr_b = cse.surf_to_bgr(s_curr, W, H)
            kind = tr.get("kind", "warm_light_leak")
            if kind == "warm_light_leak":
                return cse.transition_warm_light_leak(bgr_a, bgr_b, u)
            return ct.apply_cinema_transition(bgr_a, bgr_b, u, kind=kind)
        if t0 <= t < t1 or idx == len(scenes) - 1:
            surf, cam = _render_scene_surf(sc, t, fi)
            bgr = cse.surf_to_bgr(surf, W, H)
            if cam is not None and sc.get("type") in ("indoor_conversation", "outdoor_conversation"):
                cam_prev = _CAM_FN(max(0.0, t - 1.0 / fps), handheld_px=0.65)
                vx = (cam["fx"] - cam_prev["fx"]) * cam["zoom"]
                if abs(vx) > 3.0:
                    bgr = cse.apply_directional_motion_blur(bgr, -vx, 0.0, strength=0.42)
            return bgr
    return _FRAME0_BGR.copy()


def audit_face_bubble_overlap(story_path: str, samples_per_line: int = 4, pad_px: float = 4.0) -> dict:
    """Full face-vs-bubble bbox detector: renders (in memory only) several frames per dialogue line with the
    rig QA ledger on, and reports any speech bubble overlapping any character face."""
    import tempfile
    sp = Path(story_path).resolve()
    with open(sp, "r", encoding="utf-8") as f:
        story = json.load(f)
    fps = int(story.get("fps", 60))
    dur = float(story.get("duration", 46.0))
    total_frames = int(round(dur * fps))
    ch = story.get("characters", {})
    left_id = ch.get("left", {}).get("id", "aria")
    right_id = ch.get("right", {}).get("id", "kai")
    hits, checked = [], 0
    with tempfile.TemporaryDirectory(prefix="pyxis_fb_") as td:
        tdp = Path(td)
        synced = build_audio_and_sync(story, sp, str(tdp / "qa_audio.wav"), tdp)
        env_l = synced["envelopes"].get(left_id, np.zeros(total_frames))
        env_r = synced["envelopes"].get(right_id, np.zeros(total_frames))
        vow_l = synced["vowels"].get(left_id, np.zeros(total_frames, dtype=int))
        vow_r = synced["vowels"].get(right_id, np.zeros(total_frames, dtype=int))
        worker_init(story, env_l, env_r, vow_l, vow_r, synced["lines"])
        try:
            for ln in synced["lines"]:
                t0, t1 = float(ln["t0"]), float(ln.get("t1", ln["t0"] + 2.0))
                for k in range(samples_per_line):
                    t = t0 + 0.2 + (t1 - t0 - 0.2) * (k + 0.5) / samples_per_line
                    fi = min(total_frames - 1, int(round(t * fps)))
                    rig.qa_ledger_reset(True)
                    render_frame_bgr(fi)
                    items = [it for it in rig.QA_LEDGER["items"] if it["box"] is not None]
                    faces = [it for it in items if it["kind"] == "face"]
                    for b in (it for it in items if it["kind"] == "bubble"):
                        checked += 1
                        bx0, by0, bx1, by1 = b["box"]
                        for fc in faces:
                            fx0, fy0, fx1, fy1 = fc["box"]
                            if bx0 < fx1 + pad_px and fx0 - pad_px < bx1 and by0 < fy1 + pad_px and fy0 - pad_px < by1:
                                hits.append({"t": round(t, 2), "face": fc["id"], "text": ln.get("text", "")[:40]})
        finally:
            rig.qa_ledger_reset(False)
    return {"passed": not hits, "bubbles_checked": checked, "collisions": hits}


def run_living_world(story_path: str, out_dir: str, preflight_path: str | None = None) -> dict:
    sp = Path(story_path).resolve()
    with open(sp, "r", encoding="utf-8") as f:
        story = json.load(f)

    out_p = Path(out_dir).resolve()
    out_p.mkdir(parents=True, exist_ok=True)
    slug = story.get("slug", sp.stem)
    W, H = int(story.get("width", 720)), int(story.get("height", 1280))
    fps = int(story.get("fps", 60))
    dur = float(story.get("duration", 46.0))
    total_frames = int(round(dur * fps))

    ch = story.get("characters", {})
    left_id = ch.get("left", {}).get("id", "aria")
    right_id = ch.get("right", {}).get("id", "kai")

    audio_wav = str(out_p / f"{slug}_master_audio.wav")
    out_mp4 = str(out_p / f"{slug}.mp4")
    out_cover = str(out_p / f"{slug}_cover.jpg")

    synced = build_audio_and_sync(story, sp, audio_wav, out_p)
    env_l = synced["envelopes"].get(left_id, np.zeros(total_frames))
    env_r = synced["envelopes"].get(right_id, np.zeros(total_frames))
    vow_l = synced["vowels"].get(left_id, np.zeros(total_frames, dtype=int))
    vow_r = synced["vowels"].get(right_id, np.zeros(total_frames, dtype=int))

    _ = vql.PLATFORM_UI_SAFE_ZONE
    _ = baf.eval_follow_through(0.5, 0.2)

    if preflight_path:
        worker_init(story, env_l, env_r, vow_l, vow_r, synced["lines"])
        stamps = [(10.2, "1. DIALOG + SIDE BUBBLE"), (20.4, "2. SPOTLIGHT BEAT"), (43.3, "3. ENDING + CTA"), (dur - 0.75, "4. CALM LAMPPOST PAN")]
        panels = []
        for t, lbl in stamps:
            fi = min(total_frames - 1, int(round(t * fps)))
            sm = cv2.resize(render_frame_bgr(fi), (360, 640), interpolation=cv2.INTER_AREA)
            cv2.rectangle(sm, (0, 0), (360, 34), (18, 22, 34), -1)
            cv2.putText(sm, lbl, (10, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255, 224, 130), 1, cv2.LINE_AA)
            panels.append(sm)
        grid = np.vstack([np.hstack([panels[0], panels[1]]), np.hstack([panels[2], panels[3]])])
        cv2.imwrite(preflight_path, grid)
        return {"preflight": preflight_path, "audio_wav": audio_wav}

    cse.render_parallel_mp4(
        worker_init_fn=worker_init,
        worker_render_fn=render_frame_bgr,
        total_frames=total_frames,
        out_mp4=out_mp4,
        audio_wav=audio_wav,
        W=W, H=H, fps=fps, input_format="bgr",
        initargs=(story, env_l, env_r, vow_l, vow_r, synced["lines"]),
    )

    worker_init(story, env_l, env_r, vow_l, vow_r, synced["lines"])
    cov_t = float(story.get("cover_time", dur - 2.7))
    last_sc = _get_scenes(story)[-1]
    cov_surf, _ = _render_scene_surf(last_sc, cov_t, min(total_frames - 1, int(cov_t * fps)), show_dialogue=False, show_cta=False, show_edge_anchor=False)
    cover_rgb = cse.surf_to_rgb(cov_surf, W, H)
    cse.render_clean_cover(
        cover_rgb,
        story.get("title", "PYXISLEARN"),
        story.get("subtitle", "@pyxislearn"),
        out_cover,
        eyebrow=story.get("cover_eyebrow", "PYXISLEARN  •  SHORT FILM"),
    )
    return {"mp4": out_mp4, "cover": out_cover, "audio_wav": audio_wav}


def main():
    ap = argparse.ArgumentParser(description="PyxisMetafora v17.0.0 Universal Data-Driven Living-World Renderer")
    ap.add_argument("story", help="Path to story.json")
    ap.add_argument("--out-dir", default="out", help="Output directory")
    ap.add_argument("--preflight", default=None, help="Optional 4-panel preflight PNG path")
    args = ap.parse_args()
    res = run_living_world(args.story, args.out_dir, args.preflight)
    print("DONE:", res)


if __name__ == "__main__":
    main()
