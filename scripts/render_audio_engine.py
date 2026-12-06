#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
render_audio_engine.py — PyxisMetafora v17.0.0 Unified Plugin Audio Engine (Format A & Format B)
Supports:
  - Cinema felt-piano/Rhodes/strings score via `music_composer.py`
  - Layered stereo `arena_pulse` / `deep_ocean` / `sky_rush` / `underground_grit` grooves for Format A
    Vertical Competition Arenas (humanized drums, sidechained bass, detuned pad, reverb, texture bed),
    built from `audio_layers.py`; sections follow story.timeline; optional copyright-free stems
  - Beat-locked procedural foley cues (splash, bubble_pop, beep, zap, plop, ting, gasp, whoosh, chime, crack)
  - 20ms anti-click silent beat before major twists (applied to music+ambience BEFORE SFX mixing)
  - Exact 2-pass EBU R128 normalization (-14.0 LUFS / -2.2 dBTP ceiling, safe for AAC encode)
  - Deterministic output: every RNG is seeded through crc32, never Python's per-process salted str hash
story.audio extras (all optional): style, preset{...}, swing, humanize_ms, stems{drums,bass,music,ambience}|false
"""
import json
import math
import os
import re
import subprocess
import sys
import zlib
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import find_peaks

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import audio_layers as al
import music_composer as mc
import musical_lipsync_engine as mle
from audio_layers import highpass as _hp, lowpass as _lp

SKILL_ROOT = SCRIPT_DIR.parent
SR = 44100
BPM = 96.0
TARGET_LUFS = -14.0
TARGET_TP = -2.2
SFX_KINDS = ("splash", "bubble_pop", "beep", "zap", "plop", "ting", "gasp", "whoosh", "chime", "pop")
STEM_GAIN = {"drums": 0.55, "bass": 0.45, "music": 0.45, "ambience": 0.35}


def b2s(beat, bpm=BPM):
    return beat * 60.0 / bpm


def snap_to_grid(t_sec, bpm=BPM, subdiv=0.5):
    b = t_sec * bpm / 60.0
    return round(b / subdiv) * subdiv * 60.0 / bpm


def stable_world_ambience(kind, dur_sec, sr=SR, seed=2026):
    """Same profiles as mle.synth_world_ambience but seeded by crc32, so it is identical in every process."""
    prof = mle.AMBIENCE_PROFILES.get(kind, mle.AMBIENCE_PROFILES["quiet_room"])
    lo, hi = prof["bp"]
    return mle.synth_custom_ambience(lo, hi, dur_sec, amp=prof["amp"], hum_hz=prof["hum_hz"],
                                     swell_hz=prof.get("swell_hz", 0.0), sr=sr,
                                     seed=seed + al.stable_seed(kind) % 500).astype(np.float32)


def stereo_ambience(kind, dur_sec, n, sr=SR, seed=2026):
    """Decorrelated L/R world ambience, (n, 2) float32."""
    chans = [stable_world_ambience(kind, dur_sec, sr, seed + off)[:n] for off in (0, 97)]
    return np.pad(np.stack(chans, axis=1), ((0, max(0, n - len(chans[0]))), (0, 0)))


def synth_arena_pulse_groove(dur_sec, bpm=100.0, sr=SR, twist_window=(22.5, 23.0), climax_t=23.0,
                             style="arena_pulse", timeline=None, acfg=None, stems=None):
    """Layered stereo (N, 2) groove: drums + bass + pad/arp + reverb + riser, with kick sidechain.

    Sections (cutaway, twist, climax, CTA) come from `timeline`; legacy values are the fallback.
    `stems` maps layer name -> (N, 2) array and replaces that procedural layer."""
    acfg, stems = acfg or {}, stems or {}
    N = int(round(dur_sec * sr))
    preset = al.resolve_preset(style, acfg.get("preset"))
    preset["swing"] = float(np.clip(acfg.get("swing", preset["swing"]), 0.0, 0.2))
    hum_ms = float(np.clip(acfg.get("humanize_ms", 9.0), 0.0, 10.0))
    sec = al.resolve_sections(dur_sec, timeline, acfg, climax_t, twist_fallback=twist_window[0])

    def lrng(name):
        return np.random.default_rng(al.stable_seed("groove", style, name, int(round(bpm * 10)), N))

    kicks, send = [], np.zeros(N, np.float32)
    if "drums" in stems:
        drums = stems["drums"][:N] * STEM_GAIN["drums"]
    else:
        bus, kicks = al.render_drums(sec, al.DrumKit(preset, lrng("kit"), sr), preset, bpm, dur_sec, N,
                                     lrng("drums"), preset["swing"], hum_ms, sr)
        drums, send = bus.stereo(), send + bus.send
    if "bass" in stems:
        bass = stems["bass"][:N] * STEM_GAIN["bass"]
    else:
        bass = al.render_bass(sec, preset, bpm, dur_sec, N, lrng("bass"), hum_ms, sr)[:, None].repeat(2, axis=1)
    if "music" in stems:
        music = stems["music"][:N] * STEM_GAIN["music"]
    else:
        pad = al.render_pad(sec, preset, bpm, dur_sec, N, lrng("pad"), sr)
        arp = al.render_plucks(sec, preset, bpm, dur_sec, N, lrng("arp"), sr)
        music, send = pad.stereo() + arp.stereo(), send + pad.send + arp.send

    duck_b = al.sidechain_curve(N, kicks, 0.70, sr=sr)[:, None]
    duck_m = al.sidechain_curve(N, kicks, 0.30, sr=sr)[:, None]
    irs = al.make_room_ir(preset["rev_rt60"], sr, al.stable_seed("ir", style))
    out = drums + bass * duck_b + music * duck_m + al.apply_reverb(send, irs) * preset["rev_wet"]

    # Abyssal tension riser (unison tone + decorrelated noise) climbing into the twist silent beat
    rr = lrng("riser")
    r0 = max(0.0, sec["climax"] - 3.6)
    r1 = max(r0 + 0.5, sec["climax"] - 0.52)
    i0, i1 = int(r0 * sr), min(N, int(r1 * sr))
    if i1 > i0:
        u = np.linspace(0.0, 1.0, i1 - i0, dtype=np.float64, endpoint=False)
        ph = np.cumsum(2.0 * np.pi * (180.0 + 620.0 * u ** 1.8) / sr)
        for ch, det in enumerate((1.0, 1.004)):
            noise = _hp(_lp(rr.normal(0, 1, len(u)).astype(np.float32), 2600.0, sr), 500.0, sr)
            out[i0:i1, ch] += (np.sin(ph * det) * (0.14 * u ** 1.6) + noise * (0.10 * u ** 2.0)).astype(np.float32)

    # Depth-adaptive underwater low-pass warmth just before the climax
    ab0 = int(max(0.0, sec["climax"] - 5.0) * sr)
    ab1 = int(max(ab0 + 1, (sec["climax"] - 0.5) * sr))
    if ab1 <= N and ab1 > ab0 + 200:
        deep = np.stack([_lp(out[ab0:ab1, c], preset["underwater_cut"], sr) for c in (0, 1)], axis=1)
        fade = min(int(0.45 * sr), (ab1 - ab0) // 3)
        w = np.full(ab1 - ab0, 0.65, np.float32)
        w[:fade] = np.linspace(0.0, 0.65, fade, dtype=np.float32)
        w[-fade:] = np.linspace(0.65, 0.0, fade, dtype=np.float32)
        out[ab0:ab1] = out[ab0:ab1] * (1.0 - w[:, None]) + deep * w[:, None]

    return np.tanh(out * 0.95).astype(np.float32)


def synth_arena_sfx(kind, sr=SR):
    """Procedural punchy foley SFX library for Vertical Competition Arenas."""
    rng = np.random.default_rng(al.stable_seed("sfx", kind))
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
    style = acfg.get("style")

    if style in al.STYLE_PRESETS:
        preset = al.resolve_preset(style, acfg.get("preset"))
        climax_t = float(acfg.get("climax_sec", story.get("timeline", {}).get("climax_t", dur_sec * 0.64)))
        stems = al.resolve_stems(acfg, style, Path(story_path).resolve().parent, SKILL_ROOT, dur_sec, SR)
        score = synth_arena_pulse_groove(dur_sec, bpm=bpm, sr=SR, climax_t=climax_t, style=style,
                                         timeline=story.get("timeline"), acfg=acfg, stems=stems)[:N]
        if "ambience" in stems:
            bed = stems["ambience"][:N] * STEM_GAIN["ambience"]
        else:
            bed = (stereo_ambience(acfg.get("ambience", preset["ambience"]), dur_sec, N, SR) * 0.14
                   + al.texture_bed(preset["texture"], dur_sec, al.stable_seed("texture", style), SR)[:N])
        audio = (score * 0.86 + bed).astype(np.float32)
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
        amb = stereo_ambience(acfg.get("ambience", "cozy_study"), dur_sec, N, SR)
        audio = (score[:, None] * 0.72 + amb * 0.28).astype(np.float32)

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

    # Exact 2-pass EBU R128 normalization (-14.0 LUFS / -2.2 dBTP ceiling for safe AAC encode)
    raw_wav = f"{out_wav}.raw.wav"
    wavfile.write(raw_wav, SR, np.clip(audio * 32767.0, -32768, 32767).astype(np.int16))
    p1 = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", raw_wav,
         "-af", f"loudnorm=I={TARGET_LUFS}:TP={TARGET_TP}:LRA=11:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True, check=True,
    )
    def _g(k, d):
        m = re.search(rf'"{k}"\s*:\s*"([^"]+)"', p1.stderr)
        return m.group(1) if m else d
    ln_af = (
        f"loudnorm=I={TARGET_LUFS}:TP={TARGET_TP}:LRA=11:linear=true:"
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


def _sfx_digest():
    """crc32 over every SFX kind plus a world ambience — equal across processes iff nothing uses the salted str hash."""
    parts = [synth_arena_sfx(k) for k in SFX_KINDS] + [stable_world_ambience("quiet_room", 1.0)]
    return zlib.crc32(b"".join(a.astype(np.float32).tobytes() for a in parts))


def audit_sfx_determinism(seeds=(1, 2)):
    """Two in-process calls per SFX kind must match, and a subprocess under different PYTHONHASHSEED must agree."""
    same = {k: bool(np.array_equal(synth_arena_sfx(k), synth_arena_sfx(k))) for k in SFX_KINDS}
    digests = []
    for hs in seeds:
        r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--sfx-digest"], capture_output=True, text=True,
                           check=True, env={**os.environ, "PYTHONHASHSEED": str(hs)})
        digests.append(r.stdout.strip().splitlines()[-1])
    ok = all(same.values()) and len(set(digests)) == 1 and digests[0] == str(_sfx_digest())
    return {"ok": ok, "in_process_equal": same, "cross_process_digests": digests}


def measure_loudness(wav_path):
    """Integrated LUFS and true peak (dBTP) via ffmpeg ebur128."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(wav_path), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, check=True)
    summ = r.stderr.split("Summary:")[-1]
    lufs = re.search(r"I:\s+(-?[\d.]+)\s+LUFS", summ)
    tp = re.search(r"True peak:\s*Peak:\s+(-?[\d.]+)\s+dBFS", summ)
    return (float(lufs.group(1)) if lufs else None), (float(tp.group(1)) if tp else None)


