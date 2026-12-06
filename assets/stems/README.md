# Stem audio opsional (PyxisMetafora v16.7.0)

Mesin audio (`scripts/render_audio_engine.py` + `scripts/audio_layers.py`) membuat musik secara prosedural. Jika kamu punya stem sendiri, stem itu **menggantikan** layer prosedural yang sesuai. Tanpa stem, semuanya tetap jalan seperti biasa.

## Konvensi folder

```
assets/stems/<style>/drums.wav
assets/stems/<style>/bass.wav
assets/stems/<style>/music.wav      # pad / arp / melodi
assets/stems/<style>/ambience.wav
```

`<style>` = `story.audio.style`: `arena_pulse`, `deep_ocean`, `sky_rush`, atau `underground_grit`. Ekstensi `.wav`, `.flac`, atau `.ogg`. Boleh hanya sebagian layer; sisanya tetap prosedural.

## Lewat story JSON (opsional)

```json
"audio": { "style": "deep_ocean", "stems": { "drums": "assets/stems/mine/drums.wav", "music": "assets/stems/mine/pad.flac" } }
```

Path relatif dicari dari folder story, lalu dari root skill. `"stems": false` mematikan stem (termasuk auto-deteksi folder).

## Perilaku

- Otomatis di-resample ke 44.1 kHz, mono dijadikan stereo, di-loop (crossfade 50 ms) atau dipotong sesuai durasi, lalu peak-normalisasi.
- File hilang / rusak / tidak terbaca → fallback ke layer prosedural, dengan satu baris `[INFO] audio stems: ...`.
- Stem `drums` mematikan sidechain bass (waktu kick tidak diketahui). Silent beat (L06) dan sfx_cues (L09) tetap diterapkan di atas stem.
- Loudness akhir tetap dinormalisasi -14 LUFS / -2.2 dBTP.

## Lisensi (WAJIB)

Hanya taruh stem yang **bebas hak cipta**: buatan sendiri, CC0 / public domain, atau lisensi yang jelas mengizinkan penggunaan komersial tanpa atribusi. Jangan commit musik berhak cipta, sample rip, atau stem yang atribusinya tidak jelas. Catat sumber dan lisensi tiap file di `assets/stems/<style>/SOURCES.txt`.
