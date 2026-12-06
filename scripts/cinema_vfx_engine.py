#!/usr/bin/env python3
# PyxisMetafora v16.7.0
"""
PyxisMetafora v6.0 — Cinema VFX, Halftone Shading, Looping Particles & Transitions Engine
Provides reusable, exact-looping Kurzgesagt-inspired cinema effects:
- draw_halftone_dots: iconic dot-pattern shading for clouds, jars, buildings & vehicles
- draw_anamorphic_streak: subtle horizontal cinema lens flare for headlights, sunrises & Aha! moments
- draw_looping_particles: unified seamless-looping particles (gold_motes, steam, bubbles, leaves, sparks)
- draw_wipe_transition: cinematic scene/time-lapse wipes (pillar_pass, light_leak, iris)
- draw_odometer_counter: smooth rolling day/number counter for time-lapse episodes
- compute_day_night_sky & compute_rack_focus_sigmas: time-lapse sky & dynamic optical rack-focus helpers
"""
import math
import cairo
import numpy as np
import cv2
import kurzgesagt_lighting as kl


def draw_halftone_dots(ctx, x0, y0, w, h, color_rgb=(0.05, 0.06, 0.14), alpha=0.22, spacing=11.0, max_r=3.0, grad_dir="right"):
    """Draw Kurzgesagt-style fading halftone dot shading inside the current clip region."""
    if alpha <= 0.01 or w <= 2 or h <= 2:
        return
    ctx.save()
    ctx.rectangle(x0, y0, w, h)
    ctx.clip()
    cols = int(w / spacing) + 2
    rows = int(h / spacing) + 2
    for r in range(rows):
        ry = y0 + r * spacing
        row_shift = (spacing * 0.5) if (r % 2 == 1) else 0.0
        for c in range(cols):
            rx = x0 + c * spacing + row_shift
            if grad_dir == "right":
                u = kl.clamp((rx - x0) / max(1.0, w), 0.0, 1.0)
            elif grad_dir == "left":
                u = kl.clamp(1.0 - (rx - x0) / max(1.0, w), 0.0, 1.0)
            elif grad_dir == "bottom":
                u = kl.clamp((ry - y0) / max(1.0, h), 0.0, 1.0)
            else:
                u = kl.clamp(1.0 - (ry - y0) / max(1.0, h), 0.0, 1.0)
            rad = max_r * (u ** 1.25)
            if rad > 0.35:
                ctx.arc(rx, ry, rad, 0, math.tau)
                ctx.set_source_rgba(*color_rgb, alpha * u)
                ctx.fill()
    ctx.restore()


def draw_anamorphic_streak(ctx, cx, cy, width=260.0, color_rgb=(1.0, 0.92, 0.65), alpha=0.55, thickness=4.5):
    """Subtle horizontal cinema anamorphic lens flare streak for sunrises, headlights, and Aha! moments."""
    if alpha <= 0.02:
        return
    ctx.save()
    g = cairo.LinearGradient(cx - width * 0.5, cy, cx + width * 0.5, cy)
    g.add_color_stop_rgba(0.0, *color_rgb, 0.0)
    g.add_color_stop_rgba(0.35, *color_rgb, 0.25 * alpha)
    g.add_color_stop_rgba(0.50, 1.0, 0.99, 0.95, 0.90 * alpha)
    g.add_color_stop_rgba(0.65, *color_rgb, 0.25 * alpha)
    g.add_color_stop_rgba(1.0, *color_rgb, 0.0)
    ctx.set_source(g)
    ctx.rectangle(cx - width * 0.5, cy - thickness * 0.5, width, thickness)
    ctx.fill()
    # Soft vertical core halo
    rg = cairo.RadialGradient(cx, cy, 2.0, cx, cy, thickness * 4.5)
    rg.add_color_stop_rgba(0.0, 1.0, 0.99, 0.94, 0.65 * alpha)
    rg.add_color_stop_rgba(1.0, *color_rgb, 0.0)
    ctx.arc(cx, cy, thickness * 4.5, 0, math.tau)
    ctx.set_source(rg)
    ctx.fill()
    ctx.restore()


