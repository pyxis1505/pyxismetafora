# PyxisMetafora v17.0.0
"""Foley library (namespace "foley."): procedural everyday-life sounds.

Layered synthesis only (filtered noise, modal resonators, granular textures,
envelopes, doppler). Every sound is deterministic: randomness comes from
default_rng(crc32(name:seed)). No files are written; everything is numpy.

API: LIBRARY, list_items(), synth(name, **kw), render_foley_cues(cues, total_dur, sr),
run_selftest().
"""
import zlib

import numpy as np
from scipy import signal as _sg

SR = 48000
LIBRARY = {}


# ---------------------------------------------------------------- primitives
class Snd(np.ndarray):
    """Array whose + zero-pads the shorter operand, so layered parts can differ in length."""

    def __add__(self, o):
        o = np.asarray(o)
        if o.ndim == 1 and len(o) != len(self):
            m = max(len(o), len(self))
            return np.add(np.pad(np.asarray(self), (0, m - len(self))), np.pad(o, (0, m - len(o)))).view(Snd)
        return np.add(self, o)

    __radd__ = __add__


def nz(r, n):
    return r.standard_normal(n)


def filt(x, kind, f, sr, order=2):
    """Butterworth filter; f is a cutoff (lp/hp) or a (lo, hi) pair (bp)."""
    nyq = 0.46 * sr
    if kind == "bp":
        lo, hi = max(20.0, min(f[0], nyq * 0.9)), min(f[1], nyq)
        if hi <= lo * 1.05:
            hi = min(lo * 1.3, nyq)
        sos = _sg.butter(order, [lo, hi], "bandpass", fs=sr, output="sos")
    else:
        sos = _sg.butter(order, max(20.0, min(f, nyq)), kind, fs=sr, output="sos")
    return _sg.sosfilt(sos, x)


def dec(n, sr, tau):
    return np.exp(-np.arange(n) / (sr * tau))


def smooth_noise(r, n, sr, rate):
    """Slowly varying random curve in about [-1, 1] changing ~rate times/second."""
    k = max(4, int(n / sr * rate) + 4)
    pts = r.uniform(-1, 1, k)
    return np.interp(np.arange(n), np.linspace(0, n, k), pts)


def put(buf, snd, t, sr, g=1.0):
    i = int(round(t * sr))
    if i >= len(buf) or i + len(snd) <= 0:
        return
    a = max(0, -i)
    b = min(len(snd), len(buf) - i)
    buf[i + a:i + b] += g * snd[a:b]


def ring(r, sr, f, ratios, taus, amps, length, jit=0.006):
    """Modal resonator: decaying sinusoids at inharmonic ratios."""
    t = np.arange(int(length * sr)) / sr
    out = np.zeros(len(t))
    for ra, ta, am in zip(ratios, taus, amps):
        fr = f * ra * (1 + jit * r.standard_normal())
        if fr < 0.45 * sr:
            out += am * np.exp(-t / ta) * np.sin(2 * np.pi * fr * t + r.uniform(0, 6.28))
    return out.view(Snd)


def burst(r, sr, lo, hi, tau, length):
    """Band-limited noise tick with exponential decay."""
    n = int(length * sr)
    return (filt(nz(r, n), "bp", (lo, hi), sr) * dec(n, sr, tau)).view(Snd)


def thump(sr, f0, f1, tau, length):
    n = int(length * sr)
    f = f1 + (f0 - f1) * np.exp(-np.arange(n) / (sr * tau * 0.4))
    return (np.sin(2 * np.pi * np.cumsum(f) / sr) * dec(n, sr, tau)).view(Snd)


def sweep(f, sr):
    """Sine with an instantaneous-frequency array (Hz)."""
    return np.sin(2 * np.pi * np.cumsum(f) / sr)


def bubble(sr, f0, f1, tau, length):
    n = int(length * sr)
    f = np.linspace(f0, f1, n)
    return (sweep(f, sr) * dec(n, sr, tau) * np.minimum(1, np.arange(n) / (0.0015 * sr))).view(Snd)


def grains(r, n, sr, rate, bank, env=None, spread=0.6):
    """Poisson cloud of grains picked from a bank, optionally shaped by env."""
    out = np.zeros(n)
    cnt = r.poisson(rate * n / sr)
    idx = r.integers(0, n, cnt)
    amps = r.lognormal(0, spread, cnt)
    picks = r.integers(0, len(bank), cnt)
    for i, a, p in zip(idx, amps, picks):
        w = bank[p]
        e = min(len(w), n - i)
        out[i:i + e] += w[:e] * a * (1.0 if env is None else env[i])
    return out


def room(x, sr, r, t60=0.3, mix=0.15):
    """Short synthetic room: exponentially decaying noise IR, same length out."""
    m = int(t60 * sr)
    ir = nz(r, m) * np.exp(-6.9 * np.arange(m) / m)
    ir = filt(ir, "lp", 6000, sr)
    ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
    wet = _sg.fftconvolve(x, ir)[:len(x)]
    return x + mix * wet * (np.std(x) / (np.std(wet) + 1e-9))


def pulses(sr, n, spans, edge=0.02):
    """Smooth on/off gate from (t0, t1) spans."""
    g = np.zeros(n)
    for a, b in spans:
        g[int(a * sr):int(b * sr)] = 1.0
    k = max(2, int(edge * sr))
    return np.convolve(g, np.hanning(k) / np.hanning(k).sum(), "same")


def saw(freq, sr):
    ph = np.cumsum(freq) / sr
    return 2 * (ph % 1.0) - 1


def steps(r, n, sr, count, pace, make):
    """Place count footsteps with human timing jitter; make(r, i) -> sound."""
    out = np.zeros(n)
    t = 0.12
    for i in range(int(count)):
        put(out, make(r, i), t, sr, 0.8 + 0.4 * r.random())
        t += pace * (1 + 0.08 * r.standard_normal())
    return out


# ---------------------------------------------------------------- registry
def foley(dur, loop=False, peak=0.3, tags=(), desc="", **params):
    """Register body(r, n, sr, iv, **p) -> float array as a public sound."""
    def deco(body):
        name = body.__name__

        def fn(dur=None, sr=SR, seed=0, intensity=1.0, **kw):
            d = float(dur) if dur is not None else LIBRARY[name]["params"]["dur"]
            p = {**{k: v for k, v in LIBRARY[name]["params"].items() if k not in ("dur", "loop")}, **kw}
            n = max(16, int(round(d * sr)))
            r = np.random.default_rng(zlib.crc32(f"{name}:{seed}".encode()))
            iv = float(intensity)
            if loop:
                xf = int(min(p.get("xf", 0.25), 0.4 * d) * sr)
                x = np.asarray(body(r, n + xf, sr, iv, **p), dtype=np.float64)
                x = x[:n + xf]
                x = x - x.mean()
                w = np.linspace(0, 1, xf)
                head = x[:xf] * w + x[n:n + xf] * (1 - w)
                x = np.concatenate([head, x[xf:n]]) if xf else x[:n]
            else:
                x = np.asarray(body(r, n, sr, iv, **p), dtype=np.float64)[:n]
                x = np.pad(x, (0, n - len(x)))
                x = x - x.mean()
                f_in, f_out = int(0.008 * sr), int(0.02 * sr)
                x[:f_in] *= np.sin(np.linspace(0, np.pi / 2, f_in)) ** 2
                x[-f_out:] *= np.cos(np.linspace(0, np.pi / 2, f_out)) ** 2
            pk = np.max(np.abs(x)) + 1e-12
            return (x * (min(0.55, peak * max(0.0, iv)) / pk)).astype(np.float32)

        fn.__name__ = name
        LIBRARY[name] = {"fn": fn, "kind": "foley",
                         "params": {"dur": dur, "loop": loop, **params},
                         "tags": list(tags), "desc": desc}
        return body
    return deco


