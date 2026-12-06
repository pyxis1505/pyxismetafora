#!/usr/bin/env python3
# PyxisMetafora v16.7.0
"""
audio_layers.py — layered, deterministic, stereo score synthesis for vertical-arena audio (v16.7.0).

Building blocks used by render_audio_engine.synth_arena_pulse_groove:
  - STYLE_PRESETS ("arena_pulse", "deep_ocean", "sky_rush", "underground_grit") + resolve_preset()
  - DrumKit: round-robin variants x soft/hard velocity layers; render_drums(): humanized, swung, ghost notes, fills, crash
  - render_bass(): sub + saw harmonics through an enveloped resonant low-pass
  - render_pad() / render_plucks(): detuned pad with filter LFO + ADSR, stereo-spread pluck arp
  - make_room_ir() / apply_reverb(): convolution reverb from a generated decaying-noise IR
  - sidechain_curve(): kick-triggered ducking; texture_bed(): room tone / air / vinyl / underwater bed
  - resolve_stems(): optional external copyright-free stems (assets/stems/<style>/<layer>.wav) with procedural fallback
Everything is seeded through stable_seed() (crc32), never Python's per-process salted str hash.
"""
import math
import zlib
from fractions import Fraction
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, lfilter, resample_poly

SR = 44100
LAYER_NAMES = ("drums", "bass", "music", "ambience")
STEM_EXTS = (".wav", ".flac", ".ogg")

CHORD_TONES = {"m": (0, 3, 7, 12), "M": (0, 4, 7, 12), "m7": (0, 3, 7, 10), "M7": (0, 4, 7, 11), "sus": (0, 5, 7, 12)}

_BASE_PRESET = dict(
    prog=[(62, "m"), (58, "M"), (60, "M"), (57, "M")],  # arp-register chord roots (midi); bass = root - 24
    lift=[(65, "M"), (67, "M")],                         # bright chords after the climax
    kick_f0=48.0, kick_sweep=115.0, kick_decay=16.0, kick_drive=1.45,
    snare_tone=185.0, snare_hp=1400.0, snare_decay=24.0, snare_drive=1.25,
    hat_hp=6200.0, hat_decay=65.0, hat_subdiv=2, hat_gain=1.0,
    swing=0.08, ghost_prob=0.5,
    rev_rt60=1.1, rev_wet=0.22,
    bass_cut=(2.2, 9.0), bass_q=2.5, bass_drive=1.4,
    pad_cut=(700.0, 2800.0), pad_gain=0.11, arp_subdiv=2,
    texture="room", underwater_cut=1950.0, ambience="coastal_breeze",
)

STYLE_PRESETS = {
    "arena_pulse": {},
    "deep_ocean": dict(
        prog=[(57, "m7"), (53, "M7"), (60, "M7"), (55, "M")], lift=[(60, "M7"), (65, "M7")],
        kick_f0=42.0, kick_sweep=70.0, kick_decay=12.0, kick_drive=1.1,
        snare_tone=150.0, snare_hp=900.0, snare_decay=18.0, hat_hp=4200.0, hat_decay=40.0, hat_gain=0.7,
        swing=0.10, ghost_prob=0.3, rev_rt60=2.4, rev_wet=0.34, bass_cut=(1.6, 5.0), pad_cut=(450.0, 2000.0),
        pad_gain=0.14, texture="ocean", underwater_cut=1400.0, ambience="ocean_breeze"),
    "sky_rush": dict(
        prog=[(64, "M"), (59, "M"), (61, "m"), (57, "M")], lift=[(66, "M"), (68, "M")],
        kick_f0=52.0, kick_sweep=130.0, kick_decay=20.0, snare_tone=220.0, snare_hp=2000.0, snare_decay=28.0,
        hat_hp=8000.0, hat_decay=80.0, hat_subdiv=4, swing=0.03, rev_rt60=1.6, rev_wet=0.24,
        bass_cut=(2.6, 11.0), pad_cut=(1200.0, 5200.0), arp_subdiv=4, texture="air",
        underwater_cut=6000.0, ambience="sunrise_rooftop"),
    "underground_grit": dict(
        prog=[(60, "m"), (56, "M"), (58, "M"), (55, "M")], lift=[(63, "M"), (65, "M")],
        kick_f0=45.0, kick_sweep=100.0, kick_decay=14.0, kick_drive=2.4,
        snare_tone=170.0, snare_hp=1100.0, snare_decay=20.0, snare_drive=2.0, hat_hp=5000.0, hat_decay=55.0,
        swing=0.12, rev_rt60=0.55, rev_wet=0.14, bass_cut=(2.8, 12.0), bass_q=3.5, bass_drive=2.2,
        pad_cut=(600.0, 2400.0), pad_gain=0.07, texture="vinyl", underwater_cut=2400.0,
        ambience="subway_platform"),
}


