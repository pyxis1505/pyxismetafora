#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
PYXISMETAFORA v15.0 — LIVING BACKGROUND EXTRAS (NATURAL AMBIENT PEOPLE & ACTIVITIES)
Brings indoor & outdoor worlds alive with depth-hazed, low-contrast background characters
and activities that NEVER steal focus from the main actors:
- walking_pedestrians (with optional rain umbrellas & walking leg cycle)
- cafe_patrons (distant seated couple chatting / sipping)
- cyclist_passby (smooth bicycle with spinning wheels)
- park_jogger (gentle morning jogger along park/boardwalk)
- commuters_waiting (station / crosswalk silhouettes checking phones)
- distant_boat_and_birds (drifting sailboat on lake + soaring birds)
"""
import math
import numpy as np
import cv2
import world_optics_physics as wop
import cairo


def _rrect(ctx, x, y, w, h, r):
    r = min(r, w * 0.5, h * 0.5)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def _draw_mini_person(ctx, x: float, foot_y: float, scale: float, col: tuple, alpha: float,
                      walk_phase: float = 0.0, facing: int = 1, umbrella_col: tuple | None = None):
    """Clean Kurzgesagt depth-hazed background silhouette person with natural leg stride."""
    ctx.save()
    ctx.translate(x, foot_y)
    ctx.scale(scale * facing, scale)
    stride = math.sin(walk_phase) * 9.0
    bob = abs(math.sin(walk_phase)) * 2.2
    ctx.set_source_rgba(col[0], col[1], col[2], alpha)
    # Legs
    ctx.set_line_width(6.5); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(-2, -26 - bob); ctx.line_to(-2 - stride, -2)
    ctx.move_to(2, -26 - bob); ctx.line_to(2 + stride, -2); ctx.stroke()
    # Torso coat
    _rrect(ctx, -10, -58 - bob, 20, 35, 8); ctx.fill()
    # Head
    ctx.arc(0, -68 - bob, 9.5, 0, math.tau); ctx.fill()
    # Optional rain umbrella
    if umbrella_col is not None:
        ctx.set_source_rgba(col[0], col[1], col[2], alpha * 0.85)
        ctx.set_line_width(2.2)
        ctx.move_to(7, -46 - bob); ctx.line_to(9, -90 - bob); ctx.stroke()
        ctx.set_source_rgba(umbrella_col[0], umbrella_col[1], umbrella_col[2], alpha * 0.92)
        ctx.arc(9, -86 - bob, 26, math.pi, math.tau); ctx.close_path(); ctx.fill()
    ctx.restore()


def draw_background_extras(
    ctx,
    W: int,
    H: int,
    gy: float,
    t: float,
    kind: str = "walking_pedestrians",
    tint_rgb: tuple = (0.14, 0.18, 0.28),
    alpha: float = 0.52,
    count: int = 3,
    rain: bool = False,
    cam_x: float = 0.0,
):
    """Draws soft depth-hazed living background extras for any world (never steals hero focus)."""
    ctx.save()
    if kind == "walking_pedestrians":
        umb_cols = [(0.78, 0.34, 0.38), (0.30, 0.62, 0.72), (0.84, 0.66, 0.30)]
        for i in range(max(1, count)):
            direction = 1 if (i % 2 == 0) else -1
            spd = 36.0 + (i % 3) * 11.0
            span = W + 240.0
            raw_x = (i * 235.0 + t * spd * direction - cam_x * 0.65) % span - 120.0
            sc = 0.56 + (i % 2) * 0.08
            u_col = umb_cols[i % len(umb_cols)] if rain else None
            _draw_mini_person(ctx, raw_x, gy - 4.0, sc, tint_rgb, alpha,
                              walk_phase=t * 5.2 + i * 1.7, facing=direction, umbrella_col=u_col)

    elif kind == "park_jogger":
        for i in range(max(1, min(2, count))):
            spd = 84.0 + i * 18.0
            px = ((i * 390.0 + t * spd - cam_x * 0.7) % (W + 280.0)) - 140.0
            _draw_mini_person(ctx, px, gy - 6.0, 0.52, tint_rgb, alpha * 0.85,
                              walk_phase=t * 9.5 + i * 2.1, facing=1, umbrella_col=None)

    elif kind == "cyclist_passby":
        spd = 132.0
        bx = ((140.0 + t * spd - cam_x * 0.75) % (W + 380.0)) - 190.0
        by = gy - 4.0
        ctx.save(); ctx.translate(bx, by); ctx.scale(0.68, 0.68)
        ctx.set_source_rgba(tint_rgb[0], tint_rgb[1], tint_rgb[2], alpha)
        ctx.set_line_width(3.2)
        # Spinning wheels
        for wx in (-22, 22):
            ctx.arc(wx, -14, 13, 0, math.tau); ctx.stroke()
            ang = t * 8.0
            ctx.set_line_width(1.4)
            ctx.move_to(wx - math.cos(ang) * 12, -14 - math.sin(ang) * 12)
            ctx.line_to(wx + math.cos(ang) * 12, -14 + math.sin(ang) * 12); ctx.stroke()
            ctx.set_line_width(3.2)
        # Frame + rider
        ctx.move_to(-22, -14); ctx.line_to(-2, -32); ctx.line_to(22, -14); ctx.move_to(-2, -32); ctx.line_to(14, -36); ctx.stroke()
        _rrect(ctx, -10, -64, 18, 28, 7); ctx.fill()
        ctx.arc(2, -73, 8.5, 0, math.tau); ctx.fill()
        ctx.restore()

    elif kind == "cafe_patrons":
        for px in (110.0, W - 110.0)[:max(1, min(2, count))]:
            ctx.save(); ctx.translate(px, gy - 14.0); ctx.scale(0.62, 0.62)
            ctx.set_source_rgba(tint_rgb[0], tint_rgb[1], tint_rgb[2], alpha * 0.78)
            _rrect(ctx, -28, -32, 56, 8, 3); ctx.fill()
            ctx.rectangle(-4, -24, 8, 24); ctx.fill()
            nod = math.sin(t * 2.4 + px) * 2.5
            _rrect(ctx, -34, -64, 18, 34, 7); ctx.fill()
            ctx.arc(-24, -74 + nod, 9, 0, math.tau); ctx.fill()
            _rrect(ctx, 16, -64, 18, 34, 7); ctx.fill()
            ctx.arc(24, -74 - nod, 9, 0, math.tau); ctx.fill()
            ctx.restore()

    elif kind == "commuters_waiting":
        xs = [125.0, 290.0, 560.0][:max(1, min(3, count))]
        for idx, px in enumerate(xs):
            sway = math.sin(t * 1.1 + idx * 1.9) * 1.5
            _draw_mini_person(ctx, px + sway, gy - 4.0, 0.58, tint_rgb, alpha * 0.80,
                              walk_phase=0.0, facing=(1 if idx % 2 == 0 else -1))

    elif kind == "distant_boat_and_birds":
        # Gentle drifting sailboat on horizon lake + soaring distant birds
        bx = 140.0 + ((t * 10.5) % (W - 220.0))
        by = gy - 118.0 + math.sin(t * 1.8) * 2.0
        ctx.set_source_rgba(tint_rgb[0], tint_rgb[1], tint_rgb[2], alpha * 0.85)
        ctx.move_to(bx - 18, by); ctx.line_to(bx + 18, by); ctx.line_to(bx + 12, by + 7); ctx.line_to(bx - 12, by + 7); ctx.close_path(); ctx.fill()
        ctx.set_source_rgba(1.0, 0.92, 0.78, alpha * 0.78)
        ctx.move_to(bx, by - 24); ctx.line_to(bx + 13, by - 2); ctx.line_to(bx, by - 2); ctx.close_path(); ctx.fill()
        ctx.set_source_rgba(1.0, 0.84, 0.62, alpha * 0.55)
        ctx.move_to(bx - 2, by - 20); ctx.line_to(bx - 11, by - 2); ctx.line_to(bx - 2, by - 2); ctx.close_path(); ctx.fill()
        # Distant gliding birds
        for bi, (bx0, by0, spd, sc, ph) in enumerate([(85, 225, 22.0, 0.90, 0.0), (132, 252, 19.5, 0.74, 1.3), (490, 295, 17.5, 0.80, 2.4)]):
            gx = (bx0 + t * spd) % (W + 80) - 40
            gy_b = by0 + math.sin(t * 2.1 + ph) * 6.0
            flap = math.sin(t * 6.2 + ph) * 5.0 * sc
            ctx.set_source_rgba(tint_rgb[0], tint_rgb[1], tint_rgb[2], alpha * 0.88)
            ctx.set_line_width(2.0 * sc); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
            ctx.move_to(gx - 10 * sc, gy_b - flap)
            ctx.curve_to(gx - 4 * sc, gy_b - 4 * sc, gx - 1 * sc, gy_b - 1 * sc, gx, gy_b)
            ctx.curve_to(gx + 1 * sc, gy_b - 1 * sc, gx + 4 * sc, gy_b - 4 * sc, gx + 10 * sc, gy_b - flap)
            ctx.stroke()

    ctx.restore()


# =============================================================================
# v16.7.0 LIVING REAL-WORLD CROWD (TRUE PYXISLEARN STUDIO-RIG EXTRAS + TRAIN + PUDDLES)
# =============================================================================
def draw_rain_puddle_reflections(ctx: cairo.Context, W: int, gy: float, t: float, cam_x: float = 0.0,
                                 glow_cols=((1.0, 0.80, 0.44), (0.38, 0.84, 0.98))):
    """Realistic wet-ground city/platform reflections + animated raindrop ripple rings."""
    ctx.save()
    puddles = [
        (135.0, gy + 58.0, 74.0, 14.0, 0),
        (465.0, gy + 88.0, 92.0, 16.0, 1),
        (640.0, gy + 44.0, 62.0, 12.0, 0),
        (295.0, gy + 128.0, 84.0, 15.0, 1),
    ]
    for wx, py, rx, ry, ci in puddles:
        px = (wx - cam_x * 0.95) % (W + 220.0) - 110.0
        r, g, b = glow_cols[ci % len(glow_cols)]
        # Wet sheen ellipse
        ctx.save(); ctx.translate(px, py); ctx.scale(1.0, ry / max(1.0, rx))
        gd = cairo.RadialGradient(0, 0, rx * 0.1, 0, 0, rx)
        gd.add_color_stop_rgba(0.0, r, g, b, 0.22)
        gd.add_color_stop_rgba(0.7, r * 0.7, g * 0.7, b * 0.8, 0.10)
        gd.add_color_stop_rgba(1.0, 0.05, 0.08, 0.15, 0.0)
        ctx.set_source(gd); ctx.arc(0, 0, rx, 0, math.tau); ctx.fill()
        # Expanding raindrop ripple ring
        rp = (t * 1.15 + ci * 0.45 + wx * 0.01) % 1.0
        ctx.set_source_rgba(0.88, 0.94, 1.0, (1.0 - rp) * 0.28)
        ctx.set_line_width(1.6)
        ctx.arc(math.sin(wx) * 14.0, 0.0, 8.0 + rp * (rx * 0.52), 0, math.tau); ctx.stroke()
        ctx.restore()
    ctx.restore()


def draw_passing_commuter_train(ctx: cairo.Context, W: int, gy: float, t: float, period_s: float = 9.5):
    """Warmly lit stylized commuter train gliding past behind the station platform with headlights & glowing windows."""
    phase = (t % period_s) / period_s
    # Train passes across screen during phase 0.12 -> 0.58
    if not (0.10 <= phase <= 0.62):
        return
    u = (phase - 0.10) / 0.52
    train_len = 1180.0
    tx = W + 140.0 - u * (W + train_len + 280.0)
    ty = gy - 172.0
    th = 112.0

    ctx.save()
    # Soft headlight beam sweeping ahead of train
    hb = cairo.LinearGradient(tx - 160, ty + th * 0.6, tx, ty + th * 0.6)
    hb.add_color_stop_rgba(0.0, 1.0, 0.94, 0.74, 0.0)
    hb.add_color_stop_rgba(1.0, 1.0, 0.94, 0.74, 0.36)
    ctx.set_source(hb)
    ctx.move_to(tx, ty + 35); ctx.line_to(tx - 175, ty + 10); ctx.line_to(tx - 175, ty + th + 10); ctx.line_to(tx, ty + th - 12)
    ctx.close_path(); ctx.fill()

    # Train body (sleek modern silver-navy commuter cars)
    ctx.set_source_rgba(0.14, 0.18, 0.28, 0.92)
    ctx.rectangle(tx, ty, train_len, th); ctx.fill()
    # Accent stripe
    ctx.set_source_rgba(0.96, 0.68, 0.30, 0.85)
    ctx.rectangle(tx, ty + th - 26, train_len, 8); ctx.fill()
    # Warm glowing passenger windows + silhouettes inside
    for wi in range(12):
        wx = tx + 34 + wi * 92
        if wx + 66 < -20 or wx > W + 20:
            continue
        ctx.set_source_rgba(1.0, 0.88, 0.58, 0.76)
        ctx.rectangle(wx, ty + 20, 62, 42); ctx.fill()
        if wi % 2 == 0:
            ctx.set_source_rgba(0.16, 0.18, 0.28, 0.52)
            ctx.arc(wx + 24, ty + 44, 8, 0, math.tau); ctx.fill()
            ctx.arc(wx + 44, ty + 47, 7, 0, math.tau); ctx.fill()
    ctx.restore()


def draw_living_crowd(
    ctx: cairo.Context,
    W: int,
    H: int,
    gy: float,
    t: float,
    rig_module,
    ad_module,
    mood_dict: dict,
    kind: str = "city_crowd",
    cam_x: float = 0.0,
    hero_scale: float = 1.65,
    hero_xs: list[float] | None = None,
):
    """
    v16.7.0 Perspective-Accurate, Zero-Slip Living Studio-Rig Crowd:
    - Every extra walks strictly ON the extended ground plane (`gy - 22 .. gy - 6`, never floating in sky/sea).
    - Every extra's `walk_phase` is locked mathematically to their true world travel distance via
      `wop.compute_exact_walk_phase(abs(vx) * t, eff_scale)` -> ZERO foot skating or floating!
    """
    tint = mood_dict.get("sky_mid", (0.14, 0.18, 0.30))
    rim = mood_dict.get("rim", (1.0, 0.86, 0.58))

    if kind == "station_commuters":
        specs = [
            ("nina",  0.66, gy - 18.0,  95.0,   0.0,  1, "neutral", "calm"),
            ("omar",  0.70, gy - 12.0, 355.0, -52.0, -1, "walk",    "calm"),
            ("hana",  0.66, gy - 18.0, 595.0,   0.0, -1, "neutral", "thoughtful"),
            ("elena", 0.72, gy - 8.0,  180.0,  58.0,  1, "walk",    "warm"),
        ]
    elif kind == "coastal_strollers":
        specs = [
            ("hana",  0.64, gy - 16.0, 120.0,  46.0,  1, "walk", "happy"),
            ("omar",  0.67, gy - 10.0, 560.0, -44.0, -1, "walk", "warm"),
            ("elena", 0.62, gy - 18.0, 380.0,  38.0,  1, "walk", "calm"),
        ]
    else:
        # city_crowd: distant & mid-back sidewalk pedestrians (true world-space velocity!)
        specs = [
            ("nina",  0.68, gy - 18.0,  80.0,  54.0,  1, "walk", "calm"),
            ("omar",  0.72, gy - 10.0, 540.0, -64.0, -1, "walk", "serious"),
            ("hana",  0.64, gy - 22.0, 290.0, -48.0, -1, "walk", "warm"),
            ("elena", 0.71, gy - 12.0, 640.0,  58.0,  1, "walk", "calm"),
            ("kai",   0.66, gy - 19.0, 410.0,  46.0,  1, "walk", "thoughtful"),
        ]

    # Sort back-to-front by y_pos so nearer background extras occlude farther ones cleanly
    specs = sorted(specs, key=lambda s: s[2])

    ctx.save()
    for idx, (cname, sc_mul, y_pos, x0, vx, facing, act, expr) in enumerate(specs):
        pr = ad_module.get_cast_preset(cname, rig_module)
        eff_scale = hero_scale * sc_mul
        # Parallax depth factor matches scale so ground-plane sliding stays optically locked!
        depth_p = sc_mul
        span = W + 260.0
        px = ((x0 + vx * t - cam_x * depth_p) % span) - 130.0
        if px < -95 or px > W + 95:
            continue
        # True zero-slip walk phase locked to actual distance walked along the sidewalk
        wph = (wop.compute_exact_walk_phase(abs(vx) * t, eff_scale) + idx * 1.7) if act == "walk" else None
        rig_module.draw_studio_character(
            ctx, px, y_pos, "mentor", act, expr, t, (t * 92 / 60.0) % 1.0,
            facing=facing, scale=eff_scale, seated=False,
            walk_phase=wph, walk_blend=(1.0 if act == "walk" else 0.0),
            rim_col=rim, light_dir_x=0.35 * facing,
            ambient_tint=tint, ambient_mix=0.48, custom_preset=pr,
        )
    ctx.restore()


def draw_foreground_depth_passersby(
    surf: cairo.ImageSurface,
    W: int,
    H: int,
    t: float,
    pass_windows: list[tuple[float, float, int, tuple[float, float, float], tuple[float, float, float]]],
    blur_sigma: float = 11.5,
):
    """
    v16.7.0 Foreground Shallow-DoF Blurred Passersby:
    Periodically glides a large, close-to-lens out-of-focus PyxisLearn silhouette (lower/shoulder framing
    so hero faces & dialogue bubbles stay readable!) past the camera for authentic 3-plane cinema depth.
    Each item in `pass_windows`: (t_start, dur_s, direction (+1|-1), coat_rgb, accent_rgb).
    """
    active = None
    for t0, dur, direction, coat_rgb, acc_rgb in pass_windows:
        if t0 <= t <= t0 + dur:
            active = ((t - t0) / max(0.2, dur), direction, coat_rgb, acc_rgb)
            break
    if active is None:
        return

    u, direction, coat_rgb, acc_rgb = active
    pad = 240.0
    cx = (-pad + u * (W + 2.0 * pad)) if direction >= 0 else ((W + pad) - u * (W + 2.0 * pad))
    bob = math.sin(u * math.pi * 4.0) * 14.0

    fg = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(fg)
    cr, cg, cb = coat_rgb
    ar, ag, ab = acc_rgb

    ctx.save()
    # Positioned in lower foreground (shoulder + back of head passing below bubble zone!)
    ctx.translate(cx, H * 0.86 + bob)
    if direction < 0:
        ctx.scale(-1.0, 1.0)
    # Rounded foreground coat torso
    ctx.set_source_rgba(cr, cg, cb, 0.90)
    ctx.move_to(-135, -145); ctx.curve_to(-155, 60, -160, 260, -145, 340)
    ctx.line_to(145, 340); ctx.curve_to(160, 260, 155, 60, 135, -145)
    ctx.curve_to(70, -190, -70, -190, -135, -145); ctx.close_path(); ctx.fill()
    # Scarf accent
    ctx.set_source_rgba(ar, ag, ab, 0.92)
    ctx.move_to(-105, -155); ctx.curve_to(0, -110, 60, -115, 105, -150)
    ctx.curve_to(115, -100, 80, -72, 0, -70); ctx.curve_to(-80, -72, -115, -105, -105, -155); ctx.close_path(); ctx.fill()
    # Head silhouette passing cleanly near lower-mid frame
    ctx.set_source_rgba(0.16, 0.13, 0.15, 0.92)
    ctx.arc(8, -255, 86, 0, math.tau); ctx.fill()
    ctx.restore()

    fg_bgra = np.frombuffer(fg.get_data(), dtype=np.uint8).reshape((H, W, 4)).astype(np.float32)
    fg_bgra = cv2.GaussianBlur(fg_bgra, (0, 0), sigmaX=blur_sigma, sigmaY=blur_sigma)
    # Subtle horizontal motion blur matching walking speed
    k = 13
    ker = np.zeros((k, k), dtype=np.float32); ker[k // 2, :] = 1.0 / k
    fg_bgra = cv2.filter2D(fg_bgra, -1, ker)

    dst = np.frombuffer(surf.get_data(), dtype=np.uint8).reshape((H, W, 4))
    alpha = np.clip(fg_bgra[:, :, 3:4] / 255.0, 0.0, 1.0)
    blended = fg_bgra[:, :, :3] + dst[:, :, :3].astype(np.float32) * (1.0 - alpha)
    dst[:, :, :3] = np.clip(blended, 0, 255).astype(np.uint8)
    surf.mark_dirty()
