#!/usr/bin/env python3
"""
render_episode.py — PyxisMetafora v16.7.0 Single Unified Entry Point
Usage:
    python3 scripts/render_episode.py <story.json> [--out-dir out] [--preflight check.png]

Selects renderer automatically from the `"mode"` field in story.json:
  - "living_world" / "mini_drama" (DEFAULT MAIN MODE): Living-World Cinema Mini-Drama using latest real-voice/formant + music_composer + cinema_transitions + 16 micro-gestures + glassmorphic CTA.
  - "format_a" (equal plugin): Arena Competition Format A.
  - "format_b" (equal plugin): Parallel Split-Screen Contrast Format B.
  - "fusion"   (equal plugin): Living-World Fusion preset.

Outputs: MP4, Cover JPG, Upload Pack TXT, and raw numeric QA report (LUFS, true peak dBTP, black/freeze frames, loop MAE).
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
import cv2
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import render_living_world as rlw
import qa_auditor as qa
import seo_upload_pack as seo

MODE_REGISTRY = {
    "living_world": "living_world",
    "mini_drama": "living_world",
    "fusion": "living_world",
    "vertical_arena": "vertical_arena",
    "format_a": "vertical_arena",
    "parallel_contrast": "parallel_contrast",
    "format_b": "parallel_contrast",
}


def audit_rendered_mp4_raw(mp4_path: str, audio_wav: str | None = None) -> dict:
    """Computes raw, unvarnished QA numbers (LUFS, True Peak dBTP, black/freeze frames, Loop MAE)."""
    report = {
        "mp4": os.path.basename(mp4_path),
        "file_size_mb": round(os.path.getsize(mp4_path) / (1024 * 1024), 2),
        "integrated_lufs": None,
        "true_peak_dbtp": None,
        "black_frames_events": 0,
        "freeze_frames_events": 0,
        "loop_mae": None,
        "frames": 0,
        "fps": 0.0,
        "duration_s": 0.0,
        "resolution": "",
    }

    # 1. Loudness & True Peak via ffmpeg ebur128/loudnorm on final MP4 audio stream
    target_audio = audio_wav if (audio_wav and os.path.exists(audio_wav)) else mp4_path
    lufs_res = qa.audit_loudness_lufs(target_audio)
    report["integrated_lufs"] = lufs_res.get("integrated_lufs")
    report["true_peak_dbtp"] = lufs_res.get("true_peak_dbtp")

    # Fallback direct ffmpeg loudnorm parse if true_peak_dbtp missing
    if report["true_peak_dbtp"] is None or report["integrated_lufs"] is None:
        p = subprocess.run(
            ["ffmpeg", "-hide_banner", "-i", mp4_path, "-af", "loudnorm=I=-14:TP=-1:LRA=11:print_format=json", "-f", "null", "-"],
            capture_output=True, text=True,
        )
        m_i = re.search(r'"input_i"\s*:\s*"([^"]+)"', p.stderr)
        m_tp = re.search(r'"input_tp"\s*:\s*"([^"]+)"', p.stderr)
        if m_i and report["integrated_lufs"] is None:
            report["integrated_lufs"] = round(float(m_i.group(1)), 2)
        if m_tp and report["true_peak_dbtp"] is None:
            report["true_peak_dbtp"] = round(float(m_tp.group(1)), 2)

    # 2. Black & freeze frame detection
    p_bf = subprocess.run(
        ["ffmpeg", "-v", "info", "-i", mp4_path,
         "-vf", "blackdetect=d=0.1:pix_th=0.05,freezedetect=n=-60dB:d=0.5", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    report["black_frames_events"] = sum(1 for ln in p_bf.stderr.splitlines() if "black_start" in ln)
    report["freeze_frames_events"] = sum(1 for ln in p_bf.stderr.splitlines() if "freeze_start" in ln)

    # 3. Video metadata + Frame 0 vs Last Frame Loop MAE
    cap = cv2.VideoCapture(mp4_path)
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    report["fps"] = round(fps, 2)
    report["frames"] = total
    report["duration_s"] = round(total / fps, 2) if fps > 0 else 0.0
    report["resolution"] = f"{w}x{h}"

    ok0, f0 = cap.read()
    ok1 = False
    f1 = None
    if total > 1:
        cap.set(cv2.CAP_PROP_POS_FRAMES, total - 1)
        ok1, f1 = cap.read()
    cap.release()
    if ok0 and ok1 and f0 is not None and f1 is not None:
        report["loop_mae"] = round(float(np.mean(np.abs(f0.astype(np.float32) - f1.astype(np.float32)))), 3)

    # Pass/fail flags (honest thresholds)
    lufs_ok = (report["integrated_lufs"] is not None) and (-14.5 <= report["integrated_lufs"] <= -13.5)
    tp_ok = (report["true_peak_dbtp"] is not None) and (report["true_peak_dbtp"] <= -0.5)
    loop_ok = (report["loop_mae"] is not None) and (report["loop_mae"] < 1.5)
    report["checks"] = {
        "lufs_in_range_-14_pm_0.5": lufs_ok,
        "true_peak_le_-0.5_dbtp": tp_ok,
        "zero_black_frames": report["black_frames_events"] == 0,
        "zero_freeze_frames": report["freeze_frames_events"] == 0,
        "loop_mae_lt_1.5": loop_ok,
    }
    return report


def main():
    ap = argparse.ArgumentParser(description="PyxisMetafora v16.7.0 Unified Episode Entry Point")
    ap.add_argument("story", help="Path to story.json")
    ap.add_argument("--out-dir", default="out", help="Output directory")
    ap.add_argument("--preflight", default=None, help="Optional preflight PNG path (skip full render)")
    args = ap.parse_args()

    story_path = Path(args.story).resolve()
    with open(story_path, "r", encoding="utf-8") as f:
        story = json.load(f)

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    slug = story.get("slug", story_path.stem)

    # Resolve canonical episode type via MODE_REGISTRY (living_world, vertical_arena, parallel_contrast)
    raw_mode = str(story.get("mode") or story.get("format") or "living_world").lower().strip()
    mode = MODE_REGISTRY.get(raw_mode)
    if mode is None:
        raise ValueError(f"Unsupported mode '{raw_mode}'. Supported: {sorted(MODE_REGISTRY.keys())}")

    if mode == "living_world":
        res = rlw.run_living_world(str(story_path), str(out_dir), preflight_path=args.preflight)
        if args.preflight:
            print("PREFLIGHT READY:", res)
            return
        mp4_path = res["mp4"]
        audio_wav = res.get("audio_wav")
    elif mode in ("vertical_arena", "parallel_contrast"):
        if args.preflight:
            if mode == "vertical_arena" and str(story.get("arena", "")).lower() == "ocean_dive":
                import arena_ocean_dive as aod
                res = aod.render_ocean_dive_preflight(str(story_path), str(args.preflight))
                print("PREFLIGHT READY:", res)
                return
            # Unified fallback preflight for sky_tower / parallel_contrast: renders 1-second sample + extracts 4-panel sheet
            import tempfile
            with tempfile.TemporaryDirectory(prefix="pyxis_pf_") as td:
                wav_p = os.path.join(td, "pf.wav")
                mp4_p = os.path.join(td, "pf.mp4")
                pf_story = dict(story)
                pf_story["fps"] = 6
                pf_json = os.path.join(td, "pf_story.json")
                with open(pf_json, "w", encoding="utf-8") as pf_f:
                    json.dump(pf_story, pf_f)
                subprocess.run([sys.executable, str(SCRIPT_DIR / "render_audio_engine.py"), pf_json, wav_p], check=True)
                plugin = "render_format_b.py" if mode == "parallel_contrast" else "render_format_a.py"
                subprocess.run([sys.executable, str(SCRIPT_DIR / plugin), pf_json, wav_p, mp4_p], check=True)
                cap = cv2.VideoCapture(mp4_p)
                tot = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))
                tiles = []
                for frac in (0.08, 0.35, 0.68, 0.92):
                    cap.set(cv2.CAP_PROP_POS_FRAMES, min(tot - 1, int(tot * frac)))
                    ok, fr = cap.read()
                    if ok:
                        tiles.append(cv2.resize(fr, (360, 640)))
                cap.release()
                if len(tiles) == 4:
                    sheet = np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:])])
                    cv2.imwrite(str(args.preflight), sheet)
                    print("PREFLIGHT READY:", args.preflight)
                    return
        wav_path = str(out_dir / f"{slug}.wav")
        mp4_path = str(out_dir / f"{slug}.mp4")
        subprocess.run([sys.executable, str(SCRIPT_DIR / "render_audio_engine.py"), str(story_path), wav_path], check=True)
        plugin = "render_format_b.py" if mode == "parallel_contrast" else "render_format_a.py"
        subprocess.run([sys.executable, str(SCRIPT_DIR / plugin), str(story_path), wav_path, mp4_path], check=True)
        audio_wav = wav_path

    # Generate SEO upload pack via seo_upload_pack.py (gracefully handles any extra fields)
    try:
        seo_path = str(out_dir / f"{slug}_upload_pack.txt")
        up = story.get("upload", {})
        if hasattr(seo, "generate_upload_pack"):
            txt = seo.generate_upload_pack(
                title=up.get("title", slug),
                hook_paragraph=up.get("description", ""),
                body_paragraph=story.get("subtitle", "@pyxislearn"),
                takeaway_line=story.get("title", slug),
                cta_line=story.get("cta", {}).get("headline", "Comment below!"),
                hashtags=up.get("hashtags", "#shorts #pyxislearn").split(),
                seo_tags=["pyxislearn", "shorts", "animation", "psychology", slug],
                out_path=seo_path,
            )
    except Exception as exc:
        print(f"[WARN] SEO upload pack skipped gracefully: {exc}")

    # Raw numeric QA report
    qa_report = audit_rendered_mp4_raw(mp4_path, audio_wav=audio_wav)
    qa_json = out_dir / f"{slug}_qa_report.json"
    with open(qa_json, "w", encoding="utf-8") as qf:
        json.dump(qa_report, qf, indent=2)
    print("=== RAW QA REPORT ===")
    print(json.dumps(qa_report, indent=2))


if __name__ == "__main__":
    main()
