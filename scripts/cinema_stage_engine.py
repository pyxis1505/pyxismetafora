#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
PyxisMetafora v14.0 — Unified Portable Cinema Stage Engine (`cinema_stage_engine.py`)
100% Portable across Antigravity, Cloud VMs, Linux, macOS & Windows (ZERO hardcoded paths!).
Eliminates recurring visual, proportion, overlap, contrast & motion bugs at the engine level:
1. StageLayout: Single Source of Truth for human-scale architecture (25-29% vertical framing),
   pixel-exact Seat-Hip Coupling, waist-high railings, and mobile-safe collision-free UI zones.
2. OverlapAuditor: Adaptive Bounding-Box Collision Detector (face vs notif, bubble vs icon,
   actor vs prop, HUD vs cards).
3. ContrastAuditor: WCAG-style relative luminance & readability gate preventing dark-on-dark mush.
4. WorldCamera & Shot Grammar: Floor-locked parallax, step-synced walk phase, and 5 film shot recipes.
5. PropLifecycle: Zero-Prop-Vanish curved gravity drop state machine (held -> dropping -> resting).
6. Fast 15fps Motion Animatic (`render_motion_animatic`) & Adaptive Multi-Core Renderer
   (`render_parallel_mp4`) + Portable Path Resolver (`resolve_studio_paths`).
