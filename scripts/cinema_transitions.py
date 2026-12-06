#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
cinema_transitions.py — PyxisMetafora v15.4 Creative Cinema Transitions & Seamless Loop Engine
100% Pure Procedural Cairo + OpenCV Depth-of-Field & Motion Blur (ZERO SVG, Kurzgesagt PyxisLearn DNA).

Supported transitions & seamless loop wipes:
  1. transition_foreground_passerby_wipe  — Shallow-DoF blurred PyxisLearn character walks close past lens, wiping A -> B (ideal for invisible infinite loops!)
  2. transition_leaf_or_petal_gust_wipe   — Layered depth-blurred wind gust of leaves / cherry petals / memo slips sweeping A -> B
  3. transition_door_frame_wipe           — Foreground architectural doorway/pillar wipe moving across lens
  4. transition_whip_pan                  — High-energy directional motion-blurred camera whip pan (horizontal or vertical)
  5. transition_paper_plane_flyby         — Close-up glowing paper plane sweeping across frame
  6. transition_bokeh_bloom_or_blink      — Optical-only transitions (warm golden bokeh bloom or gentle POV eyelid blink)
  7. apply_cinema_transition              — Unified dispatcher for easy per-episode variety
"""
import math
import numpy as np
import cairo
import cv2
import world_optics_physics as wop


def _smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, float(u)))
    return u * u * (3.0 - 2.0 * u)


def _cairo_surf_to_bgra(surf: cairo.ImageSurface, W: int, H: int) -> np.ndarray:
    buf = np.frombuffer(surf.get_data(), dtype=np.uint8).reshape((H, W, 4)).copy()
    return buf


def _motion_blur_horiz(img: np.ndarray, ksize: int) -> np.ndarray:
    k = max(1, int(ksize))
    if k <= 1:
        return img
    if k % 2 == 0:
        k += 1
    kernel = np.zeros((k, k), dtype=np.float32)
    kernel[k // 2, :] = 1.0 / k
    return cv2.filter2D(img, -1, kernel)


def _motion_blur_vert(img: np.ndarray, ksize: int) -> np.ndarray:
    k = max(1, int(ksize))
    if k <= 1:
        return img
    if k % 2 == 0:
        k += 1
    kernel = np.zeros((k, k), dtype=np.float32)
    kernel[:, k // 2] = 1.0 / k
    return cv2.filter2D(img, -1, kernel)


def _draw_foreground_passerby(ctx: cairo.Context, cx: float, H: int, direction: int,
                              style: str, coat_rgb, accent_rgb, skin_rgb, hair_rgb, u: float):
    """Draws a close-up, out-of-focus PyxisLearn lineless vector character walking past the camera."""
    # Gentle walking bob
    bob = math.sin(u * math.pi * 4.0) * 18.0
    ctx.save()
    ctx.translate(cx, H * 0.51 + bob)
    ctx.scale(1.16, 1.16)
    if direction < 0:
        ctx.scale(-1.0, 1.0)

    # Massive foreground scale so the torso/coat reliably covers the vertical frame while passing
    # Coat/torso (rounded Kurzgesagt pill silhouette — fills full height when centered)
    cr, cg, cb = coat_rgb
    ar, ag, ab = accent_rgb
    sr, sg, sb = skin_rgb
    hr, hg, hb = hair_rgb

    # Back shoulder / swinging coat hem
    ctx.set_source_rgb(cr * 0.85, cg * 0.85, cb * 0.85)
    ctx.move_to(-250, -230)
    ctx.curve_to(-280, 80, -295, 420, -270, 740)
    ctx.line_to(275, 740)
    ctx.curve_to(295, 410, 275, 70, 235, -230)
    ctx.curve_to(140, -300, -140, -300, -250, -230)
    ctx.close_path()
    ctx.fill()

    # Front coat panel with subtle studio lighting gradient
    grad = cairo.LinearGradient(-260, -240, 260, 480)
    grad.add_color_stop_rgb(0.0, min(1.0, cr * 1.18), min(1.0, cg * 1.18), min(1.0, cb * 1.18))
    grad.add_color_stop_rgb(0.55, cr, cg, cb)
    grad.add_color_stop_rgb(1.0, cr * 0.72, cg * 0.72, cb * 0.72)
    ctx.set_source(grad)
    ctx.move_to(-230, -225)
    ctx.curve_to(-255, 110, -265, 430, -245, 740)
    ctx.line_to(245, 740)
    ctx.curve_to(260, 420, 250, 95, 220, -225)
    ctx.curve_to(120, -295, -120, -295, -230, -225)
    ctx.close_path()
    ctx.fill()

    # Neck
    ctx.set_source_rgb(sr * 0.88, sg * 0.88, sb * 0.88)
    ctx.rectangle(-58, -340, 116, 115)
    ctx.fill()

    # Signature cozy scarf or messenger strap (gives warm color accent even when blurred!)
    if style == "commuter":
        # Diagonal messenger bag strap + backpack bump
        ctx.set_source_rgb(ar * 0.78, ag * 0.78, ab * 0.78)
        ctx.move_to(-240, -170)
        ctx.curve_to(-325, -110, -340, 170, -245, 260)
        ctx.close_path()
        ctx.fill()
        ctx.set_source_rgb(ar, ag, ab)
        ctx.set_line_width(48)
        ctx.move_to(-155, -255); ctx.line_to(185, 310); ctx.stroke()
    else:
        # Warm flowing scarf around collar
        ctx.set_source_rgb(ar, ag, ab)
        ctx.move_to(-175, -260)
        ctx.curve_to(-60, -195, 80, -195, 175, -255)
        ctx.curve_to(195, -180, 160, -120, 90, -115)
        ctx.curve_to(-30, -105, -140, -120, -195, -185)
        ctx.close_path()
        ctx.fill()
        # Trailing scarf tail fluttering behind
        tail_wave = math.sin(u * math.pi * 6.0) * 24.0
        ctx.move_to(-135, -175)
        ctx.curve_to(-245, -120 + tail_wave, -310, -15 + tail_wave * 0.6, -290, 95)
        ctx.line_to(-210, 75)
        ctx.curve_to(-210, -20, -165, -85, -95, -135)
        ctx.close_path()
        ctx.fill()

    # Rounded PyxisLearn head (side-profile walking direction)
    hx, hy, hr_rad = 18.0, -455.0, 168.0
    ctx.set_source_rgb(sr, sg, sb)
    ctx.arc(hx, hy, hr_rad, 0, math.tau)
    ctx.fill()

    # Hair cap (lineless vector)
    ctx.set_source_rgb(hr, hg, hb)
    ctx.arc(hx - 14.0, hy - 14.0, hr_rad * 1.03, math.pi * 0.72, math.pi * 2.15)
    ctx.curve_to(hx + hr_rad * 0.45, hy - 35.0, hx - 25.0, hy - 25.0, hx - hr_rad * 0.72, hy + 80.0)
    ctx.close_path()
    ctx.fill()

    # Optional umbrella dome for rainy/moody transitions
    if style == "umbrella":
        ctx.set_source_rgb(ar * 0.92, ag * 0.92, ab * 0.92)
        ctx.move_to(-350, -490)
        ctx.curve_to(-280, -790, 280, -790, 350, -490)
        ctx.curve_to(190, -535, -190, -535, -350, -490)
        ctx.close_path()
        ctx.fill()

    # Subtle golden rim highlight on leading edge
    ctx.set_source_rgba(1.0, 0.92, 0.74, 0.28)
    ctx.set_line_width(14.0)
    ctx.arc(hx, hy, hr_rad - 4, -math.pi * 0.35, math.pi * 0.25)
    ctx.stroke()

    ctx.restore()


def transition_foreground_passerby_wipe(
    bgr_a: np.ndarray,
    bgr_b: np.ndarray,
    u: float,
    direction: int = 1,
    style: str = "stroller",
    coat_rgb=(0.14, 0.17, 0.28),
    accent_rgb=(0.94, 0.56, 0.24),
    skin_rgb=(0.92, 0.76, 0.62),
    hair_rgb=(0.18, 0.13, 0.12),
    blur_sigma: float = 15.0,
) -> np.ndarray:
    """
    Signature v15.4 Cinema Wipe: a PyxisLearn-styled character walks close in front of the camera
    with natural shallow-DoF Gaussian blur + subtle horizontal motion blur.
    As the passerby crosses center, the background cleanly wipes from bgr_a to bgr_b behind them!
    """
    H, W = bgr_a.shape[:2]
    u = max(0.0, min(1.0, float(u)))
    if u <= 0.001:
        return bgr_a.copy()
    if u >= 0.999:
        return bgr_b.copy()

    e = _smoothstep(u)
    # Character travels completely off-screen left -> completely off-screen right (or reverse)
    pad = 410.0
    cx = (-pad + e * (W + 2.0 * pad)) if direction >= 0 else ((W + pad) - e * (W + 2.0 * pad))

    # 1. Background wipe edge locked cleanly inside the passerby's torso center so the cut is 100% hidden!
    xs = np.arange(W, dtype=np.float32)[None, :]
    feather = 54.0
    if direction >= 0:
        bg_mask = np.clip((cx - xs) / feather + 0.5, 0.0, 1.0)
    else:
        bg_mask = np.clip((xs - cx) / feather + 0.5, 0.0, 1.0)
    bg_mask = bg_mask[:, :, None]
    bg = (bgr_b.astype(np.float32) * bg_mask + bgr_a.astype(np.float32) * (1.0 - bg_mask))

    # 2. Render foreground passerby on transparent Cairo surface
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    _draw_foreground_passerby(ctx, cx, H, direction, style, coat_rgb, accent_rgb, skin_rgb, hair_rgb, u)
    fg_bgra = _cairo_surf_to_bgra(surf, W, H).astype(np.float32)

    # 3. Apply natural foreground lens shallow-DoF Gaussian blur + subtle directional motion blur
    if blur_sigma > 0.5:
        fg_bgra = cv2.GaussianBlur(fg_bgra, (0, 0), sigmaX=blur_sigma, sigmaY=blur_sigma)
    speed_factor = math.sin(u * math.pi)
    mb_k = int(round(1 + speed_factor * 22))
    if mb_k >= 3:
        fg_bgra = _motion_blur_horiz(fg_bgra, mb_k)

    # 4. Premultiplied alpha composite over wiped background (Cairo ARGB32 is premultiplied BGRA on little-endian)
    alpha = np.clip(fg_bgra[:, :, 3:4] / 255.0, 0.0, 1.0)
    fg_bgr = fg_bgra[:, :, :3]
    out = fg_bgr + bg * (1.0 - alpha)
    return np.clip(out, 0, 255).astype(np.uint8)


def transition_leaf_or_petal_gust_wipe(
    bgr_a: np.ndarray,
    bgr_b: np.ndarray,
    u: float,
    kind: str = "golden_leaves",
    direction: int = 1,
) -> np.ndarray:
    """Wind gust of stylized Kurzgesagt leaves / cherry petals / glowing memo slips sweeping A -> B."""
    H, W = bgr_a.shape[:2]
    u = max(0.0, min(1.0, float(u)))
    if u <= 0.001:
        return bgr_a.copy()
    if u >= 0.999:
        return bgr_b.copy()

    e = _smoothstep(u)
    cx = (-160.0 + e * (W + 320.0)) if direction >= 0 else ((W + 160.0) - e * (W + 320.0))
    xs = np.arange(W, dtype=np.float32)[None, :]
    bg_mask = np.clip(((cx - xs) if direction >= 0 else (xs - cx)) / 140.0 + 0.5, 0.0, 1.0)[:, :, None]
    bg = bgr_b.astype(np.float32) * bg_mask + bgr_a.astype(np.float32) * (1.0 - bg_mask)

    palettes = {
        "golden_leaves": [(0.98, 0.72, 0.24), (0.94, 0.48, 0.20), (0.86, 0.34, 0.22), (1.0, 0.86, 0.42)],
        "cherry_petals": [(1.0, 0.78, 0.84), (0.98, 0.62, 0.74), (1.0, 0.90, 0.93), (0.94, 0.48, 0.64)],
        "memo_slips":    [(0.99, 0.97, 0.90), (0.96, 0.90, 0.72), (0.88, 0.95, 0.98), (1.0, 0.92, 0.60)],
    }
    cols = palettes.get(kind, palettes["golden_leaves"])

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    rng = np.random.default_rng(42)
    n_items = 34
    for i in range(n_items):
        y0 = float(rng.uniform(-40, H + 40))
        x_off = float(rng.uniform(-220, 220))
        sz = float(rng.uniform(26, 78))
        rot0 = float(rng.uniform(0, math.tau))
        spin = float(rng.uniform(-3.2, 3.2))
        px = cx + x_off
        py = y0 + math.sin(u * math.pi * 2.5 + i) * 42.0
        r, g, b = cols[i % len(cols)]
        ctx.save()
        ctx.translate(px, py)
        ctx.rotate(rot0 + spin * u)
        ctx.set_source_rgba(r, g, b, 0.92)
        if kind == "memo_slips":
            ctx.rectangle(-sz * 0.6, -sz * 0.38, sz * 1.2, sz * 0.76)
            ctx.fill()
        else:
            # Almond leaf / petal vector shape
            ctx.move_to(-sz * 0.65, 0)
            ctx.curve_to(-sz * 0.2, -sz * 0.48, sz * 0.3, -sz * 0.45, sz * 0.65, 0)
            ctx.curve_to(sz * 0.3, sz * 0.45, -sz * 0.2, sz * 0.48, -sz * 0.65, 0)
            ctx.close_path()
            ctx.fill()
        ctx.restore()

    fg_bgra = _cairo_surf_to_bgra(surf, W, H).astype(np.float32)
    fg_bgra = cv2.GaussianBlur(fg_bgra, (0, 0), sigmaX=5.5, sigmaY=5.5)
    fg_bgra = _motion_blur_horiz(fg_bgra, 15)
    alpha = np.clip(fg_bgra[:, :, 3:4] / 255.0, 0.0, 1.0)
    out = fg_bgra[:, :, :3] + bg * (1.0 - alpha)
    return np.clip(out, 0, 255).astype(np.uint8)


def transition_door_frame_wipe(
    bgr_a: np.ndarray,
    bgr_b: np.ndarray,
    u: float,
    direction: int = 1,
    frame_rgb=(0.10, 0.08, 0.13),
    blur_sigma: float = 10.0,
) -> np.ndarray:
    """Foreground architectural pillar / wooden doorway frame passing close across the lens."""
    H, W = bgr_a.shape[:2]
    u = max(0.0, min(1.0, float(u)))
    if u <= 0.001:
        return bgr_a.copy()
    if u >= 0.999:
        return bgr_b.copy()

    e = _smoothstep(u)
    bar_w = 240.0
    cx = (-bar_w + e * (W + 2.0 * bar_w)) if direction >= 0 else ((W + bar_w) - e * (W + 2.0 * bar_w))
    xs = np.arange(W, dtype=np.float32)[None, :]
    bg_mask = np.clip(((cx - xs) if direction >= 0 else (xs - cx)) / 24.0 + 0.5, 0.0, 1.0)[:, :, None]
    bg = bgr_b.astype(np.float32) * bg_mask + bgr_a.astype(np.float32) * (1.0 - bg_mask)

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    r, g, b = frame_rgb
    grad = cairo.LinearGradient(cx - bar_w * 0.5, 0, cx + bar_w * 0.5, 0)
    grad.add_color_stop_rgb(0.0, r * 0.7, g * 0.7, b * 0.7)
    grad.add_color_stop_rgb(0.5, r * 1.15, g * 1.15, b * 1.15)
    grad.add_color_stop_rgb(1.0, r * 0.65, g * 0.65, b * 0.65)
    ctx.set_source(grad)
    ctx.rectangle(cx - bar_w * 0.5, -20, bar_w, H + 40)
    ctx.fill()
    # Subtle warm highlight strip along inner bevel
    ctx.set_source_rgba(1.0, 0.88, 0.68, 0.18)
    ctx.rectangle(cx + (bar_w * 0.36 if direction >= 0 else -bar_w * 0.44), -20, 18, H + 40)
    ctx.fill()

    fg_bgra = _cairo_surf_to_bgra(surf, W, H).astype(np.float32)
    fg_bgra = cv2.GaussianBlur(fg_bgra, (0, 0), sigmaX=blur_sigma, sigmaY=blur_sigma)
    alpha = np.clip(fg_bgra[:, :, 3:4] / 255.0, 0.0, 1.0)
    out = fg_bgra[:, :, :3] + bg * (1.0 - alpha)
    return np.clip(out, 0, 255).astype(np.uint8)


def transition_whip_pan(
    bgr_a: np.ndarray,
    bgr_b: np.ndarray,
    u: float,
    direction: int = 1,
    axis: str = "x",
) -> np.ndarray:
    """Fast cinematic whip-pan with directional motion blur (no foreground object needed)."""
    H, W = bgr_a.shape[:2]
    u = max(0.0, min(1.0, float(u)))
    if u <= 0.001:
        return bgr_a.copy()
    if u >= 0.999:
        return bgr_b.copy()

    e = _smoothstep(u)
    canvas = np.zeros_like(bgr_a)
    if axis == "x":
        shift = int(round(e * W))
        if direction >= 0:
            if W - shift > 0:
                canvas[:, :W - shift] = bgr_a[:, shift:]
            if shift > 0:
                canvas[:, W - shift:] = bgr_b[:, :shift]
        else:
            if W - shift > 0:
                canvas[:, shift:] = bgr_a[:, :W - shift]
            if shift > 0:
                canvas[:, :shift] = bgr_b[:, W - shift:]
        blur_k = int(round(1 + math.sin(u * math.pi) * 44))
        return _motion_blur_horiz(canvas, blur_k)
    else:
        shift = int(round(e * H))
        if direction >= 0:
            if H - shift > 0:
                canvas[:H - shift, :] = bgr_a[shift:, :]
            if shift > 0:
                canvas[H - shift:, :] = bgr_b[:shift, :]
        else:
            if H - shift > 0:
                canvas[shift:, :] = bgr_a[:H - shift, :]
            if shift > 0:
                canvas[:shift, :] = bgr_b[H - shift:, :]
        blur_k = int(round(1 + math.sin(u * math.pi) * 48))
        return _motion_blur_vert(canvas, blur_k)


def transition_paper_plane_flyby(
    bgr_a: np.ndarray,
    bgr_b: np.ndarray,
    u: float,
    direction: int = 1,
) -> np.ndarray:
    """Close-up glowing paper plane sweeping diagonally across the lens to reveal the next scene."""
    H, W = bgr_a.shape[:2]
    u = max(0.0, min(1.0, float(u)))
    if u <= 0.001:
        return bgr_a.copy()
    if u >= 0.999:
        return bgr_b.copy()

    e = _smoothstep(u)
    cx = (-260.0 + e * (W + 520.0)) if direction >= 0 else ((W + 260.0) - e * (W + 520.0))
    cy = H * 0.52 - math.sin(u * math.pi) * 90.0
    xs = np.arange(W, dtype=np.float32)[None, :]
    bg_mask = np.clip(((cx - xs) if direction >= 0 else (xs - cx)) / 110.0 + 0.5, 0.0, 1.0)[:, :, None]
    bg = bgr_b.astype(np.float32) * bg_mask + bgr_a.astype(np.float32) * (1.0 - bg_mask)

    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    ctx.save()
    ctx.translate(cx, cy)
    if direction < 0:
        ctx.scale(-1.0, 1.0)
    ctx.rotate(-0.14)
    # Warm golden wake
    gg = cairo.RadialGradient(0, 0, 40, 0, 0, 320)
    gg.add_color_stop_rgba(0.0, 1.0, 0.92, 0.62, 0.65)
    gg.add_color_stop_rgba(1.0, 1.0, 0.86, 0.46, 0.0)
    ctx.set_source(gg); ctx.arc(0, 0, 320, 0, math.tau); ctx.fill()
    # Large crisp-to-blurred foreground paper plane
    ctx.set_source_rgb(1.0, 0.98, 0.94)
    ctx.move_to(260, 0); ctx.line_to(-210, -155); ctx.line_to(-115, 0); ctx.close_path(); ctx.fill()
    ctx.set_source_rgb(0.98, 0.82, 0.48)
    ctx.move_to(260, 0); ctx.line_to(-115, 0); ctx.line_to(-210, 140); ctx.close_path(); ctx.fill()
    ctx.restore()

    fg_bgra = _cairo_surf_to_bgra(surf, W, H).astype(np.float32)
    fg_bgra = cv2.GaussianBlur(fg_bgra, (0, 0), sigmaX=7.0, sigmaY=7.0)
    fg_bgra = _motion_blur_horiz(fg_bgra, 17)
    alpha = np.clip(fg_bgra[:, :, 3:4] / 255.0, 0.0, 1.0)
    out = fg_bgra[:, :, :3] + bg * (1.0 - alpha)
    return np.clip(out, 0, 255).astype(np.uint8)


def transition_bokeh_bloom_or_blink(
    bgr_a: np.ndarray,
    bgr_b: np.ndarray,
    u: float,
    mode: str = "golden_bloom",
) -> np.ndarray:
    """Pure optical transitions without foreground objects: warm bokeh bloom or gentle eyelid blink."""
    H, W = bgr_a.shape[:2]
    u = max(0.0, min(1.0, float(u)))
    if u <= 0.001:
        return bgr_a.copy()
    if u >= 0.999:
        return bgr_b.copy()

    e = _smoothstep(u)
    base = bgr_a.astype(np.float32) * (1.0 - e) + bgr_b.astype(np.float32) * e
    peak = math.sin(u * math.pi) ** 1.35

    if mode == "eyelid_blink":
        # Top and bottom soft darkened eyelids closing gently at u=0.5
        ys = np.arange(H, dtype=np.float32)[:, None]
        close_h = (H * 0.52) * peak
        top_lid = np.clip((close_h - ys) / 48.0 + 0.5, 0.0, 1.0)
        bot_lid = np.clip((ys - (H - close_h)) / 48.0 + 0.5, 0.0, 1.0)
        lid = np.maximum(top_lid, bot_lid)[:, :, None]
        out = base * (1.0 - lid * 0.94) + np.array([22.0, 16.0, 14.0], dtype=np.float32) * (lid * 0.94)
        return np.clip(out, 0, 255).astype(np.uint8)

    # Default: warm golden bokeh bloom
    sig = max(0.5, peak * 18.0)
    blurred = cv2.GaussianBlur(base, (0, 0), sigmaX=sig, sigmaY=sig)
    warm = np.array([150.0, 218.0, 255.0], dtype=np.float32)  # warm peach-gold in BGR
    out = blurred * (1.0 - 0.36 * peak) + warm * (0.36 * peak)
    return np.clip(out, 0, 255).astype(np.uint8)






def _draw_lamppost_vector(ctx: cairo.Context, seam_x: float, H: int, pole_w: float, pole_rgb, glow_rgb):
    """Shared sculpted PyxisLearn lakeside/street lamppost used both as in-scene foreground edge anchor and pan wipe."""
    pr, pg, pb = pole_rgb
    gr, gg, gb = glow_rgb
    lg = cairo.RadialGradient(seam_x, 240.0, 24.0, seam_x, 240.0, 310.0)
    lg.add_color_stop_rgba(0.0, gr, gg, gb, 0.72)
    lg.add_color_stop_rgba(0.42, gr, gg * 0.92, gb * 0.72, 0.26)
    lg.add_color_stop_rgba(1.0, gr, gg, gb, 0.0)
    ctx.set_source(lg)
    ctx.arc(seam_x, 240.0, 310.0, 0, math.tau)
    ctx.fill()

    col_grad = cairo.LinearGradient(seam_x - pole_w * 0.5, 0, seam_x + pole_w * 0.5, 0)
    col_grad.add_color_stop_rgb(0.0, pr * 0.65, pg * 0.65, pb * 0.70)
    col_grad.add_color_stop_rgb(0.32, pr * 1.45, pg * 1.45, pb * 1.55)
    col_grad.add_color_stop_rgb(0.75, pr * 0.92, pg * 0.92, pb * 0.98)
    col_grad.add_color_stop_rgb(1.0, pr * 0.55, pg * 0.55, pb * 0.62)
    ctx.set_source(col_grad)
    ctx.rectangle(seam_x - pole_w * 0.5, -20, pole_w, H + 40)
    ctx.fill()

    ctx.set_source_rgb(pr * 1.25, pg * 1.25, pb * 1.35)
    ctx.rectangle(seam_x - pole_w * 0.68, 355, pole_w * 1.36, 36)
    ctx.rectangle(seam_x - pole_w * 0.60, 400, pole_w * 1.20, 18)
    ctx.rectangle(seam_x - pole_w * 0.80, 940, pole_w * 1.60, 48)
    ctx.fill()

    ctx.set_source_rgba(gr, gg, gb, 0.95)
    ctx.rectangle(seam_x - pole_w * 0.68, 138, pole_w * 1.36, 212)
    ctx.fill()
    core = cairo.RadialGradient(seam_x, 238, 10, seam_x, 238, 95)
    core.add_color_stop_rgba(0.0, 1.0, 0.99, 0.92, 0.95)
    core.add_color_stop_rgba(1.0, gr, gg, gb, 0.0)
    ctx.set_source(core)
    ctx.arc(seam_x, 238, 95, 0, math.tau)
    ctx.fill()

    ctx.set_source_rgb(pr * 0.82, pg * 0.82, pb * 0.90)
    ctx.move_to(seam_x - pole_w * 0.92, 142)
    ctx.line_to(seam_x, 48)
    ctx.line_to(seam_x + pole_w * 0.92, 142)
    ctx.close_path()
    ctx.fill()
    ctx.rectangle(seam_x - 12, 138, 24, 212)
    ctx.rectangle(seam_x - pole_w * 0.72, 138, 16, 212)
    ctx.rectangle(seam_x + pole_w * 0.72 - 16, 138, 16, 212)
    ctx.fill()

    ctx.set_source_rgba(gr, gg, gb, 0.30)
    ctx.rectangle(seam_x - pole_w * 0.42, 392, 16, H - 380)
    ctx.fill()


def draw_scene_edge_anchor(
    surf: cairo.ImageSurface,
    W: int,
    H: int,
    kind: str = "lamppost",
    side: str = "right",
    pole_rgb=(0.10, 0.12, 0.19),
    glow_rgb=(1.0, 0.87, 0.56),
    blur_sigma: float = 4.2,
    reveal_px: float = 46.0,
    cam_zoom: float = 1.0,
    cam_fx: float | None = None,
    depth_parallax: float = 1.32,
):
    """
    v16.7.0 World-Space Organic Foreground Anchor:
    Anchored at fixed world_x (NOT glued to screen!). When the camera zooms in (cam_zoom > 1.0),
    the lamppost naturally drifts outward toward the screen edge, scales slightly larger, and
    softens with deeper shallow-DoF lens blur via `world_optics_physics.project_foreground_object`.
    """
    pole_w = 156.0
    world_x = (W + pole_w * 0.5 - reveal_px) if side == "right" else (-pole_w * 0.5 + reveal_px)
    fx = W * 0.5 if cam_fx is None else float(cam_fx)
    proj = wop.project_foreground_object(
        world_x, W, fx, cam_zoom, depth_parallax=depth_parallax, base_blur=blur_sigma, blur_zoom_gain=18.0
    )
    if not proj["visible"]:
        return

    fg_surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    fctx = cairo.Context(fg_surf)
    x_c = proj["screen_x"]
    pw_s = pole_w * min(1.35, proj["scale"])
    if kind == "door_frame":
        fctx.set_source_rgb(*pole_rgb)
        fctx.rectangle(x_c - pw_s * 0.5, -20, pw_s, H + 40)
        fctx.fill()
    else:
        _draw_lamppost_vector(fctx, x_c, H, pw_s, pole_rgb, glow_rgb)

    fg_bgra = _cairo_surf_to_bgra(fg_surf, W, H).astype(np.float32)
    if proj["blur_sigma"] > 0.5:
        fg_bgra = cv2.GaussianBlur(fg_bgra, (0, 0), sigmaX=proj["blur_sigma"], sigmaY=proj["blur_sigma"])

    dst = np.frombuffer(surf.get_data(), dtype=np.uint8).reshape((H, W, 4))
    alpha = np.clip(fg_bgra[:, :, 3:4] / 255.0, 0.0, 1.0)
    blended = fg_bgra[:, :, :3] + dst[:, :, :3].astype(np.float32) * (1.0 - alpha)
    dst[:, :, :3] = np.clip(blended, 0, 255).astype(np.uint8)
    surf.mark_dirty()


def transition_lamppost_pan_wipe(
    bgr_a: np.ndarray,
    bgr_b: np.ndarray,
    u: float,
    direction: int = 1,
    pole_rgb=(0.10, 0.12, 0.19),
    glow_rgb=(1.0, 0.87, 0.56),
    blur_sigma: float = 5.2,
    start_x: float | None = None,
    pole_scale: float = 1.0,
) -> np.ndarray:
    """
    v16.7.0 Calm Cinematic Sliding-Scene Lamppost Pan Wipe:
    Uses quintic smooth ease-in-out (zero sudden jolt) so the camera gently glides sideways
    past a clearly readable, warm-glowing PyxisLearn lakeside lamppost (soft foreground DoF blur,
    never muddy), invisibly wiping Scene A -> Scene B or Frame 0 for a buttery infinite loop.
    """
    H, W = bgr_a.shape[:2]
    u = max(0.0, min(1.0, float(u)))
    if u <= 0.001:
        return bgr_a.copy()
    if u >= 0.999:
        return bgr_b.copy()

    # Quintic smootherstep: ultra-gentle acceleration out of ending hold & gentle settle into Frame 0!
    e = u * u * u * (u * (u * 6.0 - 15.0) + 10.0)
    speed = 30.0 * (u * u) * ((1.0 - u) ** 2) / 1.875  # normalized 0..1 peak at u=0.5

    # 1. Calm horizontal pan slide of Scene A -> Scene B
    pan_px = int(round(e * W))
    bg = np.zeros_like(bgr_a, dtype=np.float32)
    if direction >= 0:
        if W - pan_px > 0:
            bg[:, :W - pan_px] = bgr_a[:, pan_px:]
        if pan_px > 0:
            bg[:, W - pan_px:] = bgr_b[:, :pan_px]
        sx0 = float(W + 32.0) if start_x is None else float(start_x)
        seam_x = float(sx0 - e * (sx0 + 135.0))
    else:
        if W - pan_px > 0:
            bg[:, pan_px:] = bgr_a[:, :W - pan_px]
        if pan_px > 0:
            bg[:, :pan_px] = bgr_b[:, W - pan_px:]
        sx0 = float(-32.0) if start_x is None else float(start_x)
        seam_x = float(sx0 + e * ((W - sx0) + 135.0))

    bg_blur_k = int(round(1 + speed * 6))
    if bg_blur_k >= 3:
        bg = _motion_blur_horiz(bg, bg_blur_k)

    # 2. Clearly sculpted, graceful PyxisLearn lamppost tracking smoothly over seam_x
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    pr, pg, pb = pole_rgb
    gr, gg, gb = glow_rgb

    pole_w = 156.0 * min(1.35, float(pole_scale))
    # Warm lantern halo
    lg = cairo.RadialGradient(seam_x, 240.0, 24.0, seam_x, 240.0, 310.0)
    lg.add_color_stop_rgba(0.0, gr, gg, gb, 0.72)
    lg.add_color_stop_rgba(0.42, gr, gg * 0.92, gb * 0.72, 0.26)
    lg.add_color_stop_rgba(1.0, gr, gg, gb, 0.0)
    ctx.set_source(lg)
    ctx.arc(seam_x, 240.0, 310.0, 0, math.tau)
    ctx.fill()

    # Main cast-iron column with clean cylindrical shading
    col_grad = cairo.LinearGradient(seam_x - pole_w * 0.5, 0, seam_x + pole_w * 0.5, 0)
    col_grad.add_color_stop_rgb(0.0, pr * 0.65, pg * 0.65, pb * 0.70)
    col_grad.add_color_stop_rgb(0.32, pr * 1.45, pg * 1.45, pb * 1.55)
    col_grad.add_color_stop_rgb(0.75, pr * 0.92, pg * 0.92, pb * 0.98)
    col_grad.add_color_stop_rgb(1.0, pr * 0.55, pg * 0.55, pb * 0.62)
    ctx.set_source(col_grad)
    ctx.rectangle(seam_x - pole_w * 0.5, -20, pole_w, H + 40)
    ctx.fill()

    # Sculpted decorative base & lantern neck rings
    ctx.set_source_rgb(pr * 1.25, pg * 1.25, pb * 1.35)
    ctx.rectangle(seam_x - pole_w * 0.68, 355, pole_w * 1.36, 36)
    ctx.rectangle(seam_x - pole_w * 0.60, 400, pole_w * 1.20, 18)
    ctx.rectangle(seam_x - pole_w * 0.80, 940, pole_w * 1.60, 48)
    ctx.fill()

    # Glowing multi-pane glass lantern (readable, warm, Kurzgesagt-clean!)
    ctx.set_source_rgba(gr, gg, gb, 0.95)
    ctx.rectangle(seam_x - pole_w * 0.68, 138, pole_w * 1.36, 212)
    ctx.fill()
    # Bright inner bulb core
    core = cairo.RadialGradient(seam_x, 238, 10, seam_x, 238, 95)
    core.add_color_stop_rgba(0.0, 1.0, 0.99, 0.92, 0.95)
    core.add_color_stop_rgba(1.0, gr, gg, gb, 0.0)
    ctx.set_source(core)
    ctx.arc(seam_x, 238, 95, 0, math.tau)
    ctx.fill()

    # Lantern roof spire + crisp vertical mullions
    ctx.set_source_rgb(pr * 0.82, pg * 0.82, pb * 0.90)
    ctx.move_to(seam_x - pole_w * 0.92, 142)
    ctx.line_to(seam_x, 48)
    ctx.line_to(seam_x + pole_w * 0.92, 142)
    ctx.close_path()
    ctx.fill()
    ctx.rectangle(seam_x - 12, 138, 24, 212)
    ctx.rectangle(seam_x - pole_w * 0.72, 138, 16, 212)
    ctx.rectangle(seam_x + pole_w * 0.72 - 16, 138, 16, 212)
    ctx.fill()

    # Warm golden rim reflection on iron edge
    ctx.set_source_rgba(gr, gg, gb, 0.30)
    ctx.rectangle(seam_x - pole_w * 0.42, 392, 16, H - 380)
    ctx.fill()

    fg_bgra = _cairo_surf_to_bgra(surf, W, H).astype(np.float32)
    if blur_sigma > 0.5:
        fg_bgra = cv2.GaussianBlur(fg_bgra, (0, 0), sigmaX=blur_sigma, sigmaY=blur_sigma)
    fg_blur_k = int(round(1 + speed * 7))
    if fg_blur_k >= 3:
        fg_bgra = _motion_blur_horiz(fg_bgra, fg_blur_k)

    alpha = np.clip(fg_bgra[:, :, 3:4] / 255.0, 0.0, 1.0)
    out = fg_bgra[:, :, :3] + bg * (1.0 - alpha)
    return np.clip(out, 0, 255).astype(np.uint8)


def apply_cinema_transition(
    bgr_a: np.ndarray,
    bgr_b: np.ndarray,
    u: float,
    kind: str = "passerby_wipe",
    **kwargs,
) -> np.ndarray:
    """Unified dispatcher so every episode can select a fresh, story-matched transition or seamless loop."""
    if kind == "lamppost_pan_wipe":
        return transition_lamppost_pan_wipe(bgr_a, bgr_b, u, **kwargs)
    if kind == "passerby_wipe":
        return transition_foreground_passerby_wipe(bgr_a, bgr_b, u, **kwargs)
    if kind == "leaf_gust":
        return transition_leaf_or_petal_gust_wipe(bgr_a, bgr_b, u, **kwargs)
    if kind == "door_wipe":
        return transition_door_frame_wipe(bgr_a, bgr_b, u, **kwargs)
    if kind == "whip_pan":
        return transition_whip_pan(bgr_a, bgr_b, u, **kwargs)
    if kind == "paper_plane":
        return transition_paper_plane_flyby(bgr_a, bgr_b, u, **kwargs)
    if kind in ("golden_bloom", "eyelid_blink"):
        return transition_bokeh_bloom_or_blink(bgr_a, bgr_b, u, mode=kind)
    import transition_library as _tl
    key = kind if kind in _tl.LIBRARY else "trans." + str(kind)
    if key in _tl.LIBRARY:
        return _tl.LIBRARY[key]["fn"](bgr_a, bgr_b, u, **kwargs)
    return transition_foreground_passerby_wipe(bgr_a, bgr_b, u, **kwargs)
