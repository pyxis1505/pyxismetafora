#!/usr/bin/env python3
# PyxisMetafora v16.7.0
"""
PYXISMETAFORA v15.0 — AUTOMATED VISUAL & PHYSICS QA LINTER
Catches recurring visual defects BEFORE full 60fps rendering:
- Real Shorts/Reels/TikTok Platform UI Safe-Zone awareness (avoids Like/Comment rail & caption bar)
- Overscan edge-leak detection (catches sky strips leaking on left/right edges of indoor rooms during pan)
- Static-frame monotony detection (flags consecutive frames unchanged > 4.0s)
- True-color BGR/RGB warm-skin sanity check
- 1-to-1 dialogue sync verification
"""
import numpy as np

# Real Mobile Shorts / Reels / TikTok UI Overlay Safe Zone (720x1280)
PLATFORM_UI_SAFE_ZONE = {
    "x_min": 48,
    "x_max": 608,     # Right rail Like/Comment/Share buttons start around x=612..720
    "y_min": 105,     # Top status bar / notch
    "y_max": 1030,    # Bottom caption / audio bar starts around y=1045..1280
    "right_rail_x": 612,
    "right_rail_y": 660,
}


def check_indoor_edge_leak(frame_bgr: np.ndarray, strip_px: int = 8) -> dict:
    """
    Detects bright blue/sky edge-leaks along the far-left or far-right vertical edge of an indoor room
    (which happen if a room wall is drawn without overscan while the camera pans!).
    """
    h, w = frame_bgr.shape[:2]
    y0, y1 = int(h * 0.15), int(h * 0.72)
    left_strip = frame_bgr[y0:y1, :strip_px].astype(np.float32)
    left_inner = frame_bgr[y0:y1, strip_px * 2:strip_px * 3].astype(np.float32)
    right_strip = frame_bgr[y0:y1, w - strip_px:].astype(np.float32)
    right_inner = frame_bgr[y0:y1, w - strip_px * 3:w - strip_px * 2].astype(np.float32)

    # Edge leak shows up as a sharp discontinuity where the outer strip is significantly brighter/bluer than inner wall
    l_diff = float(np.mean(np.abs(left_strip - left_inner)))
    r_diff = float(np.mean(np.abs(right_strip - right_inner)))
    l_blue_jump = float(left_strip[:, :, 0].mean() - left_inner[:, :, 0].mean())
    r_blue_jump = float(right_strip[:, :, 0].mean() - right_inner[:, :, 0].mean())

    leaked = (l_blue_jump > 18.0 and l_diff > 18.0) or (r_blue_jump > 18.0 and r_diff > 18.0)
    return {
        "passed": not leaked,
        "left_diff": round(l_diff, 1),
        "right_diff": round(r_diff, 1),
        "left_blue_jump": round(l_blue_jump, 1),
        "right_blue_jump": round(r_blue_jump, 1),
    }


def check_frame_variety(frames_bgr: list[np.ndarray], min_mean_diff: float = 1.2) -> dict:
    """Flags stagnant/identical consecutive keyframes so scenes never feel frozen."""
    stagnant_pairs = []
    for i in range(len(frames_bgr) - 1):
        diff = float(np.mean(np.abs(frames_bgr[i].astype(np.float32) - frames_bgr[i + 1].astype(np.float32))))
        if diff < min_mean_diff:
            stagnant_pairs.append((i, i + 1, round(diff, 2)))
    return {"passed": len(stagnant_pairs) == 0, "stagnant_pairs": stagnant_pairs}


def lint_episode_preflight(
    indoor_frames_bgr: list[np.ndarray],
    all_frames_bgr: list[np.ndarray],
    synced_lines: list[dict] | None = None,
) -> dict:
    """Unified v15.0 Pre-Flight Visual & Sync Linter."""
    issues = []
    edge_results = [check_indoor_edge_leak(f) for f in indoor_frames_bgr]
    for idx, er in enumerate(edge_results):
        if not er["passed"]:
            issues.append(f"indoor_edge_leak_frame_{idx}: {er}")

    var_res = check_frame_variety(all_frames_bgr)
    if not var_res["passed"]:
        issues.append(f"stagnant_frames: {var_res['stagnant_pairs']}")

    if synced_lines is not None:
        import qa_auditor as qa
        sa = qa.audit_dialogue_sync(synced_lines)
        if not sa["passed"]:
            issues.extend(sa["issues"])

    return {"passed": len(issues) == 0, "issues": issues, "edge_checks": len(edge_results)}


def audit_dead_space(frame_bgr: np.ndarray, max_dead_pct: float = 55.0) -> dict:
    """Measures low-detail flat area percentage using 32x32 blocks (gray std < 4.0 & edge mean < 1.5)."""
    import cv2
    h, w = frame_bgr.shape[:2]
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    edges = cv2.Canny(gray, 50, 150)
    bs = 32
    dead, total = 0, 0
    for y in range(0, h - bs + 1, bs):
        for x in range(0, w - bs + 1, bs):
            total += 1
            if float(np.std(gray[y:y+bs, x:x+bs])) < 4.0 and float(np.mean(edges[y:y+bs, x:x+bs])) < 1.5:
                dead += 1
    pct = round(100.0 * dead / max(1, total), 1)
    return {"passed": pct <= max_dead_pct, "dead_space_pct": pct, "max_allowed": max_dead_pct}