def audit_audio_richness(wav_path, bpm=100.0):
    """Numeric richness detectors: spectral flatness/centroid motion, drum-hit timing variance (no machine-gun),
    stereo correlation, crest factor, integrated LUFS + true peak. `ok` encodes the pass thresholds."""
    sr, raw = wavfile.read(str(wav_path))
    x = raw.astype(np.float64) / (32768.0 if raw.dtype == np.int16 else 1.0)
    mono = x.mean(axis=1) if x.ndim == 2 else x
    n_fft, hop = 2048, 1024
    win = np.hanning(n_fft)
    idx = np.arange(0, len(mono) - n_fft, hop)
    spec = np.abs(np.fft.rfft(np.stack([mono[i:i + n_fft] * win for i in idx]), axis=1)) ** 2 + 1e-12
    live = spec.sum(axis=1) > 1e-3
    freqs = np.fft.rfftfreq(n_fft, 1.0 / sr)
    flat = np.exp(np.mean(np.log(spec), axis=1)) / np.mean(spec, axis=1)
    cent = (spec * freqs).sum(axis=1) / spec.sum(axis=1)
    cent_cv = float(np.std(cent[live]) / max(1e-9, np.mean(cent[live])))

    # Hi-hat band onsets (2.9 ms resolution), split into on-beat / off-beat classes. A machine-gun loop repeats one
    # sample on an exact grid, so robust (MAD) timing and amplitude spread within a class collapses toward zero.
    h2, w2 = 128, np.hanning(1024)
    idx2 = np.arange(0, len(mono) - 1024, h2)
    mag = np.abs(np.fft.rfft(np.stack([mono[i:i + 1024] * w2 for i in idx2]), axis=1))
    flux = np.maximum(0.0, np.diff(mag[:, int(6000.0 / sr * 1024):], axis=0)).sum(axis=1)
    pk, _ = find_peaks(flux, height=float(np.mean(flux) + 1.0 * np.std(flux)), distance=int(0.06 * sr / h2))
    hits, beat = (pk + 1) * h2 / sr, 60.0 / bpm
    jit, cvs = [], []
    phase = (hits / beat) % 1.0
    for sel, ctr in (((phase < 0.25) | (phase >= 0.75), 0.0), ((phase >= 0.25) & (phase < 0.75), 0.5)):
        if int(sel.sum()) < 8:
            continue
        ht, amp = hits[sel], flux[pk][sel]
        res = ((ht / beat - ctr + 0.5) % 1.0 - 0.5) * beat
        res = res - np.median(res)
        keep = np.abs(res) < 0.12 * beat  # ghost notes / fills sit on other grid positions
        res, amp = res[keep], amp[keep]
        if len(res) < 8:
            continue
        jit.append(1.4826 * float(np.median(np.abs(res))) * 1000.0)
        cvs.append(1.4826 * float(np.median(np.abs(amp - np.median(amp)))) / max(1e-9, float(np.median(amp))))
    jitter_ms = float(np.mean(jit)) if jit else 0.0
    amp_cv = float(np.mean(cvs)) if cvs else 0.0
    corr = float(np.corrcoef(x[:, 0], x[:, 1])[0, 1]) if x.ndim == 2 and x.shape[1] == 2 else 1.0
    side_mid = 10 * math.log10((np.var(x[:, 0] - x[:, 1]) + 1e-12) / (np.var(x[:, 0] + x[:, 1]) + 1e-12)) if x.ndim == 2 else -120.0
    rms = float(np.sqrt(np.mean(mono ** 2)) + 1e-12)
    lufs, tp = measure_loudness(wav_path)
    rep = {
        "channels": 1 if x.ndim == 1 else x.shape[1], "flatness_mean": round(float(np.mean(flat[live])), 4),
        "centroid_hz_mean": round(float(np.mean(cent[live])), 1), "centroid_cv": round(cent_cv, 3),
        "hits_detected": int(len(hits)), "hit_jitter_ms": round(jitter_ms, 2), "hit_amp_cv": round(amp_cv, 3),
        "side_to_mid_db": round(side_mid, 1),
        "stereo_corr": round(corr, 3), "crest_db": round(20 * math.log10(float(np.max(np.abs(mono))) / rms), 2),
        "lufs": lufs, "true_peak_dbtp": tp,
    }
    rep["ok"] = bool(rep["hit_jitter_ms"] > 2.0 and rep["hit_amp_cv"] > 0.25 and rep["stereo_corr"] > 0.3 and rep["centroid_cv"] > 0.05
                     and lufs is not None and abs(lufs - TARGET_LUFS) < 1.5 and tp is not None and tp <= -0.5)
    return rep


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--sfx-digest":
        print(_sfx_digest())
        sys.exit(0)
    if len(sys.argv) < 3:
        print("Usage: python3 render_audio_engine.py <story.json> <out.wav>")
        sys.exit(1)
    build_audio(sys.argv[1], sys.argv[2])
