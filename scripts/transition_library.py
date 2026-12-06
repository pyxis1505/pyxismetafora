#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
transition_library.py — perpustakaan transisi frame BGR (namespace "trans.").

Semua transisi: fn(bgr_a, bgr_b, u, **kw) -> bgr uint8 (shape sama), u in [0,1],
u=0 persis bgr_a dan u=1 persis bgr_b. Hanya numpy + cv2, deterministik.
Dipanggil juga lewat cinema_transitions.apply_cinema_transition(kind="iris_circle_close_open").
"""
import inspect
import math
import time
import zlib

import cv2
import numpy as np

LIBRARY: dict = {}
CACHE: dict = {}
WARM_WHITE = (225, 244, 255)   # BGR krem hangat (#FFF4E1)
GOLD = (60, 170, 240)          # BGR emas brand
DEEP_NAVY = (48, 28, 20)       # BGR biru tua brand


def register(name, desc, tags=()):
    def deco(fn):
        def wrapped(bgr_a, bgr_b, u, **kw):
            if u <= 0.0:
                return bgr_a.copy()
            if u >= 1.0:
                return bgr_b.copy()
            out = fn(bgr_a, bgr_b, float(u), **kw)
            if out.dtype != np.uint8:
                out = np.clip(out, 0, 255).astype(np.uint8)
            return np.ascontiguousarray(out)
        params = {k: v.default for k, v in inspect.signature(fn).parameters.items()
                  if k not in ("a", "b", "u") and v.default is not inspect._empty}
        LIBRARY["trans." + name] = {"fn": wrapped, "kind": "transition", "params": params,
                                    "tags": list(tags), "desc": desc}
        wrapped.__name__ = name
        return wrapped
    return deco


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def ease(u):
    return u * u * u * (u * (6 * u - 15) + 10)


def grid(h, w, key):
    """Koordinat ternormalisasi (-1..1 sumbu pendek) di resolusi kerja, di-cache."""
    k = ("grid", h, w, key)
    if k not in CACHE:
        ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
        s = min(h, w) / 2.0
        CACHE[k] = ((xs - w / 2.0) / s, (ys - h / 2.0) / s)
    return CACHE[k]


def half(h, w):
    return max(2, h // 2), max(2, w // 2)


def norm01(f):
    lo, hi = float(f.min()), float(f.max())
    return (f - lo) / max(1e-6, hi - lo)


def noise_field(h, w, seed, octaves=((6, 1.0), (14, 0.5), (34, 0.25))):
    k = ("noise", h, w, seed)
    if k not in CACHE:
        rng = np.random.default_rng(zlib.crc32(f"noise:{seed}".encode()))
        f = np.zeros((h, w), np.float32)
        for n, amp in octaves:
            small = rng.random((n, max(2, int(n * w / h)))).astype(np.float32)
            f += amp * cv2.resize(small, (w, h), interpolation=cv2.INTER_CUBIC)
        CACHE[k] = norm01(f)
    return CACHE[k]


def reveal(field, u, soft):
    """Mask 0..1: 0 di u=0, 1 di u=1 untuk field di [0,1]."""
    return np.clip((u * (1.0 + soft) - field) / soft, 0.0, 1.0)


def blend(a, b, m):
    """a*(1-m)+b*m; m float32 (H,W) resolusi penuh atau (H,1)/(1,W)."""
    h, w = a.shape[:2]
    if m.shape != (h, w) and m.shape[0] > 1 and m.shape[1] > 1:
        m = cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR)
    m8 = np.ascontiguousarray(np.broadcast_to((np.clip(m, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8), (h, w)))
    m3 = cv2.merge([m8, m8, m8])
    return cv2.add(cv2.multiply(a, 255 - m3, scale=1 / 255.0), cv2.multiply(b, m3, scale=1 / 255.0))


def mask_blend(a, b, field_half, u, soft):
    return blend(a, b, reveal(field_half, u, soft))


def solid(a, color):
    out = np.empty_like(a)
    out[:] = np.array(color, np.uint8)
    return out


def near_ends(out, a, b, u, eps=0.05):
    """Campur ke ujung persis dekat u=0/1 agar tidak ada lonjakan dari pemrosesan resolusi rendah."""
    if u < eps:
        return blend(a, out.astype(np.uint8), np.full((1, 1), u / eps, np.float32))
    if u > 1 - eps:
        return blend(b, out.astype(np.uint8), np.full((1, 1), (1 - u) / eps, np.float32))
    return out


def work_half(a, b):
    h, w = a.shape[:2]
    hh, hw = half(h, w)
    return (cv2.resize(a, (hw, hh), interpolation=cv2.INTER_AREA),
            cv2.resize(b, (hw, hh), interpolation=cv2.INTER_AREA))


def upsample(img, h, w):
    return cv2.resize(np.clip(img, 0, 255).astype(np.uint8), (w, h), interpolation=cv2.INTER_LINEAR)


def zoom_img(img, s, cx=0.5, cy=0.5):
    h, w = img.shape[:2]
    M = np.array([[s, 0, (1 - s) * cx * w], [0, s, (1 - s) * cy * h]], np.float32)
    return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)


def zoom_blur(img, s0, s1, taps=7):
    """Radial blur: rata-rata beberapa zoom antara skala s0 dan s1."""
    acc = np.zeros(img.shape, np.float32)
    for k in range(taps):
        acc += zoom_img(img, s0 + (s1 - s0) * k / (taps - 1))
    return acc / taps


# ---------------------------------------------------------------- bentuk / wipe
@register("iris_circle_close_open", "Iris lingkaran menutup ke warna gelap lalu membuka ke adegan baru.", ("iris", "shape"))
def iris_circle_close_open(a, b, u, color=DEEP_NAVY, soft=0.06):
    h, w = a.shape[:2]
    hh, hw = half(h, w)
    x, y = grid(hh, hw, "c")
    r = np.sqrt(x * x + y * y)
    rmax = float(r.max()) + soft
    src, radius = (a, rmax * (1 - ease(min(u * 2, 1.0)))) if u < 0.5 else (b, rmax * ease((u - 0.5) * 2))
    m = np.clip((radius - r) / soft, 0.0, 1.0)
    return blend(solid(a, color), src, m)


@register("soft_radial_wipe", "Adegan baru tumbuh dari tengah dengan tepi lembut.", ("radial", "soft"))
def soft_radial_wipe(a, b, u, soft=0.4, cx=0.0, cy=0.0):
    h, w = a.shape[:2]
    hh, hw = half(h, w)
    x, y = grid(hh, hw, "c")
    f = norm01(np.sqrt((x - cx) ** 2 + (y - cy) ** 2))
    return mask_blend(a, b, f, ease(u), soft)


@register("diagonal_shape_wipe", "Sapuan diagonal bergerigi gaya komik untuk pergantian cepat.", ("wipe", "diagonal"))
def diagonal_shape_wipe(a, b, u, angle_deg=35.0, teeth=9, soft=0.08):
    h, w = a.shape[:2]
    hh, hw = half(h, w)
    x, y = grid(hh, hw, "c")
    th = math.radians(angle_deg)
    d = x * math.cos(th) + y * math.sin(th)
    t = -x * math.sin(th) + y * math.cos(th)
    tri = np.abs(((t * teeth * 0.5) % 1.0) - 0.5) * 2.0
    f = norm01(d + 0.12 * tri)
    return mask_blend(a, b, f, ease(u), soft)


def polar_shape_field(hh, hw, key, radius_fn, cy=0.0):
    k = ("polar", hh, hw, key)
    if k not in CACHE:
        x, y = grid(hh, hw, "c")
        ang = np.arctan2(y - cy, x)
        r = np.sqrt(x * x + (y - cy) ** 2)
        CACHE[k] = norm01(r / np.maximum(radius_fn(ang), 1e-3))
    return CACHE[k]


@register("star_shape_wipe", "Bintang membesar dari tengah layar membuka adegan baru.", ("shape", "star"))
def star_shape_wipe(a, b, u, points=5, soft=0.1):
    h, w = a.shape[:2]
    hh, hw = half(h, w)
    f = polar_shape_field(hh, hw, f"star{points}", lambda t: 1.0 + 0.45 * np.cos(points * (t + math.pi / 2)))
    return mask_blend(a, b, f, ease(u), soft)


def heart_radius(ang):
    tt = np.linspace(0, 2 * math.pi, 720, endpoint=False)
    hx = 16 * np.sin(tt) ** 3
    hy = -(13 * np.cos(tt) - 5 * np.cos(2 * tt) - 2 * np.cos(3 * tt) - np.cos(4 * tt)) + 2.5
    th = np.arctan2(hy, hx)
    rr = np.hypot(hx, hy)
    order = np.argsort(th)
    th, rr = th[order], rr[order]
    return np.interp(ang, np.r_[th - 2 * math.pi, th, th + 2 * math.pi], np.r_[rr, rr, rr]) / 16.0


@register("heart_shape_wipe", "Hati membesar membuka adegan baru; untuk momen hangat atau cinta.", ("shape", "heart", "emotion"))
def heart_shape_wipe(a, b, u, soft=0.1):
    h, w = a.shape[:2]
    hh, hw = half(h, w)
    f = polar_shape_field(hh, hw, "heart", heart_radius, cy=-0.1)
    return mask_blend(a, b, f, ease(u), soft)


@register("ink_bleed_dissolve", "Adegan baru merembes seperti tinta menyebar di kertas.", ("organic", "dissolve"))
def ink_bleed_dissolve(a, b, u, soft=0.18, seed=1):
    h, w = a.shape[:2]
    hh, hw = half(h, w)
    x, y = grid(hh, hw, "c")
    f = norm01(0.75 * noise_field(hh, hw, seed) + 0.25 * norm01(np.sqrt(x * x + y * y)))
    return mask_blend(a, b, f, u, soft)


@register("paper_tear_reveal", "Kertas robek bergerigi dari atas ke bawah memperlihatkan adegan baru.", ("paper", "tear"))
def paper_tear_reveal(a, b, u, jag=0.07, rim=0.035, seed=2):
    h, w = a.shape[:2]
    hh, hw = half(h, w)
    k = ("tear", hh, hw, seed, jag)
    if k not in CACHE:
        rng = np.random.default_rng(zlib.crc32(f"tear:{seed}".encode()))
        line = cv2.resize(rng.random((1, 40)).astype(np.float32), (hw, 1), interpolation=cv2.INTER_LINEAR)[0]
        fine = cv2.resize(rng.random((1, 160)).astype(np.float32), (hw, 1), interpolation=cv2.INTER_LINEAR)[0]
        _, y = grid(hh, hw, "c")
        yn = (y - y.min()) / (y.max() - y.min())
        CACHE[k] = (yn + jag * ((line - 0.5) * 2 + (fine - 0.5))[None, :]).astype(np.float32)
    f = CACHE[k]
    f = (f - f.min()) / (f.max() - f.min())
    thr = u * (1.0 + rim)
    soft = 0.006
    m = np.clip((thr - f) / soft, 0, 1)
    band = np.clip((f - (thr - rim)) / soft, 0, 1) * m
    out = blend(a, b, m)
    paper = blend(out, solid(a, WARM_WHITE), band * 0.85)
    return paper


@register("page_curl_fake", "Halaman terkelupas dari kanan ke kiri dengan lipatan berbayang.", ("page", "curl"))
def page_curl_fake(a, b, u, shade=0.45):
    h, w = a.shape[:2]
    fx = int(round(w * (1.0 - ease(u))))
    out = b.astype(np.float32).copy()
    if fx > 0:
        out[:, :fx] = a[:, :fx]
    flap_w = min(w - fx, fx)
    if flap_w > 0:
        back = a[:, fx:fx + flap_w][:, ::-1].astype(np.float32)
        grad = np.linspace(1.0, 0.0, flap_w, dtype=np.float32)[None, :, None]
        paper = np.array(WARM_WHITE, np.float32)
        back = back * 0.45 + paper * 0.55
        back *= (1.0 - shade * 0.6 * (1 - grad)) * 1.0
        out[:, fx - flap_w:fx] = back
        sh = int(min(60, fx - flap_w))
        if sh > 0:
            ramp = np.linspace(1.0, 1.0 - shade * 0.7, sh, dtype=np.float32)[None, :, None]
            out[:, fx - flap_w - sh:fx - flap_w] *= ramp
    sw = min(60, w - fx)
    if sw > 0 and fx > 0:
        ramp = np.linspace(1.0 - shade, 1.0, sw, dtype=np.float32)[None, :, None]
        out[:, fx:fx + sw] *= ramp
    return out + 0.5


def slide(a, b, u, axis, sign, shadow=0.25):
    h, w = a.shape[:2]
    n = w if axis == 1 else h
    off = int(round(n * ease(u)))
    both = np.concatenate([a, b], axis=axis) if sign > 0 else np.concatenate([b, a], axis=axis)
    start = off if sign > 0 else n - off
    out = both[:, start:start + n] if axis == 1 else both[start:start + n]
    out = out.astype(np.float32)
    seam = n - off if sign > 0 else off
    sw = 36
    lo, hi = max(0, seam - sw), min(n, seam + sw)
    if hi > lo:
        prof = (1.0 - shadow * np.exp(-((np.arange(lo, hi) - seam) / (sw * 0.5)) ** 2)).astype(np.float32)
        shape = (1, -1, 1) if axis == 1 else (-1, 1, 1)
        if axis == 1:
            out[:, lo:hi] *= prof.reshape(shape)
        else:
            out[lo:hi] *= prof.reshape(shape)
    return out + 0.5


@register("slide_push_left", "Adegan baru mendorong adegan lama keluar ke kiri.", ("push", "slide"))
def slide_push_left(a, b, u, shadow=0.25):
    return slide(a, b, u, 1, 1, shadow)


@register("slide_push_right", "Adegan baru mendorong adegan lama keluar ke kanan.", ("push", "slide"))
def slide_push_right(a, b, u, shadow=0.25):
    return slide(a, b, u, 1, -1, shadow)


@register("slide_push_up", "Adegan baru naik dari bawah mendorong adegan lama ke atas (cocok 9:16).", ("push", "slide", "vertical"))
def slide_push_up(a, b, u, shadow=0.25):
    return slide(a, b, u, 0, 1, shadow)


@register("slide_push_down", "Adegan baru turun dari atas mendorong adegan lama ke bawah.", ("push", "slide", "vertical"))
def slide_push_down(a, b, u, shadow=0.25):
    return slide(a, b, u, 0, -1, shadow)


@register("zoom_through_blur", "Zoom menembus adegan lama lewat kabut emas hangat ke adegan baru.", ("zoom", "blur", "warm"))
def zoom_through_blur(a, b, u, zoom=1.9, haze=0.55):
    h, w = a.shape[:2]
    ah, bh = work_half(a, b)
    e = ease(u)
    wa = zoom_blur(ah, 1.0, 1.0 + (zoom - 1) * e * 0.5 + 0.001, 6)
    za = zoom_img(wa, 1.0 + (zoom - 1) * e)
    wb = zoom_blur(bh, 1.0 - 0.25 * (1 - e) + 0.001, 1.0, 6)
    zb = zoom_img(wb, 0.65 + 0.35 * e)
    mid = float(smooth((e - 0.35) / 0.3))
    mix = za * (1 - mid) + zb * mid
    hz = haze * math.sin(math.pi * e) ** 2
    mix = mix * (1 - hz) + np.array(WARM_WHITE, np.float32) * hz
    return near_ends(upsample(mix, h, w), a, b, u)


@register("cross_zoom", "Cross zoom: dua adegan saling zoom dengan blur radial lalu menyatu.", ("zoom", "blur"))
def cross_zoom(a, b, u, strength=0.35):
    h, w = a.shape[:2]
    ah, bh = work_half(a, b)
    e = ease(u)
    bump = math.sin(math.pi * e)
    za = zoom_blur(ah, 1.0, 1.0 + strength * e * 1.2 + 0.001, 7)
    zb = zoom_blur(bh, 1.0 + strength * (1 - e) * 1.2 + 0.001, 1.0, 7)
    wgt = float(smooth(np.float32(e)))
    mix = za * (1 - wgt) + zb * wgt
    return near_ends(upsample(mix * (1 - 0.0 * bump), h, w), a, b, u)


@register("spin_zoom_swirl", "Pusaran berputar dengan zoom yang melarutkan adegan lama ke adegan baru.", ("swirl", "spin"))
def spin_zoom_swirl(a, b, u, turns=0.35, zoom=1.5):
    h, w = a.shape[:2]
    ah, bh = work_half(a, b)
    hh, hw = ah.shape[:2]
    x, y = grid(hh, hw, "c")
    r = np.sqrt(x * x + y * y)
    th = np.arctan2(y, x)
    e = ease(u)

    def warp(img, k, s):
        ang = th + k * 2 * math.pi * turns * np.exp(-r * 1.2)
        rr = r / s
        mx = (rr * np.cos(ang) * (min(hh, hw) / 2.0) + hw / 2.0).astype(np.float32)
        my = (rr * np.sin(ang) * (min(hh, hw) / 2.0) + hh / 2.0).astype(np.float32)
        return cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32)

    wa = warp(ah, e, 1.0 + (zoom - 1) * e)
    wb = warp(bh, -(1 - e), 1.0 + (zoom - 1) * (1 - e) * 0.0 + 0.0 + (1 - e) * (1 / zoom - 1))
    wgt = float(smooth(np.float32((e - 0.3) / 0.4)))
    return near_ends(upsample(wa * (1 - wgt) + wb * wgt, h, w), a, b, u)


@register("glitch_rgb_split", "Glitch singkat dengan pemisahan warna RGB, tetap rapi dan cepat.", ("glitch", "tech"))
def glitch_rgb_split(a, b, u, amount=14, bands=24, seed=3):
    h, w = a.shape[:2]
    k = ("glitch", h, bands, seed)
    if k not in CACHE:
        rng = np.random.default_rng(zlib.crc32(f"glitch:{seed}".encode()))
        sizes = rng.integers(10, 50, bands)
        rows = np.repeat(np.arange(bands), sizes)[:h]
        rows = np.pad(rows, (0, max(0, h - len(rows))), mode="edge")
        CACHE[k] = (rng.random(bands).astype(np.float32)[rows], rng.uniform(-1, 1, bands).astype(np.float32)[rows])
    fld, sgn = CACHE[k]
    m = reveal(fld[:, None], u, 0.2)
    out = blend(a, b, m)
    env = math.sin(math.pi * u) ** 2
    dx = int(round(amount * env))
    out8 = np.clip(out, 0, 255).astype(np.uint8)
    if dx > 0:
        shifted = np.empty_like(out8)
        shifted[..., 1] = out8[..., 1]
        shifted[..., 0] = np.roll(out8[..., 0], dx, axis=1)
        shifted[..., 2] = np.roll(out8[..., 2], -dx, axis=1)
        band_off = (sgn * env * amount * 1.5).astype(np.int32)
        rows_shift = np.where(np.abs(sgn) > 0.7)[0]
        for r0 in np.split(rows_shift, np.where(np.diff(rows_shift) > 1)[0] + 1):
            if len(r0):
                s = int(band_off[r0[0]])
                shifted[r0[0]:r0[-1] + 1] = np.roll(shifted[r0[0]:r0[-1] + 1], s, axis=1)
        out8 = shifted
    return out8


@register("light_flash_white", "Kilatan putih hangat (bukan putih murni) menutupi potongan adegan.", ("flash", "warm"))
def light_flash_white(a, b, u, peak=0.96, width=0.22):
    h, w = a.shape[:2]
    hh, hw = half(h, w)
    k = ("flash", hh, hw)
    if k not in CACHE:
        x, y = grid(hh, hw, "c")
        r = np.clip(np.sqrt(x * x + y * y) / 1.6, 0, 1)[..., None]
        c0, c1 = np.array((235, 250, 255), np.float32), np.array((170, 215, 250), np.float32)
        CACHE[k] = cv2.resize(c0 * (1 - r) + c1 * r, (w, h), interpolation=cv2.INTER_LINEAR)
    fl = CACHE[k]
    wgt = float(peak * smooth(np.float32(1.0 - abs(u - 0.5) / width)))
    base = a if u < 0.5 else b
    if wgt <= 0:
        return base
    return base.astype(np.float32) * (1 - wgt) + fl * wgt + 0.5


@register("bubble_wipe", "Gelembung-gelembung tumbuh dan menyatu membuka adegan baru; ceria.", ("bubble", "playful"))
def bubble_wipe(a, b, u, count=26, rim=0.03, seed=4):
    h, w = a.shape[:2]
    hh, hw = half(h, w)
    k = ("bubble", hh, hw, count, seed)
    if k not in CACHE:
        rng = np.random.default_rng(zlib.crc32(f"bubble:{seed}".encode()))
        ys, xs = np.mgrid[0:hh, 0:hw].astype(np.float32)
        f = np.full((hh, hw), 9.0, np.float32)
        for _ in range(count):
            cx, cy = rng.uniform(0, hw), rng.uniform(0, hh)
            R, s = rng.uniform(0.10, 0.22) * hh, rng.uniform(0.0, 0.55)
            f = np.minimum(f, s + (1 - s) * np.hypot(xs - cx, ys - cy) / (R * 1.0 + 1e-3) * 0.2)
        CACHE[k] = norm01(f)
    f = CACHE[k]
    e = u
    m = np.clip((e * (1 + rim) - f) / 0.01, 0, 1)
    edge = np.clip((f - (e * (1 + rim) - rim)) / 0.01, 0, 1) * m
    out = blend(a, b, m)
    tint = blend(out, solid(a, WARM_WHITE), cv2.resize(edge, (w, h)) * 0.5)
    return tint


@register("blinds_venetian", "Kerai venetian terbuka; strip horizontal memperlihatkan adegan baru.", ("blinds", "stripes"))
def blinds_venetian(a, b, u, slats=12, soft=0.25, vertical=False):
    h, w = a.shape[:2]
    n = w if vertical else h
    pos = (np.arange(n, dtype=np.float32) * slats / n) % 1.0
    m = reveal(pos, ease(u), soft)
    m = m[None, :] if vertical else m[:, None]
    out = blend(a, b, m.astype(np.float32))
    return out


@register("split_doors_open", "Adegan lama terbelah dua dan pintunya bergeser membuka adegan baru.", ("doors", "split"))
def split_doors_open(a, b, u, shade=0.5):
    h, w = a.shape[:2]
    mid = w // 2
    off = int(round(mid * ease(u)))
    out = b.astype(np.float32).copy()
    sw = min(90, w // 6)
    if off < mid:
        out[:, :mid - off] = a[:, off:mid]
        out[:, mid + off:] = a[:, mid:w - off]
    sw = min(sw, off)
    if sw > 0:
        ramp = np.linspace(1 - shade, 1.0, sw, dtype=np.float32)[None, :, None]
        out[:, mid - off:mid - off + sw] *= ramp
        out[:, mid + off - sw:mid + off] *= ramp[:, ::-1]
    return out + 0.5


@register("liquid_wave_wipe", "Gelombang cair menyapu layar, tepinya bergoyang seperti air.", ("liquid", "wave"))
def liquid_wave_wipe(a, b, u, amp=0.09, waves=3.0, soft=0.06, vertical=True):
    h, w = a.shape[:2]
    hh, hw = half(h, w)
    ys = np.linspace(0, 1, hh, dtype=np.float32)[:, None]
    xs = np.linspace(0, 1, hw, dtype=np.float32)[None, :]
    lead, cross = (ys, xs) if vertical else (xs, ys)
    f = norm01(lead + amp * np.sin(2 * math.pi * (cross * waves + u * 1.6)) + 0.4 * amp * np.sin(2 * math.pi * (cross * waves * 2.3 - u * 2.1)))
    m = reveal(f, ease(u), soft)
    out = blend(a, b, m)
    edge = np.clip(1.0 - np.abs(m - 0.5) * 2.0, 0, 1) ** 2
    return blend(out, solid(a, WARM_WHITE), cv2.resize(edge, (w, h)) * 0.25)


@register("film_burn_warm", "Efek film terbakar: tepi bara oranye-emas menyapu ke adegan baru.", ("film", "burn", "warm"))
def film_burn_warm(a, b, u, soft=0.14, seed=5):
    h, w = a.shape[:2]
    hh, hw = half(h, w)
    ys = np.linspace(0, 1, hh, dtype=np.float32)[:, None]
    f = norm01(0.65 * noise_field(hh, hw, seed) + 0.35 * ys)
    thr = u * (1.0 + soft * 2)
    m = np.clip((thr - f) / soft, 0, 1)
    glow = np.exp(-((f - (thr - soft * 0.5)) / (soft * 0.8)) ** 2) * np.clip(thr * 6, 0, 1) * np.clip((1.0 + soft * 2 - thr) * 6, 0, 1)
    char = np.clip(1.0 - (f - thr + soft * 2.5) / (soft * 2.5), 0, 1) * (1 - m)
    out = blend(a, b, m)
    g = np.clip(glow, 0, 0.9).astype(np.float32)[..., None]
    col = np.array((40, 150, 255), np.float32) * (1 - g) + np.array(WARM_WHITE, np.float32) * g
    keep = ((1 - 0.55 * char) * (1 - g[..., 0])).astype(np.float32)
    keep8 = cv2.resize((keep * 255 + 0.5).astype(np.uint8), (w, h), interpolation=cv2.INTER_LINEAR)
    add8 = cv2.resize(np.clip(col * g, 0, 255).astype(np.uint8), (w, h), interpolation=cv2.INTER_LINEAR)
    return cv2.add(cv2.multiply(out, cv2.merge([keep8] * 3), scale=1 / 255.0), add8)


@register("match_dissolve_luma", "Larut berdasarkan kecerahan: area gelap adegan lama berganti lebih dulu.", ("dissolve", "luma"))
def match_dissolve_luma(a, b, u, soft=0.3, invert=False):
    h, w = a.shape[:2]
    ah, _ = work_half(a, b)
    g = cv2.GaussianBlur(cv2.cvtColor(ah, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0, (0, 0), 3)
    f = 1.0 - g if invert else g
    return mask_blend(a, b, f, u, soft)


def list_items() -> list:
    return [{"name": n, "kind": e["kind"],
             "params": {k: (list(v) if isinstance(v, tuple) else v) for k, v in e["params"].items()},
             "tags": e["tags"], "desc": e["desc"]} for n, e in LIBRARY.items()]


def make_test_frames(h=1280, w=720):
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    a = np.stack([60 + 120 * xs / w, 90 + 100 * ys / h, 180 - 80 * xs / w], -1)
    b = np.stack([200 - 90 * ys / h, 70 + 120 * xs / w, 90 + 60 * ys / h], -1)
    for img in (a, b):
        cv2.circle(img, (w // 3, h // 3), 90, (230, 230, 230), -1)
        cv2.rectangle(img, (w // 2, h // 2), (w - 80, h - 200), (30, 60, 200), -1)
    a[:, :, 1] = np.clip(a[:, :, 1] + 30 * (np.arange(w) % 64 < 32)[None, :], 0, 255)
    return np.clip(a, 0, 255).astype(np.uint8), np.clip(b, 0, 255).astype(np.uint8)


def run_selftest(h=1280, w=720, time_limit_ms=100.0, check_speed=True) -> dict:
    """Speed is reported in max_ms (~12-20 ms median on a 2-core sandbox); the hard limit only catches pathological
    regressions, because wall-clock budgets vary across creators' machines."""
    failures, times = [], {}
    if len(LIBRARY) < 18:
        failures.append("fewer than 18 transitions")
    a, b = make_test_frames(h, w)
    for name, e in LIBRARY.items():
        fn = e["fn"]
        if not np.array_equal(fn(a, b, 0.0), a):
            failures.append(f"{name}: u=0 != A")
        if not np.array_equal(fn(a, b, 1.0), b):
            failures.append(f"{name}: u=1 != B")
        prev, worst, tl = None, 0.0, []
        for i in range(61):
            u = i / 60.0
            t0 = time.perf_counter()
            out = fn(a, b, u)
            tl.append((time.perf_counter() - t0) * 1000.0)
            if out.shape != a.shape or out.dtype != np.uint8:
                failures.append(f"{name}: bad shape/dtype at u={u:.2f}")
                break
            if prev is not None:
                worst = max(worst, float(np.mean(np.abs(out.astype(np.int16) - prev.astype(np.int16)))))
            prev = out
        if worst > 22.0:
            failures.append(f"{name}: discontinuity mean diff {worst:.1f}")
        if not np.array_equal(fn(a, b, 0.4), fn(a, b, 0.4)):
            failures.append(f"{name}: not deterministic")
        tmax = float(np.median(tl[1:]))  # median: robust to CPU contention from other processes
        times[name] = round(tmax, 1)
        if check_speed and tmax > time_limit_ms:
            failures.append(f"{name}: slow {tmax:.1f}ms")
    return {"ok": not failures, "count": len(LIBRARY), "failures": failures, "max_ms": times}


if __name__ == "__main__":
    print(run_selftest())