"""
import math
import multiprocessing as mp
import os
import subprocess
import cairo
import cv2
import numpy as np
import kurzgesagt_lighting as kl
import cinema_vfx_engine as vfx
import world_builder as wb


def resolve_studio_paths(script_file=None):
    """Portable cross-platform path resolver (works identically on Antigravity, Cloud & Local)."""
    base = os.path.dirname(os.path.abspath(script_file or __file__))
    return {
        "scripts_dir": os.path.dirname(os.path.abspath(__file__)),
        "episode_dir": base,
        "out_dir": os.path.join(base, "out"),
    }


class StageLayout:
    """Single Source of Truth for human-scale vertical 9:16 architecture & collision-free UI zones."""

    def __init__(self, W=720, H=1280, gy=1040.0, char_scale=1.72, build="average"):
        self.W = float(W)
        self.H = float(H)
        self.gy = float(gy)
        self.char_scale = float(char_scale)
        self.build = build
        m = wb.compute_human_scale_metrics(char_scale=char_scale, build=build)
        self.metrics = m

        # Key character vertical landmarks (in screen Y, smaller = higher)
        self.char_h = m["char_h"]
        self.seat_h = m["seat_h"]
        self.seat_y = self.gy - self.seat_h * (42.5 / 52.0)      # v14.7 EXACT seated thigh/buttocks underside contact Y (ZERO sinking into seat!)
        self.head_top_y = self.gy - self.char_h            # Standing head crown Y
        self.seated_head_top_y = self.gy - (self.char_h * 0.89)

        # Human-scale architectural landmarks
        self.nightstand_top_y = self.gy - m["nightstand_h"]
        self.table_top_y = self.gy - m["table_h"]
        self.waist_y = self.gy - m["waist_h"]              # Balcony railing / counter top
        self.window_sill_y = self.gy - m["window_sill_h"]
        self.shelf_y = self.gy - m["shelf_h"]
        self.door_top_y = self.gy - m["door_h"]
        self.lamp_top_y = self.gy - m["lamp_h"]
        self.tree_top_y = self.gy - m["tree_h"]

        # Mobile-safe UI zones (YouTube Shorts / Reels / TikTok safe margins!)
        self.hud_y = 96.0                                  # Safely below phone notch/status bar
        self.hud_bottom_y = self.hud_y + 52.0
        self.hook_y = max(310.0, min(450.0, self.seated_head_top_y - 175.0))
        self.cta_y = max(310.0, min(430.0, self.head_top_y - 195.0))

    def safe_bubble_y(self, is_seated=False, overhead_clearance=0.0, margin=54.0):
        """Return a guaranteed collision-free bubble Y strictly above head + overhead icons & below HUD."""
        top_y = self.seated_head_top_y if is_seated else self.head_top_y
        target = top_y - float(overhead_clearance) - float(margin)
        return max(self.hud_bottom_y + 72.0, target)

    def audit(self, bubble_y=None, furniture_seat_y=None, overhead_top_y=None):
        """Programmatic pre-render layout assertion! Catches proportion & collision bugs in 0.001s."""
        issues = []
        frac = self.char_h / self.H
        if frac < 0.21 or frac > 0.34:
            issues.append(f"char_height_ratio={frac:.2f} outside ideal 0.22..0.32 (char_h={self.char_h:.1f}px)")
        if self.hud_y < 88.0:
            issues.append(f"hud_y={self.hud_y:.1f} too close to mobile notch (must be >= 90)")
        if furniture_seat_y is not None and abs(furniture_seat_y - self.seat_y) > 2.5:
            issues.append(f"seat_mismatch: furniture_seat_y={furniture_seat_y:.1f} vs exact seat_y={self.seat_y:.1f}")
        if bubble_y is not None:
            if bubble_y < self.hud_bottom_y + 38.0:
                issues.append(f"bubble_y={bubble_y:.1f} overlaps top HUD (bottom={self.hud_bottom_y:.1f})")
            if overhead_top_y is not None and bubble_y > overhead_top_y - 26.0:
                issues.append(f"bubble_y={bubble_y:.1f} collides with overhead element at y={overhead_top_y:.1f}")
        return {"ok": len(issues) == 0, "char_ratio": round(frac, 3), "issues": issues}


class OverlapAuditor:
    """Adaptive Bounding-Box Collision Detector for Pre-Flight QA (catches face/notif/bubble/prop overlaps!)."""

    DEFAULT_FORBIDDEN = [
        ("face", "notif"), ("face", "bubble"), ("face", "card"),
        ("bubble", "icon"), ("bubble", "hud"), ("card", "hud"),
        ("actor", "bg_prop"),
    ]

    def __init__(self):
        self.boxes = []

    def clear(self):
        self.boxes.clear()

    def register(self, name, x, y, w, h, group="prop"):
        """Register an axis-aligned bounding box (top-left x, y, width w, height h)."""
        self.boxes.append({
            "name": str(name), "group": str(group),
            "x1": float(x), "y1": float(y),
            "x2": float(x + w), "y2": float(y + h),
        })

    def check(self, forbidden_pairs=None, pad_px=2.0):
        """Check all registered boxes against forbidden group pairs; returns structured audit dict."""
        pairs = set()
        for a, b in (forbidden_pairs or self.DEFAULT_FORBIDDEN):
            pairs.add((a, b))
            pairs.add((b, a))
        collisions = []
        n = len(self.boxes)
        for i in range(n):
            bi = self.boxes[i]
            for j in range(i + 1, n):
                bj = self.boxes[j]
                if (bi["group"], bj["group"]) not in pairs:
                    continue
                ox = min(bi["x2"], bj["x2"]) - max(bi["x1"], bj["x1"]) + pad_px
                oy = min(bi["y2"], bj["y2"]) - max(bi["y1"], bj["y1"]) + pad_px
                if ox > 0.0 and oy > 0.0:
                    collisions.append({
                        "a": bi["name"], "b": bj["name"],
                        "groups": (bi["group"], bj["group"]),
                        "overlap_px": (round(ox, 1), round(oy, 1)),
                    })
        return {"ok": len(collisions) == 0, "collisions": collisions}


class ContrastAuditor:
    """WCAG-style Relative Luminance & Readability Gate preventing dark-on-dark mush."""

    @staticmethod
    def relative_luminance(rgb):
        def _lin(c):
            c = max(0.0, min(1.0, float(c)))
            return (c / 12.92) if c <= 0.03928 else (((c + 0.055) / 1.055) ** 2.4)
        return 0.2126 * _lin(rgb[0]) + 0.7152 * _lin(rgb[1]) + 0.0722 * _lin(rgb[2])

    @classmethod
    def contrast_ratio(cls, rgb_a, rgb_b):
        la = cls.relative_luminance(rgb_a)
        lb = cls.relative_luminance(rgb_b)
        hi, lo = max(la, lb), min(la, lb)
        return (hi + 0.05) / (lo + 0.05)

    @classmethod
    def audit_pairs(cls, named_pairs, min_ratio=1.85):
        """Audit list of (label, fg_rgb, bg_rgb[, custom_min_ratio]) tuples."""
        issues = []
        ratios = {}
        for item in named_pairs:
            label, fg, bg = item[0], item[1], item[2]
            req = item[3] if len(item) > 3 else min_ratio
            r = cls.contrast_ratio(fg, bg)
            ratios[label] = round(r, 2)
            if r < req:
                issues.append(f"{label}: contrast={r:.2f} < min {req:.2f}")
        return {"ok": len(issues) == 0, "ratios": ratios, "issues": issues}


class WorldCamera:
    """Floor-locked world-space converter & 5 reusable Cinema Shot Grammar recipes."""

    @staticmethod
    def world_to_screen_x(world_x, cam_x, parallax=1.0):
        """Convert world X to screen X so floor tiles, doors, plants & stationary NPCs NEVER glide."""
        return float(world_x) - float(cam_x) * float(parallax)

    @staticmethod
    def sync_walk_phase(cam_x, stride_px=26.0):
        """Lock character footstep phase mathematically to floor scroll distance (zero moonwalk!)."""
        return (float(cam_x) / max(8.0, float(stride_px))) * math.pi

    @staticmethod
    def apply_shot_recipe(ctx, W, H, shot_type, u, t_eff, focus_x=None, focus_y=None, tension_u=0.0):
        """Apply one of 5 cinematic film camera recipes (call inside ctx.save()/ctx.restore())."""
        u_e = kl.ease_in_out(kl.clamp(u, 0.0, 1.0))
        fx = (W * 0.5) if focus_x is None else float(focus_x)
        fy = (H * 0.58) if focus_y is None else float(focus_y)

        if shot_type == "push_in_intimate":
            vfx.apply_cinema_camera(ctx, W, H, zoom=1.0 + 0.14 * u_e, pan_x=16.0 * u_e,
                                    focus_x=fx, focus_y=fy, breath_t=t_eff, breath_amp=1.3)
        elif shot_type == "tracking_corridor":
            vfx.apply_cinema_camera(ctx, W, H, zoom=1.03, focus_x=fx, focus_y=fy,
                                    breath_t=t_eff, breath_amp=1.1)
        elif shot_type == "tension_dutch":
            vfx.apply_cinema_camera(ctx, W, H, zoom=1.02 + 0.13 * u_e, focus_x=fx, focus_y=fy,
                                    dutch_deg=2.1 * kl.clamp(tension_u, 0.0, 1.0),
                                    breath_t=t_eff, breath_amp=1.4)
        elif shot_type == "catharsis_pullback":
            vfx.apply_cinema_camera(ctx, W, H, zoom=kl.lerp(1.14, 1.00, u_e), focus_x=fx, focus_y=fy,
                                    breath_t=t_eff, breath_amp=1.0)
        else:  # "hero_establishing"
            vfx.apply_cinema_camera(ctx, W, H, zoom=kl.lerp(1.06, 1.00, u_e), focus_x=fx, focus_y=fy,
                                    breath_t=t_eff, breath_amp=0.9)


def eval_prop_drop(t, t_drop, drop_dur, start_xy, rest_xy, arc_h=28.0, spin_rad=0.0):
    """Zero-Prop-Vanish curved gravity drop state machine: returns (state, x, y, angle_rad)."""
    if t < t_drop:
        return "held", start_xy[0], start_xy[1], 0.0
    u = kl.clamp((t - t_drop) / max(0.05, drop_dur), 0.0, 1.0)
    ue = kl.ease_out_cubic(u)
    x = kl.lerp(start_xy[0], rest_xy[0], ue)
    y = kl.lerp(start_xy[1], rest_xy[1], ue) - math.sin(u * math.pi) * arc_h * (1.0 - 0.5 * u)
    ang = spin_rad * ue
    return ("resting" if u >= 1.0 else "dropping"), x, y, ang


def draw_perspective_floor_texture(ctx, W, H, gy, floor_depth=None, style="hardwood", cam_x=0.0, top_extend=0.0):
    """v14.33 Procedural perspective floor texture STRICTLY clipped to y >= gy - top_extend (zero bleed into sky/walls!)."""
    top_y = float(gy) - max(0.0, float(top_extend))
    ctx.save()
    ctx.rectangle(-420, top_y, W + 840, max(1.0, H - top_y + 200))
    ctx.clip()
    if style == "hardwood":
        ctx.set_source_rgba(0.0, 0.0, 0.0, 0.16); ctx.set_line_width(1.6)
        for px in range(-460, int(W) + 520, 92):
            bx = px - (cam_x % 92)
            ctx.move_to(bx, top_y); ctx.line_to(W * 0.5 + (bx - W * 0.5) * 1.9, H); ctx.stroke()
    elif style in ("office_tile", "terrace_tile"):
        alpha = 0.07 if style == "office_tile" else 0.08
        ctx.set_source_rgba(1.0, 0.96, 0.92, alpha); ctx.set_line_width(1.5)
        step = 104
        for px in range(-140, int(W) + 260, step):
            bx = px - (cam_x % step)
            ctx.move_to(bx, top_y); ctx.line_to(W * 0.5 + (bx - W * 0.5) * 1.95, H); ctx.stroke()
        for ty in (gy + 14, gy + 82, gy + 168):
            if ty < H:
                ctx.move_to(0, ty); ctx.line_to(W, ty); ctx.stroke()
    elif style == "park_grass_edge":
        ctx.set_source_rgba(0.06, 0.14, 0.12, 0.80)
        for gx in range(-12, int(W) + 32, 36):
            gh = 34 + (gx * 7) % 28
            ctx.move_to(gx, H)
            ctx.curve_to(gx - 8, H - gh * 0.6, gx + 6, H - gh, gx + 12, H - gh)
            ctx.curve_to(gx + 10, H - gh * 0.5, gx + 20, H - 10, gx + 24, H)
            ctx.close_path(); ctx.fill()
    ctx.restore()


def build_mandatory_preflight_times(hook_t, dialogue_times, transition_t, end_prop_t, cta_t):
    """Guarantees Gate 2 Pre-Flight ALWAYS inspects Hook, Dialogue, Transition, Prop End-State & CTA!"""
    times = [hook_t]
    for dt in dialogue_times[:2]:
        times.append(dt)
    times.extend([transition_t, end_prop_t, cta_t])
    return sorted(set(round(float(x), 2) for x in times))[:6]


def render_motion_animatic(render_fn, out_mp4, duration, audio_wav=None, fps=15, scale_w=360, scale_h=640):
    """Fast ~12-15s low-res 15fps Motion Animatic preview to verify pacing, walking & transitions BEFORE 60fps master!"""
    os.makedirs(os.path.dirname(os.path.abspath(out_mp4)), exist_ok=True)
    n_frames = max(1, int(round(duration * fps)))
    cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{scale_w}x{scale_h}", "-r", str(fps), "-i", "-",
    ]
    if audio_wav and os.path.exists(audio_wav):
        cmd.extend(["-i", audio_wav, "-c:a", "aac", "-b:a", "128k"])
    cmd.extend([
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", "-shortest", out_mp4,
    ])
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    for fi in range(n_frames):
        bgr = render_fn(fi / float(fps))
        small = cv2.resize(bgr, (scale_w, scale_h), interpolation=cv2.INTER_AREA)
        proc.stdin.write(small.tobytes())
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"Animatic FFmpeg failed with exit code {proc.returncode}")
    return {"out_mp4": out_mp4, "frames": n_frames, "fps": fps, "res": f"{scale_w}x{scale_h}"}


def surf_to_bgr(surf, W: int = 720, H: int = 1280) -> np.ndarray:
    """v14.33 Canonical Cairo ARGB32 (BGRA memory) -> contiguous BGR24 for FFmpeg/OpenCV."""
    surf.flush()
    buf = np.frombuffer(surf.get_data(), dtype=np.uint8).reshape((H, W, 4))
    return np.ascontiguousarray(buf[:, :, :3])


def surf_to_rgb(surf, W: int = 720, H: int = 1280) -> np.ndarray:
    """v14.33 Canonical Cairo ARGB32 (BGRA memory) -> contiguous RGB24 for PIL/render_clean_cover."""
    surf.flush()
    buf = np.frombuffer(surf.get_data(), dtype=np.uint8).reshape((H, W, 4))
    return np.ascontiguousarray(buf[:, :, [2, 1, 0]])


def render_parallel_mp4(worker_init_fn, worker_render_fn, total_frames, out_mp4, audio_wav,
                        W=720, H=1280, fps=60, workers=None, crf=17, initargs=(), input_format="bgr"):
    """Adaptive Multi-Core Parallel 60fps MP4 Renderer (portable across Antigravity, Cloud & Local!).
    Streams ordered BGR or RGB bytes (`input_format='bgr'|'rgb'`) straight into FFmpeg stdin.
    """
    os.makedirs(os.path.dirname(os.path.abspath(out_mp4)), exist_ok=True)
    cpu_n = os.cpu_count() or 2
    n_workers = workers if workers is not None else max(1, min(cpu_n - 1, 6))
    pix_in = "rgb24" if str(input_format).lower() == "rgb" else "bgr24"

    cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", pix_in,
        "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-i", audio_wav,
        "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    first_f = None
    last_f = None

    if n_workers <= 1:
        if worker_init_fn:
            worker_init_fn(*initargs)
        for fi in range(total_frames):
            frame_bytes = worker_render_fn(fi)
            if fi == 0:
                first_f = np.frombuffer(frame_bytes, dtype=np.uint8).reshape((H, W, 3)).copy()
            if fi == total_frames - 1:
                last_f = np.frombuffer(frame_bytes, dtype=np.uint8).reshape((H, W, 3)).copy()
            proc.stdin.write(frame_bytes)
    else:
        with mp.Pool(processes=n_workers, initializer=worker_init_fn, initargs=initargs) as pool:
            for fi, frame_bytes in enumerate(pool.imap(worker_render_fn, range(total_frames), chunksize=12)):
                if fi == 0:
                    first_f = np.frombuffer(frame_bytes, dtype=np.uint8).reshape((H, W, 3)).copy()
                if fi == total_frames - 1:
                    last_f = np.frombuffer(frame_bytes, dtype=np.uint8).reshape((H, W, 3)).copy()
                proc.stdin.write(frame_bytes)

    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"Parallel FFmpeg render failed with exit code {proc.returncode}")
    mae = float(np.mean(np.abs(first_f.astype(np.float32) - last_f.astype(np.float32))))
    return {"out_mp4": out_mp4, "frames": total_frames, "workers": n_workers, "loop_mae_raw": round(mae, 3)}


# =============================================================================
# v14.5 POLISH: BRAND FONT RESOLVER, 12-PRINCIPLES EASING, VOLUMETRIC BEAM & ANCHORS
# =============================================================================
_BRAND_FONT_CACHE = {}

def resolve_brand_font(role: str = "display") -> str:
    """Cross-platform brand font resolver: display (Quicksand -> Inter Display -> Inter -> DejaVu Sans), watermark (Comfortaa -> Quicksand -> Inter)."""
    if role in _BRAND_FONT_CACHE:
        return _BRAND_FONT_CACHE[role]
    if "ALL" not in _BRAND_FONT_CACHE:
        import subprocess
        try:
            out = subprocess.check_output(["fc-list", ":", "family"], text=True, stderr=subprocess.DEVNULL)
            _BRAND_FONT_CACHE["ALL"] = {p.strip() for ln in out.splitlines() for p in ln.split(",")}
        except Exception:
            _BRAND_FONT_CACHE["ALL"] = set()
    installed = _BRAND_FONT_CACHE["ALL"]
    prefs = ["Comfortaa", "Quicksand", "Inter", "DejaVu Sans"] if role == "watermark" else ["Quicksand", "Inter Display", "Inter", "DejaVu Sans"]
    chosen = next((f for f in prefs if f in installed), "DejaVu Sans")
    _BRAND_FONT_CACHE[role] = chosen
    return chosen


def ease_anticipation_overshoot(t: float, back: float = 1.45) -> float:
    t = max(0.0, min(1.0, float(t)))
    c2 = back * 1.525
    if t < 0.5:
        return (math.pow(2 * t, 2) * ((c2 + 1) * 2 * t - c2)) / 2.0
    return (math.pow(2 * t - 2, 2) * ((c2 + 1) * (t * 2 - 2) + c2) + 2.0) / 2.0


def ease_spring_settle(t: float, damping: float = 6.5, freq: float = 14.0) -> float:
    t = max(0.0, min(1.0, float(t)))
    if t in (0.0, 1.0):
        return t
    return 1.0 - math.exp(-damping * t) * math.cos(freq * t)


def ease_heavy_drop(t: float) -> float:
    t = max(0.0, min(1.0, float(t)))
    if t < 0.72:
        u = t / 0.72
        return u * u * u
    u = (t - 0.72) / 0.28
    return 1.0 - 0.09 * math.sin(u * math.pi) * (1.0 - u)


def ease_cinematic_hold(t: float, move_end: float = 0.65) -> float:
    if t <= 0.0:
        return 0.0
    if t >= move_end:
        return 1.0
    u = t / move_end
    return 1.0 - (1.0 - u) ** 3


def draw_volumetric_beam(ctx, origin_x: float, origin_y: float,
                         end_left_x: float, end_left_y: float,
                         end_right_x: float, end_right_y: float,
                         rgb, alpha_start: float = 0.40, alpha_end: float = 0.0,
                         origin_width: float = 20.0):
    """Crisp translucent volumetric light cone (window sunbeam, phone glow, lamp beam) without muddy grain."""
    ctx.save()
    mid_x = 0.5 * (end_left_x + end_right_x)
    mid_y = 0.5 * (end_left_y + end_right_y)
    pat = cairo.LinearGradient(origin_x, origin_y, mid_x, mid_y)
    pat.add_color_stop_rgba(0.0, rgb[0], rgb[1], rgb[2], alpha_start)
    pat.add_color_stop_rgba(0.55, rgb[0], rgb[1], rgb[2], alpha_start * 0.42)
    pat.add_color_stop_rgba(1.0, rgb[0], rgb[1], rgb[2], alpha_end)
    ctx.set_source(pat)
    ctx.move_to(origin_x - origin_width * 0.5, origin_y)
    ctx.line_to(origin_x + origin_width * 0.5, origin_y)
    ctx.line_to(end_right_x, end_right_y)
    ctx.line_to(end_left_x, end_left_y)
    ctx.close_path()
    ctx.fill()
    ctx.restore()


def get_studio_character_anchors(cx: float, ground_y: float, scale: float,
                                 facing: int = 1, seated: bool = False,
                                 lean_deg: float = 0.0, arm_angles=None) -> dict:
    """
    v14.27 Exact Forward-Kinematics Anchor Solver:
    Accounts for lean_deg and arm_angles so held props (bouquets, mugs, umbrellas,
    briefcases, phones) snap millimeter-exact into the character's actual hand!
    """
    # v14.28 Pixel-exact match with studio_interior_rig.py (hip_y = -52 seated, -62 standing!)
    hip_y = ground_y - (52.0 if seated else 62.0) * scale
    lean_rad = math.radians(lean_deg) * facing
    chest_x = cx + math.sin(lean_rad) * 36.0 * scale
    chest_y = hip_y - math.cos(lean_rad) * 36.0 * scale
    head_x = cx + math.sin(lean_rad) * 84.0 * scale
    head_y = hip_y - math.cos(lean_rad) * 84.0 * scale
    if arm_angles and len(arm_angles) >= 4:
        sh_ang, el_bend = arm_angles[2], arm_angles[3]
        L1, L2 = 24.0 * scale, 22.0 * scale
        sh_x = chest_x + facing * 6.0 * scale
        sh_y = chest_y - 8.0 * scale
        ex = sh_x + facing * math.cos(sh_ang) * L1
        ey = sh_y + math.sin(sh_ang) * L1
        hf_x = ex + facing * math.cos(sh_ang + el_bend) * L2
        hf_y = ey + math.sin(sh_ang + el_bend) * L2
    else:
        hf_x = chest_x + facing * 30.0 * scale
        hf_y = chest_y + 12.0 * scale
    return {
        "hip_x": cx, "hip_y": hip_y,
        "chest_x": chest_x, "chest_y": chest_y,
        "head_x": head_x, "head_y": head_y,
        "head_top_y": head_y - 30.0 * scale,
        "hand_front_x": hf_x, "hand_front_y": hf_y,
        "hand_back_x": chest_x - facing * 20.0 * scale,
        "hand_back_y": chest_y + 14.0 * scale,
    }

def audit_physical_contacts(
    seat_contact_y: float = None,
    furniture_seat_y: float = None,
    overhead_light_y: float = None,
    actor_top_y: float = None,
    bubble_y: float = None,
    bubble_speaker_top_y: float = None,
) -> dict:
    """
    v14.7 Global Zero-Clipping Physical Contact Auditor:
    Prevents seated buttocks sinking into chairs/beds/benches, lights clipping onto wrists/knees,
    and speech bubbles floating too far above or crashing into heads.
    """
    issues = []
    if seat_contact_y is not None and furniture_seat_y is not None:
        if furniture_seat_y < seat_contact_y - 2.5:
            issues.append(f"butt_clipping_seat: seat_y={furniture_seat_y:.1f} is above underside={seat_contact_y:.1f}")
        elif furniture_seat_y > seat_contact_y + 4.5:
            issues.append(f"butt_floating_above_seat: seat_y={furniture_seat_y:.1f} is below underside={seat_contact_y:.1f}")
    if overhead_light_y is not None and actor_top_y is not None:
        if overhead_light_y > actor_top_y - 20.0:
            issues.append(f"light_in_actor_band: light_y={overhead_light_y:.1f} overlaps actor_top_y={actor_top_y:.1f}")
    if bubble_y is not None and bubble_speaker_top_y is not None:
        gap = bubble_speaker_top_y - bubble_y
        if gap < 30.0:
            issues.append(f"bubble_too_close_to_head: gap={gap:.1f}px")
        elif gap > 220.0:
            issues.append(f"bubble_floating_too_far: gap={gap:.1f}px")
    return {"ok": len(issues) == 0, "issues": issues}


# =============================================================================
# v14.8 GLOBAL FLUID CHARACTER MOTION & SMOOTH TURN ENGINE
# =============================================================================

def solve_fluid_pose(keys: list[tuple[float, float]], t: float, overshoot: float = 0.10) -> float:
    """
    12-Principles smooth keyframe solver with subtle anticipation & damped overshoot settle
    (eliminates stiff robotic linear/smoothstep transitions across lean, head_nod, and arms).
    """
    if t <= keys[0][0]:
        return float(keys[0][1])
    for i in range(len(keys) - 1):
        t0, v0 = keys[i]
        t1, v1 = keys[i + 1]
        if t <= t1:
            if abs(v1 - v0) < 1e-6:
                return float(v0)
            u = max(0.0, min(1.0, (t - t0) / max(1e-6, t1 - t0)))
            # Smooth quintic + gentle anticipation dip (first 18%) & soft settle overshoot (last 22%)
            base = u * u * u * (u * (u * 6.0 - 15.0) + 10.0)
            antic = -overshoot * 0.45 * math.sin(min(1.0, u / 0.28) * math.pi) * (1.0 - u)
            over = overshoot * 0.55 * math.sin(max(0.0, (u - 0.65) / 0.35) * math.pi) if u > 0.65 else 0.0
            return float(v0 + (v1 - v0) * (base + antic + over))
    return float(keys[-1][1])


def solve_fluid_arms(keys: list[tuple[float, tuple]], t: float, talk_amp: float = 0.0,
                     forearm_lag: float = 0.09, life: float = 0.6) -> tuple:
    """
    Solves 4-angle arm_angles (back_sh, back_el, front_sh, front_el) with overlapping action:
    forearms naturally lag behind upper arms by `forearm_lag` seconds + subtle speech beat gesture!
    """
    def _k(idx, tt):
        return solve_fluid_pose([(k[0], k[1][idx]) for k in keys], tt, overshoot=0.08)
    wob = math.sin(t * 1.9) * 0.025 * life + math.sin(t * 0.83) * 0.015 * life
    talk_j = math.sin(t * 11.5) * 0.065 * talk_amp
    return (
        _k(0, t) + wob,
        _k(1, t - forearm_lag) - wob * 1.1,
        _k(2, t) - wob + talk_j * 0.5,
        _k(3, t - forearm_lag) + wob * 1.1 - talk_j,
    )


def compute_smooth_turn(facing_keys: list[tuple[float, float]], t: float) -> tuple[int, float]:
    """
    v14.9 Anti-Pancake Facing Resolver: ALWAYS locks turn_scale=1.0 (NEVER squashes 2D characters horizontally!).
    Use eye_dx/eye_dy, head_nod, lean_deg, and exhale_drop for subtle looking-away acting.
    """
    val = solve_fluid_pose(facing_keys, t, overshoot=0.0)
    facing = 1 if val >= 0.0 else -1
    return facing, 1.0


def compute_alive_motion(t: float, seed: float = 0.0, talking_amp: float = 0.0,
                         listening: float = 0.0, tense: float = 0.0) -> dict:
    """
    Continuous organic life layer (subtle breathing squash/stretch, talking head emphasis,
    active-listening micro-nods, organic torso sway) so characters NEVER look frozen.
    """
    ph = t + seed * 1.73
    breath = math.sin(ph * (2.6 if tense > 0.5 else 1.85))
    sway = math.sin(ph * 0.77) * 1.1 + math.sin(ph * 1.31) * 0.45
    talk_nod = math.sin(t * 9.2 + seed) * 0.032 * talking_amp
    listen_nod = math.sin(ph * 2.1) * 0.028 * listening
    return {
        "squash_x": 1.0 - breath * 0.012,
        "squash_y": 1.0 + breath * 0.014,
        "sway_deg": sway * (0.6 if tense > 0.5 else 1.0),
        "head_nod_rad": talk_nod + listen_nod + breath * 0.012,
    }


# =============================================================================
# v14.10 ANTI-MONOTONY CINEMA TOOLBOX (MACRO INSERTS & 5-SECOND PACING AUDITOR)
# =============================================================================

def audit_pacing_monotony(shot_changes_s: list[float], total_dur: float, max_static_s: float = 5.2) -> dict:
    """
    Verifies that NO single visual setup/framing holds unchanged for longer than `max_static_s` seconds.
    Pass sorted timestamps of every camera cut, macro cutaway insert, lighting shift, or scene change.
    """
    pts = sorted(set([0.0] + [float(x) for x in shot_changes_s if 0.0 < x < total_dur] + [float(total_dur)]))
    warnings = []
    for a, b in zip(pts[:-1], pts[1:]):
        span = round(b - a, 2)
        if span > max_static_s:
            warnings.append({"start_s": a, "end_s": b, "static_span_s": span})
    return {"pacing_ok": len(warnings) == 0, "max_gap_s": round(max((b - a for a, b in zip(pts[:-1], pts[1:])), default=0.0), 2), "warnings": warnings}


def draw_macro_coffee_ripple_insert(ctx, W: int, H: int, ripple_u: float, t: float,
                                    accent_rgb=(1.0, 0.42, 0.46), table_rgb=(0.24, 0.14, 0.12)):
    """
    Kurzgesagt-style top-down Macro Object Insert Cutaway (e.g., coffee ripples shaking from a tense table slam,
    or settling into calm concentric stillness during a 2-second pause) to break wide-shot monotony!
    """
    ctx.save()
    # Warm blurred wooden tabletop backdrop
    pat = cairo.RadialGradient(W * 0.5, H * 0.52, 40, W * 0.5, H * 0.52, H * 0.65)
    pat.add_color_stop_rgb(0.0, min(1.0, table_rgb[0] * 1.45), min(1.0, table_rgb[1] * 1.45), min(1.0, table_rgb[2] * 1.45))
    pat.add_color_stop_rgb(1.0, table_rgb[0] * 0.45, table_rgb[1] * 0.45, table_rgb[2] * 0.48)
    ctx.set_source(pat)
    ctx.rectangle(0, 0, W, H); ctx.fill()

    cx, cy = W * 0.5, H * 0.52
    # Cast shadow
    ctx.set_source_rgba(0.03, 0.02, 0.05, 0.48)
    ctx.arc(cx + 18, cy + 22, 205, 0, math.tau); ctx.fill()
    # Ceramic saucer
    ctx.set_source_rgb(0.90, 0.92, 0.96)
    ctx.arc(cx, cy, 198, 0, math.tau); ctx.fill()
    ctx.set_source_rgba(0.75, 0.78, 0.85, 0.55)
    ctx.arc(cx, cy, 152, 0, math.tau); ctx.fill()
    # Mug handle (top-down)
    ctx.set_source_rgb(0.22, 0.74, 0.70)
    ctx.set_line_width(26); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.move_to(cx + 125, cy); ctx.line_to(cx + 186, cy); ctx.stroke()
    # Ceramic mug rim
    ctx.set_source_rgb(0.24, 0.78, 0.74)
    ctx.arc(cx, cy, 146, 0, math.tau); ctx.fill()
    ctx.set_source_rgb(0.95, 0.96, 0.98)
    ctx.arc(cx, cy, 134, 0, math.tau); ctx.fill()
    # Rich dark coffee surface
    cpat = cairo.RadialGradient(cx - 28, cy - 28, 12, cx, cy, 124)
    cpat.add_color_stop_rgb(0.0, 0.34, 0.20, 0.14)
    cpat.add_color_stop_rgb(1.0, 0.14, 0.08, 0.06)
    ctx.set_source(cpat)
    ctx.arc(cx, cy, 124, 0, math.tau); ctx.fill()

    # Expanding concentric ripples reacting to emotion/tension!
    for k in range(3):
        ru = (ripple_u + k * 0.33) % 1.0
        a = (1.0 - ru) * 0.65
        ctx.set_source_rgba(accent_rgb[0], accent_rgb[1], accent_rgb[2], a)
        ctx.set_line_width(4.5 * (1.0 - ru * 0.5))
        ctx.arc(cx, cy, 16 + ru * 98, 0, math.tau); ctx.stroke()

    # Crisp specular highlight arc on coffee
    ctx.set_source_rgba(1.0, 0.96, 0.88, 0.32)
    ctx.set_line_width(6.0); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    ctx.arc(cx, cy, 94, math.pi * 1.12, math.pi * 1.48); ctx.stroke()
    ctx.restore()


def draw_macro_clock_tick_insert(ctx, W: int, H: int, elapsed_s: float, total_s: float = 2.0,
                                 accent_rgb=(0.22, 0.95, 0.78), bg_rgb=(0.07, 0.09, 0.19)):
    """Macro Cutaway #2: Crisp Kurzgesagt close-up analog/arc timer ticking smoothly (deadlines, pauses, time)."""
    ctx.save()
    pat = cairo.RadialGradient(W * 0.5, H * 0.5, 30, W * 0.5, H * 0.5, H * 0.62)
    pat.add_color_stop_rgb(0.0, bg_rgb[0] * 1.6, bg_rgb[1] * 1.6, bg_rgb[2] * 1.7)
    pat.add_color_stop_rgb(1.0, bg_rgb[0] * 0.5, bg_rgb[1] * 0.5, bg_rgb[2] * 0.6)
    ctx.set_source(pat); ctx.rectangle(0, 0, W, H); ctx.fill()

    cx, cy, r = W * 0.5, H * 0.5, 195.0
    u = max(0.0, min(1.0, elapsed_s / max(0.01, total_s)))
    # Outer glow halo
    ctx.set_source_rgba(accent_rgb[0], accent_rgb[1], accent_rgb[2], 0.16)
    ctx.arc(cx, cy, r + 34, 0, math.tau); ctx.fill()
    # Clean clock bezel & dial
    ctx.set_source_rgb(0.11, 0.14, 0.26)
    ctx.arc(cx, cy, r + 14, 0, math.tau); ctx.fill()
    ctx.set_source_rgb(0.06, 0.08, 0.16)
    ctx.arc(cx, cy, r, 0, math.tau); ctx.fill()
    # 12 minimalist tick marks
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for k in range(12):
        ang = k * (math.tau / 12.0) - math.pi * 0.5
        ctx.set_source_rgba(0.90, 0.94, 1.0, 0.75 if k % 3 == 0 else 0.35)
        ctx.set_line_width(5.0 if k % 3 == 0 else 2.5)
        ctx.move_to(cx + math.cos(ang) * (r - 28), cy + math.sin(ang) * (r - 28))
        ctx.line_to(cx + math.cos(ang) * (r - 12), cy + math.sin(ang) * (r - 12))
        ctx.stroke()
    # Luminous progress arc + sweeping hand
    ctx.set_source_rgba(accent_rgb[0], accent_rgb[1], accent_rgb[2], 0.95)
    ctx.set_line_width(12.0)
    ctx.arc(cx, cy, r - 48, -math.pi * 0.5, -math.pi * 0.5 + math.tau * u); ctx.stroke()
    hand_ang = -math.pi * 0.5 + math.tau * u
    ctx.set_source_rgb(0.98, 0.99, 1.0); ctx.set_line_width(7.5)
    ctx.move_to(cx, cy); ctx.line_to(cx + math.cos(hand_ang) * (r - 68), cy + math.sin(hand_ang) * (r - 68)); ctx.stroke()
    ctx.set_source_rgb(*accent_rgb); ctx.arc(cx, cy, 12, 0, math.tau); ctx.fill()
    ctx.restore()


