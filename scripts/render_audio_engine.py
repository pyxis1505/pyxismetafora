#!/usr/bin/env python3
# PyxisMetafora v16.7.0
"""
render_audio_engine.py — PyxisMetafora v16.7.0 Unified Plugin Audio Engine (Format A & Format B)
Supports:
  - Cinema felt-piano/Rhodes/strings score via `music_composer.py`
  - Energetic beat-driven `arena_pulse` rock/synth groove for Format A Vertical Competition Arenas
  - Beat-locked procedural foley cues (splash, bubble_pop, beep, zap, plop, ting, gasp, whoosh, chime, crack)
  - 20ms anti-click silent beat before major twists
  - Exact 2-pass EBU R128 (-14.0 LUFS / -1.2 dBTP) normalization
"""
import json
import math
import os
import re
import subprocess
import sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, lfilter

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import music_composer as mc
import musical_lipsync_engine as mle

SR = 44100
BPM = 96.0


def b2s(beat, bpm=BPM):
    return beat * 60.0 / bpm


def snap_to_grid(t_sec, bpm=BPM, subdiv=0.5):
    b = t_sec * bpm / 60.0
    return round(b / subdiv) * subdiv * 60.0 / bpm


def _lp(sig, cutoff, sr=SR):
    b, a = butter(2, min(0.95, cutoff / (sr * 0.5)), btype="low")
    return lfilter(b, a, sig).astype(np.float32)


def _hp(sig, cutoff, sr=SR):
    b, a = butter(2, max(0.002, min(0.95, cutoff / (sr * 0.5))), btype="high")
    return lfilter(b, a, sig).astype(np.float32)


