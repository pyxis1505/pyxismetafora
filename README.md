# PyxisMetafora v17.0.0

Studio animasi vertikal 9:16 (`720x1280`, `60 fps`, `-14 LUFS`) gaya *lineless vector* sinematik ala `@pyxislearn`, 100% prosedural Python + Cairo (**tanpa SVG**, **tanpa path absolut**), portabel lintas lingkungan (Antigravity, Gemini, Claude, GPT, Linux, macOS, Windows).

## Pasang
1. Salin folder `pyxismetafora` ke lokasi skill agen Anda atau jalankan langsung dari terminal.
2. Pasang dependensi terkunci:
   ```bash
   pip install -r requirements.txt
   ```
3. Pastikan `ffmpeg` terpasang di `PATH`, lalu cek lingkungan:
   ```bash
   python3 scripts/doctor.py
   python3 scripts/selftest_studio.py
   ```

## Satu Pintu Masuk (`scripts/render_episode.py`)
Semua mode dirender lewat satu perintah. Field `"mode"` di `story.json` menentukan renderer:
- **`living_world`** *(mode utama / default)*: Mini-drama dunia hidup dengan sinkronisasi suara manusia (`musical_lipsync_engine.py`) + skor felt piano/Rhodes/strings (`music_composer.py`) + 16 mikro-gestur + 6 gaya ending + 8 transisi/loop sinematik + CTA glassmorphic.
- **`format_a`**, **`format_b`**, **`fusion`**: Plugin setara (bukan default).

Contoh menjalankan Episode 18 bawaan:
```bash
# 1. Pre-flight cepat 4 panel (tanpa render penuh)
python3 scripts/render_episode.py assets/stories/ep18_the_unsent_draft.json --out-dir out --preflight out/preflight.png

# 2. Render penuh 60fps + Cover + Upload Pack + Laporan QA Mentah
python3 scripts/render_episode.py assets/stories/ep18_the_unsent_draft.json --out-dir out
```

## Sinkronisasi & Validasi (`scripts/sync_skill.py`)
```bash
# Cek integritas saja, tanpa menulis file apa pun (aman untuk CI / sebelum commit)
python3 scripts/sync_skill.py --check

# Sinkronisasi penuh: MANIFEST, CHANGELOG, HANDOFF + zip di dist/
python3 scripts/sync_skill.py --note "deskripsi perubahan"
```
Alat ini mengompilasi semua skrip, mengecek modul/fungsi yatim, memblokir path absolut, mengecek konsistensi `VERSION`, menulis `MANIFEST.json` (SHA-256), memperbarui `CHANGELOG.md` & `HANDOFF.md`, dan mengemas `dist/pyxismetafora-v<VERSION>.zip`.

## Pustaka Bahan & Katalog (v17)
`references/catalog.md` berisi indeks ±770 bahan siap pakai dari 16 pustaka: efek, prop, hewan, lokasi, cast, gerakan kamera, transisi, kendaraan, perabot jalan, alam, makanan, perabot rumah, layar HP/UI, aktivitas harian figuran, suara foley, dan 53 skenario kehidupan nyata (`scenario_library.build_story_skeleton` membuat story siap pakai). Rujuk nama-namanya di `story.json` (lihat `references/story_schema.md` dan `assets/eval/eval_08_library_showcase.json`), lalu cek dengan `python3 scripts/validate_story.py <story.json>`. Setelah menambah bahan: `python3 scripts/catalog.py --write`.

## Repositori GitHub
Root repo ini **adalah** folder skill `pyxismetafora/`. Folder bertitik (`.git`, `.github`), `dist/`, `out/`, dan zip diabaikan oleh `MANIFEST.json` maupun zip kemasan, jadi isi zip tetap identik dengan skill aslinya. Hasil render (`out/`, `*.mp4`) tidak di-commit (lihat `.gitignore`).

Di Linux tanpa wheel `pycairo`, pasang dulu header sistem: `apt-get install python3-dev libcairo2-dev pkg-config`.

## Aturan Lintas Sesi
Lihat `AGENTS.md`, `SKILL.md` (**PROTOKOL PENYIMPANAN**), dan `HANDOFF.md`.