# ======================================================================= HOME
@foley(1.4, tags=("rumah", "pintu"), desc="Pintu kayu dibuka dengan derit engsel dan klik gerendel.")
def door_open_creak(r, n, sr, iv, **p):
    t = np.arange(n) / sr
    f = 150 + 70 * smooth_noise(r, n, sr, 6) + 90 * t / t[-1]
    c = filt(saw(f, sr) * (1 + 0.5 * nz(r, n) * 0.3), "bp", (500, 2600), sr)
    c *= np.sin(np.pi * np.clip((t - 0.15) / (t[-1] - 0.25), 0, 1)) ** 1.5 * (0.6 + 0.4 * np.abs(smooth_noise(r, n, sr, 9)))
    out = 0.5 * c
    put(out, ring(r, sr, 900, [1, 2.3], [0.02, 0.01], [1, 0.4], 0.08) + burst(r, sr, 1500, 5000, 0.004, 0.03), 0.04, sr)
    return room(out, sr, r, 0.2, 0.1)


@foley(0.7, tags=("rumah", "pintu"), desc="Pintu ditutup pelan, bunyi gedebuk lembut lalu klik kunci.")
def door_close_soft(r, n, sr, iv, **p):
    out = np.zeros(n)
    put(out, thump(sr, 120, 55, 0.09, 0.3) + 0.3 * filt(burst(r, sr, 100, 900, 0.05, 0.2), "lp", 900, sr), 0.05, sr)
    put(out, ring(r, sr, 1100, [1, 2.2], [0.015, 0.008], [1, 0.4], 0.06) * 0.35, 0.2, sr)
    return room(out, sr, r, 0.25, 0.12)


@foley(1.4, tags=("rumah", "pintu"), desc="Ketukan pintu kayu, jumlah ketukan bisa diatur.", n_knocks=3)
def door_knock(r, n, sr, iv, n_knocks=3, **p):
    out = np.zeros(n)
    t = 0.08
    for _ in range(int(n_knocks)):
        f0 = 190 * (1 + 0.06 * r.standard_normal())
        k = ring(r, sr, f0, [1, 2.4, 3.9], [0.05, 0.03, 0.02], [1, 0.5, 0.3], 0.2) + 0.5 * burst(r, sr, 900, 3500, 0.006, 0.05)
        put(out, k, t, sr, 0.85 + 0.3 * r.random())
        t += 0.22 + 0.04 * r.standard_normal()
    return room(out, sr, r, 0.2, 0.1)


@foley(1.1, tags=("rumah", "logam"), desc="Segenggam kunci berkerincing saat diangkat.")
def keys_jingle(r, n, sr, iv, **p):
    out = np.zeros(n)
    t = 0.05
    for i in range(14):
        f = r.uniform(2800, 6500)
        put(out, ring(r, sr, f, [1, 1.52, 2.76], [0.07, 0.05, 0.03], [1, 0.5, 0.3], 0.25), t, sr, r.uniform(0.3, 1) * (1 - i / 20))
        t += r.exponential(0.045) + 0.01
    return out


@foley(4.0, tags=("langkah", "rumah"), desc="Langkah kaki di lantai keramik, tumit keras bergema.", count=6, pace=0.55)
def footsteps_tile(r, n, sr, iv, count=6, pace=0.55, **p):
    def mk(rr, i):
        return thump(sr, 140, 70, 0.04, 0.12) * 0.7 + ring(rr, sr, rr.uniform(900, 1300), [1, 2.7], [0.03, 0.015], [0.5, 0.2], 0.1) + 0.25 * burst(rr, sr, 2500, 6000, 0.008, 0.04)
    return room(steps(r, n, sr, count, pace, mk), sr, r, 0.35, 0.2)


@foley(4.0, tags=("langkah", "rumah"), desc="Langkah kaki di lantai papan kayu, berderak hangat.", count=6, pace=0.6)
def footsteps_wood(r, n, sr, iv, count=6, pace=0.6, **p):
    def mk(rr, i):
        f = rr.uniform(150, 210)
        s = np.asarray(thump(sr, 120, 65, 0.05, 0.15) + ring(rr, sr, f, [1, 1.9, 3.1], [0.07, 0.05, 0.03], [0.7, 0.4, 0.2], 0.3))
        if rr.random() < 0.3:
            m = int(0.25 * sr)
            s[:m] += 0.3 * filt(saw(np.linspace(260, 340, m), sr), "bp", (400, 1500), sr) * np.hanning(m)
        return s
    return room(steps(r, n, sr, count, pace, mk), sr, r, 0.25, 0.12)


@foley(4.0, tags=("langkah", "luar"), desc="Langkah kaki di kerikil, gemeretak butiran kecil.", count=6, pace=0.6)
def footsteps_gravel(r, n, sr, iv, count=6, pace=0.6, **p):
    bank = [burst(r, sr, r.uniform(1500, 3000), r.uniform(4000, 9000), 0.004, 0.02) for _ in range(12)]

    def mk(rr, i):
        m = int(0.22 * sr)
        env = np.exp(-np.arange(m) / (0.07 * sr)) * np.minimum(1, np.arange(m) / (0.01 * sr))
        return grains(rr, m, sr, 700, bank, env) * 0.5 + thump(sr, 100, 60, 0.04, 0.1) * 0.3
    return steps(r, n, sr, count, pace, mk)


@foley(4.0, tags=("langkah", "rumah"), desc="Langkah sandal jepit di lantai, plak-plak dan gesekan.", count=7, pace=0.5)
def footsteps_slippers(r, n, sr, iv, count=7, pace=0.5, **p):
    def mk(rr, i):
        slap = filt(burst(rr, sr, 400, 2200, 0.02, 0.07), "lp", 2200, sr) + 0.5 * thump(sr, 220, 110, 0.03, 0.08)
        sh = np.zeros(int(0.3 * sr))
        sh += 0.18 * filt(nz(rr, len(sh)), "bp", (2000, 5500), sr) * np.hanning(len(sh))
        put(sh, slap, 0.0, sr)
        return sh
    return room(steps(r, n, sr, count, pace, mk), sr, r, 0.2, 0.1)


@foley(0.4, tags=("rumah", "listrik"), desc="Klik saklar lampu plastik, tak.")
def switch_click(r, n, sr, iv, **p):
    out = np.zeros(n)
    put(out, ring(r, sr, 2400, [1, 1.7, 3.1], [0.008, 0.006, 0.004], [1, 0.6, 0.3], 0.05) + burst(r, sr, 2000, 8000, 0.002, 0.01) + 0.4 * thump(sr, 400, 200, 0.01, 0.03), 0.02, sr)
    put(out, 0.5 * ring(r, sr, 2000, [1, 1.9], [0.006, 0.004], [1, 0.5], 0.04), 0.2, sr)
    return out