def draw_looping_particles(ctx, W, H, u_loop, mode="gold_motes", count=20, alpha=1.0, area=None):
    """
    Unified exact-looping particle engine (u_loop in [0, 1) wraps seamlessly with ZERO pop!).
    Modes: 'gold_motes', 'steam', 'bubbles', 'leaves', 'sparks'.
    area: optional (x0, y0, x1, y1) bounding box.
    """
    if alpha <= 0.02:
        return
    x0, y0, x1, y1 = area if area is not None else (0.0, 0.0, float(W), float(H))
    sw, sh = max(1.0, x1 - x0), max(1.0, y1 - y0)
    tau_u = math.tau * u_loop

    ctx.save()
    for i in range(count):
        h1 = math.sin(i * 127.1 + 19.3) * 43758.5453
        h2 = math.sin(i * 269.5 + 47.7) * 43758.5453
        h3 = math.sin(i * 419.2 + 83.1) * 43758.5453
        fx, fy, fs = h1 - math.floor(h1), h2 - math.floor(h2), h3 - math.floor(h3)

        if mode == "gold_motes":
            px = x0 + ((fx + u_loop * 0.25) % 1.0) * sw
            py = y0 + fy * sh + math.sin(tau_u * 2.0 + i) * 14.0
            r = 1.8 + fs * 2.4
            a = alpha * (0.35 + 0.45 * math.sin(tau_u * 3.0 + i * 1.7))
            ctx.arc(px, py, r, 0, math.tau)
            ctx.set_source_rgba(1.0, 0.94, 0.68, max(0.0, a)); ctx.fill()

        elif mode == "steam":
            prog = (fy + u_loop * 2.0) % 1.0
            px = x0 + fx * sw + math.sin(prog * math.tau + i) * 10.0
            py = y1 - prog * sh
            r = 5.0 + prog * 14.0
            a = alpha * math.sin(prog * math.pi) * 0.22
            ctx.arc(px, py, r, 0, math.tau)
            ctx.set_source_rgba(0.95, 0.97, 1.0, a); ctx.fill()

        elif mode == "bubbles":
            prog = (fy + u_loop * 2.0) % 1.0
            px = x0 + fx * sw + math.sin(prog * math.tau * 2.0 + i) * 7.0
            py = y1 - prog * sh
            r = 2.5 + fs * 4.5
            a = alpha * math.sin(prog * math.pi) * 0.65
            ctx.arc(px, py, r, 0, math.tau)
            ctx.set_source_rgba(0.65, 0.96, 1.0, a * 0.35); ctx.fill()
            ctx.set_source_rgba(1.0, 1.0, 1.0, a); ctx.set_line_width(1.2); ctx.stroke()

        elif mode == "leaves":
            prog = (fy + u_loop * 1.0) % 1.0
            px = x0 + ((fx + u_loop * 0.5) % 1.0) * sw + math.sin(prog * math.tau * 2.0 + i) * 22.0
            py = y0 + prog * sh
            ctx.save(); ctx.translate(px, py); ctx.rotate(prog * math.tau + i)
            ctx.scale(1.6, 0.8); ctx.arc(0, 0, 4.5 + fs * 2.5, 0, math.tau)
            col = (0.95, 0.62, 0.22) if i % 2 == 0 else (0.24, 0.82, 0.58)
            ctx.set_source_rgba(*col, alpha * 0.80); ctx.fill(); ctx.restore()

        elif mode == "sparks":
            prog = (fy + u_loop * 3.0) % 1.0
            px = x0 + fx * sw + math.cos(i * 2.1) * prog * 28.0
            py = y1 - prog * sh
            r = (1.0 - prog) * (2.2 + fs * 2.0)
            ctx.arc(px, py, max(0.5, r), 0, math.tau)
            ctx.set_source_rgba(1.0, 0.84, 0.32, alpha * (1.0 - prog)); ctx.fill()
    ctx.restore()