def draw_macro_phone_ping_insert(ctx, W: int, H: int, sender: str, msg: str, pop_u: float,
                                 accent_rgb=(0.24, 0.87, 0.98), time_str: str = "11:49 PM",
                                 history_note: str = "Last message • 3 months ago",
                                 typing_label: str | None = None,
                                 reply_msg: str | None = None, reply_pop_u: float = 0.0,
                                 bg_style: str = "library_warm",
                                 skin_rgb=(0.94, 0.78, 0.64), sleeve_rgb=(0.88, 0.50, 0.14),
                                 t: float = 0.0):
    """
    v14.32 Natural 1-Hand Macro Phone Cutaway:
    Realistic phone proportions (350x620, subtle -2.8 deg candid tilt) cradled naturally in ONE hand
    entering from bottom-right, warm bokeh backdrop, full chat UI, auto word-wrap, & crisp vector checkmarks!
    """
    ctx.save()
    font = resolve_brand_font("display")
    # 1. Scene-matched warm bokeh backdrop (soft library bookshelves, emerald lamp glow & desk surface!)
    bg = cairo.LinearGradient(0, 0, 0, H)
    bg.add_color_stop_rgb(0.0, 0.10, 0.12, 0.23)
    bg.add_color_stop_rgb(0.55, 0.19, 0.14, 0.18)
    bg.add_color_stop_rgb(1.0, 0.30, 0.20, 0.14)
    ctx.set_source(bg); ctx.rectangle(0, 0, W, H); ctx.fill()
    if bg_style == "library_warm":
        # Out-of-focus arched night window glow + bookshelf silhouettes + warm wooden table edge
        wg = cairo.RadialGradient(W * 0.5, 340, 20, W * 0.5, 340, 340)
        wg.add_color_stop_rgba(0.0, 0.36, 0.52, 0.82, 0.30); wg.add_color_stop_rgba(1.0, 0.10, 0.14, 0.26, 0.0)
        ctx.set_source(wg); ctx.arc(W * 0.5, 340, 340, 0, math.tau); ctx.fill()
        # Blurred bookshelf columns on edges
        ctx.set_source_rgba(0.08, 0.06, 0.10, 0.46)
        ctx.rectangle(0, 120, 128, 760); ctx.rectangle(W - 128, 120, 128, 760); ctx.fill()
        for sy_b in (260, 410, 560, 710):
            ctx.set_source_rgba(0.32, 0.22, 0.16, 0.34)
            ctx.rectangle(0, sy_b, 124, 10); ctx.rectangle(W - 124, sy_b, 124, 10); ctx.fill()
        # Warm wooden desk plane at bottom
        dg = cairo.LinearGradient(0, H * 0.72, 0, H)
        dg.add_color_stop_rgba(0.0, 0.36, 0.22, 0.14, 0.42); dg.add_color_stop_rgba(1.0, 0.22, 0.13, 0.09, 0.85)
        ctx.set_source(dg); ctx.rectangle(0, H * 0.72, W, H * 0.28); ctx.fill()
        # Soft banker's lamp emerald + golden bokeh pool on right
        for bx, by, br, bc, ba in [
            (595, 420, 155, (1.0, 0.84, 0.44), 0.34),
            (615, 360, 88,  (0.20, 0.86, 0.58), 0.28),
            (115, 290, 96,  (1.0, 0.80, 0.44), 0.28),
            (130, 940, 86,  (1.0, 0.72, 0.42), 0.24),
            (580, 900, 92,  accent_rgb, 0.22),
        ]:
            gb = cairo.RadialGradient(bx, by, 6, bx, by, br)
            gb.add_color_stop_rgba(0.0, bc[0], bc[1], bc[2], ba); gb.add_color_stop_rgba(1.0, bc[0], bc[1], bc[2], 0.0)
            ctx.set_source(gb); ctx.arc(bx, by, br, 0, math.tau); ctx.fill()
    else:
        for bx, by, br, bc in [(110, 290, 74, (1.0, 0.82, 0.46)), (615, 340, 88, accent_rgb), (135, 980, 68, (1.0, 0.72, 0.42)), (605, 920, 74, (0.56, 0.84, 1.0))]:
            gb = cairo.RadialGradient(bx, by, 6, bx, by, br)
            gb.add_color_stop_rgba(0.0, bc[0], bc[1], bc[2], 0.24); gb.add_color_stop_rgba(1.0, bc[0], bc[1], bc[2], 0.0)
            ctx.set_source(gb); ctx.arc(bx, by, br, 0, math.tau); ctx.fill()

    cx, cy = W * 0.48, H * 0.52
    pw, ph = 352.0, 622.0
    x0, y0 = -pw * 0.5, -ph * 0.5

    def _rr(x, y, w, h, r):
        r = min(r, w * 0.5, h * 0.5)
        ctx.new_sub_path()
        ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
        ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
        ctx.close_path()

    # Candid gentle -2.8 deg hand-held tilt + micro hand-breath sway!
    tilt = math.radians(-2.8 + math.sin(t * 1.4) * 0.5)
    ctx.translate(cx, cy); ctx.rotate(tilt)

    skin_shade = (skin_rgb[0] * 0.82, skin_rgb[1] * 0.80, skin_rgb[2] * 0.78)
    sleeve_dark = (sleeve_rgb[0] * 0.76, sleeve_rgb[1] * 0.76, sleeve_rgb[2] * 0.80)

    # 2. Natural ONE-HAND ergonomic forearm + palm cradling phone from bottom-right!
    ctx.set_source_rgb(*sleeve_dark)
    ctx.move_to(pw * 0.12, ph * 0.52); ctx.line_to(pw * 0.62, ph * 0.34)
    ctx.line_to(pw * 1.15, ph * 1.05); ctx.line_to(pw * 0.44, ph * 1.12); ctx.close_path(); ctx.fill()
    ctx.set_source_rgb(*sleeve_rgb)
    ctx.move_to(pw * 0.18, ph * 0.52); ctx.line_to(pw * 0.58, ph * 0.36)
    ctx.line_to(pw * 1.08, ph * 1.05); ctx.line_to(pw * 0.48, ph * 1.10); ctx.close_path(); ctx.fill()
    # Shaded wrist & back palm behind right edge of phone
    ctx.set_source_rgb(*skin_shade)
    _rr(pw * 0.20, ph * 0.12, 118, 250, 46); ctx.fill()
    # Curled fingertips behind left edge
    for fy in (ph * 0.04, ph * 0.13, ph * 0.22):
        _rr(x0 - 24, fy, 42, 34, 16); ctx.fill()

    # 3. Soft screen radiance + drop shadow + sleek phone body
    g = cairo.RadialGradient(0, 0, 35, 0, 0, 340)
    g.add_color_stop_rgba(0.0, accent_rgb[0], accent_rgb[1], accent_rgb[2], 0.28)
    g.add_color_stop_rgba(1.0, accent_rgb[0], accent_rgb[1], accent_rgb[2], 0.0)
    ctx.set_source(g); ctx.arc(0, 0, 340, 0, math.tau); ctx.fill()

    ctx.set_source_rgba(0.02, 0.03, 0.07, 0.55); _rr(x0 - 4, y0 + 14, pw + 8, ph + 8, 42); ctx.fill()
    ctx.set_source_rgb(0.24, 0.28, 0.38); _rr(x0 - 3, y0 - 3, pw + 6, ph + 6, 41); ctx.fill()
    ctx.set_source_rgb(0.08, 0.10, 0.17); _rr(x0, y0, pw, ph, 38); ctx.fill()

    # 4. Crisp Screen Area (clipped inside bezel)
    sx, sy, sw, sh = x0 + 13, y0 + 13, pw - 26, ph - 26
    ctx.save(); _rr(sx, sy, sw, sh, 28); ctx.clip()
    sg = cairo.LinearGradient(0, sy, 0, sy + sh)
    sg.add_color_stop_rgb(0.0, 0.11, 0.15, 0.25); sg.add_color_stop_rgb(1.0, 0.14, 0.19, 0.30)
    ctx.set_source(sg); ctx.rectangle(sx, sy, sw, sh); ctx.fill()

    # Status bar + dynamic island
    ctx.set_source_rgb(0.07, 0.09, 0.16); _rr(-48, sy + 9, 96, 18, 9); ctx.fill()
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); ctx.set_font_size(13)
    ctx.set_source_rgba(0.92, 0.96, 1.0, 0.85); ctx.move_to(sx + 16, sy + 23); ctx.show_text(time_str)
    ctx.set_source_rgba(0.92, 0.96, 1.0, 0.80); _rr(sx + sw - 40, sy + 13, 22, 10, 2.5); ctx.stroke()
    ctx.rectangle(sx + sw - 37, sy + 16, 14, 4.5); ctx.fill()

    # Contact header
    ctx.set_source_rgba(0.08, 0.11, 0.20, 0.92); ctx.rectangle(sx, sy + 38, sw, 60); ctx.fill()
    ctx.set_source_rgb(0.24, 0.62, 0.86); ctx.arc(sx + 38, sy + 68, 17, 0, math.tau); ctx.fill()
    ctx.set_source_rgb(0.98, 0.98, 1.0); ctx.set_font_size(16)
    initial = (sender.replace("To:", "").strip()[:1] or "M").upper()
    ctx.move_to(sx + 31, sy + 74); ctx.show_text(initial)
    ctx.set_font_size(16); ctx.move_to(sx + 66, sy + 66); ctx.show_text(sender)
    ctx.set_source_rgb(0.26, 0.92, 0.72); ctx.arc(sx + 70, sy + 82, 4.0, 0, math.tau); ctx.fill()
    ctx.set_source_rgba(0.76, 0.86, 0.96, 0.72); ctx.set_font_size(12)
    ctx.move_to(sx + 80, sy + 86); ctx.show_text("Active now")

    # History timestamp pill
    ctx.set_font_size(12); hw = ctx.text_extents(history_note).width
    ctx.set_source_rgba(0.06, 0.08, 0.15, 0.65); _rr(-hw * 0.5 - 12, sy + 114, hw + 24, 24, 12); ctx.fill()
    ctx.set_source_rgba(0.78, 0.86, 0.96, 0.75); ctx.move_to(-hw * 0.5, sy + 130); ctx.show_text(history_note)

    # Auto word-wrapped outgoing bubble
    words = msg.split()
    lines, cur = [], ""
    ctx.set_font_size(17)
    max_tw = sw - 76
    for w in words:
        test = (cur + " " + w).strip()
        if ctx.text_extents(test).width <= max_tw: cur = test
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)

    u = ease_anticipation_overshoot(max(0.0, min(1.0, pop_u)), back=1.15)
    bh = 30 + len(lines) * 24
    bw = min(sw - 36, max(ctx.text_extents(l).width for l in lines) + 40)
    bx = sx + sw - bw - 16
    by = sy + 168 + (1.0 - u) * 20
    ctx.set_source_rgba(accent_rgb[0], accent_rgb[1], accent_rgb[2], 0.96)
    _rr(bx, by, bw, bh, 18); ctx.fill()
    ctx.set_source_rgb(0.06, 0.10, 0.16)
    for idx, ln in enumerate(lines):
        ctx.move_to(bx + 18, by + 28 + idx * 24); ctx.show_text(ln)

    # Crisp VECTOR double-checkmarks (ZERO missing Unicode boxes!)
    ctx.set_font_size(11.5); ctx.set_source_rgba(0.84, 0.92, 1.0, 0.78)
    ck_x = bx + bw - 56; ck_y = by + bh + 16
    ctx.move_to(ck_x, ck_y); ctx.show_text("Sent")
    ctx.set_source_rgba(accent_rgb[0], accent_rgb[1], accent_rgb[2], 0.95)
    ctx.set_line_width(1.8); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for dx in (32, 38):
        ctx.move_to(ck_x + dx, ck_y - 4); ctx.line_to(ck_x + dx + 3, ck_y - 1); ctx.line_to(ck_x + dx + 9, ck_y - 8); ctx.stroke()

    if reply_msg and reply_pop_u > 0.01:
        ru = ease_anticipation_overshoot(max(0.0, min(1.0, reply_pop_u)), back=1.18)
        ctx.set_font_size(16.5)
        r_words, r_lines, r_cur = reply_msg.split(), [], ""
        for rw in r_words:
            tst = (r_cur + " " + rw).strip()
            if ctx.text_extents(tst).width <= sw - 82: r_cur = tst
            else:
                if r_cur: r_lines.append(r_cur)
                r_cur = rw
        if r_cur: r_lines.append(r_cur)
        rbh = 28 + len(r_lines) * 23
        rbw = min(sw - 42, max(ctx.text_extents(rl).width for rl in r_lines) + 38)
        rbx = sx + 16
        rby = by + bh + 42 + (1.0 - ru) * 18
        # Subtle warm glow behind incoming reply payoff
        ctx.set_source_rgba(1.0, 0.86, 0.48, 0.22 * min(1.0, reply_pop_u))
        _rr(rbx - 4, rby - 4, rbw + 8, rbh + 8, 20); ctx.fill()
        ctx.set_source_rgb(0.22, 0.28, 0.42); _rr(rbx, rby, rbw, rbh, 18); ctx.fill()
        ctx.set_source_rgba(1.0, 0.86, 0.48, 0.72); ctx.set_line_width(1.6); _rr(rbx, rby, rbw, rbh, 18); ctx.stroke()
        ctx.set_source_rgb(0.97, 0.98, 1.0)
        for ri, rln in enumerate(r_lines):
            ctx.move_to(rbx + 18, rby + 26 + ri * 23); ctx.show_text(rln)
        ctx.set_font_size(11.5); ctx.set_source_rgba(1.0, 0.88, 0.56, 0.88)
        ctx.move_to(rbx + 6, rby + rbh + 16); ctx.show_text(f"{sender} • Just now")
    elif typing_label:
        ty_y = by + bh + 42
        ctx.set_source_rgb(0.20, 0.25, 0.36); _rr(sx + 16, ty_y, 156, 40, 16); ctx.fill()
        for di in range(3):
            dy = math.sin(t * 6.0 - di * 1.1) * 3.5
            ctx.set_source_rgb(0.90, 0.95, 1.0); ctx.arc(sx + 48 + di * 18, ty_y + 20 + dy, 4.4, 0, math.tau); ctx.fill()
        ctx.set_font_size(12); ctx.set_source_rgba(0.80, 0.90, 1.0, 0.80)
        ctx.move_to(sx + 20, ty_y + 56); ctx.show_text(typing_label)

    # Bottom message input bar + glowing Send button
    iy = sy + sh - 66
    ctx.set_source_rgb(0.08, 0.11, 0.20); ctx.rectangle(sx, iy - 10, sw, 76); ctx.fill()
    ctx.set_source_rgb(0.16, 0.21, 0.32); _rr(sx + 14, iy, sw - 74, 42, 21); ctx.fill()
    ctx.set_source_rgba(0.76, 0.84, 0.94, 0.55); ctx.set_font_size(14); ctx.move_to(sx + 30, iy + 26); ctx.show_text("Message...")
    send_x, send_y = sx + sw - 34, iy + 21
    ctx.set_source_rgb(*accent_rgb); ctx.arc(send_x, send_y, 19, 0, math.tau); ctx.fill()
    ctx.set_source_rgb(0.06, 0.10, 0.16)
    ctx.move_to(send_x - 6, send_y - 6); ctx.line_to(send_x + 8, send_y); ctx.line_to(send_x - 6, send_y + 6); ctx.line_to(send_x - 3, send_y); ctx.close_path(); ctx.fill()
    ctx.restore()

    # 5. Front fingertips wrapping left edge + natural right thumb near Send!
    ctx.set_source_rgb(*skin_rgb)
    for fy in (ph * 0.05, ph * 0.14, ph * 0.23):
        _rr(x0 - 16, fy, 30, 32, 14); ctx.fill()
    ctx.save(); ctx.translate(pw * 0.5 + 4, ph * 0.28); ctx.rotate(-0.46)
    ctx.set_source_rgba(0.03, 0.04, 0.08, 0.28); _rr(-58, -15, 86, 40, 19); ctx.fill()
    ctx.set_source_rgb(*skin_rgb); _rr(-60, -19, 86, 38, 19); ctx.fill()
    ctx.set_source_rgba(1.0, 0.94, 0.88, 0.38); _rr(-53, -11, 18, 20, 8); ctx.fill()
    ctx.restore()
    ctx.restore()

