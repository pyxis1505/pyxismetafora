#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
camera_moves.py — perpustakaan gerakan kamera parametrik (namespace "cam.").

Setiap move adalah fungsi murni move(u, **params) -> dict(x_off, y_off, zoom, rot_deg, focus_blur)
dengan u in [0,1] (waktu ternormalisasi). Offset adalah translasi ADEGAN di layar (px, 720x1280):
x_off > 0 menggeser adegan ke kanan, y_off > 0 menggeser adegan ke bawah.
Kunci ekstra opsional: bg_zoom, fg_x/mid_x/bg_x (parallax), focus_plane, dst.

API: LIBRARY, list_items(), eval_camera_move(), compose_moves(), apply_camera_move(),
     audit_camera_moves(), run_selftest().
"""
import inspect
import math
import zlib

import numpy as np

import world_optics_physics as wop

EASINGS = ("ease_in_out", "ease_out", "anticipate_overshoot", "linear_hold")
LIBRARY: dict = {}
SPEED_LIMITS = {
    "slow": {"px": 14.0, "zoom": 0.012, "rot": 0.4},
    "medium": {"px": 36.0, "zoom": 0.03, "rot": 1.0},
    "fast": {"px": 90.0, "zoom": 0.09, "rot": 3.0},
}
FPS = 60


def clamp01(u: float) -> float:
    return 0.0 if u <= 0.0 else 1.0 if u >= 1.0 else float(u)


def ease(u: float, preset: str = "ease_in_out") -> float:
    """Kurva 0->1 kontinu; ease_in_out/anticipate berkecepatan nol di ujung."""
    u = clamp01(u)
    if preset == "ease_out":
        return 1.0 - (1.0 - u) ** 3
    if preset == "anticipate_overshoot":
        s = u * u * u * (u * (6 * u - 15) + 10)
        return s - 0.12 * math.sin(2 * math.pi * u) * math.sin(math.pi * u) ** 2
    if preset == "linear_hold":
        r = 0.15
        v = 1.0 / (1.0 - r)
        if u < r:
            return v * u * u / (2 * r)
        if u < 1.0 - r:
            return v * (u - r / 2)
        return 1.0 - v * (1.0 - u) ** 2 / (2 * r)
    return u * u * u * (u * (6 * u - 15) + 10)


def window(u: float, a: float, b: float) -> float:
    """Petakan u ke [0,1] hanya di jendela [a,b]."""
    return clamp01((u - a) / max(1e-6, b - a))


def envelope(u: float, fade: float = 0.15) -> float:
    """0 di luar [0,1], naik/turun halus di ujung (untuk gerakan ambient)."""
    if u <= 0.0 or u >= 1.0:
        return 0.0
    return ease(min(u, 1.0 - u) / fade) if min(u, 1.0 - u) < fade else 1.0


def cover_zoom(rot_deg: float, aspect: float = 1.78) -> float:
    """Zoom tambahan agar sudut frame tidak terlihat saat dirotasi."""
    return 1.0 + aspect * abs(math.sin(math.radians(rot_deg)))


def cam(x=0.0, y=0.0, zoom=1.0, rot=0.0, blur=0.0, **extra) -> dict:
    d = {"x_off": float(x), "y_off": float(y), "zoom": float(zoom),
         "rot_deg": float(rot), "focus_blur": float(blur)}
    d.update({k: float(v) for k, v in extra.items()})
    return d


def phases(name: str, seed: int, n: int) -> np.ndarray:
    rng = np.random.default_rng(zlib.crc32(f"{name}:{seed}".encode()))
    return rng.uniform(0.0, 2 * math.pi, n)


def register(name, speed, desc, tags, dur=1.5, ambient=False):
    def deco(fn):
        params = {k: v.default for k, v in inspect.signature(fn).parameters.items()
                  if k != "u" and v.default is not inspect._empty}
        LIBRARY["cam." + name] = {"fn": fn, "kind": "camera_move", "params": params,
                                  "tags": list(tags), "desc": desc, "speed": speed,
                                  "duration": dur, "ambient": ambient}
        return fn
    return deco


@register("slow_push_in", "slow", "Dorong kamera perlahan mendekat untuk menumbuhkan fokus dan ketegangan.", ("push", "zoom"))
def slow_push_in(u, zoom_to=1.12, drift_x=0.0, drift_y=0.0, easing="ease_in_out"):
    p = ease(u, easing)
    return cam(drift_x * p, drift_y * p, 1 + (zoom_to - 1) * p)


@register("pull_back_reveal", "slow", "Kamera mundur perlahan untuk mengungkap tempat atau skala sebenarnya.", ("pull", "reveal"))
def pull_back_reveal(u, zoom_from=1.25, easing="ease_in_out"):
    p = ease(u, easing)
    return cam(zoom=zoom_from + (1 - zoom_from) * p)


@register("dolly_zoom_vertigo", "slow", "Efek vertigo: subjek tetap, latar melebar; untuk momen sadar atau ngeri.", ("vertigo", "tension"))
def dolly_zoom_vertigo(u, strength=0.28, easing="ease_in_out"):
    p = ease(u, easing)
    return cam(zoom=1.0, bg_zoom=1 + strength * p)


@register("crane_up", "slow", "Kamera naik seperti derek, memperlihatkan pemandangan dari atas.", ("crane", "vertical"))
def crane_up(u, rise=160.0, zoom_to=1.04, easing="ease_in_out"):
    p = ease(u, easing)
    return cam(y=rise * p, zoom=1 + (zoom_to - 1) * p)


@register("crane_down", "slow", "Kamera turun perlahan menuju subjek di bawah.", ("crane", "vertical"))
def crane_down(u, drop=160.0, zoom_to=1.06, easing="ease_in_out"):
    p = ease(u, easing)
    return cam(y=-drop * p, zoom=1 + (zoom_to - 1) * p)


@register("truck_left", "slow", "Kamera bergeser ke kiri sejajar subjek (adegan meluncur ke kanan).", ("truck", "lateral"))
def truck_left(u, dist=220.0, zoom=1.05, easing="ease_in_out"):
    p = ease(u, easing)
    return cam(x=dist * p, zoom=zoom)


@register("truck_right", "slow", "Kamera bergeser ke kanan sejajar subjek (adegan meluncur ke kiri).", ("truck", "lateral"))
def truck_right(u, dist=220.0, zoom=1.05, easing="ease_in_out"):
    p = ease(u, easing)
    return cam(x=-dist * p, zoom=zoom)


@register("pan_reveal", "medium", "Pan menyamping yang berhenti halus tepat pada objek yang diungkap.", ("pan", "reveal"))
def pan_reveal(u, x_from=-320.0, easing="ease_out"):
    p = ease(u, easing)
    return cam(x=x_from * (1 - p), zoom=1.04)


@register("tilt_up_reveal", "slow", "Tilt ke atas mengungkap sesuatu yang besar atau menjulang.", ("tilt", "reveal"))
def tilt_up_reveal(u, dist=260.0, easing="ease_in_out"):
    p = ease(u, easing)
    return cam(y=dist * p, zoom=1.05)


@register("tilt_down", "slow", "Tilt ke bawah mengikuti pandangan menuju detail di dasar.", ("tilt",))
def tilt_down(u, dist=260.0, easing="ease_in_out"):
    p = ease(u, easing)
    return cam(y=-dist * p, zoom=1.05)


def whip(u, sign, dist, blur_peak, easing):
    wp = ease(window(u, 0.25, 0.75), easing)
    bump = math.sin(math.pi * wp) ** 2
    return cam(x=sign * dist * wp, zoom=1.0 + 0.03 * bump, blur=blur_peak * bump)


@register("whip_pan_left", "fast", "Whip pan cepat ke kiri dengan motion blur; pas menutupi potongan adegan.", ("whip", "cut"))
def whip_pan_left(u, dist=720.0, blur_peak=14.0, easing="ease_in_out"):
    return whip(u, 1.0, dist, blur_peak, easing)


@register("whip_pan_right", "fast", "Whip pan cepat ke kanan dengan motion blur; pas menutupi potongan adegan.", ("whip", "cut"))
def whip_pan_right(u, dist=720.0, blur_peak=14.0, easing="ease_in_out"):
    return whip(u, -1.0, dist, blur_peak, easing)


@register("snap_zoom", "fast", "Zoom cepat dan bersih ke detail penting lalu bertahan.", ("zoom", "emphasis"))
def snap_zoom(u, zoom_to=1.35, easing="ease_in_out"):
    p = ease(window(u, 0.0, 0.35), easing)
    return cam(zoom=1 + (zoom_to - 1) * p, blur=3.0 * math.sin(math.pi * p) ** 2)


@register("crash_zoom", "fast", "Crash zoom dramatis dengan getar kecil untuk kejutan atau komedi.", ("zoom", "shock"))
def crash_zoom(u, zoom_to=1.7, shake=5.0, easing="ease_in_out"):
    p = ease(window(u, 0.0, 0.3), easing)
    after = envelope(window(u, 0.3, 1.0), 0.2)
    s = math.sin(2 * math.pi * 14 * u)
    return cam(shake * after * s, shake * 0.6 * after * math.cos(2 * math.pi * 11 * u),
               1 + (zoom_to - 1) * p, blur=6.0 * math.sin(math.pi * p) ** 2)


@register("dutch_tilt_in", "medium", "Kamera miring perlahan (dutch angle) untuk rasa tidak nyaman.", ("dutch", "tension"))
def dutch_tilt_in(u, deg=7.0, easing="ease_in_out"):
    p = ease(u, easing)
    r = deg * p
    return cam(zoom=cover_zoom(r) * (1 + 0.03 * p), rot=r)


@register("orbit_fake_parallax", "slow", "Orbit semu: tiap lapisan bergeser berbeda sehingga terasa berputar 3D.", ("orbit", "parallax"))
def orbit_fake_parallax(u, sweep=90.0, easing="ease_in_out"):
    p = ease(u, easing)
    return cam(zoom=1 + 0.05 * math.sin(math.pi * p), rot=1.2 * p,
               fg_x=-sweep * p, mid_x=-0.45 * sweep * p, bg_x=0.35 * sweep * p)


@register("handheld_breath", "slow", "Getar kamera genggam halus seperti bernapas; hidupkan adegan tenang.", ("handheld", "ambient"), dur=4.0, ambient=True)
def handheld_breath(u, amp=6.0, rot=0.35, seed=0, dur=4.0):
    s = u * dur
    env = envelope(u, 0.12)
    ph = phases("handheld", seed, 9)
    fr = (0.7, 1.3, 2.9)
    x = sum(math.sin(2 * math.pi * f * s + ph[i]) / (i + 1.5) for i, f in enumerate(fr))
    y = sum(math.sin(2 * math.pi * f * s + ph[3 + i]) / (i + 1.5) for i, f in enumerate(fr))
    r = sum(math.sin(2 * math.pi * f * s + ph[6 + i]) / (i + 1.5) for i, f in enumerate(fr))
    return cam(env * amp * x, env * amp * 0.8 * y, 1 + 0.03 * env, rot=env * rot * r)


@register("earthquake_shake", "medium", "Guncangan kuat yang meluruh, untuk ledakan atau benturan.", ("shake", "impact"))
def earthquake_shake(u, amp=22.0, freq=9.0, decay=3.2, seed=0, dur=1.5):
    s = u * dur
    env = ease(u / 0.04) * math.exp(-decay * u) if 0.0 < u < 1.0 else 0.0
    env *= 1.0 - ease(window(u, 0.9, 1.0))
    ph = phases("quake", seed, 4)
    x = (math.sin(2 * math.pi * freq * s + ph[0]) + 0.5 * math.sin(2 * math.pi * 1.7 * freq * s + ph[1])) / 1.5
    y = (math.sin(2 * math.pi * 1.2 * freq * s + ph[2]) + 0.5 * math.sin(2 * math.pi * 1.9 * freq * s + ph[3])) / 1.5
    return cam(env * amp * x, env * amp * 0.8 * y, 1 + 0.04 * env, rot=env * 0.9 * x, blur=2.0 * env)


@register("heartbeat_pulse_zoom", "medium", "Denyut zoom lub-dub seperti detak jantung untuk momen emosional.", ("pulse", "emotion"), dur=2.0, ambient=True)
def heartbeat_pulse_zoom(u, beats=2.0, amp=0.035):
    env = envelope(u, 0.1)
    ph = (u * beats) % 1.0
    g = lambda c, w: math.exp(-((ph - c) / w) ** 2)
    pulse = g(0.08, 0.06) + 0.7 * g(0.30, 0.06)
    return cam(zoom=1 + amp * env * pulse, y=-4.0 * env * pulse)


@register("rack_focus", "slow", "Rack focus: fokus pindah dari latar depan ke belakang (blur pindah).", ("focus", "dof"))
def rack_focus(u, blur_from=0.0, blur_to=8.0, easing="ease_in_out"):
    p = ease(u, easing)
    return cam(zoom=1 + 0.012 * p, blur=blur_from + (blur_to - blur_from) * p, focus_plane=p)


@register("drift_hold", "slow", "Hanyut sangat halus untuk shot diam agar tidak pernah statis (aturan L08).", ("hold", "ambient"), dur=5.0, ambient=True)
def drift_hold(u, amp=5.0, cycles=1.0):
    a = 2 * math.pi * cycles * clamp01(u)
    return cam(amp * math.sin(a), amp * 0.6 * (math.cos(a) - 1) * 0.5,
               1 + 0.008 * (1 - math.cos(a)) * 0.5, rot=0.12 * math.sin(a))


@register("follow_lead", "slow", "Kamera mengikuti subjek di sepanjang lintasan dengan sedikit tertinggal.", ("follow", "tracking"))
def follow_lead(u, path=((360, 640), (460, 600), (560, 700)), lag=0.18, gain=0.35, zoom=1.06):
    pts = np.asarray(path, dtype=float)
    ts = np.linspace(0.0, 1.0, len(pts))
    samples = np.linspace(-lag, 0.0, 9) + u
    xs = np.interp(np.clip(samples, 0, 1), ts, pts[:, 0]).mean()
    ys = np.interp(np.clip(samples, 0, 1), ts, pts[:, 1]).mean()
    return cam(-(xs - pts[0, 0]) * gain, -(ys - pts[0, 1]) * gain, zoom)


@register("push_and_tilt_combo", "slow", "Dorong maju sambil tilt naik; gerakan sinematik serbaguna.", ("push", "tilt", "combo"))
def push_and_tilt_combo(u, zoom_to=1.15, tilt=70.0, rot_deg=1.2, easing="ease_in_out"):
    p = ease(u, easing)
    return cam(y=tilt * p, zoom=cover_zoom(rot_deg * p) * (1 + (zoom_to - 1) * p), rot=rot_deg * p)


@register("dramatic_low_angle_rise", "slow", "Kamera bangkit dari sudut rendah, membuat subjek tampak heroik.", ("low_angle", "hero"))
def dramatic_low_angle_rise(u, start_y=-120.0, zoom_from=1.18, zoom_to=1.04, tilt_deg=2.5, easing="ease_in_out"):
    p = ease(u, easing)
    r = tilt_deg * (1 - p)
    return cam(y=start_y * (1 - p), zoom=cover_zoom(r) * (zoom_from + (zoom_to - zoom_from) * p), rot=r)


@register("vertical_scroll_reveal", "fast", "Gulir vertikal untuk arena 9:16: konten naik masuk lalu berhenti lembut.", ("vertical", "scroll", "reveal"))
def vertical_scroll_reveal(u, distance=900.0, easing="ease_out"):
    p = ease(u, easing)
    return cam(y=distance * (1 - p))


@register("spiral_in", "medium", "Zoom masuk sambil berputar pelan; peralihan ke dunia mimpi atau ingatan.", ("spiral", "dream"))
def spiral_in(u, zoom_to=1.3, deg=10.0, easing="ease_in_out"):
    p = ease(u, easing)
    r = deg * p
    return cam(zoom=cover_zoom(r) * (1 + (zoom_to - 1) * p), rot=r)


def eval_camera_move(name: str, t: float, t0: float, duration: float, **params) -> dict:
    """Nilai move pada waktu t; sebelum t0 = nilai awal, setelah selesai = nilai akhir."""
    key = name if name in LIBRARY else "cam." + name
    if key not in LIBRARY:
        raise KeyError(f"unknown camera move: {name}")
    fn = LIBRARY[key]["fn"]
    if "dur" in inspect.signature(fn).parameters and "dur" not in params:
        params = dict(params, dur=duration)
    u = (t - t0) / max(1e-6, duration)
    if LIBRARY[key]["ambient"]:
        return fn(u, **params)
    return fn(clamp01(u), **params)


def compose_moves(moves, t: float) -> dict:
    """Lapiskan beberapa move: offset dijumlah, zoom dikalikan, blur diambil maksimum."""
    out = cam()
    for name, t0, dur, params in moves:
        c = eval_camera_move(name, t, t0, dur, **(params or {}))
        out["x_off"] += c["x_off"]
        out["y_off"] += c["y_off"]
        out["rot_deg"] += c["rot_deg"]
        out["zoom"] *= c["zoom"]
        out["focus_blur"] = max(out["focus_blur"], c["focus_blur"])
        for k, v in c.items():
            if k in ("x_off", "y_off", "zoom", "rot_deg", "focus_blur"):
                continue
            if k.endswith("_zoom"):
                out[k] = out.get(k, 1.0) * v
            else:
                out[k] = out.get(k, 0.0) + v
    return out


def apply_camera_move(ctx, W, H, cam_dict, pivot=None):
    """Terapkan x_off/y_off/zoom/rot ke konteks cairo (panggil sebelum menggambar adegan)."""
    px, py = pivot if pivot is not None else (W / 2.0, H / 2.0)
    z = max(1e-3, cam_dict.get("zoom", 1.0))
    ctx.translate(px + cam_dict.get("x_off", 0.0), py + cam_dict.get("y_off", 0.0))
    ctx.rotate(math.radians(cam_dict.get("rot_deg", 0.0)))
    ctx.scale(z, z)
    ctx.translate(-px, -py)


def list_items() -> list:
    return [{"name": n, "kind": e["kind"], "params": {k: (list(v) if isinstance(v, tuple) else v) for k, v in e["params"].items()},
             "tags": e["tags"], "desc": e["desc"], "speed": e["speed"], "duration": e["duration"]}
            for n, e in LIBRARY.items()]


def audit_camera_moves(fps: int = FPS) -> dict:
    """Sampel tiap move 60 fps (+ jeda sebelum/sesudah) dan cek kontinuitas per kelas kecepatan."""
    failures, report = [], {}
    pad = 0.25
    for name, e in LIBRARY.items():
        dur, lim = e["duration"], SPEED_LIMITS[e["speed"]]
        n = int((dur + 2 * pad) * fps)
        frames, cams = [], []
        for i in range(n + 1):
            t = i / fps
            c = eval_camera_move(name, t, pad, dur)
            cams.append(c)
            frames.append({"t": t, "cam_x": c["x_off"], "cam_y": c["y_off"], "cam_z": c["zoom"], "chars": {}})
        res = wop.audit_motion_continuity(frames, max_cam_px=lim["px"], max_cam_zoom=lim["zoom"])
        issues = list(res.get("issues", [])) if isinstance(res, dict) else []
        rot = np.array([c["rot_deg"] for c in cams])
        zoom = np.array([c["zoom"] for c in cams])
        blur = np.array([c["focus_blur"] for c in cams])
        drot = float(np.abs(np.diff(rot)).max())
        if drot > lim["rot"]:
            issues.append(f"rot step {drot:.2f}deg > {lim['rot']}")
        if np.abs(rot).max() > 25.0:
            issues.append("rot_deg out of bounds")
        if zoom.min() <= 0.0 or not np.isfinite(zoom).all():
            issues.append("zoom <= 0 or non-finite")
        if blur.min() < 0.0 or blur.max() > 40.0:
            issues.append("focus_blur out of [0,40]")
        report[name] = {"speed": e["speed"], "max_rot_step": round(drot, 3), "max_zoom": round(float(zoom.max()), 3)}
        failures += [f"{name}: {m}" for m in issues]
    return {"ok": not failures, "count": len(LIBRARY), "failures": failures, "moves": report}


def run_selftest() -> dict:
    import cairo
    failures = []
    if len(LIBRARY) < 24:
        failures.append(f"only {len(LIBRARY)} moves")
    a = audit_camera_moves()
    failures += a["failures"]
    for name, e in LIBRARY.items():
        c1 = eval_camera_move(name, 0.7, 0.0, e["duration"])
        c2 = eval_camera_move(name, 0.7, 0.0, e["duration"])
        if c1 != c2:
            failures.append(f"{name}: not deterministic")
        c0 = eval_camera_move(name, -1.0, 0.0, e["duration"])
        if set(c0) < {"x_off", "y_off", "zoom", "rot_deg", "focus_blur"}:
            failures.append(f"{name}: missing keys")
    comp = compose_moves([("cam.slow_push_in", 0.0, 2.0, {}), ("handheld_breath", 0.0, 2.0, {"seed": 3})], 1.0)
    if comp["zoom"] <= 1.0:
        failures.append("compose zoom not multiplied")
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, 72, 128)
    ctx = cairo.Context(surf)
    apply_camera_move(ctx, 72, 128, comp)
    ctx.rectangle(10, 10, 20, 20)
    ctx.fill()
    return {"ok": not failures, "count": len(LIBRARY), "failures": failures}


if __name__ == "__main__":
    print(run_selftest())
