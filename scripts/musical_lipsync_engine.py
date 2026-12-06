#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
PyxisMetafora v3 — Audio-Locked Musical Lip-Sync Engine (Animal Crossing / Celeste style)
- Generates character-distinct musical syllable blips (no voiceover) synced 1-to-1 with mouth animation
- Exports lipsync_schedule.json + provides get_mouth_open(schedule, speaker, panel, t)
- Includes door creak, angry slam thud, lightbulb ding, paper rustle & +/- meter chimes
"""
import json
import math
import zlib
import numpy as np
from scipy.signal import butter, lfilter

SR = 48000


def _lowpass(sig, cutoff, order=3):
    b, a = butter(order, min(0.95, cutoff / (SR * 0.5)), btype="low")
    return lfilter(b, a, sig)


def _bandpass(sig, f_lo, f_hi, order=2):
    b, a = butter(order, [max(0.001, f_lo / (SR * 0.5)), min(0.95, f_hi / (SR * 0.5))], btype="band")
    return lfilter(b, a, sig)


_VOWEL_FORMANTS = [
    (680.0, 1180.0),   # "ah"
    (520.0, 1780.0),   # "eh"
    (460.0,  940.0),   # "oh"
    (380.0, 1520.0),   # "uh"
    (340.0, 2050.0),   # "ih"
]


def synth_syllable_blip(speaker, mood, pitch_hz, dur=0.088, gain=1.0, bend=0.0, vowel_idx=0, formant_shift=None, breathiness=0.035):
    """
    v9.4 Natural Conversational Formant Speech Synth (NO musical melody / xylophone!):
    Uses a warm human-like glottal buzz shaped through two soft vocal-tract formant resonators (F1, F2)
    + subtle natural speech inflection so dialogue sounds like cozy, natural talking!
    """
    n = max(64, int(SR * dur))
    t = np.linspace(0, dur, n, endpoint=False)
    u = t / max(1e-4, dur)
    # Natural syllable envelope: quick soft consonant onset + rounded vowel body + gentle release
    env = (1.0 - np.exp(-t / 0.011)) * np.exp(-t / (dur * 0.62)) * np.minimum(1.0, (dur - t) / 0.014)

    # Subtle human pitch curve (small conversational inflection, NOT musical jumps)
    # v14.33 Safety Clamp: bend is a dimensionless ratio (-0.12..+0.12), NEVER Hz!
    bend_safe = max(-0.12, min(0.12, float(bend)))
    f_curve = np.maximum(65.0, pitch_hz * (1.0 + 0.018 * np.sin(np.pi * u) + bend_safe * (u ** 1.25)))
    ph = 2.0 * np.pi * np.cumsum(f_curve) / SR

    # Warm soft glottal source (rich fundamental + rolled-off harmonics + tiny breath whisper)
    glottal = (
        0.72 * np.sin(ph)
        + 0.36 * np.sin(2.0 * ph)
        + 0.20 * np.sin(3.0 * ph)
        + 0.11 * np.sin(4.0 * ph)
        + 0.06 * np.sin(5.0 * ph)
    )
    rng = np.random.default_rng(int(pitch_hz * 10) + vowel_idx * 37)
    breath = _bandpass(rng.standard_normal(n), 900, 3200) * float(breathiness)

    # Shape through 2 warm vowel formants (F1 + F2) shifted slightly by speaker voice size
    f1, f2 = _VOWEL_FORMANTS[vowel_idx % len(_VOWEL_FORMANTS)]
    if formant_shift is not None:
        fs = max(0.82, min(1.22, float(formant_shift)))
        f1, f2 = f1 * fs, f2 * fs
    elif speaker in ("strict_parent", "boss", "antagonist"):
        f1, f2 = f1 * 0.86, f2 * 0.88
    elif speaker in ("calm_parent", "mentor", "guide"):
        f1, f2 = f1 * 1.06, f2 * 1.05
    else:
        f1, f2 = f1 * 1.02, f2 * 1.02

    src = (glottal + breath) * env
    body = _lowpass(src, 420.0) * 0.42
    res1 = _bandpass(src, max(180.0, f1 - 140.0), min(2800.0, f1 + 140.0), order=2) * 0.62
    res2 = _bandpass(src, max(600.0, f2 - 220.0), min(3800.0, f2 + 220.0), order=2) * 0.26
    sig = _lowpass(body + res1 + res2, 3200.0)
    # v10.2 RMS-normalized vocal presence so natural conversational speech cuts cleanly over music!
    rms_v = float(np.sqrt(np.mean(sig ** 2))) + 1e-6
    sig = (sig / rms_v) * 0.24
    return np.clip(sig * (1.08 if speaker in ("strict_parent", "boss", "antagonist") else 1.00) * gain, -0.95, 0.95)


_FUNC_WORDS = {"a", "an", "the", "to", "of", "in", "on", "for", "my", "it", "is", "me", "you", "your", "i", "we", "and", "or", "at"}


def build_dialogue_schedule(dialogue_lines):
    """
    v9.4 Natural Conversational Speech Schedule:
    - Each character speaks around a narrow, realistic human fundamental pitch (f0 +/- 7%) — NO musical melody!
    - Natural intonation contours: gentle rise on '?', slight lift on '!', soft downward sigh on '...'.
    - Cycles natural vowel formants per syllable with conversational pacing and softer function words.
    """
    schedule = {}
    for line_id, start_t, speaker, mood, text, pan, panel in dialogue_lines:
        words = text.split()
        rng = np.random.default_rng(zlib.crc32(str(line_id).encode("utf-8")) % (2**31))

        # Realistic narrow speaking voice centers (Hz) — zero sing-song melody!
        if speaker in ("strict_parent", "boss", "antagonist"):
            f0 = 132.0 if mood == "angry" else 142.0
            base_step = 0.096 if mood == "angry" else 0.106
        elif speaker in ("calm_parent", "mentor", "guide"):
            f0 = 248.0 if mood == "excited" else 232.0
            base_step = 0.092 if mood == "excited" else 0.104
        else:
            f0 = 212.0 if mood in ("excited", "warm") else 188.0
            base_step = 0.092 if mood == "excited" else 0.108

        is_q = text.strip().endswith("?")
        is_exc = "!" in text
        is_ellip = "..." in text

        word_syls = []
        for w in words:
            clean = "".join(ch for ch in w if ch.isalpha() or ch.isdigit())
            word_syls.append(max(1, min(3, (len(clean) + 2) // 3)))
        total_syl = max(1, sum(word_syls))

        pulses = []
        cur_t = start_t
        syl_idx = 0
        for wi, (w, n_syl) in enumerate(zip(words, word_syls)):
            clean_low = "".join(ch for ch in w if ch.isalpha()).lower()
            is_func = clean_low in _FUNC_WORDS and not w.isupper()
            w_emph = 1.12 if (w.isupper() and len(clean_low) >= 2) else (0.76 if is_func else 1.0)
            step = base_step * (0.85 if is_func else (1.06 if is_ellip else 1.0))

            for si in range(n_syl):
                u_p = syl_idx / max(1, total_syl - 1)
                # Narrow natural conversational pitch drift (+/- 6..9% around f0)
                if is_q and u_p > 0.72:
                    p_mul = 1.02 + 0.09 * ((u_p - 0.72) / 0.28)
                    bend = 0.08
                elif is_ellip and u_p > 0.62:
                    p_mul = 0.99 - 0.08 * ((u_p - 0.62) / 0.38)
                    bend = -0.07
                elif is_exc:
                    p_mul = 1.02 + 0.05 * math.sin(u_p * math.pi) + (0.04 if w.isupper() else 0.0)
                    bend = 0.04 if si == 0 else -0.01
                else:
                    p_mul = 0.98 + 0.04 * math.sin(u_p * math.pi)
                    bend = -0.03 if u_p > 0.84 else 0.01

                pitch = f0 * p_mul * float(rng.uniform(0.97, 1.03))
                dur_s = step * (0.90 if si == n_syl - 1 else 0.78)
                g_syl = w_emph * (0.85 if (is_ellip and u_p > 0.65) else 1.0)
                v_idx = int((ord(clean_low[0]) + si + int(rng.integers(0, 3))) % 5) if clean_low else (syl_idx % 5)
                pulses.append({
                    "t": round(cur_t, 4),
                    "dur": round(dur_s, 4),
                    "pitch": round(pitch, 2),
                    "gain": round(g_syl, 3),
                    "bend": round(bend, 3),
                    "vowel": v_idx,
                })
                cur_t += step
                syl_idx += 1

            if "..." in w:
                cur_t += 0.15
            elif any(p in w for p in (".", "!", "?")):
                cur_t += 0.11
            elif "," in w:
                cur_t += 0.08
            else:
                cur_t += 0.026

        schedule[line_id] = {
            "speaker": speaker, "mood": mood, "panel": panel, "pan": pan, "text": text,
            "start": start_t, "end": round(pulses[-1]["t"] + pulses[-1]["dur"] + 0.05, 4),
            "pulses": pulses,
        }
    return schedule


def get_mouth_open(schedule, speaker, panel, t):
    """Return exact millisecond mouth opening amplitude (0.0 .. 1.0) synced to musical blips."""
    for item in schedule.values():
        if item["speaker"] != speaker:
            continue
        if item["panel"] != "both" and item["panel"] != panel:
            continue
        if item["start"] - 0.02 <= t <= item["end"] + 0.02:
            for p in item["pulses"]:
                if p["t"] <= t <= p["t"] + p["dur"]:
                    u = (t - p["t"]) / max(1e-4, p["dur"])
                    return float(math.sin(math.pi * u))
            return 0.08
    return 0.0


def angry_thud(dur=0.22):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = 110.0 * np.exp(-t / 0.04) + 38.0
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.065) * 0.58


def door_creak(dur=0.26):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    f = 340.0 + 90.0 * np.sin(2 * np.pi * 7.0 * t)
    env = np.maximum(0.0, np.sin(np.pi * t / dur)) ** 1.2
    return _bandpass(np.sin(2 * np.pi * np.cumsum(f) / SR) * env, 280, 1200) * 0.24


def lightbulb_ding(dur=0.42):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    return (np.sin(2 * np.pi * 1046.50 * t) * np.exp(-t / 0.14) + 0.5 * np.sin(2 * np.pi * 1567.98 * t) * np.exp(-t / 0.10)) * 0.34


def footstep_soft(dur=0.07):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    n = _bandpass(np.random.default_rng(19).standard_normal(len(t)), 140, 620)
    return n * np.exp(-t / 0.018) * 0.18


def door_latch(dur=0.09):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    click = np.sin(2 * np.pi * 1450 * t) * np.exp(-t / 0.008)
    clunk = np.sin(2 * np.pi * 240 * t) * np.exp(-t / 0.022)
    return (click * 0.45 + clunk * 0.55) * 0.28


def clock_tick(dur=0.035):
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    return np.sin(2 * np.pi * 2200 * t) * np.exp(-t / 0.005) * 0.14


# --- v4.0 SOUNDSCAPE AMBIENCE BEDS & AUTOMATIC SIDECHAIN DIALOGUE DUCKING ---

def ambient_soft_rain(dur, seed=401):
    """Gentle procedural twilight rain patter bed."""
    n = int(SR * dur)
    noise = np.random.default_rng(seed).standard_normal(n)
    return _bandpass(noise, 1200, 6800) * 0.035


def ambient_morning_city(dur, seed=402):
    """Subtle warm morning outdoor air/breeze bed."""
    n = int(SR * dur)
    noise = np.random.default_rng(seed).standard_normal(n)
    return _bandpass(noise, 180, 950) * 0.022


def ambient_theater_hush(dur, seed=403):
    """Low intimate dark-stage room tone."""
    n = int(SR * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    noise = _lowpass(np.random.default_rng(seed).standard_normal(n), 220) * 0.025
    hum = np.sin(2 * np.pi * 62.0 * t) * 0.012
    return noise + hum


def apply_dialogue_ducking(music_buf, schedule, duck_db=-3.0, attack_s=0.035, release_s=0.120):
    """Smoothly duck stereo music bed whenever musical lip-sync dialogue lines play."""
    n = len(music_buf)
    gain_env = np.ones(n, dtype=np.float64)
    duck_lin = 10.0 ** (duck_db / 20.0)  # ~0.708 for -3 dB
    att = max(1, int(attack_s * SR))
    rel = max(1, int(release_s * SR))
    for item in schedule.values():
        i0 = max(0, int(item["start"] * SR))
        i1 = min(n, int(item["end"] * SR))
        if i1 <= i0:
            continue
        gain_env[i0:i1] = np.minimum(gain_env[i0:i1], duck_lin)
        a0 = max(0, i0 - att)
        if i0 > a0:
            ramp_in = np.linspace(1.0, duck_lin, i0 - a0)
            gain_env[a0:i0] = np.minimum(gain_env[a0:i0], ramp_in)
        r1 = min(n, i1 + rel)
        if r1 > i1:
            ramp_out = np.linspace(duck_lin, 1.0, r1 - i1)
            gain_env[i1:r1] = np.minimum(gain_env[i1:r1], ramp_out)
    out = music_buf.copy()
    out[:, 0] *= gain_env
    out[:, 1] *= gain_env
    return out


# --- v5.2 CINEMATIC TRANSITION & IMPACT SFX LIBRARY ---

def brake_squeal(dur=1.1, sr=48000):
    """Subtle realistic metallic train brake deceleration hiss & high harmonic squeal."""
    t = np.linspace(0, dur, int(sr * dur), endpoint=False)
    rng = np.random.default_rng(5201)
    hiss = rng.standard_normal(len(t)) * 0.10
    squeal = (np.sin(2 * np.pi * (2450.0 - 380.0 * (t / dur)) * t) * 0.08
              + np.sin(2 * np.pi * (3680.0 - 520.0 * (t / dur)) * t) * 0.04)
    env = np.clip(t / 0.18, 0.0, 1.0) * np.clip((dur - t) / 0.25, 0.0, 1.0)
    return (hiss + squeal) * env


def heavy_thud(dur=0.45, sr=48000):
    """Weighty bass impact + cabin floor thump when dropping a heavy burden/suitcase."""
    t = np.linspace(0, dur, int(sr * dur), endpoint=False)
    rng = np.random.default_rng(5202)
    body = np.sin(2 * np.pi * (88.0 * np.exp(-t * 16.0) + 28.0) * t) * np.exp(-t * 10.5) * 0.75
    snap = rng.standard_normal(len(t)) * np.exp(-t * 32.0) * 0.22
    return body + snap


def passby_whoosh(dur=0.32, sr=48000):
    """Rhythmic tunnel-light / pillar pass-by air whoosh for moving vehicles."""
    t = np.linspace(0, dur, int(sr * dur), endpoint=False)
    rng = np.random.default_rng(5203)
    env = np.sin(np.pi * t / dur) ** 1.6
    sig = rng.standard_normal(len(t)) * 0.22 + np.sin(2 * np.pi * (140.0 + 90.0 * np.sin(np.pi * t / dur)) * t) * 0.12
    return sig * env


def warm_exhale_swell(dur=1.4, sr=48000):
    """Gentle airy relief swell + harmonic shimmer when emotional tension breaks into clarity."""
    t = np.linspace(0, dur, int(sr * dur), endpoint=False)
    rng = np.random.default_rng(5204)
    air = rng.standard_normal(len(t)) * 0.045 * np.sin(np.pi * t / dur)
    chime = (np.sin(2 * np.pi * 523.25 * t) * 0.10 + np.sin(2 * np.pi * 659.25 * t) * 0.08 + np.sin(2 * np.pi * 783.99 * t) * 0.06)
    env = np.clip(t / 0.45, 0.0, 1.0) * np.exp(-np.maximum(0.0, t - 0.35) * 2.2)
    return air + chime * env


def weather_to_morning_bed(dur, trans_start, trans_dur=4.5, sr=48000):
    """Smooth v6.0 weather-to-audio crossfade: storm rain -> calm breeze -> morning city + gentle distant birdsong."""
    n = int(sr * dur)
    t = np.linspace(0, dur, n, endpoint=False)
    u = np.clip((t - trans_start) / max(0.5, trans_dur), 0.0, 1.0)
    u_smooth = u * u * (3.0 - 2.0 * u)
    rain = ambient_soft_rain(dur)
    morning = ambient_morning_city(dur)
    # Subtle distant morning bird chirps entering gently after u > 0.4
    birds = np.zeros(n, dtype=np.float64)
    for bt in np.arange(trans_start + trans_dur * 0.45, max(trans_start + trans_dur * 0.5, dur - 1.2), 2.1):
        i0 = int(bt * sr)
        clen = int(0.14 * sr)
        if i0 + clen < n:
            tc = np.linspace(0, 0.14, clen, endpoint=False)
            f = 2200.0 + 750.0 * np.sin(np.pi * tc / 0.14)
            birds[i0:i0 + clen] += np.sin(2 * np.pi * np.cumsum(f) / sr) * np.sin(np.pi * tc / 0.14) * 0.018
    return rain * (1.0 - u_smooth) + (morning + birds) * u_smooth


# --- v7.0 READING-SPEED GUARD & MUSICAL TRANSITION SWELL ---

def min_read_duration(text, sec_per_word=0.30, pad=0.50):
    """Guarantee comfortable mobile reading duration for international audiences."""
    words = len(text.split())
    return max(1.45, words * sec_per_word + pad)


def musical_swell_riser(dur=1.25, base_freq=261.63, sr=48000):
    """Smooth reverse-piano / harmonic swell bridge 1-2 beats before a mood/chord shift."""
    t = np.linspace(0, dur, int(sr * dur), endpoint=False)
    u = t / max(1e-4, dur)
    env = (u ** 2.4) * np.clip((dur - t) / 0.06, 0.0, 1.0)
    sig = (np.sin(2 * np.pi * base_freq * t) * 0.45
           + np.sin(2 * np.pi * base_freq * 1.25 * t) * 0.30
           + np.sin(2 * np.pi * base_freq * 1.50 * t) * 0.25)
    return sig * env * 0.22


# --- v8.0 LIBROSA REAL AUDIO-DRIVEN ENERGY & ONSET SYNC ---

def extract_audio_energy_curve(wav_path, fps=60):
    """
    v8.0 Audio-Reactive Curve (powered by librosa with clean NumPy RMS fallback):
    Returns dict {'rms': np.ndarray [0..1], 'onset': np.ndarray [0..1], 'beat_times': list[float]}
    aligned frame-by-frame at `fps` so visual glow/light pulses lock directly to real rendered WAV transients!
    """
    import wave
    try:
        import librosa
        y, sr = librosa.load(wav_path, sr=None, mono=True)
        hop = max(1, int(round(sr / float(fps))))
        rms = librosa.feature.rms(y=y, frame_length=hop * 2, hop_length=hop)[0]
        onset = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
        _, beat_frames = librosa.beat.beat_track(y=y, sr=sr, hop_length=hop)
        beat_times = librosa.frames_to_time(beat_frames, sr=sr, hop_length=hop).tolist()
        rms = rms / max(1e-6, float(np.percentile(rms, 98)))
        onset = onset / max(1e-6, float(np.percentile(onset, 98)))
        return {
            "rms": np.clip(rms, 0.0, 1.0).astype(np.float32),
            "onset": np.clip(onset, 0.0, 1.0).astype(np.float32),
            "beat_times": [round(float(bt), 3) for bt in beat_times],
        }
    except Exception:
        with wave.open(wav_path, "rb") as wf:
            sr = wf.getframerate()
            n_ch = wf.getnchannels()
            raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
            if n_ch > 1:
                raw = raw.reshape(-1, n_ch).mean(axis=1)
        hop = max(1, int(round(sr / float(fps))))
        n_f = max(1, len(raw) // hop)
        rms = np.array([math.sqrt(float(np.mean(raw[i * hop:(i + 1) * hop] ** 2))) for i in range(n_f)], dtype=np.float32)
        rms = np.clip(rms / max(1e-6, float(np.percentile(rms, 98))), 0.0, 1.0)
        onset = np.clip(np.maximum(0.0, np.diff(rms, prepend=rms[0])) * 4.0, 0.0, 1.0)
        return {"rms": rms, "onset": onset, "beat_times": []}


# --- v9.0 PROCEDURAL ROOM REVERB, CAFE ROOM TONE & FOLEY SFX ---

def apply_room_reverb(sig, room="cafe", wet=0.16, sr=48000):
    """
    Lightweight procedural early-reflection + decaying room reverb via scipy.signal.fftconvolve.
    Places dry dialogue blips & Foley naturally inside the scene space ('cafe', 'room', 'station').
    """
    from scipy.signal import fftconvolve
    if wet <= 0.005:
        return sig
    dur_ir = 0.28 if room == "room" else (0.42 if room == "cafe" else 0.75)
    decay = 16.0 if room == "room" else (10.5 if room == "cafe" else 5.5)
    n_ir = int(sr * dur_ir)
    t_ir = np.linspace(0, dur_ir, n_ir, endpoint=False)
    rng = np.random.default_rng(9091 if room == "cafe" else 9092)
    ir = rng.standard_normal(n_ir) * np.exp(-t_ir * decay) * 0.14
    # Crisp early reflections
    for d_ms, g in [(11, 0.45), (23, 0.30), (37, 0.20), (54, 0.12)]:
        idx = int(sr * d_ms / 1000.0)
        if idx < n_ir:
            ir[idx] += g
    ir = _lowpass(ir, 3800 if room == "cafe" else 4800)
    ir /= max(1e-6, np.sqrt(np.sum(ir ** 2)))
    if sig.ndim == 2:
        out = np.zeros_like(sig)
        for ch in range(sig.shape[1]):
            conv = fftconvolve(sig[:, ch], ir, mode="full")[: len(sig)]
            out[:, ch] = sig[:, ch] * (1.0 - wet) + conv * wet
        return out
    conv = fftconvolve(sig, ir, mode="full")[: len(sig)]
    return sig * (1.0 - wet) + conv * wet


def ambient_cafe_room(dur, seed=901, sr=48000):
    """
    v10.1 Clean Hiss-Free Café Room Tone:
    ZERO rain-like broadband noise or static! Ultra-subtle warm low-end room air (-46 dB)
    + occasional delicate distant porcelain cup clinks only.
    """
    n = int(sr * dur)
    rng = np.random.default_rng(seed)
    base = _lowpass(rng.standard_normal(n), 240.0) * 0.0045
    for ct in np.arange(2.2, max(2.4, dur - 1.8), 6.4):
        i0 = int(ct * sr)
        clen = int(0.14 * sr)
        if i0 + clen < n:
            tc = np.linspace(0, 0.14, clen, endpoint=False)
            clink = (np.sin(2 * np.pi * 2850 * tc) * 0.6 + np.sin(2 * np.pi * 4320 * tc) * 0.4) * np.exp(-tc * 38.0) * 0.011
            base[i0:i0 + clen] += clink
    return base


def apply_breath_dip(buf, t_start, t_end, dip_db=-10.0, fade_s=0.18, sr=48000):
    """
    v10.1 Smooth Cinematic Breath Dip (REPLACES hard 0.0 dead-silence audio cuts!):
    Gently dips music by `dip_db` with smooth cosine ramps (`fade_s`) so transitions breathe
    naturally with ZERO abrupt audio cutout or digital silence glitch!
    """
    n = len(buf)
    dip_lin = 10.0 ** (dip_db / 20.0)
    gain = np.ones(n, dtype=np.float64)
    i0, i1 = max(0, int(t_start * sr)), min(n, int(t_end * sr))
    f_n = max(1, int(fade_s * sr))
    if i1 > i0:
        gain[i0:i1] = dip_lin
        a0 = max(0, i0 - f_n)
        if i0 > a0:
            u = np.linspace(0.0, 1.0, i0 - a0)
            gain[a0:i0] = 1.0 - (1.0 - dip_lin) * (0.5 - 0.5 * np.cos(np.pi * u))
        r1 = min(n, i1 + f_n)
        if r1 > i1:
            u = np.linspace(0.0, 1.0, r1 - i1)
            gain[i1:r1] = dip_lin + (1.0 - dip_lin) * (0.5 - 0.5 * np.cos(np.pi * u))
    out = buf.copy()
    if out.ndim == 2:
        out[:, 0] *= gain
        out[:, 1] *= gain
    else:
        out *= gain
    return out


def paper_rustle_sfx(dur=0.22, sr=48000):
    """Crisp soft paper rustle Foley when holding up or lowering an offer letter/note."""
    t = np.linspace(0, dur, int(sr * dur), endpoint=False)
    rng = np.random.default_rng(9101)
    env = np.sin(np.pi * t / dur) ** 1.2 * (0.6 + 0.4 * np.sin(2 * np.pi * 16.0 * t))
    return _bandpass(rng.standard_normal(len(t)), 1600, 5800) * env * 0.14


def cup_clink_sfx(dur=0.18, sr=48000):
    """Subtle ceramic mug tap on wooden table."""
    t = np.linspace(0, dur, int(sr * dur), endpoint=False)
    return (np.sin(2 * np.pi * 2640 * t) * 0.55 + np.sin(2 * np.pi * 3980 * t) * 0.35 + np.sin(2 * np.pi * 620 * t) * 0.25) * np.exp(-t * 28.0) * 0.16


def phone_chime_sfx(dur=0.16, sr=48000):
    """Soft muted smartphone notification ping."""
    t = np.linspace(0, dur, int(sr * dur), endpoint=False)
    return (np.sin(2 * np.pi * 1318.5 * t) * np.exp(-t * 24.0) + np.sin(2 * np.pi * 1760.0 * t) * np.exp(-np.maximum(0.0, t - 0.04) * 26.0) * (t >= 0.04)) * 0.15


# --- v10.0 VOWEL-MATCHED MOUTH STATE, LOW-PASS FILTER SWEEP & DYNAMIC STEREO PAN ---

def get_mouth_state(schedule, speaker, panel, t):
    """Returns (mouth_open [0..1], vowel_idx [0..4]) synced 1-to-1 with spoken formant vowel!"""
    for item in schedule.values():
        if item["speaker"] != speaker:
            continue
        if item["panel"] != "both" and item["panel"] != panel:
            continue
        if item["start"] - 0.02 <= t <= item["end"] + 0.02:
            for p in item["pulses"]:
                if p["t"] <= t <= p["t"] + p["dur"]:
                    u = (t - p["t"]) / max(1e-4, p["dur"])
                    return float(math.sin(math.pi * u)), int(p.get("vowel", 0))
            return 0.06, 0
    return 0.0, 0


def pan_from_x(char_x, W=720.0, max_pan=0.45):
    """Dynamic stereo panning following a character's horizontal screen position."""
    u = (float(char_x) / max(1.0, float(W))) * 2.0 - 1.0
    return max(-max_pan, min(max_pan, u * max_pan))


