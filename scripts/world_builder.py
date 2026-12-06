#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
PyxisMetafora v10.0 — Generative Anti-Floating World & Perspective Builder
NOT static recycled room templates! Provides modular perspective & lighting building blocks
so EVERY episode builds a 100% unique location (rooftop, bookstore, rainy bus stop, kitchen,
office, gym, park, café, studio) while mathematically preventing floating background furniture!
"""
import math
import cairo
import kurzgesagt_lighting as kl


def draw_perspective_room_base(
    ctx, W, y0, ph, fg_ground_y,
    wall_top_rgb, wall_bot_rgb, floor_top_rgb, floor_bot_rgb,
    floor_depth=44, wainscoting_h=126, wainscoting_rgb=None, wood_slats=True
):
    """
    Draws a perspective-accurate wall + baseboard + floor plane that starts at
    `floor_horizon_y = fg_ground_y - floor_depth` (enforced >= 34 px behind foreground),
    guaranteeing background tables/chairs/patrons at `fg_ground_y - 16` ALWAYS rest solidly ON the floor!
    Returns `floor_horizon_y`.
    """
    assert floor_depth >= 34, "floor_depth must be >= 34px so background furniture never floats on the wall!"
    floor_horizon_y = fg_ground_y - floor_depth

    ctx.save()
    ctx.rectangle(0, y0, W, ph)
    ctx.clip()

    # Wall gradient down to floor_horizon_y
    wg = cairo.LinearGradient(0, y0, 0, floor_horizon_y + 10)
    wg.add_color_stop_rgb(0.0, *wall_top_rgb)
    wg.add_color_stop_rgb(1.0, *wall_bot_rgb)
    ctx.set_source(wg)
    ctx.rectangle(0, y0, W, floor_horizon_y - y0 + 10)
    ctx.fill()

    # Optional lower wainscoting panel
    if wainscoting_h > 0 and wainscoting_rgb is not None:
        wy0 = floor_horizon_y - wainscoting_h
        ctx.set_source_rgb(*wainscoting_rgb)
        ctx.rectangle(0, wy0, W, wainscoting_h)
        ctx.fill()
        if wood_slats:
            ctx.set_source_rgba(0, 0, 0, 0.11)
            ctx.set_line_width(1.4)
            for sx in range(20, W, 36):
                ctx.move_to(sx, wy0 + 4); ctx.line_to(sx, floor_horizon_y); ctx.stroke()
        ctx.set_source_rgba(1.0, 0.94, 0.82, 0.15)
        ctx.rectangle(0, wy0, W, 3.5); ctx.fill()

    # Perspective floor plane extending cleanly BEHIND background furniture
    fg = cairo.LinearGradient(0, floor_horizon_y, 0, y0 + ph)
    fg.add_color_stop_rgb(0.0, *floor_top_rgb)
    fg.add_color_stop_rgb(1.0, *floor_bot_rgb)
    ctx.set_source(fg)
    ctx.rectangle(0, floor_horizon_y, W, y0 + ph - floor_horizon_y)
    ctx.fill()

    # Crisp baseboard seam + subtle floorboard depth lines
    ctx.set_source_rgba(0.05, 0.04, 0.10, 0.72)
    ctx.rectangle(0, floor_horizon_y - 4, W, 5); ctx.fill()
    ctx.set_source_rgba(1.0, 0.94, 0.84, 0.12)
    ctx.rectangle(0, floor_horizon_y + 1, W, 1.5); ctx.fill()
    ctx.set_source_rgba(0, 0, 0, 0.09)
    ctx.set_line_width(1.2)
    for fy_p in (floor_horizon_y + 16, floor_horizon_y + 34, fg_ground_y + 18):
        ctx.move_to(0, fy_p); ctx.line_to(W, fy_p); ctx.stroke()

    ctx.restore()
    return floor_horizon_y


def draw_grounded_contact_shadow(ctx, cx, gy, rx=56.0, alpha=0.34):
    """Soft elliptical floor contact shadow anchoring background tables, chairs, plants & shoes."""
    ctx.save()
    ctx.translate(cx, gy + 1.5)
    ctx.scale(1.0, 0.17)
    ctx.arc(0, 0, rx, 0, math.tau)
    ctx.set_source_rgba(0.03, 0.02, 0.07, alpha)
    ctx.fill()
    ctx.restore()


def draw_living_window_backdrop(ctx, wx, wy, ww, wh, u_loop, t, sky_top, sky_bot, weather="clear", city_bokeh=False):
    """
    Draws a living exterior sky inside the current clipped window path:
    drifting seamless-loop clouds, optional angled rain streaks, or soft night city bokeh!
    """
    ctx.save()
    sk_g = cairo.LinearGradient(wx, wy, wx, wy + wh)
    sk_g.add_color_stop_rgb(0.0, *sky_top)
    sk_g.add_color_stop_rgb(1.0, *sky_bot)
    ctx.set_source(sk_g)
    ctx.rectangle(wx, wy - 60, ww, wh + 80)
    ctx.fill()

    # Seamless drifting soft clouds
    if weather in ("clear", "cloudy", "rain"):
        c_alpha = 0.28 if weather == "clear" else 0.18
        for ci in range(3):
            cx = wx + (((ci * 0.36 + u_loop * 1.0) % 1.25) - 0.12) * ww
            cy = wy + 45 + ci * 36
            ctx.set_source_rgba(1.0, 0.98, 0.95, c_alpha)
            ctx.arc(cx, cy, 22, 0, math.tau)
            ctx.arc(cx + 18, cy - 6, 17, 0, math.tau)
            ctx.arc(cx - 16, cy + 2, 15, 0, math.tau)
            ctx.fill()

    # Optional soft diagonal rain streaks outside the window glass
    if weather == "rain":
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_width(1.4)
        for ri in range(18):
            prog = (u_loop * 6.0 + ri * 0.19) % 1.0
            rx = wx + ((ri * 37.3) % ww) - prog * 28.0
            ry = wy - 20 + prog * (wh + 40)
            ctx.set_source_rgba(0.78, 0.88, 1.0, 0.28)
            ctx.move_to(rx, ry); ctx.line_to(rx - 6.0, ry + 18.0); ctx.stroke()

    # Optional warm night city bokeh circles in the distance
    if city_bokeh:
        for bi in range(10):
            bx = wx + 22 + ((bi * 61) % max(1, int(ww - 44)))
            by = wy + wh - 24 - ((bi * 29) % 72)
            pulse = 0.25 + 0.15 * math.sin(t * 2.2 + bi * 1.7)
            col = (1.0, 0.84, 0.45) if bi % 2 == 0 else (0.45, 0.82, 1.0)
            ctx.arc(bx, by, 5.0 + (bi % 3) * 2.5, 0, math.tau)
            ctx.set_source_rgba(*col, pulse); ctx.fill()
    ctx.restore()


def draw_window_gobo_light(ctx, wx, wy, ww, ground_y, color_rgb=(1.0, 0.94, 0.68), alpha=0.22, slant_x=110.0):
    """Diagonal warm window gobo light beam falling across the floor and touching passing characters."""
    if alpha <= 0.01:
        return
    ctx.save()
    sb = cairo.LinearGradient(wx + ww * 0.5, wy + 40, wx + ww * 0.5 + slant_x, ground_y + 20)
    sb.add_color_stop_rgba(0.0, *color_rgb, alpha)
    sb.add_color_stop_rgba(1.0, *color_rgb, 0.0)
    ctx.move_to(wx + 24, wy + 40)
    ctx.line_to(wx + ww - 20, wy + 40)
    ctx.line_to(wx + ww + slant_x, ground_y + 20)
    ctx.line_to(wx - 20 + slant_x * 0.35, ground_y + 20)
    ctx.close_path()
    ctx.set_source(sb)
    ctx.fill()
    ctx.restore()


def draw_emotional_spotlight(ctx, W, H, focus_x, focus_y, radius=210.0, strength=0.42):
    """Soft theatrical spotlight dimming the outer frame during quiet reflection or vulnerability beats."""
    if strength <= 0.01:
        return
    ctx.save()
    rg = cairo.RadialGradient(focus_x, focus_y, radius * 0.35, focus_x, focus_y, max(W, H) * 0.72)
    rg.add_color_stop_rgba(0.0, 0.02, 0.03, 0.08, 0.0)
    rg.add_color_stop_rgba(0.45, 0.02, 0.03, 0.08, strength * 0.35)
    rg.add_color_stop_rgba(1.0, 0.02, 0.03, 0.08, strength)
    ctx.set_source(rg)
    ctx.rectangle(0, 0, W, H)
    ctx.fill()
    ctx.restore()


# --- v10.2 LIVING ECOSYSTEM ELEMENTS (ANIMALS & VEHICLES) ---

def draw_sleeping_cafe_cat(ctx, x, y, t, fur_hex="#F59E0B", scale=1.0):
    """
    Adorable Kurzgesagt-style curled sleeping cat napping peacefully on a rug, bench, or windowsill:
    gently breathes + soft tail-tip flick!
    """
    fur = kl.hex_rgb(fur_hex)
    fur_d = kl.lerp_rgb(fur, (0, 0, 0), 0.22)
    breathe = 1.0 + 0.035 * math.sin(t * 2.4)
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    # Soft floor contact shadow
    ctx.save(); ctx.scale(1.0, 0.24); ctx.arc(0, 2, 24, 0, math.tau)
    ctx.set_source_rgba(0.03, 0.02, 0.07, 0.32); ctx.fill(); ctx.restore()
    # Curled tail gently flicking tip
    tail_sw = math.sin(t * 1.9) * 3.5
    ctx.set_source_rgb(*fur_d); ctx.set_line_width(4.8); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(14, -4); ctx.curve_to(24, -4, 26, -12 + tail_sw, 18, -14 + tail_sw); ctx.stroke()
    # Breathing curled body
    ctx.save(); ctx.scale(1.25, 0.85 * breathe)
    ctx.arc(0, -10, 14.5, 0, math.tau); ctx.set_source_rgb(*fur); ctx.fill(); ctx.restore()
    # Subtle tabby stripes on back
    ctx.set_source_rgba(*fur_d, 0.55); ctx.set_line_width(2.2)
    for sx in (-4, 2, 8):
        ctx.move_to(sx, -19 * breathe); ctx.line_to(sx + 1, -13 * breathe); ctx.stroke()
    # Head tucked on paws + cute pointy ears
    ctx.arc(-13, -10, 9.2, 0, math.tau); ctx.set_source_rgb(*fur); ctx.fill()
    ctx.move_to(-20, -15); ctx.line_to(-18, -23); ctx.line_to(-12, -17); ctx.close_path(); ctx.fill()
    ctx.move_to(-12, -17); ctx.line_to(-8, -23); ctx.line_to(-5, -15); ctx.close_path(); ctx.fill()
    # Closed happy sleeping eyes + tiny pink nose
    ctx.set_source_rgb(0.14, 0.10, 0.16); ctx.set_line_width(1.6)
    ctx.arc(-16.5, -10, 2.2, 0.15, math.pi - 0.15); ctx.stroke()
    ctx.arc(-10.5, -10, 2.2, 0.15, math.pi - 0.15); ctx.stroke()
    ctx.arc(-13.5, -7.2, 1.4, 0, math.tau); ctx.set_source_rgb(0.98, 0.55, 0.65); ctx.fill()
    ctx.restore()


def draw_flying_birds(ctx, wx, wy, ww, wh, u_loop, count=3, color_rgb=(0.18, 0.22, 0.34), alpha=0.45):
    """Distant minimalist birds gliding smoothly across an exterior sky or window backdrop (seamless loop!)."""
    ctx.save()
    ctx.set_source_rgba(*color_rgb, alpha)
    ctx.set_line_width(1.8); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for i in range(count):
        prog = (u_loop * 2.0 + i * 0.31) % 1.0
        bx = wx - 20 + prog * (ww + 40)
        by = wy + 34 + i * 24 + math.sin(prog * math.tau * 2.0 + i) * 7.0
        flap = math.sin(prog * math.tau * 12.0 + i * 2.0) * 3.5
        ctx.move_to(bx - 7, by - flap); ctx.curve_to(bx - 3, by - 4, bx - 1, by - 2, bx, by)
        ctx.curve_to(bx + 1, by - 2, bx + 3, by - 4, bx + 7, by - flap); ctx.stroke()
    ctx.restore()


def draw_window_street_horizon(ctx, wx, wy, ww, wh, is_warm=False):
    """
    v10.3 Physical Window Street Horizon Law:
    NEVER draw a car floating in sky! Renders soft distant city buildings, trees, sidewalk curb,
    and dark asphalt road at the bottom of a ground-floor window so passing vehicles sit 100% on real ground!
    """
    road_y = wy + wh - 18
    sidewalk_y = road_y - 10
    ctx.save()
    # Soft distant city buildings silhouette behind sidewalk
    b_col = (0.28, 0.24, 0.36) if is_warm else (0.18, 0.22, 0.34)
    ctx.set_source_rgba(*b_col, 0.48)
    for bx, bw, bh in [(0.02, 0.18, 62), (0.22, 0.16, 46), (0.42, 0.22, 72), (0.68, 0.15, 52), (0.84, 0.16, 60)]:
        ctx.rectangle(wx + bx * ww, sidewalk_y - bh, bw * ww, bh)
    ctx.fill()
    # Soft warm lit distant building windows
    ctx.set_source_rgba(1.0, 0.88, 0.56, 0.24 if is_warm else 0.30)
    for bwx in range(int(wx + 16), int(wx + ww - 16), 28):
        ctx.rectangle(bwx, sidewalk_y - 36, 7, 10)
        ctx.rectangle(bwx + 10, sidewalk_y - 22, 7, 9)
    ctx.fill()
    # Soft roadside bushes/trees silhouette
    ctx.set_source_rgba(0.14, 0.34, 0.32, 0.50)
    for tx in (wx + ww * 0.14, wx + ww * 0.62, wx + ww * 0.90):
        ctx.arc(tx, sidewalk_y - 6, 15, math.pi, 0); ctx.fill()
    # Sidewalk & curb strip
    ctx.set_source_rgba(0.42, 0.44, 0.54, 0.58)
    ctx.rectangle(wx, sidewalk_y, ww, 10); ctx.fill()
    ctx.set_source_rgba(0.85, 0.88, 0.94, 0.25)
    ctx.rectangle(wx, sidewalk_y, ww, 2); ctx.fill()
    # Dark asphalt road strip at very bottom of window
    ctx.set_source_rgba(0.14, 0.16, 0.24, 0.72)
    ctx.rectangle(wx, road_y, ww, 22); ctx.fill()
    # Subtle dashed road lane markings
    ctx.set_source_rgba(0.95, 0.92, 0.78, 0.26)
    for rx in range(int(wx + 12), int(wx + ww), 40):
        ctx.rectangle(rx, road_y + 9, 18, 2.5)
    ctx.fill()
    ctx.restore()
    return road_y + 8


def draw_passing_street_vehicle(ctx, wx, wy, ww, wh, u_loop, color_hex="#38BDF8", alpha=0.52, is_warm=False):
    """
    v10.3 Physically Grounded Street Vehicle:
    Always renders `draw_window_street_horizon` underneath so tires rest 100% solidly on an asphalt road (NEVER flying in sky!).
    """
    tire_ground_y = draw_window_street_horizon(ctx, wx, wy, ww, wh, is_warm=is_warm)
    prog = (u_loop * 3.0 + 0.18) % 1.0
    vx = wx - 80 + prog * (ww + 160)
    vy = tire_ground_y - 6.0  # Wheel radius is 6.0 -> bottom of tires rests EXACTLY on asphalt road!
    col = kl.hex_rgb(color_hex)
    ctx.save()
    ctx.translate(vx, vy)
    # Soft road shadow directly beneath car
    ctx.set_source_rgba(0.04, 0.04, 0.08, alpha * 0.65)
    kl.round_rect(ctx, -32, 3.5, 64, 4.5, 2.0); ctx.fill()
    # Sleek Kurzgesagt car body + cabin
    kl.round_rect(ctx, -32, -12, 64, 14, 5); ctx.set_source_rgba(*col, alpha); ctx.fill()
    kl.round_rect(ctx, -18, -22, 34, 12, 5.5); ctx.set_source_rgba(*col, alpha); ctx.fill()
    kl.round_rect(ctx, -13, -19.5, 24, 7.5, 3); ctx.set_source_rgba(0.94, 0.97, 1.0, alpha * 0.72); ctx.fill()
    # Headlight + taillight
    ctx.arc(30, -6.5, 2.6, 0, math.tau); ctx.set_source_rgba(1.0, 0.92, 0.55, min(1.0, alpha * 1.4)); ctx.fill()
    ctx.arc(-30, -6.5, 2.2, 0, math.tau); ctx.set_source_rgba(1.0, 0.35, 0.42, min(1.0, alpha * 1.2)); ctx.fill()
    # Grounded wheels with subtle hubcaps
    for wx_c in (-17, 17):
        ctx.arc(wx_c, 1.5, 5.5, 0, math.tau); ctx.set_source_rgba(0.10, 0.11, 0.16, min(1.0, alpha * 1.3)); ctx.fill()
        ctx.arc(wx_c, 1.5, 2.2, 0, math.tau); ctx.set_source_rgba(0.75, 0.80, 0.88, alpha); ctx.fill()
    ctx.restore()


# --- v10.4 STUDIO DEPTH SANDWICH, WALL CLOCK & RAINY SIDEWALK PASSERBY ---

def draw_foreground_bokeh_frame(ctx, W, H, side="both", tint_rgb=(0.08, 0.24, 0.20), alpha=0.55):
    """
    v10.4 3-Layer Depth Sandwich Foreground Framing:
    Draws soft close-to-camera plant fronds / architectural corner edges meant to be rendered on a
    foreground surface with Gaussian blur (sigma=5..7) for true cinematic 3D depth!
    """
    ctx.save()
    ctx.set_source_rgba(*tint_rgb, alpha)
    if side in ("left", "both"):
        for ang, r in [(-0.45, 52), (-0.15, 68), (0.22, 46)]:
            ctx.save(); ctx.translate(-12, H - 10); ctx.rotate(ang)
            ctx.scale(0.55, 1.85); ctx.arc(0, -r * 0.6, r * 0.45, 0, math.tau); ctx.fill(); ctx.restore()
    if side in ("right", "both"):
        for ang, r in [(0.45, 52), (0.15, 68), (-0.22, 46)]:
            ctx.save(); ctx.translate(W + 12, H - 10); ctx.rotate(ang)
            ctx.scale(0.55, 1.85); ctx.arc(0, -r * 0.6, r * 0.45, 0, math.tau); ctx.fill(); ctx.restore()
    ctx.restore()


def draw_wall_clock(ctx, cx, cy, hour_val=9.5, radius=18.0, frame_rgb=(0.24, 0.18, 0.16)):
    """v10.4 Animated Wall Clock whose hands rotate smoothly across time-jumps or long scenes."""
    ctx.save()
    ctx.translate(cx, cy)
    ctx.arc(0, 0, radius, 0, math.tau); ctx.set_source_rgb(*frame_rgb); ctx.fill()
    ctx.arc(0, 0, radius - 3.0, 0, math.tau); ctx.set_source_rgb(0.97, 0.96, 0.92); ctx.fill()
    # Hour & minute hands
    m_ang = (hour_val % 1.0) * math.tau - math.pi * 0.5
    h_ang = ((hour_val % 12.0) / 12.0) * math.tau - math.pi * 0.5
    ctx.set_source_rgb(0.14, 0.14, 0.22); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.set_line_width(2.2); ctx.move_to(0, 0); ctx.line_to(math.cos(h_ang) * (radius * 0.48), math.sin(h_ang) * (radius * 0.48)); ctx.stroke()
    ctx.set_line_width(1.5); ctx.move_to(0, 0); ctx.line_to(math.cos(m_ang) * (radius * 0.72), math.sin(m_ang) * (radius * 0.72)); ctx.stroke()
    ctx.arc(0, 0, 2.0, 0, math.tau); ctx.fill()
    ctx.restore()


def draw_window_passerby(ctx, wx, wy, ww, wh, u_loop, umbrella=True, color_hex="#38BDF8", alpha=0.45):
    """v10.4 Soft silhouette pedestrian (with optional umbrella in rain!) walking along the window sidewalk."""
    sidewalk_y = wy + wh - 26
    prog = (u_loop * 1.0 + 0.55) % 1.0
    px = wx + ww + 30 - prog * (ww + 60)
    bob = abs(math.sin(prog * math.tau * 10.0)) * 2.5
    ctx.save()
    ctx.translate(px, sidewalk_y - bob)
    ctx.set_source_rgba(0.12, 0.13, 0.22, alpha)
    kl.round_rect(ctx, -5.5, -24, 11, 18, 4.5); ctx.fill()
    ctx.arc(0, -30, 5.2, 0, math.tau); ctx.fill()
    if umbrella:
        ctx.set_source_rgba(*kl.hex_rgb(color_hex), alpha * 1.2)
        ctx.arc(0, -36, 15, math.pi, 0); ctx.close_path(); ctx.fill()
    ctx.restore()


def compute_perspective_scale(y_pos, fg_ground_y, fg_scale=1.22, depth_slope=0.0065, min_scale=0.62):
    """
    v11.2 True Scale-Depth Coupling Law (ZERO miniature people & ZERO 1-frame scale jumps!):
    Computes physically consistent character/furniture scale strictly from floor elevation `y_pos`:
    - At fg_ground_y (dy=0): returns `fg_scale` (e.g. 1.22)
    - At fg_ground_y - 16 (adjacent bench/table): returns ~1.09 (natural adult proportion, NOT tiny 0.72!)
    - As a character walks back from fg_ground_y to fg_ground_y - 16, scale interpolates smoothly with ZERO pop!
    """
    dy = max(0.0, float(fg_ground_y) - float(y_pos))
    return max(min_scale, float(fg_scale) * (1.0 - dy * depth_slope))


def compute_human_scale_metrics(char_scale=1.75, build="average"):
    """v12.2 Universal Human-Scale Architectural Proportions Calculator.
    Ensures characters (~25-29% of 1280px frame) and rooms/furniture NEVER mismatch!
    Returns exact pixel heights above ground_y (gy) for seats, railings, tables, doors, windows, lamps & trees.
    """
    _by = {"slim": 1.02, "average": 1.00, "broad": 1.01, "tall": 1.08, "petite": 0.91}.get(build, 1.00)
    eff_s = float(char_scale) * _by
    char_h = 176.0 * eff_s          # Full standing character height (~308px at scale=1.75)
    seat_h = 52.0 * eff_s           # EXACT seated hip_y: bed mattress top, bench seat, chair seat MUST match gy - seat_h!
    return {
        "char_h": char_h,
        "seat_h": seat_h,           # Bed mattress top / bench seat / chair seat
        "nightstand_h": seat_h * 0.96,  # Bedside table slightly <= mattress top
        "table_h": char_h * 0.43,   # Bistro / café table top
        "waist_h": char_h * 0.50,   # Balcony railing / kitchen counter (WAIST height, NEVER chin height!)
        "window_sill_h": char_h * 0.62,  # Reachable bedroom/room window sill
        "shelf_h": char_h * 1.05,   # Reachable wall shelf above furniture
        "door_h": char_h * 1.24,    # Realistic interior door & full-height office partition
        "lamp_h": char_h * 1.75,    # Outdoor park/street lamp
        "tree_h": char_h * 2.35,    # Majestic outdoor park tree framing upper third
    }


# =============================================================================
# v14.16 REAL-LIFE INFINITE GENERATIVE WORLD ARCHITECTURE KIT
# 10 Trees, 10 Seats, 8 Tables, 8 Windows, 8 Lights, 24 Mood Lightings (+ custom),
# and 14 Living Weather/Atmosphere FX — ALL locked to exact zero-clip physics!
# =============================================================================

TREE_STYLES = (
    "oak", "pine", "cypress", "sakura", "palm",
    "willow", "birch", "maple", "bonsai_pot", "olive",
)
SEAT_STYLES = (
    "cafe_wood", "park_bench", "office_swivel", "cozy_armchair", "bar_stool",
    "subway_bench", "classroom_chair", "wooden_stool", "sofa_loveseat", "bus_stop_bench",
)
TABLE_STYLES = (
    "cafe_pedestal", "office_desk", "dining_long", "diner_counter",
    "coffee_low", "study_drafting", "kitchen_island", "picnic_table",
)
WINDOW_STYLES = (
    "cafe_grid", "arched", "office_panorama", "round_porthole",
    "subway_car", "french_balcony", "skylight_loft", "shoji_screen",
)
LIGHT_STYLES = (
    "festoon_bulbs", "paper_lanterns", "modern_pendants", "street_globes",
    "neon_tube_bar", "vintage_streetlamp", "chandelier_minimal", "desk_arch_lamp",
)


def _wb_rrect(ctx, x, y, w, h, r):
    r = min(r, w * 0.5, h * 0.5)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def draw_kurzgesagt_tree(ctx, tx: float, gy: float, scale: float = 1.0,
                         trunk_col=(0.12, 0.14, 0.22), crown_dark=(0.09, 0.20, 0.31),
                         crown_mid=(0.14, 0.31, 0.42), crown_lit=(1.0, 0.80, 0.46),
                         style: str = "oak", seed: int = 1, light_dir: float = 0.65):
    """v14.18 4-Layer Shaded Kurzgesagt Tree (10 silhouettes, contact shadow, trunk bevel, directional rim-light)."""
    j1 = math.sin(seed * 3.7) * 0.12
    j2 = math.cos(seed * 5.3) * 8.0
    ld = 1.0 if light_dir >= 0 else -1.0
    ctx.save(); ctx.translate(tx, gy); ctx.scale(scale * (1.0 + j1 * 0.4), scale * (1.0 - j1 * 0.3))
    # Layer 0: Soft grounded contact shadow
    ctx.save(); ctx.translate(-ld * 8.0, 2.0); ctx.scale(1.0, 0.24)
    ctx.set_source_rgba(0.03, 0.04, 0.09, 0.36); ctx.arc(0, 0, 56, 0, math.tau); ctx.fill(); ctx.restore()

    if style == "pine":
        ctx.set_source_rgb(*trunk_col); ctx.rectangle(-8, -75, 16, 75); ctx.fill()
        for tier, (y_b, w_t, h_t) in enumerate([(-65, 76, 95), (-125, 62, 85), (-182, 46, 76)]):
            ctx.set_source_rgb(*(crown_dark if tier == 0 else crown_mid))
            ctx.move_to(0, y_b - h_t); ctx.line_to(w_t, y_b); ctx.line_to(-w_t, y_b); ctx.close_path(); ctx.fill()
            ctx.set_source_rgba(crown_lit[0], crown_lit[1], crown_lit[2], 0.20)
            ctx.move_to(0, y_b - h_t); ctx.line_to(w_t, y_b); ctx.line_to(w_t * 0.25, y_b); ctx.close_path(); ctx.fill()
    elif style == "cypress":
        ctx.set_source_rgb(*trunk_col); ctx.rectangle(-6, -55, 12, 55); ctx.fill()
        def _cyp_path(ox=0.0):
            ctx.move_to(ox, -285); ctx.curve_to(ox + 44, -210, ox + 40, -90, ox, -48)
            ctx.curve_to(ox - 40, -90, ox - 44, -210, ox, -285); ctx.close_path()
        ctx.set_source_rgb(*crown_dark); _cyp_path(0.0); ctx.fill()
        ctx.save(); _cyp_path(0.0); ctx.clip()
        ctx.set_source_rgb(*crown_mid); _cyp_path(ld * 10.0); ctx.fill()
        ctx.set_source_rgba(crown_lit[0], crown_lit[1], crown_lit[2], 0.24); _cyp_path(ld * 24.0); ctx.fill()
        ctx.restore()
    elif style == "sakura":
        ctx.set_source_rgb(*trunk_col); ctx.set_line_width(14); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(0, 0); ctx.curve_to(-14, -80, 18, -140, 8, -195); ctx.stroke()
        ctx.set_line_width(8)
        ctx.move_to(6, -145); ctx.curve_to(-32, -165, -54, -182, -68, -196); ctx.stroke()
        ctx.move_to(10, -160); ctx.curve_to(42, -172, 62, -185, 74, -205); ctx.stroke()
        for bx, by, br in [(-64, -204, 42), (68, -212, 40), (6, -238, 56), (-22, -216, 44)]:
            ctx.set_source_rgb(0.76, 0.34, 0.52); ctx.arc(bx, by + 5, br, 0, math.tau); ctx.fill()
            ctx.set_source_rgb(0.96, 0.58, 0.72); ctx.arc(bx, by, br * 0.88, 0, math.tau); ctx.fill()
    elif style == "palm":
        ctx.set_source_rgb(*trunk_col); ctx.set_line_width(15); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(0, 0); ctx.curve_to(22, -85, 16, -165, -8, -245); ctx.stroke()
        for ang in (-2.5, -1.9, -1.2, -0.5, 0.15):
            ctx.save(); ctx.translate(-8, -245); ctx.rotate(ang)
            ctx.set_source_rgb(*crown_mid)
            ctx.move_to(0, 0); ctx.curve_to(36, -24, 72, -18, 96, 12); ctx.curve_to(64, -2, 34, 4, 0, 0); ctx.fill()
            ctx.restore()
    elif style == "willow":
        # Graceful curved trunk with root flare
        ctx.set_source_rgb(*trunk_col)
        ctx.move_to(-16, 0); ctx.curve_to(-10, -55, -8, -125, -5, -188)
        ctx.line_to(6, -188); ctx.curve_to(10, -125, 12, -55, 17, 0); ctx.close_path(); ctx.fill()
        # Lush cascading weeping foliage bell (3-tone Kurzgesagt craft)
        ctx.set_source_rgb(*crown_dark)
        ctx.move_to(-68, -135)
        ctx.curve_to(-78, -215, -44, -268, 0, -268)
        ctx.curve_to(44, -268, 78, -215, 68, -135)
        ctx.curve_to(46, -120, 24, -142, 0, -128)
        ctx.curve_to(-24, -142, -46, -120, -68, -135); ctx.close_path(); ctx.fill()
        ctx.set_source_rgb(*crown_mid)
        ctx.move_to(-52, -148)
        ctx.curve_to(-60, -212, -34, -258, 4, -258)
        ctx.curve_to(40, -258, 62, -212, 54, -148)
        ctx.curve_to(34, -136, 16, -154, 0, -142)
        ctx.curve_to(-18, -154, -36, -136, -52, -148); ctx.close_path(); ctx.fill()
        ctx.save()
        ctx.arc(4, -218, 56, 0, math.tau); ctx.clip()
        ctx.set_source_rgba(crown_lit[0], crown_lit[1], crown_lit[2], 0.24)
        ctx.arc(8, -238, 52, 0, math.tau); ctx.fill()
        ctx.restore()
    elif style == "birch":
        # Slim tapered off-white birch trunk with delicate irregular slate flecks (NO zebra stripes!)
        ctx.set_source_rgb(0.84, 0.85, 0.88)
        ctx.move_to(-8, 0); ctx.line_to(-5.5, -205); ctx.line_to(5.5, -205); ctx.line_to(8, 0); ctx.close_path(); ctx.fill()
        ctx.set_source_rgba(0.32, 0.34, 0.42, 0.52)
        for by, dx, w_f in [(-172, -3, 5), (-138, 0, 4), (-96, -4, 5.5), (-58, 1, 4), (-26, -3, 5)]:
            ctx.rectangle(dx, by, w_f, 2.0); ctx.fill()
        for bx, by, br in [(-36, -196, 38), (36, -202, 36), (-10, -236, 48), (18, -228, 38)]:
            ctx.set_source_rgb(*crown_dark); ctx.arc(bx, by + 5, br, 0, math.tau); ctx.fill()
            ctx.set_source_rgb(*crown_mid); ctx.arc(bx + ld * 3, by, br * 0.88, 0, math.tau); ctx.fill()
        ctx.save(); ctx.arc(-10, -236, 44, 0, math.tau); ctx.clip()
        ctx.set_source_rgba(crown_lit[0], crown_lit[1], crown_lit[2], 0.22); ctx.arc(-10 + ld * 10, -248, 42, 0, math.tau); ctx.fill(); ctx.restore()
    elif style == "maple":
        ctx.set_source_rgb(*trunk_col); ctx.move_to(-10, 0); ctx.line_to(-6, -175); ctx.line_to(6, -175); ctx.line_to(10, 0); ctx.close_path(); ctx.fill()
        for bx, by, br in [(-46, -188, 44), (44, -190, 42), (0, -232, 58)]:
            ctx.set_source_rgb(0.74, 0.24, 0.16); ctx.arc(bx, by + 6, br, 0, math.tau); ctx.fill()
            ctx.set_source_rgb(0.94, 0.44, 0.20); ctx.arc(bx, by, br * 0.86, 0, math.tau); ctx.fill()
    elif style == "bonsai_pot":
        ctx.set_source_rgb(0.54, 0.28, 0.22); _wb_rrect(ctx, -32, -34, 64, 34, 7); ctx.fill()
        ctx.set_source_rgb(*trunk_col); ctx.set_line_width(11); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(0, -34); ctx.curve_to(-22, -74, 24, -110, 4, -148); ctx.stroke()
        for bx, by, rx, ry in [(-30, -118, 32, 16), (26, -138, 30, 15), (4, -162, 38, 18)]:
            ctx.save(); ctx.translate(bx, by); ctx.scale(1.0, ry / rx)
            ctx.set_source_rgb(*crown_mid); ctx.arc(0, 0, rx, 0, math.tau); ctx.fill(); ctx.restore()
    elif style == "olive":
        ctx.set_source_rgb(0.28, 0.24, 0.22); ctx.set_line_width(13); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(-6, 0); ctx.curve_to(10, -64, -12, -118, 0, -168); ctx.stroke()
        # Lush 5-lobe organic Mediterranean olive canopy (NO 3-ball lollipop!)
        lobes = [(-54, -174, 34), (-22, -206, 42), (16, -214, 46), (52, -182, 36), (4, -178, 40)]
        ctx.set_source_rgb(0.24, 0.36, 0.30)
        for bx, by, br in lobes: ctx.arc(bx, by + 6, br, 0, math.tau)
        ctx.fill()
        ctx.set_source_rgb(0.38, 0.52, 0.42)
        for bx, by, br in lobes: ctx.arc(bx + ld * 3, by, br * 0.88, 0, math.tau)
        ctx.fill()
        ctx.save(); ctx.arc(16, -214, 44, 0, math.tau); ctx.clip()
        ctx.set_source_rgba(crown_lit[0], crown_lit[1], crown_lit[2], 0.24); ctx.arc(16 + ld * 10, -226, 42, 0, math.tau); ctx.fill(); ctx.restore()
    else:  # "oak"
        ctx.set_source_rgb(*trunk_col)
        ctx.move_to(-10, 0); ctx.line_to(-6, -185); ctx.line_to(6, -185); ctx.line_to(10, 0); ctx.close_path(); ctx.fill()
        ctx.set_line_width(9); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(0, -135); ctx.line_to(-32, -172); ctx.move_to(0, -145); ctx.line_to(30, -178); ctx.stroke()
        ctx.set_source_rgb(*crown_dark)
        ctx.arc(-40 + j2 * 0.3, -198, 48, 0, math.tau); ctx.arc(42 - j2 * 0.3, -195, 46, 0, math.tau); ctx.arc(0, -235, 62, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(*crown_mid)
        ctx.arc(-28, -206, 40, 0, math.tau); ctx.arc(32, -204, 38, 0, math.tau); ctx.arc(2, -242, 52, 0, math.tau); ctx.fill()
        ctx.save(); ctx.arc(2, -242, 52, 0, math.tau); ctx.clip()
        ctx.set_source_rgba(crown_lit[0], crown_lit[1], crown_lit[2], 0.24)
        ctx.arc(2 + ld * 6, -254, 50, 0, math.tau); ctx.fill(); ctx.restore()

    ctx.restore()


def draw_overhead_festoon_lanterns(ctx, W: int, gy: float, cam_x: float = 0.0,
                                   post_top_y: float = 618.0, spacing: float = 240.0,
                                   bulb_rgb=(1.0, 0.94, 0.74), style: str = "festoon_bulbs",
                                   indoor: bool = False):
    """Parametric overhead lighting (8 real-life fixture styles) — strictly above actor heads."""
    ctx.save()
    n_posts = int(W // spacing) + 4
    offset = cam_x % spacing
    for idx in range(-1, n_posts):
        x0 = idx * spacing - offset; x1 = x0 + spacing
        if style == "modern_pendants":
            lx = x0 + spacing * 0.5; ly = post_top_y + 18
            ctx.set_source_rgb(0.10, 0.12, 0.20); ctx.set_line_width(3.0); ctx.move_to(lx, 0); ctx.line_to(lx, ly - 12); ctx.stroke()
            ctx.set_source_rgb(0.16, 0.19, 0.29)
            ctx.move_to(lx - 26, ly + 8); ctx.line_to(lx - 10, ly - 16); ctx.line_to(lx + 10, ly - 16); ctx.line_to(lx + 26, ly + 8); ctx.close_path(); ctx.fill()
            ctx.set_source_rgba(bulb_rgb[0], bulb_rgb[1], bulb_rgb[2], 0.30); ctx.arc(lx, ly + 10, 24, 0, math.tau); ctx.fill()
            ctx.set_source_rgb(*bulb_rgb); ctx.arc(lx, ly + 9, 8, 0, math.tau); ctx.fill()
        elif style == "neon_tube_bar":
            lx = x0 + spacing * 0.5; ly = post_top_y + 10
            ctx.set_source_rgba(bulb_rgb[0], bulb_rgb[1], bulb_rgb[2], 0.24); _wb_rrect(ctx, lx - 58, ly - 8, 116, 20, 10); ctx.fill()
            ctx.set_source_rgb(*bulb_rgb); _wb_rrect(ctx, lx - 50, ly - 2, 100, 6, 3); ctx.fill()
        elif style == "vintage_streetlamp":
            ctx.set_source_rgb(0.08, 0.11, 0.18); ctx.rectangle(x0 - 4, post_top_y, 8, gy - post_top_y); ctx.fill()
            ctx.set_line_width(5); ctx.move_to(x0, post_top_y); ctx.curve_to(x0, post_top_y - 26, x0 + 26, post_top_y - 26, x0 + 28, post_top_y - 8); ctx.stroke()
            ctx.set_source_rgba(bulb_rgb[0], bulb_rgb[1], bulb_rgb[2], 0.28); ctx.arc(x0 + 28, post_top_y - 4, 28, 0, math.tau); ctx.fill()
            ctx.set_source_rgb(*bulb_rgb); _wb_rrect(ctx, x0 + 20, post_top_y - 14, 16, 20, 4); ctx.fill()
        elif style == "chandelier_minimal":
            lx = x0 + spacing * 0.5; ly = post_top_y + 14
            ctx.set_source_rgb(0.14, 0.16, 0.24); ctx.set_line_width(2.5)
            ctx.move_to(lx, 0); ctx.line_to(lx, ly); ctx.move_to(lx - 38, ly); ctx.line_to(lx + 38, ly); ctx.stroke()
            for dx in (-38, 0, 38):
                ctx.set_source_rgba(bulb_rgb[0], bulb_rgb[1], bulb_rgb[2], 0.26); ctx.arc(lx + dx, ly - 6, 16, 0, math.tau); ctx.fill()
                ctx.set_source_rgb(*bulb_rgb); ctx.arc(lx + dx, ly - 6, 5.5, 0, math.tau); ctx.fill()
        elif style == "desk_arch_lamp":
            ctx.set_source_rgb(0.14, 0.18, 0.28); ctx.set_line_width(5)
            ctx.move_to(x0, gy); ctx.curve_to(x0 - 12, post_top_y, x0 + 20, post_top_y - 24, x0 + 46, post_top_y + 10); ctx.stroke()
            ctx.set_source_rgba(bulb_rgb[0], bulb_rgb[1], bulb_rgb[2], 0.26); ctx.arc(x0 + 46, post_top_y + 14, 24, 0, math.tau); ctx.fill()
            ctx.set_source_rgb(*bulb_rgb); ctx.arc(x0 + 46, post_top_y + 14, 7, 0, math.tau); ctx.fill()
        elif style == "street_globes":
            ctx.set_source_rgb(0.09, 0.13, 0.22); ctx.rectangle(x0 - 4, post_top_y, 8, gy - post_top_y); ctx.fill()
            ctx.set_source_rgba(bulb_rgb[0], bulb_rgb[1], bulb_rgb[2], 0.26); ctx.arc(x0, post_top_y - 6, 30, 0, math.tau); ctx.fill()
            ctx.set_source_rgb(*bulb_rgb); ctx.arc(x0, post_top_y - 6, 13, 0, math.tau); ctx.fill()
        else:
            if indoor:
                # Indoor ceiling drop wire (NEVER draws street poles inside a room!)
                ctx.set_source_rgba(0.14, 0.16, 0.24, 0.75); ctx.set_line_width(2.0)
                ctx.move_to(x0, 0); ctx.line_to(x0, post_top_y + 4); ctx.stroke()
            else:
                ctx.set_source_rgb(0.09, 0.13, 0.22); ctx.rectangle(x0 - 3, post_top_y, 6, gy - post_top_y); ctx.fill()
                ctx.arc(x0, post_top_y, 5, 0, math.tau); ctx.fill()
            ctx.set_source_rgba(0.12, 0.18, 0.28, 0.82); ctx.set_line_width(2.2)
            ctx.move_to(x0, post_top_y + 4)
            ctx.curve_to(x0 + spacing * 0.33, post_top_y + 44, x1 - spacing * 0.33, post_top_y + 44, x1, post_top_y + 4); ctx.stroke()
            for frac in (0.33, 0.67):
                lx = x0 + spacing * frac; ly = post_top_y + 32.0
                if style == "paper_lanterns":
                    ctx.set_source_rgba(1.0, 0.56, 0.36, 0.28); ctx.arc(lx, ly + 8, 24, 0, math.tau); ctx.fill()
                    ctx.set_source_rgb(0.98, 0.46, 0.34); _wb_rrect(ctx, lx - 10, ly - 4, 20, 24, 9); ctx.fill()
                    ctx.set_source_rgb(1.0, 0.88, 0.56); ctx.rectangle(lx - 6, ly - 6, 12, 3); ctx.rectangle(lx - 6, ly + 19, 12, 3); ctx.fill()
                else:
                    ctx.set_source_rgb(0.11, 0.15, 0.25); _wb_rrect(ctx, lx - 5, ly - 7, 10, 5, 2); ctx.fill()
                    ctx.set_source_rgba(bulb_rgb[0], bulb_rgb[1], bulb_rgb[2], 0.26); ctx.arc(lx, ly + 3, 20, 0, math.tau); ctx.fill()
                    ctx.set_source_rgb(*bulb_rgb); ctx.arc(lx, ly + 3, 6.2, 0, math.tau); ctx.fill()
    ctx.restore()


def draw_flush_chair(ctx, cx: float, seat_y: float, gy: float, facing: int = 1,
                     col=(0.34, 0.21, 0.16), style: str = "cafe_wood", rim_col=(1.0, 0.86, 0.56)):
    """v14.18 4-Layer Shaded Seating (10 styles) — contact shadow + bevel highlight + exact StageLayout.seat_y lock."""
    ctx.save()
    bx = cx - facing * 42; fx = cx + facing * 34
    # Soft grounded floor contact shadow under chair
    ctx.save(); ctx.translate(cx, gy + 2.0); ctx.scale(1.0, 0.22)
    ctx.set_source_rgba(0.02, 0.03, 0.08, 0.38); ctx.arc(0, 0, 52, 0, math.tau); ctx.fill(); ctx.restore()
    if style == "office_swivel":
        ctx.set_source_rgb(0.14, 0.16, 0.24)
        ctx.rectangle(cx - 5, seat_y + 8, 10, gy - (seat_y + 18)); ctx.fill()
        _wb_rrect(ctx, cx - 34, gy - 12, 68, 8, 4); ctx.fill()
        ctx.set_source_rgb(*col)
        br_x = bx + facing * 14
        _wb_rrect(ctx, br_x - 10, seat_y - 108, 20, 96, 10); ctx.fill()
        _wb_rrect(ctx, min(bx, fx) - 6, seat_y - 4, abs(fx - bx) + 18, 18, 9); ctx.fill()
    elif style in ("cozy_armchair", "sofa_loveseat"):
        # v14.35 Sculpted 4-Layer Armchair (tapered wooden legs, plush backrest, seat cushion, side armrest)
        extra = 22 if style == "sofa_loveseat" else 0
        x_lo = min(bx, fx) - 14 - extra * 0.3
        cw = abs(fx - bx) + 30 + extra
        dark_c = (col[0] * 0.72, col[1] * 0.72, col[2] * 0.76)
        hi_c = (min(1.0, col[0] + 0.14), min(1.0, col[1] + 0.12), min(1.0, col[2] + 0.12))
        # Tapered wooden feet
        ctx.set_source_rgb(0.18, 0.11, 0.09)
        ctx.rectangle(x_lo + 10, gy - 22, 9, 22); ctx.rectangle(x_lo + cw - 19, gy - 22, 9, 22); ctx.fill()
        # Angled plush backrest
        ctx.set_source_rgb(*dark_c)
        _wb_rrect(ctx, bx - 18 - extra * 0.4, seat_y - 104, 38 + extra * 0.35, 108, 16); ctx.fill()
        ctx.set_source_rgba(*hi_c, 0.32)
        _wb_rrect(ctx, bx - 14 - extra * 0.3, seat_y - 98, 22, 76, 10); ctx.fill()
        # Base frame + thick seat cushion with piping highlight
        ctx.set_source_rgb(*dark_c)
        _wb_rrect(ctx, x_lo, seat_y + 12, cw, gy - seat_y - 30, 12); ctx.fill()
        ctx.set_source_rgb(*col)
        _wb_rrect(ctx, x_lo - 2, seat_y - 5, cw + 4, 24, 11); ctx.fill()
        ctx.set_source_rgba(*hi_c, 0.45)
        _wb_rrect(ctx, x_lo + 6, seat_y - 2, cw - 12, 5, 2.5); ctx.fill()
        # Rolled side armrest
        ctx.set_source_rgb(col[0] * 0.88, col[1] * 0.88, col[2] * 0.90)
        _wb_rrect(ctx, bx - 10, seat_y - 42, cw * 0.62, 16, 8); ctx.fill()
    elif style in ("park_bench", "bus_stop_bench"):
        ctx.set_source_rgb(0.12, 0.15, 0.22)
        ctx.rectangle(bx - 4, seat_y - 96, 8, gy - (seat_y - 96)); ctx.rectangle(fx - 4, seat_y + 4, 8, gy - (seat_y + 4)); ctx.fill()
        ctx.set_source_rgb(*col)
        for sy in (seat_y - 88, seat_y - 62, seat_y - 36):
            _wb_rrect(ctx, bx - 10, sy, 20, 18, 5); ctx.fill()
        _wb_rrect(ctx, min(bx, fx) - 12, seat_y - 4, abs(fx - bx) + 28, 16, 6); ctx.fill()
    elif style == "subway_bench":
        ctx.set_source_rgb(0.24, 0.28, 0.36)
        _wb_rrect(ctx, min(bx, fx) - 14, seat_y - 4, abs(fx - bx) + 34, 14, 5); ctx.fill()
        ctx.set_source_rgb(0.16, 0.19, 0.26)
        ctx.rectangle(min(bx, fx) - 6, seat_y + 10, abs(fx - bx) + 18, gy - (seat_y + 10)); ctx.fill()
    elif style == "classroom_chair":
        ctx.set_source_rgb(0.18, 0.22, 0.30); ctx.set_line_width(6)
        ctx.move_to(bx, gy); ctx.line_to(bx, seat_y - 95); ctx.move_to(fx, gy); ctx.line_to(fx, seat_y + 4); ctx.stroke()
        ctx.set_source_rgb(*col)
        _wb_rrect(ctx, bx - 8, seat_y - 94, 16, 38, 6); ctx.fill()
        _wb_rrect(ctx, min(bx, fx) - 8, seat_y - 4, abs(fx - bx) + 20, 14, 6); ctx.fill()
    elif style in ("bar_stool", "wooden_stool"):
        if style == "wooden_stool":
            ctx.set_source_rgb(col[0] * 0.72, col[1] * 0.72, col[2] * 0.72)
            ctx.rectangle(cx - 24, seat_y + 6, 8, gy - (seat_y + 6)); ctx.rectangle(cx + 16, seat_y + 6, 8, gy - (seat_y + 6)); ctx.fill()
        else:
            ctx.set_source_rgb(0.14, 0.16, 0.24)
            ctx.rectangle(cx - 5, seat_y + 6, 10, gy - (seat_y + 6)); ctx.fill()
            _wb_rrect(ctx, cx - 28, gy - 10, 56, 10, 5); ctx.fill()
        ctx.set_source_rgb(*col); _wb_rrect(ctx, cx - 38, seat_y - 4, 76, 16, 8); ctx.fill()
    else:  # "cafe_wood"
        ctx.set_source_rgb(col[0] * 0.72, col[1] * 0.72, col[2] * 0.72)
        _wb_rrect(ctx, bx - 6, seat_y - 112, 12, gy - (seat_y - 112), 5); ctx.fill()
        ctx.set_source_rgb(*col); _wb_rrect(ctx, bx - 9, seat_y - 104, 18, 50, 6); ctx.fill()
        ctx.set_source_rgb(col[0] * 0.78, col[1] * 0.78, col[2] * 0.78)
        _wb_rrect(ctx, fx - 5, seat_y + 4, 10, gy - (seat_y + 4), 4); ctx.fill()
        ctx.set_source_rgb(min(1.0, col[0] + 0.10), min(1.0, col[1] + 0.08), min(1.0, col[2] + 0.06))
        _wb_rrect(ctx, min(bx, fx) - 10, seat_y - 4, abs(fx - bx) + 24, 16, 7); ctx.fill()
    # Unified top-edge seat bevel highlight
    ctx.set_source_rgba(rim_col[0], rim_col[1], rim_col[2], 0.26)
    ctx.rectangle(min(bx, fx) - 4, seat_y - 3, abs(fx - bx) + 12, 3.0); ctx.fill()
    ctx.restore()


def draw_flush_table(ctx, cx: float, table_y: float, gy: float, width: float = 230.0,
                     col=(0.42, 0.25, 0.18), rim_col=(1.0, 0.80, 0.42), style: str = "cafe_pedestal"):
    """v14.18 4-Layer Shaded Table (8 styles) with grounded floor shadow, under-shadow & rim highlight."""
    ctx.save()
    ctx.save(); ctx.translate(cx, gy + 2.0); ctx.scale(1.0, 0.18)
    ctx.set_source_rgba(0.02, 0.03, 0.08, 0.40); ctx.arc(0, 0, width * 0.44, 0, math.tau); ctx.fill(); ctx.restore()
    if style in ("office_desk", "study_drafting"):
        ctx.set_source_rgb(col[0] * 0.62, col[1] * 0.62, col[2] * 0.66)
        ctx.rectangle(cx - width * 0.46, table_y + 12, 14, gy - (table_y + 12))
        ctx.rectangle(cx + width * 0.46 - 58, table_y + 12, 58, gy - (table_y + 12)); ctx.fill()
    elif style in ("dining_long", "coffee_low", "picnic_table"):
        ctx.set_source_rgb(col[0] * 0.65, col[1] * 0.65, col[2] * 0.65)
        ctx.rectangle(cx - width * 0.44, table_y + 12, 12, gy - (table_y + 12))
        ctx.rectangle(cx + width * 0.44 - 12, table_y + 12, 12, gy - (table_y + 12)); ctx.fill()
        if style == "picnic_table":
            ctx.rectangle(cx - width * 0.40, gy - 44, width * 0.80, 10); ctx.fill()
    elif style in ("diner_counter", "kitchen_island"):
        ctx.set_source_rgb(col[0] * 0.55, col[1] * 0.58, col[2] * 0.64)
        ctx.rectangle(cx - width * 0.48, table_y + 12, width * 0.96, gy - (table_y + 12)); ctx.fill()
    else:  # "cafe_pedestal"
        ctx.set_source_rgb(col[0] * 0.55, col[1] * 0.55, col[2] * 0.58)
        ctx.rectangle(cx - 8, table_y + 12, 16, gy - (table_y + 12)); ctx.fill()
        _wb_rrect(ctx, cx - 54, gy - 12, 108, 14, 6); ctx.fill()
    ctx.set_source_rgba(0.04, 0.03, 0.07, 0.45)
    _wb_rrect(ctx, cx - width * 0.48, table_y + 15, width * 0.96, 9, 4); ctx.fill()
    ctx.set_source_rgb(*col); _wb_rrect(ctx, cx - width * 0.5, table_y, width, 17, 7); ctx.fill()
    ctx.set_source_rgba(rim_col[0], rim_col[1], rim_col[2], 0.42)
    ctx.rectangle(cx - width * 0.46, table_y + 1, width * 0.92, 3.5); ctx.fill()
    ctx.restore()


def draw_living_window(ctx, wx: float, wy: float, ww: float, wh: float, t: float = 0.0,
                       weather: str = "rain", style: str = "cafe_grid"):
    """Parametric living window (8 real-life styles) with glass sheen & outside motion."""
    ctx.save()
    def _clip_shape(pad=0.0):
        if style == "round_porthole":
            r = min(ww, wh) * 0.5 + pad
            ctx.arc(wx + ww * 0.5, wy + wh * 0.5, r, 0, math.tau)
        elif style == "arched":
            r = ww * 0.5 + pad
            ctx.new_sub_path()
            ctx.arc(wx + ww * 0.5, wy + ww * 0.5, r, math.pi, math.tau)
            ctx.line_to(wx + ww + pad, wy + wh + pad); ctx.line_to(wx - pad, wy + wh + pad); ctx.close_path()
        else:
            rad = 26 if style == "subway_car" else (12 if pad > 0 else 8)
            _wb_rrect(ctx, wx - pad, wy - pad, ww + pad * 2, wh + pad * 2, rad)

    _clip_shape(12.0); ctx.set_source_rgb(0.11, 0.09, 0.16); ctx.fill()
    _clip_shape(0.0); ctx.clip()
    spat = cairo.LinearGradient(0, wy, 0, wy + wh)
    if weather == "sunset":
        spat.add_color_stop_rgb(0.0, 0.14, 0.18, 0.34); spat.add_color_stop_rgb(1.0, 0.94, 0.56, 0.38)
    elif weather == "day":
        spat.add_color_stop_rgb(0.0, 0.24, 0.56, 0.84); spat.add_color_stop_rgb(1.0, 0.78, 0.89, 0.96)
    else:
        spat.add_color_stop_rgb(0.0, 0.07, 0.09, 0.22); spat.add_color_stop_rgb(1.0, 0.28, 0.20, 0.35)
    ctx.set_source(spat); ctx.rectangle(wx, wy, ww, wh); ctx.fill()

    # Embedded 4-Layer Kurzgesagt City Skyline (NEVER an empty window!)
    draw_city_skyline_layer(ctx, wx, wy, ww, wh, seed=3 if style == "arched" else 7,
                            lit_rgb=(1.0, 0.84, 0.48) if weather != "day" else (0.85, 0.94, 1.0))
    car_x = wx - 80 + ((t * 95.0) % (ww + 240))
    cg = cairo.RadialGradient(car_x, wy + wh - 32, 6, car_x, wy + wh - 32, 95)
    cg.add_color_stop_rgba(0.0, 1.0, 0.90, 0.62, 0.38); cg.add_color_stop_rgba(1.0, 1.0, 0.72, 0.32, 0.0)
    ctx.set_source(cg); ctx.arc(car_x, wy + wh - 32, 95, 0, math.tau); ctx.fill()
    ctx.set_source_rgba(0.85, 0.94, 1.0, 0.065)
    ctx.move_to(wx + ww * 0.14, wy); ctx.line_to(wx + ww * 0.32, wy)
    ctx.line_to(wx + ww * 0.05, wy + wh); ctx.line_to(wx - ww * 0.10, wy + wh); ctx.close_path(); ctx.fill()

    if weather == "rain":
        # v14.35 Physically accurate rain: velocity (-vx, +vy) matches streak vector (-dx, +dy)!
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(36):
            spd_y = 220.0 + (i % 4) * 38.0
            vx = -spd_y * 0.24
            rx = wx + ((i * 43 + t * vx) % (ww + 60)) - 30
            ry = wy + ((i * 61 + t * spd_y) % (wh + 50)) - 25
            slen = 18.0 + (i % 3) * 6.0
            ctx.set_source_rgba(0.76, 0.88, 1.0, 0.16 + (i % 3) * 0.07)
            ctx.set_line_width(1.3 + (i % 2) * 0.5)
            ctx.move_to(rx, ry); ctx.line_to(rx - slen * 0.24, ry + slen); ctx.stroke()
        # Subtle glass rain droplets clinging to window pane
        for di in range(18):
            dx_g = wx + 18 + ((di * 53) % max(20, int(ww - 36)))
            dy_g = wy + 34 + ((di * 79 + t * (4.5 + (di % 3) * 2.5)) % max(40, int(wh - 60)))
            ctx.set_source_rgba(0.84, 0.92, 1.0, 0.22)
            ctx.arc(dx_g, dy_g, 1.6 + (di % 2) * 0.8, 0, math.tau); ctx.fill()

    ctx.set_source_rgb(0.12, 0.09, 0.16)
    if style in ("office_panorama", "french_balcony"):
        ctx.rectangle(wx + ww * 0.33 - 4, wy, 8, wh); ctx.rectangle(wx + ww * 0.67 - 4, wy, 8, wh); ctx.fill()
    elif style == "shoji_screen":
        for frac in (0.25, 0.5, 0.75):
            ctx.rectangle(wx + ww * frac - 3, wy, 6, wh); ctx.rectangle(wx, wy + wh * frac - 3, ww, 6)
        ctx.fill()
    elif style == "round_porthole":
        ctx.rectangle(wx + ww * 0.5 - 4, wy, 8, wh); ctx.rectangle(wx, wy + wh * 0.5 - 4, ww, 8); ctx.fill()
    elif style != "subway_car":
        ctx.rectangle(wx + ww * 0.5 - 5, wy, 10, wh); ctx.rectangle(wx, wy + wh * 0.56, ww, 10); ctx.fill()
    ctx.restore()


# =============================================================================
# v14.16 REAL-LIFE MOOD LIGHTING SYSTEM (24 PRESETS + INFINITE CUSTOM COMPOSER)
# & 14 LIVING WEATHER/ATMOSPHERE FX LAYERS
# =============================================================================
MOOD_LIGHTING_PRESETS = {
    "pre_dawn_blue":        {"sky_top": (0.04, 0.07, 0.18), "sky_mid": (0.10, 0.16, 0.32), "sky_bot": (0.24, 0.30, 0.48), "rim": (0.68, 0.80, 1.00), "shadow": (0.04, 0.06, 0.14)},
    "golden_dawn":          {"sky_top": (0.22, 0.28, 0.50), "sky_mid": (0.68, 0.44, 0.48), "sky_bot": (0.99, 0.76, 0.48), "rim": (1.00, 0.90, 0.62), "shadow": (0.14, 0.14, 0.26)},
    "misty_sunrise":        {"sky_top": (0.18, 0.26, 0.40), "sky_mid": (0.48, 0.52, 0.62), "sky_bot": (0.96, 0.78, 0.64), "rim": (1.00, 0.90, 0.74), "shadow": (0.14, 0.18, 0.28)},
    "crisp_morning":        {"sky_top": (0.14, 0.40, 0.68), "sky_mid": (0.32, 0.62, 0.82), "sky_bot": (0.82, 0.90, 0.96), "rim": (1.00, 0.96, 0.82), "shadow": (0.12, 0.22, 0.38)},
    "office_fluorescent":   {"sky_top": (0.18, 0.24, 0.34), "sky_mid": (0.28, 0.34, 0.44), "sky_bot": (0.42, 0.48, 0.58), "rim": (0.84, 0.94, 1.00), "shadow": (0.11, 0.14, 0.22)},
    "bright_noon":          {"sky_top": (0.12, 0.48, 0.80), "sky_mid": (0.34, 0.70, 0.92), "sky_bot": (0.74, 0.88, 0.97), "rim": (1.00, 0.98, 0.90), "shadow": (0.14, 0.28, 0.46)},
    "tropical_high_sun":    {"sky_top": (0.06, 0.50, 0.76), "sky_mid": (0.20, 0.72, 0.86), "sky_bot": (0.76, 0.94, 0.92), "rim": (1.00, 0.96, 0.76), "shadow": (0.08, 0.28, 0.42)},
    "harsh_midday_heat":    {"sky_top": (0.24, 0.44, 0.66), "sky_mid": (0.58, 0.68, 0.74), "sky_bot": (0.96, 0.88, 0.70), "rim": (1.00, 0.94, 0.68), "shadow": (0.22, 0.26, 0.34)},
    "warm_afternoon":       {"sky_top": (0.16, 0.36, 0.62), "sky_mid": (0.44, 0.56, 0.70), "sky_bot": (0.96, 0.80, 0.58), "rim": (1.00, 0.90, 0.60), "shadow": (0.14, 0.20, 0.32)},
    "late_afternoon_slant": {"sky_top": (0.16, 0.24, 0.44), "sky_mid": (0.46, 0.38, 0.48), "sky_bot": (0.98, 0.72, 0.42), "rim": (1.00, 0.84, 0.48), "shadow": (0.14, 0.14, 0.26)},
    "golden_hour":          {"sky_top": (0.12, 0.16, 0.34), "sky_mid": (0.48, 0.28, 0.38), "sky_bot": (0.98, 0.62, 0.34), "rim": (1.00, 0.82, 0.44), "shadow": (0.14, 0.10, 0.22)},
    "pink_sunset":          {"sky_top": (0.16, 0.14, 0.36), "sky_mid": (0.58, 0.30, 0.48), "sky_bot": (0.98, 0.62, 0.66), "rim": (1.00, 0.78, 0.76), "shadow": (0.16, 0.10, 0.24)},
    "purple_twilight":      {"sky_top": (0.08, 0.07, 0.22), "sky_mid": (0.26, 0.16, 0.38), "sky_bot": (0.58, 0.32, 0.52), "rim": (0.92, 0.68, 0.98), "shadow": (0.08, 0.06, 0.18)},
    "rainy_dusk":           {"sky_top": (0.07, 0.09, 0.22), "sky_mid": (0.16, 0.16, 0.30), "sky_bot": (0.28, 0.22, 0.34), "rim": (0.64, 0.82, 1.00), "shadow": (0.06, 0.07, 0.16)},
    "stormy_grey":          {"sky_top": (0.10, 0.13, 0.20), "sky_mid": (0.20, 0.24, 0.30), "sky_bot": (0.34, 0.38, 0.44), "rim": (0.76, 0.86, 0.96), "shadow": (0.08, 0.10, 0.16)},
    "overcast_mist":        {"sky_top": (0.24, 0.28, 0.36), "sky_mid": (0.40, 0.45, 0.52), "sky_bot": (0.62, 0.66, 0.72), "rim": (0.86, 0.90, 0.95), "shadow": (0.16, 0.19, 0.26)},
    "autumn_amber":         {"sky_top": (0.18, 0.16, 0.30), "sky_mid": (0.46, 0.28, 0.28), "sky_bot": (0.94, 0.58, 0.32), "rim": (1.00, 0.78, 0.40), "shadow": (0.16, 0.10, 0.16)},
    "winter_pale":          {"sky_top": (0.22, 0.30, 0.44), "sky_mid": (0.46, 0.56, 0.68), "sky_bot": (0.82, 0.88, 0.94), "rim": (0.94, 0.98, 1.00), "shadow": (0.16, 0.22, 0.34)},
    "cozy_lamp_night":      {"sky_top": (0.14, 0.10, 0.20), "sky_mid": (0.24, 0.16, 0.22), "sky_bot": (0.36, 0.22, 0.20), "rim": (1.00, 0.80, 0.42), "shadow": (0.09, 0.06, 0.12)},
    "cafe_warm_night":      {"sky_top": (0.11, 0.08, 0.16), "sky_mid": (0.22, 0.14, 0.18), "sky_bot": (0.44, 0.26, 0.20), "rim": (1.00, 0.76, 0.38), "shadow": (0.08, 0.05, 0.10)},
    "neon_midnight":        {"sky_top": (0.04, 0.05, 0.14), "sky_mid": (0.09, 0.10, 0.24), "sky_bot": (0.18, 0.14, 0.34), "rim": (0.24, 0.88, 0.98), "shadow": (0.04, 0.04, 0.12)},
    "subway_tungsten":      {"sky_top": (0.09, 0.11, 0.16), "sky_mid": (0.16, 0.19, 0.24), "sky_bot": (0.26, 0.28, 0.30), "rim": (0.96, 0.88, 0.64), "shadow": (0.07, 0.08, 0.12)},
    "moonlit_silver":       {"sky_top": (0.04, 0.07, 0.16), "sky_mid": (0.10, 0.16, 0.28), "sky_bot": (0.20, 0.28, 0.40), "rim": (0.82, 0.92, 1.00), "shadow": (0.04, 0.06, 0.14)},
    "starlit_clarity":      {"sky_top": (0.04, 0.10, 0.22), "sky_mid": (0.08, 0.22, 0.36), "sky_bot": (0.14, 0.36, 0.48), "rim": (0.22, 0.95, 0.78), "shadow": (0.04, 0.09, 0.18)},
}


def compose_custom_lighting(sky_top, sky_mid, sky_bot, rim=(1.0, 0.90, 0.65), shadow=(0.08, 0.10, 0.18)) -> dict:
    """Infinite custom lighting composer — build any real-life mood beyond the 24 presets."""
    return {"sky_top": sky_top, "sky_mid": sky_mid, "sky_bot": sky_bot, "rim": rim, "shadow": shadow}


def draw_mood_sky(ctx, W: int, H: int, mood="golden_dawn", horizon_frac: float = 0.72):
    """Draws harmonized 3-stop sky from MOOD_LIGHTING_PRESETS or a custom dict from compose_custom_lighting."""
    m = mood if isinstance(mood, dict) else MOOD_LIGHTING_PRESETS.get(mood, MOOD_LIGHTING_PRESETS["golden_dawn"])
    pat = cairo.LinearGradient(0, 0, 0, H)
    pat.add_color_stop_rgb(0.0, *m["sky_top"])
    pat.add_color_stop_rgb(horizon_frac * 0.62, *m["sky_mid"])
    pat.add_color_stop_rgb(min(0.95, horizon_frac), *m["sky_bot"])
    pat.add_color_stop_rgb(1.0, *m["shadow"])
    ctx.set_source(pat); ctx.rectangle(0, 0, W, H); ctx.fill()
    return m


WEATHER_FX_MODES = (
    "rain_puddles", "heavy_downpour", "drizzle_mist", "sakura_petals", "autumn_leaves",
    "snow_drift", "blizzard_gust", "sun_motes", "fireflies", "morning_fog",
    "dandelion_seeds", "city_bokeh_lights", "heat_shimmer", "lightning_flash",
)


def draw_weather_atmosphere(ctx, W: int, H: int, gy: float, t: float, weather: str = "sun_motes", count: int = 26):
    """14 real-life weather & atmospheric FX layers."""
    ctx.save()
    if weather in ("rain_puddles", "heavy_downpour", "drizzle_mist"):
        mult = 3 if weather == "heavy_downpour" else (1 if weather == "drizzle_mist" else 2)
        speed = 580 if weather == "heavy_downpour" else (240 if weather == "drizzle_mist" else 420)
        alpha = 0.38 if weather == "heavy_downpour" else (0.18 if weather == "drizzle_mist" else 0.30)
        ctx.set_source_rgba(0.76, 0.88, 1.0, alpha); ctx.set_line_width(2.2 if weather == "heavy_downpour" else 1.7); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for i in range(count * mult):
            dx_r = (12 if weather == "heavy_downpour" else 7)
            dy_r = (32 if weather == "heavy_downpour" else 22)
            vx_r = -speed * (dx_r / float(dy_r))
            rx = (i * 41 + t * vx_r) % (W + 60) - 30
            ry = (i * 73 + t * speed) % (gy + 40) - 20
            ctx.move_to(rx, ry); ctx.line_to(rx - dx_r, ry + dy_r)
        ctx.stroke()
        if weather != "drizzle_mist":
            for k in range(10 if weather == "heavy_downpour" else 8):
                u = (t * 1.5 + k * 0.27) % 1.0
                px = 65 + (k * 87) % (W - 130); py = gy + 12 + (k % 3) * 18
                ctx.set_source_rgba(0.78, 0.90, 1.0, (1.0 - u) * 0.42); ctx.set_line_width(1.8)
                ctx.save(); ctx.translate(px, py); ctx.scale(1.0, 0.28); ctx.arc(0, 0, 5 + u * 26, 0, math.tau); ctx.stroke(); ctx.restore()
    elif weather in ("sakura_petals", "autumn_leaves"):
        cols = [(0.98, 0.68, 0.80), (1.0, 0.82, 0.88)] if weather == "sakura_petals" else [(0.96, 0.52, 0.24), (0.88, 0.34, 0.22), (0.98, 0.74, 0.28)]
        for i in range(count):
            px = (i * 79 + t * (48 + (i % 4) * 12)) % (W + 60) - 30
            py = (i * 53 + t * (34 + (i % 3) * 9) + math.sin(t * 2.0 + i) * 24) % (H - 80)
            ctx.save(); ctx.translate(px, py); ctx.rotate(t * 1.8 + i)
            ctx.set_source_rgba(*cols[i % len(cols)], 0.82)
            ctx.scale(1.0, 0.55); ctx.arc(0, 0, 6.5 if weather == "autumn_leaves" else 5.0, 0, math.tau); ctx.fill(); ctx.restore()
    elif weather in ("snow_drift", "blizzard_gust"):
        gust = 160.0 if weather == "blizzard_gust" else 0.0
        for i in range(count * (3 if weather == "blizzard_gust" else 2)):
            px = (i * 59 + t * gust + math.sin(t * 1.1 + i) * 28) % W
            py = (i * 47 + t * (80 if weather == "blizzard_gust" else 38 + (i % 4) * 10)) % H
            ctx.set_source_rgba(0.96, 0.98, 1.0, 0.45 + (i % 3) * 0.16)
            ctx.arc(px, py, 2.2 + (i % 3) * 1.1, 0, math.tau); ctx.fill()
    elif weather == "fireflies":
        for i in range(count):
            px = (i * 83 + math.sin(t * 0.9 + i * 1.7) * 44) % W
            py = gy - 40 - (i * 39 + math.cos(t * 0.8 + i) * 32) % 420
            tw = 0.25 + 0.75 * (0.5 + 0.5 * math.sin(t * 3.1 + i * 2.1))
            ctx.set_source_rgba(0.88, 1.0, 0.52, 0.22 * tw); ctx.arc(px, py, 12, 0, math.tau); ctx.fill()
            ctx.set_source_rgba(1.0, 1.0, 0.82, 0.90 * tw); ctx.arc(px, py, 3.2, 0, math.tau); ctx.fill()
    elif weather == "morning_fog":
        for band in range(3):
            by = gy - 20 - band * 58
            bx = ((t * (14 + band * 6) + band * 210) % (W + 300)) - 150
            g = cairo.RadialGradient(bx, by, 10, bx, by, 260)
            g.add_color_stop_rgba(0.0, 0.92, 0.95, 1.0, 0.16); g.add_color_stop_rgba(1.0, 0.92, 0.95, 1.0, 0.0)
            ctx.set_source(g); ctx.arc(bx, by, 260, 0, math.tau); ctx.fill()
    elif weather == "dandelion_seeds":
        for i in range(count):
            px = (i * 67 + t * (28 + (i % 3) * 8)) % (W + 40) - 20
            py = 180 + (i * 49 + math.sin(t * 1.5 + i) * 38) % (gy - 220)
            ctx.set_source_rgba(1.0, 0.99, 0.94, 0.72); ctx.arc(px, py, 2.4, 0, math.tau); ctx.fill()
            ctx.set_line_width(1.2); ctx.move_to(px, py); ctx.line_to(px - 6, py + 7); ctx.stroke()
    elif weather == "city_bokeh_lights":
        cols = [(1.0, 0.82, 0.42), (0.36, 0.86, 1.0), (1.0, 0.44, 0.56), (0.98, 0.96, 0.86)]
        for i in range(min(count, 20)):
            px = (i * 97 + math.sin(t * 0.4 + i) * 14) % W; py = 200 + (i * 61) % int(gy - 260)
            r = 10 + (i % 4) * 7
            ctx.set_source_rgba(*cols[i % len(cols)], 0.14 + 0.08 * math.sin(t * 2.0 + i))
            ctx.arc(px, py, r, 0, math.tau); ctx.fill()
    elif weather == "heat_shimmer":
        ctx.set_source_rgba(1.0, 0.94, 0.78, 0.10); ctx.set_line_width(3.0)
        for i in range(6):
            y0 = gy - 12 - i * 26
            ctx.move_to(0, y0)
            for x in range(0, W + 40, 60):
                ctx.line_to(x, y0 + math.sin(x * 0.02 + t * 5.0 + i) * 4.0)
            ctx.stroke()
    elif weather == "lightning_flash":
        cycle = t % 4.5
        if 0.0 <= cycle <= 0.14 or 0.20 <= cycle <= 0.28:
            ctx.set_source_rgba(0.90, 0.96, 1.0, 0.32); ctx.rectangle(0, 0, W, H); ctx.fill()
    else:  # "sun_motes"
        for i in range(count):
            px = (i * 71 + t * 14 + math.sin(t + i) * 18) % W
            py = 140 + (i * 53 - t * 12) % (H - 220)
            a = 0.25 + 0.35 * (0.5 + 0.5 * math.sin(t * 2.0 + i))
            ctx.set_source_rgba(1.0, 0.92, 0.68, a); ctx.arc(px, py, 2.6 + (i % 3) * 0.8, 0, math.tau); ctx.fill()
    ctx.restore()


# =============================================================================
# v14.17 4-LAYER KURZGESAGT CRAFT SET DRESSING & ATMOSPHERIC DEPTH HELPERS
# =============================================================================

def draw_kurzgesagt_celestial(ctx, cx: float, cy: float, r: float = 62.0, kind: str = "moon",
                              t: float = 0.0):
    """Signature concentric stepped Kurzgesagt moon/sun halo + twinkling star motes."""
    ctx.save()
    if kind == "moon":
        core = (1.0, 0.96, 0.80); halo = (0.98, 0.94, 0.78)
    elif kind == "sunset_sun":
        core = (1.0, 0.84, 0.56); halo = (1.0, 0.62, 0.44)
    else:  # "dawn_sun"
        core = (1.0, 0.94, 0.74); halo = (1.0, 0.80, 0.46)
    for idx, (mult, a) in enumerate([(2.75, 0.08), (2.20, 0.13), (1.70, 0.20), (1.28, 0.30)]):
        ctx.set_source_rgba(halo[0], halo[1], halo[2], a)
        ctx.arc(cx, cy, r * mult, 0, math.tau); ctx.fill()
    ctx.set_source_rgb(*core); ctx.arc(cx, cy, r, 0, math.tau); ctx.fill()
    # Delicate nearby star motes
    for i, (dx, dy, sr) in enumerate([(-155, -24, 3.2), (-118, 48, 2.5), (145, -38, 3.0), (168, 36, 2.2), (-68, -112, 2.4), (92, -104, 2.6)]):
        tw = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 2.4 + i * 1.7))
        ctx.set_source_rgba(1.0, 0.96, 0.80, tw)
        ctx.arc(cx + dx, cy + dy, sr, 0, math.tau); ctx.fill()
    ctx.restore()


def draw_city_skyline_layer(ctx, wx: float, wy: float, ww: float, wh: float, seed: int = 3,
                            lit_rgb=(1.0, 0.82, 0.46)):
    """Layered city silhouettes with glowing window grids for rich exterior/window depth."""
    ctx.save()
    # Far misty skyline
    ctx.set_source_rgba(0.10, 0.12, 0.24, 0.88)
    bw_far = ww / 9.0
    for i in range(10):
        h = wh * (0.28 + 0.26 * (0.5 + 0.5 * math.sin(i * 2.3 + seed)))
        ctx.rectangle(wx + i * bw_far - 6, wy + wh - h, bw_far + 8, h)
    ctx.fill()
    # Near crisp buildings + warm lit window grids
    bw = ww / 7.0
    for i in range(8):
        bx = wx + i * bw - 4
        bh = wh * (0.22 + 0.30 * (0.5 + 0.5 * math.cos(i * 1.9 + seed * 1.3)))
        by = wy + wh - bh
        # v14.28 2-tone shaded distant building + subtle lit roof/side bevel
        ctx.set_source_rgb(0.06, 0.08, 0.17)
        ctx.rectangle(bx, by, bw - 3, bh); ctx.fill()
        ctx.set_source_rgba(lit_rgb[0], lit_rgb[1], lit_rgb[2], 0.10)
        ctx.rectangle(bx, by, 4.5, bh); ctx.rectangle(bx, by, bw - 3, 2.5); ctx.fill()
        # Lit windows
        cols = max(2, int((bw - 14) // 16))
        rows = max(2, int((bh - 18) // 22))
        for r_i in range(rows):
            for c_i in range(cols):
                if ((i * 7 + r_i * 5 + c_i * 3 + seed) % 11) < 5:
                    ctx.set_source_rgba(lit_rgb[0], lit_rgb[1], lit_rgb[2], 0.78)
                    ctx.rectangle(bx + 8 + c_i * 15, by + 10 + r_i * 20, 8, 12); ctx.fill()
    ctx.restore()


def draw_interior_set_dressing(ctx, W: int, gy: float, style: str = "cafe", t: float = 0.0):
    """4-Layer Kurzgesagt interior wall dressing so rooms feel rich, lived-in, and cinematic."""
    ctx.save()
    if style == "cafe":
        # Subtle wall wainscoting trim
        ctx.set_source_rgba(0.07, 0.06, 0.12, 0.45)
        ctx.rectangle(0, gy - 175, W, 175); ctx.fill()
        ctx.set_source_rgba(0.28, 0.22, 0.32, 0.55)
        ctx.rectangle(0, gy - 178, W, 5); ctx.fill()
        # Left framed CAFE menu board (human eye-level anchored to gy!)
        mx, my, mw, mh = 34, gy - 475, 64, 96
        ctx.set_source_rgb(0.32, 0.21, 0.16); _wb_rrect(ctx, mx - 5, my - 5, mw + 10, mh + 10, 7); ctx.fill()
        ctx.set_source_rgb(0.11, 0.12, 0.18); _wb_rrect(ctx, mx, my, mw, mh, 4); ctx.fill()
        ctx.set_source_rgb(1.0, 0.84, 0.52); ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(13); ctx.move_to(mx + 13, my + 22); ctx.show_text("CAFE")
        ctx.set_source_rgba(0.84, 0.86, 0.92, 0.65)
        for idx, lw in enumerate((38, 30, 42, 26)):
            _wb_rrect(ctx, mx + 12, my + 34 + idx * 14, lw, 4, 2); ctx.fill()
        # Right hanging terracotta potted vine (anchored relative to gy!)
        px, py = W - 64, gy - 495
        ctx.set_source_rgba(0.18, 0.20, 0.28, 0.85); ctx.set_line_width(2.0)
        ctx.move_to(px, 0); ctx.line_to(px, py); ctx.stroke()
        ctx.set_source_rgb(0.76, 0.40, 0.26); _wb_rrect(ctx, px - 18, py, 36, 26, 7); ctx.fill()
        ctx.set_source_rgb(0.88, 0.50, 0.34); _wb_rrect(ctx, px - 21, py - 3, 42, 7, 3); ctx.fill()
        sway = math.sin(t * 1.6) * 2.5
        for lx, ly, lr, col in [(-16, 28, 10, (0.14, 0.56, 0.44)), (14, 30, 9, (0.18, 0.68, 0.52)), (0, 38, 11, (0.12, 0.48, 0.38)), (8, 46, 8, (0.20, 0.74, 0.56))]:
            ctx.set_source_rgb(*col); ctx.arc(px + lx + sway, py + ly, lr, 0, math.tau); ctx.fill()
    elif style == "office":
        ctx.set_source_rgba(0.07, 0.09, 0.16, 0.45); ctx.rectangle(0, gy - 172, W, 172); ctx.fill()
        ctx.set_source_rgba(0.24, 0.30, 0.42, 0.55); ctx.rectangle(0, gy - 175, W, 4); ctx.fill()
        # Left modern wall clock (clean minimal dial + hands)
        cx_, cy_ = 62, 315
        ctx.set_source_rgb(0.24, 0.28, 0.38); ctx.arc(cx_, cy_, 28, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(0.92, 0.94, 0.98); ctx.arc(cx_, cy_, 23, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(0.14, 0.18, 0.28); ctx.set_line_width(2.6); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(cx_, cy_); ctx.line_to(cx_ - 11, cy_ - 7); ctx.move_to(cx_, cy_); ctx.line_to(cx_ + 4, cy_ - 15); ctx.stroke()
        # Right floating office bookshelf with books + small succulent
        sx, sy = W - 94, 345
        ctx.set_source_rgb(0.36, 0.25, 0.20); _wb_rrect(ctx, sx, sy, 74, 8, 3); ctx.fill()
        for bx, bw, bh, bc in [(sx + 6, 11, 34, (0.24, 0.58, 0.78)), (sx + 19, 10, 28, (0.92, 0.44, 0.36)), (sx + 31, 12, 36, (0.22, 0.72, 0.62))]:
            ctx.set_source_rgb(*bc); _wb_rrect(ctx, bx, sy - bh, bw, bh, 2); ctx.fill()
        ctx.set_source_rgb(0.76, 0.44, 0.30); _wb_rrect(ctx, sx + 50, sy - 16, 18, 16, 3); ctx.fill()
        ctx.set_source_rgb(0.20, 0.66, 0.48); ctx.arc(sx + 59, sy - 20, 9, math.pi, math.tau); ctx.fill()
    elif style == "ramen_diner":
        ctx.set_source_rgba(0.12, 0.08, 0.10, 0.48); ctx.rectangle(0, gy - 170, W, 170); ctx.fill()
        # Left warm wooden izakaya menu slats
        for i, col in enumerate([(0.68, 0.48, 0.30), (0.62, 0.42, 0.26), (0.72, 0.52, 0.32)]):
            px = 26 + i * 24
            ctx.set_source_rgb(*col); _wb_rrect(ctx, px, 295, 18, 72, 3); ctx.fill()
            ctx.set_source_rgba(0.18, 0.12, 0.10, 0.72)
            for row in range(4):
                ctx.rectangle(px + 6, 307 + row * 14, 6, 7); ctx.fill()
        # Right wooden shelf with ceramic sake/tea bottles
        sx, sy = W - 92, 340
        ctx.set_source_rgb(0.42, 0.26, 0.18); _wb_rrect(ctx, sx, sy, 72, 8, 3); ctx.fill()
        for bx, bc in [(sx + 12, (0.86, 0.32, 0.30)), (sx + 32, (0.24, 0.62, 0.58)), (sx + 52, (0.94, 0.76, 0.38))]:
            ctx.set_source_rgb(*bc); _wb_rrect(ctx, bx, sy - 26, 12, 26, 4); ctx.fill()
            ctx.rectangle(bx + 3, sy - 33, 6, 8); ctx.fill()
    elif style == "subway":
        # Overhead metal handrail + hanging grab straps
        ry = 252
        ctx.set_source_rgb(0.28, 0.34, 0.44); ctx.rectangle(0, ry, W, 6); ctx.fill()
        ctx.set_source_rgba(0.72, 0.84, 0.96, 0.35); ctx.rectangle(0, ry, W, 2); ctx.fill()
        for sx in (135, 285, 435, 585):
            sway = math.sin(t * 2.1 + sx * 0.02) * 3.0
            ctx.set_source_rgb(0.22, 0.26, 0.36); ctx.set_line_width(4.0)
            ctx.move_to(sx, ry + 5); ctx.line_to(sx + sway, ry + 42); ctx.stroke()
            ctx.set_source_rgb(0.78, 0.84, 0.92); ctx.set_line_width(5.0)
            ctx.arc(sx + sway, ry + 54, 12, 0, math.tau); ctx.stroke()
        # Subtle subway route map banner above window
        ctx.set_source_rgb(0.12, 0.16, 0.26); _wb_rrect(ctx, 180, 206, 360, 24, 6); ctx.fill()
        ctx.set_source_rgb(0.24, 0.88, 0.96); ctx.set_line_width(3.0)
        ctx.move_to(206, 218); ctx.line_to(514, 218); ctx.stroke()
        for dx in range(214, 520, 48):
            ctx.set_source_rgb(1.0, 0.94, 0.72); ctx.arc(dx, 218, 4.5, 0, math.tau); ctx.fill()
    ctx.restore()


def draw_table_props(ctx, cx: float, table_y: float, t: float = 0.0, style: str = "cafe_couple"):
    """v14.18 6 Real-Life Shaded Table Prop Sets flush on table_y with contact shadows & animated steam/glow."""
    ctx.save()
    def _steam(mx, y0):
        ctx.set_source_rgba(0.94, 0.96, 1.0, 0.36); ctx.set_line_width(2.0); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for s_i in (-5, 5):
            ph = t * 2.2 + s_i + mx * 0.05
            ctx.move_to(mx + s_i, y0)
            ctx.curve_to(mx + s_i + math.sin(ph) * 5, y0 - 14, mx + s_i - math.sin(ph) * 5, y0 - 26, mx + s_i + math.cos(ph) * 3, y0 - 38)
            ctx.stroke()

    if style == "work_study":
        # Sleek silver laptop with soft angled screen light cone (ZERO blue bubble!) + steaming mug
        lg = cairo.LinearGradient(cx - 10, table_y - 42, cx - 85, table_y - 60)
        lg.add_color_stop_rgba(0.0, 0.56, 0.90, 1.0, 0.24); lg.add_color_stop_rgba(1.0, 0.56, 0.90, 1.0, 0.0)
        ctx.set_source(lg)
        ctx.move_to(cx - 16, table_y - 44); ctx.line_to(cx - 88, table_y - 82); ctx.line_to(cx - 88, table_y - 6); ctx.line_to(cx - 10, table_y - 5); ctx.close_path(); ctx.fill()
        ctx.set_source_rgb(0.68, 0.74, 0.84); _wb_rrect(ctx, cx - 54, table_y - 5, 76, 5, 2); ctx.fill()
        ctx.set_source_rgb(0.54, 0.60, 0.72)
        ctx.move_to(cx - 6, table_y - 5); ctx.line_to(cx + 8, table_y - 46); ctx.line_to(cx + 15, table_y - 44); ctx.line_to(cx + 1, table_y - 5); ctx.close_path(); ctx.fill()
        ctx.set_source_rgba(0.76, 0.94, 1.0, 0.82); ctx.set_line_width(2.2)
        ctx.move_to(cx - 5, table_y - 8); ctx.line_to(cx + 7, table_y - 43); ctx.stroke()
        # Steaming yellow mug + small notepad
        ctx.set_source_rgb(0.96, 0.70, 0.24); _wb_rrect(ctx, cx + 48, table_y - 22, 24, 22, 5); ctx.fill()
        ctx.set_source_rgba(1.0, 1.0, 1.0, 0.28); ctx.rectangle(cx + 51, table_y - 19, 5, 14); ctx.fill()
        _steam(cx + 60, table_y - 26)
    elif style == "late_night_ramen":
        # Two balanced steaming ramen bowls (one per character!) + chopsticks + soy bottle
        for rx, bcol in [(cx - 56, (0.82, 0.26, 0.28)), (cx + 56, (0.20, 0.42, 0.56))]:
            ctx.set_source_rgb(*bcol); ctx.arc(rx, table_y - 22, 26, 0, math.pi); ctx.close_path(); ctx.fill()
            ctx.set_source_rgb(0.98, 0.84, 0.46); ctx.rectangle(rx - 22, table_y - 24, 44, 4.5); ctx.fill()
            ctx.set_source_rgb(0.86, 0.68, 0.44); ctx.set_line_width(2.2)
            ctx.move_to(rx - 18, table_y - 25); ctx.line_to(rx + 26, table_y - 33); ctx.stroke()
            _steam(rx, table_y - 28)
        ctx.set_source_rgb(0.18, 0.14, 0.16); _wb_rrect(ctx, cx - 5, table_y - 18, 10, 18, 3); ctx.fill()
        ctx.set_source_rgb(0.86, 0.24, 0.24); ctx.rectangle(cx - 4, table_y - 22, 8, 5); ctx.fill()
    elif style == "coffee_and_pastries":
        # Wooden board + golden croissant + tiny glass flower vase + two steaming mugs
        ctx.set_source_rgb(0.56, 0.36, 0.22); _wb_rrect(ctx, cx - 34, table_y - 6, 68, 6, 3); ctx.fill()
        ctx.set_source_rgb(0.94, 0.68, 0.28); ctx.arc(cx, table_y - 10, 18, math.pi, math.tau); ctx.fill()
        ctx.set_source_rgb(0.84, 0.54, 0.20); ctx.arc(cx, table_y - 12, 11, math.pi, math.tau); ctx.fill()
        for mx, mcol in [(cx - 72, (0.20, 0.76, 0.72)), (cx + 72, (0.94, 0.52, 0.44))]:
            ctx.set_source_rgb(*mcol); _wb_rrect(ctx, mx - 12, table_y - 22, 24, 22, 5); ctx.fill(); _steam(mx, table_y - 26)
    elif style == "sketchbook_palette":
        # Open sketchbook + wooden painter's palette with colorful dabs + brush jar!
        ctx.set_source_rgb(0.95, 0.93, 0.88); _wb_rrect(ctx, cx - 64, table_y - 7, 82, 7, 2); ctx.fill()
        ctx.set_source_rgb(0.68, 0.48, 0.30); ctx.save(); ctx.translate(cx + 38, table_y - 6); ctx.scale(1.0, 0.45); ctx.arc(0, 0, 26, 0, math.tau); ctx.fill(); ctx.restore()
        for dx, pc in [(24, (0.96, 0.34, 0.42)), (36, (1.0, 0.82, 0.30)), (48, (0.24, 0.78, 0.94))]:
            ctx.set_source_rgb(*pc); ctx.arc(cx + dx, table_y - 7, 4.5, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(0.76, 0.86, 0.92); _wb_rrect(ctx, cx + 72, table_y - 24, 16, 24, 4); ctx.fill()
    elif style == "chess_and_tea":
        ctx.set_source_rgb(0.24, 0.16, 0.14); _wb_rrect(ctx, cx - 54, table_y - 7, 108, 7, 2); ctx.fill()
        for i in range(6):
            ctx.set_source_rgb(*((0.92, 0.86, 0.74) if i % 2 == 0 else (0.38, 0.24, 0.18)))
            ctx.rectangle(cx - 48 + i * 16, table_y - 7, 16, 4); ctx.fill()
        for px, pc in [(cx - 32, (0.94, 0.92, 0.86)), (cx - 12, (0.94, 0.92, 0.86)), (cx + 16, (0.16, 0.18, 0.24)), (cx + 34, (0.16, 0.18, 0.24))]:
            ctx.set_source_rgb(*pc); ctx.rectangle(px - 3, table_y - 20, 6, 13); ctx.arc(px, table_y - 22, 4.5, 0, math.tau); ctx.fill()
    elif style == "phone_and_keys":
        # v14.35 Recognizable angled smartphone on stand/desk + warm ceramic tea mug with handle & steam!
        # Contact shadows
        ctx.set_source_rgba(0.02, 0.02, 0.05, 0.45)
        _wb_rrect(ctx, cx - 64, table_y - 2, 48, 4, 2); _wb_rrect(ctx, cx + 22, table_y - 2, 34, 4, 2); ctx.fill()
        # v14.36 Realistic flat-lying smartphone resting face-up on the wooden desk (perspective foreshortened!)
        px_p = cx - 44
        # Soft upward screen radiance on the dark air above the phone
        sg_p = cairo.RadialGradient(px_p, table_y - 8, 4, px_p, table_y - 12, 54)
        sg_p.add_color_stop_rgba(0.0, 0.34, 0.86, 1.0, 0.26); sg_p.add_color_stop_rgba(1.0, 0.34, 0.86, 1.0, 0.0)
        ctx.set_source(sg_p); ctx.arc(px_p, table_y - 12, 54, 0, math.tau); ctx.fill()
        # Sleek aluminum chassis edge resting flush on tabletop
        ctx.set_source_rgb(0.16, 0.20, 0.30)
        _wb_rrect(ctx, px_p - 22, table_y - 5.5, 44, 5.5, 2.5); ctx.fill()
        # Perspective top bezel + glowing face-up screen plane
        ctx.set_source_rgb(0.08, 0.10, 0.18)
        ctx.move_to(px_p - 18, table_y - 10.5); ctx.line_to(px_p + 18, table_y - 10.5)
        ctx.line_to(px_p + 22, table_y - 4.5); ctx.line_to(px_p - 22, table_y - 4.5); ctx.close_path(); ctx.fill()
        ctx.set_source_rgb(0.32, 0.84, 0.96)
        ctx.move_to(px_p - 14.5, table_y - 9.4); ctx.line_to(px_p + 14.5, table_y - 9.4)
        ctx.line_to(px_p + 17.5, table_y - 5.5); ctx.line_to(px_p - 17.5, table_y - 5.5); ctx.close_path(); ctx.fill()
        # Subtle highlight line on bezel edge
        ctx.set_source_rgba(0.84, 0.94, 1.0, 0.45); ctx.rectangle(px_p - 20, table_y - 4.2, 40, 1.2); ctx.fill()
        # Warm ceramic mug with curved handle, specular highlight & gentle rising steam
        mx = cx + 38
        ctx.set_source_rgb(0.84, 0.52, 0.22); ctx.set_line_width(3.4)
        ctx.arc(mx + 12, table_y - 14, 6.5, -math.pi * 0.45, math.pi * 0.45); ctx.stroke()
        mg = cairo.LinearGradient(mx - 12, 0, mx + 12, 0)
        mg.add_color_stop_rgb(0.0, 0.94, 0.66, 0.32); mg.add_color_stop_rgb(1.0, 0.72, 0.42, 0.18)
        ctx.set_source(mg); _wb_rrect(ctx, mx - 12, table_y - 27, 24, 27, 5); ctx.fill()
        ctx.set_source_rgba(1.0, 0.96, 0.88, 0.35); _wb_rrect(ctx, mx - 9, table_y - 24, 4.5, 18, 2); ctx.fill()
        _steam(mx, table_y - 31)
    elif style in ("breakfast_morning", "journaling_tea", "minimal_books"):
        # Stacked colorful books + warm teacup/plate
        for idx, (bw, bh, bc) in enumerate([(62, 11, (0.24, 0.56, 0.72)), (54, 10, (0.92, 0.48, 0.34))]):
            ctx.set_source_rgb(*bc); _wb_rrect(ctx, cx - 58, table_y - (idx + 1) * 11, bw, bh, 3); ctx.fill()
        ctx.set_source_rgb(0.94, 0.92, 0.88); _wb_rrect(ctx, cx + 26, table_y - 4, 40, 4, 2); ctx.fill()
        ctx.set_source_rgb(0.22, 0.76, 0.66); _wb_rrect(ctx, cx + 33, table_y - 22, 26, 18, 6); ctx.fill()
        _steam(cx + 46, table_y - 26)
    else:  # "cafe_couple"
        ctx.set_source_rgb(0.86, 0.26, 0.34); _wb_rrect(ctx, cx - 34, table_y - 12, 68, 12, 3); ctx.fill()
        ctx.set_source_rgb(0.96, 0.94, 0.88); ctx.rectangle(cx - 30, table_y - 8, 60, 4); ctx.fill()
        ctx.set_source_rgb(1.0, 0.82, 0.36); ctx.rectangle(cx + 12, table_y - 12, 8, 16); ctx.fill()
        for mx, mcol in [(cx - 76, (0.20, 0.78, 0.78)), (cx + 76, (0.98, 0.74, 0.24))]:
            ctx.set_source_rgb(0.88, 0.90, 0.94); _wb_rrect(ctx, mx - 20, table_y - 4, 40, 4, 2); ctx.fill()
            ctx.set_source_rgb(*mcol); _wb_rrect(ctx, mx - 13, table_y - 24, 26, 20, 5); ctx.fill()
            ctx.set_source_rgba(1.0, 1.0, 1.0, 0.24); ctx.rectangle(mx - 10, table_y - 21, 5, 14); ctx.fill()
            ctx.set_source_rgb(*mcol); ctx.set_line_width(3.2)
            ctx.arc(mx + (13 if mx > cx else -13), table_y - 14, 6, -math.pi * 0.5 if mx > cx else math.pi * 0.5, math.pi * 0.5 if mx > cx else 1.5 * math.pi); ctx.stroke()
            _steam(mx, table_y - 28)
    ctx.restore()

def draw_terrace_railing(ctx, W: int, gy: float, rail_h: float = 128.0, cam_x: float = 0.0,
                         col=(0.10, 0.14, 0.24)):
    """Architectural terrace/park railing with vertical balusters & top highlight."""
    ctx.save()
    ry = gy - rail_h
    ctx.set_source_rgb(*col)
    ctx.rectangle(0, ry, W, 7); ctx.rectangle(0, gy - 14, W, 6); ctx.fill()
    ctx.set_source_rgba(1.0, 0.90, 0.72, 0.22); ctx.rectangle(0, ry, W, 2.2); ctx.fill()
    spacing = 54.0
    off = cam_x % spacing
    ctx.set_source_rgb(*col)
    for i in range(-1, int(W // spacing) + 3):
        bx = i * spacing - off
        ctx.rectangle(bx - 2.5, ry + 5, 5, rail_h - 14)
    ctx.fill()
    ctx.restore()


# =============================================================================
# v14.23 HUMAN-SCALE ARCHITECTURAL LAW + DEEP SHADING + FLOOR RUGS & PRACTICAL LIGHTS
# ALL windows, whiteboards, shelves, clocks, kitchen pass-throughs, & lanterns are
# strictly anchored to real human eye/waist height relative to `gy` (NEVER floating high!).
# =============================================================================
ROOM_ARCHITECTURES = (
    "office_modern", "ramen_izakaya", "cafe_cozy",
    "bedroom_midnight", "library_study", "subway_car",
    "laundromat_2am", "art_studio_loft", "airport_lounge", "greenhouse_botanical",
)


def _draw_room_ao_and_baseboard(ctx, W: int, gy: float, shadow_rgb=(0.03, 0.04, 0.08)):
    """Ceiling vignette, wall-floor ambient occlusion, and crisp baseboard molding."""
    cg = cairo.LinearGradient(0, 0, 0, 175)
    cg.add_color_stop_rgba(0.0, shadow_rgb[0], shadow_rgb[1], shadow_rgb[2], 0.58)
    cg.add_color_stop_rgba(1.0, shadow_rgb[0], shadow_rgb[1], shadow_rgb[2], 0.0)
    ctx.set_source(cg); ctx.rectangle(0, 0, W, 175); ctx.fill()
    fg = cairo.LinearGradient(0, gy - 95, 0, gy)
    fg.add_color_stop_rgba(0.0, shadow_rgb[0], shadow_rgb[1], shadow_rgb[2], 0.0)
    fg.add_color_stop_rgba(1.0, shadow_rgb[0], shadow_rgb[1], shadow_rgb[2], 0.52)
    ctx.set_source(fg); ctx.rectangle(0, gy - 95, W, 95); ctx.fill()
    ctx.set_source_rgba(0.07, 0.08, 0.14, 0.85); ctx.rectangle(0, gy - 16, W, 16); ctx.fill()
    ctx.set_source_rgba(1.0, 1.0, 1.0, 0.08); ctx.rectangle(0, gy - 16, W, 2.5); ctx.fill()


def draw_floor_rug_and_grounding(ctx, W: int, gy: float, cx: float = 360.0, rw: float = 460.0,
                                 rh: float = 115.0, col=(0.18, 0.24, 0.34), accent=(0.86, 0.68, 0.38)):
    """Adds a perspective-foreshortened woven rug + subtle floor depth so bottom floor never looks empty."""
    ctx.save()
    y0 = gy + 26.0; y1 = y0 + rh
    # Perspective trapezoid rug
    ctx.set_source_rgba(0.02, 0.03, 0.07, 0.36)
    ctx.move_to(cx - rw * 0.44, y0 + 5); ctx.line_to(cx + rw * 0.44, y0 + 5)
    ctx.line_to(cx + rw * 0.56, y1 + 6); ctx.line_to(cx - rw * 0.56, y1 + 6); ctx.close_path(); ctx.fill()
    ctx.set_source_rgba(col[0], col[1], col[2], 0.78)
    ctx.move_to(cx - rw * 0.44, y0); ctx.line_to(cx + rw * 0.44, y0)
    ctx.line_to(cx + rw * 0.55, y1); ctx.line_to(cx - rw * 0.55, y1); ctx.close_path(); ctx.fill()
    # Woven border stripe
    ctx.set_source_rgba(accent[0], accent[1], accent[2], 0.42); ctx.set_line_width(3.0)
    ctx.move_to(cx - rw * 0.40, y0 + 10); ctx.line_to(cx + rw * 0.40, y0 + 10)
    ctx.line_to(cx + rw * 0.50, y1 - 10); ctx.line_to(cx - rw * 0.50, y1 - 10); ctx.close_path(); ctx.stroke()
    ctx.restore()


def draw_floor_light_reflections(ctx, W: int, H: int, gy: float, sources: list[tuple[float, float, tuple]],
                                 alpha: float = 0.16, mullion_bars: bool = False):
    """Vertical light reflections on polished/wet floors + optional window mullion shadow gobos."""
    ctx.save()
    for sx, sw, rgb in sources:
        g = cairo.LinearGradient(0, gy, 0, min(H, gy + 260))
        g.add_color_stop_rgba(0.0, rgb[0], rgb[1], rgb[2], alpha)
        g.add_color_stop_rgba(1.0, rgb[0], rgb[1], rgb[2], 0.0)
        ctx.set_source(g)
        ctx.move_to(sx - sw * 0.45, gy); ctx.line_to(sx + sw * 0.45, gy)
        ctx.line_to(sx + sw * 0.74, min(H, gy + 260)); ctx.line_to(sx - sw * 0.74, min(H, gy + 260))
        ctx.close_path(); ctx.fill()
        if mullion_bars:
            ctx.set_source_rgba(0.03, 0.04, 0.09, 0.28)
            ctx.move_to(sx - 5, gy); ctx.line_to(sx + 5, gy); ctx.line_to(sx + 9, min(H, gy + 260)); ctx.line_to(sx - 9, min(H, gy + 260)); ctx.close_path(); ctx.fill()
            ctx.rectangle(sx - sw * 0.62, gy + 92, sw * 1.24, 10); ctx.fill()
    ctx.restore()


def draw_bankers_lamp(ctx, lx: float, table_y: float):
    """v14.35 4-Layer brass & emerald banker's lamp with warm downward light cone illuminating tabletop!"""
    ctx.save()
    # Warm ambient halo + realistic downward cone hitting the tabletop
    lg = cairo.RadialGradient(lx, table_y - 30, 8, lx, table_y - 24, 155)
    lg.add_color_stop_rgba(0.0, 1.0, 0.86, 0.44, 0.46); lg.add_color_stop_rgba(1.0, 1.0, 0.76, 0.32, 0.0)
    ctx.set_source(lg); ctx.arc(lx, table_y - 24, 155, 0, math.tau); ctx.fill()
    cg = cairo.LinearGradient(0, table_y - 40, 0, table_y + 4)
    cg.add_color_stop_rgba(0.0, 1.0, 0.92, 0.58, 0.42); cg.add_color_stop_rgba(1.0, 1.0, 0.82, 0.38, 0.14)
    ctx.set_source(cg)
    ctx.move_to(lx - 18, table_y - 39); ctx.line_to(lx + 18, table_y - 39)
    ctx.line_to(lx + 58, table_y); ctx.line_to(lx - 58, table_y); ctx.close_path(); ctx.fill()
    # Contact shadow + brass base & stem
    ctx.set_source_rgba(0.03, 0.02, 0.05, 0.48); _wb_rrect(ctx, lx - 18, table_y - 2, 36, 4, 2); ctx.fill()
    bg = cairo.LinearGradient(lx - 14, 0, lx + 14, 0)
    bg.add_color_stop_rgb(0.0, 0.94, 0.78, 0.40); bg.add_color_stop_rgb(1.0, 0.62, 0.46, 0.20)
    ctx.set_source(bg); _wb_rrect(ctx, lx - 16, table_y - 6, 32, 6, 3); ctx.fill()
    ctx.rectangle(lx - 2.6, table_y - 44, 5.2, 39); ctx.fill()
    # Beveled emerald shade + warm underside glow
    sg = cairo.LinearGradient(0, table_y - 56, 0, table_y - 38)
    sg.add_color_stop_rgb(0.0, 0.20, 0.68, 0.46); sg.add_color_stop_rgb(1.0, 0.08, 0.38, 0.26)
    ctx.set_source(sg); _wb_rrect(ctx, lx - 22, table_y - 56, 44, 18, 8); ctx.fill()
    ctx.set_source_rgba(0.68, 0.98, 0.78, 0.44); _wb_rrect(ctx, lx - 16, table_y - 53, 32, 4, 2); ctx.fill()
    ctx.set_source_rgba(1.0, 0.95, 0.72, 0.92); _wb_rrect(ctx, lx - 17, table_y - 40, 34, 3.5, 1.5); ctx.fill()
    ctx.restore()