def stable_seed(*parts):
    return zlib.crc32("|".join(str(p) for p in parts).encode("utf-8")) & 0xFFFFFFFF


def resolve_preset(style, overrides=None):
    """Preset dict for `style` (unknown -> arena_pulse), optionally patched by story.audio.preset."""
    p = dict(_BASE_PRESET)
    p.update(STYLE_PRESETS.get(style, {}))
    if isinstance(overrides, dict):
        p.update({k: v for k, v in overrides.items() if k in _BASE_PRESET})
    return p


def midi_hz(m):
    return 440.0 * 2.0 ** ((float(m) - 69.0) / 12.0)


def lowpass(sig, cutoff, sr=SR):
    b, a = butter(2, min(0.95, cutoff / (sr * 0.5)), btype="low")
    return lfilter(b, a, sig).astype(np.float32)


def highpass(sig, cutoff, sr=SR):
    b, a = butter(2, max(0.002, min(0.95, cutoff / (sr * 0.5))), btype="high")
    return lfilter(b, a, sig).astype(np.float32)


def resonant_lp(sig, fc, q, sr=SR):
    """RBJ biquad low-pass with resonance q."""
    w0 = 2.0 * math.pi * min(fc, sr * 0.45) / sr
    alpha = math.sin(w0) / (2.0 * q)
    cw = math.cos(w0)
    b = np.array([(1 - cw) / 2, 1 - cw, (1 - cw) / 2])
    a = np.array([1 + alpha, -2 * cw, 1 - alpha])
    return lfilter(b / a[0], a / a[0], sig).astype(np.float32)


def _pan_gains(p):
    p = max(-1.0, min(1.0, float(p)))
    return math.sqrt(0.5 * (1.0 - p)), math.sqrt(0.5 * (1.0 + p))


class StereoBus:
    """Stereo accumulator with an extra mono reverb-send channel."""

    def __init__(self, n, sr=SR):
        self.n, self.sr = n, sr
        self.l = np.zeros(n, np.float32)
        self.r = np.zeros(n, np.float32)
        self.send = np.zeros(n, np.float32)

    def add(self, t, sig, gain=1.0, pan=0.0, send=0.0):
        i0 = int(round(t * self.sr))
        if i0 < 0 or i0 >= self.n:
            return
        i1 = min(self.n, i0 + len(sig))
        s = sig[:i1 - i0].astype(np.float32) * gain
        gl, gr = _pan_gains(pan)
        self.l[i0:i1] += s * gl
        self.r[i0:i1] += s * gr
        if send:
            self.send[i0:i1] += s * send

    def stereo(self):
        return np.stack([self.l, self.r], axis=1)


# ---------------------------------------------------------------- sections
def resolve_sections(dur, timeline, acfg, climax_t, twist_fallback=22.5):
    """Section times from story.timeline (L09 anchors) with the legacy hardcoded values as fallback."""
    tl = timeline or {}
    cut = None
    if "cutaway_start_t" in tl and "cutaway_end_t" in tl:
        cut = (float(tl["cutaway_start_t"]), float(tl["cutaway_end_t"]))
    elif dur > 17.8:
        cut = (14.4, 17.8)
    twist = tl.get("twist_gasp_t", acfg.get("silent_sec", twist_fallback))
    twist = float(twist) if twist is not None and 0.0 < float(twist) < dur else None
    cta = float(tl.get("cta_start_t", dur - 8.5))
    return {"dur": dur, "cut": cut, "twist": twist, "climax": float(climax_t), "cta": cta}