@foley(4.0, tags=("dapur", "air"), desc="Air dalam ketel mendidih hingga peluit melengking, lalu klik mati.")
def kettle_boil_whistle(r, n, sr, iv, **p):
    t = np.arange(n) / sr
    d = t[-1]
    rise = np.clip(t / (0.8 * d), 0, 1)
    rumble = filt(nz(r, n), "bp", (120, 700), sr) * (0.3 + 1.2 * rise)
    bub = grains(r, n, sr, 15 + 40 * 1.0, [bubble(sr, f, f * 1.8, 0.02, 0.06) for f in (250, 350, 480, 620)], 0.3 + rise, 0.4)
    wh_env = np.clip((t - 0.45 * d) / (0.15 * d), 0, 1) * np.clip((0.93 * d - t) / 0.2, 0, 1)
    f = 2900 + 60 * np.sin(2 * np.pi * 5 * t) + 25 * smooth_noise(r, n, sr, 10)
    wh = (0.7 * sweep(f, sr) + 0.3 * sweep(2 * f * 1.002, sr) + 0.5 * filt(nz(r, n), "bp", (2500, 3400), sr)) * wh_env
    out = 0.25 * rumble + 0.12 * bub + 0.6 * wh
    put(out, ring(r, sr, 1000, [1, 2.1], [0.02, 0.01], [0.6, 0.3], 0.08), 0.94 * d, sr)
    return out


@foley(2.4, tags=("dapur", "nasi"), desc="Rice cooker klik matang lalu menyemburkan uap.")
def rice_cooker_click_steam(r, n, sr, iv, **p):
    t = np.arange(n) / sr
    out = np.zeros(n)
    put(out, ring(r, sr, 850, [1, 2.2, 3.6], [0.025, 0.015, 0.01], [1, 0.5, 0.3], 0.1) + 0.7 * thump(sr, 250, 120, 0.02, 0.05), 0.1, sr)
    env = np.clip((t - 0.25) / 0.3, 0, 1) * np.exp(-np.clip(t - 0.6, 0, None) / 0.9) * (1 + 0.35 * np.sin(2 * np.pi * 7 * t + r.uniform(0, 6)))
    out += 0.4 * filt(nz(r, n), "bp", (3000, 9000), sr) * env + 0.15 * filt(nz(r, n), "bp", (800, 3000), sr) * env
    return out


@foley(3.0, loop=True, tags=("dapur", "masak"), desc="Minyak panas mendesis dan meletup saat menggoreng.")
def frying_sizzle(r, n, sr, iv, **p):
    bank = [burst(r, sr, r.uniform(2500, 5000), r.uniform(6000, 12000), 0.0018, 0.01) for _ in range(20)]
    pops = [ring(r, sr, r.uniform(1200, 3000), [1, 2.1], [0.006, 0.004], [1, 0.4], 0.03) for _ in range(6)]
    env = 0.7 + 0.3 * smooth_noise(r, n, sr, 2)
    out = 0.5 * grains(r, n, sr, 700 * iv, bank, env, 0.9) + 0.25 * filt(nz(r, n), "bp", (4000, 10000), sr) * env
    return out + 0.4 * grains(r, n, sr, 7, pops, None, 0.5)


@foley(2.2, tags=("dapur", "logam"), desc="Spatula mengaduk wajan besi, gesekan dan denting logam.")
def wok_stir_clank(r, n, sr, iv, **p):
    out = np.zeros(n)
    for t0 in (0.05, 0.75, 1.4):
        m = int(0.5 * sr)
        c = np.linspace(1500, 4000, m) * (1 + 0.2 * smooth_noise(r, m, sr, 12))
        sc = filt(nz(r, m), "bp", (1500, 4500), sr) * np.hanning(m) * (0.5 + 0.5 * np.abs(smooth_noise(r, m, sr, 30)))
        put(out, 0.35 * sc * (c / 2500), t0, sr)
    for t0 in (0.35, 1.05, 1.9):
        put(out, ring(r, sr, 720 * (1 + 0.05 * r.standard_normal()), [1, 2.4, 4.1], [0.15, 0.08, 0.05], [1, 0.6, 0.4], 0.5) * 0.6, t0, sr)
    return room(out, sr, r, 0.2, 0.1)


@foley(1.0, tags=("dapur", "keramik"), desc="Sendok beradu dengan piring keramik, ting-ting kecil.")
def spoon_on_plate_clink(r, n, sr, iv, **p):
    out = np.zeros(n)
    f = r.uniform(2300, 3300)
    for t0, g in ((0.03, 1.0), (0.17, 0.6), (0.27, 0.4)):
        put(out, ring(r, sr, f * (1 + 0.02 * r.standard_normal()), [1, 2.76, 5.4], [0.12, 0.06, 0.03], [1, 0.5, 0.25], 0.4) + 0.2 * burst(r, sr, 3000, 9000, 0.003, 0.02), t0, sr, g)
    return out


@foley(0.9, tags=("dapur", "kaca"), desc="Gelas diletakkan di meja, dentang kaca dan ketukan dasar.")
def glass_set_down(r, n, sr, iv, **p):
    out = np.zeros(n)
    put(out, 0.6 * ring(r, sr, 2050, [1, 2.32, 4.25], [0.28, 0.1, 0.05], [1, 0.5, 0.3], 0.6) + 0.8 * burst(r, sr, 1500, 6000, 0.004, 0.03) + 0.4 * thump(sr, 300, 150, 0.015, 0.05), 0.03, sr)
    return room(out, sr, r, 0.15, 0.08)


@foley(3.0, tags=("air", "dapur"), desc="Air dituang ke gelas, nada gelembung naik saat penuh.")
def pouring_water(r, n, sr, iv, **p):
    t = np.arange(n) / sr
    gate = np.clip(t / 0.15, 0, 1) * np.clip((t[-1] - 0.3 - t) / 0.3, 0, 1)
    fill = t / t[-1]
    bank = [bubble(sr, f, f * 1.6, 0.012, 0.04) for f in np.linspace(400, 1500, 10)]
    g = np.zeros(n)
    cnt = int(60 * t[-1])
    for i in r.integers(0, n, cnt):
        b = bank[min(9, int(fill[i] * 6 + r.integers(0, 4)))]
        e = min(len(b), n - i)
        g[i:i + e] += b[:e] * r.lognormal(0, .5)
    return (0.5 * filt(nz(r, n), "bp", (1200, 6000), sr) + 0.3 * g) * gate


@foley(3.0, tags=("rumah", "dengung"), desc="Dengung kulkas 50 Hz, lalu pintu dibuka dengan hisapan karet.")
def fridge_hum_open(r, n, sr, iv, **p):
    t = np.arange(n) / sr
    hum = sum(a * np.sin(2 * np.pi * 50 * k * t + r.uniform(0, 6)) for k, a in ((1, 1), (2, .7), (3, .3), (4, .2)))
    hum *= 1 + 0.08 * np.sin(2 * np.pi * 0.5 * t)
    out = 0.3 * hum + 0.4 * filt(nz(r, n), "lp", 250, sr)
    put(out, thump(sr, 90, 50, 0.06, 0.2) * 0.8 + 0.3 * filt(burst(r, sr, 200, 1500, 0.04, 0.15), "lp", 1500, sr), 1.2 * t[-1] / 3, sr)
    out[int(1.3 * n / 3):] += 0.06 * filt(nz(r, n - int(1.3 * n / 3)), "bp", (1000, 4000), sr)
    return out


@foley(4.0, loop=True, tags=("rumah", "mesin"), desc="Mesin cuci berputar, motor, putaran drum, dan kecipak air.")
def washing_machine_spin(r, n, sr, iv, **p):
    t = np.arange(n) / sr
    f = 110 + 25 * smooth_noise(r, n, sr, 1.5) + 12 * np.sin(2 * np.pi * 0.7 * t)
    motor = filt(saw(f, sr), "lp", 1200, sr)
    drum = filt(nz(r, n), "lp", 300, sr) * (0.6 + 0.4 * np.sin(2 * np.pi * 2.6 * t))
    slosh = filt(nz(r, n), "bp", (300, 1800), sr) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.9 * t + 1)) ** 2
    return 0.4 * motor + 0.5 * drum + 0.3 * slosh