def begin_overscan_room(ctx, W: int, H: int, gy: float,
                        wall_top=(0.09, 0.10, 0.16), wall_bot=(0.13, 0.14, 0.22),
                        floor_top=(0.16, 0.12, 0.12), floor_bot=(0.08, 0.07, 0.10)):
    """v15.0 Universal Composable Room Overscan Base (-480..W+480): ZERO sky leaks on camera pan/zoom!"""
    wg = cairo.LinearGradient(0, -240, 0, gy)
    wg.add_color_stop_rgb(0.0, *wall_top); wg.add_color_stop_rgb(1.0, *wall_bot)
    ctx.set_source(wg); ctx.rectangle(-480, -260, W + 960, gy + 260); ctx.fill()
    fg = cairo.LinearGradient(0, gy, 0, H + 260)
    fg.add_color_stop_rgb(0.0, *floor_top); fg.add_color_stop_rgb(1.0, *floor_bot)
    ctx.set_source(fg); ctx.rectangle(-480, gy, W + 960, H - gy + 260); ctx.fill()


def draw_layered_clouds(ctx, W: int, H: int, gy: float, t: float = 0.0,
                        tint_rgb=(1.0, 0.88, 0.78), alpha: float = 0.24, cam_x: float = 0.0):
    """v15.0 Soft multi-layered Kurzgesagt atmospheric clouds so outdoor skies NEVER look empty!"""
    ctx.save()
    specs = [
        (110, 175, 92, 26, 5.5, alpha * 0.75),
        (510, 145, 110, 30, 4.2, alpha * 0.68),
        (295, 255, 86, 22, 6.8, alpha * 0.88),
        (615, 285, 78, 20, 5.0, alpha * 0.80),
        (75,  335, 72, 18, 7.5, alpha * 0.70),
    ]
    for cx0, cy0, rx, ry, spd, a in specs:
        cx = ((cx0 + t * spd - cam_x * 0.12) % (W + 280.0)) - 140.0
        # v15.2 push_group eliminates double-alpha overlap between cloud puffs & base!
        ctx.push_group()
        ctx.set_source_rgb(tint_rgb[0], tint_rgb[1], tint_rgb[2])
        _wb_rrect(ctx, cx - rx, cy0 - ry * 0.45, rx * 2.0, ry * 0.92, ry * 0.46); ctx.fill()
        ctx.arc(cx - rx * 0.36, cy0 - ry * 0.32, ry * 0.78, 0, math.tau); ctx.fill()
        ctx.arc(cx + rx * 0.18, cy0 - ry * 0.48, ry * 0.95, 0, math.tau); ctx.fill()
        ctx.arc(cx + rx * 0.54, cy0 - ry * 0.22, ry * 0.62, 0, math.tau); ctx.fill()
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(a)
    ctx.restore()