def synth_arena_pulse_groove(dur_sec, bpm=100.0, sr=SR, twist_window=(22.5, 23.0), climax_t=23.0):
    """Energetic, copyright-free 100 BPM driving bass + punchy kick/snare/hi-hat + synth arpeggio groove."""
    N = int(round(dur_sec * sr))
    out = np.zeros(N, dtype=np.float32)
    beat_s = 60.0 / bpm
    total_beats = int(math.ceil(dur_sec / beat_s)) + 1
    rng = np.random.default_rng(202604)

    def add_at(t0, sig, gain=1.0):
        i0 = int(round(t0 * sr))
        if i0 < 0 or i0 >= N:
            return
        i1 = min(N, i0 + len(sig))
        out[i0:i1] += sig[:i1 - i0] * gain

    # Pre-build crisp drum one-shots
    t_k = np.arange(int(0.18 * sr), dtype=np.float32) / sr
    kick = np.sin(2.0 * np.pi * (48.0 + 115.0 * np.exp(-t_k * 34.0)) * t_k) * np.exp(-t_k * 16.0)
    kick = np.tanh(kick * 1.45).astype(np.float32)

    t_sn = np.arange(int(0.15 * sr), dtype=np.float32) / sr
    snare_n = _hp(rng.normal(0, 1, len(t_sn)).astype(np.float32), 1400.0, sr)
    snare = (snare_n * 0.55 + np.sin(2.0 * np.pi * 185.0 * t_sn) * 0.45) * np.exp(-t_sn * 24.0)
    snare = np.tanh(snare * 1.25).astype(np.float32)

    t_hh = np.arange(int(0.055 * sr), dtype=np.float32) / sr
    hat = _hp(rng.normal(0, 1, len(t_hh)).astype(np.float32), 6200.0, sr) * np.exp(-t_hh * 65.0)

    # Chord progression roots (D minor driving rock/electro-cinematic: D2, Bb1, C2, A1)
    roots = [73.42, 58.27, 65.41, 55.00]
    arp_notes = [
        [293.66, 349.23, 440.00, 587.33],  # Dm
        [233.08, 293.66, 349.23, 466.16],  # Bb
        [261.63, 329.63, 392.00, 523.25],  # C
        [220.00, 277.18, 329.63, 440.00],  # A
    ]

    for b in range(total_beats):
        t = b * beat_s
        if t >= dur_sec:
            break
        # Phase energy: full drive until twist, sparse/triumphant after climax, gentle fade on CTA
        in_cutaway = (14.4 <= t < 17.8)
        in_cta = (t >= dur_sec - 8.5)
        bar = (b // 4) % 4
        b_in_bar = b % 4
        energy = 0.52 if in_cutaway else (0.72 if in_cta else 1.0)
        if t >= climax_t and t < dur_sec - 8.5:
            energy = 1.12

        # Kick on 0, 2 (and syncopated 2.5 when driving)
        if b_in_bar in (0, 2):
            add_at(t, kick, 0.42 * energy)
        if b_in_bar == 2 and not in_cutaway and not in_cta:
            add_at(t + 0.5 * beat_s, kick, 0.28 * energy)

        # Snare on 1, 3
        if b_in_bar in (1, 3) and not in_cta:
            add_at(t, snare, 0.30 * energy)

        # 8th-note hi-hats
        for sub in (0.0, 0.5):
            add_at(t + sub * beat_s, hat, (0.11 if sub == 0.0 else 0.07) * energy)

        # Punchy bass eighth-notes
        root_f = roots[bar] * (1.0 if t < climax_t else 1.0)
        for sub in (0.0, 0.5):
            dur_n = beat_s * 0.44
            tn = np.arange(int(dur_n * sr), dtype=np.float32) / sr
            bass = (np.sin(2.0 * np.pi * root_f * tn) * 0.7 +
                    np.sin(2.0 * np.pi * root_f * 2.0 * tn) * 0.28 +
                    np.sin(2.0 * np.pi * root_f * 3.0 * tn) * 0.12)
            bass = np.tanh(bass * 1.4) * np.exp(-tn * 4.5) * np.minimum(1.0, tn / 0.008)
            add_at(t + sub * beat_s, bass, 0.26 * energy)

        # Plucky synth arpeggio (lifts into bright major triad after climax!)
        chord = arp_notes[bar]
        if t >= climax_t:
            # Bright heroic F major / D major shimmer
            chord = [349.23, 440.00, 523.25, 698.46] if bar % 2 == 0 else [392.00, 493.88, 587.33, 783.99]
        for sub_i, sub in enumerate((0.0, 0.5)):
            nf = chord[(b_in_bar * 2 + sub_i) % len(chord)]
            dur_a = beat_s * 0.42
            ta = np.arange(int(dur_a * sr), dtype=np.float32) / sr
            plk = (np.sin(2.0 * np.pi * nf * ta) * 0.65 +
                   np.sin(2.0 * np.pi * nf * 2.0 * ta) * 0.25) * np.exp(-ta * 8.5) * np.minimum(1.0, ta / 0.005)
            add_at(t + sub * beat_s, plk, 0.15 * energy)

    # Dynamic Abyssal Tension Riser (climbs smoothly into the twist silent-beat!)
    t_all = np.arange(N, dtype=np.float32) / sr
    r0 = max(0.0, climax_t - 3.6)
    r1 = max(r0 + 0.5, climax_t - 0.52)
    mask_r = (t_all >= r0) & (t_all < r1)
    if np.any(mask_r):
        u_r = ((t_all[mask_r] - r0) / (r1 - r0)).astype(np.float32)
        riser_freq = 180.0 + 620.0 * (u_r ** 1.8)
        phase_r = np.cumsum(2.0 * np.pi * riser_freq / sr)
        riser_tone = np.sin(phase_r) * (0.14 * (u_r ** 1.6))
        riser_noise = _hp(_lp(rng.normal(0, 1, len(u_r)).astype(np.float32), 2600.0, sr), 500.0, sr) * (0.10 * (u_r ** 2.0))
        out[mask_r] += (riser_tone + riser_noise).astype(np.float32)

    # Warm pad swell during climax & CTA
    pad_env = np.clip((t_all - climax_t) / 1.2, 0.0, 1.0) * np.clip((dur_sec - t_all) / 2.0, 0.0, 1.0)
    pad = (np.sin(2.0 * np.pi * 293.66 * t_all) +
           0.7 * np.sin(2.0 * np.pi * 440.0 * t_all) +
           0.5 * np.sin(2.0 * np.pi * 587.33 * t_all)) * 0.07 * pad_env
    out += pad.astype(np.float32)

    # Depth-adaptive underwater low-pass warmth during Midnight Abyss descent (18.0s..climax_t-0.5s)
    ab0 = int(max(0.0, climax_t - 5.0) * sr)
    ab1 = int(max(ab0 + 1, (climax_t - 0.5) * sr))
    if ab1 <= N and ab1 > ab0 + 200:
        deep_lp = _lp(out[ab0:ab1], 1950.0, sr)
        fade_len = min(int(0.45 * sr), (ab1 - ab0) // 3)
        w = np.ones(ab1 - ab0, dtype=np.float32) * 0.65
        w[:fade_len] = np.linspace(0.0, 0.65, fade_len, dtype=np.float32)
        w[-fade_len:] = np.linspace(0.65, 0.0, fade_len, dtype=np.float32)
        out[ab0:ab1] = out[ab0:ab1] * (1.0 - w) + deep_lp * w

    return np.tanh(out * 0.95).astype(np.float32)


def synth_arena_sfx(kind, sr=SR):
    """Procedural punchy foley SFX library for Vertical Competition Arenas."""
    rng = np.random.default_rng(abs(hash(kind)) % 100000)
    if kind == "splash":
        t = np.arange(int(0.42 * sr), dtype=np.float32) / sr
        n = _lp(rng.normal(0, 1, len(t)).astype(np.float32), 2600.0, sr)
        n = _hp(n, 280.0, sr)
        bloop = np.sin(2.0 * np.pi * (180.0 + 320.0 * t) * t) * np.exp(-t * 14.0) * 0.4
        return (n * np.exp(-t * 7.5) * 0.75 + bloop).astype(np.float32)
    if kind == "bubble_pop":
        t = np.arange(int(0.11 * sr), dtype=np.float32) / sr
        f = 340.0 + 680.0 * (t / 0.11) ** 1.4
        return (np.sin(2.0 * np.pi * f * t) * np.exp(-t * 28.0) * 0.75).astype(np.float32)
    if kind == "beep":
        t = np.arange(int(0.28 * sr), dtype=np.float32) / sr
        env = ((t < 0.09) | ((t >= 0.14) & (t < 0.23))).astype(np.float32)
        return (np.sin(2.0 * np.pi * 1380.0 * t) * env * 0.55).astype(np.float32)
    if kind == "zap":
        t = np.arange(int(0.24 * sr), dtype=np.float32) / sr
        buzz = np.sign(np.sin(2.0 * np.pi * (140.0 + 520.0 * np.exp(-t * 12.0)) * t))
        crackle = _hp(rng.normal(0, 1, len(t)).astype(np.float32), 2400.0, sr)
        return ((buzz * 0.45 + crackle * 0.55) * np.exp(-t * 11.0) * 0.65).astype(np.float32)
    if kind == "plop":
        t = np.arange(int(0.16 * sr), dtype=np.float32) / sr
        f = 220.0 + 540.0 * (1.0 - np.exp(-t * 24.0))
        return (np.sin(2.0 * np.pi * f * t) * np.exp(-t * 22.0) * 0.85).astype(np.float32)
    if kind == "ting":
        t = np.arange(int(0.85 * sr), dtype=np.float32) / sr
        sig = (np.sin(2.0 * np.pi * 1318.5 * t) * 0.55 +
               np.sin(2.0 * np.pi * 1975.5 * t) * 0.35 +
               np.sin(2.0 * np.pi * 2637.0 * t) * 0.25) * np.exp(-t * 4.2)
        return sig.astype(np.float32)
    if kind == "gasp":
        t = np.arange(int(0.32 * sr), dtype=np.float32) / sr
        n = _hp(_lp(rng.normal(0, 1, len(t)).astype(np.float32), 2800.0, sr), 650.0, sr)
        env = np.maximum(0.0, np.sin(np.pi * np.clip(t / 0.28, 0.0, 1.0))) ** 1.4
        return (n * env * 0.75).astype(np.float32)
    if kind == "whoosh":
        t = np.arange(int(0.58 * sr), dtype=np.float32) / sr
        n = _lp(rng.normal(0, 1, len(t)).astype(np.float32), 1800.0, sr)
        env = np.sin(np.pi * np.clip(t / 0.58, 0.0, 1.0))
        sweep = np.sin(2.0 * np.pi * (160.0 + 480.0 * (t / 0.58)) * t) * 0.22
        return ((n * 0.72 + sweep) * env * 0.80).astype(np.float32)
    if kind == "chime":
        t = np.arange(int(1.1 * sr), dtype=np.float32) / sr
        sig = (np.sin(2.0 * np.pi * 587.33 * t) * 0.4 +
               np.sin(2.0 * np.pi * 880.00 * t) * 0.4 +
               np.sin(2.0 * np.pi * 1174.66 * t) * 0.35 +
               np.sin(2.0 * np.pi * 1760.00 * t) * 0.25) * np.exp(-t * 2.8)
        return sig.astype(np.float32)
    # Default UI pop
    return mle.sfx_ui_pop_chime(freq=740.0, sr=sr, amp=0.45).astype(np.float32)


def apply_silent_beat(audio, t_start, t_end, ramp_sec=0.020):
    N = len(audio)
    s0 = max(0, min(N, int(round(t_start * SR))))
    s1 = max(s0, min(N, int(round(t_end * SR))))
    ramp = int(round(ramp_sec * SR))
    if s1 <= s0:
        return
    audio[s0:s1] = 0.0
    if s0 - ramp >= 0 and ramp > 0:
        audio[s0 - ramp:s0] *= np.linspace(1.0, 0.0, ramp, dtype=np.float32)[:, None]
    if s1 + ramp <= N and ramp > 0:
        audio[s1:s1 + ramp] *= np.linspace(0.0, 1.0, ramp, dtype=np.float32)[:, None]


def build_audio(story_path, out_wav):
    with open(story_path, "r", encoding="utf-8") as f:
        story = json.load(f)

    fmt = story.get("format", story.get("mode", "format_a"))
    bpm = float(story.get("bpm", BPM))
    dur_sec = float(story.get("duration", story.get("duration_sec", 30.0 if fmt == "format_a" else 24.0)))
    acfg = story.get("audio", {})
    N = int(round(dur_sec * SR))

    if acfg.get("style") == "arena_pulse":
        climax_t = float(acfg.get("climax_sec", dur_sec * 0.64))
        score = synth_arena_pulse_groove(dur_sec, bpm=bpm, sr=SR, climax_t=climax_t)[:N]
        amb_kind = acfg.get("ambience", "coastal_breeze")
        amb = mle.synth_world_ambience(amb_kind, dur_sec, sr=SR, seed=2026)[:N].astype(np.float32)
        audio = np.stack([score * 0.86 + amb * 0.14, score * 0.86 + amb * 0.14], axis=1)
    else:
        # Modern Felt Piano / Rhodes / Strings Cinema Score via music_composer.py
        mood_segs = acfg.get("score_segments") or [
            (0.0, dur_sec * 0.45, "midnight_lofi"),
            (dur_sec * 0.45, dur_sec * 0.78, "tense_pulse"),
            (dur_sec * 0.78, dur_sec, "golden_uplift"),
        ]
        climax_style = acfg.get("climax_style", "warm_chord_resolve")
        score = mc.compose_cinema_score(
            [(float(a), float(b), str(m)) for a, b, m in mood_segs],
            total_dur=dur_sec, bpm=bpm, sr=SR,
            climax_window=(dur_sec * 0.80, max(dur_sec * 0.85, dur_sec - 0.35)),
            climax_style=climax_style,
        )
        if len(score) < N:
            score = np.pad(score, (0, N - len(score)))
        score = score[:N].astype(np.float32)
        amb_kind = acfg.get("ambience", "cozy_study")
        amb = mle.synth_world_ambience(amb_kind, dur_sec, sr=SR, seed=2026)[:N].astype(np.float32)
        audio = np.stack([score * 0.72 + amb * 0.28, score * 0.72 + amb * 0.28], axis=1)

    def mix(t_sec, sig, pan=0.0, gain=0.25):
        idx = int(round(t_sec * SR))
        end = min(N, idx + len(sig))
        if idx < 0 or idx >= N or end <= idx:
            return
        s = sig[:end - idx].astype(np.float32) * gain
        p = max(-1.0, min(1.0, float(pan)))
        audio[idx:end, 0] += s * math.sqrt(0.5 * (1.0 - p))
        audio[idx:end, 1] += s * math.sqrt(0.5 * (1.0 + p))

    # Optional silent beat on MUSIC + AMBIENCE FIRST (with 20ms anti-click ramps)
    # so dramatic foley SFX inside the silent window (e.g. 'gasp') ring out cleanly!
    if "silent_beat" in acfg:
        sb = b2s(float(acfg["silent_beat"]), bpm)
        sb_dur = float(acfg.get("silent_dur", 0.45))
        apply_silent_beat(audio, sb, sb + sb_dur, ramp_sec=0.020)
    elif "silent_sec" in acfg or "twist_gasp_t" in story.get("timeline", {}):
        sb = float(story.get("timeline", {}).get("twist_gasp_t", acfg.get("silent_sec", 22.5)))
        sb_dur = float(acfg.get("silent_dur", 0.45))
        apply_silent_beat(audio, sb, sb + sb_dur, ramp_sec=0.020)

    # Beat-locked micro-foley cues mixed AFTER music silent-beat drop
    for b_c in acfg.get("crack_beats", []):
        mix(b2s(float(b_c), bpm), mc.sfx_chair_creak(sr=SR, amp=0.35), pan=0.0, gain=0.40)
    if "climax_beat" in acfg:
        mix(b2s(float(acfg["climax_beat"]), bpm), mle.sfx_ui_pop_chime(freq=880.0, sr=SR, amp=0.45), pan=0.0, gain=0.55)
    for ev in story.get("bubbles", []):
        if isinstance(ev, dict) and "t" in ev:
            mix(snap_to_grid(float(ev["t"]), bpm), mle.sfx_ui_pop_chime(freq=659.25, sr=SR, amp=0.30), pan=0.0, gain=0.35)
    tl_map = story.get("timeline", {})
    for cue in acfg.get("sfx_cues", []):
        if "anchor" in cue and cue["anchor"] in tl_map:
            t_c = float(tl_map[cue["anchor"]]) + float(cue.get("offset", 0.0))
        elif "t" in cue:
            t_c = float(cue["t"])
        else:
            t_c = b2s(float(cue.get("beat", 0.0)), bpm)
        mix(t_c, synth_arena_sfx(str(cue.get("kind", "pop")), sr=SR),
            pan=float(cue.get("pan", 0.0)), gain=float(cue.get("gain", 0.48)))

    # Fade edges & anti-clip
    nf = int(0.12 * SR)
    if N > nf * 2:
        audio[:nf] *= np.linspace(0.0, 1.0, nf, dtype=np.float32)[:, None]
        audio[-nf:] *= np.linspace(1.0, 0.0, nf, dtype=np.float32)[:, None]
    peak = max(1e-6, float(np.max(np.abs(audio))))
    if peak > 0.90:
        audio *= 0.90 / peak

    # Exact 2-pass EBU R128 normalization (-14.0 LUFS / -1.4 dBTP ceiling for safe AAC encode)
    raw_wav = f"{out_wav}.raw.wav"
    wavfile.write(raw_wav, SR, np.clip(audio * 32767.0, -32768, 32767).astype(np.int16))
    p1 = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", raw_wav,
         "-af", "loudnorm=I=-14.0:TP=-2.2:LRA=11:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    def _g(k, d):
        m = re.search(rf'"{k}"\s*:\s*"([^"]+)"', p1.stderr)
        return m.group(1) if m else d
    ln_af = (
        f"loudnorm=I=-14.0:TP=-2.2:LRA=11:linear=true:"
        f"measured_I={_g('input_i', '-16.0')}:measured_TP={_g('input_tp', '-1.5')}:"
        f"measured_LRA={_g('input_lra', '7.0')}:measured_thresh={_g('input_thresh', '-26.0')}:"
        f"offset={_g('target_offset', '0.0')}"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", raw_wav, "-af", ln_af, "-ar", str(SR), out_wav],
        check=True,
    )
    if os.path.exists(raw_wav):
        os.remove(raw_wav)
    return out_wav


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 render_audio_engine.py <story.json> <out.wav>")
        sys.exit(1)
    build_audio(sys.argv[1], sys.argv[2])
