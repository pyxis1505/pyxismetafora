#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
speech_bubbles.py — PyxisMetafora v17.0.0 word-pop speech bubbles + per-frame QA ledger.

Split out of studio_interior_rig.py (modularisation phase 1). studio_interior_rig re-exports every public name, so
`rig.draw_wordpop_bubble(...)`, `rig.QA_LEDGER`, `rig.qa_ledger_reset(...)` keep working unchanged.
"""
import math
import cairo
import kurzgesagt_lighting as kl
import cinema_stage_engine as cse


# Opt-in per-frame record of screen-space face and bubble boxes for QA detectors (off during normal renders).
QA_LEDGER = {"enabled": False, "items": []}


def qa_ledger_reset(enabled: bool = True):
    QA_LEDGER["enabled"] = enabled
    QA_LEDGER["items"] = []


def qa_ledger_record(kind: str, item_id: str, box: tuple):
    if QA_LEDGER["enabled"]:
        QA_LEDGER["items"].append({"kind": kind, "id": item_id, "box": box})


def _device_bbox(ctx, x0, y0, x1, y1):
    if not QA_LEDGER["enabled"]:
        return None
    pts = [ctx.user_to_device(px, py) for px, py in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def _bubble_clear_of_faces(ctx, cx, y, bw, bh, pad=8.0, safe_top_frac=0.12):
    """Lifts a bubble (centre y, user space == screen space) above every face recorded this scene, never into the top UI zone."""
    faces = [it["box"] for it in QA_LEDGER["items"] if it["kind"] == "face" and it["box"] is not None]
    try:
        screen_h = float(ctx.get_target().get_height())
    except Exception:
        screen_h = 1280.0
    y_min = safe_top_frac * screen_h + bh * 0.5 + 4.0
    x0, x1 = cx - bw * 0.5, cx + bw * 0.5
    # The lift ramps in while the bubble approaches within `ramp` px of a face horizontally and is complete once
    # they touch, so it is continuous during camera pans (L02) and never leaves a partial overlap.
    ramp = 24.0
    lift = 0.0
    for f in faces:
        need = (y + bh * 0.5 + 13.0) - (f[1] - pad)
        if need <= 0.0 or y - bh * 0.5 > f[3] + pad:
            continue
        overlap = min(x1, f[2] + pad) - max(x0, f[0] - pad)
        pen = kl.clamp((overlap + ramp) / ramp, 0.0, 1.0)
        lift = max(lift, need * pen * pen * (3.0 - 2.0 * pen))
    return max(y - lift, y_min)


def draw_wordpop_bubble(ctx, W, cx, y, text, accent_rgb, pop_prog, reveal_prog=1.0, highlight_words=None, tail_dx=0, active_amp=0.0, mood='neutral', t=0.0, panel_top=None, min_head_y=None, speaker_screen_x=None, tail_side='bottom', max_bubble_w=370.0, avoid_faces=False, reveal_smooth=None):
    """Speech bubble with auto 2-line wrap, typewriter word-pop reveal, and 54px Mobile 20:9 safe-zone clamping."""
    if pop_prog <= 0.01:
        return
    words = text.split()
    n_show = max(1, int(math.ceil(len(words) * kl.clamp(reveal_prog, 0.0, 1.0))))
    sc = kl.ease_out_back(kl.clamp(pop_prog, 0.0, 1.0)) * (1.0 + 0.025 * active_amp)

    ctx.select_font_face(cse.resolve_brand_font("display"), cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(20.5)
    # v15.3 Compact Balanced Mobile Speech Bubble (never stretches awkwardly wide across the whole screen!)
    safe_margin = 48.0
    eff_max_bw = min(float(max_bubble_w), W - safe_margin * 2.0)
    max_text_w = max(180.0, eff_max_bw - 44.0)

    # Auto-wrap cleanly to 2 lines if full sentence exceeds mobile safe width
    full_w = ctx.text_extents(text).width
    if full_w > max_text_w and len(words) >= 4:
        mid = len(words) // 2
        best_i = mid
        best_diff = 1e9
        for i in range(1, len(words)):
            w1 = ctx.text_extents(" ".join(words[:i])).width
            w2 = ctx.text_extents(" ".join(words[i:])).width
            diff = abs(w1 - w2)
            if diff < best_diff:
                best_diff = diff
                best_i = i
        full_lines = [" ".join(words[:best_i]), " ".join(words[best_i:])]
        shown_lines = [" ".join(words[:min(n_show, best_i)]), " ".join(words[best_i:n_show]) if n_show > best_i else ""]
        bw = min(W - safe_margin * 2.0, max(ctx.text_extents(l).width for l in full_lines) + 42.0)
        # Grow from 1-line to 2-line height while the first word of line 2 is revealed (no empty lower half, no 1-frame jump).
        line2_u = kl.clamp(len(words) * kl.clamp(reveal_prog if reveal_smooth is None else reveal_smooth, 0.0, 1.0) - best_i, 0.0, 1.0)
        line2_grow = line2_u * line2_u * (3.0 - 2.0 * line2_u)
        bh = 46.0 + 26.0 * line2_grow
    else:
        shown_lines = [" ".join(words[:n_show])]
        bw = min(W - safe_margin * 2.0, full_w + 40.0)
        bh = 46.0

    cx_clamped = kl.clamp(cx, safe_margin + bw * 0.5, W - safe_margin - bw * 0.5)

    jx = (math.sin(t * 58.0) * 1.8 * active_amp) if mood in ("angry", "shock", "stern") else 0.0
    jy = (math.cos(t * 52.0) * 1.2 * active_amp) if mood in ("angry", "shock", "stern") else (math.sin(t * 3.0) * 2.0 if mood in ("sad", "warm") else 0.0)
    if min_head_y is not None:
        y = min(y, min_head_y - bh * 0.5 - 24.0)
    if panel_top is not None:
        y = max(y, panel_top + bh * 0.5 + 16.0)
    if avoid_faces and QA_LEDGER["enabled"]:
        y = _bubble_clear_of_faces(ctx, cx_clamped, y, bw, bh)
    ctx.save(); ctx.translate(cx_clamped + jx, y + jy); ctx.scale(sc, sc)
    if active_amp > 0.05:
        kl.round_rect(ctx, -bw * 0.5 - 4, -bh * 0.5 - 4, bw + 8, bh + 8, 18)
        ctx.set_source_rgba(*accent_rgb, 0.28 * active_amp); ctx.fill()
    kl.round_rect(ctx, -bw * 0.5, -bh * 0.5 + 4, bw, bh, 16)
    ctx.set_source_rgba(0, 0, 0, 0.36); ctx.fill()
    # v15.3 Adaptive Tail Placement: 'bottom' (above head), 'left' (beside speaker on right), or 'right' (beside speaker on left)
    if tail_side == "left":
        ctx.move_to(-bw * 0.5 + 2, -8); ctx.line_to(-bw * 0.5 + 2, 10); ctx.line_to(-bw * 0.5 - 13, 3); ctx.close_path()
        ctx.set_source_rgb(0.99, 0.99, 1.0); ctx.fill()
    elif tail_side == "right":
        ctx.move_to(bw * 0.5 - 2, -8); ctx.line_to(bw * 0.5 - 2, 10); ctx.line_to(bw * 0.5 + 13, 3); ctx.close_path()
        ctx.set_source_rgb(0.99, 0.99, 1.0); ctx.fill()
    else:
        eff_tail = (speaker_screen_x - cx_clamped) if (speaker_screen_x is not None) else tail_dx
        tx = kl.clamp(eff_tail, -bw * 0.34, bw * 0.34)
        ctx.move_to(tx - 10, bh * 0.5 - 2); ctx.line_to(tx + 10, bh * 0.5 - 2); ctx.line_to(tx, bh * 0.5 + 13); ctx.close_path()
        ctx.set_source_rgb(0.99, 0.99, 1.0); ctx.fill()
    kl.round_rect(ctx, -bw * 0.5, -bh * 0.5, bw, bh, 16)
    ctx.set_source_rgb(0.99, 0.99, 1.0); ctx.fill()
    kl.round_rect(ctx, -bw * 0.5, -bh * 0.5, bw, bh, 16)
    ctx.set_source_rgb(*accent_rgb); ctx.set_line_width(3.0 + 1.2 * active_amp); ctx.stroke()
    if len(shown_lines) == 1:
        hl_set = set(w.lower().strip(".,!?") for w in (highlight_words or []))
        if hl_set:
            ctx.select_font_face(cse.resolve_brand_font("display"), cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(20.5)
            # Ensure high contrast on white bubble (darken bright gold/mint accents automatically!)
            luma_acc = 0.299 * accent_rgb[0] + 0.587 * accent_rgb[1] + 0.114 * accent_rgb[2]
            hl_col = kl.lerp_rgb(accent_rgb, (0.45, 0.12, 0.02), 0.55) if luma_acc > 0.62 else accent_rgb
            toks = shown_lines[0].split()
            sp_adv = ctx.text_extents(" ").x_advance
            advs = [ctx.text_extents(w_t).x_advance for w_t in toks]
            tw_tot = sum(advs) + sp_adv * max(0, len(toks) - 1)
            cur_x = -tw_tot * 0.5
            for w_tok, adv in zip(toks, advs):
                col_w = hl_col if w_tok.lower().strip(".,!?") in hl_set else kl.hex_rgb("#111827")
                ctx.set_source_rgb(*col_w)
                ctx.move_to(cur_x, 7); ctx.show_text(w_tok)
                cur_x += adv + sp_adv
        else:
            kl.draw_stroked_text(ctx, 0, 7, shown_lines[0], 20.5, kl.hex_rgb("#111827"), stroke_w=0, family="Quicksand")
    else:
        # Line 1 slides from the 1-line centre (y=7) to its 2-line slot (y=-6); line 2 rises in from below, clipped to the bubble.
        l1_y = 7.0 - 13.0 * line2_grow
        kl.round_rect(ctx, -bw * 0.5, -bh * 0.5, bw, bh, 16)
        ctx.save(); ctx.clip()
        kl.draw_stroked_text(ctx, 0, l1_y, shown_lines[0], 19.5, kl.hex_rgb("#111827"), stroke_w=0, family="Quicksand")
        if shown_lines[1]:
            kl.draw_stroked_text(ctx, 0, l1_y + 26.0, shown_lines[1], 19.5, kl.hex_rgb("#111827"), stroke_w=0, family="Quicksand")
        ctx.restore()
    qa_ledger_record("bubble", "bubble", _device_bbox(ctx, -bw * 0.5, -bh * 0.5, bw * 0.5, bh * 0.5))
    ctx.restore()
