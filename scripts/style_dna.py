#!/usr/bin/env python3
"""
style_dna.py — PyxisMetafora v17.0.0 Style DNA tokens, component registry & style-adherence detectors.

Every NEW visual element (prop, creature, world piece, HUD widget, effect) should be registered here with
`@register_component(...)` so it is automatically audited against the channel's signature look:
  * palette adherence  — opaque pixels must sit on brand palette colours or their shade/tint ramps,
  * lineless           — world/character art must not carry dark outline rings (Kurzgesagt lineless vector),
  * saturation band    — mean saturation inside the gold_benchmark_v1428 band,
  * determinism        — two renders with identical inputs are pixel-identical (no unseeded randomness),
  * coverage           — the component actually draws something inside its declared box.
`audit_all_components()` is executed by selftest_studio.py, so an off-style component fails the suite.
"""
import math
import sys
from pathlib import Path

import cairo
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import props_and_widgets as pw
import kurzgesagt_lighting as kl

# Single source of truth for brand-level rules. Episode modes and new components read these
# instead of re-declaring their own magic numbers.
BRAND_RULES = {
    "canvas": (720, 1280),
    "fps": 60,
    "loudness_lufs": -14.0,
    "safe_top_frac": 0.12,
    "safe_bottom_frac": 0.18,
    "hero_height_frac": {"wide": 0.12, "medium": 0.18, "close": 0.22, "living_world": (0.22, 0.32)},
    "max_static_s": 5.0,
    "gold_saturation": 123.3,
    "max_saturation_delta": 78.0,
    "min_palette_adherence": 0.60,
    "max_outline_ratio": 0.35,
    "palette_tolerance_lab": 12.0,
    "max_neon_frac": 0.15,
    "font_roles": ("display", "watermark"),
}

COMPONENT_LAYERS = ("backdrop", "midground", "interaction", "character", "prop", "foreground", "hud", "fx")
COMPONENT_REGISTRY: dict[str, dict] = {}


def hex_to_rgb(h: str) -> tuple[float, float, float]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


GOLD_STILLS_DIR = SCRIPT_DIR.parent / "assets" / "demo_stills"
_GOLD_CACHE: dict[int, list] = {}


def gold_palette(k: int = 48) -> list[tuple[float, float, float]]:
    """Palette learned (deterministic k-means) from every approved still in assets/demo_stills/.
    Adding a new approved frame there extends the style reference without code changes."""
    if k in _GOLD_CACHE:
        return _GOLD_CACHE[k]
    import cv2
    samples = []
    for p in sorted(GOLD_STILLS_DIR.glob("*.png")):
        img = cv2.imread(str(p))
        if img is None:
            continue
        small = cv2.resize(img, (180, 320), interpolation=cv2.INTER_AREA)
        samples.append(small.reshape(-1, 3)[:, ::-1].astype(np.float32) / 255.0)
    if not samples:
        _GOLD_CACHE[k] = []
        return []
    data = np.concatenate(samples)
    cv2.setRNGSeed(1505)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 1e-4)
    _, _, centers = cv2.kmeans(data, k, None, crit, 3, cv2.KMEANS_PP_CENTERS)
    _GOLD_CACHE[k] = [tuple(float(v) for v in c) for c in centers]
    return _GOLD_CACHE[k]


def brand_palette() -> list[tuple[float, float, float]]:
    """All brand colours (gold-still palette + mood palettes + biome presets + series colours), de-duplicated."""
    cols = list(gold_palette())

    def _collect(v):
        if isinstance(v, str) and v.startswith("#") and len(v) == 7:
            cols.append(hex_to_rgb(v))
        elif isinstance(v, (list, tuple)):
            for x in v:
                _collect(x)
        elif isinstance(v, dict):
            for x in v.values():
                _collect(x)

    _collect(pw.COLOR_PALETTES)
    _collect(kl.BIOME_PRESETS)
    _collect(getattr(pw, "SERIES_CODING", {}))
    # Skin/clothing neutrals used by studio_interior_rig presets
    for h in ("#F2C6A0", "#D9A27A", "#8D5A3B", "#F8FAFC", "#1E293B", "#E2E8F0"):
        cols.append(hex_to_rgb(h))
    uniq = []
    for c in cols:
        if all(max(abs(c[i] - u[i]) for i in range(3)) > 0.01 for u in uniq):
            uniq.append(c)
    return uniq


def _rgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """rgb float array (...,3) in 0..1 -> CIE Lab (D65)."""
    a = np.where(rgb > 0.04045, ((rgb + 0.055) / 1.055) ** 2.4, rgb / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = a @ m.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16.0 / 116.0)
    L = 116.0 * f[..., 1] - 16.0
    A = 500.0 * (f[..., 0] - f[..., 1])
    B = 200.0 * (f[..., 1] - f[..., 2])
    return np.stack([L, A, B], axis=-1)


