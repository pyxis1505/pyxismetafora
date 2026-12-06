# HANDOFF — PyxisMetafora v17.0.0

## Status
- **Versi aktif**: `v17.0.0` (terkunci di `VERSION`). Repo GitHub: root repo = folder skill.
- **Arsitektur adaptif v17** (lihat `SKILL.md` → *ARSITEKTUR ADAPTIF v17.0.0*):
  - `action_pose_solver.py`: 9 siklus aksi berbasis data (renang, apung, tendang, panjat, gali, tarik tali, pukul, bawa) dengan IK 2-ruas. Rig menerima `pose=`/`medium=`; penyelam mengikuti arah gerak (`heading_rad`).
  - `arena_registry.py`: kontrak plugin arena (`preflight/render/audit_kinematics/audit_frames`). Hack `sys.exit` di `render_format_a.py` sudah dihapus.
  - `camera_staging.py`: close-up bergantian per beat dengan pegas C1. Tinggi hero per shot di ep20: wide ≥ 12,9%, medium ≥ 16,3%, close ≥ 23,3% (dulu 4,5%).
  - `arena_craft_layers.py`: 4 lapisan (dinding bertekstur yang diterangi senter, partikel kontak, caustics, salju laut, foreground DoF).
  - Timeline `ocean_dive` 100% dari `story.json`; geser timeline = semua event ikut bergeser (`audit_timeline_shift`).
  - `audio_layers.py` + `render_audio_engine.py`: drum round-robin dengan humanisasi, bass dengan sidechain, pad, reverb, stereo; preset `audio.style`; stem opsional `assets/stems/`; seed deterministik.
  - `style_dna.py`: token gaya + registri komponen + audit palet (dipelajari dari still emas), lineless, neon, saturasi, determinisme.
  - `living_world`: balon tumbuh mulus 1→2 baris dan menghindari wajah; detektor wajah-vs-balon penuh. Seed `hash()` di `musical_lipsync_engine.py` diganti `zlib.crc32`.
  - Modularisasi tahap 1: `speech_bubbles.py` dipisah dari `studio_interior_rig.py` (re-export, impor lama tetap jalan).
- **Pustaka bahan v17** (indeks: `references/catalog.md`, 773 item dari 16 pustaka, dibuat `scripts/catalog.py --write`):
  - `fx_library.py` 54 efek (benturan, atmosfer, emote, magis/UI) + `spawn_fx` + `FX_PRESETS_BY_MOOD`.
  - `prop_library.py` 50 prop beranimasi; `creature_library.py` 16 hewan/makhluk.
  - `location_library.py` 22 lokasi baru, otomatis dikenali `scene.room`/`scene.world` lewat hook di `world_builder.py`.
  - `cast_library.py` 39 preset cast + `CAST_PAIRINGS`; rig mendapat 12 gaya rambut, `headwear`, `facial_hair`, aksesori, dan 10 outfit baru (preset lama identik byte-per-byte).
  - `camera_moves.py` 26 gerakan kamera yang bisa ditumpuk; `transition_library.py` 23 transisi baru (fallback otomatis di `apply_cinema_transition`).
  - **Kehidupan nyata (putaran 2):** `vehicle_library.py` 24 (motor matic, ojek, becak, bajaj, angkot, bus, KRL, gerobak, perahu, ...), `street_library.py` 25 (warung, pos ronda, gapura kampung, tiang listrik, halte, jemuran, ...), `nature_library.py` 25 (kelapa, pisang, bambu, sawah dengan progres panen, ...), `food_library.py` 34 (nasi goreng, bakso, soto, gorengan, es teh, es kelapa, rantang, ...), `furniture_library.py` 36 (kasur kos, lemari, kursi plastik, rice cooker, dispenser galon, ember + gayung, obat nyamuk bakar, ...), `ui_widget_library.py` 42 (chat, notifikasi, saldo bank, e-wallet, ojol, belanja online, to-do, teks kinetik, polling, ...), `daily_action_library.py` 42 aktivitas harian untuk figuran (menyapu, mencuci piring, menjemur, memasak di wajan, memikul galon, mendorong gerobak, scroll HP, ...), `foley_library.py` 56 suara harian (hujan di seng, cicak, kipas, motor lewat, tukang bakso "ting-ting", ...), dan `scenario_library.py` 53 skenario kehidupan nyata di 14 domain dengan `build_story_skeleton()` yang menghasilkan story siap validasi.
  - Field `story.json` di `living_world`: `set_props` (semua pustaka benda + figuran `{"name": "cast.*", "action": ...}`), `camera_moves`, `fx_cues`, `ui_cues`, `foley_cues`, preset `cast.*`, lokasi baru. Bila tidak diisi, ep18 identik byte-per-byte dengan sebelumnya. Contoh: `assets/eval/eval_08_library_showcase.json`.
  - `validate_story.py` dan selftest menolak nama item yang tidak ada di katalog; `sync_skill.py` kini mengenali modul yang dimuat lewat `importlib` (pola registri).
