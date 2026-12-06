#!/usr/bin/env python3
# PyxisMetafora v16.7.0
"""
arena_craft_layers.py — PyxisMetafora v16.7.0 generic 4-layer craft standard for vertical arenas.

Every arena must register four layers (`LAYER_CONTRACT`): `backdrop` (slow parallax), `midground_textured`
(walls/terrain with procedural value-noise strata + cracks), `interaction` (deterministic contact particles
spawned at character contact points) and `foreground` (projected through wop.project_foreground_object with DoF).
Also provides the dynamic `light_cone` API (a torch brightens the texture it hits) and ambient helpers
(caustics, marine snow). Everything is lineless: flat fills + soft gradients only.
"""
import math
import zlib
from functools import lru_cache
import cairo
import cv2
import numpy as np

LAYER_CONTRACT = {
    "backdrop": {"parallax": (0.2, 0.5)},
    "midground_textured": {"parallax": (1.0, 1.0)},
    "interaction": {"parallax": (1.0, 1.0)},
    "foreground": {"parallax": (1.1, 1.6)},
}
_ARENA_LAYERS: dict[str, dict] = {}


def register_layers(arena: str, layers: dict) -> None:
    """layers: {layer_name: {"parallax": float, "draw": callable}}."""
    _ARENA_LAYERS[arena] = dict(layers)


def validate_layers(arena: str) -> list[str]:
    """Returns contract violations (missing layers, parallax outside the contract range)."""
    reg = _ARENA_LAYERS.get(arena)
    if reg is None:
        return [f"arena '{arena}' has no registered craft layers"]
    errs = []
    for name, spec in LAYER_CONTRACT.items():
        if name not in reg:
            errs.append(f"missing layer '{name}'")
            continue
        lo, hi = spec["parallax"]
        p = float(reg[name].get("parallax", 1.0))
        if not (lo - 1e-6 <= p <= hi + 1e-6):
            errs.append(f"layer '{name}' parallax {p} outside [{lo}, {hi}]")
        if not callable(reg[name].get("draw")):
            errs.append(f"layer '{name}' has no draw callable")
    return errs


def layer_count(arena: str) -> int:
    return len([n for n in LAYER_CONTRACT if n in _ARENA_LAYERS.get(arena, {})])


def clamp(v, a, b):
    return a if v < a else (b if v > b else v)