@foley(3.0, loop=True, tags=("rumah", "angin"), desc="Kipas angin berputar stabil, desir baling-baling.")
def fan_whirr_loop(r, n, sr, iv, **p):
    t = np.arange(n) / sr
    air = filt(nz(r, n), "bp", (250, 3500), sr) * (1 + 0.15 * np.sin(2 * np.pi * 11 * t + r.uniform(0, 6))) * (1 + 0.1 * np.sin(2 * np.pi * 0.4 * t))
    motor = 0.08 * np.sin(2 * np.pi * 100 * t + 0.4 * np.sin(2 * np.pi * 3 * t)) + 0.05 * np.sin(2 * np.pi * 200 * t)
    return air * 0.5 + motor


@foley(3.0, loop=True, tags=("rumah", "tv"), desc="Televisi samar-samar, desis statis dan gumam suara dari ruang sebelah.")
def tv_static_murmur(r, n, sr, iv, **p):
    t = np.arange(n) / sr
    f = 120 + 25 * smooth_noise(r, n, sr, 3)
    voice = filt(saw(f, sr), "bp", (350, 2800), sr, 3)
    syl = np.clip(smooth_noise(r, n, sr, 5) + 0.3, 0, 1) ** 1.2
    hiss = filt(nz(r, n), "hp", 2500, sr) * 0.15
    return 0.6 * voice * syl * 0.6 + hiss + 0.04 * np.sin(2 * np.pi * 100 * t)


@foley(3.0, tags=("rumah", "bersih"), desc="Sapu lidi menyapu lantai dengan gesekan panjang.")
def broom_sweep_strokes(r, n, sr, iv, **p):
    out = np.zeros(n)
    t0 = 0.1
    while t0 < n / sr - 0.6:
        m = int(r.uniform(0.35, 0.55) * sr)
        env = np.sin(np.linspace(0, np.pi, m)) ** 1.3
        tex = filt(nz(r, m), "bp", (1800, 7500), sr) * (0.5 + 0.5 * np.abs(nz(r, m))) * env
        put(out, tex, t0, sr, r.uniform(0.7, 1))
        t0 += m / sr + r.uniform(0.08, 0.2)
    return out


@foley(3.0, tags=("dapur", "air"), desc="Cuci piring: percikan air, gelembung busa, denting piring.")
def dish_wash_splash(r, n, sr, iv, **p):
    t = np.arange(n) / sr
    bank = [bubble(sr, f, f * r.uniform(1.4, 2), 0.015, 0.05) for f in r.uniform(700, 2400, 14)]
    env = 0.5 + 0.5 * np.abs(smooth_noise(r, n, sr, 1.5))
    out = 0.4 * filt(nz(r, n), "bp", (1000, 6000), sr) * env * 0.5 + 0.25 * grains(r, n, sr, 45, bank, env)
    for tc in (0.9, 1.9):
        put(out, ring(r, sr, r.uniform(2500, 3200), [1, 2.7, 5], [0.1, 0.05, 0.02], [1, .5, .2], 0.3) * 0.3, tc * n / sr / 3, sr)
    return out * np.clip(t / 0.1, 0, 1)


@foley(2.4, tags=("air", "kamar mandi"), desc="Gayung mencedok dan mengguyur air dari bak kamar mandi.")
def toilet_bucket_gayung_splash(r, n, sr, iv, **p):
    out = np.zeros(n)
    put(out, bubble(sr, 300, 700, 0.05, 0.15) * 0.4 + 0.3 * burst(r, sr, 500, 3000, 0.05, 0.2), 0.1, sr)
    big = burst(r, sr, 300, 5500, 0.22, 0.9) + 0.5 * thump(sr, 160, 70, 0.1, 0.4)
    put(out, big, 0.6, sr)
    bank = [bubble(sr, f, f * 1.7, 0.02, 0.06) for f in r.uniform(300, 1200, 8)]
    g = grains(r, n, sr, 25, bank, np.exp(-np.clip(np.arange(n) / sr - 0.6, 0, None) / 0.6))
    return room(out + 0.3 * g, sr, r, 0.3, 0.2)


@foley(3.5, loop=True, peak=0.2, tags=("serangga", "malam"), desc="Nyamuk berdengung mendekat dan menjauh di dekat telinga.")
def mosquito_buzz(r, n, sr, iv, **p):
    t = np.arange(n) / sr
    f = 560 + 45 * smooth_noise(r, n, sr, 4) + 15 * np.sin(2 * np.pi * 7 * t)
    s = sweep(f, sr) + 0.5 * sweep(2 * f, sr) + 0.25 * sweep(3 * f, sr)
    swell = 0.4 + 0.6 * np.sin(np.pi * t / t[-1]) ** 2
    return s * swell * (1 + 0.1 * np.sin(2 * np.pi * 180 * t))


@foley(4.0, loop=True, peak=0.25, tags=("jam", "rumah"), desc="Jam dinding berdetik tik-tok tiap detik.", xf=0.05)
def clock_tick_loop(r, n, sr, iv, **p):
    out = np.zeros(n)
    k = 0
    t = 0.5
    while t < n / sr - 0.1:
        f = 3000 if k % 2 == 0 else 2600
        put(out, ring(r, sr, f, [1, 1.9], [0.006, 0.004], [1, 0.4], 0.04) + 0.6 * ring(r, sr, 750 - 60 * (k % 2), [1, 2.1], [0.03, 0.015], [1, .3], 0.12), t, sr, 0.95 + 0.1 * r.random())
        t += 1.0
        k += 1
    return room(out, sr, r, 0.15, 0.1)


@foley(2.2, tags=("hewan", "malam"), desc="Cicak berdecak tek-tek-tek-tek di dinding.")
def gecko_cicak_chirp(r, n, sr, iv, **p):
    out = np.zeros(n)
    t = 0.1
    gap = 0.16
    for i in range(6):
        m = int(0.03 * sr)
        c = sweep(np.linspace(4800, 2600, m) * (1 + 0.04 * r.standard_normal()), sr) * np.hanning(m) * 0.8 + 0.3 * burst(r, sr, 2500, 7000, 0.004, 0.03)[:m]
        put(out, c, t, sr, 1.0 - 0.05 * i)
        t += gap * (1 + 0.1 * r.standard_normal())
        gap *= 0.97
    return room(out, sr, r, 0.2, 0.1)


@foley(0.8, tags=("kamar", "kain"), desc="Bantal dilempar ke kasur, empuk dan berkresek.")
def pillow_flop(r, n, sr, iv, **p):
    out = np.zeros(n)
    put(out, thump(sr, 100, 55, 0.1, 0.35) + 0.5 * filt(burst(r, sr, 80, 800, 0.08, 0.3), "lp", 800, sr), 0.02, sr)
    put(out, 0.12 * burst(r, sr, 1800, 5000, 0.1, 0.4), 0.04, sr)
    return out


# ============================================================== WORK / PHONE
@foley(3.0, tags=("kantor", "komputer"), desc="Mengetik di keyboard, ritme bisa diatur (ketukan per detik).", rhythm=6.0)
def keyboard_typing(r, n, sr, iv, rhythm=6.0, **p):
    out = np.zeros(n)
    t = 0.1
    while t < n / sr - 0.15:
        f = r.uniform(1500, 2200)
        key = ring(r, sr, f, [1, 2.3], [0.01, 0.006], [0.5, 0.3], 0.05) + 0.7 * ring(r, sr, 380, [1, 1.8], [0.02, 0.01], [1, .4], 0.06) + 0.5 * burst(r, sr, 3000, 9000, 0.002, 0.012)
        put(out, key, t, sr, r.uniform(0.5, 1))
        put(out, 0.25 * burst(r, sr, 2000, 7000, 0.003, 0.02), t + 0.08, sr)
        t += r.gamma(4, 1 / (4 * rhythm)) * (3.0 if r.random() < 0.06 else 1.0)
    return out