def energy_at(sec, t):
    if sec["cut"] and sec["cut"][0] <= t < sec["cut"][1]:
        return 0.52
    if t >= sec["cta"]:
        return 0.72
    if t >= sec["climax"]:
        return 1.12
    return 1.0


def _in_cut(sec, t):
    return bool(sec["cut"]) and sec["cut"][0] <= t < sec["cut"][1]


# ---------------------------------------------------------------- drums
class DrumKit:
    """Per drum: n round-robin variants, each a (soft, hard) pair crossfaded by velocity."""

    def __init__(self, preset, rng, sr=SR, n_var=4):
        self.sr, self.n_var, self.rng = sr, n_var, rng
        self.bank = {"kick": [], "snare": [], "hat": [], "open": []}
        self._queue = {k: [] for k in self.bank}
        self._last = {k: -1 for k in self.bank}
        for _ in range(n_var):
            for name, make in (("kick", self._kick), ("snare", self._snare), ("hat", self._hat), ("open", self._open)):
                u = rng.uniform(-1.0, 1.0, 3)
                noise = rng.normal(0, 1, int(0.4 * sr)).astype(np.float32)
                self.bank[name].append((make(preset, u, noise, 0.0), make(preset, u, noise, 1.0)))
        t = np.arange(int(1.6 * sr), dtype=np.float32) / sr
        n = highpass(rng.normal(0, 1, len(t)).astype(np.float32), 3500.0, sr)
        shimmer = sum(np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) for f in (3120.0, 4210.0, 5330.0, 6710.0, 8120.0))
        self.crash = ((n * 0.8 + shimmer * 0.06) * np.exp(-t * 2.8)).astype(np.float32)
        tb = np.arange(int(1.8 * sr), dtype=np.float32) / sr
        ph = 2 * np.pi * (40.0 * tb + 50.0 / 6.0 * (1.0 - np.exp(-6.0 * tb)))
        self.boom = (np.tanh(np.sin(ph) * 1.6) * np.exp(-tb * 2.2)).astype(np.float32)

    def _t(self, dur):
        return np.arange(int(dur * self.sr), dtype=np.float32) / self.sr

    def _kick(self, p, u, noise, hard):
        t = self._t(0.22)
        f0, sw, dec = p["kick_f0"] * (1 + 0.04 * u[0]), p["kick_sweep"] * (1 + 0.10 * u[1]), p["kick_decay"] * (1 + 0.10 * u[2])
        ph = 2 * np.pi * (f0 * t + sw / 34.0 * (1.0 - np.exp(-34.0 * t)))
        click = highpass(noise[:len(t)], 2500.0, self.sr) * np.exp(-t * 320.0) * (0.14 * hard)
        return np.tanh((np.sin(ph) * np.exp(-t * dec) + click) * p["kick_drive"] * (0.8 + 0.5 * hard)).astype(np.float32)

    def _snare(self, p, u, noise, hard):
        t = self._t(0.18)
        n = highpass(noise[:len(t)], p["snare_hp"] * (1 + 0.08 * u[0]), self.sr)
        if not hard:
            n = lowpass(n, 5200.0, self.sr)
        tone = np.sin(2 * np.pi * p["snare_tone"] * (1 + 0.03 * u[1]) * t * (1.0 + 0.12 * np.exp(-t * 60.0)))
        s = (n * (0.5 + 0.12 * hard) + tone * 0.45) * np.exp(-t * p["snare_decay"] * (1 + 0.10 * u[2]))
        return np.tanh(s * p["snare_drive"] * (0.85 + 0.35 * hard)).astype(np.float32)

    def _hat(self, p, u, noise, hard):
        t = self._t(0.07)
        n = highpass(noise[:len(t)], p["hat_hp"] * (1 + 0.08 * u[0]), self.sr)
        if not hard:
            n = lowpass(n, 9500.0, self.sr)
        return (n * np.exp(-t * p["hat_decay"] * (1 + 0.12 * u[1])) * (0.75 + 0.35 * hard)).astype(np.float32)

    def _open(self, p, u, noise, hard):
        t = self._t(0.30)
        n = highpass(noise[:len(t)], p["hat_hp"] * 0.8 * (1 + 0.06 * u[0]), self.sr)
        if not hard:
            n = lowpass(n, 9000.0, self.sr)
        return (n * np.exp(-t * (14.0 + 3.0 * u[1])) * (0.5 + 0.2 * hard)).astype(np.float32)

    def pick(self, name):
        """Round-robin over a reshuffled permutation, never repeating the previous variant back to back."""
        if not self._queue[name]:
            order = [int(i) for i in self.rng.permutation(self.n_var)]
            if order[0] == self._last[name]:
                order.append(order.pop(0))
            self._queue[name] = order
        self._last[name] = self._queue[name].pop(0)
        return self._last[name]

    def hit(self, name, vel):
        v = float(np.clip(vel, 0.05, 1.0))
        soft, hard = self.bank[name][self.pick(name)]
        w = v ** 1.5
        return (soft * (1.0 - w) + hard * w) * (v ** 0.8)