def draw_macro_hand_prop_insert(ctx, W: int, H: int, slide_u: float,
                                prop_rgb=(0.86, 0.25, 0.34), table_rgb=(0.28, 0.17, 0.13)):
    """Macro Cutaway #4: Top-down warm wood table close-up of a folder/letter sliding cleanly across center."""
    ctx.save()
    pat = cairo.RadialGradient(W * 0.5, H * 0.5, 40, W * 0.5, H * 0.5, H * 0.65)
    pat.add_color_stop_rgb(0.0, table_rgb[0] * 1.4, table_rgb[1] * 1.4, table_rgb[2] * 1.4)
    pat.add_color_stop_rgb(1.0, table_rgb[0] * 0.5, table_rgb[1] * 0.5, table_rgb[2] * 0.55)
    ctx.set_source(pat); ctx.rectangle(0, 0, W, H); ctx.fill()

    u = ease_anticipation_overshoot(slide_u, 0.8)
    fx = W * 0.5 + (1.0 - u) * 160.0
    fy = H * 0.52
    ctx.save(); ctx.translate(fx, fy); ctx.rotate(-0.06 * (1.0 - u))
    ctx.set_source_rgba(0.03, 0.02, 0.05, 0.42); ctx.rectangle(-148, -94, 308, 210); ctx.fill()
    ctx.set_source_rgb(*prop_rgb); ctx.rectangle(-155, -105, 310, 210); ctx.fill()
    ctx.set_source_rgb(0.96, 0.96, 0.98); ctx.rectangle(-138, -88, 276, 176); ctx.fill()
    ctx.set_source_rgb(*prop_rgb); ctx.rectangle(-155, -75, 310, 180); ctx.fill()
    ctx.restore()
    ctx.restore()


# =============================================================================
# v14.12 DYNAMIC CAMERA RIG (WORLD-TO-SCREEN BUBBLE TRACKING + SHAKE + BREATH)
# =============================================================================

class CameraRig:
    """
    Reusable Cinema Camera Rig with 12-principles fluid keyframes, impact screen-shake,
    subtle handheld breath, and exact world_to_screen() projection so speech bubbles
    automatically lock above moving/zoomed speakers with ZERO manual coordinate guessing!
    """
    def __init__(self, W: int = 720, H: int = 1280, pivot_y_frac: float = 0.52):
        self.W = W
        self.H = H
        self.pivot_y = H * pivot_y_frac
        self.zoom_keys = [(0.0, 1.0)]
        self.fx_keys = [(0.0, W * 0.5)]
        self.fy_keys = [(0.0, H * 0.58)]
        self.tilt_keys = [(0.0, 0.0)]
        self.shakes = []  # (t0, amp_px, dur_s)
        self.breath_amp = 0.0

    def set_keyframes(self, zoom_keys=None, fx_keys=None, fy_keys=None, tilt_keys=None, breath_amp: float = 1.8):
        if zoom_keys: self.zoom_keys = zoom_keys
        if fx_keys:   self.fx_keys = fx_keys
        if fy_keys:   self.fy_keys = fy_keys
        if tilt_keys: self.tilt_keys = tilt_keys
        self.breath_amp = breath_amp
        return self

    def add_shake(self, t0: float, amp_px: float = 9.0, dur_s: float = 0.35):
        self.shakes.append((t0, amp_px, dur_s))
        return self

    def eval(self, t: float) -> dict:
        z = solve_fluid_pose(self.zoom_keys, t, overshoot=0.06)
        fx = solve_fluid_pose(self.fx_keys, t, overshoot=0.05)
        fy = solve_fluid_pose(self.fy_keys, t, overshoot=0.05)
        tilt = solve_fluid_pose(self.tilt_keys, t, overshoot=0.05)
        sx = math.sin(t * 1.15) * self.breath_amp
        sy = math.cos(t * 0.87) * self.breath_amp * 0.75
        for t0, amp, dur in self.shakes:
            dt = t - t0
            if 0.0 <= dt <= dur:
                dec = math.exp(-dt * 10.5)
                sx += math.sin(dt * 70.0) * amp * dec
                sy += math.cos(dt * 62.0) * amp * dec
        return {"zoom": z, "fx": fx, "fy": fy, "tilt": tilt, "sx": sx, "sy": sy}

    def apply(self, ctx, t: float):
        st = self.eval(t)
        ctx.translate(self.W * 0.5 + st["sx"], self.pivot_y + st["sy"])
        ctx.rotate(math.radians(st["tilt"]))
        ctx.scale(st["zoom"], st["zoom"])
        ctx.translate(-st["fx"], -st["fy"])
        return st

    def world_to_screen(self, wx: float, wy: float, t: float) -> tuple[float, float]:
        """Projects any world coordinate (e.g., speaker head_top) to exact screen-space (sx, sy)!"""
        st = self.eval(t)
        dx = (wx - st["fx"]) * st["zoom"]
        dy = (wy - st["fy"]) * st["zoom"]
        rad = math.radians(st["tilt"])
        rx = dx * math.cos(rad) - dy * math.sin(rad)
        ry = dx * math.sin(rad) + dy * math.cos(rad)
        return self.W * 0.5 + st["sx"] + rx, self.pivot_y + st["sy"] + ry


# =============================================================================
# v14.12 4-TYPE CINEMA TRANSITIONS LIBRARY + AUTO-FIT CLEAN COVER GENERATOR
# =============================================================================

def transition_warm_light_leak(img_a: np.ndarray, img_b: np.ndarray, u: float,
                               leak_rgb=(255, 215, 130)) -> np.ndarray:
    u = max(0.0, min(1.0, float(u)))
    eu = u * u * (3.0 - 2.0 * u)
    base = img_a.astype(np.float32) * (1.0 - eu) + img_b.astype(np.float32) * eu
    g = (math.sin(u * math.pi) ** 1.6) * 0.42
    leak = np.array(leak_rgb, dtype=np.float32).reshape((1, 1, 3))
    return np.clip(base + leak * g, 0, 255).astype(np.uint8)


def transition_whip_pan(img_a: np.ndarray, img_b: np.ndarray, u: float, direction: int = 1) -> np.ndarray:
    """True horizontal directional motion-blur whip-pan sweep between two scenes."""
    import cv2
    u = max(0.0, min(1.0, float(u)))
    H, W = img_a.shape[:2]
    eu = u * u * (3.0 - 2.0 * u)
    shift = int(round(eu * W)) * (1 if direction >= 0 else -1)
    canvas = np.zeros_like(img_a)
    if direction >= 0:
        if W - shift > 0: canvas[:, : W - shift] = img_a[:, shift:]
        if shift > 0:     canvas[:, W - shift :] = img_b[:, :shift]
    else:
        s = abs(shift)
        if s > 0:     canvas[:, :s] = img_b[:, W - s :]
        if W - s > 0: canvas[:, s:] = img_a[:, : W - s]
    blur_k = int(1 + round(math.sin(u * math.pi) * 28)) | 1
    if blur_k >= 3:
        kern = np.zeros((1, blur_k), dtype=np.float32)
        kern[0, :] = 1.0 / blur_k
        canvas = cv2.filter2D(canvas, -1, kern)
    return canvas


def transition_iris_wipe(img_a: np.ndarray, img_b: np.ndarray, u: float,
                         cx: int = 360, cy: int = 640, rim_rgb=(56, 241, 190)) -> np.ndarray:
    """Crisp Kurzgesagt geometric circular iris wipe with luminous ring edge."""
    u = max(0.0, min(1.0, float(u)))
    eu = u * u * (3.0 - 2.0 * u)
    H, W = img_a.shape[:2]
    max_r = math.hypot(max(cx, W - cx), max(cy, H - cy))
    r = eu * max_r
    yy, xx = np.ogrid[:H, :W]
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    mask = np.clip((r - dist) / 4.0 + 0.5, 0.0, 1.0)[:, :, None]
    out = img_a.astype(np.float32) * (1.0 - mask) + img_b.astype(np.float32) * mask
    ring = np.exp(-((dist - r) / 5.0) ** 2)[:, :, None] * math.sin(u * math.pi) * 0.75
    out = out + np.array(rim_rgb, dtype=np.float32).reshape((1, 1, 3)) * ring
    return np.clip(out, 0, 255).astype(np.uint8)