def draw_wipe_transition(ctx, W, H, prog, style="pillar_pass", color_rgb=(0.04, 0.06, 0.12)):
    """
    Cinematic scene/time-lapse transition overlay (prog in [0, 1], peak cover at prog=0.5).
    Styles: 'pillar_pass' (foreground silhouette sweep), 'light_leak' (golden cinema flash), 'iris'.
    """
    if prog <= 0.01 or prog >= 0.99:
        return
    ctx.save()
    if style == "pillar_pass":
        pw = W * 1.35
        px = kl.lerp(-pw, W, kl.ease_in_out(prog))
        ctx.set_source_rgb(*color_rgb)
        ctx.rectangle(px, 0, pw, H); ctx.fill()
        ctx.set_source_rgba(1.0, 1.0, 1.0, 0.08)
        ctx.rectangle(px + pw - 10, 0, 10, H); ctx.fill()
    elif style == "light_leak":
        a = math.sin(prog * math.pi) ** 1.3
        g = cairo.LinearGradient(0, 0, W, H)
        g.add_color_stop_rgba(0.0, 1.0, 0.86, 0.45, 0.85 * a)
        g.add_color_stop_rgba(0.5, 1.0, 0.96, 0.82, 0.96 * a)
        g.add_color_stop_rgba(1.0, 0.98, 0.56, 0.28, 0.80 * a)
        ctx.set_source(g); ctx.rectangle(0, 0, W, H); ctx.fill()
    elif style == "iris":
        close_p = math.sin(prog * math.pi)
        max_r = math.hypot(W, H) * 0.55
        r = max(0.0, max_r * (1.0 - close_p))
        ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        ctx.rectangle(0, 0, W, H)
        if r > 1.0:
            ctx.arc(W * 0.5, H * 0.5, r, 0, math.tau)
        ctx.set_source_rgb(*color_rgb); ctx.fill()
    ctx.restore()