- **Dicek lewat kode**: `doctor.py`, `selftest_studio.py` (termasuk pose, arena, audio, style DNA, balon, wajah-vs-balon ep18), `sync_skill.py --check` (0 masalah), audit ep20 (kinematika, pergeseran timeline, bbox per shot, event interaksi), wajah-vs-balon ep18 & ep19 (0 benturan).
- **Belum dicek (menunggu izin kreator)**: `run_eval_suite.py` (merender preflight + MP4 sementara), preview gambar, render MP4 penuh. Tampilan visual pose renang, kamera, dan lapisan craft belum dilihat manusia sama sekali.

## Yang belum beres (urut dari terbesar)
1. **Verifikasi visual & dengar semua pustaka baru** (±770 item, termasuk 56 foley) dan `eval_08`. Semuanya baru dicek lewat angka (palet, lineless, determinisme, kontinuitas, spektrum), belum dilihat atau didengar kreator. Kemungkinan perlu tuning estetika per item.
2. **Verifikasi visual ep20** (preflight + MP4) setelah rombakan pose/kamera/craft.
3. **Transisi berenang → memegang mutiara** masih "pop" di lengan karena `draw_pyxis_diver` tidak punya riwayat frame; perlu bobot transisi dari kinematika.
4. **Arena lama** (`cliff_climb`, `underground_dig`, `sky_tower` di `render_format_a.py`) belum dipindah ke `action_pose_solver` + `camera_staging` + `arena_craft_layers`; masih lewat adaptor `ScriptArena`.
5. **Modularisasi lanjutan**: `cinema_stage_engine.py` (~2.070), `studio_interior_rig.py` (~1.950), `world_builder.py` (~1.960), `render_format_a.py` (~1.680, dieksekusi saat impor), `musical_lipsync_engine.py`, `render_living_world.py`, `kurzgesagt_lighting.py`. Pola aman: pindah ke modul datar di `scripts/` + re-export (pemindai `sync_skill.py` hanya membaca `scripts/*.py`).
6. Story `vertical_arena` tanpa `audio.style` masih memakai skor sinematik (sengaja, agar `eval_06` tidak berubah).

## Langkah berikutnya
1. Dengan izin kreator: buat lembar kontak (contact sheet) pustaka dan preflight `eval_08` + ep20, lalu `python3 scripts/run_eval_suite.py`. Lakukan cek forensik 2x close-up (L13).
2. Tuning estetika ep20 dari hasil preflight, lalu render MP4 penuh dan dengar mix audio `deep_ocean`.
3. Migrasikan `render_format_a.py` ke arena plugin penuh (pose aksi `climb`/`dig`, staging kamera, 4 lapisan) dan pecah file per tanggung jawab.
4. Lanjutkan modularisasi sesuai urutan di atas, dengan `selftest_studio.py` + `sync_skill.py --check` setelah setiap pemindahan.

## Blok Otomatis
<!-- AUTO-SYNC:START -->
- **Synced Version**: `v17.0.0`
- **Last Sync**: `2026-12-06 07:52 UTC`
- **Scripts Compiled & Wired**: `59` modules (0 orphan modules, 0 absolute paths)
- **Last Sync Note**: v17.0.0 real-life libraries: 24 vehicles, 25 street, 25 nature, 34 food, 36 furniture, 42 phone UI/kinetic text, 42 daily-action extras, 56 foley sounds, 53 real-life scenarios with story skeletons; ui_cues/foley_cues/extras hooks; bubble face-lift fix; importlib-aware orphan check
<!-- AUTO-SYNC:END -->
