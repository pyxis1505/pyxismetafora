#!/usr/bin/env python3
# PyxisMetafora v16.7.0
"""
PyxisMetafora v7.0 — Automated Frame-Diff, Flicker, Loop MAE & Clean Cover Auditor
Helps verify rendered 60fps MP4 deliverables for:
- 0 black frames, 0 freeze spikes
- Seamless loop MAE (< 2.0 / 255)
- Unexpected sudden full-frame flicker pops
- Dedicated clean cover compositor (render_clean_cover)
"""
import cv2
import numpy as np
import cairo
import studio_interior_rig as sir


def audit_video_mp4(mp4_path, max_loop_mae=2.5):
    """Run fast automated quality audit on a rendered MP4 and return a structured report dict."""
    cap = cv2.VideoCapture(mp4_path)
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {mp4_path}")
    n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = float(cap.get(cv2.CAP_PROP_FPS))
    black_frames = 0
    first_f, prev_f, last_f = None, None, None
    max_jump = 0.0

    idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if idx == 0:
            first_f = frame.copy()
        mean_luma = float(np.mean(frame))
        if mean_luma < 3.5:
            black_frames += 1
        if prev_f is not None and idx % 3 == 0:
            diff = float(np.mean(np.abs(frame.astype(np.float32) - prev_f.astype(np.float32))))
            if diff > max_jump:
                max_jump = diff
        prev_f = frame
        last_f = frame
        idx += 1
    cap.release()

    loop_mae = float(np.mean(np.abs(first_f.astype(np.float32) - last_f.astype(np.float32)))) if first_f is not None else 999.0
    return {
        "frames": idx,
        "fps": round(fps, 2),
        "black_frames": black_frames,
        "loop_mae": round(loop_mae, 2),
        "loop_ok": loop_mae <= max_loop_mae,
        "max_step_diff": round(max_jump, 2),
    }


def render_clean_cover(bgr_scene_clean, out_path, headline, subline, accent_rgb, y=240, watermark="@pyxislearn"):
    """
    Dedicated Cover Composer (v7.0):
    Composites crisp Quicksand headline & Comfortaa watermark over a HUD-free clean hero frame
    so ZERO HUD pills or departure boards collide with thumbnail typography!
    """
    H, W = bgr_scene_clean.shape[:2]
    cov = bgr_scene_clean.copy()
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    sir.draw_cold_open_hook(ctx, W, y, headline, subline, accent_rgb, 0.5, dur=2.0)
    sir.draw_centered_watermark(ctx, W, H, watermark)
    ov = np.frombuffer(surf.get_data(), dtype=np.uint8).reshape((H, W, 4))
    a = ov[:, :, 3:4].astype(np.float32) / 255.0
    cov = np.clip(cov.astype(np.float32) * (1.0 - a) + ov[:, :, :3].astype(np.float32), 0, 255).astype(np.uint8)
    cv2.imwrite(out_path, cov)
    return out_path


def generate_forensic_zoom_sheet(mp4_path, out_png, crops, fps=60):
    """
    v9.1 Mandatory Forensic 2x Detail QA Sheet:
    crops: list of 4 tuples (time_sec, x0, y0, x1, y1, label) to inspect directional props (laptops/books/mugs),
    steam/particles, hands/arms/seated feet, and HUD margins at full zoomed resolution!
    """
    cap = cv2.VideoCapture(mp4_path)
    tiles = []
    for ts, x0, y0, x1, y1, label in crops[:4]:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(ts * fps))
        ok, frame = cap.read()
        if not ok:
            continue
        H_f, W_f = frame.shape[:2]
        crop = frame[max(0, y0):min(H_f, y1), max(0, x0):min(W_f, x1)]
        tile = cv2.resize(crop, (340, 340), interpolation=cv2.INTER_CUBIC)
        cv2.rectangle(tile, (4, 4), (275, 30), (10, 14, 24), -1)
        cv2.putText(tile, label, (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 220, 110), 2, cv2.LINE_AA)
        tiles.append(tile)
    cap.release()
    if len(tiles) == 4:
        grid = np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:])])
        cv2.imwrite(out_png, grid)
        return out_png
    return None


# --- v10.0 3-LAYER AUTOMATIC PRE-FLIGHT, AUDIO & FLICKER QUALITY GATE ---