def transition_rewind_tape(img_a: np.ndarray, img_b: np.ndarray, u: float,
                           t_from: int = 14, t_to: int = 1) -> np.ndarray:
    """Muted-proof << REWIND tape sweep with horizontal scan-lines and live timecode badge."""
    import cv2
    u = max(0.0, min(1.0, float(u)))
    base = (img_a.astype(np.float32) * (1.0 - u) + img_b.astype(np.float32) * u)
    H, W = base.shape[:2]
    env = math.sin(u * math.pi)
    # Horizontal scanlines
    rows = (np.arange(H) + int(u * 180)) % 14 < 3
    base[rows] = np.clip(base[rows] + 38.0 * env, 0, 255)
    out = base.astype(np.uint8)
    tc = int(round(t_from + (t_to - t_from) * u))
    lbl = f"<< REWIND 00:{tc:02d}"
    cv2.rectangle(out, (W // 2 - 145, 76), (W // 2 + 145, 118), (12, 16, 36), -1)
    cv2.rectangle(out, (W // 2 - 145, 76), (W // 2 + 145, 118), (255, 214, 108), 2)
    cv2.putText(out, lbl, (W // 2 - 122, 105), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (250, 252, 255), 2, cv2.LINE_AA)
    return out


def draw_atmospheric_spotlight(
    ctx: cairo.Context,
    W: int,
    H: int,
    cx: float,
    cy: float,
    radius: float = 340.0,
    tint_rgb: tuple[float, float, float] = (1.0, 0.88, 0.62),
    strength: float = 0.22,
):
    """v16.7.0 Global emotional lighting pool: gently dims periphery and warms the focal character/beat."""
    s = max(0.0, min(0.65, float(strength)))
    if s <= 0.005:
        return
    ctx.save()
    # Soft peripheral dim ring outside focal subject
    dim = cairo.RadialGradient(cx, cy, radius * 0.42, cx, cy, max(W, H) * 0.78)
    dim.add_color_stop_rgba(0.0, 0.03, 0.05, 0.12, 0.0)
    dim.add_color_stop_rgba(1.0, 0.02, 0.03, 0.09, s * 1.15)
    ctx.set_source(dim)
    ctx.rectangle(0, 0, W, H)
    ctx.fill()
    # Warm key highlight bloom on subject
    tr, tg, tb = tint_rgb
    gl = cairo.RadialGradient(cx, cy, 12.0, cx, cy, radius)
    gl.add_color_stop_rgba(0.0, tr, tg, tb, s * 0.55)
    gl.add_color_stop_rgba(1.0, tr, tg, tb, 0.0)
    ctx.set_source(gl)
    ctx.arc(cx, cy, radius, 0, math.tau)
    ctx.fill()
    ctx.restore()


def render_clean_cover(
    frame_rgb: np.ndarray,
    title: str,
    subtitle: str,
    out_jpg: str,
    accent_rgb=(1.0, 0.84, 0.46),
    y_center: float = 212.0,
    eyebrow: str = "PYXISLEARN  •  SHORT FILM",
):
    """
    v16.7.0 Reels / Shorts Magazine-Grade Editorial Poster Cover (NO dated neon boxes!):
    - Soft cinematic top gradient scrim so artwork breathes naturally
    - Frosted-glass mini-pill eyebrow tag
    - Bold 2-line hero editorial typography with warm gold accent on the punch word & layered soft drop shadow
    - Centered cleanly inside the 4:5 Instagram Reels / TikTok profile grid safe zone
    """
    import cv2
    H, W = frame_rgb.shape[:2]
    bgra = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2BGRA)
    surf = cairo.ImageSurface.create_for_data(bgra, cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    disp = resolve_brand_font("display")
    ar, ag, ab = accent_rgb

    def _rrect(x, y, w, h, r):
        r = min(r, w * 0.5, h * 0.5)
        ctx.new_sub_path()
        ctx.arc(x + w - r, y + r, r, -math.pi * 0.5, 0)
        ctx.arc(x + w - r, y + h - r, r, 0, math.pi * 0.5)
        ctx.arc(x + r, y + h - r, r, math.pi * 0.5, math.pi)
        ctx.arc(x + r, y + r, r, math.pi, math.pi * 1.5)
        ctx.close_path()

    # 1. Soft cinematic top scrim (no boxed border; lets sky/sunshine breathe)
    scrim = cairo.LinearGradient(0, 0, 0, H * 0.46)
    scrim.add_color_stop_rgba(0.0, 0.04, 0.06, 0.14, 0.72)
    scrim.add_color_stop_rgba(0.62, 0.05, 0.07, 0.16, 0.36)
    scrim.add_color_stop_rgba(1.0, 0.05, 0.07, 0.16, 0.0)
    ctx.set_source(scrim)
    ctx.rectangle(0, 0, W, H * 0.46)
    ctx.fill()

    # Subtle bottom gradient so watermark pops cleanly on Reels grid
    bscrim = cairo.LinearGradient(0, H * 0.86, 0, H)
    bscrim.add_color_stop_rgba(0.0, 0.03, 0.04, 0.10, 0.0)
    bscrim.add_color_stop_rgba(1.0, 0.03, 0.04, 0.10, 0.48)
    ctx.set_source(bscrim)
    ctx.rectangle(0, H * 0.86, W, H * 0.14)
    ctx.fill()

    # 2. Frosted-glass mini-pill eyebrow tag
    ctx.select_font_face(disp, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(13.5)
    eb = eyebrow.upper()
    eb_ext = ctx.text_extents(eb)
    pw, ph = eb_ext.width + 38.0, 30.0
    px, py = (W - pw) * 0.5, y_center - 118.0
    ctx.set_source_rgba(0.08, 0.11, 0.22, 0.62)
    _rrect(px, py, pw, ph, 15.0); ctx.fill()
    ctx.set_source_rgba(ar, ag, ab, 0.58); ctx.set_line_width(1.4)
    _rrect(px, py, pw, ph, 15.0); ctx.stroke()
    ctx.set_source_rgba(ar, ag, ab, 0.96)
    ctx.move_to(W * 0.5 - eb_ext.width * 0.5 - eb_ext.x_bearing, py + 20.0)
    ctx.show_text(eb)

    # 3. Bold 2-line Hero Editorial Title (splits neatly for poster impact)
    words = title.strip().upper().split()
    if len(words) >= 3:
        mid = len(words) // 2
        lines_t = [" ".join(words[:mid]), " ".join(words[mid:])]
    elif len(words) == 2:
        lines_t = [words[0], words[1]]
    else:
        lines_t = [title.strip().upper()]

    # Auto-fit font size up to 54pt
    fsize = 54.0 if len(lines_t) == 2 else 50.0
    while fsize > 32.0:
        ctx.set_font_size(fsize)
        if max(ctx.text_extents(ln).width for ln in lines_t) <= W - 88.0:
            break
        fsize -= 2.0

    line_h = fsize * 1.12
    base_y = y_center - (line_h * 0.35 if len(lines_t) == 2 else -12.0)

    for idx, ln in enumerate(lines_t):
        ctx.set_font_size(fsize)
        ext = ctx.text_extents(ln)
        tx = W * 0.5 - ext.width * 0.5 - ext.x_bearing
        ty = base_y + idx * line_h
        # Layered soft shadow (crisp legibility without chunky cartoon outlines)
        for dy, sa in [(5.0, 0.34), (2.5, 0.45)]:
            ctx.set_source_rgba(0.03, 0.04, 0.10, sa)
            ctx.move_to(tx, ty + dy); ctx.show_text(ln)
        # Second/punch line gets warm golden accent; first line crisp pure ivory
        if idx == len(lines_t) - 1 and len(lines_t) > 1:
            ctx.set_source_rgb(ar, ag, ab)
        else:
            ctx.set_source_rgb(0.99, 0.99, 1.0)
        ctx.move_to(tx, ty); ctx.show_text(ln)

    # 4. Subtle hairline accent divider + clean subtitle tagline
    div_y = base_y + len(lines_t) * line_h - fsize * 0.55 + 14.0
    ctx.set_source_rgba(ar, ag, ab, 0.65); ctx.set_line_width(2.0)
    ctx.move_to(W * 0.5 - 38.0, div_y); ctx.line_to(W * 0.5 + 38.0, div_y); ctx.stroke()

    sub_clean = subtitle.replace("• @pyxislearn", "").replace("@pyxislearn", "").strip(" •|-")
    if sub_clean:
        ctx.set_font_size(19.5)
        se = ctx.text_extents(sub_clean)
        sx = W * 0.5 - se.width * 0.5 - se.x_bearing
        sy = div_y + 30.0
        ctx.set_source_rgba(0.03, 0.04, 0.10, 0.48)
        ctx.move_to(sx, sy + 2.0); ctx.show_text(sub_clean)
        ctx.set_source_rgba(0.95, 0.97, 1.0, 0.92)
        ctx.move_to(sx, sy); ctx.show_text(sub_clean)

    surf.flush()
    cv2.imwrite(out_jpg, cv2.cvtColor(bgra, cv2.COLOR_BGRA2BGR), [int(cv2.IMWRITE_JPEG_QUALITY), 95])
    return out_jpg


# =============================================================================
# v14.14 ANTI-REPEAT EPISODE VARIETY GUARD (ZERO TEMPLATE FEEL ACROSS EPISODES!)
# =============================================================================

class EpisodeVarietyGuard:
    """
    Prevents consecutive episodes from repeating the same visual kit (tree, chair, table, window, light, cutaway, transition).
    Can check any proposed episode design dict against recent episode records and suggest fresh unused variants!
    """
    DEFAULT_POOLS = {
        "tree":       ("oak", "pine", "cypress", "sakura", "palm"),
        "seat":       ("cafe_wood", "park_bench", "office_swivel", "cozy_armchair", "bar_stool"),
        "table":      ("cafe_pedestal", "office_desk", "dining_long", "diner_counter"),
        "window":     ("cafe_grid", "arched", "office_panorama", "round_porthole"),
        "light":      ("festoon_bulbs", "paper_lanterns", "modern_pendants", "street_globes"),
        "cutaway":    ("coffee_ripple", "clock_tick", "phone_ping", "hand_prop"),
        "transition": ("whip_pan", "iris_wipe", "rewind_tape", "warm_light_leak"),
    }

    @classmethod
    def audit_against_recent(cls, proposed: dict, recent_episodes: list[dict]) -> dict:
        last = recent_episodes[-1] if recent_episodes else {}
        repeats, suggestions = [], {}
        for k, val in proposed.items():
            if k in last and last[k] == val:
                repeats.append(f"{k}={val} (repeated from previous episode)")
                pool = cls.DEFAULT_POOLS.get(k, ())
                used = {ep.get(k) for ep in recent_episodes[-3:]}
                fresh = [opt for opt in pool if opt not in used] or [opt for opt in pool if opt != val]
                if fresh:
                    suggestions[k] = fresh[0]
        return {"fresh_ok": len(repeats) == 0, "repeats": repeats, "suggestions": suggestions}


# =============================================================================
# v14.16 REAL-LIFE HUMAN ACTING & LIVING WORLD ENGINE
# 24 Postures (+ blend_postures), 12 Secondary Accessories, OTS Framing,
# 12 Background Life Modes & World-Space Foreground Parallax
# =============================================================================
POSTURE_PRESETS = {
    "relaxed_sit":      {"lean_deg":  0.0, "exhale_drop": 0.0, "arm_angles": (1.28, -0.78, 1.35, -0.82)},
    "lean_in_empathy":  {"lean_deg":  5.2, "exhale_drop": 0.0, "arm_angles": (1.16, -0.70, 0.68, -0.62)},
    "defensive_recoil": {"lean_deg": -6.5, "exhale_drop": 1.0, "arm_angles": (1.34, -0.76, 1.40, -0.80)},
    "lean_on_railing":  {"lean_deg":  6.0, "exhale_drop": 1.5, "arm_angles": (1.05, -0.55, 0.92, -0.48)},
    "slumped_tired":    {"lean_deg":  7.5, "exhale_drop": 4.2, "arm_angles": (1.42, -0.45, 1.46, -0.48)},
    "confident_stand":  {"lean_deg": -1.5, "exhale_drop": 0.0, "arm_angles": (1.38, -0.22, 1.44, -0.25)},
    "walking_casual":   {"lean_deg":  1.5, "exhale_drop": 0.0, "arm_angles": None},
    "walking_hurried":  {"lean_deg":  5.5, "exhale_drop": 0.0, "arm_angles": None},
    "paused_breathe":   {"lean_deg": -1.5, "exhale_drop": 2.4, "arm_angles": (1.50, -0.26, 1.58, -0.22)},
    "celebrate_relief": {"lean_deg": -2.5, "exhale_drop": 0.0, "arm_angles": (-0.85, -0.75, -2.28, 0.72)},
    "thinking_chin":    {"lean_deg":  2.0, "exhale_drop": 0.5, "arm_angles": (1.36, -0.35, 0.45, -1.35)},
    "scrolling_phone":  {"lean_deg":  6.8, "exhale_drop": 1.2, "arm_angles": (1.08, -0.95, 1.02, -0.92)},
    "shy_hunch":        {"lean_deg":  4.2, "exhale_drop": 2.6, "arm_angles": (1.46, -0.40, 1.50, -0.42)},
    "proud_hands_hips": {"lean_deg": -2.8, "exhale_drop": 0.0, "arm_angles": (1.05, -1.15, 1.10, -1.10)},
    "apologetic_bow":   {"lean_deg": 11.5, "exhale_drop": 2.0, "arm_angles": (1.45, -0.18, 1.48, -0.18)},
    "curious_tilt":     {"lean_deg":  3.6, "exhale_drop": 0.0, "arm_angles": (1.32, -0.50, 1.24, -0.62)},
    "impatient_tap":    {"lean_deg": -1.2, "exhale_drop": 0.0, "arm_angles": (1.22, -1.05, 1.26, -1.02)},
    "comforting_lean":  {"lean_deg":  4.6, "exhale_drop": 0.8, "arm_angles": (1.12, -0.58, 0.72, -0.45)},
    "carrying_heavy":   {"lean_deg": -3.4, "exhale_drop": 3.0, "arm_angles": (1.28, -0.88, 1.22, -0.85)},
    "waiting_bored":    {"lean_deg": -2.0, "exhale_drop": 2.4, "arm_angles": (1.48, -0.25, 1.52, -0.22)},
    "focused_typing":   {"lean_deg":  5.8, "exhale_drop": 0.6, "arm_angles": (1.02, -0.92, 0.98, -0.90)},
    "staring_horizon":  {"lean_deg": -0.8, "exhale_drop": 1.2, "arm_angles": (1.42, -0.28, 1.44, -0.30)},
    "laughing_back":    {"lean_deg": -5.4, "exhale_drop": 0.0, "arm_angles": (1.18, -0.82, 0.88, -0.96)},
    "shielding_rain":   {"lean_deg":  4.0, "exhale_drop": 1.4, "arm_angles": (-0.65, -0.95, 1.28, -0.65)},
}


def blend_postures(posture_a: str, posture_b: str, alpha: float) -> dict:
    """Smoothly interpolates between any two POSTURE_PRESETS (infinite expressive transitions)."""
    u = max(0.0, min(1.0, float(alpha)))
    pa = POSTURE_PRESETS.get(posture_a, POSTURE_PRESETS["confident_stand"])
    pb = POSTURE_PRESETS.get(posture_b, POSTURE_PRESETS["confident_stand"])
    aa, ab = pa["arm_angles"], pb["arm_angles"]
    arms = tuple(aa[i] * (1.0 - u) + ab[i] * u for i in range(4)) if (aa and ab) else (ab if u > 0.5 else aa)
    return {
        "lean_deg": pa["lean_deg"] * (1.0 - u) + pb["lean_deg"] * u,
        "exhale_drop": pa["exhale_drop"] * (1.0 - u) + pb["exhale_drop"] * u,
        "arm_angles": arms,
    }


ACCESSORY_KINDS = (
    "scarf", "backpack", "tote_bag", "umbrella", "headphones", "necktie",
    "coffee_cup_carry", "briefcase", "baseball_cap", "messenger_bag",
    "hoodie_drawstrings", "shopping_bag",
    "camera_strap", "beanie_knit", "bouquet_flowers", "glasses_round",
)


def render_lit_actor(base_surf, W: int, H: int, draw_fn, key_rgb=(1.0, 0.88, 0.62),
                     shadow_rgb=(0.08, 0.10, 0.20), light_dir: float = 0.65, zoom: float = 1.0,
                     rim: float = 0.52, shade: float = 0.11, glow: float = 0.03):
    """
    v14.17 Global Rim-Light & Cel-Shade Actor Compositor:
    Renders any character (+ accessories) onto an offscreen ARGB layer and composites
    with cinema_look.composite_lit so actors ALWAYS have luminous Kurzgesagt rim-light!
    """
    import cinema_look as cl
    actor_surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    actx = cairo.Context(actor_surf)
    draw_fn(actx)
    cl.composite_lit(base_surf, actor_surf, key_rgb, shadow_rgb, light_dir, zoom, rim=rim, shade=shade, glow=glow)


def _cse_rrect(ctx, x, y, w, h, r):
    r = min(r, w * 0.5, h * 0.5)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -math.pi / 2, 0); ctx.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    ctx.arc(x + r, y + h - r, r, math.pi / 2, math.pi); ctx.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    ctx.close_path()


def draw_secondary_accessory(ctx, anchors: dict, scale: float, facing: int = 1, t: float = 0.0,
                             vel_x: float = 0.0, kind: str = "scarf", col=(0.94, 0.36, 0.44)):
    """v14.17 4-Layer Kurzgesagt Craft Accessories (2-tone shading, bevel highlights, anatomic fit)."""
    ctx.save()
    sway = math.sin(t * 3.0) * 3.5 * scale + (-facing * min(10.0, abs(vel_x) * 0.09) * scale)
    cx, cy = anchors["chest_x"], anchors["chest_y"]
    hx, hy = anchors["hand_front_x"], anchors["hand_front_y"]
    head_x, head_y = anchors.get("head_x", cx), anchors.get("head_y", cy - 44 * scale)
    dark_col = (col[0] * 0.72, col[1] * 0.72, col[2] * 0.76)
    hi_col = (min(1.0, col[0] + 0.16), min(1.0, col[1] + 0.16), min(1.0, col[2] + 0.16))

    if kind == "scarf":
        nx, ny = cx, cy - 16 * scale
        # Soft trailing knit tail
        ctx.set_source_rgb(*dark_col)
        ctx.move_to(nx - facing * 8 * scale, ny + 2 * scale)
        ctx.curve_to(nx - facing * 22 * scale + sway * 0.5, ny + 14 * scale, nx - facing * 28 * scale + sway, ny + 30 * scale, nx - facing * 22 * scale + sway * 1.1, ny + 40 * scale)
        ctx.line_to(nx - facing * 11 * scale + sway * 1.1, ny + 38 * scale)
        ctx.curve_to(nx - facing * 15 * scale + sway * 0.6, ny + 24 * scale, nx - facing * 12 * scale, ny + 12 * scale, nx - facing * 2 * scale, ny + 4 * scale)
        ctx.close_path(); ctx.fill()
        # Cozy rounded collar wrap + knit highlight
        ctx.set_source_rgb(*col)
        _cse_rrect(ctx, nx - 16 * scale, ny - 6 * scale, 32 * scale, 13 * scale, 6 * scale); ctx.fill()
        ctx.set_source_rgba(*hi_col, 0.55)
        _cse_rrect(ctx, nx - 12 * scale, ny - 4 * scale, 24 * scale, 4 * scale, 2 * scale); ctx.fill()
    elif kind == "backpack":
        bx, by = cx - facing * 24 * scale, cy - 2 * scale
        w, h = 24 * scale, 38 * scale
        x0, y0 = bx - w * 0.5, by - h * 0.45
        ctx.set_source_rgb(*dark_col); _cse_rrect(ctx, x0, y0, w, h, 9 * scale); ctx.fill()
        ctx.set_source_rgb(*col); _cse_rrect(ctx, x0 + 2 * scale, y0 + 2 * scale, w - 4 * scale, h * 0.58, 7 * scale); ctx.fill()
        ctx.set_source_rgba(*hi_col, 0.48); _cse_rrect(ctx, x0 + 4 * scale, y0 + h * 0.56, w - 8 * scale, 11 * scale, 4 * scale); ctx.fill()
        ctx.set_source_rgba(1.0, 0.96, 0.86, 0.65); ctx.rectangle(x0 + 6 * scale, y0 + h * 0.58, w - 12 * scale, 2.2 * scale); ctx.fill()
    elif kind == "tote_bag":
        ctx.set_source_rgb(*dark_col); ctx.set_line_width(3.2 * scale)
        ctx.arc(hx, hy + 8 * scale, 8 * scale, math.pi, math.tau); ctx.stroke()
        # Tapered canvas tote with 2-tone gusset fold
        ctx.set_source_rgb(*col)
        ctx.move_to(hx - 12 * scale, hy + 8 * scale); ctx.line_to(hx + 12 * scale, hy + 8 * scale)
        ctx.line_to(hx + 15 * scale + sway * 0.18, hy + 34 * scale); ctx.line_to(hx - 15 * scale + sway * 0.18, hy + 34 * scale)
        ctx.close_path(); ctx.fill()
        ctx.set_source_rgb(*dark_col)
        ctx.move_to(hx + 4 * scale, hy + 8 * scale); ctx.line_to(hx + 12 * scale, hy + 8 * scale)
        ctx.line_to(hx + 15 * scale + sway * 0.18, hy + 34 * scale); ctx.line_to(hx + 6 * scale + sway * 0.18, hy + 34 * scale)
        ctx.close_path(); ctx.fill()
    elif kind == "umbrella":
        ux = hx + facing * 4 * scale; top_y = head_y - 46 * scale
        ctx.set_source_rgb(0.18, 0.20, 0.28); ctx.set_line_width(3.0 * scale); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(hx, hy + 10 * scale); ctx.line_to(ux, top_y - 6 * scale); ctx.stroke()
        # Curved wooden J-handle
        ctx.set_source_rgb(0.54, 0.34, 0.20); ctx.set_line_width(3.6 * scale)
        ctx.arc(hx - facing * 4 * scale, hy + 10 * scale, 4.5 * scale, 0, math.pi); ctx.stroke()
        # Scalloped 3-panel dome canopy
        ctx.set_source_rgb(*dark_col); ctx.arc(ux, top_y + 16 * scale, 48 * scale, math.pi, math.tau); ctx.close_path(); ctx.fill()
        ctx.set_source_rgb(*col)
        ctx.save(); ctx.translate(ux, top_y + 16 * scale); ctx.scale(0.68, 1.0); ctx.arc(0, 0, 48 * scale, math.pi, math.tau); ctx.close_path(); ctx.fill(); ctx.restore()
        ctx.set_source_rgba(*hi_col, 0.38)
        ctx.save(); ctx.translate(ux, top_y + 16 * scale); ctx.scale(0.32, 1.0); ctx.arc(0, 0, 48 * scale, math.pi, math.tau); ctx.close_path(); ctx.fill(); ctx.restore()
    elif kind == "headphones":
        # Cushioned studio headphones resting properly around neck/ear (NEVER slicing forehead!)
        nx, ny = cx, cy - 15 * scale
        ctx.set_source_rgb(*dark_col); ctx.set_line_width(5.0 * scale); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.arc(nx, ny - 2 * scale, 15 * scale, 0.15, math.pi - 0.15); ctx.stroke()
        for dx in (-11, 11):
            ctx.set_source_rgb(*col); _cse_rrect(ctx, nx + dx * scale - 5 * scale, ny - 5 * scale, 10 * scale, 14 * scale, 5 * scale); ctx.fill()
            ctx.set_source_rgba(*hi_col, 0.65); ctx.arc(nx + dx * scale, ny + 1 * scale, 2.8 * scale, 0, math.tau); ctx.fill()
    elif kind == "necktie":
        # v15.0 Centered vertical collar tie (never skews sideways off shirt!)
        tx_c = cx + facing * 5.5 * scale
        ctx.set_source_rgb(*dark_col)
        _cse_rrect(ctx, tx_c - 3.2 * scale, cy - 14 * scale, 6.4 * scale, 5.5 * scale, 2.0 * scale); ctx.fill()
        ctx.set_source_rgb(*col)
        ctx.move_to(tx_c - 2.2 * scale, cy - 9 * scale)
        ctx.line_to(tx_c + 2.2 * scale, cy - 9 * scale)
        ctx.line_to(tx_c + 4.4 * scale + sway * 0.12, cy + 16 * scale)
        ctx.line_to(tx_c + sway * 0.12, cy + 22 * scale)
        ctx.line_to(tx_c - 4.4 * scale + sway * 0.12, cy + 16 * scale); ctx.close_path(); ctx.fill()
    elif kind == "coffee_cup_carry":
        ctx.set_source_rgb(0.95, 0.94, 0.90)
        ctx.move_to(hx - 6.5 * scale, hy - 14 * scale); ctx.line_to(hx + 6.5 * scale, hy - 14 * scale)
        ctx.line_to(hx + 4.8 * scale, hy + 5 * scale); ctx.line_to(hx - 4.8 * scale, hy + 5 * scale); ctx.close_path(); ctx.fill()
        ctx.set_source_rgb(*col); ctx.rectangle(hx - 5.8 * scale, hy - 7 * scale, 11.6 * scale, 6.5 * scale); ctx.fill()
        ctx.set_source_rgb(0.98, 0.98, 1.0); _cse_rrect(ctx, hx - 7.5 * scale, hy - 17 * scale, 15 * scale, 3.8 * scale, 1.8 * scale); ctx.fill()
    elif kind == "briefcase":
        bx, by = hx + sway * 0.12, hy + 6 * scale
        ctx.set_source_rgb(*dark_col); ctx.set_line_width(2.8 * scale)
        ctx.arc(bx, by, 6 * scale, math.pi, math.tau); ctx.stroke()
        ctx.set_source_rgb(*col); _cse_rrect(ctx, bx - 17 * scale, by, 34 * scale, 23 * scale, 5 * scale); ctx.fill()
        ctx.set_source_rgb(*dark_col); _cse_rrect(ctx, bx - 17 * scale, by, 34 * scale, 8 * scale, 4 * scale); ctx.fill()
        ctx.set_source_rgb(0.98, 0.84, 0.42)
        ctx.rectangle(bx - 8 * scale, by + 6 * scale, 4 * scale, 4 * scale)
        ctx.rectangle(bx + 4 * scale, by + 6 * scale, 4 * scale, 4 * scale); ctx.fill()
    elif kind == "baseball_cap":
        # Fitted low-profile cap hugging top of head naturally
        ctx.set_source_rgb(*col)
        ctx.save(); ctx.translate(head_x, head_y - 11 * scale); ctx.scale(1.0, 0.72)
        ctx.arc(0, 0, 22 * scale, math.pi, math.tau); ctx.close_path(); ctx.fill(); ctx.restore()
        ctx.set_source_rgb(*dark_col)
        _cse_rrect(ctx, head_x - (4 if facing > 0 else 28) * scale, head_y - 13 * scale, 32 * scale, 5.2 * scale, 2.5 * scale); ctx.fill()
    elif kind == "messenger_bag":
        ctx.set_source_rgb(*dark_col); ctx.set_line_width(4.0 * scale)
        ctx.move_to(cx + facing * 10 * scale, cy - 14 * scale); ctx.line_to(cx - facing * 12 * scale, cy + 16 * scale); ctx.stroke()
        bx, by = cx - facing * 16 * scale, cy + 12 * scale
        ctx.set_source_rgb(*col); _cse_rrect(ctx, bx - 12 * scale, by, 24 * scale, 18 * scale, 5 * scale); ctx.fill()
        ctx.set_source_rgb(*dark_col); _cse_rrect(ctx, bx - 12 * scale, by, 24 * scale, 7 * scale, 4 * scale); ctx.fill()
    elif kind == "hoodie_drawstrings":
        ctx.set_source_rgb(0.95, 0.96, 0.98); ctx.set_line_width(2.2 * scale); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for dx in (-3, 5):
            ctx.move_to(cx + facing * dx * scale, cy - 12 * scale)
            ctx.line_to(cx + facing * dx * scale + sway * 0.3, cy + 10 * scale); ctx.stroke()
    elif kind == "camera_strap":
        # Vintage rangefinder camera hanging cleanly across chest
        ctx.set_source_rgb(0.20, 0.16, 0.14); ctx.set_line_width(3.0 * scale)
        ctx.move_to(cx - 8 * scale, cy - 16 * scale); ctx.line_to(cx + facing * 6 * scale, cy + 4 * scale)
        ctx.move_to(cx + 10 * scale, cy - 16 * scale); ctx.line_to(cx + facing * 6 * scale, cy + 4 * scale); ctx.stroke()
        kx, ky = cx + facing * 6 * scale, cy + 8 * scale
        ctx.set_source_rgb(0.18, 0.20, 0.26); _cse_rrect(ctx, kx - 12 * scale, ky - 7 * scale, 24 * scale, 15 * scale, 3 * scale); ctx.fill()
        ctx.set_source_rgb(0.76, 0.80, 0.86); _cse_rrect(ctx, kx - 12 * scale, ky - 9 * scale, 24 * scale, 4.5 * scale, 2 * scale); ctx.fill()
        ctx.set_source_rgb(0.32, 0.36, 0.44); ctx.arc(kx + facing * 2 * scale, ky + 1 * scale, 5.2 * scale, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(0.10, 0.14, 0.22); ctx.arc(kx + facing * 2 * scale, ky + 1 * scale, 3.0 * scale, 0, math.tau); ctx.fill()
    elif kind == "beanie_knit":
        ctx.set_source_rgb(*col)
        ctx.save(); ctx.translate(head_x, head_y - 12 * scale); ctx.scale(1.0, 0.86)
        ctx.arc(0, 0, 22 * scale, math.pi, math.tau); ctx.close_path(); ctx.fill(); ctx.restore()
        ctx.set_source_rgb(*dark_col); _cse_rrect(ctx, head_x - 23 * scale, head_y - 15 * scale, 46 * scale, 7 * scale, 3.5 * scale); ctx.fill()
    elif kind == "bouquet_flowers":
        # 4-Layer Shaded Flower Bouquet: green leaves + 2-tone kraft cone + satin ribbon + highlighted petals!
        for lx, ly in [(-11, -16), (11, -16), (-4, -24), (5, -23)]:
            ctx.set_source_rgb(0.16, 0.58, 0.42); ctx.arc(hx + lx * scale, hy + ly * scale, 5.2 * scale, 0, math.tau); ctx.fill()
        ctx.set_source_rgb(0.76, 0.60, 0.40)
        ctx.move_to(hx - 11 * scale, hy - 13 * scale); ctx.line_to(hx + 11 * scale, hy - 13 * scale)
        ctx.line_to(hx + 3 * scale, hy + 12 * scale); ctx.line_to(hx - 3 * scale, hy + 12 * scale); ctx.close_path(); ctx.fill()
        ctx.set_source_rgb(0.60, 0.44, 0.28)
        ctx.move_to(hx + 2 * scale, hy - 13 * scale); ctx.line_to(hx + 11 * scale, hy - 13 * scale)
        ctx.line_to(hx + 3 * scale, hy + 12 * scale); ctx.line_to(hx, hy + 12 * scale); ctx.close_path(); ctx.fill()
        ctx.set_source_rgb(0.92, 0.34, 0.44); ctx.rectangle(hx - 6 * scale, hy - 1 * scale, 12 * scale, 3.2 * scale); ctx.fill()
        for fx, fy, fc in [(-7, -18, (0.98, 0.44, 0.56)), (0, -22, (1.0, 0.84, 0.36)), (7, -17, (0.96, 0.66, 0.78))]:
            ctx.set_source_rgb(*fc); ctx.arc(hx + fx * scale, hy + fy * scale, 5.6 * scale, 0, math.tau); ctx.fill()
            ctx.set_source_rgba(1.0, 0.98, 0.90, 0.60); ctx.arc(hx + (fx - 1.5) * scale, hy + (fy - 1.5) * scale, 1.8 * scale, 0, math.tau); ctx.fill()
    elif kind == "glasses_round":
        ctx.set_source_rgb(0.18, 0.20, 0.28); ctx.set_line_width(2.0 * scale)
        ctx.arc(head_x + facing * 9 * scale, head_y + 1 * scale, 6.5 * scale, 0, math.tau); ctx.stroke()
    elif kind == "shopping_bag":
        ctx.set_source_rgb(0.92, 0.88, 0.82); ctx.set_line_width(2.4 * scale)
        ctx.arc(hx + sway * 0.15, hy + 8 * scale, 7 * scale, math.pi, math.tau); ctx.stroke()
        ctx.set_source_rgb(*col); _cse_rrect(ctx, hx - 13 * scale + sway * 0.2, hy + 8 * scale, 26 * scale, 29 * scale, 4 * scale); ctx.fill()
        ctx.set_source_rgb(*dark_col); ctx.rectangle(hx + 6 * scale + sway * 0.2, hy + 8 * scale, 7 * scale, 29 * scale); ctx.fill()
    ctx.restore()

def compute_ots_framing(speaker_x: float, speaker_y: float, listener_side: int = -1, zoom: float = 1.26) -> dict:
    """Computes clean Over-The-Shoulder (OTS) camera focus & near-edge foreground shoulder placement."""
    return {
        "zoom": zoom,
        "fx": speaker_x - listener_side * 55.0,
        "fy": speaker_y - 35.0,
        "fg_shoulder_x": (40.0 if listener_side < 0 else 680.0),
    }


BACKGROUND_LIFE_MODES = (
    "pedestrians", "traffic", "birds", "boats", "cyclists", "commuter_train",
    "cafe_patrons", "street_cats_dogs", "drifting_clouds", "distant_airplanes",
    "office_silhouettes", "park_joggers",
)


def draw_background_life(ctx, W: int, gy: float, cam_x: float, t: float, mode: str = "pedestrians"):
    """12 reusable real-life distant living-world layers so worlds never feel static or empty."""
    ctx.save()
    if mode == "birds":
        ctx.set_source_rgba(0.12, 0.20, 0.32, 0.72); ctx.set_line_width(2.6); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for i, (bx0, by0, bs) in enumerate([(140, 390, 13), (185, 372, 10), (490, 410, 12), (535, 395, 9)]):
            bx = (bx0 + t * (16 + i * 3)) % (W + 80) - 40
            fl = math.sin(t * 5.2 + i * 1.4) * 4.0
            ctx.move_to(bx - bs, by0 + fl); ctx.curve_to(bx - bs * 0.4, by0 - bs * 0.5, bx - bs * 0.2, by0 - bs * 0.3, bx, by0)
            ctx.curve_to(bx + bs * 0.2, by0 - bs * 0.3, bx + bs * 0.4, by0 - bs * 0.5, bx + bs, by0 + fl); ctx.stroke()
    elif mode == "traffic":
        for i in range(3):
            cx = ((i * 310 + t * (95 + i * 20) - cam_x * 0.5) % (W + 240)) - 120; cy = gy - 26
            ctx.set_source_rgba(0.08, 0.11, 0.20, 0.72)
            ctx.rectangle(cx - 34, cy - 16, 68, 18); ctx.rectangle(cx - 20, cy - 28, 38, 14); ctx.fill()
            ctx.set_source_rgba(1.0, 0.90, 0.56, 0.48); ctx.arc(cx + 34, cy - 8, 9, 0, math.tau); ctx.fill()
    elif mode == "boats":
        for i in range(2):
            bx = ((i * 380 + t * 14 - cam_x * 0.2) % (W + 180)) - 90; by = gy - 165
            ctx.set_source_rgba(0.95, 0.94, 0.90, 0.78)
            ctx.move_to(bx, by - 46); ctx.line_to(bx + 26, by - 8); ctx.line_to(bx, by - 8); ctx.close_path(); ctx.fill()
            ctx.set_source_rgba(0.14, 0.22, 0.34, 0.85)
            ctx.move_to(bx - 22, by - 6); ctx.line_to(bx + 28, by - 6); ctx.line_to(bx + 18, by + 6); ctx.line_to(bx - 14, by + 6); ctx.close_path(); ctx.fill()
    elif mode == "cyclists":
        ctx.set_source_rgba(0.10, 0.15, 0.24, 0.55); ctx.set_line_width(2.8)
        for i in range(2):
            cx = ((i * 420 + t * 72 - cam_x * 0.5) % (W + 180)) - 90; cy = gy - 14
            ctx.arc(cx - 16, cy, 12, 0, math.tau); ctx.stroke(); ctx.arc(cx + 16, cy, 12, 0, math.tau); ctx.stroke()
            ctx.arc(cx + 2, cy - 38, 7, 0, math.tau); ctx.fill(); ctx.rectangle(cx - 6, cy - 30, 14, 22); ctx.fill()
    elif mode == "commuter_train":
        # Elevated distant horizon viaduct (NEVER cuts across foreground actor waists!)
        ty = gy - 325
        ctx.set_source_rgba(0.10, 0.14, 0.24, 0.42); ctx.rectangle(0, ty + 30, W, 10); ctx.fill()
        tx = ((t * 120 - cam_x * 0.25) % (W + 640)) - 320
        ctx.set_source_rgba(0.12, 0.16, 0.28, 0.58); ctx.rectangle(tx, ty, 280, 30); ctx.fill()
        ctx.set_source_rgba(1.0, 0.90, 0.62, 0.62)
        for w in range(7):
            ctx.rectangle(tx + 14 + w * 38, ty + 7, 24, 13); ctx.fill()
    elif mode in ("cafe_patrons", "office_silhouettes"):
        ctx.set_source_rgba(0.10, 0.13, 0.22, 0.36)
        for i in range(3):
            px = 110 + i * 240; py = gy - 54
            ctx.arc(px, py - 24, 11, 0, math.tau); ctx.fill(); ctx.rectangle(px - 12, py - 12, 24, 34); ctx.fill()
    elif mode == "street_cats_dogs":
        ctx.set_source_rgba(0.12, 0.14, 0.22, 0.62)
        px = ((t * 22 - cam_x * 0.5) % (W + 100)) - 50; py = gy - 10
        ctx.arc(px + 10, py - 12, 6, 0, math.tau); ctx.fill(); ctx.rectangle(px - 10, py - 12, 20, 10); ctx.fill()
    elif mode == "drifting_clouds":
        ctx.set_source_rgba(1.0, 1.0, 1.0, 0.14)
        for i in range(4):
            cx = ((i * 230 + t * (9 + i * 2)) % (W + 220)) - 110; cy = 220 + (i % 3) * 72
            ctx.arc(cx, cy, 34, 0, math.tau); ctx.arc(cx + 28, cy + 6, 26, 0, math.tau); ctx.arc(cx - 26, cy + 8, 24, 0, math.tau); ctx.fill()
    elif mode == "distant_airplanes":
        px = ((t * 28) % (W + 180)) - 90; py = 240
        ctx.set_source_rgba(1.0, 1.0, 1.0, 0.28); ctx.set_line_width(2.0)
        ctx.move_to(px - 75, py + 8); ctx.line_to(px, py); ctx.stroke()
        ctx.set_source_rgba(0.95, 0.97, 1.0, 0.72); ctx.arc(px, py, 3.0, 0, math.tau); ctx.fill()
    elif mode == "park_joggers":
        ctx.set_source_rgba(0.10, 0.16, 0.26, 0.48)
        for i in range(3):
            px = ((i * 270 + t * 52 - cam_x * 0.45) % (W + 140)) - 70
            bob = abs(math.sin(t * 7.8 + i)) * 5.0
            ctx.arc(px, gy - 72 - bob, 8.5, 0, math.tau); ctx.fill(); ctx.rectangle(px - 7, gy - 62 - bob, 14, 34); ctx.fill()
    else:  # "pedestrians"
        ctx.set_source_rgba(0.10, 0.14, 0.24, 0.42)
        for i in range(4):
            px = ((i * 210 + t * (28 if i % 2 == 0 else -24) - cam_x * 0.45) % (W + 160)) - 80
            bob = abs(math.sin(t * 4.2 + i)) * 3.0
            ctx.arc(px, gy - 72 - bob, 9, 0, math.tau); ctx.fill(); ctx.rectangle(px - 8, gy - 62 - bob, 16, 36); ctx.fill()
    ctx.restore()


def draw_worldspace_foreground(ctx, W: int, H: int, cam_rig: CameraRig, t: float,
                               world_props: list[tuple[float, float, float]], parallax: float = 1.30,
                               col=(0.04, 0.05, 0.11)):
    """True World-Space Foreground Depth Layer (parallax > 1.25x): exits frame naturally on zoom."""
    ctx.save()
    st = cam_rig.eval(t)
    for wx, wy, rad in world_props:
        sx = W * 0.5 + (wx - st["fx"]) * st["zoom"] * parallax + st["sx"]
        sy = cam_rig.pivot_y + (wy - st["fy"]) * st["zoom"] * parallax + st["sy"]
        r = rad * st["zoom"]
        if sx + r < -20 or sx - r > W + 20 or sy + r < -20 or sy - r > H + 20:
            continue
        ctx.set_source_rgba(col[0], col[1], col[2], 0.82)
        ctx.arc(sx, sy, r, 0, math.tau); ctx.fill()
    ctx.restore()


# =============================================================================
# v14.18 10 EXPRESSIVE MICRO-ACTING VFX & LENS DEPTH COHESION (ZERO GRAIN!)
# =============================================================================
EMOTION_MICRO_FX = (
    "sweat_drop", "heart_warmth", "thought_dots", "spark_realization", "stress_zigzag",
    "sigh_puff", "music_notes", "sleepy_z", "eye_glint", "calm_aura_rings",
)


def draw_emotion_micro_fx(ctx, anchors: dict, scale: float, kind: str, t: float = 0.0, facing: int = 1):
    """10 clean Kurzgesagt vector micro-acting cues anchored above/beside the character head."""
    ctx.save()
    hx = anchors.get("head_x", anchors["chest_x"])
    hy = anchors.get("head_y", anchors["chest_y"] - 44 * scale)
    ox = hx + facing * 28 * scale; oy = hy - 22 * scale

    if kind == "sweat_drop":
        dy = (t * 16.0) % (14.0 * scale)
        ctx.set_source_rgba(0.42, 0.84, 1.0, 0.88)
        ctx.move_to(ox, oy + dy - 10 * scale)
        ctx.curve_to(ox + 6 * scale, oy + dy, ox + 5 * scale, oy + dy + 7 * scale, ox, oy + dy + 7 * scale)
        ctx.curve_to(ox - 5 * scale, oy + dy + 7 * scale, ox - 6 * scale, oy + dy, ox, oy + dy - 10 * scale); ctx.fill()
    elif kind == "heart_warmth":
        bob = math.sin(t * 3.5) * 4.0 * scale
        ctx.set_source_rgba(1.0, 0.42, 0.56, 0.88)
        ctx.arc(ox - 4 * scale, oy + bob, 5 * scale, 0, math.tau)
        ctx.arc(ox + 4 * scale, oy + bob, 5 * scale, 0, math.tau)
        ctx.move_to(ox - 9 * scale, oy + bob + 2 * scale); ctx.line_to(ox, oy + bob + 12 * scale); ctx.line_to(ox + 9 * scale, oy + bob + 2 * scale); ctx.fill()
    elif kind == "thought_dots":
        for i in range(3):
            a = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 4.0 - i * 1.1))
            ctx.set_source_rgba(0.92, 0.96, 1.0, a)
            ctx.arc(ox + i * 9 * scale, oy - i * 4 * scale, (3.2 + i * 1.2) * scale, 0, math.tau); ctx.fill()
    elif kind == "spark_realization":
        # v15.1 Cinema Clarity Accent: 3 sleek, delicate radial motion-lines beside upper temple + subtle warm air bloom (ZERO cartoon star sticker!)
        pulse = 0.5 + 0.5 * math.sin(t * 5.2)
        cx_s = hx + facing * 26 * scale
        cy_s = hy - 22 * scale
        gg = cairo.RadialGradient(cx_s, cy_s, 2 * scale, cx_s, cy_s, 28 * scale)
        gg.add_color_stop_rgba(0.0, 1.0, 0.90, 0.58, 0.20 + 0.10 * pulse)
        gg.add_color_stop_rgba(1.0, 1.0, 0.86, 0.50, 0.0)
        ctx.set_source(gg); ctx.arc(cx_s, cy_s, 28 * scale, 0, math.tau); ctx.fill()
        ctx.set_source_rgba(1.0, 0.94, 0.72, 0.82)
        ctx.set_line_width(2.0 * scale); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        angles = (-1.15, -0.70, -0.25) if facing > 0 else (math.pi + 1.15, math.pi + 0.70, math.pi + 0.25)
        for idx_a, ang in enumerate(angles):
            r0 = (7.5 + pulse * 2.5) * scale
            r1 = (15.5 + (3.0 if idx_a == 1 else 0.0) + pulse * 3.5) * scale
            ctx.move_to(cx_s + math.cos(ang) * r0, cy_s + math.sin(ang) * r0)
            ctx.line_to(cx_s + math.cos(ang) * r1, cy_s + math.sin(ang) * r1)
            ctx.stroke()
    elif kind == "stress_zigzag":
        ctx.set_source_rgba(0.98, 0.44, 0.48, 0.72); ctx.set_line_width(1.9 * scale); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.move_to(ox - 8 * scale, oy); ctx.line_to(ox - 2 * scale, oy - 7 * scale); ctx.line_to(ox + 4 * scale, oy + 2 * scale); ctx.line_to(ox + 10 * scale, oy - 5 * scale); ctx.stroke()
    elif kind == "sigh_puff":
        u = (t * 0.9) % 1.0
        ctx.set_source_rgba(0.88, 0.94, 1.0, (1.0 - u) * 0.65)
        ctx.arc(hx + facing * (22 + u * 26) * scale, hy + 10 * scale - u * 8 * scale, (4 + u * 7) * scale, 0, math.tau); ctx.fill()
    elif kind == "music_notes":
        bob = math.sin(t * 4.2) * 5.0 * scale
        ctx.set_source_rgba(0.42, 0.92, 0.84, 0.88); ctx.arc(ox, oy + bob, 4.5 * scale, 0, math.tau); ctx.fill()
        ctx.set_line_width(2.4 * scale); ctx.move_to(ox + 4 * scale, oy + bob); ctx.line_to(ox + 4 * scale, oy + bob - 14 * scale); ctx.line_to(ox + 12 * scale, oy + bob - 11 * scale); ctx.stroke()
    elif kind == "sleepy_z":
        ctx.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        for i in range(2):
            u = (t * 0.7 + i * 0.5) % 1.0
            ctx.set_font_size((12 + u * 8) * scale); ctx.set_source_rgba(0.82, 0.90, 1.0, (1.0 - u) * 0.8)
            ctx.move_to(ox + u * 10 * scale, oy - u * 22 * scale); ctx.show_text("z")
    elif kind == "eye_glint":
        tw = 0.5 + 0.5 * math.sin(t * 6.0)
        ctx.set_source_rgba(1.0, 0.98, 0.82, 0.9 * tw); ctx.set_line_width(2.0 * scale)
        gx, gy_ = hx + facing * 10 * scale, hy - 2 * scale
        ctx.move_to(gx - 6 * scale, gy_); ctx.line_to(gx + 6 * scale, gy_); ctx.move_to(gx, gy_ - 6 * scale); ctx.line_to(gx, gy_ + 6 * scale); ctx.stroke()
    elif kind == "calm_aura_rings":
        # Soft radial breathing halo + delicate rising clarity motes (NO hard helmet circle!)
        pulse = 0.85 + 0.15 * math.sin(t * 2.2)
        g = cairo.RadialGradient(hx, hy, 12 * scale, hx, hy, 56 * scale * pulse)
        g.add_color_stop_rgba(0.0, 0.24, 0.94, 0.80, 0.20); g.add_color_stop_rgba(1.0, 0.24, 0.94, 0.80, 0.0)
        ctx.set_source(g); ctx.arc(hx, hy, 56 * scale * pulse, 0, math.tau); ctx.fill()
    ctx.restore()


def draw_cinematic_depth_vignette(ctx, W: int, H: int, shadow_rgb=(0.04, 0.05, 0.12), strength: float = 0.28):
    """Clean lens edge framing (ZERO muddy noise/grain) that pulls viewer focus onto the characters."""
    ctx.save()
    g = cairo.RadialGradient(W * 0.5, H * 0.52, W * 0.34, W * 0.5, H * 0.52, H * 0.68)
    g.add_color_stop_rgba(0.0, shadow_rgb[0], shadow_rgb[1], shadow_rgb[2], 0.0)
    g.add_color_stop_rgba(1.0, shadow_rgb[0], shadow_rgb[1], shadow_rgb[2], strength)
    ctx.set_source(g); ctx.rectangle(0, 0, W, H); ctx.fill()
    ctx.restore()


# =============================================================================
# v14.19 ACTIVE LISTENING EYE-LINE LOCK & MICRO-INTERACTION PROPS
# =============================================================================
def compute_active_listening(speaker_x: float, speaker_y: float, listener_x: float, listener_y: float,
                             t: float, speaker_talking: bool = True, seed: float = 1.7) -> dict:
    """Computes natural listener gaze (eye_dx, eye_dy), staggered blink, and subtle empathy nod."""
    dx = speaker_x - listener_x
    dy = speaker_y - listener_y
    dist = max(1.0, math.hypot(dx, dy))
    eye_dx = max(-3.2, min(3.2, (dx / dist) * 3.0))
    eye_dy = max(-2.2, min(2.2, (dy / dist) * 2.0))
    # Staggered natural blink (~every 3.7s, never synced with speaker!)
    blink_cycle = (t + seed) % 3.7
    force_blink = 0.0 <= blink_cycle <= 0.13
    head_nod = (math.sin(t * 2.8 + seed) * 0.032) if speaker_talking else 0.0
    return {"eye_dx": round(eye_dx, 2), "eye_dy": round(eye_dy, 2), "force_blink": force_blink, "head_nod": round(head_nod, 4)}


# =============================================================================
# v14.37 PRO CINEMA CAMERA (HANDHELD BREATH, DUTCH TENSION, 2.5D PARALLAX & SMOOTH ACTING)
# =============================================================================
def compute_cinema_camera(t: float, setups: list[dict], handheld_px: float = 2.2) -> dict:
    """
    Professional cinema camera evaluator with smooth ease-in-out between setups,
    organic handheld breath drift (zero dead-tripod feel), optional subtle Dutch tilt,
    and 2.5D parallax multiplier support.
    Each setup: {"t0": float, "t1": float, "z0": float, "z1": float,
                 "fx0": float, "fx1": float, "fy0": float, "fy1": float,
                 "tilt0": float (deg, opt), "tilt1": float (deg, opt), "ease": bool (opt)}
    """
    chosen = setups[-1]
    for s in setups:
        if s["t0"] <= t < s["t1"]:
            chosen = s
            break
    dur = max(1e-4, chosen["t1"] - chosen["t0"])
    u = max(0.0, min(1.0, (t - chosen["t0"]) / dur))
    if chosen.get("ease", True):
        u = u * u * (3.0 - 2.0 * u)
    z = chosen["z0"] + (chosen["z1"] - chosen["z0"]) * u
    fx = chosen["fx0"] + (chosen["fx1"] - chosen["fx0"]) * u
    fy = chosen["fy0"] + (chosen["fy1"] - chosen["fy0"]) * u
    tilt = chosen.get("tilt0", 0.0) + (chosen.get("tilt1", 0.0) - chosen.get("tilt0", 0.0)) * u
    # Subtle organic handheld breath drift
    fx += math.sin(t * 0.85) * handheld_px + math.sin(t * 1.9) * (handheld_px * 0.35)
    fy += math.cos(t * 0.65) * (handheld_px * 0.75)
    return {"zoom": z, "fx": fx, "fy": fy, "tilt_deg": tilt}


def apply_cinema_camera_layer(ctx, W: int, H: int, cam: dict, anchor_y: float, parallax: float = 1.0):
    """Applies 2.5D parallax-aware cinema camera transform (zoom + pan + subtle Dutch tilt)."""
    z = 1.0 + (cam["zoom"] - 1.0) * parallax
    fx = W * 0.5 + (cam["fx"] - W * 0.5) * parallax
    fy = anchor_y + (cam["fy"] - anchor_y) * parallax
    tilt_rad = math.radians(cam.get("tilt_deg", 0.0) * parallax)
    ctx.translate(W * 0.5, anchor_y)
    if abs(tilt_rad) > 1e-5:
        ctx.rotate(tilt_rad)
    ctx.scale(z, z)
    ctx.translate(-fx, -fy)


def interp_arm_angles(a0: tuple, a1: tuple, u: float, talk_amp: float = 0.0, t: float = 0.0) -> tuple:
    """Smoothly blends 4-tuple arm_angles with subtle organic speech gesturing when talking."""
    u = max(0.0, min(1.0, float(u)))
    u = u * u * (3.0 - 2.0 * u)
    gest = math.sin(t * 9.5) * 0.14 * float(talk_amp)
    return (
        a0[0] + (a1[0] - a0[0]) * u - gest * 0.6,
        a0[1] + (a1[1] - a0[1]) * u + gest,
        a0[2] + (a1[2] - a0[2]) * u - gest * 0.35,
        a0[3] + (a1[3] - a0[3]) * u + gest * 0.65,
    )


# =============================================================================
# v15.0 CONTEXT-AWARE 1-TRACK CAMERA, MOTION BLUR, SHALLOW DOF & THEMATIC HUD
# =============================================================================
def build_close_conversation_camera(
    dialogue_lines: list[dict],
    t_end_scene: float,
    x_left: float,
    x_right: float,
    left_speaker: str,
    anchor_y: float,
    wide_zoom: float = 1.00,
    focus_zoom: float = 1.09,
    tight_zoom: float = 1.15,
    glide_s: float = 1.40,
) -> callable:
    """
    v16.7.0 Calm, Zero-Jump 1-Track Continuous Pan-Follow Camera:
    - Strictly monotonic knot timeline (NEVER sorts backward knots -> 0% possibility of 1-frame jump!)
    - Slow, filmic dolly pacing (default glide_s=1.40s, gentle zoom 1.00 -> 1.09..1.15, quintic ease-in-out)
    - Eliminates dizzying rapid swings while keeping both speakers framed naturally.
    """
    mid_x = (x_left + x_right) * 0.5
    # Each knot: (t, zoom, fx, fy, tilt_deg) — strictly increasing in t
    knots: list[tuple[float, float, float, float, float]] = [(0.0, wide_zoom, mid_x, anchor_y, 0.0)]

    sorted_lines = sorted(
        [ln for ln in dialogue_lines if float(ln["t0"]) < t_end_scene],
        key=lambda x: float(x["t0"]),
    )

    for ln in sorted_lines:
        t0 = float(ln["t0"])
        sp = ln["sp"]
        is_left = (sp == left_speaker)
        mood = ln.get("mood", "neutral")
        is_intense = mood in ("question", "tense", "angry")
        z_t = tight_zoom if is_intense else focus_zoom
        w_fav = 0.34 if is_intense else 0.22
        target_x = (mid_x * (1.0 - w_fav) + x_left * w_fav) if is_left else (mid_x * (1.0 - w_fav) + x_right * w_fav)
        tilt = (-0.25 if is_left else 0.28) if is_intense else 0.0

        prev_t, prev_z, prev_fx, prev_fy, prev_tl = knots[-1]
        # Start gliding smoothly well before t0, NEVER earlier than prev_t + 0.05s!
        t_glide_start = max(prev_t + 0.05, t0 - glide_s * 0.72)
        if t_glide_start > prev_t + 0.12:
            knots.append((t_glide_start, prev_z, prev_fx, prev_fy, prev_tl))

        # Arrive calmly at target over a full cinematic glide duration (minimum 0.95s if changing speaker)
        changing_side = abs(target_x - prev_fx) > 25.0
        min_move = max(0.95, glide_s * 0.80) if changing_side else 0.55
        t_arrive = max(knots[-1][0] + min_move, t0 + 0.35)
        t_arrive = min(t_end_scene - 0.15, t_arrive)
        if t_arrive > knots[-1][0] + 0.05:
            knots.append((t_arrive, z_t, target_x, anchor_y - 6.0, tilt))

        sp_end = float(ln.get("speech_end", ln.get("t1", t0 + 2.0)))
        t_hold = min(t_end_scene - 0.10, max(knots[-1][0] + 0.05, sp_end - 0.15))
        if t_hold > knots[-1][0] + 0.25:
            knots.append((t_hold, z_t + 0.015, target_x, anchor_y - 7.5, tilt * 0.85))

    if t_end_scene > knots[-1][0] + 0.05:
        knots.append((t_end_scene, wide_zoom + 0.04, mid_x, anchor_y - 4.0, 0.0))

    def _eval(t: float, handheld_px: float = 0.65) -> dict:
        if t <= knots[0][0]:
            z, fx, fy, tl = knots[0][1:]
        elif t >= knots[-1][0]:
            z, fx, fy, tl = knots[-1][1:]
        else:
            idx = 0
            for i in range(len(knots) - 1):
                if knots[i][0] <= t <= knots[i + 1][0]:
                    idx = i
                    break
            k0, k1 = knots[idx], knots[idx + 1]
            dt = max(1e-4, k1[0] - k0[0])
            u = max(0.0, min(1.0, (t - k0[0]) / dt))
            # Quintic smootherstep for silky zero-jerk dolly acceleration & deceleration
            u = u * u * u * (u * (u * 6.0 - 15.0) + 10.0)
            z = k0[1] + (k1[1] - k0[1]) * u
            fx = k0[2] + (k1[2] - k0[2]) * u
            fy = k0[3] + (k1[3] - k0[3]) * u
            tl = k0[4] + (k1[4] - k0[4]) * u
        fx += math.sin(t * 0.55) * handheld_px
        fy += math.cos(t * 0.42) * (handheld_px * 0.60)
        return {"zoom": z, "fx": fx, "fy": fy, "tilt_deg": tl}

    return _eval


def apply_directional_motion_blur(frame_bgr: np.ndarray, vx_px: float, vy_px: float = 0.0, strength: float = 0.65) -> np.ndarray:
    """v15.0 Optical Directional Motion Blur for fast camera glides, whip-pans & moving subjects."""
    mag = math.hypot(vx_px, vy_px) * strength
    ksize = int(min(19, max(1, round(mag))))
    if ksize < 3:
        return frame_bgr
    if ksize % 2 == 0:
        ksize += 1
    kernel = np.zeros((ksize, ksize), dtype=np.float32)
    ang = math.atan2(vy_px, vx_px)
    cx = cy = ksize // 2
    for i in range(ksize):
        d = i - cx
        x = int(round(cx + d * math.cos(ang)))
        y = int(round(cy + d * math.sin(ang)))
        if 0 <= x < ksize and 0 <= y < ksize:
            kernel[y, x] = 1.0
    s = float(kernel.sum())
    if s <= 0:
        return frame_bgr
    kernel /= s
    return cv2.filter2D(frame_bgr, -1, kernel)


def apply_shallow_dof_blur(surf, W: int, H: int, sigma: float = 2.6):
    """v15.0 Subtle 50mm f/1.8 Shallow Depth-of-Field lens blur on a background Cairo surface."""
    if sigma < 0.35:
        return
    surf.flush()
    arr = np.ndarray((H, W, 4), dtype=np.uint8, buffer=surf.get_data())
    blurred = cv2.GaussianBlur(arr, (0, 0), sigmaX=sigma, sigmaY=sigma)
    arr[:] = blurred
    surf.mark_dirty()


def draw_thematic_hud(ctx, W: int, H: int, kind: str, t: float, alpha: float = 1.0, **kw):
    """
    v15.0 Restrained, Platform-Safe Story-Native HUDs (respects Real Shorts/Reels/TikTok UI safe zone):
    - 'chapter_whisper': ultra-clean minimal top typography (no heavy box)
    - 'emotional_meter': sleek thin horizontal mood bar
    - 'time_lapse_clock': minimal time-of-day badge
    """
    if alpha <= 0.02:
        return
    font = resolve_brand_font("display")
    ctx.save()
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    if kind == "chapter_whisper":
        label = str(kw.get("text", ""))
        col = kw.get("col", (0.98, 0.88, 0.62))
        ctx.set_font_size(16.5)
        tw = ctx.text_extents(label).width
        ctx.set_source_rgba(col[0], col[1], col[2], 0.86 * alpha)
        ctx.move_to(W * 0.5 - tw * 0.5, 118); ctx.show_text(label)
    elif kind == "emotional_meter":
        val = max(0.0, min(1.0, float(kw.get("value", 0.5))))
        label = str(kw.get("label", "CALM"))
        col = kw.get("col", (0.28, 0.90, 0.78))
        bw = 230.0; bx = (W - bw) * 0.5; by = 116.0
        ctx.set_font_size(13); tw = ctx.text_extents(label).width
        ctx.set_source_rgba(0.92, 0.96, 1.0, 0.82 * alpha); ctx.move_to(W * 0.5 - tw * 0.5, by - 8); ctx.show_text(label)
        ctx.set_source_rgba(0.08, 0.12, 0.22, 0.78 * alpha); _cse_rrect(ctx, bx, by, bw, 10, 5); ctx.fill()
        ctx.set_source_rgba(col[0], col[1], col[2], 0.92 * alpha); _cse_rrect(ctx, bx, by, max(10.0, bw * val), 10, 5); ctx.fill()
    elif kind == "time_lapse_clock":
        label = str(kw.get("time_str", "11:47 PM"))
        ctx.set_font_size(15.5); tw = ctx.text_extents(label).width
        bw = tw + 34; bx = (W - bw) * 0.5; by = 104
        ctx.set_source_rgba(0.06, 0.09, 0.18, 0.78 * alpha); _cse_rrect(ctx, bx, by, bw, 32, 16); ctx.fill()
        ctx.set_source_rgba(0.96, 0.98, 1.0, 0.92 * alpha); ctx.move_to(W * 0.5 - tw * 0.5, by + 21); ctx.show_text(label)
    ctx.restore()


# =============================================================================
# v15.5 EDITORIAL GLASSMORPHIC ENDING CTA / REFLECTION HUD CARD
# =============================================================================
def draw_cinema_cta_card(
    ctx: cairo.Context,
    W: int,
    H: int,
    headline: str,
    options: list[tuple[str, str, tuple[float, float, float]]],
    eyebrow: str = "REFLECTION",
    brand: str = "@pyxislearn",
    alpha: float = 1.0,
    t: float = 0.0,
    accent_rgb: tuple[float, float, float] = (1.0, 0.84, 0.46),
    y_top: float = 158.0,
):
    """
    Studio-grade editorial glassmorphic ending CTA card (replaces plain rectangular boxes):
    - Multi-layered soft drop shadow + deep frosted midnight gradient + top specular glass rim
    - Refined eyebrow label with hairline dividers
    - Crisp bold headline + interactive-style dual pill badges with subtle breathing highlight
    `options`: list of (badge_num, label_text, pill_accent_rgb), e.g. [("1", "SEND IT", (1.0, 0.80, 0.38)), ("2", "LET IT GO", (0.36, 0.88, 0.96))]
    """
    y_top = max(float(y_top), float(H) * 0.12 + 4.0)  # Global 12% Safe-Area Law
    a = max(0.0, min(1.0, float(alpha)))
    if a <= 0.01:
        return
    font = resolve_brand_font("display")
    ar, ag, ab = accent_rgb

    # Smooth entrance slide-up & slight scale pop
    slide_y = (1.0 - a) * 18.0
    bw, bh = 584.0, 178.0
    bx = (W - bw) * 0.5
    by = y_top + slide_y
    rad = 28.0

    def _rrect(x, y, w, h, r):
        r = min(r, w * 0.5, h * 0.5)
        ctx.new_sub_path()
        ctx.arc(x + w - r, y + r, r, -math.pi * 0.5, 0)
        ctx.arc(x + w - r, y + h - r, r, 0, math.pi * 0.5)
        ctx.arc(x + r, y + h - r, r, math.pi * 0.5, math.pi)
        ctx.arc(x + r, y + r, r, math.pi, math.pi * 1.5)
        ctx.close_path()

    ctx.save()

    # 1. Soft multi-layer ambient shadow beneath card
    for k, pad, sa in [(1, 14, 0.14), (2, 7, 0.20)]:
        ctx.set_source_rgba(0.02, 0.03, 0.08, sa * a)
        _rrect(bx - pad * 0.5, by + 8 + k * 2, bw + pad, bh + pad * 0.6, rad + 4)
        ctx.fill()

    # 2. Deep frosted glass gradient fill
    bg_g = cairo.LinearGradient(bx, by, bx, by + bh)
    bg_g.add_color_stop_rgba(0.0, 0.09, 0.12, 0.24, 0.86 * a)
    bg_g.add_color_stop_rgba(0.55, 0.06, 0.08, 0.18, 0.90 * a)
    bg_g.add_color_stop_rgba(1.0, 0.04, 0.06, 0.14, 0.92 * a)
    ctx.set_source(bg_g)
    _rrect(bx, by, bw, bh, rad)
    ctx.fill()

    # 3. Subtle warm inner ambient glow at top center
    top_glow = cairo.RadialGradient(W * 0.5, by + 6, 12, W * 0.5, by + 10, 260)
    top_glow.add_color_stop_rgba(0.0, ar, ag, ab, 0.18 * a)
    top_glow.add_color_stop_rgba(1.0, ar, ag, ab, 0.0)
    ctx.save()
    _rrect(bx, by, bw, bh, rad); ctx.clip()
    ctx.set_source(top_glow); ctx.rectangle(bx, by, bw, bh); ctx.fill()
    ctx.restore()

    # 4. Crisp outer glass border (bright warm specular top -> subtle cool bottom)
    rim_g = cairo.LinearGradient(bx, by, bx, by + bh)
    rim_g.add_color_stop_rgba(0.0, 1.0, 0.96, 0.86, 0.62 * a)
    rim_g.add_color_stop_rgba(0.4, ar, ag, ab, 0.42 * a)
    rim_g.add_color_stop_rgba(1.0, 0.60, 0.72, 0.92, 0.24 * a)
    ctx.set_source(rim_g)
    ctx.set_line_width(2.0)
    _rrect(bx + 1, by + 1, bw - 2, bh - 2, rad - 1)
    ctx.stroke()

    # 5. Editorial Eyebrow Tag with hairline accent bars
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(12.5)
    eb_txt = f"{eyebrow.upper()}  •  {brand}"
    eb_w = ctx.text_extents(eb_txt).width
    ctx.set_source_rgba(ar, ag, ab, 0.90 * a)
    ctx.move_to(W * 0.5 - eb_w * 0.5, by + 34)
    ctx.show_text(eb_txt)
    # Left & right subtle divider lines
    bar_w = 42.0
    ctx.set_source_rgba(ar, ag, ab, 0.36 * a)
    ctx.set_line_width(1.5)
    ctx.move_to(W * 0.5 - eb_w * 0.5 - 14 - bar_w, by + 29.5); ctx.line_to(W * 0.5 - eb_w * 0.5 - 14, by + 29.5); ctx.stroke()
    ctx.move_to(W * 0.5 + eb_w * 0.5 + 14, by + 29.5); ctx.line_to(W * 0.5 + eb_w * 0.5 + 14 + bar_w, by + 29.5); ctx.stroke()

    # 6. Bold Editorial Headline
    ctx.set_font_size(27.5)
    hw = ctx.text_extents(headline).width
    if hw > bw - 52:
        ctx.set_font_size(23.5)
        hw = ctx.text_extents(headline).width
    ctx.set_source_rgba(0.99, 0.99, 1.0, 0.98 * a)
    ctx.move_to(W * 0.5 - hw * 0.5, by + 84)
    ctx.show_text(headline)

    # 7. Dual Interactive-Style Pill Badges (e.g. [1] SEND IT   |   [2] LET IT GO)
    if options:
        n_opt = len(options)
        gap = 18.0
        pill_w = min(232.0, (bw - 64.0 - gap * (n_opt - 1)) / max(1, n_opt))
        pill_h = 46.0
        total_pw = n_opt * pill_w + (n_opt - 1) * gap
        start_x = W * 0.5 - total_pw * 0.5
        pill_y = by + 108.0

        for idx, (num_str, lbl, pcol) in enumerate(options):
            px = start_x + idx * (pill_w + gap)
            pr, pg, pb = pcol
            pulse = 0.5 + 0.5 * math.sin(t * 3.4 - idx * 1.4)

            # Pill background
            ctx.set_source_rgba(pr, pg, pb, (0.14 + 0.06 * pulse) * a)
            _rrect(px, pill_y, pill_w, pill_h, 23.0)
            ctx.fill()
            # Pill crisp accent border
            ctx.set_source_rgba(pr, pg, pb, (0.72 + 0.22 * pulse) * a)
            ctx.set_line_width(1.8)
            _rrect(px, pill_y, pill_w, pill_h, 23.0)
            ctx.stroke()

            # Circular number badge inside left of pill
            cx_b, cy_b = px + 24.0, pill_y + pill_h * 0.5
            ctx.set_source_rgba(pr, pg, pb, 0.95 * a)
            ctx.arc(cx_b, cy_b, 13.5, 0, math.tau)
            ctx.fill()
            ctx.set_font_size(15.0)
            nw = ctx.text_extents(num_str).width
            ctx.set_source_rgba(0.06, 0.08, 0.14, a)
            ctx.move_to(cx_b - nw * 0.5, cy_b + 5.2)
            ctx.show_text(num_str)

            # Pill option label
            ctx.set_font_size(16.0)
            ctx.set_source_rgba(0.98, 0.99, 1.0, 0.96 * a)
            lw = ctx.text_extents(lbl).width
            tx_center = px + 42.0 + (pill_w - 50.0) * 0.5
            ctx.move_to(tx_center - lw * 0.5, cy_b + 5.5)
            ctx.show_text(lbl)

    ctx.restore()
