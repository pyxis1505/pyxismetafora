# Panduan Menambah Tipe Episode & Arena Baru (v17.0.0)

Semua episode masuk lewat satu pintu: `scripts/render_episode.py <story.json>`. Field `"mode"` memilih tipe lewat `MODE_REGISTRY`; untuk `vertical_arena`, field `"arena"` memilih plugin di `scripts/arena_registry.py`.

## 1. Arena baru (mis. `space_dive`, `chain_reaction`, `timelapse_growth`, `choice_maze`)
1. Buat `scripts/arena_<nama>.py` berisi kontrak plugin:
   ```python
   def preflight(story_path, out_png): ...              # contact sheet, tanpa render penuh
   def render(story_path, audio_wav, out_mp4): ...      # MP4 final
   def audit_kinematics(story_path) -> dict: ...        # {"ok": bool, ...} kontinuitas per frame (L02, L08)
   def audit_frames(story_path) -> dict: ...            # {"passed": bool, ...} tinggi hero per shot, safe area, layer
   def audit_timeline_shift(story_path) -> dict: ...    # opsional, sangat disarankan
   ```
2. Daftarkan: `register_arena("space_dive", "arena_space_dive")` di `arena_registry.py`. `validate_arena_plugin("space_dive")` harus mengembalikan `[]`.
3. Tambahkan cerita uji di `assets/eval/` agar `run_eval_suite.py` ikut mengujinya.

## 2. Bahan wajib yang dipakai ulang (jangan menulis ulang)
| Kebutuhan | Modul |
|---|---|
| Karakter & aksesori | `studio_interior_rig.draw_studio_character(..., pose=, medium=)` |
| Gerak aksi (renang, panjat, gali, tarik, pukul, tendang, bawa) | `action_pose_solver.eval_action_pose`, `phase_from_travel`, `register_action_cycle` |
| Kamera multi-lajur | `camera_staging.beats_from_rules` + `bake_track` (C1, close-up bergantian, napas saat hold) |
| Dunia 4 lapisan + cahaya dinamis + partikel kontak | `arena_craft_layers` (`light_cone`, `draw_textured_surface`, event kontak) |
| Optik dunia (paralaks/DoF, prop menempel, safe area) | `world_optics_physics` |
| Musik & SFX arena | `render_audio_engine.build_audio` dengan `audio.style` / `assets/stems/` |
| Komponen visual baru | `style_dna.register_component` (lihat `component_authoring_guide.md`) |

## 3. Aturan umum (tanpa hardcode per episode)
- Semua waktu berasal dari `story.timeline` (+ offset relatif); semua posisi dari lajur/`layout`/W. Tidak ada angka detik atau piksel lepas di kinematika.
- Fase gerak dari jarak tempuh, bukan waktu. Tubuh yang bergerak menghadap arah gerak (`heading_rad`).
- Setiap beat aksi memunculkan interaksi fisik (retak, debu, gelembung, percikan) di titik kontak.
- Tinggi hero per shot: wide ≥ 12%, medium ≥ 15%, close ≥ 22% (`style_dna.BRAND_RULES["hero_height_frac"]`).
- Seed acak deterministik (`zlib.crc32`). Jangan pakai `hash()` atau RNG global.

## 4. Tipe episode baru (di luar arena)
Tambahkan entri di `MODE_REGISTRY` dan cabang renderer di `render_episode.main()` yang mengikuti pola yang sama (preflight, render, audit). Jangan menyentuh `living_world` kecuali lewat parameter opsional yang default-nya identik.