@foley(0.3, tags=("kantor", "komputer"), desc="Klik mouse, tik tekan dan lepas.")
def mouse_click(r, n, sr, iv, **p):
    out = np.zeros(n)
    put(out, ring(r, sr, 2800, [1, 1.8], [0.004, 0.003], [1, .4], 0.03) + 0.5 * ring(r, sr, 900, [1], [0.01], [1], 0.04), 0.02, sr)
    put(out, 0.5 * ring(r, sr, 2300, [1, 1.7], [0.003, 0.002], [1, .3], 0.03), 0.12, sr)
    return out


@foley(1.5, tags=("hp", "meja"), desc="Ponsel bergetar di atas meja kayu, dua denyut.")
def phone_vibrate(r, n, sr, iv, **p):
    t = np.arange(n) / sr
    gate = pulses(sr, n, [(0.1, 0.55), (0.7, 1.15)], 0.03)
    f = 175 + 4 * smooth_noise(r, n, sr, 8)
    s = np.tanh(2 * sweep(f, sr)) + 0.3 * sweep(2 * f, sr)
    rat = filt(nz(r, n), "bp", (300, 3500), sr) * 0.35 * (0.6 + 0.4 * np.sin(2 * np.pi * 60 * t))
    return (0.6 * s + rat) * gate


@foley(1.4, tags=("hp", "notifikasi"), desc="Nada notifikasi lembut dua not, generik.")
def notification_soft_chime(r, n, sr, iv, **p):
    out = np.zeros(n)
    put(out, ring(r, sr, 880, [1, 2.0, 3.01, 4.2], [0.45, 0.25, 0.12, 0.06], [1, .35, .15, .06], 1.2, 0.001), 0.02, sr)
    put(out, ring(r, sr, 1318.5, [1, 2.0, 3.01], [0.55, 0.28, 0.12], [1, .35, .12], 1.2, 0.001), 0.17, sr, 0.9)
    return out


@foley(0.7, tags=("hp", "pesan"), desc="Whoosh halus saat pesan terkirim.")
def message_send_whoosh(r, n, sr, iv, **p):
    t = np.arange(n) / sr
    env = np.sin(np.pi * np.clip(t / 0.5, 0, 1)) ** 2
    x = nz(r, n)
    lo = filt(x, "bp", (500, 1500), sr) * np.clip(1 - t / 0.5, 0, 1)
    hi = filt(x, "bp", (2500, 7000), sr) * np.clip(t / 0.5, 0, 1)
    return (lo + hi) * env + 0.15 * sweep(np.linspace(600, 1500, n), sr) * env


@foley(0.5, tags=("kamera", "foto"), desc="Rana kamera: dua klik mekanis cepat.")
def camera_shutter(r, n, sr, iv, **p):
    out = np.zeros(n)
    put(out, burst(r, sr, 1200, 6500, 0.01, 0.06) + ring(r, sr, 1100, [1, 2.3], [0.02, 0.01], [0.8, .3], 0.08), 0.02, sr)
    put(out, 0.7 * burst(r, sr, 900, 5000, 0.012, 0.06) + 0.5 * ring(r, sr, 800, [1, 2.2], [0.025, 0.012], [0.8, .3], 0.08), 0.13, sr)
    return out


@foley(2.2, tags=("kantor", "tulis"), desc="Pena menggores dan mencoret kertas.")
def pen_scribble(r, n, sr, iv, **p):
    out = np.zeros(n)
    t = 0.1
    while t < n / sr - 0.3:
        m = int(r.uniform(0.12, 0.3) * sr)
        env = np.hanning(m)
        rough = np.abs(smooth_noise(r, m, sr, 35)) + 0.3
        put(out, filt(nz(r, m), "bp", (3000, 9000), sr) * env * rough, t, sr, r.uniform(0.6, 1))
        t += m / sr + r.uniform(0.02, 0.1)
    return out


@foley(1.2, tags=("kertas", "kantor"), desc="Membalik halaman kertas, kresek singkat.")
def paper_page_turn(r, n, sr, iv, **p):
    t = np.arange(n) / sr
    env = np.clip(t / 0.08, 0, 1) * np.exp(-np.clip(t - 0.12, 0, None) / 0.18)
    bank = [burst(r, sr, 2500, 9000, 0.004, 0.02) for _ in range(10)]
    out = 0.3 * filt(nz(r, n), "bp", (2000, 8000), sr) * env + 0.5 * grains(r, n, sr, 180, bank, env)
    put(out, 0.3 * filt(burst(r, sr, 100, 700, 0.03, 0.1), "lp", 700, sr), 0.28, sr)
    return out


@foley(1.4, tags=("tas", "kain"), desc="Resleting tas ditarik, deretan klik halus.")
def zipper_bag(r, n, sr, iv, **p):
    out = np.zeros(n)
    t = 0.1
    k = 0
    while t < 1.15:
        put(out, ring(r, sr, r.uniform(3200, 5200), [1, 1.6], [0.003, 0.002], [1, .4], 0.012), t, sr, 0.6 + 0.4 * r.random())
        t += 1 / (115 + 30 * np.sin(k / 15) + 6 * r.standard_normal())
        k += 1
    m = int(1.05 * sr)
    buzz = filt(nz(r, m), "bp", (1500, 5000), sr) * np.hanning(m) * 0.2
    put(out, buzz, 0.1, sr)
    return out


@foley(1.3, tags=("uang", "logam"), desc="Koin jatuh, memantul lalu berputar sampai diam.")
def coin_drop(r, n, sr, iv, **p):
    out = np.zeros(n)
    f = r.uniform(3000, 3500)
    for t0, g in ((0.02, 1), (0.14, 0.55), (0.23, 0.3), (0.29, 0.18)):
        put(out, ring(r, sr, f, [1, 2.4, 4.6], [0.12, 0.05, 0.02], [1, .5, .2], 0.35) + 0.3 * burst(r, sr, 3000, 9000, 0.002, 0.01), t0, sr, g)
    m = int(0.5 * sr)
    t = np.arange(m) / sr
    am = 0.5 + 0.5 * np.sin(2 * np.pi * np.cumsum(8 + 90 * (t / t[-1]) ** 2) / sr)
    spin = np.sin(2 * np.pi * 2900 * t) * am * np.exp(-t / 0.3) * (0.4 + 0.6 * t / t[-1])
    put(out, spin * 0.25, 0.33, sr)
    return room(out, sr, r, 0.15, 0.08)


@foley(2.8, tags=("kantor", "mesin"), desc="Printer menarik kertas: motor langkah dan gesekan rol.")
def printer_feed(r, n, sr, iv, **p):
    t = np.arange(n) / sr
    gate = pulses(sr, n, [(0.2, 2.4)], 0.08)
    f = 160 + 60 * np.sin(2 * np.pi * 0.8 * t) + 8 * smooth_noise(r, n, sr, 8)
    motor = filt(saw(f, sr), "bp", (300, 3000), sr)
    paper = filt(nz(r, n), "bp", (2000, 6000), sr) * (0.4 + 0.3 * np.sin(2 * np.pi * 1.6 * t))
    out = (0.5 * motor + 0.2 * paper) * gate
    put(out, ring(r, sr, 600, [1, 2.5], [0.03, 0.015], [1, .4], 0.1) + 0.5 * thump(sr, 200, 100, 0.03, 0.08), 0.12, sr)
    return room(out, sr, r, 0.2, 0.08)