def biome_palette(biome: str) -> list[tuple[float, float, float]]:
    """Palette of one biome/mood preset plus rig neutrals — the tight palette a scene component should use."""
    src = kl.BIOME_PRESETS.get(biome) or pw.COLOR_PALETTES.get(biome)
    if src is None:
        raise KeyError(f"Unknown biome/palette '{biome}'")
    cols = []
    for v in src.values():
        for h in (v if isinstance(v, (list, tuple)) else (v,)):
            cols.append(hex_to_rgb(h))
    return cols + list(gold_palette()) + [hex_to_rgb(h) for h in ("#F2C6A0", "#D9A27A", "#8D5A3B", "#F8FAFC", "#1E293B", "#FFD166", "#2CE6B8", "#FF4D6D")]


def neon_fraction(rgb_pixels: np.ndarray) -> float:
    """Share of garish pure-primary pixels (max channel ~1, min channel ~0) — outside the soft brand look."""
    if len(rgb_pixels) == 0:
        return 0.0
    px = rgb_pixels.reshape(-1, 3)
    return float(np.mean((px.max(axis=1) > 0.96) & (px.min(axis=1) < 0.06)))


def palette_adherence(rgb_pixels: np.ndarray, tol: float | None = None, palette=None) -> float:
    """Fraction of pixels within `tol` Lab units of a palette colour's shade ramp (colour -> black) or
    tint ramp (colour -> white). Shading/lighting is allowed; foreign hues are not."""
    tol = BRAND_RULES["palette_tolerance_lab"] if tol is None else tol
    if len(rgb_pixels) == 0:
        return 0.0
    px = rgb_pixels.reshape(-1, 3)
    if len(px) > 6000:
        idx = np.linspace(0, len(px) - 1, 6000).astype(int)
        px = px[idx]
    lab = _rgb_to_lab(px)
    pal = _rgb_to_lab(np.array(palette if palette is not None else brand_palette()))
    ends = _rgb_to_lab(np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0]]))
    best = np.full(len(lab), np.inf)
    for p in pal:
        for e in ends:
            seg = e - p
            denom = float(seg @ seg) or 1e-9
            u = np.clip(((lab - p) @ seg) / denom, 0.0, 1.0)
            d = np.linalg.norm(lab - (p + u[:, None] * seg), axis=1)
            best = np.minimum(best, d)
    return float(np.mean(best <= tol))


def outline_ratio(rgba: np.ndarray) -> float:
    """Lineless detector: share of the silhouette boundary that is a thin ring much darker than the
    fill just inside it (i.e. a drawn outline)."""
    import cv2
    alpha = rgba[..., 3]
    mask = (alpha > 200).astype(np.uint8)
    if mask.sum() < 50:
        return 0.0
    k = np.ones((3, 3), np.uint8)
    inner1 = cv2.erode(mask, k, iterations=3)
    inner2 = cv2.erode(mask, k, iterations=6)
    inner3 = cv2.erode(mask, k, iterations=10)
    ring = (mask - inner1).astype(bool)
    core_band = (inner2 - inner3).astype(bool)
    if ring.sum() < 20 or core_band.sum() < 20:
        return 0.0
    lum = 0.299 * rgba[..., 0] + 0.587 * rgba[..., 1] + 0.114 * rgba[..., 2]
    ring_l = cv2.blur(np.where(ring, lum, 0).astype(np.float32), (15, 15))
    ring_n = cv2.blur(ring.astype(np.float32), (15, 15))
    core_l = cv2.blur(np.where(core_band, lum, 0).astype(np.float32), (15, 15))
    core_n = cv2.blur(core_band.astype(np.float32), (15, 15))
    sel = ring & (core_n > 0.05)
    if sel.sum() == 0:
        return 0.0
    ring_mean = ring_l[sel] / np.maximum(ring_n[sel], 1e-6)
    core_mean = core_l[sel] / np.maximum(core_n[sel], 1e-6)
    return float(np.mean((core_mean - ring_mean) > 60.0))


def register_component(name: str, layer: str, box: tuple[int, int] = (240, 240), allow_outline: bool = False,
                       tags: tuple[str, ...] = (), sample_kwargs: dict | None = None, biome: str | None = None):
    """Decorator/registrar for a draw function `fn(ctx, x, y, **kw)` drawn centred at (x, y).
    `biome` pins the component to one BIOME_PRESETS/COLOR_PALETTES palette (tight check); None = whole brand palette.
    `allow_outline=True` is only for UI elements that intentionally carry a stroke (bubbles, pills)."""
    if layer not in COMPONENT_LAYERS:
        raise ValueError(f"Unknown layer '{layer}'. Use one of {COMPONENT_LAYERS}")
    if biome is not None:
        biome_palette(biome)

    def deco(fn):
        COMPONENT_REGISTRY[name] = {
            "fn": fn, "layer": layer, "box": tuple(box), "allow_outline": allow_outline,
            "tags": tuple(tags), "sample_kwargs": dict(sample_kwargs or {}), "biome": biome,
        }
        return fn
    return deco


