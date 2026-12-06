#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""PyxisMetafora Format B Cinema Engine v2 (60 FPS default, Zero-Morph Exact 1-Period Loop!).
Fixes all audited gaps:
- Defaults to 60 FPS (configurable via story.json "fps": 60 or 30)
- Uses flagship draw_cinema_character + smooth_kin + draw_organic_foliage_tufts + draw_timelapse_celestial_smooth
- Honors story.json biome presets & explicit bg_top/bg_mid/bg_bot/hair_color/costume overrides
- Auto-sizes panel label pills dynamically so long Indonesian/English labels NEVER overflow
- Suppresses center clock pill while opening hook banner is visible (zero overlap!)
- True Zero-Morph 1-Period Loop: CTA fades out completely -> characters walk forward exit right ->
  exact 1-period camera pan reset (ZERO cv2.addWeighted crossfade ghosting!)
- Uses Inter Display + Inter typography
"""
import json, math, os, subprocess, sys
import cairo, cv2
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
from kurzgesagt_lighting import (
    INK, clamp, lerp, lerp_rgb, ease_in_out, ease_out_back, hex_rgb,
    round_rect, draw_stroked_text, bake_kurz_hills, bake_kurz_strata,
    make_postprocess_maps, apply_optical_bloom_post, draw_organic_foliage_tufts,
    draw_cosmic_halo, draw_volumetric_shafts, draw_kurz_cloud,
    draw_radial_ring_gauge, draw_bubble, draw_cinema_character,
    target_pose_kinematics, smooth_kin, draw_timelapse_celestial_smooth,
    resolve_panel_biome
)

W, H = 720, 1280


def draw_auto_pill(ctx, x, y, text, accent_rgb, max_w=460):
    """Auto-sizes pill width to fit long Indonesian/English labels cleanly without overflow."""
    font_sz = 18.0
    ctx.select_font_face("Inter Display", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    while font_sz > 12.0:
        ctx.set_font_size(font_sz)
        ext = ctx.text_extents(text)
        if ext.width + 38 <= max_w:
            break
        font_sz -= 1.0
    pw = max(168.0, min(max_w, ext.width + 38.0))
    round_rect(ctx, x, y, pw, 40, 20)
    ctx.set_source_rgba(0.05, 0.04, 0.16, 0.88); ctx.fill_preserve()
    ctx.set_source_rgb(*accent_rgb); ctx.set_line_width(2.2); ctx.stroke()
    draw_stroked_text(ctx, x + pw / 2.0, y + 26, text, font_sz, accent_rgb, 3.0, family="Inter Display")


def render_format_b(story_path, audio_wav, out_mp4):
    with open(story_path, "r", encoding="utf-8") as f:
        story = json.load(f)
    dur_sec = float(story.get("duration_sec", 24.0))
    fps = int(story.get("fps", 60))
    bpm = float(story.get("bpm", 96.0))
    total_frames = int(round(dur_sec * fps))
    watermark = story.get("watermark", "@pyxislearn")

    bt = resolve_panel_biome(story["top_panel"], default_key="rose_dusk")
    bb = resolve_panel_biome(story["bottom_panel"], default_key="botanical")

    hills_top, _ = bake_kurz_hills(W, (hex_rgb(bt["hill_far"][0]), hex_rgb(bt["hill_far"][1])), (hex_rgb(bt["hill_mid"][0]), hex_rgb(bt["hill_mid"][1])), hex_rgb(bt["hill_rim"]), seed=11)
    hills_bot, _ = bake_kurz_hills(W, (hex_rgb(bb["hill_far"][0]), hex_rgb(bb["hill_far"][1])), (hex_rgb(bb["hill_mid"][0]), hex_rgb(bb["hill_mid"][1])), hex_rgb(bb["hill_rim"]), seed=12)
    strata_top, _ = bake_kurz_strata(W, [hex_rgb(c) for c in bt["strata"]], seed=21)
    strata_bot, _ = bake_kurz_strata(W, [hex_rgb(c) for c in bb["strata"]], seed=22)
    vig_mask, stipple = make_postprocess_maps(W, H, seed=999)

    rng = np.random.default_rng(777)
    fireflies = [(rng.uniform(40, W - 40), rng.uniform(80, H - 80), rng.uniform(2.0, 3.8), rng.uniform(0, math.tau), (i % 2) + 1) for i in range(30)]

    cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
        "-i", audio_wav, "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", "-shortest", out_mp4
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    frame = np.empty((H, W, 4), dtype=np.uint8)
    kin_states = [None, None]
    dt = 1.0 / fps

    # Clean timing windows for true zero-morph walk-forward + 1-period camera-pan loop!
    cta_start = max(4.0, dur_sec - 5.2)
    cta_end = max(cta_start + 1.5, dur_sec - 2.2)
    exit_end = max(cta_end + 0.6, dur_sec - 1.1)
    reset_end = max(exit_end + 0.4, dur_sec - 0.15)

    for f in range(total_frames):
        t = f / fps
        beat = (t * bpm) / 60.0
        t_norm = f / float(total_frames)
        reset_u = ease_in_out(clamp((t - exit_end) / max(0.2, reset_end - exit_end), 0.0, 1.0))
        pan_reset = reset_u * (W + 160.0)
        pan_hills = reset_u * (W + 200.0)
        cam_zoom = 1.0 + 0.055 * math.sin(clamp(t / max(1.0, cta_end), 0.0, 1.0) * math.pi) if t < cta_end else 1.0
        pan_x = math.sin(t_norm * math.tau * 2.0) * 12.0

        surf = cairo.ImageSurface.create_for_data(frame, cairo.FORMAT_ARGB32, W, H)
        ctx = cairo.Context(surf)
        clock_txt = ""

        for idx_p, (pkey, y0, hills_s, strata_s, bm) in enumerate([
            ("top_panel", 0, hills_top, strata_top, bt),
            ("bottom_panel", 640, hills_bot, strata_bot, bb),
        ]):
            panel = story[pkey]
            acc = hex_rgb(panel["accent_color"])
            gy = y0 + 448 if y0 == 0 else y0 + 410
            hair_col = hex_rgb(panel.get("hair_color", "#241038" if idx_p == 0 else "#14224A"))
            costume = panel.get("costume", "jacket" if idx_p == 0 else "apron")

            ctx.save(); ctx.rectangle(0, y0, W, 640); ctx.clip()
            g = cairo.LinearGradient(0, y0, 0, y0 + 460)
            g.add_color_stop_rgb(0.0, *hex_rgb(bm["sky"][0]))
            g.add_color_stop_rgb(0.55, *hex_rgb(bm["sky"][1]))
            g.add_color_stop_rgb(1.0, *hex_rgb(bm["sky"][2]))
            ctx.set_source(g); ctx.rectangle(0, y0, W, 640); ctx.fill()

            sun_dir = draw_timelapse_celestial_smooth(ctx, W, y0 + 20, beat, 0.0, hex_rgb(bm["sun"]))
            draw_volumetric_shafts(ctx, 150, y0, 440, hex_rgb(bm["rim"]), 0.11, beat)
            for ci in range(3):
                cx_c = ((ci * 293 + idx_p * 110 + t_norm * (W + 160) * (ci + 1)) % (W + 160)) - 80
                draw_kurz_cloud(ctx, cx_c, y0 + 135 + (ci % 2) * 34, 0.82, (0.95, 0.95, 1.0), acc, 0.55)

            ctx.save()
            ctx.translate(W / 2, y0 + 380); ctx.scale(cam_zoom, cam_zoom)
            ctx.translate(-W / 2 + (pan_x * 0.4 if idx_p == 0 else -pan_x * 0.4), -(y0 + 380))
            hoff = (-100 + (-pan_x * 0.35 if idx_p == 0 else pan_x * 0.35) - pan_hills) % (W + 200) - (W + 200)
            ctx.set_source_surface(hills_s, hoff, gy - 252); ctx.paint()
            ctx.set_source_surface(hills_s, hoff + (W + 200), gy - 252); ctx.paint()
            soff = (-80 - pan_reset) % (W + 160) - (W + 160)
            ctx.set_source_surface(strata_s, soff, gy); ctx.paint()
            ctx.set_source_surface(strata_s, soff + (W + 160), gy); ctx.paint()
            gg = cairo.LinearGradient(0, gy - 7, 0, gy + 12)
            gg.add_color_stop_rgb(0, *hex_rgb("#A3E635")); gg.add_color_stop_rgb(1, *hex_rgb("#059669"))
            ctx.set_source(gg); ctx.rectangle(-80, gy - 7, W + 160, 16); ctx.fill()

            scenes = panel.get("scenes", [])
            cur = scenes[0] if (t < 0.2 or t >= exit_end) else (scenes[-1] if scenes else {"t0": 0, "t1": dur_sec, "clock": "", "mood": "focused", "pose": "idle", "bubble": ""})
            if 0.2 <= t < exit_end:
                for sc in scenes:
                    if sc["t0"] <= t < sc["t1"]:
                        cur = sc; break
            if idx_p == 0:
                clock_txt = scenes[0].get("clock", "") if (t >= exit_end and scenes) else cur.get("clock", "")

            # Logical walk-in (0.1 -> 1.4s) & walk-forward exit right (cta_end -> exit_end) for ZERO-MORPH LOOP!
            vis = True
            if t < 0.08 or t >= exit_end:
                vis = False; cx_ch = -75.0
            elif t < 1.4:
                cx_ch = lerp(-75.0, 290.0, ease_in_out((t - 0.08) / 1.32))
                walking, pose, mood = True, "idle", "focused"
            elif t >= cta_end:
                cx_ch = lerp(290.0, W + 95.0, ease_in_out((t - cta_end) / max(0.2, exit_end - cta_end)))
                walking, pose, mood = True, "idle", cur.get("mood", "focused")
            else:
                cx_ch = 290.0; walking = False
                mood = cur.get("mood", "focused")
                pose = cur.get("pose", "celebrate" if mood == "happy" else ("sit_defeat" if mood == "exhausted" else "work"))

            if vis:
                kin_states[idx_p] = smooth_kin(kin_states[idx_p], target_pose_kinematics(pose, beat, walking, 0.0), dt, snap=(f == 0))
                draw_cinema_character(
                    ctx, cx_ch, gy, hex_rgb(panel["char_color"]), hex_rgb(panel["char_dark"]),
                    hair_col, panel.get("style", "glasses"), mood, pose, kin_states[idx_p], beat,
                    hex_rgb(bm["rim"]), hex_rgb(bm["shadow"]), hex_rgb(bm["pack"]),
                    facing=1, sun_dir=sun_dir, costume=costume, sil_x=float(panel.get("sil_x", 1.0))
                )

            draw_organic_foliage_tufts(ctx, W, gy, beat + idx_p, 0.0, pan_reset, hex_rgb("#BEF264"), hex_rgb("#15803D"), hex_rgb(bm["shadow"]), hex_rgb(bm["shadow"]))
            if vis and 1.4 <= t < cta_start and cur.get("bubble"):
                bprog = clamp((t - cur["t0"]) / max(0.5, cur["t1"] - cur["t0"]), 0.0, 1.0)
                draw_bubble(ctx, cx_ch + 32, gy - 200, cur["bubble"], acc, bprog)
            ctx.restore()

            by = y0 + (78 if y0 == 0 else 28)
            draw_auto_pill(ctx, 24, by, panel["label"], acc, max_w=475)

            prog = ease_in_out(clamp(t / max(1.0, cta_start), 0.0, 1.0)) * (1.0 - reset_u)
            score = lerp(panel["start_score"], panel["end_score"], prog)
            draw_radial_ring_gauge(ctx, W - 66, by + 34, score, panel["metric_label"], acc)
            ctx.restore()

        for ffx, ffy, ffr, ffp, ffw in fireflies:
            ctx.set_source_rgba(1.0, 0.94, 0.56, 0.28 * (0.5 + 0.5 * math.sin(t_norm * math.tau * 6.0 + ffp)))
            ctx.arc((ffx + math.sin(t_norm * math.tau * 2.0 + ffp) * 24) % W, (ffy - t_norm * H * ffw) % H, ffr, 0, math.tau); ctx.fill()

        ctx.set_source_rgb(0.95, 0.97, 1.0); ctx.rectangle(0, 637, W, 6); ctx.fill()
        hook_active = (0.12 <= t < 2.3 and bool(story.get("hook_title")))
        if clock_txt and not hook_active:
            ctx.select_font_face("Inter Display", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(20)
            pill_w = max(164.0, ctx.text_extents(clock_txt).width + 48.0)
            round_rect(ctx, W / 2 - pill_w / 2, 617, pill_w, 46, 23)
            ctx.set_source_rgba(0.05, 0.06, 0.18, 0.96); ctx.fill_preserve()
            ctx.set_source_rgb(*hex_rgb("#FFD166")); ctx.set_line_width(2.6); ctx.stroke()
            draw_stroked_text(ctx, W / 2, 647, clock_txt, 20, (1, 1, 1), 3.0, family="Inter Display")

        if hook_active:
            hi = ease_out_back(clamp((t - 0.12) / 0.30, 0.0, 1.0))
            ho = clamp((2.3 - t) / 0.40, 0.0, 1.0)
            ctx.save(); ctx.translate(W / 2, 640); ctx.scale(hi, hi); ctx.push_group()
            round_rect(ctx, -310, -34, 620, 68, 22)
            ctx.set_source_rgba(0.04, 0.06, 0.16, 0.94); ctx.fill_preserve()
            ctx.set_source_rgb(*hex_rgb("#FFD166")); ctx.set_line_width(2.4); ctx.stroke()
            draw_stroked_text(ctx, 0, 9, story["hook_title"], 22, hex_rgb("#FFD166"), 5.0, family="Inter Display")
            ctx.pop_group_to_source(); ctx.paint_with_alpha(ho); ctx.restore()

        if cta_start <= t < cta_end:
            p = ease_out_back(clamp((t - cta_start) / 0.45, 0.0, 1.0))
            fade_cta = clamp((t - cta_start) / 0.35, 0.0, 1.0) * clamp((cta_end - t) / 0.55, 0.0, 1.0)
            if fade_cta > 0.02:
                ctx.set_source_rgba(0.03, 0.04, 0.12, 0.82 * fade_cta); ctx.rectangle(0, 0, W, H); ctx.fill()
                draw_cosmic_halo(ctx, W / 2, 610, 115, hex_rgb("#00F5D4"), beat, alpha=0.16 * fade_cta)
                ctx.save(); ctx.translate(W / 2, 610 + math.sin(beat * 2.0) * 4.0); ctx.scale(p, p); ctx.push_group()
                draw_stroked_text(ctx, 0, -24, story.get("moral_line", ""), 26, (1, 1, 1), 6.0, family="Inter Display")
                draw_stroked_text(ctx, 0, 50, story.get("cta_text", "WHICH ONE ARE YOU?"), 30, hex_rgb("#FFD166"), 7.0, family="Inter Display")
                ctx.pop_group_to_source(); ctx.paint_with_alpha(fade_cta); ctx.restore()

        if watermark:
            ctx.select_font_face("Inter", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(17)
            wext = ctx.text_extents(watermark); wx, wy = W / 2 - wext.width / 2 - wext.x_bearing, H - 42
            ctx.set_source_rgba(0.04, 0.02, 0.12, 0.55); ctx.move_to(wx + 1.5, wy + 1.5); ctx.show_text(watermark)
            ctx.set_source_rgba(1, 1, 1, 0.68); ctx.move_to(wx, wy); ctx.show_text(watermark)

        surf.flush()
        apply_optical_bloom_post(frame, vig_mask, stipple)
        proc.stdin.write(frame.tobytes())

    proc.stdin.close(); proc.wait()
    if proc.returncode != 0: sys.exit(f"FFmpeg failed with code {proc.returncode}")

if __name__ == "__main__":
    render_format_b(sys.argv[1], sys.argv[2], sys.argv[3])
    print("Format B Cinema v2 MP4 complete ->", sys.argv[3])