def audit_camera_monotony(cam_samples: list[dict], fps: float = 60.0, max_static_sec: float = 5.0) -> dict:
    """Flags any continuous segment > max_static_sec with zero meaningful camera pan/zoom motion."""
    if len(cam_samples) < 2:
        return {"passed": True, "max_static_s": 0.0, "max_allowed_s": max_static_sec}
    run_frames = 0
    max_run = 0
    for i in range(1, len(cam_samples)):
        a, b = cam_samples[i - 1], cam_samples[i]
        d = abs(b["cam_x"] - a["cam_x"]) + abs(b["cam_y"] - a["cam_y"]) + abs(b["cam_z"] - a["cam_z"]) * 600.0
        if d < 0.02:
            run_frames += 1
            if run_frames > max_run:
                max_run = run_frames
        else:
            run_frames = 0
    max_s = round(max_run / max(1.0, float(fps)), 2)
    return {"passed": max_s <= max_static_sec, "max_static_s": max_s, "max_allowed_s": max_static_sec}


def audit_color_vs_benchmark(frame_bgr: np.ndarray, ref_sat: float = 123.3, max_sat_delta: float = 78.0) -> dict:
    """Measures saturation & luminance dynamic range against gold_benchmark_v1428 standards."""
    import cv2
    gray = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2HSV)
    dyn = round(float(np.percentile(gray, 95) - np.percentile(gray, 5)), 1)
    sat = round(float(np.mean(hsv[:, :, 1])), 1)
    ok = (dyn >= 70.0) and (abs(sat - ref_sat) <= max_sat_delta)
    return {"passed": ok, "luma_dyn_range": dyn, "mean_saturation": sat, "sat_delta_vs_gold": round(sat - ref_sat, 1)}


def audit_preflight_image(png_path: str) -> dict:
    """Runs quantitative visual detectors across any rendered preflight PNG."""
    import cv2
    img = cv2.imread(png_path)
    if img is None:
        return {"passed": False, "error": f"Cannot read {png_path}"}
    ds = audit_dead_space(img)
    col = audit_color_vs_benchmark(img)
    return {
        "passed": bool(ds["passed"] and col["passed"]),
        "dead_space_pct": ds["dead_space_pct"],
        "luma_dyn_range": col["luma_dyn_range"],
        "mean_saturation": col["mean_saturation"],
        "sat_delta_vs_gold": col["sat_delta_vs_gold"],
    }


def audit_bbox_collisions(items: list[dict], pad_px: float = 2.0) -> dict:
    """Detects any 2D bounding-box overlap between HUD/CTA/labels/faces (items: [{'id': str, 'box': (x0,y0,x1,y1)}])."""
    collisions = []
    for i in range(len(items)):
        a = items[i]
        ax0, ay0, ax1, ay1 = a["box"]
        for j in range(i + 1, len(items)):
            b = items[j]
            bx0, by0, bx1, by1 = b["box"]
            if (ax0 + pad_px < bx1) and (ax1 - pad_px > bx0) and (ay0 + pad_px < by1) and (ay1 - pad_px > by0):
                collisions.append((a["id"], b["id"]))
    return {"passed": len(collisions) == 0, "collisions": collisions}


def audit_hero_height_ratio(hero_items: list[dict], screen_h: int = 1280, min_ratio: float = 0.12) -> dict:
    """Verifies hero characters remain visible & legible (height / screen_h >= min_ratio; 0.12 = floor of a wide shot)."""
    ratios = []
    for it in hero_items:
        _, y0, _, y1 = it["box"]
        ratios.append(max(0.0, (y1 - y0) / float(screen_h)))
    min_seen = min(ratios) if ratios else 0.0
    return {"passed": min_seen >= min_ratio, "min_ratio_seen": round(min_seen, 4), "min_allowed": min_ratio}

def audit_hero_height_by_shot(hero_items: list[dict], shot: str, screen_h: int = 1280) -> dict:
    """Per-shot hero-size gate (camera_staging.SHOTS: wide >= 12 %, medium >= 15 %, close >= 22 % of screen height)."""
    import camera_staging as cs
    res = audit_hero_height_ratio(hero_items, screen_h=screen_h, min_ratio=cs.shot_min_ratio(shot))
    res["shot"] = shot
    return res


def audit_ascii_glyph_safety(texts: list[str]) -> dict:
    """Blocks non-Latin math/Greek glyphs (like Greek Delta) that render as missing-glyph boxes in Quicksand/Comfortaa."""
    bad = []
    for txt in texts:
        for ch in txt:
            if ord(ch) > 255 and ch not in "•—–…’‘“”":
                bad.append((txt, ch, hex(ord(ch))))
    return {"passed": len(bad) == 0, "unsafe_glyphs": bad}
