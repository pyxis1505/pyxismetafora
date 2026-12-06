#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
PYXISMETAFORA v15.0 — PROCEDURAL CINEMA MUSIC COMPOSER & MICRO-FOLEY
Replaces flat static sine pads with warm, expressive, BPM-locked musical textures:
- Soft felt piano arpeggios (warm hammer attack + harmonic decay)
- Warm Rhodes electric-piano chord voicings
- Subtle plucked sub-bass pulse & dynamic climax swells
- Contextual Micro-Foley (chair creak, cup set-down, cloth rustle, soft key click, paper plane whoosh)
100% pure NumPy/SciPy, zero external audio assets required.
"""
import math
import numpy as np
from scipy.signal import butter, lfilter


def _lp(sig: np.ndarray, cutoff: float, sr: int = 44100, order: int = 2) -> np.ndarray:
    b, a = butter(order, min(0.95, cutoff / (sr * 0.5)), btype="low")
    return lfilter(b, a, sig)


def _bp(sig: np.ndarray, lo: float, hi: float, sr: int = 44100, order: int = 2) -> np.ndarray:
    b, a = butter(order, [max(0.001, lo / (sr * 0.5)), min(0.95, hi / (sr * 0.5))], btype="band")
    return lfilter(b, a, sig)


def _felt_piano_note(freq: float, dur: float, sr: int = 44100, vel: float = 0.75) -> np.ndarray:
    """Warm, intimate felt-piano tone with soft hammer thump & natural harmonic roll-off."""
    n = max(32, int(round(dur * sr)))
    t = np.arange(n, dtype=np.float64) / sr
    # Soft felt attack (12ms) + natural two-stage string decay
    env = (1.0 - np.exp(-t / 0.012)) * (0.65 * np.exp(-t / max(0.25, dur * 0.42)) + 0.35 * np.exp(-t / max(0.50, dur * 0.95)))
    env *= np.clip((dur - t) / 0.04, 0.0, 1.0)
    # Slightly detuned warm partials (piano string warmth, rolled off high end for felt character)
    tone = (
        0.62 * np.sin(2.0 * np.pi * freq * t)
        + 0.24 * np.sin(2.0 * np.pi * (freq * 2.0012) * t) * np.exp(-t * 2.6)
        + 0.09 * np.sin(2.0 * np.pi * (freq * 3.0025) * t) * np.exp(-t * 5.2)
        + 0.04 * np.sin(2.0 * np.pi * (freq * 4.004) * t) * np.exp(-t * 8.5)
    )
    # Subtle felt hammer thump on attack
    thump = np.sin(2.0 * np.pi * 115.0 * t) * np.exp(-t * 75.0) * 0.06
    return _lp((tone + thump) * env * vel, min(2800.0, freq * 5.5), sr=sr)


def _rhodes_chord(freqs: list[float], dur: float, sr: int = 44100, vel: float = 0.45) -> np.ndarray:
    """Warm Rhodes electric-piano chord pad with gentle bell tine & slow stereo tremolo."""
    n = max(64, int(round(dur * sr)))
    t = np.arange(n, dtype=np.float64) / sr
    env = (1.0 - np.exp(-t / 0.035)) * np.exp(-t / max(0.8, dur * 0.85)) * np.clip((dur - t) / 0.08, 0.0, 1.0)
    trem = 0.88 + 0.12 * np.sin(2.0 * np.pi * 2.8 * t)
    sig = np.zeros(n, dtype=np.float64)
    scale = 1.0 / max(1, len(freqs))
    for k, f in enumerate(freqs):
        ph = k * 0.55
        sig += (0.76 * np.sin(2.0 * np.pi * f * t + ph) + 0.18 * np.sin(2.0 * np.pi * (f * 2.0) * t) * np.exp(-t * 3.2)) * scale
    return _lp(sig * env * trem * vel, 2200.0, sr=sr)



def _warm_string_swell(freqs: list[float], dur: float, sr: int = 44100, vel: float = 0.34) -> np.ndarray:
    """Lush warm cinematic cello/violin pad swell for emotional climax endings (slow attack, silky release)."""
    n = max(1, int(round(dur * sr)))
    t = np.linspace(0.0, dur, n, endpoint=False)
    sig = np.zeros(n, dtype=np.float64)
    for idx, f in enumerate(freqs):
        vib = 1.0 + 0.0022 * np.sin(2.0 * np.pi * (4.6 + idx * 0.3) * t)
        phase = 2.0 * np.pi * f * np.cumsum(vib) / sr
        sig += 0.55 * np.sin(phase) + 0.25 * np.sin(phase * 2.0) + 0.12 * np.sin(phase * 3.0)
        sig += 0.40 * np.sin(2.0 * np.pi * (f * 1.0028) * t)
    sig /= max(1.0, len(freqs))
    env = np.sin(np.pi * np.clip(t / max(0.05, dur), 0.0, 1.0)) ** 0.85
    return _lp(sig * env * vel, 1850.0, sr=sr, order=2)


def _warm_bass_note(freq: float, dur: float, sr: int = 44100, vel: float = 0.36) -> np.ndarray:
    n = max(32, int(round(dur * sr)))
    t = np.arange(n, dtype=np.float64) / sr
    env = (1.0 - np.exp(-t / 0.018)) * np.exp(-t / max(0.35, dur * 0.65)) * np.clip((dur - t) / 0.04, 0.0, 1.0)
    sig = 0.82 * np.sin(2.0 * np.pi * freq * t) + 0.18 * np.sin(2.0 * np.pi * (freq * 2.0) * t) * np.exp(-t * 4.0)
    return _lp(sig * env * vel, 420.0, sr=sr)


# Curated emotional chord progressions (root bass + Rhodes voicing + felt piano arpeggio notes)
SCORE_MOODS = {
    "midnight_lofi": {
        "chords": [
            (73.42, [220.00, 261.63, 329.63, 392.00]),  # Dm9
            (65.41, [196.00, 246.94, 293.66, 329.63]),  # Cmaj9
            (58.27, [174.61, 220.00, 261.63, 329.63]),  # Bbmaj7
            (55.00, [164.81, 220.00, 261.63, 329.63]),  # Am7
        ],
        "arp_density": 0.5, "vel": 0.62, "bass": 0.34,
    },
    "tense_pulse": {
        "chords": [
            (73.42, [220.00, 261.63, 329.63, 349.23]),  # Dm(add4)
            (69.30, [220.00, 261.63, 311.13, 392.00]),  # C#dim/tense
            (65.41, [196.00, 261.63, 293.66, 349.23]),  # Csus4
            (55.00, [164.81, 220.00, 246.94, 329.63]),  # Asus2
        ],
        "arp_density": 1.0, "vel": 0.68, "bass": 0.42,
    },
    "calm_breathe": {
        "chords": [
            (87.31, [261.63, 329.63, 392.00, 440.00]),  # Fmaj9
            (65.41, [246.94, 293.66, 329.63, 392.00]),  # Cmaj9
        ],
        "arp_density": 0.5, "vel": 0.56, "bass": 0.28,
    },
    "golden_uplift": {
        "chords": [
            (87.31, [261.63, 329.63, 392.00, 523.25]),  # Fmaj7 bright
            (98.00, [293.66, 349.23, 440.00, 523.25]),  # G6/9
            (65.41, [261.63, 329.63, 392.00, 493.88]),  # Cmaj7
            (82.41, [246.94, 329.63, 392.00, 493.88]),  # Em7
        ],
        "arp_density": 1.0, "vel": 0.72, "bass": 0.36,
    },
    "warm_cafe": {
        "chords": [
            (87.31, [220.00, 261.63, 329.63, 392.00]),
            (98.00, [246.94, 293.66, 349.23, 440.00]),
            (65.41, [246.94, 293.66, 329.63, 392.00]),
            (55.00, [196.00, 246.94, 261.63, 329.63]),
        ],
        "arp_density": 0.5, "vel": 0.64, "bass": 0.32,
    },
    "melancholy_rain": {
        "chords": [
            (55.00, [196.00, 246.94, 261.63, 329.63]),
            (87.31, [220.00, 261.63, 329.63, 392.00]),
            (73.42, [220.00, 261.63, 329.63, 349.23]),
            (82.41, [196.00, 246.94, 293.66, 329.63]),
        ],
        "arp_density": 0.5, "vel": 0.58, "bass": 0.30,
    },
}


def compose_cinema_score(
    segments: list[tuple[float, float, str]],
    total_dur: float,
    bpm: float = 96.0,
    sr: int = 44100,
    climax_window: tuple[float, float] | None = None,
    climax_style: str = "string_swell",
) -> np.ndarray:
    """
    Composes a rich, BPM-locked procedural cinema score (felt piano arpeggios + warm Rhodes
    chords + soft sub-bass pulse) with smooth crossfades between emotional mood segments.
    Returns mono float64 array of length int(round(total_dur * sr)).
    """
    n_tot = int(round(total_dur * sr))
    out = np.zeros(n_tot, dtype=np.float64)
    beat_s = 60.0 / max(40.0, float(bpm))
    bar_s = beat_s * 4.0

    def _add(t_sec: float, arr: np.ndarray, gain: float = 1.0):
        i0 = int(round(t_sec * sr))
        i1 = min(n_tot, i0 + len(arr))
        if i0 >= 0 and i1 > i0:
            out[i0:i1] += arr[: i1 - i0] * gain

    for t0, t1, mood in segments:
        prof = SCORE_MOODS.get(mood, SCORE_MOODS["midnight_lofi"])
        chords = prof["chords"]
        cur = float(t0)
        bar_idx = 0
        while cur < t1 - 0.15:
            rem = min(bar_s, t1 - cur + 0.35)
            bass_f, notes = chords[bar_idx % len(chords)]
            # 1. Warm Rhodes chord pad on beat 1
            _add(cur, _rhodes_chord(notes, min(bar_s * 1.05, rem + 0.3), sr=sr, vel=0.28 * prof["vel"]))
            # 2. Gentle warm sub-bass on beat 1 (and subtle beat 3 pulse in tense/uplift)
            _add(cur, _warm_bass_note(bass_f, beat_s * 1.8, sr=sr, vel=prof["bass"]))
            if cur + beat_s * 2.0 < t1:
                _add(cur + beat_s * 2.0, _warm_bass_note(bass_f * 1.0, beat_s * 1.6, sr=sr, vel=prof["bass"] * 0.72))
            # 3. Expressive felt-piano arpeggio motif across the bar
            step_beats = 0.5 if prof["arp_density"] >= 1.0 else 1.0
            b = 0.0
            ni = 0
            while b < 4.0 and (cur + b * beat_s) < t1 - 0.05:
                nf = notes[ni % len(notes)] * (2.0 if (ni % 5 == 3 and mood == "golden_uplift") else 1.0)
                accent = 0.82 if (b % 2.0 == 0.0) else 0.58
                _add(cur + b * beat_s, _felt_piano_note(nf, beat_s * 1.35, sr=sr, vel=0.36 * prof["vel"] * accent))
                b += step_beats
                ni += 1
            cur += bar_s
            bar_idx += 1

    # v15.5 Multi-Style Dramatic Ending Music (string_swell | solo_piano_fade | warm_chord_resolve | heartbeat_to_silence)
    if climax_window is not None:
        cw0, cw1 = float(climax_window[0]), float(climax_window[1])
        cdur = max(0.8, cw1 - cw0)
        if climax_style == "solo_piano_fade":
            for off_s, nf, vel in [(0.10, 392.00, 0.42), (0.85, 493.88, 0.38), (1.70, 523.25, 0.44), (2.75, 659.25, 0.34)]:
                if cw0 + off_s < cw1 - 0.25:
                    _add(cw0 + off_s, _felt_piano_note(nf, min(2.8, cw1 - (cw0 + off_s)), sr=sr, vel=vel), gain=1.0)
        elif climax_style == "warm_chord_resolve":
            _add(cw0, _rhodes_chord([196.00, 246.94, 293.66, 392.00], cdur * 0.55, sr=sr, vel=0.44), gain=1.0)
            _add(cw0 + cdur * 0.45, _rhodes_chord([130.81, 196.00, 261.63, 329.63, 392.00], cdur * 0.65, sr=sr, vel=0.48), gain=1.0)
            _add(cw0 + cdur * 0.45, _warm_string_swell([130.81, 261.63, 329.63], cdur * 0.62, sr=sr, vel=0.36), gain=1.0)
        elif climax_style == "heartbeat_to_silence":
            # Gentle thinning out to a single tender felt-piano resolution note
            i0 = int(round(cw0 * sr)); i1 = min(n_tot, int(round(cw1 * sr)))
            if i1 > i0:
                out[i0:i1] *= np.linspace(1.0, 0.25, i1 - i0)
            _add(cw0 + cdur * 0.42, _felt_piano_note(523.25, min(2.6, cdur * 0.55), sr=sr, vel=0.42), gain=1.0)
        else:
            # Default: lush warm string_swell + suspended felt-piano sparkle
            swell = _warm_string_swell([130.81, 196.00, 261.63, 329.63, 392.00, 493.88], cdur, sr=sr, vel=0.52)
            _add(cw0, swell, gain=1.0)
            for off_s, nf in [(0.18, 523.25), (0.92, 659.25), (1.72, 783.99), (2.60, 987.77)]:
                nt = cw0 + off_s
                if nt < cw1 - 0.35:
                    _add(nt, _felt_piano_note(nf, min(2.4, cw1 - nt), sr=sr, vel=0.38), gain=1.0)

    # Gentle master warmth & anti-clip
    peak = max(1e-6, float(np.max(np.abs(out))))
    if peak > 0.85:
        out *= 0.85 / peak
    return out


# =============================================================================
# v15.0 CONTEXTUAL MICRO-FOLEY LIBRARY
# =============================================================================
def sfx_soft_key_click(freq: float = 1380.0, sr: int = 44100, amp: float = 0.14) -> np.ndarray:
    n = int(0.032 * sr); t = np.arange(n) / sr
    return (np.sin(2 * np.pi * freq * t) * np.exp(-t * 145.0) + np.sin(2 * np.pi * (freq * 0.45) * t) * np.exp(-t * 95.0) * 0.5) * amp


def sfx_chair_creak(dur: float = 0.28, sr: int = 44100, amp: float = 0.14) -> np.ndarray:
    n = max(32, int(dur * sr)); t = np.arange(n) / sr
    f = 240.0 + 75.0 * np.sin(2 * np.pi * 8.5 * t)
    env = np.sin(np.pi * t / dur) ** 1.4
    return _bp(np.sin(2 * np.pi * np.cumsum(f) / sr) * env, 180.0, 950.0, sr=sr) * amp


def sfx_cup_setdown(sr: int = 44100, amp: float = 0.18) -> np.ndarray:
    n = int(0.16 * sr); t = np.arange(n) / sr
    clink = np.sin(2 * np.pi * 2420 * t) * np.exp(-t * 36.0) * 0.45
    thud = np.sin(2 * np.pi * (170 * np.exp(-t * 28) + 72) * t) * np.exp(-t * 30.0) * 0.65
    return (clink + thud) * amp


def sfx_cloth_rustle(dur: float = 0.22, sr: int = 44100, amp: float = 0.12) -> np.ndarray:
    n = max(32, int(dur * sr)); t = np.arange(n) / sr
    rng = np.random.default_rng(1501)
    return _bp(rng.standard_normal(n), 750.0, 3200.0, sr=sr) * (np.sin(np.pi * t / dur) ** 1.3) * amp


def sfx_paper_plane_whoosh(dur: float = 0.65, sr: int = 44100, amp: float = 0.16) -> np.ndarray:
    n = max(32, int(dur * sr)); t = np.arange(n) / sr
    rng = np.random.default_rng(1502)
    air = _bp(rng.standard_normal(n), 420.0, 2600.0, sr=sr) * (np.sin(np.pi * t / dur) ** 1.6)
    shimmer = np.sin(2 * np.pi * (659.25 + 180.0 * (t / dur)) * t) * np.sin(np.pi * t / dur) * 0.16
    return (air * 0.85 + shimmer) * amp


def sfx_passerby_whoosh(dur: float = 0.72, sr: int = 44100, amp: float = 0.22) -> np.ndarray:
    """Soft cinematic air-displacement whoosh for foreground passerby / doorway / gust loop wipes."""
    n = max(32, int(round(dur * sr)))
    t = np.linspace(0.0, dur, n, endpoint=False)
    rng = np.random.default_rng(1540)
    noise = rng.standard_normal(n)
    low_body = _lp(noise, 480.0, sr=sr, order=2)
    air_mid = _bp(noise, 320.0, 1400.0, sr=sr, order=2)
    env = np.sin(np.pi * (t / max(0.05, dur))) ** 1.6
    sig = (0.72 * low_body + 0.38 * air_mid) * env
    peak = max(1e-6, float(np.max(np.abs(sig))))
    return (sig / peak) * amp