def draw_odometer_counter(ctx, cx, cy, value_float, prefix="DAY ", font_size=26.0, color_rgb=(1.0, 1.0, 1.0), family="Quicksand"):
    """Smooth vertical rolling odometer counter for time-lapse days/metrics (e.g., DAY 1 -> DAY 30)."""
    val_int = int(math.floor(value_float))
    frac = value_float - val_int
    roll_h = font_size * 1.25

    ctx.save()
    ctx.select_font_face(family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(font_size)
    pref_w = ctx.text_extents(prefix).width if prefix else 0.0
    num_w = ctx.text_extents(str(val_int + 1)).width + 6.0
    total_w = pref_w + num_w
    x_start = cx - total_w * 0.5

    if prefix:
        ctx.set_source_rgb(*color_rgb)
        ctx.move_to(x_start, cy + font_size * 0.35)
        ctx.show_text(prefix)

    # Clipped rolling number slot
    slot_x = x_start + pref_w + 2.0
    ctx.rectangle(slot_x - 4, cy - roll_h * 0.55, num_w + 10, roll_h * 1.1)
    ctx.clip()
    slide = kl.ease_in_out(frac) * roll_h
    ctx.set_source_rgba(*color_rgb, 1.0 - frac * 0.7)
    ctx.move_to(slot_x, cy + font_size * 0.35 - slide)
    ctx.show_text(str(val_int))
    if frac > 0.02:
        ctx.set_source_rgba(*color_rgb, kl.clamp(frac * 1.3, 0.0, 1.0))
        ctx.move_to(slot_x, cy + font_size * 0.35 + roll_h - slide)
        ctx.show_text(str(val_int + 1))
    ctx.restore()


def compute_day_night_sky(cycle_u):
    """Return (top_rgb, bot_rgb, sun_angle_rad) smoothly cycling Dawn -> Day -> Sunset -> Night -> Dawn."""
    u = cycle_u % 1.0
    keyframes = [
        (0.00, "#1E293B", "#F59E0B"),  # Dawn
        (0.25, "#0284C7", "#BAE6FD"),  # Bright Day
        (0.55, "#4338CA", "#FB923C"),  # Golden Sunset
        (0.78, "#090D1F", "#1E1B4B"),  # Deep Night
        (1.00, "#1E293B", "#F59E0B"),  # Loop back to Dawn
    ]
    for i in range(len(keyframes) - 1):
        u0, t0, b0 = keyframes[i]
        u1, t1, b1 = keyframes[i + 1]
        if u0 <= u <= u1:
            f = kl.ease_in_out((u - u0) / max(1e-5, u1 - u0))
            return kl.lerp_rgb(kl.hex_rgb(t0), kl.hex_rgb(t1), f), kl.lerp_rgb(kl.hex_rgb(b0), kl.hex_rgb(b1), f), u * math.tau
    return kl.hex_rgb("#1E293B"), kl.hex_rgb("#F59E0B"), 0.0


def compute_rack_focus_sigmas(focus_mode="mid"):
    """Return (far_sigma, mid_sigma, fg_sigma) for dynamic cinema optical rack-focus shifts."""
    if focus_mode == "far":
        return 0.0, 2.4, 4.2
    elif focus_mode == "fg":
        return 3.5, 2.2, 0.0
    elif focus_mode == "closeup":
        return 3.4, 0.0, 3.8
    return 2.0, 0.0, 3.2


def apply_panel_focus_grade(bgr, mid_y=640, top_desat=0.0, bot_desat=0.0, top_dim=0.0, bot_dim=0.0):
    """
    Split-Screen Active-Panel Focus Grading (v7.2):
    Smoothly desaturates (B&W) & dims the inactive panel so viewer focus locks 100% onto the active panel!
    """
    import cv2, numpy as np
    if top_desat <= 0.01 and bot_desat <= 0.01 and top_dim <= 0.01 and bot_dim <= 0.01:
        return bgr
    out = bgr.astype(np.float32)
    for y0, y1, ds, dm in [(0, mid_y, top_desat, top_dim), (mid_y, bgr.shape[0], bot_desat, bot_dim)]:
        if ds > 0.01 or dm > 0.01:
            reg = out[y0:y1]
            if ds > 0.01:
                gray = (0.114 * reg[:, :, 0:1] + 0.587 * reg[:, :, 1:2] + 0.299 * reg[:, :, 2:3])
                reg = reg * (1.0 - ds) + gray * ds
            if dm > 0.01:
                reg = reg * (1.0 - dm)
            out[y0:y1] = reg
    return np.clip(out, 0, 255).astype(np.uint8)


# --- v8.0 PIXELFX 2-BUFFER ADDITIVE LIGHT, HIT-STOP FREEZE FRAMES & SHOTCRAFT RECIPES ---

SHOT_RECIPES = {
    "establishing_wide": {"zoom": 1.00, "drift": 2.0, "dof": "mid"},
    "emotional_push_in": {"zoom": 1.32, "drift": 3.5, "dof": "closeup"},
    "dramatic_closeup": {"zoom": 1.48, "drift": 4.5, "dof": "closeup"},
    "split_panel_focus": {"zoom": 1.05, "desat_inactive": 0.86, "dim_inactive": 0.35},
    "reveal_pullback": {"zoom": 1.00, "drift": 1.5, "dof": "mid"},
}


def hit_stop_time(t, impact_times, freeze_dur=0.055):
    """
    v8.0 Impact Hit-Stop Freeze Frame (inspired by patch-gg/pixelfx):
    Holds animation time briefly (~3 frames at 60fps) on emotional/physical impact beats for snappy punch!
    """
    if not impact_times:
        return t
    for it in impact_times:
        if it <= t < it + freeze_dur:
            return it
    return t


def j_cut_offset(visual_cut_t, lead_s=0.25):
    """v8.0 J-Cut Audio Lead (inspired by lemo-opuscar): start next-scene audio 0.20-0.35s before visual cut."""
    return max(0.0, visual_cut_t - lead_s)


def composite_additive_light(base_bgr, light_surf, intensity=1.0):
    """
    v8.0 Dual-Buffer Additive Light Compositor (inspired by patch-gg/pixelfx color + additive light buffer):
    Composites a dedicated Cairo ARGB32 light buffer onto base_bgr using true linear-additive glow blending!
    """
    import numpy as np
    if intensity <= 0.01:
        return base_bgr
    H_b, W_b = base_bgr.shape[:2]
    l_bgra = np.frombuffer(light_surf.get_data(), dtype=np.uint8).reshape((H_b, W_b, 4))
    l_bgr = l_bgra[:, :, :3].astype(np.float32) * float(intensity)
    out = np.clip(base_bgr.astype(np.float32) + l_bgr, 0, 255).astype(np.uint8)
    return out


# --- v9.0 ORGANIC BEZIER STEAM RIBBONS & WARM EDITORIAL PAPER GRAIN ---

def draw_organic_steam_ribbons(ctx, x, y, u_loop, count=2, alpha=0.45, height=34.0, color_rgb=(0.96, 0.97, 1.0)):
    """v9.1 Smooth Curling S-Curve Coffee Steam Wisps (true interpolated control points, never vertical spikes!)."""
    if alpha <= 0.02:
        return
    ctx.save()
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(count):
        prog = (u_loop * 3.0 + i / max(1, count)) % 1.0
        a = alpha * (math.sin(prog * math.pi) ** 1.3) * 0.58
        if a <= 0.015:
            continue
        x0 = x + (i - (count - 1) * 0.5) * 7.5
        y_bot = y - prog * (height * 0.32)
        y_top = y_bot - height * (0.48 + 0.22 * prog)
        cy1 = kl.lerp(y_bot, y_top, 0.34)
        cy2 = kl.lerp(y_bot, y_top, 0.68)
        phase = prog * math.tau + i * 2.1
        sw1 = math.sin(phase) * 6.5
        sw2 = -math.sin(phase + 0.8) * 6.5
        x_end = x0 + math.sin(phase + 1.4) * 4.5
        # Soft outer diffuse pass + crisp delicate core
        for lw, am in ((4.8, 0.28), (2.0, 0.85)):
            ctx.set_line_width(lw * (0.75 + 0.25 * (1.0 - prog)))
            ctx.set_source_rgba(*color_rgb, a * am)
            ctx.move_to(x0, y_bot)
            ctx.curve_to(x0 + sw1, cy1, x0 + sw2, cy2, x_end, y_top)
            ctx.stroke()
    ctx.restore()


def make_paper_grain_map(W, H, seed=909):
    """Precompute subtle warm editorial paper grain map in [-1, 1] for tactile Kurzgesagt finish."""
    import numpy as np
    rng = np.random.default_rng(seed)
    # Soft 2x-upscaled grain so it looks like warm art paper rather than harsh digital noise
    small = rng.normal(0.0, 1.0, (H // 2, W // 2, 1)).astype(np.float32)
    import cv2
    grain = cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)[:, :, None]
    return np.clip(grain, -2.0, 2.0)


def apply_paper_grain_overlay(bgr, grain_map, strength=0.0):
    """Apply subtle warm paper grain (strength ~2.5-4.0 out of 255) without muddying colors."""
    import numpy as np
    if strength <= 0.01 or grain_map is None:
        return bgr
    out = bgr.astype(np.float32) + grain_map * float(strength)
    return np.clip(out, 0, 255).astype(np.uint8)


# --- v10.0 CINEMATIC COLOR SCRIPT GRADING ---

def apply_color_script_grade(bgr, mood="neutral", strength=0.18):
    """
    Subtle per-act cinema color grading LUT ('cold_conflict', 'warm_rise', 'melancholy', 'neutral')
    so emotional shifts read instantaneously before viewers even read dialogue!
    """
    import numpy as np
    if mood == "neutral" or strength <= 0.01:
        return bgr
    out = bgr.astype(np.float32)
    s = kl.clamp(strength, 0.0, 0.40)
    if mood == "cold_conflict":
        # Subtle teal-slate cool push (B+, G=, R-)
        out[:, :, 0] *= (1.0 + 0.14 * s)
        out[:, :, 2] *= (1.0 - 0.12 * s)
    elif mood == "warm_rise":
        # Subtle golden-amber warmth (R+, G+half, B-)
        out[:, :, 2] *= (1.0 + 0.14 * s)
        out[:, :, 1] *= (1.0 + 0.06 * s)
        out[:, :, 0] *= (1.0 - 0.10 * s)
    elif mood == "melancholy":
        # Gentle cool desaturation
        gray = (0.114 * out[:, :, 0:1] + 0.587 * out[:, :, 1:2] + 0.299 * out[:, :, 2:3])
        out = out * (1.0 - 0.25 * s) + gray * (0.25 * s)
        out[:, :, 0] *= (1.0 + 0.08 * s)
    return np.clip(out, 0, 255).astype(np.uint8)


# ==============================================================================
# v12.0 PURE-CAIRO CINEMA CAMERA, FILM TRANSITIONS & 4-LAYER PROCEDURAL CRAFT
# ==============================================================================

def apply_cinema_camera(ctx, W, H, zoom=1.0, pan_x=0.0, pan_y=0.0,
                        focus_x=None, focus_y=None, dutch_deg=0.0,
                        breath_t=None, breath_amp=0.0):
    """Apply filmic camera transform (push-in, tracking pan, Dutch tilt, handheld breath).
    Call inside ctx.save() / ctx.restore() around world + character layers (keep HUD outside).
    """
    fx = (W * 0.5) if focus_x is None else float(focus_x)
    fy = (H * 0.5) if focus_y is None else float(focus_y)
    bx = 0.0
    by = 0.0
    if breath_t is not None and breath_amp > 0.0:
        bx = math.sin(breath_t * 1.15) * breath_amp
        by = math.cos(breath_t * 0.85) * (breath_amp * 0.7)
    ctx.translate(W * 0.5 + pan_x + bx, H * 0.5 + pan_y + by)
    if abs(dutch_deg) > 1e-4:
        ctx.rotate(math.radians(dutch_deg))
    if abs(zoom - 1.0) > 1e-4:
        ctx.scale(zoom, zoom)
    ctx.translate(-fx, -fy)


def composite_whip_pan(bgr_a, bgr_b, prog, direction="left", blur_px=44):
    """True horizontal motion-blur Whip-Pan transition between two scenes (prog in [0, 1])."""
    p = max(0.0, min(1.0, float(prog)))
    # Ease-in-out quintic for snappy whip feel
    u = 16.0 * (p ** 5) if p < 0.5 else 1.0 - ((-2.0 * p + 2.0) ** 5) / 2.0
    H, W = bgr_a.shape[:2]
    shift = int(round(u * W))
    out = np.zeros_like(bgr_a)
    if direction == "left":
        if W - shift > 0:
            out[:, :W - shift] = bgr_a[:, shift:]
        if shift > 0:
            out[:, W - shift:] = bgr_b[:, :shift]
    else:
        if W - shift > 0:
            out[:, shift:] = bgr_a[:, :W - shift]
        if shift > 0:
            out[:, :shift] = bgr_b[:, W - shift:]
    # Directional horizontal motion blur peaks at mid-transition
    blur_strength = math.sin(p * math.pi)
    k = int(round(1 + blur_strength * blur_px))
    if k >= 3:
        if k % 2 == 0:
            k += 1
        kernel = np.zeros((1, k), dtype=np.float32)
        kernel[0, :] = 1.0 / k
        out = cv2.filter2D(out, -1, kernel)
    return out


def composite_light_leak_dissolve(bgr_a, bgr_b, prog, leak_color_bgr=(70, 185, 255), intensity=0.62):
    """Warm cinematic anamorphic light-leak dissolve for emotional time-jumps or world shifts."""
    p = max(0.0, min(1.0, float(prog)))
    u = p * p * (3.0 - 2.0 * p)
    blended = cv2.addWeighted(bgr_a, 1.0 - u, bgr_b, u, 0.0).astype(np.float32)
    flare = math.sin(p * math.pi) ** 1.4
    if flare > 1e-3:
        H, W = bgr_a.shape[:2]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        cx = W * (0.22 + 0.56 * p)
        cy = H * 0.42
        dist = np.sqrt(((xx - cx) / (W * 0.65)) ** 2 + ((yy - cy) / (H * 0.52)) ** 2)
        mask = np.clip(1.0 - dist, 0.0, 1.0) ** 1.8
        leak = np.zeros((H, W, 3), dtype=np.float32)
        for c in range(3):
            leak[:, :, c] = mask * float(leak_color_bgr[c]) * flare * intensity
        blended = np.clip(blended + leak, 0.0, 255.0)
    return blended.astype(np.uint8)


def apply_cinema_vignette(bgr, strength=0.20, inner_r=0.58):
    """Subtle optical lens vignette that frames the hero and prevents flat-canvas feel."""
    if strength <= 1e-4:
        return bgr
    H, W = bgr.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W * 0.5) / (W * 0.5)
    ny = (yy - H * 0.5) / (H * 0.5)
    r = np.sqrt(nx * nx + ny * ny)
    falloff = np.clip((r - inner_r) / (1.42 - inner_r), 0.0, 1.0) ** 2.0
    gain = 1.0 - falloff * float(strength)
    out = bgr.astype(np.float32) * gain[:, :, None]
    return np.clip(out, 0.0, 255.0).astype(np.uint8)


def draw_depth_fog_band(ctx, W, y_top, y_bot, color_rgb=(0.12, 0.16, 0.28), alpha=0.30):
    """Atmospheric perspective mist band separating far background from midground actors."""
    ctx.save()
    pat = cairo.LinearGradient(0, y_top, 0, y_bot)
    r, g, b = color_rgb
    pat.add_color_stop_rgba(0.0, r, g, b, 0.0)
    pat.add_color_stop_rgba(0.55, r, g, b, alpha)
    pat.add_color_stop_rgba(1.0, r, g, b, 0.0)
    ctx.set_source(pat)
    ctx.rectangle(0, y_top, W, y_bot - y_top)
    ctx.fill()
    ctx.restore()


def draw_4layer_procedural_box(ctx, x, y, w, h, r=8.0, base_rgb=(0.45, 0.32, 0.24),
                               texture="wood", rim_alpha=0.22, shadow_alpha=0.24):
    """Reusable 4-Layer Object Craft pure-Cairo helper (ZERO SVG):
    L1: Soft Ambient Occlusion shadow
    L2: Sculpted rounded silhouette with directional form gradient
    L3: Crisp top/left rim specular highlight
    L4: Procedural micro-texture (wood grain, glass sheen, brushed metal, or fabric stitch)
    """
    r = min(r, w * 0.45, h * 0.45)

    def _rrect(rx, ry, rw, rh, rad):
        ctx.new_sub_path()
        ctx.arc(rx + rw - rad, ry + rad, rad, -math.pi * 0.5, 0)
        ctx.arc(rx + rw - rad, ry + rh - rad, rad, 0, math.pi * 0.5)
        ctx.arc(rx + rad, ry + rh - rad, rad, math.pi * 0.5, math.pi)
        ctx.arc(rx + rad, ry + rad, rad, math.pi, math.pi * 1.5)
        ctx.close_path()

    ctx.save()
    # Layer 1: Contact / Ambient Occlusion shadow
    _rrect(x + 2.5, y + 4.0, w, h, r)
    ctx.set_source_rgba(0.02, 0.03, 0.07, shadow_alpha)
    ctx.fill()

    # Layer 2: Form-shaded base silhouette
    br, bg, bb = base_rgb
    pat = cairo.LinearGradient(x, y, x + w * 0.35, y + h)
    pat.add_color_stop_rgb(0.0, min(1.0, br * 1.16), min(1.0, bg * 1.16), min(1.0, bb * 1.16))
    pat.add_color_stop_rgb(0.55, br, bg, bb)
    pat.add_color_stop_rgb(1.0, br * 0.72, bg * 0.72, bb * 0.74)
    _rrect(x, y, w, h, r)
    ctx.set_source(pat)
    ctx.fill_preserve()

    # Clip interior for Layers 3 & 4
    ctx.clip()

    # Layer 3: Rim / Specular edge highlight
    ctx.set_line_width(2.0)
    ctx.set_source_rgba(1.0, 0.98, 0.94, rim_alpha)
    ctx.move_to(x + r, y + 1.5)
    ctx.line_to(x + w - r, y + 1.5)
    ctx.stroke()

    # Layer 4: Procedural micro-texture
    if texture == "wood":
        ctx.set_line_width(1.1)
        ctx.set_source_rgba(br * 0.55, bg * 0.50, bb * 0.45, 0.22)
        step = max(7.0, h / 5.0)
        yy = y + step * 0.7
        while yy < y + h - 3.0:
            ctx.move_to(x + 4.0, yy)
            ctx.curve_to(x + w * 0.35, yy - 1.5, x + w * 0.65, yy + 1.5, x + w - 4.0, yy)
            ctx.stroke()
            yy += step
    elif texture == "glass":
        ctx.set_source_rgba(1.0, 1.0, 1.0, 0.14)
        ctx.move_to(x + w * 0.15, y)
        ctx.line_to(x + w * 0.36, y)
        ctx.line_to(x + w * 0.10, y + h)
        ctx.line_to(x - w * 0.08, y + h)
        ctx.close_path()
        ctx.fill()
    elif texture == "metal":
        ctx.set_line_width(1.0)
        ctx.set_source_rgba(1.0, 1.0, 1.0, 0.12)
        for frac in (0.28, 0.52, 0.76):
            ctx.move_to(x + 3.0, y + h * frac)
            ctx.line_to(x + w - 3.0, y + h * frac)
            ctx.stroke()
    elif texture == "fabric":
        ctx.set_line_width(1.2)
        ctx.set_dash([4.0, 3.0])
        ctx.set_source_rgba(1.0, 1.0, 1.0, 0.18)
        _rrect(x + 4.0, y + 4.0, max(2.0, w - 8.0), max(2.0, h - 8.0), max(1.0, r - 3.0))
        ctx.stroke()
        ctx.set_dash([])
    ctx.restore()