def _jitter(rng, scale, hum_ms):
    return float(np.clip(rng.normal(0.0, hum_ms * scale), -1.6 * hum_ms, 1.6 * hum_ms)) / 1000.0


def _fill_windows(sec, beat_s):
    """(start, ts, steps) windows ending at section boundaries: twist (or climax), cutaway edges, CTA."""
    pts = []
    if sec["twist"] is not None:
        pts.append((sec["twist"], 2.0, 8))
    elif sec["climax"] < sec["dur"]:
        pts.append((sec["climax"], 2.0, 8))
    if sec["cut"]:
        pts.extend([(sec["cut"][0], 1.0, 4), (sec["cut"][1], 1.0, 4)])
    if sec["climax"] < sec["cta"] < sec["dur"]:
        pts.append((sec["cta"], 1.0, 4))
    return [(ts - beats * beat_s, ts, steps) for ts, beats, steps in pts if ts - beats * beat_s >= 0.0]


def render_drums(sec, kit, preset, bpm, dur, n, rng, swing, hum_ms, sr=SR):
    """Humanized drum bus. Returns (StereoBus, kick_hits[(t, vel)])."""
    beat_s = 60.0 / bpm
    bus, kicks = StereoBus(n, sr), []
    fills = _fill_windows(sec, beat_s)
    subdiv = int(preset["hat_subdiv"])
    hg = preset["hat_gain"]

    def blocked(t):
        return any(a - 1e-6 <= t < b for a, b, _ in fills)

    def sw(sub, div):
        return swing * beat_s * (2.0 / div) if sub % 2 else 0.0

    def kick(t, vel, gain):
        t = max(0.0, t + _jitter(rng, 0.6, hum_ms))
        v = float(np.clip(vel * rng.uniform(0.92, 1.05), 0.1, 1.0))
        bus.add(t, kit.hit("kick", v), gain)
        kicks.append((t, v))

    def snare(t, vel, gain, send=0.35):
        t = max(0.0, t + _jitter(rng, 1.0, hum_ms))
        bus.add(t, kit.hit("snare", vel * rng.uniform(0.9, 1.05)), gain, pan=0.04, send=send)

    for a, ts, steps in fills:
        step_s = (ts - a) / steps
        for k in range(steps):
            u = k / max(1, steps - 1)
            snare(a + k * step_s, 0.3 + 0.65 * u ** 1.3, 0.30 * energy_at(sec, a), send=0.45)
        kick(ts - step_s * 0.5, 0.95, 0.40 * energy_at(sec, a))

    for b in range(int(math.ceil(dur / beat_s)) + 1):
        t = b * beat_s
        if t >= dur:
            break
        e, cut, cta, bib = energy_at(sec, t), _in_cut(sec, t), t >= sec["cta"], b % 4
        driving = not cut and not cta

        if bib in (0, 2) and not blocked(t):
            kick(t, 0.95 if bib == 0 else 0.78, 0.42 * e)
        if bib == 2 and driving and not blocked(t + 0.5 * beat_s):
            kick(t + 0.5 * beat_s + sw(1, 2), 0.62, 0.28 * e)
        if bib == 3 and driving and e >= 1.0 and rng.random() < 0.25 and not blocked(t + 0.75 * beat_s):
            kick(t + 0.75 * beat_s, 0.45, 0.22 * e)

        if bib in (1, 3) and not blocked(t) and (not cta or bib == 3):
            snare(t, 0.9 if not cta else 0.4, 0.30 * e)
            if driving and rng.random() < preset["ghost_prob"] and not blocked(t - 0.25 * beat_s):
                snare(t - 0.25 * beat_s, rng.uniform(0.16, 0.28), 0.30 * e, send=0.2)
        if bib == 2 and driving and rng.random() < preset["ghost_prob"] * 0.5 and not blocked(t + 0.75 * beat_s):
            snare(t + 0.75 * beat_s, rng.uniform(0.16, 0.26), 0.30 * e, send=0.2)

        for sub in range(subdiv):
            th = t + sub / subdiv * beat_s + sw(sub, subdiv)
            if blocked(th) or (cut and sub):
                continue
            th = max(0.0, th + _jitter(rng, 1.0, hum_ms))
            if bib == 3 and sub == subdiv // 2 and driving and e >= 1.0 and rng.random() < 0.4:
                bus.add(th, kit.hit("open", rng.uniform(0.6, 0.85)), 0.10 * e * hg, pan=0.25, send=0.2)
                continue
            base = 0.75 if sub == 0 else (0.5 if sub * 2 == subdiv else 0.33)
            gain = (0.11 if sub == 0 else 0.07) * e * hg
            bus.add(th, kit.hit("hat", base * rng.uniform(0.82, 1.12)), gain, pan=-0.45 if sub % 2 == 0 else 0.45)

    if 0.0 < sec["climax"] < dur:
        bus.add(sec["climax"], kit.crash, 0.22, pan=0.12, send=0.5)
        bus.add(sec["climax"], kit.boom, 0.45)
        bus.add(sec["climax"], kit.hit("kick", 1.0), 0.46)
        kicks.append((sec["climax"], 1.0))
    if sec["climax"] < sec["cta"] < dur:
        bus.add(sec["cta"], kit.crash, 0.09, pan=-0.12, send=0.5)
    return bus, kicks


