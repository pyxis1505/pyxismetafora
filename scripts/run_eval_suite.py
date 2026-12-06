#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
run_eval_suite.py — Global Cross-Mode Evaluation & Regression Suite for PyxisMetafora v17.0.0
Runs all stories in assets/eval/ (6 diverse stories + 1 brand-new unseen story) with ZERO per-story tuning,
verifies quantitative visual/motion/audio/safe-area detectors, and audits assets/eval/lessons.json.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
import numpy as np
from scipy.io import wavfile

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import arena_registry
import render_audio_engine as rae
import render_episode as rep
import render_living_world as rlw
import visual_qa_linter as vql


def run_all_evals(verbose: bool = True) -> dict:
    eval_dir = SKILL_ROOT / "assets" / "eval"
    lessons_path = eval_dir / "lessons.json"
    with open(lessons_path, "r", encoding="utf-8") as f:
        lessons_doc = json.load(f)

    story_files = sorted(eval_dir.glob("eval_*.json"))
    results = []
    all_passed = True

    with tempfile.TemporaryDirectory(prefix="pyxis_eval_") as tmp:
        for sp in story_files:
            with open(sp, "r", encoding="utf-8") as f:
                story = json.load(f)
            raw_mode = str(story.get("mode") or story.get("format") or "living_world").lower().strip()
            mode = rep.MODE_REGISTRY.get(raw_mode)
            arena = str(story.get("arena", "")).lower().strip()
            rec = {"story": sp.name, "mode": mode, "arena": arena or "-", "passed": False, "metrics": {}}

            if mode == "living_world":
                pf_png = os.path.join(tmp, f"{sp.stem}_pf.png")
                subprocess.run(
                    [sys.executable, str(SCRIPT_DIR / "render_episode.py"), str(sp), "--out-dir", tmp, "--preflight", pf_png],
                    check=True, capture_output=True, text=True,
                )
                m = vql.audit_preflight_image(pf_png)
                fb = rlw.audit_face_bubble_overlap(str(sp), samples_per_line=3)
                m = {**m, "face_bubble_collisions": len(fb["collisions"]), "bubbles_checked": fb["bubbles_checked"]}
                rec["metrics"] = m
                rec["passed"] = bool(m["passed"] and fb["passed"])

            elif mode in ("vertical_arena", "parallel_contrast"):
                arena_name = "parallel_contrast" if mode == "parallel_contrast" else (arena or "cliff_climb")
                rec["arena"] = arena_name
                missing = arena_registry.validate_arena_plugin(arena_name)
                if missing:
                    rec["metrics"] = {"plugin_contract_missing": missing}
                    all_passed = False
                    results.append(rec)
                    continue
                plugin = arena_registry.get_arena(arena_name)
                pf_png = os.path.join(tmp, f"{sp.stem}_pf.png")
                subprocess.run(
                    [sys.executable, str(SCRIPT_DIR / "render_episode.py"), str(sp), "--out-dir", tmp, "--preflight", pf_png],
                    check=True, capture_output=True, text=True,
                )
                m_vis = vql.audit_preflight_image(pf_png)
                m_kin = plugin.audit_kinematics(str(sp))
                m_fr = plugin.audit_frames(str(sp))
                m_shift = plugin.audit_timeline_shift(str(sp)) if plugin.has("audit_timeline_shift") else {"ok": True}
                tl = story.get("timeline", {})
                silent_sec = story.get("audio", {}).get("silent_sec", tl.get("twist_gasp_t"))
                peak_silent = None
                if silent_sec is not None:
                    wav_p = os.path.join(tmp, f"{sp.stem}.wav")
                    rae.build_audio(str(sp), wav_p)
                    sr_t, data_t = wavfile.read(wav_p)
                    seg = data_t[int((float(silent_sec) + 0.05) * sr_t):int((float(silent_sec) + 0.30) * sr_t)]
                    peak_silent = float(np.max(np.abs(seg))) / 32767.0 if len(seg) else 0.0
                rec["metrics"] = {
                    **m_vis,
                    "mode_registered": True,
                    "continuity_ok": m_kin["ok"],
                    "max_static_s": m_kin.get("monotony", {}).get("max_static_s"),
                    "frames_ok": m_fr["passed"],
                    "timeline_shift_ok": m_shift["ok"],
                    "safe_area_ok": m_fr.get("safe_area_ok", True),
                    "bbox_collisions": m_fr.get("bbox_collisions", 0),
                    "min_hero_ratio": m_fr.get("min_hero_ratio"),
                    "silent_beat_peak": None if peak_silent is None else round(peak_silent, 3),
                }
                rec["passed"] = bool(m_vis["passed"] and m_kin["ok"] and m_fr["passed"] and m_shift["ok"]
                                     and (peak_silent is None or peak_silent > 0.05))

            all_passed = all_passed and rec["passed"]
            results.append(rec)

    summary = {
        "passed": all_passed,
        "stories_tested": len(results),
        "stories_passed": sum(1 for r in results if r["passed"]),
        "lessons_count": len(lessons_doc.get("lessons", [])),
        "results": results,
    }
    if verbose:
        print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    res = run_all_evals(verbose=True)
    if not res["passed"]:
        sys.exit(1)