@foley(4.0, loop=True, peak=0.2, tags=("kantor", "ruangan"), desc="Dengung halus AC dan ruang kantor yang sepi.")
def office_ac_room_tone(r, n, sr, iv, **p):
    t = np.arange(n) / sr
    low = filt(nz(r, n), "lp", 900, sr) * (1 + 0.12 * np.sin(2 * np.pi * 0.23 * t + r.uniform(0, 6)))
    hiss = filt(nz(r, n), "bp", (3000, 7000), sr) * 0.12
    hum = 0.08 * np.sin(2 * np.pi * 50 * t) + 0.04 * np.sin(2 * np.pi * 100 * t)
    return low + hiss + hum


# ================================================================== OUTSIDE
@foley(4.0, loop=True, tags=("hujan", "atap"), desc="Hujan deras menimpa atap seng, tetesan nyaring dan dengung.")
def rain_on_roof_tin(r, n, sr, iv, **p):
    bank = [ring(r, sr, f, [1, 1.9, 3.3], [0.012, 0.008, 0.004], [1, .5, .3], 0.05, 0.02) + burst(r, sr, 3000, 9000, 0.003, 0.02) * 0.3 for f in r.uniform(1100, 4200, 24)]
    env = 0.8 + 0.2 * smooth_noise(r, n, sr, 0.5)
    drops = grains(r, n, sr, 1100 * iv, bank, env, 0.8)
    hiss = filt(nz(r, n), "bp", (2000, 9000), sr) * 0.25 * env
    rumble = filt(nz(r, n), "lp", 400, sr) * 0.25
    return 0.35 * drops + hiss + rumble


@foley(6.0, tags=("hujan", "langit"), desc="Guruh petir jauh bergemuruh panjang.")
def thunder_far(r, n, sr, iv, **p):
    t = np.arange(n) / sr
    env = np.zeros(n)
    for c, a, w in [(0.3, 1, 0.25)] + [(r.uniform(0.8, 4), r.uniform(.3, .9), r.uniform(.3, .9)) for _ in range(5)]:
        env += a * np.exp(-0.5 * ((t - c) / w) ** 2)
    env *= np.exp(-t / 3.5) * np.clip(t / 0.15, 0, 1)
    x = filt(nz(r, n), "lp", 150, sr, 4) * 3 + 0.4 * filt(nz(r, n), "bp", (150, 700), sr)
    return x * env


@foley(5.0, loop=True, tags=("angin", "pohon"), desc="Embusan angin lewat dedaunan pohon, naik dan turun.")
def wind_gust_trees(r, n, sr, iv, **p):
    g = np.clip(smooth_noise(r, n, sr, 0.5) + 0.4, 0, None) ** 1.5
    low = filt(nz(r, n), "bp", (150, 900), sr, 2) * (0.3 + g)
    leaves = filt(nz(r, n), "bp", (3000, 8000), sr) * (0.1 + 0.8 * g) * (0.6 + 0.4 * np.abs(smooth_noise(r, n, sr, 25)))
    return low + 0.5 * leaves


@foley(6.0, loop=True, peak=0.25, tags=("burung", "pagi"), desc="Kicau burung bersahutan di pagi hari.")
def birds_morning(r, n, sr, iv, **p):
    out = np.zeros(n)
    for _ in range(int(6 * n / sr / 2)):
        t0 = r.uniform(0, n / sr - 0.5)
        f0 = r.uniform(2500, 5200)
        kind = r.integers(0, 3)
        for j in range(int(r.integers(2, 7))):
            m = int(r.uniform(0.05, 0.12) * sr)
            if kind == 0:
                f = np.linspace(f0, f0 * 1.4, m)
            elif kind == 1:
                f = np.linspace(f0 * 1.3, f0 * 0.8, m)
            else:
                f = f0 * (1 + 0.15 * np.sin(np.linspace(0, 12, m)))
            b = sweep(f, sr) * np.hanning(m)
            put(out, b, t0 + j * (m / sr + 0.03), sr, r.uniform(0.3, 1) * (1 - 0.1 * j))
    return room(out, sr, r, 0.5, 0.2) + 0.02 * filt(nz(r, n), "bp", (2000, 6000), sr)


@foley(3.0, tags=("hewan", "pagi"), desc="Ayam jantan berkokok dari kejauhan, gaya stilasi.")
def rooster_crow_far(r, n, sr, iv, **p):
    out = np.zeros(n)
    segs = [(0.1, 0.38, 380, 620, 0.7), (0.45, 0.65, 560, 640, 0.9), (0.7, 1.0, 600, 720, 1.0), (1.05, 2.3, 700, 330, 0.9)]
    for a, b, f0, f1, am in segs:
        m = int((b - a) * sr)
        f = np.linspace(f0, f1, m) * (1 + 0.02 * np.sin(np.linspace(0, 40 * (b - a), m)))
        src = saw(f, sr)
        v = filt(src, "bp", (650, 900), sr) + 0.7 * filt(src, "bp", (1300, 1900), sr) + 0.3 * filt(src, "bp", (2500, 3300), sr)
        e = np.minimum(1, np.minimum(np.arange(m), m - np.arange(m)) / (0.03 * sr))
        put(out, v * e * am, a, sr)
    return room(filt(out, "lp", 3500, sr), sr, r, 0.7, 0.35)


@foley(5.0, loop=True, peak=0.22, tags=("serangga", "sore"), desc="Jangkrik dan tonggeret bernyanyi menjelang malam.")
def cicadas_evening(r, n, sr, iv, **p):
    t = np.arange(n) / sr
    out = np.zeros(n)
    for fc, rate in ((4600, 90), (5300, 75), (3700, 110)):
        sw = np.clip(np.sin(2 * np.pi * r.uniform(0.4, 0.8) * t + r.uniform(0, 6)), 0, 1) ** 0.7
        am = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * rate * t))
        am = np.convolve(am, np.ones(8) / 8, "same")
        out += np.sin(2 * np.pi * fc * t + 3 * np.sin(2 * np.pi * 3 * t)) * am * sw
    return out + 0.05 * filt(nz(r, n), "bp", (3500, 6500), sr)


@foley(5.0, loop=True, peak=0.25, tags=("kodok", "malam", "sawah"), desc="Kodok dan jangkrik sawah bersahutan di malam hari.")
def frogs_night(r, n, sr, iv, **p):
    t = np.arange(n) / sr
    out = np.zeros(n)
    for fr in (650, 780, 900):
        t0 = r.uniform(0, 1)
        while t0 < n / sr - 0.4:
            m = int(r.uniform(0.18, 0.35) * sr)
            tt = np.arange(m) / sr
            c = np.sin(2 * np.pi * fr * tt) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 38 * tt))) * np.hanning(m)
            put(out, filt(c, "lp", 2500, sr), t0, sr, r.uniform(0.5, 1))
            t0 += r.uniform(0.7, 1.8)
    trill = np.sin(2 * np.pi * 3600 * t) * (np.sign(np.sin(2 * np.pi * 22 * t)) > 0) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.3 * t))
    return out + 0.15 * np.convolve(trill, np.ones(6) / 6, "same")