def render_component_rgba(name: str, **override) -> np.ndarray:
    """Renders a registered component on a transparent in-memory surface -> uint8 RGBA (straight alpha)."""
    spec = COMPONENT_REGISTRY[name]
    w, h = spec["box"]
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    ctx = cairo.Context(surf)
    kw = dict(spec["sample_kwargs"])
    kw.update(override)
    spec["fn"](ctx, w * 0.5, h * 0.5, **kw)
    surf.flush()
    buf = np.ndarray((h, w, 4), dtype=np.uint8, buffer=surf.get_data(), strides=(surf.get_stride(), 4, 1)).copy()
    bgra = buf.astype(np.float32)
    a = np.maximum(bgra[..., 3:4], 1.0) / 255.0
    rgb = np.clip(bgra[..., [2, 1, 0]] / a, 0, 255)
    return np.concatenate([rgb, bgra[..., 3:4]], axis=-1).astype(np.uint8)


def audit_component(name: str) -> dict:
    import cv2
    spec = COMPONENT_REGISTRY[name]
    rgba = render_component_rgba(name)
    rgba2 = render_component_rgba(name)
    opaque = rgba[..., 3] > 120
    coverage = float(np.mean(rgba[..., 3] > 8))
    rgb_op = rgba[..., :3][opaque].astype(np.float32) / 255.0
    pal = biome_palette(spec["biome"]) if spec.get("biome") else None
    adher = palette_adherence(rgb_op, palette=pal) if opaque.any() else 0.0
    neon = neon_fraction(rgb_op)
    if opaque.any():
        hsv = cv2.cvtColor(rgba[..., :3][None, opaque][..., ::-1].copy(), cv2.COLOR_BGR2HSV)
        sat = float(np.mean(hsv[..., 1]))
    else:
        sat = 0.0
    out_r = outline_ratio(rgba)
    deterministic = bool(np.array_equal(rgba, rgba2))
    sat_ok = abs(sat - BRAND_RULES["gold_saturation"]) <= BRAND_RULES["max_saturation_delta"] or spec["layer"] in ("fx", "hud")
    ok = (coverage > 0.004 and deterministic and adher >= BRAND_RULES["min_palette_adherence"] and sat_ok
          and neon <= BRAND_RULES["max_neon_frac"]
          and (spec["allow_outline"] or out_r <= BRAND_RULES["max_outline_ratio"]))
    return {"component": name, "layer": spec["layer"], "passed": bool(ok), "coverage": round(coverage, 4),
            "palette_adherence": round(adher, 3), "neon_frac": round(neon, 3), "outline_ratio": round(out_r, 3),
            "mean_saturation": round(sat, 1), "deterministic": deterministic}


def audit_all_components() -> dict:
    register_seed_components()
    rows = [audit_component(n) for n in sorted(COMPONENT_REGISTRY)]
    return {"passed": all(r["passed"] for r in rows), "components": rows}


def register_seed_components():
    """Registers existing signature components as the reference set. Resolved lazily so a renamed
    draw function surfaces as a selftest failure instead of an import-time crash."""
    import importlib
    import arena_ocean_world as aow

    # Library modules register their components at import time.
    for mod_name in ("fx_library", "prop_library", "creature_library", "location_library", "cast_library",
                     "vehicle_library", "street_library", "nature_library", "food_library", "furniture_library",
                     "ui_widget_library"):
        importlib.import_module(mod_name)

    if "abyssal_pearl" not in COMPONENT_REGISTRY:
        register_component("abyssal_pearl", "prop", box=(220, 220), tags=("glow",), biome="ocean",
                           sample_kwargs={"t": 1.0, "intensity": 1.0, "rays": 0.4})(aow.draw_abyssal_pearl)
    if "jellyfish" not in COMPONENT_REGISTRY:
        register_component("jellyfish", "midground", box=(200, 240), tags=("creature", "translucent"),
                           sample_kwargs={"sc": 1.0, "t": 1.0})(aow.draw_jellyfish)
    if "pyxis_diver" not in COMPONENT_REGISTRY:
        import arena_ocean_actors as aoa

        def _diver(ctx, x, y, **kw):
            aoa.draw_pyxis_diver(ctx, x, y + 40, "cons", (0.17, 0.90, 0.72), "CONS", 30.0, 0.8, kw.get("t", 1.0), 0.0,
                                 state="swim", label_scale=0.0)
        register_component("pyxis_diver", "character", box=(320, 320), tags=("rig",))(_diver)
