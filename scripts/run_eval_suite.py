#!/usr/bin/env python3
# PyxisMetafora v16.7.0
"""
run_eval_suite.py — Global Cross-Mode Evaluation & Regression Suite for PyxisMetafora v16.7.0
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

import arena_ocean_dive as aod
import render_audio_engine as rae
import render_episode as rep
import visual_qa_linter as vql
import world_optics_physics as wop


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
                rec["metrics"] = m
                rec["passed"] = bool(m["passed"])

            elif mode == "vertical_arena" and arena == "ocean_dive":
                pf_png = os.path.join(tmp, f"{sp.stem}_pf.png")
                subprocess.run(
                    [sys.executable, str(SCRIPT_DIR / "render_episode.py"), str(sp), "--out-dir", tmp, "--preflight", pf_png],
                    check=True, capture_output=True, text=True,
                )
                m_vis = vql.audit_preflight_image(pf_png)
                m_kin = aod.audit_kinematics(str(sp))
                m_bb = aod.audit_frame_bboxes(str(sp))
                sa = wop.validate_safe_area_box(aod.CTA_Y_TOP, aod.CTA_HEIGHT, screen_h=1280)
                wav_p = os.path.join(tmp, f"{sp.stem}.wav")
                rae.build_audio(str(sp), wav_p)
                sr_t, data_t = wavfile.read(wav_p)
                tl = story.get("timeline", {})
                tg = float(tl.get("twist_gasp_t", 22.5))
                peak_gasp = float(np.max(np.abs(data_t[int((tg + 0.05) * sr_t):int((tg + 0.30) * sr_t)]))) / 32767.0
                rec["metrics"] = {
                    **m_vis,
                    "continuity_ok": m_kin["ok"],
                    "max_static_s": m_kin["monotony"]["max_static_s"],
                    "safe_area_ok": sa["ok"],
                    "bbox_collisions": m_bb["cta_label_collisions"],
                    "min_hero_ratio": m_bb["min_hero_height_ratio"],
                    "silent_gasp_peak": round(peak_gasp, 3),
                }
                rec["passed"] = bool(m_vis["passed"] and m_kin["ok"] and m_bb["passed"] and sa["ok"] and peak_gasp > 0.05)

            elif mode in ("vertical_arena", "parallel_contrast"):
                pf_png = os.path.join(tmp, f"{sp.stem}_pf.png")
                subprocess.run(
                    [sys.executable, str(SCRIPT_DIR / "render_episode.py"), str(sp), "--out-dir", tmp, "--preflight", pf_png],
                    check=True, capture_output=True, text=True,
                )
                m_vis = vql.audit_preflight_image(pf_png)
                rec["metrics"] = {**m_vis, "mode_registered": True}
                rec["passed"] = bool(m_vis["passed"])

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