@foley(4.0, tags=("motor", "jalan"), desc="Sepeda motor lewat dari kiri ke kanan dengan efek doppler.", pan_from=-0.85, pan_to=0.85)
def motorbike_pass_by(r, n, sr, iv, **p):
    t = np.arange(n) / sr
    d = t[-1]
    v, h, c = 14.0, 4.0, 343.0
    x = v * (t - 0.5 * d)
    dist = np.sqrt(x ** 2 + h ** 2)
    vr = v * x / dist
    f_src = 55 + 8 * smooth_noise(r, n, sr, 2) + 6 * t / d
    ph = np.cumsum(f_src * c / (c + vr)) / sr
    eng = sum(np.sin(2 * np.pi * k * ph + r.uniform(0, 6)) / k ** 0.9 for k in range(1, 14))
    eng = filt(eng * (1 + 0.15 * nz(r, n)), "lp", 1800, sr)
    tyre = filt(nz(r, n), "bp", (600, 3000), sr) * 0.12
    return (eng + tyre) * (4.0 / dist) ** 1.0


@foley(1.0, tags=("angkot", "klakson"), desc="Klakson angkot pendek dua nada, tit-tiiit, generik.")
def angkot_horn_short(r, n, sr, iv, **p):
    gate = pulses(sr, n, [(0.05, 0.25), (0.33, 0.78)], 0.012)
    f = 420 + 3 * smooth_noise(r, n, sr, 20)
    s = filt(saw(f, sr) + saw(f * 1.26, sr), "lp", 2800, sr, 3)
    return s * gate


@foley(1.5, tags=("sepeda", "bel"), desc="Bel sepeda berdering ting-ting.")
def bicycle_bell(r, n, sr, iv, **p):
    out = np.zeros(n)
    for t0, g in ((0.02, 1), (0.13, 0.8), (0.24, 0.6)):
        for df in (0, 55):
            put(out, ring(r, sr, 2650 + df, [1, 2.71, 4.1], [0.5, 0.2, 0.08], [1, .4, .2], 1.2, 0.001), t0, sr, g * (1 if df == 0 else 0.7))
    return out


@foley(2.4, tags=("pedagang", "keliling"), desc="Pedagang bakso mengetuk mangkuk ting-ting-ting sebagai penanda.", n_taps=4)
def street_vendor_bowl_ting(r, n, sr, iv, n_taps=4, **p):
    out = np.zeros(n)
    f = r.uniform(2200, 2700)
    t = 0.05
    for i in range(int(n_taps)):
        put(out, ring(r, sr, f, [1, 2.7, 5.2], [0.35, 0.15, 0.06], [1, .45, .2], 1.0) + 0.2 * burst(r, sr, 3000, 8000, 0.002, 0.01), t, sr, 1.0 - 0.1 * i)
        t += 0.42 + 0.03 * r.standard_normal()
    return room(out, sr, r, 0.3, 0.15)


def _voice_bed(r, n, sr, count, f_lo, f_hi, band, rate):
    """Sum of syllabic, glottal-like voices (pitch wander, vowel band)."""
    out = np.zeros(n)
    for _ in range(count):
        f = r.uniform(f_lo, f_hi) * (1 + 0.15 * smooth_noise(r, n, sr, 3))
        v = filt(saw(f, sr), "bp", band, sr, 2)
        syl = np.clip(smooth_noise(r, n, sr, rate) + r.uniform(-0.1, 0.4), 0, 1) ** 1.3
        out += v * syl
    return out


@foley(5.0, loop=True, peak=0.25, tags=("pasar", "keramaian"), desc="Gumam keramaian pasar tradisional, tawar-menawar dan langkah.")
def crowd_market_murmur(r, n, sr, iv, **p):
    bed = _voice_bed(r, n, sr, 9, 95, 240, (450, 2600), 4.5)
    clat = grains(r, n, sr, 3, [ring(r, sr, f, [1, 2.5], [0.02, 0.01], [1, .3], 0.06) for f in r.uniform(600, 3000, 6)])
    return bed * 0.2 + 0.04 * filt(nz(r, n), "bp", (300, 3000), sr) + 0.1 * clat


@foley(5.0, loop=True, peak=0.2, tags=("anak", "sekolah"), desc="Suara anak-anak bermain di kejauhan, teriak dan tawa.")
def kids_playground_far(r, n, sr, iv, **p):
    out = np.zeros(n)
    for _ in range(int(2.2 * n / sr)):
        m = int(r.uniform(0.25, 0.7) * sr)
        f = np.linspace(r.uniform(330, 520), r.uniform(380, 700), m) * (1 + 0.04 * np.sin(np.linspace(0, 30, m)))
        src = saw(f, sr)
        v = filt(src, "bp", (800, 1100), sr) + 0.6 * filt(src, "bp", (2200, 3000), sr)
        put(out, v * np.hanning(m), r.uniform(0, n / sr - 0.7), sr, r.uniform(0.3, 1))
    out = filt(out, "lp", 4000, sr)
    return room(out, sr, r, 0.5, 0.3) + 0.03 * filt(nz(r, n), "bp", (300, 2500), sr)


@foley(8.0, tags=("kereta", "rel"), desc="Kereta lewat jauh: klakson, gemuruh, dan ketak-ketuk rel.", horn=True)
def train_pass_far(r, n, sr, iv, horn=True, **p):
    t = np.arange(n) / sr
    d = t[-1]
    env = np.exp(-0.5 * ((t - 0.5 * d) / (0.18 * d)) ** 2)
    rumble = filt(nz(r, n), "lp", 250, sr) * 2 * env
    cl = np.zeros(n)
    k = 0
    tc = 0.2 * d
    while tc < 0.85 * d:
        put(cl, thump(sr, 160, 70, 0.04, 0.15) + 0.4 * burst(r, sr, 800, 3000, 0.02, 0.1), tc, sr, env[int(tc * sr)] * (1.2 if k % 4 == 0 else 1))
        tc += 0.13 * (1 + 0.02 * r.standard_normal())
        k += 1
    out = 0.5 * rumble + 0.5 * cl
    if horn:
        gate = pulses(sr, n, [(0.05 * d, 0.05 * d + 1.4)], 0.1)
        hn = sum(saw(np.full(n, f), sr) for f in (311, 392, 466))
        out += 0.12 * filt(hn, "lp", 1800, sr) * gate
    return out


@foley(0.9, tags=("hujan", "genangan"), desc="Injakan sepatu ke genangan air, cipratan.")
def rain_puddle_splash_step(r, n, sr, iv, **p):
    out = np.zeros(n)
    put(out, burst(r, sr, 700, 6000, 0.09, 0.4) + 0.6 * bubble(sr, 600, 1500, 0.05, 0.15) + 0.5 * thump(sr, 130, 65, 0.05, 0.15), 0.03, sr)
    bank = [bubble(sr, f, f * 1.8, 0.01, 0.04) for f in r.uniform(900, 3000, 6)]
    tail = np.zeros(n)
    tail += grains(r, n, sr, 18, bank, np.exp(-np.arange(n) / (0.2 * sr))) * 0.3
    return out + tail


@foley(8.0, loop=True, peak=0.28, tags=("laut", "pantai"), desc="Ombak berdebur di tepi pantai, naik, pecah, lalu surut.")
def ocean_waves_shore(r, n, sr, iv, **p):
    t = np.arange(n) / sr
    per = r.uniform(5.5, 7.5)
    ph = (t / per + r.uniform(0, 1)) % 1.0
    swell = np.where(ph < 0.4, np.sin(np.pi / 2 * ph / 0.4) ** 2, np.exp(-(ph - 0.4) / 0.25)) * (0.7 + 0.3 * smooth_noise(r, n, sr, 0.3))
    body = filt(nz(r, n), "bp", (150, 2500), sr) * swell
    foam = filt(nz(r, n), "hp", 3500, sr) * np.roll(swell, int(0.5 * sr)) ** 2 * 0.4
    return body + foam + 0.05 * filt(nz(r, n), "lp", 400, sr)