_BUILTIN_ROOMS = ("office_modern", "ramen_izakaya", "bedroom_midnight", "library_study", "laundromat_2am", "art_studio_loft",
                  "airport_lounge", "greenhouse_botanical", "subway_car", "cafe_cozy")


def draw_room_architecture(ctx, W: int, H: int, gy: float, arch: str = "office_modern", t: float = 0.0,
                           weather: str = "rain"):
    """
    v14.23 Human-Scale Architectural Room Engine:
    Every window sill, whiteboard, clock, kitchen pass-through, & bookshelf is anchored
    proportionally to `gy` (real human eye/reach height — NEVER floating near the ceiling!).
    """
    import location_library as _ll
    _key = arch if arch in _ll.LIBRARY else f"loc.{arch}"
    if _key in _ll.LIBRARY and arch not in _BUILTIN_ROOMS:
        _ll.LIBRARY[_key]["fn"](ctx, W, H, gy, t=t, cam_x=0.0, mood=None, weather=None)
        return
    ctx.save()
    # v15.0 Universal overscan backing for ALL 10 indoor rooms (zero pan edge leaks!)
    begin_overscan_room(ctx, W, H, gy)
    if arch == "office_modern":
        wg = cairo.LinearGradient(0, 0, W, 0)
        wg.add_color_stop_rgb(0.0, 0.07, 0.09, 0.16); wg.add_color_stop_rgb(0.42, 0.12, 0.15, 0.25); wg.add_color_stop_rgb(1.0, 0.15, 0.20, 0.32)
        ctx.set_source(wg); ctx.rectangle(0, 0, W, gy); ctx.fill()
        ctx.set_source_rgba(0.04, 0.05, 0.10, 0.42)
        for px in (90, 182, 274): ctx.rectangle(px, 0, 3, gy)
        ctx.fill()
        # HUMAN-SCALE Whiteboard (writing height: gy-475 .. gy-320, NOT near ceiling!)
        wx0, wy0, ww0, wh0 = 26, gy - 475, 224, 152
        ctx.set_source_rgba(0.02, 0.03, 0.07, 0.48); _wb_rrect(ctx, wx0 - 10, wy0 + 4, ww0 + 16, wh0 + 16, 10); ctx.fill()
        ctx.set_source_rgb(0.24, 0.29, 0.40); _wb_rrect(ctx, wx0 - 6, wy0 - 6, ww0 + 12, wh0 + 12, 8); ctx.fill()
        ctx.set_source_rgba(0.70, 0.84, 1.0, 0.22); ctx.rectangle(wx0 + ww0 + 2, wy0 - 4, 3, wh0 + 8); ctx.fill()
        ctx.set_source_rgb(0.86, 0.90, 0.95); _wb_rrect(ctx, wx0, wy0, ww0, wh0, 4); ctx.fill()
        for sx, sy, sc in [(44, wy0 + 20, (1.0, 0.84, 0.36)), (82, wy0 + 22, (0.38, 0.86, 0.96)), (120, wy0 + 18, (1.0, 0.52, 0.58)), (46, wy0 + 62, (0.46, 0.92, 0.72))]:
            ctx.set_source_rgba(0.05, 0.08, 0.14, 0.20); ctx.rectangle(sx - 2, sy + 3, 28, 28); ctx.fill()
            ctx.set_source_rgb(*sc); ctx.rectangle(sx, sy, 28, 28); ctx.fill()
        ctx.set_source_rgba(0.20, 0.30, 0.48, 0.55); ctx.set_line_width(2.5)
        ctx.move_to(162, wy0 + 122); ctx.line_to(185, wy0 + 98); ctx.line_to(206, wy0 + 106); ctx.line_to(234, wy0 + 66); ctx.stroke()
        # Clock cleanly above whiteboard at human sightline (gy-538)
        cy_clk = gy - 538
        ctx.set_source_rgba(0.02, 0.03, 0.07, 0.42); ctx.arc(135, cy_clk + 3, 25, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(0.26, 0.32, 0.44); ctx.arc(138, cy_clk, 24, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(0.92, 0.94, 0.98); ctx.arc(138, cy_clk, 19, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(0.14, 0.18, 0.28); ctx.set_line_width(2.2)
        ctx.move_to(138, cy_clk); ctx.line_to(129, cy_clk - 6); ctx.move_to(138, cy_clk); ctx.line_to(142, cy_clk - 13); ctx.stroke()
        # Filing cabinet + snake plant on left floor
        ctx.set_source_rgba(0.02, 0.03, 0.07, 0.46); _wb_rrect(ctx, 20, gy - 202, 92, 202, 6); ctx.fill()
        ctx.set_source_rgb(0.15, 0.19, 0.29); _wb_rrect(ctx, 28, gy - 205, 86, 205, 6); ctx.fill()
        ctx.set_source_rgba(0.68, 0.84, 1.0, 0.20); ctx.rectangle(110, gy - 203, 4, 200); ctx.fill()
        for dy in (gy - 190, gy - 125, gy - 60):
            ctx.set_source_rgb(0.20, 0.25, 0.36); _wb_rrect(ctx, 36, dy, 70, 52, 4); ctx.fill()
            ctx.set_source_rgb(0.64, 0.72, 0.84); ctx.rectangle(60, dy + 22, 22, 5); ctx.fill()
        ctx.set_source_rgb(0.66, 0.38, 0.28); _wb_rrect(ctx, 54, gy - 234, 34, 29, 5); ctx.fill()
        for lx, lh, lc in [(62, 42, (0.14, 0.52, 0.42)), (71, 52, (0.20, 0.68, 0.52)), (80, 38, (0.16, 0.58, 0.46))]:
            ctx.set_source_rgb(*lc); ctx.move_to(lx - 5, gy - 234); ctx.line_to(lx, gy - 234 - lh); ctx.line_to(lx + 5, gy - 234); ctx.close_path(); ctx.fill()
        # Right floor-to-ceiling glass curtain wall (sill down to gy-85!)
        win_top = gy - 630; win_h = 545
        draw_living_window(ctx, 304, win_top, 388, win_h, t=t, weather=weather, style="office_panorama")
        ctx.set_source_rgba(0.16, 0.20, 0.30, 0.80)
        for by in range(int(win_top) + 3, int(win_top) + 52, 9):
            ctx.rectangle(304, by, 388, 4.5)
        ctx.fill()
        # Practical Linear Overhead Office Light Bar above desk!
        bar_y = gy - 665
        ctx.set_source_rgb(0.18, 0.22, 0.32); ctx.set_line_width(2.5)
        ctx.move_to(280, 0); ctx.line_to(280, bar_y); ctx.move_to(476, 0); ctx.line_to(476, bar_y); ctx.stroke()
        ctx.set_source_rgb(0.24, 0.28, 0.38); _wb_rrect(ctx, 255, bar_y, 246, 12, 5); ctx.fill()
        ctx.set_source_rgb(0.88, 0.96, 1.0); _wb_rrect(ctx, 266, bar_y + 9, 224, 5, 2); ctx.fill()
        lg = cairo.LinearGradient(0, bar_y + 12, 0, gy)
        lg.add_color_stop_rgba(0.0, 0.78, 0.92, 1.0, 0.20); lg.add_color_stop_rgba(1.0, 0.78, 0.92, 1.0, 0.0)
        ctx.set_source(lg)
        ctx.move_to(266, bar_y + 14); ctx.line_to(490, bar_y + 14); ctx.line_to(610, gy); ctx.line_to(146, gy); ctx.close_path(); ctx.fill()
        _draw_room_ao_and_baseboard(ctx, W, gy)

    elif arch == "ramen_izakaya":
        wg = cairo.LinearGradient(0, 0, W, gy)
        wg.add_color_stop_rgb(0.0, 0.18, 0.11, 0.11); wg.add_color_stop_rgb(0.55, 0.14, 0.09, 0.10); wg.add_color_stop_rgb(1.0, 0.09, 0.07, 0.10)
        ctx.set_source(wg); ctx.rectangle(0, 0, W, gy); ctx.fill()
        ctx.set_source_rgba(0.28, 0.17, 0.14, 0.42)
        for x in range(0, W, 28): ctx.rectangle(x, 0, 14, gy)
        ctx.fill()
        # HUMAN-SCALE Open Kitchen Pass-Through (sill at gy-195, top at gy-500!)
        kx, ky, kw, kh = 44, gy - 500, 396, 305
        ctx.set_source_rgba(0.04, 0.02, 0.03, 0.55); _wb_rrect(ctx, kx - 12, ky - 4, kw + 24, kh + 26, 10); ctx.fill()
        ctx.set_source_rgb(0.38, 0.23, 0.16); _wb_rrect(ctx, kx - 10, ky - 10, kw + 20, kh + 20, 8); ctx.fill()
        ctx.save(); _wb_rrect(ctx, kx, ky, kw, kh, 4); ctx.clip()
        kg = cairo.LinearGradient(0, ky, 0, ky + kh)
        kg.add_color_stop_rgb(0.0, 0.28, 0.14, 0.12); kg.add_color_stop_rgb(0.55, 0.62, 0.34, 0.18); kg.add_color_stop_rgb(1.0, 0.86, 0.54, 0.28)
        ctx.set_source(kg); ctx.rectangle(kx, ky, kw, kh); ctx.fill()
        ctx.set_source_rgba(1.0, 0.90, 0.72, 0.09); ctx.set_line_width(1.2)
        for tx in range(kx, kx + kw, 32): ctx.move_to(tx, ky); ctx.line_to(tx, ky + kh)
        for ty in range(int(ky), int(ky + kh), 26): ctx.move_to(kx, ty); ctx.line_to(kx + kw, ty)
        ctx.stroke()
        # Warm kitchen pendant light + glow inside pass-through
        klg = cairo.RadialGradient(kx + kw * 0.48, ky + 135, 10, kx + kw * 0.48, ky + 135, 200)
        klg.add_color_stop_rgba(0.0, 1.0, 0.86, 0.48, 0.44); klg.add_color_stop_rgba(1.0, 1.0, 0.68, 0.26, 0.0)
        ctx.set_source(klg); ctx.arc(kx + kw * 0.48, ky + 135, 200, 0, math.tau); ctx.fill()
        # Upper bowl shelf + hanging copper ladles/pans + spice bottles on left counter (ZERO empty void!)
        ctx.set_source_rgb(0.24, 0.15, 0.14); ctx.rectangle(kx + 18, ky + 128, 215, 9); ctx.fill()
        for bx in (kx + 50, kx + 106, kx + 162):
            ctx.set_source_rgb(0.32, 0.16, 0.14); ctx.arc(bx, ky + 128, 19, math.pi, math.tau); ctx.fill()
            ctx.set_source_rgba(1.0, 0.82, 0.52, 0.35); ctx.rectangle(bx - 15, ky + 122, 30, 3); ctx.fill()
        # Hanging utensils under upper shelf (fills middle-left!)
        ctx.set_source_rgb(0.26, 0.15, 0.14); ctx.set_line_width(3.0)
        for ux in (kx + 56, kx + 96, kx + 136):
            ctx.move_to(ux, ky + 137); ctx.line_to(ux, ky + 178); ctx.stroke()
            ctx.arc(ux, ky + 184, 9, 0, math.tau); ctx.fill()
        # Countertop + spice bottles on left + simmering stockpot on right!
        ctx.set_source_rgb(0.22, 0.14, 0.14); ctx.rectangle(kx, ky + kh - 46, kw, 46); ctx.fill()
        for bx, bh, bc in [(kx + 34, 34, (0.78, 0.26, 0.24)), (kx + 54, 28, (0.24, 0.54, 0.48)), (kx + 74, 38, (0.88, 0.68, 0.30)), (kx + 116, 26, (0.92, 0.88, 0.82))]:
            ctx.set_source_rgb(*bc); _wb_rrect(ctx, bx, ky + kh - 46 - bh, 14, bh, 3); ctx.fill()
        # Stack of serving bowls in middle-left counter
        for s_i in range(3):
            ctx.set_source_rgb(0.84, 0.32, 0.28); ctx.arc(kx + 185, ky + kh - 50 - s_i * 10, 22, 0, math.pi); ctx.fill()
        ctx.set_source_rgb(0.46, 0.34, 0.28); _wb_rrect(ctx, kx + 258, ky + kh - 104, 84, 58, 6); ctx.fill()
        ctx.set_source_rgba(1.0, 0.84, 0.52, 0.28); ctx.rectangle(kx + 266, ky + kh - 98, 12, 46); ctx.fill()
        ctx.set_source_rgba(1.0, 0.94, 0.82, 0.34); ctx.set_line_width(3.0); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for sx in (kx + 285, kx + 312):
            ctx.move_to(sx, ky + kh - 110)
            ctx.curve_to(sx + math.sin(t * 2 + sx) * 8, ky + kh - 140, sx - 6, ky + kh - 165, sx + 4, ky + kh - 190); ctx.stroke()
        # Hanging indigo NOREN curtain panels with drop shadow
        ctx.set_source_rgba(0.06, 0.03, 0.04, 0.38); ctx.rectangle(kx, ky + 76, kw, 14); ctx.fill()
        for i in range(4):
            nx = kx + 8 + i * 96
            ctx.set_source_rgb(0.13, 0.21, 0.36); _wb_rrect(ctx, nx, ky - 4, 88, 82, 4); ctx.fill()
            ctx.set_source_rgba(0.07, 0.11, 0.22, 0.45); ctx.rectangle(nx, ky + 64, 88, 14); ctx.fill()
            ctx.set_source_rgba(0.96, 0.88, 0.72, 0.78); ctx.set_line_width(2.2); ctx.arc(nx + 44, ky + 36, 13, 0, math.tau); ctx.stroke()
        ctx.restore()
        # Right narrow frosted shoji night window (human-scale sill at gy-195!) + wooden menu plaques cleanly above!
        draw_living_window(ctx, 488, gy - 500, 188, 305, t=t, weather=weather, style="shoji_screen")
        for i in range(3):
            px = 492 + i * 62; py = gy - 574
            ctx.set_source_rgba(0.04, 0.02, 0.03, 0.45); _wb_rrect(ctx, px + 3, py + 4, 48, 56, 4); ctx.fill()
            ctx.set_source_rgb(0.70, 0.50, 0.32); _wb_rrect(ctx, px, py, 48, 56, 4); ctx.fill()
            ctx.set_source_rgba(0.18, 0.11, 0.10, 0.65); ctx.rectangle(px + 20, py + 12, 8, 32); ctx.fill()
        _draw_room_ao_and_baseboard(ctx, W, gy, shadow_rgb=(0.05, 0.03, 0.04))

    elif arch == "bedroom_midnight":
        ctx.set_source_rgb(0.10, 0.09, 0.18); ctx.rectangle(0, 0, W, gy); ctx.fill()
        # Human-scale bedroom window (sill at gy-185!)
        draw_living_window(ctx, 48, gy - 555, 310, 370, t=t, weather=weather, style="cafe_grid")
        ctx.set_source_rgb(0.24, 0.20, 0.36)
        ctx.move_to(38, gy - 565); ctx.line_to(108, gy - 565); ctx.curve_to(88, gy - 380, 74, gy - 260, 44, gy - 170); ctx.line_to(38, gy - 170); ctx.close_path(); ctx.fill()
        ctx.move_to(368, gy - 565); ctx.line_to(298, gy - 565); ctx.curve_to(318, gy - 380, 332, gy - 260, 362, gy - 170); ctx.line_to(368, gy - 170); ctx.close_path(); ctx.fill()
        for px, py, pw, ph, col in [(420, gy - 510, 110, 140, (0.20, 0.36, 0.48)), (555, gy - 490, 108, 120, (0.64, 0.30, 0.36))]:
            ctx.set_source_rgba(0.03, 0.02, 0.06, 0.45); _wb_rrect(ctx, px - 2, py + 2, pw + 12, ph + 12, 5); ctx.fill()
            ctx.set_source_rgb(0.86, 0.84, 0.80); _wb_rrect(ctx, px - 6, py - 6, pw + 12, ph + 12, 5); ctx.fill()
            ctx.set_source_rgb(*col); _wb_rrect(ctx, px, py, pw, ph, 2); ctx.fill()
            ctx.set_source_rgba(1.0, 0.86, 0.56, 0.72); ctx.arc(px + pw * 0.5, py + ph * 0.45, 24, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(0.18, 0.16, 0.24); ctx.rectangle(640, gy - 440, 6, 440); ctx.fill()
        ctx.set_source_rgb(0.98, 0.82, 0.46)
        ctx.move_to(610, gy - 420); ctx.line_to(624, gy - 466); ctx.line_to(662, gy - 466); ctx.line_to(676, gy - 420); ctx.close_path(); ctx.fill()
        lg = cairo.RadialGradient(643, gy - 425, 12, 643, gy - 425, 195)
        lg.add_color_stop_rgba(0.0, 1.0, 0.82, 0.44, 0.36); lg.add_color_stop_rgba(1.0, 1.0, 0.78, 0.38, 0.0)
        ctx.set_source(lg); ctx.arc(643, gy - 425, 195, 0, math.tau); ctx.fill()
        _draw_room_ao_and_baseboard(ctx, W, gy)

    elif arch == "library_study":
        # v14.35 Overscan Wall (-420..W+420) so camera pan/zoom NEVER leaks sky at edges!
        # + Muted atmospheric night-library book palette (characters & dialogue stay hero!)
        ctx.set_source_rgb(0.10, 0.08, 0.13); ctx.rectangle(-420, -240, W + 840, gy + 240); ctx.fill()
        # Overscan warm dark hardwood floor base so pan never exposes sky below gy
        fg_ov = cairo.LinearGradient(0, gy, 0, H + 200)
        fg_ov.add_color_stop_rgb(0.0, 0.16, 0.11, 0.11); fg_ov.add_color_stop_rgb(1.0, 0.08, 0.06, 0.09)
        ctx.set_source(fg_ov); ctx.rectangle(-420, gy, W + 840, H - gy + 220); ctx.fill()
        book_cols = [(0.44, 0.19, 0.22), (0.18, 0.30, 0.40), (0.54, 0.40, 0.22), (0.20, 0.34, 0.28), (0.32, 0.22, 0.38)]
        shelf_top = gy - 690
        for side_idx, side_x in enumerate((14, W - 186)):
            ctx.set_source_rgba(0.03, 0.02, 0.05, 0.55); _wb_rrect(ctx, side_x + (8 if side_idx == 0 else -8), shelf_top + 4, 172, gy - shelf_top, 6); ctx.fill()
            ctx.set_source_rgb(0.24, 0.15, 0.12); _wb_rrect(ctx, side_x, shelf_top, 172, gy - shelf_top, 6); ctx.fill()
            ctx.set_source_rgba(0.76, 0.88, 1.0, 0.18)
            ctx.rectangle(side_x + (168 if side_idx == 0 else 0), shelf_top + 4, 4, gy - shelf_top - 4); ctx.fill()
            for row in range(6):
                ry = shelf_top + 96 + row * 108
                if ry > gy - 16: continue
                ctx.set_source_rgb(0.11, 0.07, 0.07); ctx.rectangle(side_x + 10, ry - 86, 152, 86); ctx.fill()
                ag = cairo.LinearGradient(0, ry - 86, 0, ry - 50)
                ag.add_color_stop_rgba(0.0, 0.02, 0.01, 0.03, 0.68); ag.add_color_stop_rgba(1.0, 0.02, 0.01, 0.03, 0.0)
                ctx.set_source(ag); ctx.rectangle(side_x + 10, ry - 86, 152, 36); ctx.fill()
                bx = side_x + 14
                # Vary book density & insert breathing gaps + leaning books per shelf!
                seed_row = side_idx * 17 + row * 7
                n_books = 6 if (seed_row % 3 == 0) else 8
                for bi in range(n_books):
                    if bi == 4 and (seed_row % 2 == 0):
                        bx += 22  # Intentional shelf gap!
                    bw = 11 + ((seed_row + bi * 3) % 7)
                    bh = 46 + ((seed_row * 5 + bi * 11) % 30)
                    if bx + bw < side_x + 156:
                        bc = book_cols[(seed_row + bi) % len(book_cols)]
                        if bi == n_books - 1 and (seed_row % 3 == 0):
                            # Leaning tilted book!
                            ctx.save(); ctx.translate(bx + 6, ry); ctx.rotate(0.24)
                            ctx.set_source_rgb(*bc); ctx.rectangle(0, -bh, bw, bh); ctx.fill(); ctx.restore()
                        else:
                            ctx.set_source_rgb(*bc); ctx.rectangle(bx, ry - bh, bw, bh); ctx.fill()
                            ctx.set_source_rgba(0.0, 0.0, 0.0, 0.24); ctx.rectangle(bx + bw - 3, ry - bh, 3, bh); ctx.fill()
                            ctx.set_source_rgba(1.0, 0.90, 0.56, 0.45); ctx.rectangle(bx + 1, ry - bh + 9, bw - 3, 2.2); ctx.fill()
                    bx += bw + 3
        draw_living_window(ctx, 212, gy - 660, 296, 465, t=t, weather=weather, style="arched")
        _draw_room_ao_and_baseboard(ctx, W, gy, shadow_rgb=(0.04, 0.02, 0.05))

    elif arch == "laundromat_2am":
        # 2AM Laundromat: Glowing row of circular front-load washers + spinning soapy drums + night rain window!
        wg = cairo.LinearGradient(0, 0, 0, gy)
        wg.add_color_stop_rgb(0.0, 0.08, 0.12, 0.22); wg.add_color_stop_rgb(1.0, 0.13, 0.18, 0.28)
        ctx.set_source(wg); ctx.rectangle(0, 0, W, gy); ctx.fill()
        # Subtle pale mint tile backsplash behind machines
        ctx.set_source_rgba(0.76, 0.92, 0.96, 0.06); ctx.set_line_width(1.2)
        for tx in range(0, W, 36): ctx.move_to(tx, gy - 440); ctx.line_to(tx, gy)
        for ty in range(int(gy - 440), int(gy), 36): ctx.move_to(0, ty); ctx.line_to(W, ty)
        ctx.stroke()
        # Wide night storefront window above/right (human scale)
        draw_living_window(ctx, 290, gy - 615, 396, 265, t=t, weather=weather, style="office_panorama")
        # Neon 'OPEN 24H' glowing sign on left upper wall
        sx, sy = 44, gy - 545
        ctx.set_source_rgba(1.0, 0.36, 0.56, 0.20); _wb_rrect(ctx, sx - 10, sy - 10, 174, 62, 14); ctx.fill()
        ctx.set_source_rgb(0.10, 0.12, 0.20); _wb_rrect(ctx, sx, sy, 154, 42, 8); ctx.fill()
        ctx.set_source_rgb(1.0, 0.42, 0.62); ctx.set_line_width(2.2); _wb_rrect(ctx, sx, sy, 154, 42, 8); ctx.stroke()
        ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(19)
        ctx.move_to(sx + 24, sy + 28); ctx.show_text("OPEN 24H")
        # Row of 4 shaded front-load washing machines along back wall (human waist height: gy-240..gy)
        for i in range(4):
            mx = 36 + i * 168; my = gy - 236; mw = 148; mh = 236
            ctx.set_source_rgba(0.03, 0.05, 0.10, 0.45); _wb_rrect(ctx, mx - 4, my + 4, mw + 8, mh, 10); ctx.fill()
            ctx.set_source_rgb(0.40, 0.47, 0.58); _wb_rrect(ctx, mx, my, mw, mh, 10); ctx.fill()
            ctx.set_source_rgb(0.30, 0.36, 0.46); _wb_rrect(ctx, mx, my, mw, 42, 8); ctx.fill()
            # Control dial + glowing status LED
            ctx.set_source_rgb(0.24, 0.30, 0.40); ctx.arc(mx + mw - 26, my + 21, 9, 0, math.tau); ctx.fill()
            ctx.set_source_rgb(0.22, 0.94, 0.78); ctx.arc(mx + 22, my + 21, 4.5, 0, math.tau); ctx.fill()
            # Circular glass drum with animated swirling soapy water!
            dcx, dcy = mx + mw * 0.5, my + 132
            ctx.set_source_rgb(0.24, 0.28, 0.38); ctx.arc(dcx, dcy, 52, 0, math.tau); ctx.fill()
            ctx.set_source_rgb(0.14, 0.36, 0.52); ctx.arc(dcx, dcy, 41, 0, math.tau); ctx.fill()
            ctx.save(); ctx.arc(dcx, dcy, 41, 0, math.tau); ctx.clip()
            ang = t * (2.6 if i % 2 == 0 else -2.2) + i
            ctx.set_source_rgba(0.68, 0.92, 1.0, 0.55)
            ctx.arc(dcx + math.cos(ang) * 14, dcy + math.sin(ang) * 14, 24, 0, math.tau); ctx.fill()
            ctx.restore()
        # Overhead fluorescent bar casting cool mint-white light cone
        bar_y = gy - 660
        ctx.set_source_rgb(0.84, 0.98, 1.0); _wb_rrect(ctx, 180, bar_y, 360, 8, 4); ctx.fill()
        lg = cairo.LinearGradient(0, bar_y + 8, 0, gy)
        lg.add_color_stop_rgba(0.0, 0.72, 0.96, 1.0, 0.16); lg.add_color_stop_rgba(1.0, 0.72, 0.96, 1.0, 0.0)
        ctx.set_source(lg); ctx.move_to(180, bar_y + 8); ctx.line_to(540, bar_y + 8); ctx.line_to(680, gy); ctx.line_to(40, gy); ctx.close_path(); ctx.fill()
        _draw_room_ao_and_baseboard(ctx, W, gy)

    elif arch == "art_studio_loft":
        # Warm Sunlit/Twilight Artist Loft: Slanted skylight beams + tall wooden easel + paint shelf!
        wg = cairo.LinearGradient(0, 0, W, gy)
        wg.add_color_stop_rgb(0.0, 0.16, 0.13, 0.20); wg.add_color_stop_rgb(1.0, 0.22, 0.17, 0.24)
        ctx.set_source(wg); ctx.rectangle(0, 0, W, gy); ctx.fill()
        # Wide loft window with diagonal beam ceiling on upper right
        draw_living_window(ctx, 255, gy - 610, 425, 395, t=t, weather=weather, style="cafe_grid")
        # Wooden loft roof rafter beams
        ctx.set_source_rgb(0.26, 0.17, 0.14)
        ctx.move_to(0, 195); ctx.line_to(W, 130); ctx.line_to(W, 152); ctx.line_to(0, 217); ctx.close_path(); ctx.fill()
        # Left standing wooden painting easel with sunset canvas!
        ex, ey = 128, gy
        ctx.set_source_rgb(0.44, 0.28, 0.19); ctx.set_line_width(7); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(ex - 48, ey); ctx.line_to(ex, ey - 370); ctx.move_to(ex + 48, ey); ctx.line_to(ex, ey - 370); ctx.stroke()
        ctx.set_source_rgba(0.03, 0.02, 0.05, 0.45); _wb_rrect(ctx, ex - 68, ey - 332, 136, 174, 5); ctx.fill()
        ctx.set_source_rgb(0.95, 0.92, 0.86); _wb_rrect(ctx, ex - 64, ey - 336, 128, 168, 4); ctx.fill()
        # Abstract Kurzgesagt sunrise painting on canvas!
        cg = cairo.LinearGradient(0, ey - 328, 0, ey - 176)
        cg.add_color_stop_rgb(0.0, 0.18, 0.24, 0.44); cg.add_color_stop_rgb(1.0, 0.96, 0.56, 0.36)
        ctx.set_source(cg); ctx.rectangle(ex - 56, ey - 328, 112, 152); ctx.fill()
        ctx.set_source_rgb(1.0, 0.88, 0.54); ctx.arc(ex, ey - 252, 26, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(0.38, 0.24, 0.16); _wb_rrect(ctx, ex - 72, ey - 170, 144, 10, 3); ctx.fill()
        # Floating wooden paint-jar & rolled-sketch shelf above easel (eliminates blank upper-left wall!)
        shx, shy = 34, gy - 495
        ctx.set_source_rgba(0.03, 0.02, 0.05, 0.45); _wb_rrect(ctx, shx + 3, shy + 4, 174, 10, 3); ctx.fill()
        ctx.set_source_rgb(0.42, 0.27, 0.19); _wb_rrect(ctx, shx, shy, 174, 10, 3); ctx.fill()
        for jx, jh, jc in [(shx + 14, 28, (0.94, 0.36, 0.42)), (shx + 34, 24, (1.0, 0.80, 0.30)), (shx + 54, 30, (0.24, 0.76, 0.90)), (shx + 76, 26, (0.30, 0.78, 0.56))]:
            ctx.set_source_rgb(*jc); _wb_rrect(ctx, jx, shy - jh, 14, jh, 3); ctx.fill()
        ctx.set_source_rgb(0.92, 0.88, 0.80); _wb_rrect(ctx, shx + 108, shy - 14, 54, 14, 5); ctx.fill()
        # Warm studio pendant lamp hanging above drafting table!
        plx, ply = 410, gy - 635
        ctx.set_source_rgb(0.14, 0.12, 0.18); ctx.set_line_width(3.0); ctx.move_to(plx, 0); ctx.line_to(plx, ply); ctx.stroke()
        ctx.set_source_rgb(0.24, 0.20, 0.28)
        ctx.move_to(plx - 38, ply + 22); ctx.line_to(plx - 14, ply - 6); ctx.line_to(plx + 14, ply - 6); ctx.line_to(plx + 38, ply + 22); ctx.close_path(); ctx.fill()
        ctx.set_source_rgb(1.0, 0.90, 0.58); ctx.arc(plx, ply + 22, 9, 0, math.tau); ctx.fill()
        lg = cairo.LinearGradient(0, ply + 22, 0, gy)
        lg.add_color_stop_rgba(0.0, 1.0, 0.84, 0.48, 0.22); lg.add_color_stop_rgba(1.0, 1.0, 0.80, 0.42, 0.0)
        ctx.set_source(lg); ctx.move_to(plx - 32, ply + 22); ctx.line_to(plx + 32, ply + 22); ctx.line_to(plx + 210, gy); ctx.line_to(plx - 210, gy); ctx.close_path(); ctx.fill()
        _draw_room_ao_and_baseboard(ctx, W, gy)

    elif arch == "airport_lounge":
        # Modern International Airport Terminal: Left structural departure column + panoramic tarmac glass
        # with parked airplane tail & runway lights + luminous overhead terminal ceiling light baffles!
        wg = cairo.LinearGradient(0, 0, 0, gy)
        wg.add_color_stop_rgb(0.0, 0.10, 0.14, 0.24); wg.add_color_stop_rgb(1.0, 0.16, 0.22, 0.34)
        ctx.set_source(wg); ctx.rectangle(0, 0, W, gy); ctx.fill()
        # Panoramic terminal glass on RIGHT-CENTER (x=250..688, gy-545..gy-135) with tarmac + airplane tail!
        wx, wy, ww, wh = 250, gy - 545, 438, 410
        ctx.set_source_rgb(0.10, 0.12, 0.20); _wb_rrect(ctx, wx - 10, wy - 10, ww + 20, wh + 20, 10); ctx.fill()
        ctx.save(); _wb_rrect(ctx, wx, wy, ww, wh, 6); ctx.clip()
        sg = cairo.LinearGradient(0, wy, 0, wy + wh)
        sg.add_color_stop_rgb(0.0, 0.08, 0.11, 0.24); sg.add_color_stop_rgb(0.65, 0.18, 0.24, 0.40); sg.add_color_stop_rgb(1.0, 0.10, 0.12, 0.20)
        ctx.set_source(sg); ctx.rectangle(wx, wy, ww, wh); ctx.fill()
        # Distant glowing runway edge lights
        for rx in range(wx + 24, wx + ww, 42):
            ctx.set_source_rgba(0.32, 0.88, 1.0, 0.55); ctx.arc(rx, wy + wh - 66, 3.5, 0, math.tau); ctx.fill()
            ctx.set_source_rgba(1.0, 0.86, 0.44, 0.45); ctx.arc(rx + 18, wy + wh - 92, 2.5, 0, math.tau); ctx.fill()
        # Parked commercial airliner tail & fuselage silhouette outside terminal glass!
        px0, py0 = wx + 265, wy + wh - 155
        ctx.set_source_rgb(0.76, 0.82, 0.90)
        ctx.move_to(px0 - 110, py0); ctx.line_to(px0 + 90, py0 - 12); ctx.line_to(px0 + 135, py0 - 108)
        ctx.line_to(px0 + 96, py0 - 108); ctx.line_to(px0 + 38, py0 - 30); ctx.line_to(px0 - 110, py0 - 26); ctx.close_path(); ctx.fill()
        ctx.set_source_rgb(0.18, 0.58, 0.84)
        ctx.move_to(px0 + 82, py0 - 20); ctx.line_to(px0 + 132, py0 - 104); ctx.line_to(px0 + 104, py0 - 104); ctx.line_to(px0 + 58, py0 - 28); ctx.close_path(); ctx.fill()
        # Subtle rain streaks + vertical steel mullions
        ctx.set_source_rgba(0.76, 0.88, 1.0, 0.24); ctx.set_line_width(1.8)
        for i in range(22):
            rx = wx + ((i * 43 + t * 38) % ww); ry = wy + ((i * 61 + t * 185) % wh)
            ctx.move_to(rx, ry); ctx.line_to(rx - 5, ry + 20)
        ctx.stroke()
        ctx.set_source_rgb(0.12, 0.15, 0.24)
        ctx.rectangle(wx + ww * 0.5 - 4, wy, 8, wh); ctx.rectangle(wx, wy + wh * 0.58, ww, 8); ctx.fill()
        ctx.restore()
        # Left solid structural terminal column holding DEPARTURES board cleanly (NEVER floating on glass!)
        ctx.set_source_rgb(0.13, 0.17, 0.27); ctx.rectangle(0, 0, 232, gy); ctx.fill()
        ctx.set_source_rgba(0.68, 0.84, 1.0, 0.16); ctx.rectangle(228, 0, 4, gy); ctx.fill()
        bx, by = 18, gy - 525
        ctx.set_source_rgba(0.03, 0.04, 0.08, 0.55); _wb_rrect(ctx, bx + 3, by + 4, 198, 118, 10); ctx.fill()
        ctx.set_source_rgb(0.07, 0.10, 0.18); _wb_rrect(ctx, bx, by, 196, 114, 8); ctx.fill()
        ctx.set_source_rgb(1.0, 0.84, 0.36); ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(13)
        ctx.move_to(bx + 14, by + 24); ctx.show_text("DEPARTURES")
        for r_i, (code, col) in enumerate([("TYO  09:40", (0.24, 0.92, 0.72)), ("LDN  10:15", (1.0, 0.84, 0.36)), ("NYC  11:05", (0.48, 0.88, 1.0))]):
            ctx.set_source_rgb(*col); ctx.set_font_size(12); ctx.move_to(bx + 14, by + 48 + r_i * 23); ctx.show_text(code)
            ctx.rectangle(bx + 140, by + 39 + r_i * 23, 42, 8); ctx.fill()
        # Luminous overhead terminal ceiling light baffles casting clean downlight cones!
        for lx in (210, 480):
            ly = gy - 655
            ctx.set_source_rgb(0.88, 0.95, 1.0); _wb_rrect(ctx, lx - 62, ly, 124, 9, 4); ctx.fill()
            lg = cairo.LinearGradient(0, ly + 8, 0, gy)
            lg.add_color_stop_rgba(0.0, 0.80, 0.92, 1.0, 0.24); lg.add_color_stop_rgba(1.0, 0.80, 0.92, 1.0, 0.0)
            ctx.set_source(lg); ctx.move_to(lx - 58, ly + 9); ctx.line_to(lx + 58, ly + 9); ctx.line_to(lx + 195, gy); ctx.line_to(lx - 195, gy); ctx.close_path(); ctx.fill()
        _draw_room_ao_and_baseboard(ctx, W, gy)

    elif arch == "greenhouse_botanical":
        # Botanical Glass Conservatory: Tall arched conservatory panes + hanging ferns + warm Edison bulbs!
        ctx.set_source_rgb(0.08, 0.14, 0.16); ctx.rectangle(0, 0, W, gy); ctx.fill()
        for gx in (36, 260, 484):
            draw_living_window(ctx, gx, gy - 610, 200, 430, t=t, weather=weather, style="arched")
        # Layered lush indoor botanical planters along base of glass!
        for px, pr, col in [(90, 56, (0.12, 0.44, 0.34)), (160, 44, (0.18, 0.56, 0.42)), (565, 52, (0.14, 0.48, 0.36)), (635, 48, (0.20, 0.62, 0.44))]:
            ctx.set_source_rgb(*col); ctx.arc(px, gy - 85, pr, 0, math.tau); ctx.fill()
        _draw_room_ao_and_baseboard(ctx, W, gy, shadow_rgb=(0.03, 0.07, 0.08))

    elif arch == "subway_car":
        ctx.set_source_rgb(0.08, 0.10, 0.18); ctx.rectangle(0, 0, W, gy); ctx.fill()
        draw_living_window(ctx, 72, gy - 585, 576, 330, t=t, weather=weather, style="subway_car")
        draw_interior_set_dressing(ctx, W, gy, style="subway", t=t)
        _draw_room_ao_and_baseboard(ctx, W, gy)
    else:  # "cafe_cozy" (human-scale twin arched windows down to gy-195!)
        ctx.set_source_rgb(0.13, 0.11, 0.19); ctx.rectangle(0, 0, W, gy); ctx.fill()
        draw_interior_set_dressing(ctx, W, gy, style="cafe", t=t)
        draw_living_window(ctx, 118, gy - 560, 224, 365, t=t, weather=weather, style="arched")
        draw_living_window(ctx, 378, gy - 560, 224, 365, t=t, weather=weather, style="arched")
        _draw_room_ao_and_baseboard(ctx, W, gy)
    ctx.restore()


OUTDOOR_COMPOSITIONS = (
    "city_street_crosswalk", "lakeside_boardwalk", "rooftop_skyline_deck", "park_winding_path",
    "train_station_platform", "coastal_cliff_lighthouse", "alleyway_lantern_night",
)


def draw_outdoor_composition(ctx, W: int, H: int, gy: float, comp: str = "city_street_crosswalk",
                             cam_x: float = 0.0, t: float = 0.0, mood_dict: dict | None = None):
    """v14.23 Distinct Non-Template Outdoor Worlds with organic water ripples & layered mist."""
    rim = (mood_dict or {}).get("rim", (1.0, 0.86, 0.56))
    import location_library as _ll
    _key = comp if comp in _ll.LIBRARY else f"loc.{comp}"
    if _key in _ll.LIBRARY and comp not in OUTDOOR_COMPOSITIONS:
        _ll.LIBRARY[_key]["fn"](ctx, W, H, gy, t=t, cam_x=cam_x, mood=mood_dict, weather=None)
        return
    ctx.save()
    draw_layered_clouds(ctx, W, H, gy, t=t, tint_rgb=rim, alpha=0.20, cam_x=cam_x)
    if comp == "city_street_crosswalk":
        draw_city_skyline_layer(ctx, 0, 260, W, gy - 260, seed=11, lit_rgb=rim)
        ctx.set_source_rgb(0.14, 0.16, 0.26); ctx.rectangle(16, gy - 265, 250, 265); ctx.fill()
        ctx.set_source_rgba(1.0, 0.80, 0.44, 0.72); _wb_rrect(ctx, 36, gy - 190, 210, 128, 6); ctx.fill()
        for i in range(7):
            ctx.set_source_rgb(*((0.86, 0.30, 0.34) if i % 2 == 0 else (0.96, 0.92, 0.86)))
            ctx.rectangle(14 + i * 36, gy - 220, 36, 30); ctx.fill()
        ctx.set_source_rgb(0.10, 0.13, 0.22); ctx.rectangle(W - 88, gy - 330, 10, 330); ctx.fill()
        _wb_rrect(ctx, W - 104, gy - 325, 42, 88, 8); ctx.fill()
        for idx, c in enumerate([(0.96, 0.32, 0.36), (1.0, 0.78, 0.28), (0.24, 0.90, 0.64)]):
            ctx.set_source_rgba(*c, 0.95 if idx == 2 else 0.24)
            ctx.arc(W - 83, gy - 303 + idx * 24, 8, 0, math.tau); ctx.fill()
    elif comp == "lakeside_boardwalk":
        water_top = gy - 232
        sh_m = (mood_dict or {}).get("shadow", (0.14, 0.14, 0.26))
        mid_m = (mood_dict or {}).get("sky_mid", (0.40, 0.36, 0.48))
        # v15.1 Mood-harmonized atmospheric mountain ridges (soft organic curves, aerial perspective!)
        far_c = (sh_m[0] * 0.55 + mid_m[0] * 0.45, sh_m[1] * 0.55 + mid_m[1] * 0.45, sh_m[2] * 0.55 + mid_m[2] * 0.45)
        near_c = (sh_m[0] * 0.85 + mid_m[0] * 0.15, sh_m[1] * 0.85 + mid_m[1] * 0.15, sh_m[2] * 0.85 + mid_m[2] * 0.15)
        ctx.set_source_rgba(far_c[0], far_c[1], far_c[2], 0.82)
        ctx.move_to(0, water_top)
        ctx.curve_to(65, water_top - 112, 165, water_top - 118, 275, water_top - 62)
        ctx.curve_to(385, water_top - 126, 520, water_top - 134, W, water_top - 72)
        ctx.line_to(W, water_top); ctx.close_path(); ctx.fill()
        ctx.set_source_rgb(*near_c)
        ctx.move_to(0, water_top)
        ctx.curve_to(90, water_top - 72, 225, water_top - 68, 355, water_top - 30)
        ctx.curve_to(480, water_top - 84, 610, water_top - 78, W, water_top - 40)
        ctx.line_to(W, water_top); ctx.close_path(); ctx.fill()
        mg = cairo.LinearGradient(0, water_top - 38, 0, water_top + 18)
        mg.add_color_stop_rgba(0.0, rim[0], rim[1], rim[2], 0.0)
        mg.add_color_stop_rgba(0.6, rim[0], rim[1], rim[2], 0.16)
        mg.add_color_stop_rgba(1.0, rim[0], rim[1], rim[2], 0.0)
        ctx.set_source(mg); ctx.rectangle(0, water_top - 38, W, 56); ctx.fill()
        wg = cairo.LinearGradient(0, water_top, 0, gy)
        wg.add_color_stop_rgb(0.0, 0.07, 0.15, 0.28); wg.add_color_stop_rgb(1.0, 0.13, 0.26, 0.42)
        ctx.set_source(wg); ctx.rectangle(0, water_top, W, gy - water_top); ctx.fill()
        # ORGANIC staggered shimmering water ripples (NO symmetrical ladder bars!)
        for i in range(18):
            frac = (i + 0.5) / 18.0
            ry = water_top + 10 + (frac ** 1.35) * (gy - water_top - 24)
            cx_r = W * 0.5 + math.sin(i * 2.9 + t * 1.1) * (18 + frac * 42)
            rw = 14 + (1.0 - abs(math.sin(i * 1.7))) * (22 + frac * 52)
            a_r = (0.34 - frac * 0.18) * (0.65 + 0.35 * math.sin(t * 2.6 + i * 1.9))
            ctx.set_source_rgba(rim[0], rim[1], rim[2], max(0.05, a_r))
            _wb_rrect(ctx, cx_r - rw * 0.5, ry, rw, 2.5 + frac * 2.2, 2.0); ctx.fill()
        ctx.set_source_rgba(0.03, 0.05, 0.10, 0.55); ctx.rectangle(0, gy - 14, W, 14); ctx.fill()
        posts = (68, 258, 462, 652)
        ctx.set_source_rgba(0.56, 0.46, 0.36, 0.72); ctx.set_line_width(3.5)
        for i in range(len(posts) - 1):
            p0, p1 = posts[i], posts[i + 1]
            ctx.move_to(p0, gy - 62); ctx.curve_to(p0 + 55, gy - 34, p1 - 55, gy - 34, p1, gy - 62); ctx.stroke()
        for px in posts:
            ctx.set_source_rgb(0.24, 0.16, 0.14); _wb_rrect(ctx, px - 11, gy - 82, 22, 82, 5); ctx.fill()
            ctx.set_source_rgba(rim[0], rim[1], rim[2], 0.32); ctx.rectangle(px - 8, gy - 80, 16, 4); ctx.fill()
        # v15.0 Asymmetrical Lakeside Pier Lantern (left) + Cozy Wooden Bench (right) so boardwalk feels lived-in!
        lx_p = 68.0
        ctx.set_source_rgb(0.14, 0.15, 0.22); ctx.rectangle(lx_p - 4, gy - 206, 8, 128); ctx.fill()
        lg_p = cairo.RadialGradient(lx_p, gy - 210, 4, lx_p, gy - 210, 62)
        lg_p.add_color_stop_rgba(0.0, 1.0, 0.90, 0.58, 0.55); lg_p.add_color_stop_rgba(1.0, 1.0, 0.82, 0.42, 0.0)
        ctx.set_source(lg_p); ctx.arc(lx_p, gy - 210, 62, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(1.0, 0.94, 0.72); _wb_rrect(ctx, lx_p - 9, gy - 222, 18, 22, 5); ctx.fill()
        ctx.set_source_rgb(0.14, 0.15, 0.22); _wb_rrect(ctx, lx_p - 13, gy - 226, 26, 5, 2); ctx.fill()
        # Cozy boardwalk bench on right
        bx_b = 588.0
        ctx.set_source_rgb(0.20, 0.13, 0.12)
        ctx.rectangle(bx_b - 38, gy - 32, 7, 32); ctx.rectangle(bx_b + 31, gy - 32, 7, 32); ctx.fill()
        ctx.set_source_rgb(0.38, 0.24, 0.18)
        _wb_rrect(ctx, bx_b - 48, gy - 38, 96, 10, 3); _wb_rrect(ctx, bx_b - 46, gy - 62, 92, 14, 4); ctx.fill()
        ctx.set_source_rgba(rim[0], rim[1], rim[2], 0.30); ctx.rectangle(bx_b - 44, gy - 61, 88, 3); ctx.fill()
    elif comp == "train_station_platform":
        # Evening Train Platform: Overhead station canopy + illuminated station clock + approaching train glow!
        draw_city_skyline_layer(ctx, 0, 310, W, gy - 310, seed=23, lit_rgb=rim)
        # Overhead metal platform canopy
        ctx.set_source_rgb(0.10, 0.13, 0.22)
        ctx.move_to(0, gy - 540); ctx.line_to(W, gy - 585); ctx.line_to(W, gy - 550); ctx.line_to(0, gy - 505); ctx.close_path(); ctx.fill()
        for px in (95, 625):
            ctx.rectangle(px - 7, gy - 540, 14, 540); ctx.fill()
        # Hanging station sign + clock
        ctx.set_source_rgb(0.14, 0.19, 0.30); _wb_rrect(ctx, 240, gy - 520, 240, 44, 6); ctx.fill()
        ctx.set_source_rgb(0.24, 0.88, 0.78); ctx.rectangle(252, gy - 508, 216, 6); ctx.fill()
        ctx.set_source_rgb(0.95, 0.96, 1.0); ctx.rectangle(275, gy - 494, 170, 8); ctx.fill()
        # Yellow tactile safety line near platform edge!
        ctx.set_source_rgba(0.98, 0.80, 0.24, 0.85); ctx.rectangle(0, gy - 14, W, 10); ctx.fill()
    elif comp == "coastal_cliff_lighthouse":
        # Coastal Twilight Cliff + Striped Lighthouse casting rotating beam across the sea!
        water_top = gy - 210
        wg = cairo.LinearGradient(0, water_top, 0, gy)
        wg.add_color_stop_rgb(0.0, 0.08, 0.16, 0.30); wg.add_color_stop_rgb(1.0, 0.14, 0.26, 0.42)
        ctx.set_source(wg); ctx.rectangle(0, water_top, W, gy - water_top); ctx.fill()
        # Distant rim-lit cliff headland + Keeper's Cottage + 4-Layer Shaded Striped Lighthouse!
        ctx.set_source_rgb(0.08, 0.12, 0.23)
        ctx.move_to(395, water_top); ctx.curve_to(450, water_top - 70, 560, water_top - 92, W, water_top - 74); ctx.line_to(W, water_top); ctx.close_path(); ctx.fill()
        ctx.set_source_rgba(rim[0], rim[1], rim[2], 0.18); ctx.set_line_width(3.0)
        ctx.move_to(398, water_top - 2); ctx.curve_to(450, water_top - 70, 560, water_top - 92, W, water_top - 74); ctx.stroke()
        # Cozy keeper's cottage beside lighthouse with glowing warm window!
        cx_k, cy_k = 516, water_top - 64
        ctx.set_source_rgb(0.14, 0.16, 0.28); ctx.rectangle(cx_k, cy_k - 22, 42, 22); ctx.fill()
        ctx.set_source_rgb(0.46, 0.20, 0.24)
        ctx.move_to(cx_k - 5, cy_k - 22); ctx.line_to(cx_k + 21, cy_k - 38); ctx.line_to(cx_k + 47, cy_k - 22); ctx.close_path(); ctx.fill()
        ctx.set_source_rgb(1.0, 0.86, 0.48); ctx.rectangle(cx_k + 15, cy_k - 15, 11, 10); ctx.fill()
        # 4-Layer Cylindrical Shaded Lighthouse Tower!
        lx, ly = 592, water_top - 80
        ctx.save()
        ctx.move_to(lx - 18, ly); ctx.line_to(lx - 11, ly - 98); ctx.line_to(lx + 11, ly - 98); ctx.line_to(lx + 18, ly); ctx.close_path(); ctx.clip()
        # Base cream-white tower + red nautical bands
        ctx.set_source_rgb(0.92, 0.90, 0.86); ctx.rectangle(lx - 22, ly - 102, 44, 104); ctx.fill()
        ctx.set_source_rgb(0.84, 0.26, 0.30)
        ctx.rectangle(lx - 22, ly - 38, 44, 18); ctx.rectangle(lx - 22, ly - 78, 44, 16); ctx.fill()
        # Cylindrical right-side core shadow + left moonlit rim!
        shg = cairo.LinearGradient(lx - 18, ly, lx + 18, ly)
        shg.add_color_stop_rgba(0.0, 1.0, 0.96, 0.82, 0.28)
        shg.add_color_stop_rgba(0.45, 0.0, 0.0, 0.0, 0.0)
        shg.add_color_stop_rgba(1.0, 0.05, 0.07, 0.16, 0.56)
        ctx.set_source(shg); ctx.rectangle(lx - 22, ly - 102, 44, 104); ctx.fill()
        ctx.restore()
        # Iron gallery balcony + lantern glass room + domed red cupola!
        ctx.set_source_rgb(0.14, 0.16, 0.26); _wb_rrect(ctx, lx - 17, ly - 102, 34, 6, 2); ctx.fill()
        ctx.set_source_rgb(1.0, 0.94, 0.64); ctx.rectangle(lx - 9, ly - 118, 18, 16); ctx.fill()
        ctx.set_source_rgb(0.76, 0.22, 0.28); ctx.arc(lx, ly - 118, 12, math.pi, math.tau); ctx.close_path(); ctx.fill()
        # Rotating lighthouse beam + warm lantern radial halo!
        bg = cairo.LinearGradient(lx, ly - 110, 40, ly - 155)
        bg.add_color_stop_rgba(0.0, 1.0, 0.92, 0.58, 0.46); bg.add_color_stop_rgba(1.0, 1.0, 0.90, 0.50, 0.0)
        ctx.set_source(bg); ctx.move_to(lx - 6, ly - 110); ctx.line_to(35, ly - 208); ctx.line_to(35, ly - 72); ctx.close_path(); ctx.fill()
        hg = cairo.RadialGradient(lx, ly - 110, 4, lx, ly - 110, 42)
        hg.add_color_stop_rgba(0.0, 1.0, 0.96, 0.72, 0.65); hg.add_color_stop_rgba(1.0, 1.0, 0.88, 0.48, 0.0)
        ctx.set_source(hg); ctx.arc(lx, ly - 110, 42, 0, math.tau); ctx.fill()
        # Organic shimmering sea ripples + cliff-edge wooden fence & boulders (ZERO bare flat ground!)
        for i in range(14):
            frac = (i + 0.5) / 14.0
            ry = water_top + 14 + frac * (gy - water_top - 36)
            cx_r = 220 + math.sin(i * 2.7 + t) * 55 + frac * 90
            rw = 18 + (1.0 - abs(math.cos(i * 1.9))) * 44
            ctx.set_source_rgba(1.0, 0.92, 0.72, 0.26 - frac * 0.14)
            _wb_rrect(ctx, cx_r - rw * 0.5, ry, rw, 2.8, 1.4); ctx.fill()
        # Coastal wooden cliff-edge rail + silhouetted boulders & grass tufts
        ctx.set_source_rgb(0.14, 0.11, 0.20)
        ctx.rectangle(0, gy - 54, W, 5); ctx.rectangle(0, gy - 26, W, 4); ctx.fill()
        for px in (65, 220, 385, 550, 680):
            ctx.rectangle(px - 4, gy - 66, 8, 66); ctx.fill()
        # 4-Layer Shaded cliff boulders + grass tufts
        for bx, br in [(82, 34), (635, 42)]:
            ctx.set_source_rgb(0.10, 0.08, 0.18); ctx.arc(bx, gy + 4, br, math.pi, math.tau); ctx.fill()
            ctx.set_source_rgba(rim[0], rim[1], rim[2], 0.20); ctx.arc(bx - br * 0.25, gy - br * 0.45, br * 0.45, math.pi * 1.1, math.pi * 1.85); ctx.fill()
        # v14.29 Universal Organic Ground Edge (soft undulating grass/stone contour breaking straight horizon line!)
        draw_organic_ground_edge(ctx, W, gy, col=(0.14, 0.11, 0.22), rim_col=rim)
        ctx.set_source_rgb(0.15, 0.13, 0.24); ctx.set_line_width(2.4); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for gx in (135, 148, 315, 326, 560, 574):
            ctx.move_to(gx, gy + 4); ctx.curve_to(gx - 3, gy - 10, gx + 4, gy - 18, gx + 8, gy - 24); ctx.stroke()
    elif comp == "alleyway_lantern_night":
        # v15.0 Living Lantern Alleyway: flanking wooden facades, glowing hanging lanterns, cables & neon sign!
        draw_city_skyline_layer(ctx, 185, gy - 430, W - 370, 430, seed=31, lit_rgb=rim)
        for sx, sw in [(0, 195), (W - 195, 195)]:
            ctx.set_source_rgb(0.11, 0.09, 0.16); ctx.rectangle(sx, gy - 580, sw, 580); ctx.fill()
            # Framed shoji/cafe windows with wooden mullions
            ctx.set_source_rgba(1.0, 0.78, 0.42, 0.76); _wb_rrect(ctx, sx + 22, gy - 230, sw - 44, 130, 6); ctx.fill()
            ctx.set_source_rgba(0.14, 0.09, 0.12, 0.85)
            ctx.rectangle(sx + 22 + (sw - 44) * 0.5 - 3, gy - 230, 6, 130); ctx.rectangle(sx + 22, gy - 168, sw - 44, 6); ctx.fill()
            ctx.set_source_rgba(1.0, 0.82, 0.48, 0.48); _wb_rrect(ctx, sx + 28, gy - 415, sw - 56, 94, 6); ctx.fill()
        # Overhead string cables + glowing red/gold izakaya lanterns!
        for ly_c in (gy - 460, gy - 335):
            ctx.set_source_rgba(0.06, 0.05, 0.10, 0.85); ctx.set_line_width(2.4)
            ctx.move_to(170, ly_c); ctx.curve_to(W * 0.35, ly_c + 34, W * 0.65, ly_c + 34, W - 170, ly_c); ctx.stroke()
            for li, lx_l in enumerate((235, 315, 405, 485)):
                sway_l = math.sin(t * 2.2 + li + ly_c) * 2.5
                ly_l = ly_c + 24 + (6 if li in (1, 2) else 0)
                lcol = (0.98, 0.36, 0.30) if (li % 2 == 0) else (1.0, 0.76, 0.34)
                lg = cairo.RadialGradient(lx_l + sway_l, ly_l + 14, 4, lx_l + sway_l, ly_l + 14, 52)
                lg.add_color_stop_rgba(0.0, lcol[0], lcol[1], lcol[2], 0.52); lg.add_color_stop_rgba(1.0, lcol[0], lcol[1], lcol[2], 0.0)
                ctx.set_source(lg); ctx.arc(lx_l + sway_l, ly_l + 14, 52, 0, math.tau); ctx.fill()
                ctx.set_source_rgb(*lcol); _wb_rrect(ctx, lx_l + sway_l - 12, ly_l, 24, 30, 10); ctx.fill()
                ctx.set_source_rgb(0.12, 0.08, 0.12); ctx.rectangle(lx_l + sway_l - 7, ly_l - 2, 14, 4); ctx.rectangle(lx_l + sway_l - 7, ly_l + 28, 14, 4); ctx.fill()
        # Vertical glowing cyan/coral neon sign on right wall
        ctx.set_source_rgba(0.24, 0.90, 0.84, 0.26); _wb_rrect(ctx, W - 216, gy - 355, 36, 118, 8); ctx.fill()
        ctx.set_source_rgb(0.10, 0.14, 0.24); _wb_rrect(ctx, W - 210, gy - 350, 24, 108, 6); ctx.fill()
        ctx.set_source_rgb(0.26, 0.92, 0.86); ctx.set_line_width(2.0); _wb_rrect(ctx, W - 210, gy - 350, 24, 108, 6); ctx.stroke()
    elif comp == "rooftop_skyline_deck":
        draw_city_skyline_layer(ctx, 0, 320, W, gy - 320, seed=19, lit_rgb=rim)
        # Overhead warm festoon string lights + metal safety rail + planter boxes!
        draw_overhead_festoon_lanterns(ctx, W, gy - 480, style="festoon_bulbs")
        ctx.set_source_rgb(0.14, 0.17, 0.26); ctx.rectangle(0, gy - 96, W, 96); ctx.fill()
        ctx.set_source_rgba(rim[0], rim[1], rim[2], 0.32); ctx.rectangle(0, gy - 96, W, 4); ctx.fill()
        # Planter box on left + AC vent box on right
        ctx.set_source_rgb(0.28, 0.20, 0.18); _wb_rrect(ctx, 36, gy - 134, 88, 38, 6); ctx.fill()
        ctx.set_source_rgb(0.20, 0.46, 0.36)
        for bx in (54, 78, 102): ctx.arc(bx, gy - 142, 18, 0, math.tau); ctx.fill()
    else:  # park_winding_path (v15.0 enriched with hills, vintage streetlamp, wooden bench & bushes!)
        ctx.set_source_rgb(0.16, 0.25, 0.36)
        ctx.move_to(0, gy); ctx.curve_to(180, gy - 190, 480, gy - 150, W, gy - 105); ctx.line_to(W, gy); ctx.close_path(); ctx.fill()
        ctx.set_source_rgb(0.12, 0.20, 0.30)
        ctx.move_to(0, gy - 35); ctx.curve_to(260, gy - 115, 520, gy - 80, W, gy - 45); ctx.line_to(W, gy); ctx.line_to(0, gy); ctx.close_path(); ctx.fill()
        # Vintage park streetlamp
        ctx.set_source_rgb(0.14, 0.16, 0.24); ctx.rectangle(356, gy - 285, 8, 285); ctx.fill()
        lg_pk = cairo.RadialGradient(360, gy - 295, 6, 360, gy - 295, 92)
        lg_pk.add_color_stop_rgba(0.0, 1.0, 0.90, 0.58, 0.52); lg_pk.add_color_stop_rgba(1.0, 1.0, 0.84, 0.42, 0.0)
        ctx.set_source(lg_pk); ctx.arc(360, gy - 295, 92, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(1.0, 0.95, 0.76); ctx.arc(360, gy - 295, 13, 0, math.tau); ctx.fill()
        # Park wooden bench
        ctx.set_source_rgb(0.36, 0.23, 0.18)
        _wb_rrect(ctx, 290, gy - 54, 140, 14, 4); _wb_rrect(ctx, 286, gy - 32, 148, 10, 3); ctx.fill()
        ctx.set_source_rgb(0.14, 0.16, 0.24)
        ctx.rectangle(302, gy - 32, 8, 32); ctx.rectangle(410, gy - 32, 8, 32); ctx.fill()
        draw_kurzgesagt_tree(ctx, 115, gy, scale=1.08, style="oak", seed=2, light_dir=0.7, crown_lit=rim)
        draw_kurzgesagt_tree(ctx, 610, gy, scale=1.04, style="birch", seed=5, light_dir=-0.7, crown_lit=rim)
    ctx.restore()


# =============================================================================
# v14.27 UNIVERSAL AUTO-SHADED PRIMITIVES (NEVER DRAW FLAT UNSHADED OBJECTS!)
# =============================================================================
def draw_shaded_rrect(ctx, x: float, y: float, w: float, h: float, r: float, col: tuple,
                      light_dir: float = 0.65, rim_col=(1.0, 0.92, 0.72), cast_shadow: bool = True):
    """Universal 4-layer shaded rounded box: contact shadow + directional 2-tone + lit bevel rim."""
    ctx.save()
    ld = 1.0 if light_dir >= 0 else -1.0
    if cast_shadow:
        ctx.set_source_rgba(0.02, 0.03, 0.08, 0.36)
        _wb_rrect(ctx, x - ld * 3.0, y + 4.0, w, h, r); ctx.fill()
    dark = (col[0] * 0.74, col[1] * 0.74, col[2] * 0.78)
    g = cairo.LinearGradient(x if ld > 0 else x + w, y, x + w if ld > 0 else x, y + h)
    g.add_color_stop_rgb(0.0, *col); g.add_color_stop_rgb(1.0, *dark)
    ctx.set_source(g); _wb_rrect(ctx, x, y, w, h, r); ctx.fill()
    ctx.set_source_rgba(rim_col[0], rim_col[1], rim_col[2], 0.28)
    ctx.rectangle(x + r * 0.5, y + 1.0, max(2.0, w - r), 2.5); ctx.fill()
    ctx.restore()


def draw_shaded_vessel(ctx, cx: float, bottom_y: float, w: float, h: float, col: tuple,
                       rim_col=(1.0, 0.94, 0.80)):
    """Universal 4-layer shaded mug/bottle/jar/vase with base shadow & vertical specular streak."""
    ctx.save()
    ctx.set_source_rgba(0.02, 0.03, 0.08, 0.34)
    ctx.save(); ctx.translate(cx, bottom_y + 1.0); ctx.scale(1.0, 0.24); ctx.arc(0, 0, w * 0.58, 0, math.tau); ctx.fill(); ctx.restore()
    dark = (col[0] * 0.70, col[1] * 0.70, col[2] * 0.74)
    g = cairo.LinearGradient(cx - w * 0.5, bottom_y - h, cx + w * 0.5, bottom_y - h)
    g.add_color_stop_rgb(0.0, *col); g.add_color_stop_rgb(1.0, *dark)
    ctx.set_source(g); _wb_rrect(ctx, cx - w * 0.5, bottom_y - h, w, h, min(6.0, w * 0.28)); ctx.fill()
    ctx.set_source_rgba(rim_col[0], rim_col[1], rim_col[2], 0.32)
    ctx.rectangle(cx - w * 0.32, bottom_y - h + 3.0, max(2.5, w * 0.16), max(4.0, h - 6.0)); ctx.fill()
    ctx.restore()


# =============================================================================
# v14.29 ORGANIC GROUND-EDGE CONTOUR & ATMOSPHERIC HORIZON HAZE (GLOBAL!)
# =============================================================================
def draw_organic_ground_edge(ctx, W: int, gy: float, col=(0.14, 0.12, 0.22),
                             rim_col=(1.0, 0.90, 0.72), amp: float = 8.0, seed: int = 3):
    """Breaks harsh straight horizontal ground-to-water/sky seams with subtle organic terrain & rim."""
    ctx.save()
    ctx.move_to(0, gy + 10)
    step = 45
    for x in range(0, W + step, step):
        dy = math.sin(x * 0.022 + seed) * amp + math.cos(x * 0.055 + seed * 1.7) * (amp * 0.45)
        ctx.line_to(x, gy - abs(dy))
    ctx.line_to(W, gy + 10); ctx.close_path()
    ctx.set_source_rgb(*col); ctx.fill()
    ctx.set_source_rgba(rim_col[0], rim_col[1], rim_col[2], 0.16); ctx.set_line_width(2.2)
    ctx.move_to(0, gy - abs(math.sin(seed) * amp))
    for x in range(step, W + step, step):
        dy = math.sin(x * 0.022 + seed) * amp + math.cos(x * 0.055 + seed * 1.7) * (amp * 0.45)
        ctx.line_to(x, gy - abs(dy))
    ctx.stroke()
    ctx.restore()


def draw_horizon_haze(ctx, W: int, horizon_y: float, rgb=(0.82, 0.88, 1.0), band_h: float = 72.0, alpha: float = 0.14):
    """Soft zero-grain atmospheric mist band along any outdoor horizon for natural aerial perspective."""
    ctx.save()
    g = cairo.LinearGradient(0, horizon_y - band_h * 0.6, 0, horizon_y + band_h * 0.4)
    g.add_color_stop_rgba(0.0, rgb[0], rgb[1], rgb[2], 0.0)
    g.add_color_stop_rgba(0.55, rgb[0], rgb[1], rgb[2], alpha)
    g.add_color_stop_rgba(1.0, rgb[0], rgb[1], rgb[2], 0.0)
    ctx.set_source(g); ctx.rectangle(0, horizon_y - band_h * 0.6, W, band_h); ctx.fill()
    ctx.restore()