def smooth01(x):
    x = clamp(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


# ----------------------------------------------------------------------------- procedural texture

def value_noise(w: int, h: int, cell: int, seed: int, octaves: int = 4, persistence: float = 0.5) -> np.ndarray:
    """Tileable value noise in [0, 1]; w, h, cell must be powers of two."""
    rng = np.random.default_rng(seed)
    ys = np.arange(h)[:, None]
    xs = np.arange(w)[None, :]
    out = np.zeros((h, w), dtype=np.float64)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        c = max(2, cell >> o)
        gw, gh = max(1, w // c), max(1, h // c)
        lat = rng.random((gh, gw))
        fx, fy = xs / c, ys / c
        x0, y0 = np.floor(fx).astype(int), np.floor(fy).astype(int)
        tx, ty = fx - x0, fy - y0
        tx, ty = tx * tx * (3.0 - 2.0 * tx), ty * ty * (3.0 - 2.0 * ty)
        x0m, x1m, y0m, y1m = x0 % gw, (x0 + 1) % gw, y0 % gh, (y0 + 1) % gh
        v = (lat[y0m, x0m] * (1 - tx) * (1 - ty) + lat[y0m, x1m] * tx * (1 - ty)
             + lat[y1m, x0m] * (1 - tx) * ty + lat[y1m, x1m] * tx * ty)
        out += v * amp
        tot += amp
        amp *= persistence
    return out / tot


def _bgra_surface(rgb01: np.ndarray):
    """float (h, w, 3) RGB in [0, 1] -> (opaque ARGB32 surface, backing buffer)."""
    h, w, _ = rgb01.shape
    buf = np.empty((h, w, 4), dtype=np.uint8)
    buf[:, :, 0] = np.clip(rgb01[:, :, 2] * 255.0, 0, 255)
    buf[:, :, 1] = np.clip(rgb01[:, :, 1] * 255.0, 0, 255)
    buf[:, :, 2] = np.clip(rgb01[:, :, 0] * 255.0, 0, 255)
    buf[:, :, 3] = 255
    return cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_ARGB32, w, h), buf


def _repeat_pattern(surface):
    pat = cairo.SurfacePattern(surface)
    pat.set_extend(cairo.EXTEND_REPEAT)
    return pat


@lru_cache(maxsize=8)
def rock_texture(seed: int = 41, size: int = 512, bands: int = 8, n_cracks: int = 9,
                 palette=((0.05, 0.11, 0.21), (0.08, 0.18, 0.31), (0.12, 0.26, 0.41), (0.17, 0.35, 0.50)),
                 lit_gain: float = 2.3, lit_tint=(1.0, 0.92, 0.72)) -> dict:
    """Value-noise rock strata (posterised bands + soft band shading + grain) with tapered cracks.
    Returns {"base": pattern, "lit": pattern, "size": int, "_keep": buffers}. `lit` is the torch-brightened twin."""
    rng = np.random.default_rng(seed)
    warp = value_noise(size, size, size // 4, seed, 3)
    grain = value_noise(size, size, 16, seed + 1, 3)
    speck = value_noise(size, size, 4, seed + 2, 2)
    yy = np.arange(size)[:, None] / float(size)
    s = yy * bands + (warp - 0.5) * 1.5
    band_id = np.floor(s).astype(int) % bands
    frac = s - np.floor(s)
    tones = rng.random(bands)[band_id]
    pal = np.array(palette, dtype=np.float64)
    pos = tones * (len(pal) - 1)
    i0 = np.clip(np.floor(pos).astype(int), 0, len(pal) - 2)
    f = (pos - i0)[:, :, None]
    col = pal[i0] * (1 - f) + pal[i0 + 1] * f
    col *= (0.84 + 0.16 * frac)[:, :, None]
    col += ((grain - 0.5) * 0.20)[:, :, None] * col.mean(axis=2, keepdims=True) * 2.4
    col += ((speck > 0.68) * 0.045)[:, :, None]
    col = np.clip(col, 0.0, 1.0)

    base, base_buf = _bgra_surface(col)
    cctx = cairo.Context(base)
    for _ in range(n_cracks):
        x, y = rng.uniform(0.15, 0.85) * size, rng.uniform(0.15, 0.85) * size
        ang = rng.uniform(0.0, math.tau)
        pts, angs, w0 = [(x, y)], [ang], rng.uniform(2.6, 4.6)
        for _s in range(8):
            ang += rng.uniform(-0.55, 0.55)
            step = rng.uniform(14.0, 30.0)
            x, y = x + math.cos(ang) * step, y + math.sin(ang) * step
            pts.append((clamp(x, 6.0, size - 6.0), clamp(y, 6.0, size - 6.0)))
            angs.append(ang)
        for dark, off, alpha in ((True, 0.0, 0.85), (False, 2.0, 0.22)):
            left, right = [], []
            for i, (px, py) in enumerate(pts):
                nx, ny = (-math.sin(angs[i]), math.cos(angs[i]))
                wv = w0 * (1.0 - i / len(pts)) * 0.5
                left.append((px + nx * (wv + off), py + ny * (wv + off)))
                right.append((px - nx * wv + nx * off, py - ny * wv + ny * off))
            cctx.move_to(*left[0])
            for p in left[1:] + right[::-1]:
                cctx.line_to(*p)
            cctx.close_path()
            cctx.set_source_rgba(0.01, 0.03, 0.08, alpha) if dark else cctx.set_source_rgba(0.55, 0.78, 0.9, alpha)
            cctx.fill()
    base.flush()

    arr = base_buf[:, :, [2, 1, 0]].astype(np.float64) / 255.0
    lit = np.clip(arr * lit_gain * np.array(lit_tint)[None, None, :] + 0.03, 0.0, 1.0)
    lit_surf, lit_buf = _bgra_surface(lit)
    return {"base": _repeat_pattern(base), "lit": _repeat_pattern(lit_surf), "size": size,
            "_keep": (base, base_buf, lit_surf, lit_buf)}


@lru_cache(maxsize=4)
def caustic_texture(seed: int = 5, size: int = 256) -> dict:
    """Tileable bright caustic web (ridged noise), white with alpha."""
    a = value_noise(size, size, 64, seed, 3)
    b = value_noise(size, size, 64, seed + 9, 3)
    ridge = np.clip(1.0 - np.abs(a - b) * 7.5, 0.0, 1.0) ** 3
    buf = np.zeros((size, size, 4), dtype=np.uint8)
    al = (ridge * 255.0).astype(np.uint8)
    buf[:, :, 0] = (al * 0.92).astype(np.uint8)
    buf[:, :, 1] = al
    buf[:, :, 2] = (al * 0.80).astype(np.uint8)
    buf[:, :, 3] = al
    surf = cairo.ImageSurface.create_for_data(buf, cairo.FORMAT_ARGB32, size, size)
    return {"pattern": _repeat_pattern(surf), "size": size, "_keep": (surf, buf)}


def draw_caustics(ctx, t, x0, x1, y_top, y_bot, strength=0.5):
    """Two counter-scrolling caustic layers (ADD), fading out with depth between y_top and y_bot."""
    tex = caustic_texture()
    fade = cairo.LinearGradient(0, y_top, 0, y_bot)
    fade.add_color_stop_rgba(0.0, 0, 0, 0, strength)
    fade.add_color_stop_rgba(0.55, 0, 0, 0, strength * 0.35)
    fade.add_color_stop_rgba(1.0, 0, 0, 0, 0.0)
    ctx.save()
    ctx.rectangle(x0, y_top, x1 - x0, y_bot - y_top)
    ctx.clip()
    ctx.set_operator(cairo.OPERATOR_ADD)
    for sx, sy, sc in ((18.0, 9.0, 1.6), (-13.0, 6.0, 1.05)):
        pat = tex["pattern"]
        m = cairo.Matrix()
        m.scale(1.0 / sc, 1.0 / sc)
        m.translate(-(t * sx), -(t * sy))
        pat.set_matrix(m)
        ctx.set_source(pat)
        ctx.mask(fade)
    pat = tex["pattern"]
    pat.set_matrix(cairo.Matrix())
    ctx.restore()


def draw_marine_snow(ctx, t, cam_x, cam_y, cam_zoom, view_w, view_h, y_min, y_max, n=84, parallax=0.62, seed=3):
    """Camera-relative drifting flecks (deterministic, always fills the view; slower than world = depth)."""
    rng = np.random.default_rng(seed)
    hx, hy, hs, hp = rng.random(n), rng.random(n), rng.random(n), rng.random(n) * math.tau
    vw, vh = view_w / cam_zoom * 1.25, view_h / cam_zoom * 1.25
    for i in range(n):
        u = (hx[i] * vw - parallax * cam_x + math.sin(t * 0.5 + hp[i]) * 14.0) % vw
        v = (hy[i] * vh - parallax * cam_y + t * (9.0 + 12.0 * hs[i])) % vh
        wx, wy = cam_x - vw * 0.5 + u, cam_y - vh * 0.5 + v
        if wy < y_min or wy > y_max:
            continue
        a = 0.16 + 0.34 * hs[i]
        ctx.set_source_rgba(0.82, 0.93, 0.98, a * smooth01((wy - y_min) / 120.0))
        ctx.arc(wx, wy, 1.1 + 2.0 * hs[i], 0, math.tau)
        ctx.fill()


# ----------------------------------------------------------------------------- dynamic light

def _cone_path(ctx, ox, oy, direction, spread, reach):
    ctx.move_to(ox, oy)
    ctx.arc(ox, oy, reach, direction - spread * 0.5, direction + spread * 0.5)
    ctx.close_path()


def light_cone(ctx, origin, direction, spread, color, intensity, reach=340.0, lit_pattern=None):
    """Torch cone. With `lit_pattern` (texture['lit']) it re-paints the brightened texture through a soft cone
    mask, so rock grain/strata/cracks the beam hits genuinely light up; always adds a faint volumetric glow."""
    ox, oy = float(origin[0]), float(origin[1])
    intensity = clamp(float(intensity), 0.0, 1.5)
    if intensity < 0.02:
        return
    bx0, by0 = ox - reach, oy - reach
    ctx.save()
    ctx.rectangle(bx0, by0, reach * 2.0, reach * 2.0)
    ctx.clip()
    if lit_pattern is not None:
        ctx.push_group()
        for k in range(4):
            g = cairo.RadialGradient(ox, oy, reach * 0.08, ox, oy, reach)
            g.add_color_stop_rgba(0.0, 0, 0, 0, intensity * 0.30)
            g.add_color_stop_rgba(0.55, 0, 0, 0, intensity * 0.20)
            g.add_color_stop_rgba(1.0, 0, 0, 0, 0.0)
            ctx.set_source(g)
            _cone_path(ctx, ox, oy, direction, spread * (1.0 - 0.2 * k), reach)
            ctx.fill()
        mask = ctx.pop_group()
        ctx.set_source(lit_pattern)
        ctx.mask(mask)
    ctx.set_operator(cairo.OPERATOR_ADD)
    for k in range(2):
        g = cairo.RadialGradient(ox, oy, 4.0, ox, oy, reach)
        g.add_color_stop_rgba(0.0, color[0], color[1], color[2], 0.15 * intensity)
        g.add_color_stop_rgba(1.0, color[0], color[1], color[2], 0.0)
        ctx.set_source(g)
        _cone_path(ctx, ox, oy, direction, spread * (1.0 - 0.45 * k), reach)
        ctx.fill()
    ctx.restore()


def draw_textured_surface(ctx, path_fn, texture: dict, lights=(), shade=None):
    """Fills `path_fn`'s region with the rock texture, then lets each light cone brighten it.
    lights: iterable of dicts for light_cone (origin, direction, spread, color, intensity, reach).
    shade: optional callable(ctx) painting flat/soft-gradient atmosphere over the textured region."""
    ctx.save()
    ctx.new_path()
    path_fn(ctx)
    ctx.clip()
    ctx.set_source(texture["base"])
    ctx.paint()
    for lt in lights:
        light_cone(ctx, lt["origin"], lt["direction"], lt["spread"], lt["color"], lt["intensity"],
                   reach=lt.get("reach", 340.0), lit_pattern=texture["lit"])
    if shade is not None:
        shade(ctx)
    ctx.restore()


# ----------------------------------------------------------------------------- contact interaction

EVENT_KINDS = {
    "kick":  {"parts": (("silt", 4, 0.9), ("bubble", 3, 0.8)), "cone": (math.pi * 0.5, 1.6), "cracks": 0},
    "burn":  {"parts": (("bubble", 14, 1.4), ("silt", 5, 1.1)), "cone": None, "cracks": 0},
    "stop":  {"parts": (("silt", 10, 1.4), ("bubble", 6, 1.1)), "cone": None, "cracks": 0},
    "zap":   {"parts": (("spark", 14, 0.55), ("bubble", 6, 0.9)), "cone": None, "cracks": 0},
    "splash": {"parts": (("droplet", 14, 0.9), ("bubble", 8, 1.2)), "cone": (-math.pi * 0.5, 2.2), "cracks": 0},
    "grab":  {"parts": (("sand", 12, 1.7), ("debris", 8, 1.3), ("bubble", 5, 1.1)), "cone": (-math.pi * 0.5, 2.6), "cracks": 4},
    "gasp":  {"parts": (("bubble", 16, 1.5), ("silt", 4, 1.0)), "cone": (-math.pi * 0.5, 1.8), "cracks": 0},
    "rocket": {"parts": (("silt", 12, 1.6), ("bubble", 14, 1.4), ("debris", 6, 1.0)), "cone": (math.pi * 0.5, 1.2), "cracks": 0},
    "catch": {"parts": (("spark", 10, 0.9), ("bubble", 10, 1.3)), "cone": None, "cracks": 0},
}
# shape -> (speed range px/s, life s, drag 1/s, accel_y px/s^2 (+down), radius0, radius growth px, peak alpha)
_PART_PHYS = {
    "bubble":  ((18.0, 52.0), 1.9, 0.9, -46.0, 2.6, 0.6, 0.62),
    "silt":    ((10.0, 38.0), 2.6, 1.9, 6.0, 5.0, 11.0, 0.30),
    "sand":    ((22.0, 74.0), 2.2, 2.1, 8.0, 6.0, 15.0, 0.34),
    "debris":  ((40.0, 130.0), 1.5, 0.7, 330.0, 3.2, 0.0, 0.92),
    "spark":   ((90.0, 240.0), 0.55, 3.2, 0.0, 2.2, -1.2, 1.0),
    "droplet": ((60.0, 170.0), 0.9, 0.5, 520.0, 2.8, -0.8, 0.85),
}


def _event_seed(ev: dict) -> int:
    return zlib.crc32(f"{ev['kind']}|{ev['t']:.3f}|{ev['x']:.1f}|{ev['y']:.1f}".encode())


def spawn_particles(ev: dict) -> list[dict]:
    """Deterministic particle set of one contact event (same event -> identical particles)."""
    spec = EVENT_KINDS[ev["kind"]]
    rng = np.random.default_rng(_event_seed(ev))
    sc, st = float(ev.get("scale", 1.0)), float(ev.get("strength", 1.0))
    out = []
    for shape, n, spread in spec["parts"]:
        sp_rng, life, drag, acc, r0, grow, alpha = _PART_PHYS[shape]
        for _ in range(max(1, int(round(n * st)))):
            if spec["cone"] is None:
                ang = rng.uniform(0.0, math.tau)
            else:
                ang = spec["cone"][0] + rng.uniform(-0.5, 0.5) * spec["cone"][1]
            sp = rng.uniform(*sp_rng) * sc
            out.append({
                "shape": shape, "x0": ev["x"] + rng.uniform(-8.0, 8.0) * sc, "y0": ev["y"] + rng.uniform(-5.0, 5.0) * sc,
                "vx": math.cos(ang) * sp * spread, "vy": math.sin(ang) * sp * spread,
                "ay": acc, "k": drag, "life": life * rng.uniform(0.7, 1.15), "delay": rng.uniform(0.0, 0.12),
                "r0": r0 * sc * rng.uniform(0.7, 1.35), "grow": grow * sc, "alpha": alpha, "rot": rng.uniform(0.0, math.tau),
                "ph": rng.uniform(0.0, math.tau),
            })
    return out


def particle_state(p: dict, tau: float):
    """Closed-form drag + gravity/buoyancy integration -> (x, y, radius, alpha) or None when inactive."""
    tau -= p["delay"]
    if tau < 0.0 or tau > p["life"]:
        return None
    k, u = p["k"], tau / p["life"]
    e = (1.0 - math.exp(-k * tau)) / k
    x = p["x0"] + p["vx"] * e
    y = p["y0"] + (p["vy"] - p["ay"] / k) * e + (p["ay"] / k) * tau
    if p["shape"] == "bubble":
        x += math.sin(tau * 7.0 + p["ph"]) * 3.2 * min(1.0, tau)
    r = max(0.4, p["r0"] + p["grow"] * u)
    a = p["alpha"] * min(1.0, tau / 0.06) * (1.0 - u) ** 1.4
    return x, y, r, a


def contact_events_active(events: list[dict], t: float, horizon: float = 3.0) -> list[dict]:
    return [e for e in events if 0.0 <= t - e["t"] <= horizon]


def draw_contact_events(ctx, events: list[dict], t: float):
    """Flat-fill particles + wall crack decals for every contact event active at time t (no strokes)."""
    for ev in contact_events_active(events, t):
        tau = t - ev["t"]
        for p in _cached_particles(ev["kind"], round(ev["t"], 3), round(ev["x"], 1), round(ev["y"], 1),
                                   round(float(ev.get("scale", 1.0)), 3), round(float(ev.get("strength", 1.0)), 3)):
            st = particle_state(p, tau)
            if st is None:
                continue
            x, y, r, a = st
            sh = p["shape"]
            if sh == "bubble":
                ctx.set_source_rgba(0.80, 0.97, 1.0, a * 0.55)
                ctx.arc(x, y, r, 0, math.tau)
                ctx.fill()
                ctx.set_source_rgba(1.0, 1.0, 1.0, a * 0.8)
                ctx.arc(x - r * 0.3, y - r * 0.3, r * 0.32, 0, math.tau)
                ctx.fill()
            elif sh in ("silt", "sand"):
                col = (0.80, 0.68, 0.48) if sh == "sand" else (0.52, 0.66, 0.72)
                g = cairo.RadialGradient(x, y, 0.0, x, y, r)
                g.add_color_stop_rgba(0.0, col[0], col[1], col[2], a)
                g.add_color_stop_rgba(1.0, col[0], col[1], col[2], 0.0)
                ctx.set_source(g)
                ctx.arc(x, y, r, 0, math.tau)
                ctx.fill()
            elif sh == "debris":
                ctx.save()
                ctx.translate(x, y)
                ctx.rotate(p["rot"] + tau * 6.0)
                ctx.move_to(-r, -r * 0.6)
                ctx.line_to(r * 0.9, -r * 0.4)
                ctx.line_to(r * 0.3, r)
                ctx.close_path()
                ctx.set_source_rgba(0.34, 0.42, 0.52, a)
                ctx.fill()
                ctx.restore()
            else:
                col = (0.45, 0.98, 1.0) if sh == "spark" else (0.88, 0.98, 1.0)
                ctx.set_source_rgba(col[0], col[1], col[2], a)
                ctx.arc(x, y, r, 0, math.tau)
                ctx.fill()
        n_cr = EVENT_KINDS[ev["kind"]]["cracks"]
        if n_cr and tau < 6.0:
            _draw_crack_decals(ctx, ev, tau, n_cr)


@lru_cache(maxsize=512)
def _cached_particles(kind, t, x, y, scale, strength):
    return tuple(spawn_particles({"kind": kind, "t": t, "x": x, "y": y, "scale": scale, "strength": strength}))


def _draw_crack_decals(ctx, ev, tau, n):
    """Tapered dark crack wedges radiating from the impact, growing in 0.35 s, fading after 4 s."""
    rng = np.random.default_rng(_event_seed(ev) ^ 0x5A5A)
    grow = smooth01(tau / 0.35)
    fade = 1.0 - smooth01((tau - 4.0) / 2.0)
    sc = float(ev.get("scale", 1.0))
    for _ in range(n):
        ang = rng.uniform(math.pi * 0.05, math.pi * 0.95) * (-1.0 if rng.random() < 0.7 else 1.0)
        length, w0 = rng.uniform(26.0, 54.0) * sc * grow, rng.uniform(2.4, 4.0) * sc
        pts = [(ev["x"], ev["y"])]
        a = ang
        for _s in range(5):
            a += rng.uniform(-0.4, 0.4)
            px, py = pts[-1]
            pts.append((px + math.cos(a) * length / 5.0, py + math.sin(a) * length / 5.0))
        nx, ny = -math.sin(ang), math.cos(ang)
        ctx.move_to(pts[0][0] + nx * w0 * 0.5, pts[0][1] + ny * w0 * 0.5)
        for i, (px, py) in enumerate(pts[1:], 1):
            wv = w0 * 0.5 * (1.0 - i / len(pts))
            ctx.line_to(px + nx * wv, py + ny * wv)
        for i in range(len(pts) - 1, -1, -1):
            wv = w0 * 0.5 * (1.0 - i / len(pts))
            ctx.line_to(pts[i][0] - nx * wv, pts[i][1] - ny * wv)
        ctx.close_path()
        ctx.set_source_rgba(0.01, 0.03, 0.08, 0.85 * fade)
        ctx.fill()


def events_cover_beats(events: list[dict], beats: dict, tol: float = 0.35) -> dict:
    """Each named action beat time must have >= 1 contact event (with live particles) within tol seconds."""
    per_beat, missing = {}, []
    for name, bt in beats.items():
        hits = [e for e in events if abs(e["t"] - bt) <= tol]
        n_part = sum(len(spawn_particles(e)) for e in hits)
        per_beat[name] = {"t": round(bt, 3), "events": len(hits), "particles": n_part}
        if not hits or n_part == 0:
            missing.append(name)
    return {"passed": not missing, "per_beat": per_beat, "missing": missing}


# ----------------------------------------------------------------------------- detectors

def audit_craft_layers(frame_rgb: np.ndarray, arena: str, min_hf_std: float = 2.0, band=None) -> dict:
    """Layer registry completeness + procedural texture variance inside the mid-layer band.
    band: list of (x0, y0, x1, y1) fractions; default = both wall columns (outer 22%, 25%..82% height)."""
    band = band or [(0.0, 0.25, 0.22, 0.82), (0.78, 0.25, 1.0, 0.82)]
    gray = cv2.cvtColor(np.ascontiguousarray(frame_rgb[:, :, :3]), cv2.COLOR_RGB2GRAY).astype(np.float32)
    hf = gray - cv2.GaussianBlur(gray, (0, 0), 2.0)
    hh, ww = gray.shape
    stds = []
    for x0, y0, x1, y1 in band:
        reg = hf[int(y0 * hh):int(y1 * hh), int(x0 * ww):int(x1 * ww)]
        stds.append(float(reg.std()) if reg.size else 0.0)
    errs = validate_layers(arena)
    return {
        "passed": bool(not errs and max(stds) >= min_hf_std),
        "layers_registered": layer_count(arena),
        "layer_errors": errs,
        "texture_hf_std": [round(s, 3) for s in stds],
        "min_required_hf_std": min_hf_std,
    }