@foley(5.0, loop=True, peak=0.25, tags=("sungai", "air"), desc="Aliran sungai kecil, gelembung dan riak di batu.")
def river_stream(r, n, sr, iv, **p):
    bank = [bubble(sr, f, f * r.uniform(1.3, 2.2), 0.014, 0.05) for f in r.uniform(400, 2600, 18)]
    env = 0.7 + 0.3 * smooth_noise(r, n, sr, 1)
    return 0.4 * filt(nz(r, n), "bp", (500, 5000), sr) * env + 0.5 * grains(r, n, sr, 140, bank, env)


# =================================================================== API
def list_items():
    return [{"name": f"foley.{k}", "kind": v["kind"], "params": dict(v["params"]),
             "tags": list(v["tags"]), "desc": v["desc"]} for k, v in LIBRARY.items()]


def _key(name):
    k = name[6:] if name.startswith("foley.") else name
    if k not in LIBRARY:
        raise KeyError(name)
    return k


def synth(name, **kw):
    """Mono float32 sound; kw: dur, sr, seed, intensity and sound params."""
    return LIBRARY[_key(name)]["fn"](**kw)


def render_foley_cues(cues, total_dur, sr=SR):
    """Mix cues into a stereo float32 (round(total_dur*sr), 2) array."""
    n = int(round(total_dur * sr))
    out = np.zeros((n, 2), dtype=np.float64)
    reserved = ("name", "t", "t0", "gain", "pan", "pan_to", "pan_from")
    for cue in cues or []:
        k = _key(cue["name"])
        ent = LIBRARY[k]
        t0 = float(cue.get("t", cue.get("t0", 0.0)))
        if t0 >= total_dur or n <= 0:
            continue
        kw = {a: b for a, b in cue.items() if a not in reserved}
        kw["sr"] = sr
        cdur = cue.get("dur")
        if ent["params"]["loop"] and cdur is not None and cdur > 8.0:
            base = ent["fn"](**{**kw, "dur": 6.0})
            x = np.tile(base, int(np.ceil(cdur * sr / len(base))))[:int(round(cdur * sr))]
        else:
            x = ent["fn"](**kw)
        x = x.astype(np.float64)
        i0 = int(round(t0 * sr))
        a = max(0, -i0)
        x = x[a:]
        i0 = max(0, i0)
        x = x[:n - i0]
        m = len(x)
        if m < 2:
            continue
        f = min(int(0.01 * sr), m // 2)
        ramp = np.sin(np.linspace(0, np.pi / 2, f)) ** 2
        x[:f] *= ramp
        x[-f:] *= ramp[::-1]
        pan = cue.get("pan", ent["params"].get("pan_from", 0.0))
        pan_to = cue.get("pan_to", ent["params"].get("pan_to") if "pan" not in cue else None)
        pv = np.linspace(pan, pan_to, m) if pan_to is not None else np.full(m, float(pan))
        th = (np.clip(pv, -1, 1) + 1) * np.pi / 4
        g = float(cue.get("gain", 1.0))
        out[i0:i0 + m, 0] += x * g * np.cos(th)
        out[i0:i0 + m, 1] += x * g * np.sin(th)
    return out.astype(np.float32)


# ================================================================ selftest
def run_selftest():
    fails = []
    tonal = {"notification_soft_chime", "bicycle_bell", "street_vendor_bowl_ting", "glass_set_down", "spoon_on_plate_clink"}
    lowband = {"footsteps_wood", "footsteps_slippers", "footsteps_tile", "door_close_soft", "door_knock",
               "pillow_flop", "fridge_hum_open", "thunder_far", "washing_machine_spin", "motorbike_pass_by", "office_ac_room_tone"}
    hiband = {"rain_on_roof_tin", "frying_sizzle", "pen_scribble", "paper_page_turn", "cicadas_evening", "birds_morning", "zipper_bag"}
    for k, ent in LIBRARY.items():
        try:
            a = synth(k, seed=1)
            b = synth(k, seed=1)
            c = synth(k, seed=2)
            e = int(0.001 * SR)
            pk = float(np.max(np.abs(a)))
            if a.dtype != np.float32 or a.ndim != 1 or not np.all(np.isfinite(a)):
                fails.append(f"{k}: bad array")
            if float(np.sqrt(np.mean(a.astype(np.float64) ** 2))) < 2e-3:
                fails.append(f"{k}: silent")
            if pk > 0.6:
                fails.append(f"{k}: peak {pk:.2f}")
            if not np.array_equal(a, b):
                fails.append(f"{k}: not deterministic")
            if np.array_equal(a, c) or float(np.mean(np.abs(a - c))) < 1e-5:
                fails.append(f"{k}: seeds identical")
            if abs(float(a.mean())) > 0.01 * max(pk, 1e-6) + 1e-4:
                fails.append(f"{k}: DC")
            if ent["params"]["loop"]:
                step = abs(float(a[0]) - float(a[-1]))
                if step > 6 * float(np.std(np.diff(a))) + 1e-3:
                    fails.append(f"{k}: loop seam step {step:.3f}")
            elif max(float(np.max(np.abs(a[:e]))), float(np.max(np.abs(a[-e:])))) > 0.06 * pk + 1e-3:
                fails.append(f"{k}: edge click")
            if len(synth(k, seed=1, sr=22050)) != int(round(ent["params"]["dur"] * 22050)):
                fails.append(f"{k}: sr length")
            sp = np.abs(np.fft.rfft(a.astype(np.float64) * np.hanning(len(a)))) ** 2
            fr = np.fft.rfftfreq(len(a), 1 / SR)
            tot = sp.sum() + 1e-12
            if k in tonal and sp.max() / (np.median(sp) + 1e-12) < 1e4:
                fails.append(f"{k}: not tonal")
            if k in lowband and sp[fr < 2000].sum() / tot < 0.5:
                fails.append(f"{k}: not low-band")
            if k in hiband and sp[fr > 1500].sum() / tot < 0.5:
                fails.append(f"{k}: not high-band")
        except Exception as ex:
            fails.append(f"{k}: {type(ex).__name__}: {ex}")
    try:
        cues = [{"name": "foley.door_knock", "t": 0.5, "pan": -1.0, "gain": 0.5},
                {"name": "switch_click", "t0": 1.0, "pan": 1.0},
                {"name": "rain_on_roof_tin", "t": 0, "dur": 12, "seed": 3},
                {"name": "switch_click", "t": 99},
                {"name": "motorbike_pass_by", "t": 2.0}]
        m = render_foley_cues(cues, 5.0, sr=SR)
        if m.shape != (240000, 2) or m.dtype != np.float32 or not np.all(np.isfinite(m)):
            fails.append("render: shape/dtype")
        l = render_foley_cues([cues[0]], 3.0)
        rr = render_foley_cues([{"name": "door_knock", "t": 0, "pan": 1.0}], 3.0)
        if np.abs(l[:, 1]).max() > 1e-6 or np.abs(rr[:, 0]).max() > 1e-6:
            fails.append("render: hard pan leak")
        c0 = render_foley_cues([{"name": "door_knock", "t": 0}], 3.0)
        if abs(float(np.abs(c0[:, 0]).max()) - float(np.abs(c0[:, 1]).max())) > 1e-5:
            fails.append("render: centre pan unequal")
        try:
            render_foley_cues([{"name": "nope", "t": 0}], 1.0)
            fails.append("render: no KeyError")
        except KeyError:
            pass
    except Exception as ex:
        fails.append(f"render: {type(ex).__name__}: {ex}")
    return {"ok": not fails, "count": len(LIBRARY), "failures": fails}


if __name__ == "__main__":
    print(run_selftest())
