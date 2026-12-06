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
- **Dicek lewat kode**: `doctor.py`, `selftest_studio.py` (termasuk pose, arena, audio, style DNA, balon, wajah-vs-balon ep18), `sync_skill.py --check` (0 masalah), audit ep20 (kinematika, pergeseran timeline, bbox per shot, event interaksi), wajah-vs-balon ep18 & ep19 (0 benturan).
- **Belum dicek (menunggu izin kreator)**: `run_eval_suite.py` (merender preflight + MP4 sementara), preview gambar, render MP4 penuh. Tampilan visual pose renang, kamera, dan lapisan craft belum dilihat manusia sama sekali.

## Yang belum beres (urut dari terbesar)
1. **Verifikasi visual ep20** (preflight + MP4) setelah rombakan pose/kamera/craft. Kemungkinan perlu tuning estetika (amplitudo tendangan, kepadatan partikel, kekuatan senter).
2. **Transisi berenang → memegang mutiara** masih "pop" di lengan karena `draw_pyxis_diver` tidak punya riwayat frame; perlu bobot transisi dari kinematika.
3. **Arena lama** (`cliff_climb`, `underground_dig`, `sky_tower` di `render_format_a.py`) belum dipindah ke `action_pose_solver` + `camera_staging` + `arena_craft_layers`; masih lewat adaptor `ScriptArena`.
4. **Modularisasi lanjutan**: `cinema_stage_engine.py` (~2.070), `studio_interior_rig.py` (~1.950), `world_builder.py` (~1.960), `render_format_a.py` (~1.680, dieksekusi saat impor), `musical_lipsync_engine.py`, `render_living_world.py`, `kurzgesagt_lighting.py`. Pola aman: pindah ke modul datar di `scripts/` + re-export (pemindai `sync_skill.py` hanya membaca `scripts/*.py`).
5. Story `vertical_arena` tanpa `audio.style` masih memakai skor sinematik (sengaja, agar `eval_06` tidak berubah).

## Langkah berikutnya
1. Dengan izin kreator: `python3 scripts/render_episode.py assets/stories/ep20_the_abyssal_pearl.json --out-dir out --preflight out/ep20_pf.png`, lalu `python3 scripts/run_eval_suite.py`. Lakukan cek forensik 2x close-up (L13) pada pose renang, `catch`, `overthink`, `rocket_up`.
2. Tuning estetika ep20 dari hasil preflight, lalu render MP4 penuh dan dengar mix audio `deep_ocean`.
3. Migrasikan `render_format_a.py` ke arena plugin penuh (pose aksi `climb`/`dig`, staging kamera, 4 lapisan) dan pecah file per tanggung jawab.
4. Lanjutkan modularisasi sesuai urutan di atas, dengan `selftest_studio.py` + `sync_skill.py --check` setelah setiap pemindahan.

## Blok Otomatis
<!-- AUTO-SYNC:START -->
- **Synced Version**: `v17.0.0`
- **Last Sync**: `2026-12-06 05:06 UTC`
- **Scripts Compiled & Wired**: `42` modules (0 orphan modules, 0 absolute paths)
- **Last Sync Note**: v17.0.0: action pose solver + heading-oriented swimmers, arena plugin registry, data-driven timeline, C1 multi-lane camera staging (hero >=12/15/22%), 4-layer arena craft, layered stereo arena audio + stems, style_dna component gate, living_world bubble growth + face avoidance + face-vs-bubble detector, speech_bubbles split, L14-L20
<!-- AUTO-SYNC:END -->