def apply_lowpass_sweep(buf, t_start, t_end, min_cut=520.0, sr=48000):
    """
    v10.0 Cinematic Muffled Low-Pass Filter Sweep before a climax/time-jump:
    Smoothly crossfades music into a warm muffled low-pass filter and back out!
    """
    i0, i1 = max(0, int(t_start * sr)), min(len(buf), int(t_end * sr))
    if i1 <= i0 + 64:
        return buf
    out = buf.copy()
    seg = buf[i0:i1]
    u = np.linspace(0.0, 1.0, len(seg))
    wet = np.sin(np.pi * u) ** 1.4
    if seg.ndim == 2:
        for ch in range(seg.shape[1]):
            muf = _lowpass(seg[:, ch], min_cut)
            out[i0:i1, ch] = seg[:, ch] * (1.0 - wet) + muf * wet
    else:
        muf = _lowpass(seg, min_cut)
        out[i0:i1] = seg * (1.0 - wet) + muf * wet
    return out


# =============================================================================
# v14.33 CONVERSATIONAL EMOTIONAL PROSODY ENGINE (v9.4 STRICT-VS-CALM DNA!)
# - Preserves the exact warm, cozy v9.4 formant speech cadence (zero laser bends!)
# - Crisp non-overlapping syllables (dur <= step * 0.90), softer function words
# - Narrow natural human f0 inflection (+/- 6..9%) with subtle mood nuance
# - 1-to-1 word-synced timestamps + frame-accurate lip-sync envelopes
# =============================================================================
EMOTION_PROSODY = {
    "angry":    {"f0_mult": 1.06, "step": 0.094, "dur_ratio": 0.84, "word_gap": 0.028, "gain": 1.06, "slope": -0.04, "arc": 0.04, "hi_boost": 1.05},
    "tense":    {"f0_mult": 1.03, "step": 0.098, "dur_ratio": 0.82, "word_gap": 0.030, "gain": 0.96, "slope":  0.02, "arc": 0.03, "hi_boost": 1.04},
    "sad":      {"f0_mult": 0.94, "step": 0.114, "dur_ratio": 0.88, "word_gap": 0.042, "gain": 0.86, "slope": -0.07, "arc": 0.02, "hi_boost": 1.02},
    "calm":     {"f0_mult": 0.98, "step": 0.108, "dur_ratio": 0.86, "word_gap": 0.036, "gain": 0.90, "slope": -0.03, "arc": 0.03, "hi_boost": 1.03},
    "happy":    {"f0_mult": 1.05, "step": 0.096, "dur_ratio": 0.84, "word_gap": 0.030, "gain": 0.96, "slope":  0.03, "arc": 0.05, "hi_boost": 1.05},
    "question": {"f0_mult": 1.01, "step": 0.102, "dur_ratio": 0.84, "word_gap": 0.032, "gain": 0.94, "slope":  0.05, "arc": 0.03, "hi_boost": 1.04},
    "neutral":  {"f0_mult": 1.00, "step": 0.104, "dur_ratio": 0.84, "word_gap": 0.032, "gain": 0.92, "slope": -0.02, "arc": 0.03, "hi_boost": 1.04},
}