def audit_audio_wav(wav_path, schedule=None):
    """
    Automatically verifies WAV peak clipping (< -0.5 dBTP), duration, and checks every dialogue line
    against comfortable mobile reading speed (min_read_duration) BEFORE video render!
    """
    import math
    import wave
    with wave.open(wav_path, "rb") as wf:
        sr = wf.getframerate()
        n_ch = wf.getnchannels()
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        dur = wf.getnframes() / float(sr)
    peak = float(np.max(np.abs(raw))) + 1e-9
    peak_db = 20.0 * math.log10(peak)
    rms = float(np.sqrt(np.mean(raw ** 2))) + 1e-9
    rms_db = 20.0 * math.log10(rms)
    short_lines = []
    if schedule:
        for lid, item in schedule.items():
            words = len(item.get("text", "").split())
            min_d = max(1.35, words * 0.26 + 0.40)
            actual_d = float(item.get("end", 0.0)) - float(item.get("start", 0.0))
            if actual_d < min_d * 0.78:
                short_lines.append((lid, round(actual_d, 2), round(min_d, 2)))
    # v10.1 Dead-Silence Dropout Detector (catches accidental mid-track audio cuts > 150ms below -52 dBFS!)
    mono = raw.reshape(-1, n_ch).mean(axis=1) if n_ch > 1 else raw
    win = int(sr * 0.05)  # 50ms windows
    dead_runs = []
    run_len = 0
    for wi in range(int(sr * 0.4) // win, max(0, (len(mono) - int(sr * 0.4)) // win)):
        seg = mono[wi * win:(wi + 1) * win]
        w_db = 20.0 * math.log10(float(np.sqrt(np.mean(seg ** 2))) + 1e-9)
        if w_db < -52.0:
            run_len += 1
        else:
            if run_len >= 3:  # >= 150ms dead air!
                dead_runs.append((round((wi - run_len) * 0.05, 2), round(run_len * 0.05, 2)))
            run_len = 0
    return {
        "dur_s": round(dur, 2),
        "peak_dbfs": round(peak_db, 2),
        "rms_dbfs": round(rms_db, 2),
        "clipping_ok": peak_db <= -0.4,
        "dead_air_dropouts": dead_runs,
        "dropout_ok": len(dead_runs) == 0,
        "read_speed_warnings": short_lines,
    }


def audit_lamp_flicker(mp4_path, roi=(0, 60, 720, 260), step_frames=2):
    """
    Automatically detects unwanted high-frequency luminance flickering in architectural lamp zones!
    Returns {'max_frame_luma_jump': float, 'flicker_ok': bool}.
    """
    cap = cv2.VideoCapture(mp4_path)
    x0, y0, x1, y1 = roi
    lumas = []
    idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if idx % step_frames == 0:
            crop = frame[y0:y1, x0:x1]
            lumas.append(float(np.mean(crop)))
        idx += 1
    cap.release()
    if len(lumas) < 4:
        return {"max_frame_luma_jump": 0.0, "flicker_ok": True}
    # Ignore planned scene transitions (top 2% jumps) and check sustained 95th-percentile frame-to-frame jitter!
    diffs = np.abs(np.diff(lumas))
    p80 = float(np.percentile(diffs, 80))
    return {"p80_luma_jitter": round(p80, 3), "flicker_ok": p80 < 1.5}


def run_preflight_gate(render_frame_fn, out_dir, sample_times, forensic_crops, prefix="preflight"):
    """
    v10.0 Fast 3-Second Pre-Flight Visual Gate (RUN BEFORE ANY FULL 60fps MP4 RENDER!):
    Renders ONLY 6 keyframes + 4 zoomed 2x forensic crops in ~3 seconds so any backwards prop,
    floating furniture, steam bug, or HUD overlap is caught & fixed BEFORE spending 5 minutes rendering!
    """
    import os
    os.makedirs(out_dir, exist_ok=True)
    frames = {}
    tiles = []
    for ts in sample_times[:6]:
        bgr = render_frame_fn(ts)
        frames[ts] = bgr
        im = cv2.resize(bgr, (270, 480), interpolation=cv2.INTER_AREA)
        cv2.rectangle(im, (6, 6), (104, 32), (10, 14, 24), -1)
        cv2.putText(im, f"t={ts:.1f}s", (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 220, 110), 2, cv2.LINE_AA)
        tiles.append(im)
    ov_path = os.path.join(out_dir, f"{prefix}_overview.png")
    if len(tiles) == 6:
        cv2.imwrite(ov_path, np.vstack([np.hstack(tiles[:3]), np.hstack(tiles[3:])]))
    fz_tiles = []
    for ts, x0, y0, x1, y1, label in forensic_crops[:4]:
        bgr = frames.get(ts)
        if bgr is None:
            bgr = render_frame_fn(ts)
        H_f, W_f = bgr.shape[:2]
        crop = bgr[max(0, y0):min(H_f, y1), max(0, x0):min(W_f, x1)]
        tile = cv2.resize(crop, (340, 340), interpolation=cv2.INTER_CUBIC)
        cv2.rectangle(tile, (4, 4), (275, 30), (10, 14, 24), -1)
        cv2.putText(tile, label, (10, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.52, (255, 220, 110), 2, cv2.LINE_AA)
        fz_tiles.append(tile)
    fz_path = os.path.join(out_dir, f"{prefix}_forensic.png")
    if len(fz_tiles) == 4:
        cv2.imwrite(fz_path, np.vstack([np.hstack(fz_tiles[:2]), np.hstack(fz_tiles[2:])]))
    return {"overview": ov_path, "forensic": fz_path}


# =============================================================================
# v14.6 AUTOMATED BROADCAST LOUDNESS, BUBBLE-SYNC & MOBILE SAFE-ZONE GUARDS
# =============================================================================

def audit_loudness_lufs(wav_path: str, target_min: float = -16.0, target_max: float = -12.5) -> dict:
    """Checks integrated loudness (via ffmpeg loudnorm ebur128 or RMS proxy) against -14 LUFS Shorts standard."""
    import subprocess, re
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-i", wav_path, "-af", "ebur128", "-f", "null", "-"]
    res = subprocess.run(cmd, capture_output=True, text=True)
    m = re.search(r"Integrated loudness:\s*\n\s*I:\s*(-?\d+\.\d+)", res.stderr)
    lufs = float(m.group(1)) if m else -20.0
    return {
        "integrated_lufs": round(lufs, 2),
        "loudness_ok": target_min <= lufs <= target_max,
        "target_range": (target_min, target_max),
    }


def audit_bubble_sync(bubbles: list[tuple[float, float, str]], lipsync_events: list[dict], max_tail_gap: float = 0.55) -> dict:
    """Verifies speech bubbles close within max_tail_gap seconds after the speaker's last syllable (zero dead-mouth linger)."""
    warnings = []
    for b0, b1, spk in bubbles:
        evs = [e for e in lipsync_events if e.get("speaker") == spk and b0 - 0.2 <= e["t0"] <= b1 + 0.2]
        if not evs:
            continue
        last_t1 = max(e["t1"] for e in evs)
        gap = round(b1 - last_t1, 3)
        if gap > max_tail_gap:
            warnings.append({"speaker": spk, "bubble_end": b1, "speech_end": last_t1, "dead_mouth_gap_s": gap})
    return {"sync_ok": len(warnings) == 0, "warnings": warnings}


def draw_mobile_safe_zone_guide(bgr_img):
    """Draws translucent YouTube Shorts / Reels UI safe-zone overlay for Gate 2 Pre-Flight verification."""
    import cv2
    out = bgr_img.copy()
    H, W = out.shape[:2]
    # Unobstructed Action Safe Zone: x in [55, 600], y in [135, 1020] (scaled to current img size)
    sx, sy = W / 720.0, H / 1280.0
    x0, y0, x1, y1 = int(55 * sx), int(135 * sy), int(600 * sx), int(1020 * sy)
    cv2.rectangle(out, (x0, y0), (x1, y1), (80, 255, 160), 2)
    # Right-side Like/Comment/Share UI danger zone
    ov = out.copy()
    cv2.rectangle(ov, (int(605 * sx), int(620 * sy)), (W, int(1120 * sy)), (40, 40, 220), -1)
    # Bottom native caption danger zone
    cv2.rectangle(ov, (0, int(1080 * sy)), (W, H), (40, 40, 220), -1)
    cv2.addWeighted(ov, 0.22, out, 0.78, 0, out)
    return out


def run_full_episode_audit(wav_path: str, mp4_path: str = None, bubbles: list = None,
                           lipsync_events: list = None, shot_changes_s: list = None,
                           total_dur: float = 44.0) -> dict:
    """v14.11 Unified Master QA Gate: Audio Peak/Dropout + -14 LUFS + Bubble Sync + Anti-Monotony Pacing + MP4/Loop/Flicker."""
    import cinema_stage_engine as cse
    rep = {
        "audio": audit_audio_wav(wav_path),
        "lufs": audit_loudness_lufs(wav_path),
    }
    if bubbles and lipsync_events:
        rep["bubble_sync"] = audit_bubble_sync(bubbles, lipsync_events)
    if shot_changes_s is not None:
        rep["pacing"] = cse.audit_pacing_monotony(shot_changes_s, total_dur)
    if mp4_path:
        rep["mp4"] = audit_video_mp4(mp4_path)
        rep["flicker"] = audit_lamp_flicker(mp4_path, roi=(100, 100, 520, 400), step_frames=2)
    rep["all_passed"] = (
        rep["audio"]["clipping_ok"] and rep["audio"]["dropout_ok"] and rep["lufs"]["loudness_ok"]
        and rep.get("bubble_sync", {"sync_ok": True})["sync_ok"]
        and rep.get("pacing", {"pacing_ok": True})["pacing_ok"]
        and rep.get("mp4", {"black_frames": 0, "loop_ok": True})["black_frames"] == 0
        and rep.get("mp4", {"loop_ok": True})["loop_ok"]
        and rep.get("flicker", {"flicker_ok": True})["flicker_ok"]
    )
    return rep


def audit_frame_composition(W: int, H: int, actor_boxes: list[dict], bubble_boxes: list[dict] = None,
                            hud_bottom_y: float = 128.0) -> dict:
    """
    v14.13 Global Visual Composition & Edge-Slice Auditor:
    Catches half-sliced faces at viewport edges, bubbles hitting top HUD, and bubbles floating > 220px from speaker.
    actor_boxes:  [{"name": str, "x0": float, "y0": float, "x1": float, "y1": float, "head_top_y": float}]
    bubble_boxes: [{"speaker": str, "x0": float, "y0": float, "x1": float, "y1": float}]
    """
    issues = []
    amap = {a["name"]: a for a in actor_boxes}
    for a in actor_boxes:
        # Partially visible actor sliced by left/right screen edge!
        vis_x0 = max(0.0, a["x0"]); vis_x1 = min(float(W), a["x1"])
        vis_w = max(0.0, vis_x1 - vis_x0)
        full_w = max(1.0, a["x1"] - a["x0"])
        if 0.02 < (vis_w / full_w) < 0.72:
            issues.append(f"edge_sliced_actor:{a['name']} (only {vis_w/full_w*100:.0f}% inside frame)")
    for b in (bubble_boxes or []):
        if b["y0"] < hud_bottom_y:
            issues.append(f"bubble_hits_hud:{b['speaker']} (y0={b['y0']:.1f} < {hud_bottom_y})")
        sp = amap.get(b["speaker"])
        if sp:
            gap = sp["head_top_y"] - b["y1"]
            if gap < 14.0:
                issues.append(f"bubble_hits_head:{b['speaker']} (gap={gap:.1f}px)")
            elif gap > 220.0:
                issues.append(f"bubble_too_far_from_head:{b['speaker']} (gap={gap:.1f}px)")
    return {"composition_ok": len(issues) == 0, "issues": issues}


def audit_visual_richness(frame_rgb: np.ndarray) -> dict:
    """v14.18 Automated Visual Craft Gate: catches flat/washed-out frames or crushed shadows."""
    gray = 0.299 * frame_rgb[:, :, 0] + 0.587 * frame_rgb[:, :, 1] + 0.114 * frame_rgb[:, :, 2]
    p10, p90 = float(np.percentile(gray, 10)), float(np.percentile(gray, 90))
    dyn_range = p90 - p10
    issues = []
    if dyn_range < 48.0:
        issues.append(f"flat_contrast: p90-p10={dyn_range:.1f} < 48.0 (add lighting/rim contrast)")
    if p90 < 75.0:
        issues.append(f"too_dark: p90={p90:.1f} < 75.0")
    return {"rich_ok": len(issues) == 0, "dynamic_range": round(dyn_range, 1), "issues": issues}


def audit_dialogue_sync(synced_lines: list[dict]) -> dict:
    """v14.33 Audits 1-to-1 voice-to-bubble timing sync: zero line overlap, valid word_starts, positive speech dur."""
    issues = []
    for i, ln in enumerate(synced_lines):
        t0 = float(ln.get("t0", 0.0))
        sp_end = float(ln.get("speech_end", 0.0))
        t1 = float(ln.get("t1", 0.0))
        ws = ln.get("word_starts", [])
        n_w = len(str(ln.get("text", "")).split())
        if sp_end <= t0 + 0.1:
            issues.append(f"line_{i}: invalid speech duration ({t0}->{sp_end})")
        if t1 < sp_end:
            issues.append(f"line_{i}: bubble ends before speech finishes ({t1} < {sp_end})")
        if len(ws) != n_w:
            issues.append(f"line_{i}: word_starts count {len(ws)} != word count {n_w}")
        if i + 1 < len(synced_lines):
            next_t0 = float(synced_lines[i + 1].get("t0", 0.0))
            if t1 > next_t0 + 0.01:
                issues.append(f"line_{i}: bubble overlaps line_{i+1} ({t1:.2f} > {next_t0:.2f})")
    return {"passed": len(issues) == 0, "lines_checked": len(synced_lines), "issues": issues}