# ---------------------------------------------------------------- bass
def _bass_note(f, dur, vel, preset, sr=SR):
    t = np.arange(int(dur * sr), dtype=np.float32) / sr
    src = np.sin(2 * np.pi * f * t) * 0.8
    for h in range(1, 11):
        if f * h < 9000.0:
            src += np.sin(2 * np.pi * f * h * t) * (0.5 / h)
    lo, hi = preset["bass_cut"]
    dark = resonant_lp(src, f * lo, preset["bass_q"], sr)
    bright = resonant_lp(src, f * hi, preset["bass_q"], sr)
    fe = np.exp(-t * 18.0) * vel
    sig = np.tanh((dark * (1.0 - fe) + bright * fe) * preset["bass_drive"] * 0.8)
    return (sig * np.exp(-t * 4.5) * np.minimum(1.0, t / 0.008)).astype(np.float32)


def render_bass(sec, preset, bpm, dur, n, rng, hum_ms, sr=SR):
    beat_s, swing = 60.0 / bpm, preset["swing"]
    out = np.zeros(n, np.float32)
    prog = preset["prog"]

    def put(t, f, d, vel, gain):
        i0 = int(round(max(0.0, t + _jitter(rng, 0.5, hum_ms)) * sr))
        if i0 >= n:
            return
        note = _bass_note(f, d, vel, preset, sr) * gain
        i1 = min(n, i0 + len(note))
        out[i0:i1] += note[:i1 - i0]

    for b in range(int(math.ceil(dur / beat_s)) + 1):
        t = b * beat_s
        if t >= dur:
            break
        e, cut, cta, bib = energy_at(sec, t), _in_cut(sec, t), t >= sec["cta"], b % 4
        root = midi_hz(prog[(b // 4) % len(prog)][0] - 24)
        nxt = midi_hz(prog[(b // 4 + 1) % len(prog)][0] - 24)
        if cut:
            if bib == 0:
                put(t, root, beat_s * 1.6, 0.6, 0.21 * e)
            continue
        if cta and bib in (1, 3):
            continue
        put(t, root, beat_s * 0.44 * (2.0 if cta else 1.0), 0.95, 0.21 * e)
        if cta:
            continue
        off = root * 2.0 if rng.random() < 0.3 else root
        if bib == 3 and rng.random() < 0.45:
            off = nxt * 1.5
        put(t + 0.5 * beat_s + swing * beat_s, off, beat_s * 0.40, rng.uniform(0.55, 0.8), 0.19 * e)
    return out


# ---------------------------------------------------------------- harmony
def _chord(sec, preset, bar_idx, t):
    seq = preset["lift"] if t >= sec["climax"] else preset["prog"]
    root, q = seq[bar_idx % len(seq)]
    return root, q, [root + i for i in CHORD_TONES[q]]


def render_pad(sec, preset, bpm, dur, n, rng, sr=SR):
    """Detuned 3-voice pad per bar: additive harmonics, LFO-swept cutoff, ADSR, level swell from sections."""
    bar_s = 4 * 60.0 / bpm
    rel = 0.8
    nbars = int(math.ceil(dur / bar_s))
    lo, hi = preset["pad_cut"]
    bus = StereoBus(n, sr)
    bar_t = np.arange(nbars) * bar_s
    lv = np.array([0.45 if not _in_cut(sec, t) else 1.0 for t in bar_t], np.float64)
    lv[bar_t >= sec["climax"]] = 1.3
    lv[bar_t >= sec["cta"]] = 0.9
    voices = ((-9.0, -0.9), (0.0, 0.0), (8.0, 0.9))
    for bi in range(nbars):
        t0 = bi * bar_s
        root, q, tones = _chord(sec, preset, bi, t0)
        notes = [midi_hz(root - 12 + i) for i in CHORD_TONES[q][:3]] + [midi_hz(tones[2])]
        tt = np.arange(int((bar_s + rel) * sr), dtype=np.float64) / sr
        ta = t0 + tt
        cutoff = lo + (hi - lo) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.11 * ta + 0.8))
        env = np.minimum(1.0, tt / 0.4) * (0.75 + 0.25 * np.exp(-tt / 0.5))
        env = env * np.where(tt > bar_s, np.exp(-(tt - bar_s) / (rel / 4.0)), 1.0)
        env[-int(0.02 * sr):] *= np.linspace(1.0, 0.0, int(0.02 * sr), dtype=np.float32)
        env = env * np.interp(ta, bar_t, lv).astype(np.float32)
        l, r = np.zeros_like(tt), np.zeros_like(tt)
        for f0 in notes:
            for cents, pan in voices:
                f = f0 * 2.0 ** ((cents + rng.uniform(-2.0, 2.0)) / 1200.0)
                sig = np.zeros_like(tt)
                ph0 = rng.uniform(0.0, 6.28)
                for h in range(1, 8):
                    if f * h > sr * 0.45:
                        break
                    sig += np.sin(2 * np.pi * h * f * tt + ph0 * h) * ((1.0 / h) / np.sqrt(1.0 + (h * f / cutoff) ** 4))
                gl, gr = _pan_gains(pan)
                l += sig * gl
                r += sig * gr
        k = preset["pad_gain"] / math.sqrt(len(notes) * len(voices)) * env
        i1 = min(n, int(round(t0 * sr)) + len(tt))
        i0 = int(round(t0 * sr))
        m = i1 - i0
        bus.l[i0:i1] += l[:m] * k[:m]
        bus.r[i0:i1] += r[:m] * k[:m]
        bus.send[i0:i1] += (l[:m] + r[:m]) * 0.5 * k[:m]
    return bus


def _pluck(f, dur, sr=SR):
    t = np.arange(int(dur * sr), dtype=np.float32) / sr
    sig = np.zeros_like(t)
    for h, a in enumerate((0.65, 0.25, 0.12, 0.06), start=1):
        sig += np.sin(2 * np.pi * f * h * t) * a * np.exp(-t * 8.5 * (1.0 + 0.9 * (h - 1)))
    return sig * np.minimum(1.0, t / 0.005)


def render_plucks(sec, preset, bpm, dur, n, rng, sr=SR):
    beat_s, swing, div = 60.0 / bpm, preset["swing"], int(preset["arp_subdiv"])
    bus = StereoBus(n, sr)
    idx = 0
    for b in range(int(math.ceil(dur / beat_s)) + 1):
        t = b * beat_s
        if t >= dur:
            break
        e = energy_at(sec, t)
        _, _, tones = _chord(sec, preset, b // 4, t)
        for s in range(div):
            ts = t + s / div * beat_s + (swing * beat_s * (2.0 / div) if s % 2 else 0.0) + _jitter(rng, 0.4, 10.0)
            f = midi_hz(tones[(b % 4 * div + s) % len(tones)])
            dur_a = beat_s * 0.84 / div
            sig = _pluck(f, dur_a, sr) + 0.6 * _pluck(f * 1.0035, dur_a, sr)
            bus.add(max(0.0, ts), sig, 0.16 * e * rng.uniform(0.85, 1.1), pan=0.6 * math.sin(idx * 1.9), send=0.35)
            idx += 1
    return bus


# ---------------------------------------------------------------- space
def make_room_ir(rt60, sr=SR, seed=0, damping=0.5):
    """Stereo decorrelated decaying-noise IR: low band rings longer than highs, plus early reflections."""
    rng = np.random.default_rng(seed)
    n = int(min(rt60 * 1.25, 3.2) * sr)
    t = np.arange(n, dtype=np.float32) / sr
    pre = int(0.012 * sr)
    out = []
    for _ in range(2):
        noise = rng.normal(0, 1, n).astype(np.float32)
        ir = (lowpass(noise, 1400.0, sr) * np.exp(-6.9078 * t / rt60)
              + 0.6 * highpass(noise, 1400.0, sr) * np.exp(-6.9078 * t / (rt60 * (1.0 - 0.6 * damping))))
        ir = np.concatenate([np.zeros(pre, np.float32), ir])[:n]
        for d in rng.uniform(0.008, 0.06, 6):
            ir[int(d * sr)] += rng.uniform(0.5, 1.2) * np.sign(rng.normal())
        out.append(ir / math.sqrt(float(np.sum(ir ** 2)) + 1e-9))
    return out[0], out[1]


def apply_reverb(send, irs):
    n = len(send)
    return np.stack([fftconvolve(send, ir)[:n] for ir in irs], axis=1).astype(np.float32)


def sidechain_curve(n, hits, depth, release=0.12, attack=0.004, sr=SR):
    """Gain curve ducking by `depth` on each (t, vel) hit: fast attack, exponential release."""
    g = np.ones(n, np.float32)
    k = np.arange(int((attack + release * 5.0) * sr), dtype=np.float32) / sr
    shape = np.where(k < attack, k / attack, np.exp(-(k - attack) / release)).astype(np.float32)
    for t, vel in hits:
        i0 = int(round(t * sr))
        if i0 < 0 or i0 >= n:
            continue
        i1 = min(n, i0 + len(k))
        np.minimum(g[i0:i1], (1.0 - depth * vel * shape)[:i1 - i0], out=g[i0:i1])
    return g


def texture_bed(kind, dur, seed, sr=SR):
    """Organic stereo bed: room tone / air / vinyl / underwater rumble + bubbles."""
    n = int(round(dur * sr))
    rng = np.random.default_rng(seed)
    t = np.arange(n, dtype=np.float32) / sr
    out = np.zeros((n, 2), np.float32)
    for ch in range(2):
        w = rng.normal(0, 1, n).astype(np.float32)
        room = lowpass(w, 900.0, sr) * 0.05 * (0.8 + 0.2 * np.sin(2 * np.pi * 0.07 * t + ch))
        if kind == "air":
            room = room * 0.5 + highpass(lowpass(w, 9000.0, sr), 3000.0, sr) * 0.010 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.13 * t + ch))
        elif kind == "vinyl":
            hiss = lowpass(w, 6000.0, sr) * 0.01
            pops = np.zeros(n, np.float32)
            pops[rng.integers(0, n, int(dur * 9))] = rng.uniform(-0.12, 0.12, int(dur * 9))
            room = room * 0.6 + hiss + highpass(pops, 1500.0, sr)
        elif kind == "ocean":
            rumble = lowpass(w, 140.0, sr) * 0.22 * (0.7 + 0.3 * np.sin(2 * np.pi * 0.06 * t + 2 * ch))
            room = room * 0.4 + rumble + lowpass(w, 600.0, sr) * 0.012
        out[:, ch] = room
    if kind == "ocean":
        for _ in range(int(dur * 0.9)):
            t0, f0 = rng.uniform(0.0, max(0.1, dur - 0.2)), rng.uniform(300.0, 700.0)
            tb = np.arange(int(0.09 * sr), dtype=np.float32) / sr
            bub = np.sin(2 * np.pi * (f0 + 900.0 * tb) * tb) * np.exp(-tb * 38.0) * rng.uniform(0.01, 0.04)
            i0 = int(t0 * sr)
            gl, gr = _pan_gains(rng.uniform(-0.8, 0.8))
            i1 = min(n, i0 + len(bub))
            out[i0:i1, 0] += bub[:i1 - i0] * gl
            out[i0:i1, 1] += bub[:i1 - i0] * gr
    return out


# ---------------------------------------------------------------- stems
def load_stem(path, sr, dur, xfade=0.05):
    """Load a stem file as float32 (N, 2): resample to sr, loop with crossfade or crop to dur, peak-normalise."""
    try:
        import soundfile as sf
        data, rate = sf.read(str(path), always_2d=True, dtype="float32")
    except Exception:
        import librosa
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            y, rate = librosa.load(str(path), sr=None, mono=False)
        data = np.atleast_2d(y).T.astype(np.float32)
    if data.shape[1] == 1:
        data = np.repeat(data, 2, axis=1)
    data = data[:, :2]
    if int(rate) != sr:
        fr = Fraction(sr, int(rate)).limit_denominator(1000)
        data = resample_poly(data, fr.numerator, fr.denominator, axis=0).astype(np.float32)
    n, xf = int(round(dur * sr)), int(xfade * sr)
    if len(data) < 2 * xf + 8:
        raise ValueError("stem too short")
    out = data
    while len(out) < n + xf:
        ramp = np.linspace(0.0, 1.0, xf, dtype=np.float32)[:, None]
        out = np.concatenate([out[:-xf], out[-xf:] * (1.0 - ramp) + data[:xf] * ramp, data[xf:]])
    out = out[:n]
    return (out * (0.8 / max(1e-6, float(np.max(np.abs(out)))))).astype(np.float32)


def resolve_stems(acfg, style, story_dir, skill_root, dur, sr=SR):
    """{layer: (N,2) array} for stems that load; prints one [INFO] line when stems were requested or found."""
    cfg = acfg.get("stems")
    if cfg is False or cfg == "off":
        return {}
    cfg = cfg if isinstance(cfg, dict) else {}
    found, failed = {}, []
    for layer in LAYER_NAMES:
        cands = []
        if cfg.get(layer):
            p = Path(str(cfg[layer]))
            cands = [p] if p.is_absolute() else [Path(story_dir) / p, Path(skill_root) / p]
        else:
            cands = [Path(skill_root) / "assets" / "stems" / style / (layer + ext) for ext in STEM_EXTS]
        hit = next((c for c in cands if c.is_file()), None)
        if hit is None:
            if cfg.get(layer):
                failed.append(f"{layer}(missing)")
            continue
        try:
            found[layer] = load_stem(hit, sr, dur)
        except Exception as exc:
            failed.append(f"{layer}({type(exc).__name__})")
    if found or failed:
        print(f"[INFO] audio stems: using {','.join(found) or 'none'}; procedural fallback for "
              f"{','.join([l for l in LAYER_NAMES if l not in found])}" + (f" [unavailable: {','.join(failed)}]" if failed else ""))
    return found