def synth_emotional_line(
    text: str,
    speaker: str = "hero",
    mood: str = "neutral",
    base_f0: float = 175.0,
    t0: float = 0.0,
    highlight_words: list = None,
    sr: int = 44100,
    seed: int = 42,
    formant_shift: float | None = None,
    breathiness: float = 0.035,
):
    """
    v14.33 Conversational Formant Speech (Strict-Parents-vs-Calm-Parents v9.4 DNA):
    Warm, cozy, natural talking with crisp non-overlapping syllables, gentle human
    pitch inflection (fractional bend strictly in -0.07..+0.08), softer function words,
    natural punctuation pauses, and exact word-indexed lip-sync events.
    Returns (mono_audio: np.ndarray, lipsync_events: list[dict], actual_end_t: float).
    """
    is_q = text.strip().endswith("?")
    is_exc = "!" in text
    is_ellip = "..." in text
    eff_mood = "question" if (is_q and mood in ("neutral", "calm", "tense")) else mood
    prof = EMOTION_PROSODY.get(eff_mood, EMOTION_PROSODY["neutral"])
    hi_set = {w.lower().strip(".,!?…") for w in (highlight_words or [])}
    words = text.split()
    rng = np.random.default_rng(abs(int(seed) + zlib.crc32(str(text).encode("utf-8"))) % (2**31))

    # Plan every syllable with exact word index for 1-to-1 bubble word-pop sync
    plan = []
    cur = 0.0
    for w_i, w in enumerate(words):
        clean_low = "".join(ch for ch in w if ch.isalpha()).lower()
        clean_alnum = "".join(ch for ch in w if ch.isalpha() or ch.isdigit())
        is_hi = w.lower().strip(".,!?…") in hi_set
        is_func = (clean_low in _FUNC_WORDS) and (not is_hi) and (not w.isupper())
        n_s = max(1, min(3, (len(clean_alnum) + 2) // 3))
        w_step = prof["step"] * (0.85 if is_func else (1.06 if (is_hi or is_ellip) else 1.0))
        w_emph = 1.10 if (is_hi or (w.isupper() and len(clean_low) >= 2)) else (0.76 if is_func else 1.0)

        for s_i in range(n_s):
            dur_s = w_step * (0.90 if s_i == n_s - 1 else 0.78)
            v_idx = int((ord(clean_low[0]) + s_i + int(rng.integers(0, 3))) % 5) if clean_low else ((w_i + s_i) % 5)
            plan.append((cur, dur_s, v_idx, is_hi, w_emph, w_i, w, s_i))
            cur += w_step

        if "..." in w or "…" in w:
            cur += 0.16
        elif any(p in w for p in (".", "!", "?")):
            cur += 0.11
        elif "," in w:
            cur += 0.085
        else:
            cur += prof["word_gap"]

    total_dur = max(0.35, cur + 0.18)
    buf = np.zeros(int(round(total_dur * sr)), dtype=np.float64)
    events = []
    n_tot = max(1, len(plan) - 1)

    for idx, (rel_t, dur_s, v_idx, is_hi, w_emph, w_i, w_txt, s_i) in enumerate(plan):
        u = idx / n_tot
        # v9.4-DNA narrow human conversational pitch drift (+/- 6..9% around f0)
        if is_q and u > 0.70:
            p_mul = 1.01 + 0.08 * ((u - 0.70) / 0.30)
            bend = 0.075
        elif (is_ellip or eff_mood == "sad") and u > 0.62:
            p_mul = 0.99 - 0.07 * ((u - 0.62) / 0.38)
            bend = -0.065
        elif is_exc or eff_mood == "angry":
            p_mul = 1.01 + 0.05 * math.sin(u * math.pi) + (0.03 if is_hi else 0.0)
            bend = 0.035 if s_i == 0 else -0.015
        else:
            p_mul = 0.98 + prof["arc"] * math.sin(u * math.pi) + prof["slope"] * (u - 0.5)
            bend = -0.035 if u > 0.84 else (0.025 if is_hi else 0.01)

        if is_hi:
            p_mul *= prof["hi_boost"]
        pitch = base_f0 * prof["f0_mult"] * p_mul * float(rng.uniform(0.975, 1.025))
        g = prof["gain"] * w_emph * (0.86 if (is_ellip and u > 0.65) else 1.0)

        blip = synth_syllable_blip(
            speaker, eff_mood, pitch, dur=dur_s, gain=g, bend=bend,
            vowel_idx=v_idx, formant_shift=formant_shift, breathiness=breathiness,
        )
        if SR != sr:
            n_out = max(1, int(round(len(blip) * sr / SR)))
            blip = np.interp(np.linspace(0, len(blip) - 1, n_out), np.arange(len(blip)), blip)
        p0 = int(round(rel_t * sr))
        p1 = min(len(buf), p0 + len(blip))
        if p0 >= 0 and p1 > p0:
            buf[p0:p1] += blip[: p1 - p0]
        events.append({
            "speaker": speaker,
            "word_idx": w_i,
            "word": w_txt,
            "t0": round(t0 + rel_t, 4),
            "t1": round(t0 + rel_t + dur_s, 4),
            "vowel": v_idx,
        })

    actual_end_t = round(t0 + (plan[-1][0] + plan[-1][1] if plan else 0.3), 4)
    return buf, events, actual_end_t


def build_synced_dialogue_track(
    dialogue_spec: list[dict],
    total_dur: float,
    sr: int = 44100,
    fps: int = 60,
    voice_gain: float = 0.78,
    room_reverb: str | None = "room",
    reverb_wet: float = 0.12,
):
    """
    v14.33 Single Source of Truth for Voice Audio + Lip-Sync + 1-to-1 Word-Pop Bubble Timing!
    Guarantees ZERO drift between spoken syllables, mouth animation, and text reveal.

    Each item in `dialogue_spec`:
      {"t0": float, "sp": str, "text": str, "mood": str, "hl": list[str],
       "base_f0": float (opt), "timbre": str (opt), "pan": float (opt),
       "max_end": float (opt, hard cap before a scene cut)}
    Returns dict:
      {
        "mix_L": np.ndarray, "mix_R": np.ndarray,
        "envelopes": {speaker: np.ndarray(total_frames)},
        "vowels": {speaker: np.ndarray(total_frames, int32)},
        "lines": list[dict] (with exact speech_end, bubble_end, word_starts),
        "speech_windows": list[(t0, speech_end)],
      }
    """
    n_tot = int(round(total_dur * sr))
    n_frames = int(round(total_dur * fps))
    mix_L = np.zeros(n_tot, dtype=np.float64)
    mix_R = np.zeros(n_tot, dtype=np.float64)
    envelopes = {}
    vowels = {}
    synced_lines = []
    speech_windows = []

    for idx, ln in enumerate(dialogue_spec):
        t0 = float(ln["t0"])
        sp = str(ln["sp"])
        text = str(ln["text"]).strip()
        mood = str(ln.get("mood", "neutral"))
        hl = ln.get("hl", [])
        timbre_key = ln.get("timbre")
        timbre = VOICE_TIMBRES.get(timbre_key, {}) if timbre_key else {}
        base_f0 = float(ln.get("base_f0", timbre.get("f0", 195.0)))
        f_shift = ln.get("formant_shift", timbre.get("formant_shift", None))
        breathiness = float(ln.get("breathiness", 0.038))
        pan = max(-0.45, min(0.45, float(ln.get("pan", 0.0))))

        sig, events, speech_end = synth_emotional_line(
            text, speaker=sp, mood=mood, base_f0=base_f0, t0=t0,
            highlight_words=hl, sr=sr, seed=101 + idx * 37,
            formant_shift=f_shift, breathiness=breathiness,
        )
        # Soft room placement so voices sit inside the world naturally (like v9.4)
        if room_reverb and reverb_wet > 0.0:
            sig = apply_room_reverb(sig, room=room_reverb, wet=reverb_wet, sr=sr)

        # Gentle human breath onset right before speech (does NOT shift t0!)
        breath = synth_natural_breath_onset(0.065, sr=sr, amp=0.018)
        b0 = max(0, int(round((t0 - 0.065) * sr)))
        b1 = min(n_tot, b0 + len(breath))
        gL = math.cos((pan + 1.0) * math.pi * 0.25)
        gR = math.sin((pan + 1.0) * math.pi * 0.25)
        if b1 > b0:
            mix_L[b0:b1] += breath[: b1 - b0] * voice_gain * gL
            mix_R[b0:b1] += breath[: b1 - b0] * voice_gain * gR

        i0 = max(0, int(round(t0 * sr)))
        i1 = min(n_tot, i0 + len(sig))
        if i1 > i0:
            seg = sig[: i1 - i0] * voice_gain
            mix_L[i0:i1] += seg * gL
            mix_R[i0:i1] += seg * gR

        # Exact frame-accurate lip-sync envelope directly from spoken syllable events!
        if sp not in envelopes:
            envelopes[sp] = np.zeros(n_frames, dtype=np.float32)
            vowels[sp] = np.zeros(n_frames, dtype=np.int32)
        for ev in events:
            f0_i = max(0, int(math.floor(ev["t0"] * fps)))
            f1_i = min(n_frames, int(math.ceil(ev["t1"] * fps)) + 1)
            dur_ev = max(1e-4, ev["t1"] - ev["t0"])
            for fi in range(f0_i, f1_i):
                ft = fi / float(fps)
                if ev["t0"] <= ft <= ev["t1"]:
                    u = (ft - ev["t0"]) / dur_ev
                    val = float(math.sin(math.pi * u))
                    if val > envelopes[sp][fi]:
                        envelopes[sp][fi] = val
                        vowels[sp][fi] = int(ev["vowel"])

        # Exact per-word start timestamps for 1-to-1 bubble word reveal
        words = text.split()
        word_starts = []
        for wi in range(len(words)):
            w_evs = [e["t0"] for e in events if e["word_idx"] == wi]
            word_starts.append(w_evs[0] if w_evs else round(t0 + wi * 0.22, 4))

        # Comfortable mobile reading hold after speech finishes, clamped before next line
        read_end = max(speech_end + 0.55, t0 + min_read_duration(text, sec_per_word=0.26, pad=0.45))
        if idx + 1 < len(dialogue_spec):
            read_end = min(read_end, float(dialogue_spec[idx + 1]["t0"]) - 0.14)
        if "max_end" in ln and ln["max_end"] is not None:
            read_end = min(read_end, float(ln["max_end"]))
        read_end = max(speech_end + 0.15, read_end)

        speech_windows.append((t0, speech_end))
        item = dict(ln)
        item.update({
            "t0": round(t0, 4),
            "speech_end": round(speech_end, 4),
            "t1": round(read_end, 4),
            "word_starts": word_starts,
            "n_words": len(words),
            "events": events,
        })
        synced_lines.append(item)

    return {
        "mix_L": mix_L,
        "mix_R": mix_R,
        "envelopes": envelopes,
        "vowels": vowels,
        "lines": synced_lines,
        "speech_windows": speech_windows,
    }


def get_synced_word_reveal(line_meta: dict, t: float) -> float:
    """
    Returns exact reveal_prog [0.0..1.0] for draw_wordpop_bubble so every single word
    pops onto screen at the exact millisecond the character begins speaking that word!
    """
    ws = line_meta.get("word_starts")
    if not ws:
        t0, t1 = float(line_meta.get("t0", 0.0)), float(line_meta.get("speech_end", line_meta.get("t1", 1.0)))
        return max(0.0, min(1.0, (t - t0) / max(0.15, t1 - t0)))
    n = len(ws)
    shown = 0
    for wt in ws:
        if t >= wt - 0.03:  # 30ms visual anticipation feels snappy & locked to audio!
            shown += 1
    shown = max(1, shown)
    return min(1.0, shown / float(n))


def get_synced_word_reveal_smooth(line_meta: dict, t: float, ramp_s: float = 0.18) -> float:
    """Continuous twin of get_synced_word_reveal: each word ramps in over `ramp_s` from its onset.
    Use only for layout animation (bubble growth); word visibility must keep using the stepped version."""
    ws = line_meta.get("word_starts")
    if not ws:
        return get_synced_word_reveal(line_meta, t)
    n = len(ws)
    acc = sum(max(0.0, min(1.0, (t - (wt - 0.03)) / max(1e-3, ramp_s))) for wt in ws)
    return min(1.0, max(1.0, acc) / float(n))

MUSIC_CHORD_MOODS = {
    "warm_cafe":     [174.61, 220.00, 261.63, 329.63],
    "tense_pulse":   [146.83, 174.61, 220.00, 277.18],
    "calm_breathe":  [174.61, 261.63, 329.63, 392.00],
    "golden_uplift": [130.81, 196.00, 246.94, 293.66, 329.63],
    "midnight_lofi": [146.83, 220.00, 261.63, 329.63],
}


def synth_emotional_music_bed(segments: list[tuple[float, float, str]], total_dur: float, sr: int = 44100) -> np.ndarray:
    """
    One-line emotionally shifting stereo-ready musical bed with zero dead-air dropoffs.
    segments: [(t0, t1, mood_name), ...] where mood_name in MUSIC_CHORD_MOODS.
    """
    n_tot = int(round(total_dur * sr))
    bed = np.zeros(n_tot, dtype=np.float64)
    for t0, t1, mood in segments:
        freqs = MUSIC_CHORD_MOODS.get(mood, MUSIC_CHORD_MOODS["warm_cafe"])
        i0 = max(0, int(t0 * sr))
        i1 = min(n_tot, int(t1 * sr))
        n = i1 - i0
        if n <= 0:
            continue
        tt = np.arange(n) / sr
        sig = np.zeros(n, dtype=np.float64)
        for k, f in enumerate(freqs):
            sig += np.sin(2.0 * np.pi * f * tt + k * 0.6) * (0.68 / len(freqs))
            sig += np.sin(2.0 * np.pi * (f * 2.001) * tt + k * 1.1) * (0.18 / len(freqs))
        env = np.ones(n, dtype=np.float64)
        na = min(n // 3, int(0.65 * sr))
        nr = min(n // 3, int(0.85 * sr))
        if na > 0:
            env[:na] = np.linspace(0.0, 1.0, na) ** 1.3
        if nr > 0:
            env[-nr:] *= np.linspace(1.0, 0.0, nr) ** 1.3
        bed[i0:i1] += sig * env * 0.20
    return bed


def normalize_broadcast_lufs(in_wav: str, out_wav: str, target_lufs: float = -14.0, sr: int = 44100):
    """Normalizes any WAV cleanly to broadcast -14.0 LUFS / -1.0 dBTP via FFmpeg loudnorm."""
    import subprocess
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", in_wav, "-af", f"loudnorm=I={target_lufs:.1f}:TP=-1.2:LRA=11.0:linear=false",
        "-ar", str(sr), out_wav,
    ], check=True)
    return out_wav


# =============================================================================
# v14.12 REUSABLE PROCEDURAL FOLEY SFX LIBRARY (7 CORE SHORT-FILM SOUNDS!)
# =============================================================================

def sfx_folder_slide_tap(sr: int = 44100, amp: float = 0.45) -> np.ndarray:
    n = int(0.32 * sr); t = np.arange(n) / sr; rng = np.random.RandomState(31)
    from scipy.signal import filtfilt
    b, a = butter(2, [600.0 / (sr * 0.5), 3200.0 / (sr * 0.5)], btype="band")
    slide = filtfilt(b, a, rng.randn(n)) * np.exp(-t * 14.0) * 0.55
    tt = np.maximum(0.0, t - 0.14)
    tap = np.sin(2 * np.pi * (160 * np.exp(-tt * 28) + 65) * tt) * np.exp(-tt * 26.0) * (t >= 0.14) * 0.85
    return (slide + tap) * amp


def sfx_breath_inhale_exhale(dur_s: float = 2.4, sr: int = 44100, amp: float = 0.34) -> np.ndarray:
    n = int(dur_s * sr); t = np.arange(n) / sr; rng = np.random.RandomState(55)
    from scipy.signal import filtfilt
    b, a = butter(2, [260.0 / (sr * 0.5), 1450.0 / (sr * 0.5)], btype="band")
    air = filtfilt(b, a, rng.randn(n))
    return air * (np.exp(-((t - dur_s * 0.24) / (dur_s * 0.14)) ** 2) * 0.78 + np.exp(-((t - dur_s * 0.68) / (dur_s * 0.18)) ** 2)) * amp


def sfx_rewind_tape(dur_s: float = 0.95, sr: int = 44100, amp: float = 0.42) -> np.ndarray:
    n = int(dur_s * sr); t = np.arange(n) / sr; u = t / dur_s; rng = np.random.RandomState(23)
    from scipy.signal import filtfilt
    f = 240.0 + 1150.0 * (u ** 1.8) + 95.0 * np.sin(2 * np.pi * 18.0 * t)
    whir = np.sin(2 * np.pi * np.cumsum(f) / sr) * (np.sin(np.pi * u) ** 1.3) * 0.42
    b, a = butter(2, [500.0 / (sr * 0.5), 2900.0 / (sr * 0.5)], btype="band")
    air = filtfilt(b, a, rng.randn(n)) * (np.sin(np.pi * u) ** 1.4) * 0.75
    return (whir + air) * amp


def sfx_heartbeat_double(sr: int = 44100, amp: float = 0.45) -> np.ndarray:
    n = int(0.32 * sr); t = np.arange(n) / sr
    th1 = np.sin(2 * np.pi * (74 * np.exp(-t * 16) + 38) * t) * np.exp(-t * 18.0)
    t2 = np.maximum(0.0, t - 0.14)
    th2 = np.sin(2 * np.pi * (62 * np.exp(-t2 * 18) + 34) * t2) * np.exp(-t2 * 22.0) * (t >= 0.14)
    return (th1 + 0.72 * th2) * amp


def sfx_footstep_walk_track(dur_s: float, step_interval_s: float = 0.56, sr: int = 44100, amp: float = 0.28) -> np.ndarray:
    n_tot = int(dur_s * sr); out = np.zeros(n_tot, dtype=np.float64)
    from scipy.signal import filtfilt
    b, a = butter(2, 1200.0 / (sr * 0.5), btype="low")
    ft, idx = 0.15, 0
    while ft < dur_s - 0.15:
        nf = int(0.11 * sr); tf = np.arange(nf) / sr; rng = np.random.RandomState(100 + idx)
        step = (np.sin(2 * np.pi * (95 * np.exp(-tf * 32) + 48) * tf) * np.exp(-tf * 34.0)
                + filtfilt(b, a, rng.randn(nf) * np.exp(-tf * 48.0) * 0.30)) * amp
        i0 = int(ft * sr); i1 = min(n_tot, i0 + nf)
        out[i0:i1] += step[: i1 - i0]
        ft += step_interval_s; idx += 1
    return out


def sfx_phone_vibrate_ping(sr: int = 44100, amp: float = 0.30) -> np.ndarray:
    n = int(0.45 * sr); t = np.arange(n) / sr
    buzz = np.sin(2 * np.pi * 155.0 * t) * np.exp(-t * 9.0) * 0.40
    ping = (np.sin(2 * np.pi * 1046.5 * t) * np.exp(-t * 8.0) + 0.45 * np.sin(2 * np.pi * 1567.98 * t) * np.exp(-t * 11.0)) * 0.75
    return (buzz + ping) * amp


def sfx_ui_pop_chime(freq: float = 659.25, sr: int = 44100, amp: float = 0.24) -> np.ndarray:
    n = int(0.9 * sr); t = np.arange(n) / sr
    return (np.sin(2 * np.pi * freq * t) * np.exp(-t * 4.5) + 0.40 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t * 8.0)) * amp


# =============================================================================
# v14.16 20 REAL-LIFE SPATIAL WORLD AMBIENCES + CUSTOM COMPOSER + STEREO PAN
# =============================================================================
AMBIENCE_PROFILES = {
    "rainy_cafe":          {"bp": (350, 2600), "amp": 0.042, "hum_hz": 0.0,  "swell_hz": 0.0},
    "city_street":         {"bp": (140, 1200), "amp": 0.045, "hum_hz": 72.0, "swell_hz": 0.08},
    "quiet_room":          {"bp": (180,  750), "amp": 0.018, "hum_hz": 55.0, "swell_hz": 0.0},
    "evening_park":        {"bp": (420, 3200), "amp": 0.032, "hum_hz": 0.0,  "swell_hz": 0.12},
    "midnight_laundromat": {"bp": (120,  900), "amp": 0.038, "hum_hz": 60.0, "swell_hz": 0.25},
    "sunrise_rooftop":     {"bp": (300, 2200), "amp": 0.028, "hum_hz": 0.0,  "swell_hz": 0.14},
    "train_cabin":         {"bp": (100,  820), "amp": 0.046, "hum_hz": 52.0, "swell_hz": 0.35},
    "library_hush":        {"bp": (220,  900), "amp": 0.016, "hum_hz": 0.0,  "swell_hz": 0.0},
    "ocean_breeze":        {"bp": (180, 1800), "amp": 0.040, "hum_hz": 0.0,  "swell_hz": 0.16},
    "autumn_wind":         {"bp": (260, 2400), "amp": 0.034, "hum_hz": 0.0,  "swell_hz": 0.18},
    "bustling_office":     {"bp": (280, 2100), "amp": 0.030, "hum_hz": 60.0, "swell_hz": 0.0},
    "morning_kitchen":     {"bp": (320, 2800), "amp": 0.026, "hum_hz": 58.0, "swell_hz": 0.0},
    "subway_platform":     {"bp": (95,   950), "amp": 0.044, "hum_hz": 50.0, "swell_hz": 0.22},
    "summer_cicadas":      {"bp": (2400, 5200),"amp": 0.024, "hum_hz": 0.0,  "swell_hz": 0.40},
    "thunderstorm_indoor": {"bp": (85,  1600), "amp": 0.048, "hum_hz": 44.0, "swell_hz": 0.10},
    "gym_hum":             {"bp": (110, 1100), "amp": 0.032, "hum_hz": 64.0, "swell_hz": 0.0},
    "hospital_corridor":   {"bp": (200, 1400), "amp": 0.020, "hum_hz": 60.0, "swell_hz": 0.0},
    "airport_terminal":    {"bp": (160, 1700), "amp": 0.036, "hum_hz": 56.0, "swell_hz": 0.06},
    "fireplace_cabin":     {"bp": (240, 2900), "amp": 0.032, "hum_hz": 0.0,  "swell_hz": 0.28},
    "night_market":        {"bp": (260, 2500), "amp": 0.040, "hum_hz": 68.0, "swell_hz": 0.11},
}


def synth_custom_ambience(bp_lo: float, bp_hi: float, dur_s: float, amp: float = 0.032,
                          hum_hz: float = 0.0, swell_hz: float = 0.0, sr: int = 44100, seed: int = 17) -> np.ndarray:
    """Infinite custom ambience synthesizer — craft any real-life room tone or outdoor environment."""
    from scipy.signal import filtfilt
    n = int(round(dur_s * sr)); rng = np.random.RandomState(seed)
    b, a = butter(2, [max(25.0, bp_lo) / (sr * 0.5), min(sr * 0.45, bp_hi) / (sr * 0.5)], btype="band")
    sig = filtfilt(b, a, rng.randn(n)) * amp
    t = np.arange(n) / sr
    if swell_hz > 0:
        sig *= (0.65 + 0.35 * np.sin(2.0 * np.pi * swell_hz * t))
    if hum_hz > 0:
        sig += np.sin(2.0 * np.pi * hum_hz * t) * (amp * 0.32)
    nf = min(n // 4, int(0.6 * sr))
    if nf > 0:
        sig[:nf] *= np.linspace(0.0, 1.0, nf)
        sig[-nf:] *= np.linspace(1.0, 0.0, nf)
    return sig


def synth_world_ambience(kind: str, dur_s: float, sr: int = 44100, seed: int = 17) -> np.ndarray:
    """Synthesizes continuous zero-dropout ambient soundscape from 20 real-life world profiles."""
    prof = AMBIENCE_PROFILES.get(kind, AMBIENCE_PROFILES["quiet_room"])
    lo, hi = prof["bp"]
    return synth_custom_ambience(lo, hi, dur_s, amp=prof["amp"], hum_hz=prof["hum_hz"],
                                 swell_hz=prof.get("swell_hz", 0.0), sr=sr, seed=seed + zlib.crc32(str(kind).encode("utf-8")) % 500)


def stereo_pan_from_screen_x(screen_x: float, W: int = 720, max_pan: float = 0.45) -> float:
    """Maps a character's screen X coordinate cleanly into stereo pan [-max_pan, +max_pan]."""
    norm = (float(screen_x) / max(1.0, float(W))) * 2.0 - 1.0
    return max(-max_pan, min(max_pan, norm * max_pan))


# =============================================================================
# v14.18 8 DISTINCT CHARACTER VOICE TIMBRES + NATURAL PRE-LINE BREATH SYNTH
# =============================================================================
VOICE_TIMBRES = {
    "warm_male":        {"f0": 132.0, "formant_shift": 0.96, "breathiness": 0.10},
    "bright_female":    {"f0": 218.0, "formant_shift": 1.12, "breathiness": 0.12},
    "deep_mentor":      {"f0": 108.0, "formant_shift": 0.88, "breathiness": 0.08},
    "youthful_spark":   {"f0": 236.0, "formant_shift": 1.16, "breathiness": 0.14},
    "calm_narrator":    {"f0": 152.0, "formant_shift": 1.00, "breathiness": 0.09},
    "elder_gentle":     {"f0": 124.0, "formant_shift": 0.92, "breathiness": 0.16},
    "energetic_friend": {"f0": 188.0, "formant_shift": 1.06, "breathiness": 0.11},
    "soft_whisper":     {"f0": 196.0, "formant_shift": 1.08, "breathiness": 0.28},
}


def synth_natural_breath_onset(dur_s: float = 0.08, sr: int = 44100, amp: float = 0.032) -> np.ndarray:
    """Subtle human inhale onset before emotional speech lines so dialogue flows naturally."""
    from scipy.signal import filtfilt
    n = max(16, int(round(dur_s * sr)))
    rng = np.random.RandomState(42)
    b, a = butter(2, [900 / (sr * 0.5), 3400 / (sr * 0.5)], btype="band")
    sig = filtfilt(b, a, rng.randn(n)) * amp
    env = np.sin(np.linspace(0.0, np.pi, n)) ** 1.4
    return sig * env


# =============================================================================
# v14.19 DYNAMIC AUDIO DUCKING, EMOTIONAL SILENCE DROP & J-CUT/L-CUT BRIDGE
# =============================================================================
def apply_dynamic_ducking_and_silence_drop(music_bed: np.ndarray, speech_windows: list[tuple[float, float]],
                                           silence_drops: list[tuple[float, float]] | None = None,
                                           sr: int = 44100, duck_gain: float = 0.42) -> np.ndarray:
    """Smoothly ducks music under speech (-7.5 dB) and drops to near-silence at emotional pivot moments."""
    n = len(music_bed)
    env = np.ones(n, dtype=np.float64)
    ramp = int(0.18 * sr)
    for t0, t1 in speech_windows:
        i0 = max(0, int(t0 * sr)); i1 = min(n, int(t1 * sr))
        env[i0:i1] = np.minimum(env[i0:i1], duck_gain)
    for t0, t1 in (silence_drops or []):
        i0 = max(0, int(t0 * sr)); i1 = min(n, int(t1 * sr))
        env[i0:i1] = np.minimum(env[i0:i1], 0.06)
    if ramp > 4 and n > ramp * 2:
        kernel = np.ones(ramp, dtype=np.float64) / ramp
        env = np.convolve(env, kernel, mode="same")
    return music_bed * env


def apply_j_cut_bridge(amb_a: np.ndarray, amb_b: np.ndarray, cut_s: float, bridge_s: float = 0.40,
                       sr: int = 44100) -> np.ndarray:
    """Smooth J-Cut / L-Cut ambience bridge where scene B ambience enters bridge_s early before visual cut."""
    n = min(len(amb_a), len(amb_b))
    out = np.zeros(n, dtype=np.float64)
    c = max(0, min(n, int(cut_s * sr)))
    b = max(16, int(bridge_s * sr))
    start = max(0, c - b); end = min(n, c + b // 2)
    out[:start] = amb_a[:start]
    if end > start:
        u = np.linspace(0.0, 1.0, end - start)
        out[start:end] = amb_a[start:end] * np.cos(u * np.pi * 0.5) + amb_b[start:end] * np.sin(u * np.pi * 0.5)
    out[end:] = amb_b[end:n]
    return out


# =============================================================================
# v15.2 REAL NATURAL VOICE (TTS WAV) -> FRAME-ACCURATE LIP-SYNC & WORD-POP ENGINE
# =============================================================================
def build_real_voice_synced_track(
    wav_path: str,
    line_placements: list[dict],
    total_dur: float,
    sr: int = 44100,
    fps: int = 60,
    voice_gain: float = 0.96,
):
    """
    Slices natural spoken dialogue turns from a real TTS WAV file (`text_to_speech:generate_speech`),
    resamples cleanly to `sr`, places each turn at `t0` with stereo pan & anti-click fades,
    and extracts frame-accurate 60fps RMS lip-sync envelopes + energy-aligned word timings!

    Each entry in `line_placements`:
      {"t0": float, "src_t0": float, "src_t1": float, "sp": str, "text": str,
       "mood": str, "hl": list[str], "pan": float (opt), "max_end": float (opt)}
    """
    from scipy.io import wavfile
    from scipy.signal import resample_poly
    import math as _m

    src_sr, raw = wavfile.read(wav_path)
    y = raw.astype(np.float64)
    if y.ndim > 1:
        y = y.mean(axis=1)
    if raw.dtype == np.int16:
        y /= 32768.0
    elif raw.dtype == np.int32:
        y /= 2147483648.0
    if src_sr != sr:
        g = _m.gcd(int(sr), int(src_sr))
        y = resample_poly(y, int(sr) // g, int(src_sr) // g)

    n_tot = int(round(total_dur * sr))
    n_frames = int(round(total_dur * fps))
    mix_L = np.zeros(n_tot, dtype=np.float64)
    mix_R = np.zeros(n_tot, dtype=np.float64)
    envelopes = {}
    vowels = {}
    synced_lines = []
    speech_windows = []

    for idx, ln in enumerate(line_placements):
        t0 = float(ln["t0"])
        s0 = max(0, int(round(float(ln["src_t0"]) * sr)))
        s1 = min(len(y), int(round(float(ln["src_t1"]) * sr)))
        seg = y[s0:s1].copy()
        if len(seg) < 64:
            continue
        # 15ms anti-click fade in/out
        nf = min(len(seg) // 4, int(0.015 * sr))
        if nf > 2:
            seg[:nf] *= np.linspace(0.0, 1.0, nf)
            seg[-nf:] *= np.linspace(1.0, 0.0, nf)
        # Normalize segment gently so both speakers sit evenly in the mix
        rms_s = float(np.sqrt(np.mean(seg ** 2))) + 1e-6
        seg = np.clip(seg * min(1.8, 0.16 / rms_s), -0.92, 0.92) * voice_gain

        sp = str(ln["sp"])
        pan = max(-0.45, min(0.45, float(ln.get("pan", 0.0))))
        gL = math.cos((pan + 1.0) * math.pi * 0.25)
        gR = math.sin((pan + 1.0) * math.pi * 0.25)

        i0 = max(0, int(round(t0 * sr)))
        i1 = min(n_tot, i0 + len(seg))
        if i1 > i0:
            mix_L[i0:i1] += seg[: i1 - i0] * gL
            mix_R[i0:i1] += seg[: i1 - i0] * gR

        dur_s = len(seg) / float(sr)
        speech_end = t0 + dur_s
        if sp not in envelopes:
            envelopes[sp] = np.zeros(n_frames, dtype=np.float32)
            vowels[sp] = np.zeros(n_frames, dtype=np.int32)

        # Frame-accurate RMS lip-sync envelope straight from the real human voice waveform!
        hop = sr / float(fps)
        f_start = max(0, int(math.floor(t0 * fps)))
        f_end = min(n_frames, int(math.ceil(speech_end * fps)))
        prev_v = 0.0
        for fi in range(f_start, f_end):
            rel_i = int(round((fi / float(fps) - t0) * sr))
            w0 = max(0, rel_i - int(hop * 0.6))
            w1 = min(len(seg), rel_i + int(hop * 0.8))
            if w1 > w0:
                r = float(np.sqrt(np.mean(seg[w0:w1] ** 2)))
                # Threshold noise floor & smooth mouth motion
                raw_open = max(0.0, min(1.0, (r - 0.018) * 5.8))
                sm = prev_v * 0.35 + raw_open * 0.65
                prev_v = sm
                envelopes[sp][fi] = max(envelopes[sp][fi], sm)
                vowels[sp][fi] = int((fi // 4 + idx) % 5)

        # Energy-cumulative word reveal timestamps locked to real speech cadence!
        words = str(ln["text"]).strip().split()
        n_w = max(1, len(words))
        # Compute cumulative voice energy across segment so pauses align with punctuation!
        frame_e = np.array([
            float(np.sqrt(np.mean(seg[k:k + int(0.02 * sr)] ** 2)))
            for k in range(0, max(1, len(seg) - int(0.02 * sr)), int(0.02 * sr))
        ], dtype=np.float64)
        frame_e = np.maximum(0.0, frame_e - 0.015)
        cum_e = np.cumsum(frame_e)
        tot_e = float(cum_e[-1]) if len(cum_e) and cum_e[-1] > 1e-6 else 1.0
        # Weight words by character length
        w_lens = np.array([max(2, len(w)) for w in words], dtype=np.float64)
        w_fracs = np.concatenate([[0.0], np.cumsum(w_lens[:-1]) / np.sum(w_lens)])
        word_starts = []
        for wf in w_fracs:
            idx_e = int(np.searchsorted(cum_e, wf * tot_e))
            word_starts.append(round(t0 + idx_e * 0.02, 4))

        read_end = speech_end + 0.50
        if idx + 1 < len(line_placements):
            read_end = min(read_end, float(line_placements[idx + 1]["t0"]) - 0.14)
        if ln.get("max_end") is not None:
            read_end = min(read_end, float(ln["max_end"]))
        read_end = max(speech_end + 0.12, read_end)

        speech_windows.append((t0, speech_end))
        item = dict(ln)
        item.update({
            "t0": round(t0, 4),
            "speech_end": round(speech_end, 4),
            "t1": round(read_end, 4),
            "word_starts": word_starts,
            "n_words": n_w,
        })
        synced_lines.append(item)

    return {
        "mix_L": mix_L,
        "mix_R": mix_R,
        "envelopes": envelopes,
        "vowels": vowels,
        "lines": synced_lines,
        "speech_windows": speech_windows,
    }
