---
name: pyxismetafora
description: Portable cross-platform 100% pure procedural Cairo vertical 9:16 cinema studio (20-60s+, 60fps MP4, Antigravity/Cloud/Local ready) in classic @pyxislearn Kurzgesagt lineless vector style. Built on v16.7.0 - preserves 100% signature PyxisMetafora DNA (3/4 studio_interior_rig cast, word-pop bubbles, Multi-Scene Living Worlds, Unified Cinema Stage Engine with StageLayout, exact seat-hip coupling, OverlapAuditor, ContrastAuditor, WorldCamera, PropLifecycle, 4-Layer Craft ZERO SVG) enhanced with v16 craft polish (ZERO muddy grain, resolve_brand_font, acting.py keyframe poses, details.py living world touches, cinema_look.py cel-shade rim-light & parallax cuts, 12-principles easing, volumetric beams, doctor.py & validate_story.py), 4-Checkpoint Auto-QA, natural formant speech (-14 LUFS) & Drive covers.
---
# PyxisMetafora v17.0.0

## PROTOKOL PENYIMPANAN (WAJIB, OTOMATIS)
1. **Awal Sesi**: Selalu baca `HANDOFF.md` terlebih dahulu, jalankan `python3 scripts/doctor.py`, dan lanjutkan langsung dari bagian `## Langkah berikutnya`.
2. **Zero Skrip Lepas**: Semua skrip, preset, aset suara/cerita, dan perbaikan HARUS disimpan di dalam folder skill (`scripts/`, `assets/`, `references/`) serta tersambung ke jalur render. Skrip lepas di VM atau folder kerja sementara dianggap hilang.
3. **Checkpoint Berkala**: Setelah setiap langkah berarti (bukan hanya di akhir sesi karena token dapat habis kapan saja), perbarui `HANDOFF.md` (selesai, belum dicek, dan `## Langkah berikutnya` yang konkret).
4. **Pemicu Sinkronisasi Otomatis**: Jika pengguna mengucapkan `"update"`, `"simpan"`, `"sync"`, atau `"ganti sesi"`, jalankan `python3 scripts/sync_skill.py --note "..."` saat itu juga hingga 0 masalah dan serahkan paket `pyxismetafora-vX.Y.Z.zip`.
5. **Satu Pintu Masuk**: `scripts/render_episode.py <story.json>` memilih renderer dari field `"mode"`. Mode utama/default = `"living_world"` (dunia hidup / mini-drama). `"format_a"`, `"format_b"`, dan `"fusion"` adalah plugin setara, BUKAN default.
6. **Pipeline Suara Terbaru Aktif di Default**: Jalur render default wajib memakai pipeline suara & musik terbaru (`musical_lipsync_engine.py` + `music_composer.py`), bukan modul menganggur.
7. **Jujur dalam QA**: Pisahkan dengan tegas antara *"dicek lewat kode"* dan *"benar-benar ditonton/didengar"*. Dilarang mengklaim *"sempurna/100%"* tanpa angka QA mentah (`LUFS -14 ±0.5`, `true peak dBTP`, `black/freeze frames`, `loop MAE < 1.5`).
8. **Portabel Lintas Agen & OS**: Tanpa path absolut, `requirements.txt` versi terkunci, font memiliki fallback otomatis (`resolve_brand_font`), dan fitur opsional (Google Drive, tool khusus agen) gagal secara sopan tanpa mematikan render lokal.

100% portable cross-platform pure procedural Python/Cairo vertical animation studio (`9:16`, `720x1280`, `60 fps`, `96 BPM`, `-14 LUFS`) for **@pyxislearn** — ready for **Antigravity, Cloud VMs, Linux, macOS, or Windows** with zero hardcoded workspace paths (`cse.resolve_studio_paths`). Preserves signature **Kurzgesagt-inspired lineless vector cinema DNA** while eliminating recurring visual, proportion, overlap, contrast, and motion bugs globally via **`scripts/cinema_stage_engine.py`**.


## PANDUAN CEPAT GEMINI / AGEN (HEMAT TOKEN — BACA INI DULU)
1. Baca `HANDOFF.md`, lalu `references/catalog.md` (indeks ±770 item dari 16 pustaka: efek, prop, hewan, lokasi, cast, gerakan kamera, transisi, kendaraan, perabot jalan, alam, makanan, perabot rumah, layar HP/UI, aktivitas harian, foley, skenario kehidupan nyata, plus aksi tubuh, ending, sudut, mikro-gestur, mood, cuaca, palet, gaya audio). **Jangan** membaca skrip besar untuk mencari nama item; cukup katalog. `python3 scripts/catalog.py --list <kind>` juga bisa dipakai.
2. **Mulai dari bank skenario** (`scenario_library.py`, 53 skenario di 14 domain: uang, kerja, kuliah, keluarga, hubungan, kesehatan mental, kesehatan, kebiasaan, kehidupan kota, komunitas, budaya, digital, lingkungan, kisah hangat). `suggest_scenarios(["gaji", "akhir bulan"])` mencari skenario yang cocok, lalu `build_story_skeleton(name, lang="id")` menghasilkan `story.json` lengkap yang sudah lolos validasi. Setelah itu tulis ulang dialognya dengan sentuhan sendiri.
3. Susun/ubah `story.json` dengan field pustaka (`characters.*.preset`, `scene.room`/`scene.world`, `scene.set_props` termasuk figuran beraktivitas, `scene.camera_moves`, `scene.fx_cues`, `scene.ui_cues`, `scene.transition_in.kind`, `foley_cues`). Contoh lengkap yang lolos tes: `assets/eval/eval_08_library_showcase.json`; skema di `references/story_schema.md`.
4. Variasikan antar episode: lokasi, mood, cast, transisi, dan ending berbeda dari 5 episode terakhir (`references/episode_registry.json`); pakai `fx_library.FX_PRESETS_BY_MOOD`, `cast_library.CAST_PAIRINGS`, dan `daily_action_library.suggest_actions` untuk ide cepat.
5. Validasi: `python3 scripts/validate_story.py <story.json>` (nama tak dikenal = error), lalu `--preflight` sebelum render penuh.
6. Butuh elemen yang belum ada? Tambahkan ke pustaka yang sesuai dengan kontrak `LIBRARY` + `list_items()` + `run_selftest()` + `draw()` + `style_dna.register_component` (untuk visual), daftarkan modulnya di `catalog.LIBRARY_MODULES`, lalu `python3 scripts/catalog.py --write`. Jangan menggambar elemen sekali pakai di dalam renderer episode.

## ARSITEKTUR ADAPTIF v17.0.0 (WAJIB — SETIAP TIPE EPISODE, ARENA, ELEMEN & AKSI BARU)
Hal baru tidak boleh ditulis sebagai kode sekali pakai per episode. Daftarkan lewat registri, lalu biarkan detektor yang menjaga gaya:
- **Tipe episode** → `MODE_REGISTRY` (`render_episode.py`). **Arena** `vertical_arena` → `arena_registry.register_arena(name, plugin)` dengan kontrak `preflight / render / audit_kinematics / audit_frames` (`validate_arena_plugin`). Panduan: `references/episode_type_plugin_guide.md`.
- **Komponen visual** (prop, makhluk, efek, HUD) → `@style_dna.register_component(...)`. Audit palet (dipelajari dari `assets/demo_stills/`), lineless, neon, saturasi, dan determinisme dijalankan di `selftest_studio.py`. Angka global (safe area, tinggi hero, batas diam 5 detik, -14 LUFS) dibaca dari `style_dna.BRAND_RULES`. Panduan: `references/component_authoring_guide.md`.
- **Aksi tubuh** (renang, panjat, gali, tarik, pukul, tendang, bawa) → `action_pose_solver` (keyframe sudut sendi + IK 2-ruas, `register_action_cycle`). Rig menerima `pose=` dan `medium="water|air|wall"`; jangan memutar rig berjalan. Fase digerakkan jarak (`phase_from_travel`), dan perenang mengikuti arah gerak (`heading_rad` dari vektor kecepatan).
- **Kamera multi-lajur** → `camera_staging` (beat fokus dari timeline atau `camera_beats`, pegas teredam kritis C1, napas saat hold). Tinggi hero minimal per shot: wide 12%, medium 15%, close 22% (`audit_frame_bboxes`).
- **Dunia arena 4 lapisan** → `arena_craft_layers` (backdrop paralaks, midground bertekstur + `light_cone`, interaction/partikel kontak, foreground DoF). Setiap beat aksi wajib memunculkan event kontak (`audit_interaction_events`).
- **Timeline** sepenuhnya dari `story.json`. Detektor `audit_timeline_shift` memastikan seluruh event ikut bergeser ketika timeline digeser.
- **Audio arena** → `audio_layers` (drum round-robin + humanisasi, bass dengan sidechain, pad detune, reverb, stereo) dengan preset `audio.style` serta stem opsional di `assets/stems/` yang otomatis jatuh ke prosedural. Seed acak harus stabil (`zlib.crc32`), jangan pernah `hash()`.
- **Balon `living_world`** tumbuh mulus dari 1 ke 2 baris (`reveal_smooth`) dan menghindari wajah (`avoid_faces`). Detektor `render_living_world.audit_face_bubble_overlap` dijalankan di selftest dan eval.

## Pillar 0 (v14.5 Polish — Enhance Without Ever Replacing Signature DNA!)
- **100% Classic `@pyxislearn` DNA Protected**: ALWAYS keep our iconic v14.0 3/4 side-profile `studio_interior_rig` cast, `draw_wordpop_bubble` lip-synced mini-drama, and lived-in Multi-Scene Living Worlds (bedrooms, cafés, offices, parks, laundromats, balconies). NEVER swap our signature storytelling style for abstract poster templates or mandatory chest-core overlays unless a specific story calls for it.
- **v16 Craft Upgrades Integrated Cleanly**:
  - **Crisp Visuals & Fonts**: ZERO muddy grain (`grain = 0.0` default in `cinema_vfx_engine.py` & `kurzgesagt_lighting.py`), unified typography via `cse.resolve_brand_font('display'|'watermark')`, and volumetric light beams (`cse.draw_volumetric_beam`).
  - **Richer Acting, Camera & Living Details**: Use `acting.py` (anticipation/overshoot keyframes, breathing, eye-leads-head gaze, native `arm_angles` prop grips), `details.py` (window cat, streetlamps, cars, birds, butterflies), `cinema_look.py` (parallax camera cuts, cel-shading rim-light on the 3/4 rig, smooth zoom/iris transitions), and `cse.get_studio_character_anchors` + 12-principles easing (`ease_anticipation_overshoot`, `ease_spring_settle`, `ease_heavy_drop`, `ease_cinematic_hold`).
  - **v14.12 Complete Production Toolbox**: Use `cse.CameraRig` (fluid zoom/pan/tilt + impact shake + handheld breath + `world_to_screen()` auto-anchored bubbles), 4 Cinema Transitions (`transition_whip_pan`, `transition_iris_wipe`, `transition_rewind_tape`, `transition_warm_light_leak`), 7 Procedural Foley SFX (`sfx_folder_slide_tap`, `sfx_breath_inhale_exhale`, `sfx_rewind_tape`, `sfx_footstep_walk_track`, `sfx_heartbeat_double`, `sfx_phone_vibrate_ping`, `sfx_ui_pop_chime`), `cse.render_clean_cover()`, and `validate_story.check_story_retention_craft()`.
  - **v14.10 Anti-Monotony 5-Second Rhythm & 6-Mood Emotional Prosody**: (a) NEVER hold one visual setup unchanged > 5.0s (`cse.audit_pacing_monotony`) — break wide-shot monotony by rotating between Establishing Wide, Tight Reaction Close-Up, **Macro Object Insert Cutaways** (4-type Macro Cutaway Library: `draw_macro_coffee_ripple_insert`, `draw_macro_clock_tick_insert`, `draw_macro_phone_ping_insert`, `draw_macro_hand_prop_insert`, plus mood-reactive `draw_wordpop_bubble` FX, `mle.synth_emotional_music_bed`, `mle.normalize_broadcast_lufs`, and unified `qa.run_full_episode_audit`), Emotional Color-Temp Shifts, and Synced-Ground Tracking Walks; (b) ALWAYS synthesize dialogue via `mle.synth_emotional_line(..., mood='angry'|'tense'|'sad'|'calm'|'happy'|'question', highlight_words=...)` so pitch contour, syllable speed, word emphasis, and '?' rising inflection genuinely match the character's emotion!
  - **v14.8 Global Fluid Character Motion & Smooth Turns**: NEVER let characters freeze or flip abruptly! Use `cse.solve_fluid_pose` (anticipation + damped overshoot), `cse.solve_fluid_arms` (0.09s forearm drag / overlapping action + talk rhythm), NEVER squash `turn_scale < 1.0` (anti-pancake law: keep `turn_scale=1.0`, express looking away via `eye_dx/head_nod/lean_deg`), ALWAYS pass `cam_x=cam_x` to `cse.draw_perspective_floor_texture` on walking shots (zero frozen floor), NEVER glue screen-space foreground leaves across zoomed/different scenes, NEVER moonwalk (face travel direction), and keep syllable spacing connected (`0.10-0.12s` inside words, zero choppy gaps), and `cse.compute_alive_motion` (organic breathing squash/stretch, active-listening micro-nods, talking head emphasis).
  - **v14.7 Global Zero-Clipping & 6-Plane Z-Order Law**: NEVER let ANY object clip into another! (a) `StageLayout.seat_y` locks to exact seated buttocks/thigh underside (`gy - 42.5 * eff_scale`, ZERO sinking into chairs/beds/benches); (b) draw strictly in 6 depth planes (Far BG -> Room/Overhead Lights above `actor_top_y - 25` -> Behind-Actor Furniture -> Cel-Shaded 3/4 Actors with native `arm_angles` clear of backrests & tabletops -> Foreground Tabletop w/ under-shadow & props -> Corner Foliage + Speaker-Anchored Bubbles `30–200px` above head); (c) verify via `cse.audit_physical_contacts` + 1:1 forensic crops before 60fps render!
  - **v14.6 Cinema & Broadcast Guarantees**: Serene closed-eye arcs (`eyelid >= 0.90`), continuous `acting.track`/`gaze` interpolation (ZERO 1-frame pops), `cinema_look.composite_lit` cel-shade actor separation, Mobile Action Safe Zone (`x: 55-600`, `y: 135-1020`, `qa.draw_mobile_safe_zone_guide`), Muted-Proof visual sound cues, broadcast loudness (`qa.audit_loudness_lufs` `-14 LUFS`), bubble-to-audio sync (`qa.audit_bubble_sync <= 0.55s`), and `loop_mae < 1.5`.
  - **v16.7.0 Unlimited Parametric Breadth**: Rotate freely across **10 Mood Lighting Presets** (`wb.draw_mood_sky`), **6 Weather FX** (`wb.draw_weather_atmosphere` incl. ground rain puddles), **10 Expressive Postures** (`cse.POSTURE_PRESETS`), **Secondary Accessories** (`cse.draw_secondary_accessory`: scarf/backpack/tote_bag), **OTS Framing & World-Space Foreground** (`cse.compute_ots_framing`, `cse.draw_worldspace_foreground` exiting on zoom), **4 BG Life Modes** (`cse.draw_background_life`), **10 Viral Story Structures** (`vs.STORY_STRUCTURES`), and **10 Spatial Ambiences + Screen-X Stereo Pan** (`mle.synth_world_ambience`, `mle.stereo_pan_from_screen_x`) — all extensible with custom scene art!
  - **v14.14 Zero-Template Parametric Adaptation Law**: Physics & zero-clipping are fixed globally, NEVER visual templates! Rotate every episode across **22 parametric architectural variants** (`TREE_STYLES`: oak/pine/cypress/sakura/palm + `seed`; `SEAT_STYLES`: cafe_wood/park_bench/office_swivel/cozy_armchair/bar_stool; `TABLE_STYLES`: cafe_pedestal/office_desk/dining_long/diner_counter; `WINDOW_STYLES`: cafe_grid/arched/office_panorama/round_porthole; `LIGHT_STYLES`: festoon_bulbs/paper_lanterns/modern_pendants/street_globes), always add bespoke story props on top, and run `cse.EpisodeVarietyGuard.audit_against_recent` so Episode N NEVER repeats Episode N-1's look!
  - **v14.13 Global World Architecture Kit & Self-Test**: Use `world_builder.py` reusable zero-clipping primitives (`draw_kurzgesagt_tree`, `draw_overhead_festoon_lanterns`, `draw_flush_chair`, `draw_flush_table`, `draw_living_window`), engine-level Anti-Pancake Guard in `studio_interior_rig.py`, `qa.audit_frame_composition` (edge-slice & bubble-distance guard), and verify any environment in 3s via `python3 scripts/doctor.py && python3 scripts/selftest_studio.py`.

## Pillar 1: Adaptive Pre-Production Shot-List & 4-Layer Zero-Revision Auto-QA (`qa_auditor.py`, `cinema_stage_engine.py`)
0. **Adaptive Shot-List Blueprint (Before Coding a New Episode)**: When starting a brand-new episode (unless the user says *"langsung gas"*), lock a concise 1-screen Shot-List first: *Duration, 3–4 Worlds + Time-of-Day, Shot Recipes, Bespoke HUD, Prop Lifecycle, and Twist/Moral*.
1. **Gate 1 — Audio, Layout, Overlap & Contrast Pre-Audit (`0.01s`)**:
   - `qa.audit_audio_wav`: verify `peak <= -0.4 dBTP` and `dropout_ok == True` (zero dead-air cuts).
   - `StageLayout.audit`: verify character ratio (`22–32%` of 1280px), mobile-safe HUD (`y >= 90px`), and exact seat-hip alignment (`<= 2.5px`).
   - `OverlapAuditor.check`: verify ZERO collisions between faces, notifications, bubbles, overhead icons, HUD, and background props.
   - `ContrastAuditor.audit_pairs`: verify WCAG-style luminance contrast so hero objects/storm clouds/text never blend into dark skies or walls.
2. **Gate 2 — 3-Second 4-Checkpoint Pre-Flight + Optional 15fps Motion Animatic**:
   - Use `cse.build_mandatory_preflight_times` so Gate 2 **ALWAYS** inspects: *(1) Cold-Open Hook*, *(2) Mid-Action Dialogue*, *(3) Transition Midpoint (Whip-Pan/Light-Leak)*, and *(4) End-State / Prop Drop / Closing CTA* via `view_file` (overview + 2x forensic zoom).
   - For complex tracking/multi-character scenes, optionally run `cse.render_motion_animatic` (`360x640 @ 15fps`, `~12–15s`) to verify walking footsteps, pacing, and transitions before the full 60fps master!
3. **Gate 3 — Multi-Core 60fps Master + Final MP4 Auto-Audit**:
   - Use `cse.render_parallel_mp4` (auto-scales CPU workers cleanly across Antigravity/Cloud/Local!) and verify `0 black frames`, `TRUE LOOP MAE < 2.0 / 255`, `flicker_ok == True`, then upload clean cover to Google Drive (`drive:create_file`).

## Pillar 2: Unified Portable Cinema Stage Engine (`scripts/cinema_stage_engine.py` — v14.0 Mandatory!)
4. **Single Source of Truth (`cse.StageLayout`)**:
   - Every scene initializes `st = cse.StageLayout(W, H, gy=..., char_scale=1.65..1.85, build=...)` (character filling **`25–29%`** of `1280px` height — ZERO miniature people in giant rooms!).
   - Lock ALL architecture to `st`: `st.seat_y` (EXACT seated hip contact for beds/benches/chairs), `st.waist_y` (waist-high railings/counters, NEVER chin-high!), `st.nightstand_top_y`, `st.table_top_y`, `st.window_sill_y`, `st.door_top_y` (full-height doors/office glass down to floor baseboard), `st.lamp_top_y`, `st.tree_top_y`.
   - Lock ALL UI to mobile safe zones: `st.hud_y` (`96px`, clear of phone notches), `st.hook_y`, `st.cta_y`, and `st.safe_bubble_y(is_seated=..., overhead_clearance=...)`.
5. **4-Plane Depth Pipeline & Floor-Locked World Space (`cse.WorldCamera`)**:
   - *Plane 1 (`fctx` soft blur)*: Far sky, distant skyline/hills + `vfx.draw_depth_fog_band`.
   - *Plane 2 (`fctx`)*: Midground room walls & windows.
   - *Plane 3 (`sctx` SHARP!)*: ALL hero furniture that characters sit on or interact with + characters + contact shadows + `cse.draw_perspective_floor_texture` (`hardwood`, `office_tile`, `terrace_tile`, `park_grass_edge`) so NO scene has an empty dark floor or blurry furniture!
   - *Plane 4 (`fgctx` + post)*: Foreground framing (`wb.draw_foreground_bokeh_frame`) + `vfx.apply_cinema_vignette`.
   - Use `WorldCamera.world_to_screen_x(wx, cam_x, parallax)` & `WorldCamera.sync_walk_phase(cam_x)` so tracking shots NEVER create frozen-leg gliding statues!
6. **Zero-Prop-Vanish State Machine (`cse.eval_prop_drop`) & 5 Cinema Shot Recipes (`WorldCamera.apply_shot_recipe`)**:
   - NEVER vanish a held prop via `prop_fn=None`! Animate smooth `held -> dropping -> resting` arcs onto beds, tables, or floors via `cse.eval_prop_drop`.
   - Plan a **4-Shot Cinema Variety** per episode using `WorldCamera.apply_shot_recipe`: `push_in_intimate`, `tracking_corridor`, `tension_dutch` (`±1.5°–2.1°`), `catharsis_pullback`, `hero_establishing`, connected via `vfx.composite_whip_pan` and `vfx.composite_light_leak_dissolve`.

## Pillar 3: 100% Pure Procedural Cairo (ZERO SVG!) & Multi-Scene Living Worlds
7. **Pure Procedural 4-Layer Object Craft Law**:
   - **NEVER use `cairosvg` or rasterized SVG sprites!** Draw all worlds and organic bespoke props in 100% pure Cairo (`vfx.draw_4layer_procedural_box` + sculpted Bezier curves: Contact Shadow/AO -> Form Gradient -> Rim Specular -> Procedural Micro-Texture).
   - Rotate across **5 Limitless Creative Realms** (`references/visual_craft_and_detail_guide.md`), **Zero-Recycled-Exterior**, and **Bespoke Scene-Native HUD Rotation**.
8. **Flexible Duration (`30–60s+`), Subtext & Continuity**:
   - Use `40–60s` for multi-scene cinema & multi-act dramas; hook `< 2.0s`; drive depth scale continuously via `wb.compute_perspective_scale`.

## Pillar 4: Character Anatomy, Walk-While-Gesturing Rig & Expressive Dynamics (`studio_interior_rig.py`, `motion_dynamics.py`)
9. **Universal 3/4 Side-Profile & Walk-While-Gesturing**:
   - Rotate across **20 `CAST_PRESETS`**, `build` proportions (`slim`, `average`, `broad`, `tall`, `petite`), crescent form shadows + hair speculars, **11 outfits**, **6 sculpted accessories**, grounded feet, **Walk-While-Gesturing** (ALL standing actions walk cleanly when `walk_phase` & `walk_blend > 0.02`), 2-leg seated posture (`seated=True`), and `+2.6px` glasses eyebrow clearance.
10. **Unified 24-Pose Rigid-Bone Rig**:
    - Constant-bone-length `draw_rigid_arm` unified in `md.ARM_POSE_ANGLES`, vowel-matched mouths (`mle.get_mouth_state`), `md.SecondOrderDynamics`, `md.compute_jump_kinematics`, `md.compute_eye_track`, `md.compute_handoff_pos`, behind-body emotion FX (`sir.draw_jealousy_aura`), and `draw_wordpop_bubble`.

## Pillar 5: Natural Conversational Formant Audio & Spatial Sound Design (`musical_lipsync_engine.py`)
11. **Natural Conversational Formant Speech (`-14 LUFS`, NO Sing-Song Melody!)**:
    - Narrow speaking fundamentals (`f0 ± 7%`) shaped through dual vowel formants (F1/F2), RMS-normalized (`0.24`), `-4.5 dB` dialogue ducking, `apply_room_reverb`, `pan_from_x`, `apply_lowpass_sweep`, scene-bound ambience, and `mle.apply_breath_dip` (zero dead-air cuts). NEVER modulate interior lamps with speech `audio_rms`.

## Pillar 6: Portability & External Repo Boundaries
- **100% Self-Contained Python VM (Antigravity / Cloud / Local)**: `pycairo`, `opencv-python`, `numpy`, `scipy`, `librosa`, `ffmpeg` — zero hardcoded paths, zero desktop GUI dependencies.
- **Companion / Optional Only**: `Manim` (math/curve metaphors), `react-three-rapier`, `mcp-for-blender`.

## Bundled Modules & References
- `scripts/cinema_stage_engine.py` (v14.5 + font resolver, easing, volumetric beam, anchors), `scripts/acting.py`, `scripts/details.py`, `scripts/cinema_look.py`, `scripts/doctor.py`, `scripts/validate_story.py`, `scripts/world_builder.py`, `scripts/motion_dynamics.py`, `scripts/studio_interior_rig.py`, `scripts/cinema_vfx_engine.py`, `scripts/props_and_widgets.py`, `scripts/qa_auditor.py`, `scripts/musical_lipsync_engine.py`, `scripts/kurzgesagt_lighting.py`, `scripts/seo_upload_pack.py`, `scripts/render_format_a.py`, `scripts/render_format_b.py`, `scripts/render_audio_engine.py`, `scripts/build_episode.py`
- `references/visual_craft_and_detail_guide.md`, `references/content_strategist_guide.md`, `references/adaptive_world_and_cast_guide.md`, `references/creative_direction_toolbox.md`, `references/story_schema.md`, `references/qa_checklist.md`


## AUTONOMOUS SELF-CONSISTENT STUDIO PROTOCOL (v16.7.0)
- **Auto-Director (`scripts/auto_director.py`)**: Always start new episodes via `auto_direct_episode(theme, ledger=EpisodeMemoryLedger())` so world settings, trees/furniture, and story structures never repeat the last 4 episodes.
- **Hard Style-DNA Lock**: Preserve 100% classic `@pyxislearn` v14.17+ Kurzgesagt Craft (`char_scale=1.48..1.58`, mandatory `cse.render_lit_actor` rim-light, `grain=0.0`, 4-layer directional shading, embedded city skylines/set dressing, exact `StageLayout.seat_y` zero-clip).
- **World Reality & Single-Timeline Gate**: Run `build_master_timeline()` (max 15.5 chars/sec human reading speed + `compute_active_listening` eye-line + J-cut bridge + dynamic silence drop) and `audit_world_reality()` (zero indoor rain, synced walking floors, mobile safe-zone) BEFORE preflight/render.
- **Auto-Routing & Self-Cleaning**: Always save skill updates to Drive `PyxisLearn Studio/01_Skill_Updates`, episode covers to `02_Episode_Covers`, episode videos to `03_Episode_Videos`, and clean temporary intermediate frames/caches on the VM upon completion.


## RUTHLESS SELF-CRITIQUE & DEMO-STILL BENCHMARK PROTOCOL (MANDATORY ON EVERY PREFLIGHT & QA!)
Whenever inspecting ANY preflight frame, styleframe, or rendered video, you MUST follow this zero-sugarcoating critique loop:
1. **No Praise First — Biggest Problem First**: Do NOT tell the user what looks good first. List what is STILL weak, ranked strictly from the **biggest visual/physical/audio problem first**.
2. **Mandatory Demo-Still Comparison (`assets/demo_stills/gold_benchmark_v1423.png`)**: Always inspect the new frame side-by-side against `assets/demo_stills/gold_benchmark_v1423.png` (and prior approved covers) and report the **3 biggest differences**, with the **exact code/visual change** needed for each.
3. **Hard QA + Honest Weak-Spot Report**: Always display the exact programmatic QA results (`contacts_ok`, `framing_ok`, `reality_ok`, `visual_rich_ok`, `lufs`, `loop_mae`, `black_frames`), immediately followed by an honest assessment of **what still looks weak** so the skill and episode keep improving with zero blind spots.

## ZERO-REPEAT NEW-WORLD CRAFT LAW (v16.7.0 — APPLIES TO EVERY NEW LOCATION!)
Whenever creating or extending ANY indoor room or outdoor world, enforce all 5 rules automatically on the first pass:
1. **Human-Scale `gy`-Relative Anchoring**: Every window sill, whiteboard, clock, menu, counter, shelf, & indoor lantern MUST be anchored to `gy` (human eye/reach level), never floating near the ceiling.
2. **Practical Light Source Required**: Every indoor room MUST include a visible practical light source (ceiling light bar, pendant, banker's lamp, or ceiling baffles) so `audit_visual_richness` passes (`dynamic_range >= 48`, `p90 >= 75`) without dark/flat rooms.
3. **Focal Hierarchy Over Background**: Never place bright white machinery/walls directly behind character faces — keep mid-wall elements in muted dark/mid tones so rim-lit characters pop crisply.
4. **No Bare Walls or Bare Ground**: Upper walls must have context-accurate props (shelves, boards on solid columns — NEVER floating on glass), indoor floors need rugs/runners or reflections, and outdoor edges need boulders/fences/ripples.
5. **No Circular Light Blobs on Screens**: Smartphones and laptops MUST use soft angled trapezoid light cones, never circular bubbles.


## CINEMATIC STORYTELLING DEPTH LAW (v16.7.0 — NO SHALLOW CLICHÉS!)
Every full episode MUST feel like a layered, realistic human short film — never a generic motivational quote:
1. **Specific Real-Life Catalyst**: Ground the conflict in a concrete, relatable situation (e.g., waiting 3 months out of shame to send an apology, hiding burnout behind fake productivity), never abstract advice.
2. **The Hidden Psychological Lie**: Reveal the deeper human motive behind the hesitation (ego disguised as politeness, perfectionism masking fear of rejection).
3. **Counterintuitive Emotional Turn**: The turning point must expose an uncomfortable, honest truth paired with a `0.8–1.2s` **Silence Drop** — never a flat lecture.
4. **Realistic, Imperfect Resolution**: Real life doesn't magically resolve in 1 second; end on an honest human step (sending a messy sincere text, seeing `typing...` appear) rather than an instant fairytale.
5. **Show, Don't Tell via Macro Cutaways**: Use `draw_macro_phone_ping_insert`, `draw_macro_coffee_ripple_insert`, or `draw_macro_clock_tick_insert` to carry emotional subtext visually.

## Pillar 10: v16.7.0 True-Color Channel, Natural v9.4-DNA Voice & 1-to-1 Word-Sync Laws (MANDATORY!)
- **True-Color BGR/RGB Channel Law (ZERO Smurf-Blue Skin!)**:
  - Cairo `FORMAT_ARGB32` stores pixels in **BGRA** order in memory. ALWAYS use `cse.surf_to_bgr(surf, W, H)` when feeding `cse.render_parallel_mp4(..., input_format="bgr")`, and `cse.surf_to_rgb(surf, W, H)` when feeding `cse.render_clean_cover(...)` or PIL images! NEVER pass an RGB buffer to `-pix_fmt bgr24`.
- **Natural Conversational Voice Law (Strict-Parents-vs-Calm-Parents v9.4 DNA)**:
  - ALWAYS synthesize dialogue via `mle.build_synced_dialogue_track(...)` (powered by the upgraded v9.4-DNA `synth_emotional_line` with clamped fractional pitch bend `-0.07..+0.08`, crisp non-overlapping syllables `dur <= step * 0.90`, softer function words, and subtle room reverb). NEVER pass Hz values to `bend` and NEVER hardcode arbitrary bubble durations disconnected from audio!
- **1-to-1 Word-Pop & Lip-Sync Lock Law**:
  - Drive every speech bubble's `reveal_prog` with `mle.get_synced_word_reveal(line_meta, t)` and drive `mouth_open`/`mouth_vowel` directly from `synced["envelopes"]` & `synced["vowels"]`, verified by `qa.audit_dialogue_sync(synced["lines"])`.
- **Clean Cover & Floor Horizon Clip Laws**:
  - ALWAYS render cover frames with `show_dialogue=False, show_cta=False` so no speech bubble ever collides with the cover title card.
  - `cse.draw_perspective_floor_texture` strictly clips to `y >= gy` so floor plank lines never bleed into walls, water, or mountains.

## Pillar 11: v16.7.0 Anti-Boring Visual Metaphor & Dynamic Shot-Cut Law (ZERO Static Talking Heads!)
- **Show, Don't Just Tell (0–3s Visual Hook)**: NEVER open with 2 characters sitting statically in a wide shot! The first 3 seconds MUST display a kinetic, story-specific visual hook or metaphor (e.g., live typing/backspacing draft bar with counter, cracked mask, rising pressure gauge, falling hourglass) paired with crisp micro-SFX.
- **4-Shot Camera Rhythm (ZERO >6s Static Framing)**: Rotate camera framing across every dialogue scene: *(1) Establishing Wide* -> *(2) Medium Focus Pan on Protagonist* -> *(3) Tight Speaker Cut on Emotional Challenge* -> *(4) Tight Reaction Close-Up during Silence Drop* -> *(5) Pull-Back*.
- **Living Visual Metaphors**: Represent inner conflict physically in the world (e.g., floating crossed-out overthinking bubbles that shatter at the realization beat, glowing paper plane carrying the sent message into dawn, living dawn birds).
- **Concrete Story Payoff**: Always close the emotional loop visually (e.g., show the incoming reply on screen before transitioning to the sunrise payoff — NEVER leave the ending as an empty static postcard!).

## Pillar 12: v16.7.0 Physical Craft & Zero-Revision Guard (MANDATORY!)
- **Rain Direction Physics**: Every rain streak's velocity `(-vx, +vy)` MUST match its slant vector `(-dx, +dy)` (NEVER move right while slanting left!).
- **Camera Pan Overscan**: Every room wall, baseboard, and perspective floor draws across `x = -420 .. W + 420` so panning/zooming NEVER exposes sky leaks at screen edges.
- **Natural Character Integration**: `render_lit_actor` uses subtle `glow=0.03, rim=0.52` (ZERO white sticker halo), `wavy_long` hair flows strictly behind the head/shoulder (never wrapping under the chin), and full expression vocabulary (`warm`, `concerned`, `thoughtful`, `serious`, `shocked`) renders expressive curves (never dead `-` lines).
- **Physical Light Layering**: Volumetric window beams draw BEHIND solid foreground tables/characters, and tabletop props (`phone_and_keys`, `draw_bankers_lamp`) render with recognizable 4-layer detail + contact shadows + downward light cones.

- **v16.7.0 Eyeball Clip, Glasses Temple Arm & Desk-Flat Prop Law**: Pupils are strictly clipped inside the sclera with safe radial clamping (zero popped/crossed eyes), glasses ALWAYS render a full temple arm hooking naturally to the ear plus subtle lens tint, and tabletop phones lie flat in foreshortened perspective (never balancing upright on a corner).

- **v16.7.0 Pro Cinema Camera & Continuous Acting Law**: Always drive camera movement with `cse.compute_cinema_camera` + `cse.apply_cinema_camera_layer` (smooth handheld breath drift, subtle Dutch tension tilt, and 2.5D background/foreground parallax), and blend character arms/postures continuously via `cse.interp_arm_angles` with organic vocal-amplitude speech gesturing (ZERO 1-frame pose snaps or dead-tripod shots!).

## Pillar 13: v16.7.0 Composable Pro Animation Studio (Modular, Zero-Bloat Architecture)
- **Composable Infinite Worlds (`world_builder.py`)**: Always use `wb.begin_overscan_room` for custom indoor rooms (already active across all 10 built-in rooms -> ZERO pan edge leaks!) and `wb.draw_layered_clouds` + true warm sunrise `golden_dawn` for outdoor skies.
- **Context-Aware Camera Grammar (`cinema_stage_engine.py`)**: Use `cse.build_close_conversation_camera` (1-track continuous glide pan, zero hard cuts, subtle `0.94x` parallax) specifically when 2 characters converse close together; use `dramatic_cutaway` / `establishing_crane` / `tracking_follow` when scene context calls for it.
- **Optical VFX (`cinema_stage_engine.py`)**: Apply `cse.apply_directional_motion_blur` on fast pans/vehicles and `cse.apply_shallow_dof_blur` on background layers during tight emotional close-ups.
- **Living Background Extras (`world_extras.py`)**: Populate worlds naturally with `we.draw_background_extras` (`walking_pedestrians`, `cafe_patrons`, `cyclist_passby`, `park_jogger`, `commuters_waiting`, `distant_boat_and_birds`).
- **Cinema Music & Micro-Foley (`music_composer.py`)**: Compose expressive felt-piano arpeggios, warm Rhodes chords & bass with `mc.compose_cinema_score` + contextual micro-foley (`sfx_chair_creak`, `sfx_cup_setdown`, `sfx_cloth_rustle`, `sfx_paper_plane_whoosh`).
- **Automated Visual QA Linter (`visual_qa_linter.py`)**: Run `vql.lint_episode_preflight` before every 60fps master render to catch edge leaks, stagnant frames, and dialogue/UI safe-zone violations automatically!

## Pillar 14: v16.7.0 Physical Blocking, Follow-Through Acting & Multi-Format Variety (`blocking_and_formats.py`)
- **Physical Blocking & Follow-Through**: Use `bf.eval_walk_in_to_sit`, `bf.eval_prop_pickup_setdown`, and `bf.eval_follow_through` so characters perform real story actions (walking in, sitting down, picking up/setting down props, delayed scarf/hair/tie inertia).
- **True Back-View OTS Rig**: Pass `back_view=True` to `rig.draw_studio_character` for genuine Over-The-Shoulder framing.
- **Anti-Half-Sliced-Listener Guard**: `cse.build_close_conversation_camera` keeps the listener cleanly framed or cleanly exited—never sliced right down the center of their face.
- **Multi-Format Channel Variety**: Use `bf.render_split_screen_frame` (Split-Screen Contrast), `bf.eval_single_room_timelapse` (Single-Room Time-Lapse), and `bf.eval_seamless_loop_blend` (Seamless Loop Endings) so `@pyxislearn` stays fresh across episodes.

## Pillar 15: v16.7.0 Living Cinema Staging, Wind Physics & Spline Motion (`cinema_staging_and_wind.py`)
- **Spline-Smooth Motion (`csw.SplineMotionTrack`)**: Use SciPy `PchipInterpolator` splines for buttery-smooth camera glides, blocking paths, and head/arm arcs with zero robotic corners.
- **Unified Wind Field Rig (`csw.WindFieldRig` + `csw.draw_wind_ribbons`)**: Drive character hair/scarf sway AND translucent Ghibli/Shinkai wind ribbons from one synchronized wind gust curve.
- **Motivated Staging & Character Business (`csw.draw_rear_horizon_two_shot`, `csw.eval_character_business`)**: Shift from confrontational face-to-face staging during conflict to **Rear Two-Shot / Back-View Horizon Staging** during emotional resolution, enriched with natural Character Business (`coffee_sip`, `rail_lean`, `pocket_hands`, `horizon_glance`, `deep_exhale`) and Stillness Contrast (only one actor moves prominently at a time).
- **Optional FFmpeg Cinema Color Grade (`csw.apply_cinema_color_grade_mp4`)**: Apply subtle `colorbalance` + crisp `unsharp` finishing pass for warm golden highlights and clean vector edges.

- **v16.7.0 Real Natural Voiceover Lip-Sync (`mle.build_real_voice_synced_track`)**: Supports real two-speaker human dialogue WAVs from `text_to_speech:generate_speech`, extracting frame-accurate 60fps RMS lip-sync envelopes and energy-aligned 1-to-1 word-pop reveal timings.

- **v16.7.0 Intimate Acting, Exact Voice-Text Parity & Adaptive Compact Bubbles**:
  - **Exact Script-to-Bubble Parity**: ALWAYS derive bubble display text directly from the exact spoken TTS script (stripping only vocal tags like `<sigh>`, `<short pause>`) so spoken words and screen text match 100% verbatim.
  - **Compact Adaptive Bubbles (`draw_wordpop_bubble`)**: Keep bubbles compact (`max_bubble_w=340..380px`, tight 2-line wrap) and place them flexibly above (`tail_side='bottom'`) OR beside characters (`tail_side='left'|'right'`) to fit scene negative space cleanly.
  - **Heartfelt Micro-Gestures (`csw.eval_comfort_shoulder_touch`)**: Add tender human touches at emotional beats (e.g., resting a comforting hand softly on a friend's shoulder during a Rear Two-Shot Horizon ending).


## v16.7.0 Cinema Transitions, Intimate Bubbles, Emotional Climax & Micro-Gestures
- **Creative Transitions & Seamless Infinite Loops (`scripts/cinema_transitions.py`)**: Never repeat one transition every episode; pick story-matched wipes via `apply_cinema_transition(bgr_a, bgr_b, u, kind=...)`:
  - `"passerby_wipe"` (PyxisLearn-styled foreground character walks close past lens with shallow-DoF + horizontal motion blur, invisibly wiping Scene A -> Scene B or Ending -> Frame 0 for a seamless infinite loop! Styles: `"stroller"`, `"umbrella"`, `"commuter"`).
  - `"leaf_gust"` (`"golden_leaves"`, `"cherry_petals"`, `"memo_slips"`), `"door_wipe"`, `"whip_pan"`, `"paper_plane"`, `"golden_bloom"`, `"eyelid_blink"`.
- **Intimate Lowered Bubble Placement**: Use `csw.compute_intimate_bubble_pos(...)` with compact `max_bubble_w=340..350` and `tail_side='left'|'right'|'bottom'` so bubbles sit warmly close beside/above the character's head, never floating far into the ceiling/sky.
- **Dramatic Climax Ending Push-In + Musical Swell**: Pair `csw.eval_dramatic_ending_push_in(t, ...)` with `mc.compose_cinema_score(..., climax_window=(t0, t1))` (lush warm strings + felt-piano sparkle) and `mc.sfx_passerby_whoosh(...)` on the loop wipe.
- **Generalized Micro-Gesture Repertoire (`csw.eval_micro_gesture`)**: Vary emotional small moments across episodes (`shoulder_touch`, `gentle_head_tilt`, `warm_hand_heart`, `shared_toast_clink`, `deep_relief_exhale`, `silent_nod_empathy`, `phone_or_book_close`) so every episode feels alive and never repetitive.

## v16.7.0 Studio Master Polish (6 Dramatic Endings, 16 Micro-Gestures, Lamppost Pan Wipe & Glassmorphic CTA HUD)
- **6 Dramatic Ending Variations (`csw.eval_dramatic_ending`)**: Vary episode endings across `"intimate_push_in"`, `"grand_pull_back"`, `"horizon_tilt_up"`, `"cinema_letterbox_push"`, `"dutch_settle_resolve"`, and `"breathing_stillness"` paired with 4 music ending styles (`climax_style="string_swell"|"solo_piano_fade"|"warm_chord_resolve"|"heartbeat_to_silence"`).
- **8 Creative Transitions & Seamless Loops (`cinema_transitions.py`)**: Includes `"lamppost_pan_wipe"` (sliding scene pan behind a foreground glowing PyxisLearn lamppost returning cleanly to Frame 0), `"passerby_wipe"`, `"leaf_gust"`, `"door_wipe"`, `"whip_pan"`, `"paper_plane"`, `"golden_bloom"`, `"eyelid_blink"`.
- **16 Organized Micro-Gestures (`csw.eval_micro_gesture`)**: 4 categories (`relational`, `empathy`, `reflection`, `everyday`) so human moments adapt freshly to every episode.
- **Editorial Glassmorphic Ending CTA HUD (`cse.draw_cinema_cta_card`)**: ALWAYS use `cse.draw_cinema_cta_card(...)` with frosted glass gradient, eyebrow tag, and interactive dual pill badges instead of plain rectangular text boxes!

## v16.7.0 World-Space Camera Optics & Physical Logic Law (`scripts/world_optics_physics.py`)
- **NEVER glue foreground objects to screen-space**: All foreground anchors (lampposts, door frames, trees) live in world coordinates and are projected via `wop.project_foreground_object(world_x, W, cam_fx, cam_zoom, depth_parallax)`. As the camera zooms in, foreground objects naturally drift outward toward frame edges, scale slightly larger, and deepen their shallow-DoF blur.
- **Zero-Jump Zoomed Handoff**: When a pan transition begins after a zoom-in, pass the exact projected `start_x`, `blur_sigma`, and `pole_scale` into `transition_lamppost_pan_wipe`.
- **Clean Pre-Transition HUD Fade**: Dissolve ending CTA cards via `wop.eval_hud_pre_transition_fade` BEFORE loop pans start, and composite `@pyxislearn` watermark once on top so it never duplicates during pans.

## v16.7.0 Anti-Same-Structure Law & Dynamic Physical-Metaphor Scenes
- **NEVER repeat the previous episode's scene sequence or staging pattern!** Rotate across structurally distinct scene engines in `render_living_world.py`:
  - `indoor_conversation`, `outdoor_conversation`, `macro_phone_insert`, `rear_horizon_two_shot`
  - `walking_metaphor_track` (tracking walk with synced ground & dynamically growing physical metaphor prop stack)
  - `standing_confrontation` (standing two-shot at station/street with physical prop setdown arc)
  - `light_walk_catharsis` (unburdened free side-walk across coastal cliff/open world with `grand_pull_back`)

## v16.7.0 Living Real-World Crowd & Environmental Realism (`scripts/world_extras.py`)
- **NEVER leave outdoor streets, stations, or public parks empty with only 2 people**: Use `we.draw_living_crowd(...)` to populate the background plane with 3–5 authentic depth-scaled PyxisLearn studio-rig people (`city_crowd`, `station_commuters`, `coastal_strollers`) separated by a subtle atmospheric depth veil so heroes remain unmistakably dominant.
- **Environmental Realism**: Automatically layer `we.draw_passing_commuter_train(...)` on train platforms and `we.draw_rain_puddle_reflections(...)` (wet ground reflections + raindrop ripples) whenever `weather="rain"`.

## v16.7.0 Zero-Slip Stride Kinematics & 3-Plane Perspective Crowd Law
- **Exact Zero-Slip Stride Kinematics (`wop.compute_exact_walk_phase`)**: ALWAYS derive `walk_phase` from `ground_travel_px / (19.0 * eff_scale)` for both hero walkers and every background extra so shoes lock 1:1 to scrolling floor/pavement joints (ZERO skating/treadmill!).
- **Extended Ground-Plane Perspective**: Start floor/sidewalk/promenade textures at `GY - 34` while heroes stand at `GY + 14` and background crowd walks at `GY - 22 .. GY - 8`, guaranteeing every character stands solidly ON the ground plane (NEVER floating above fences or horizons).
- **3-Plane Cinema Depth (`we.draw_foreground_depth_passersby`)**: Layer periodic shallow-DoF blurred foreground passersby in the lower frame ahead of heroes for authentic real-world street/station depth.

## HUKUM ARENA KOMPETISI VERTIKAL & GROUNDED ENVIRONMENT (v16.7.0 — WAJIB GLOBAL)
Berlaku untuk semua mode `format_a` / arena vertikal agar gaya visual selalu 100% PyxisMetafora dan bebas kesalahan fisik/tata letak:
1. **100% DNA Visual PyxisMetafora**: Wajib memakai karakter 3/4 `studio_interior_rig.draw_studio_character`, tipografi `cse.resolve_brand_font('display')` (Quicksand), balon `rig.draw_wordpop_bubble`, kartu CTA kaca frosted, dan `cinema_look.post_grade`. Dilarang menggambar figur bulat/stick datar generik.
2. **Kinematika Asli Sesuai Medium (Bukan Walk Dimiringkan)**: Untuk berenang/menyelam/terbang, wajib set `arm_angles` aktif sesuai gaya gerak, proporsionalkan kemiringan tubuh (`25–30°`), sembunyikan siluet sepatu jalan dengan perlengkapan medium (sirip *flipper*, *harness*, selang regulator), dan *clip* tubuh bawah saat duduk di pelampung/kursi.
3. **Hukum Grounded Props (Zero Floating Props)**: Setiap karang, tanaman, batu, bangkai kapal, jangkar, atau lentera WAJIB menempel pada dasar, tebing, atau pijakan nyata—dilarang meletakkan prop mengambang di ruang air/langit terbuka.
4. **Hukum Jejak Organik (Zero Rectangular Ribbons)**: Jejak lintasan karakter di air/udara harus meruncing sinusoidal secara organik dengan partikel gelembung/angin, bukan balok `ctx.rectangle` kaku.
5. **Konflik Visual & HUD Lengkap**: Tampilkan prop konflik jelas (clipboard + simbol `?`/`ΔP`, penghalang rapat, peringatan `O2 LOW!` berkedip), sertakan penggaris kedalaman/ketinggian (`Depth Ruler`) di preflight maupun render final, dan tampilkan semua pilihan karakter secara setara di kartu CTA tanpa menabrak garis horizon/air.
6. **Gerbang Preflight 6-Panel Wajib**: Sebelum merender MP4 60 fps penuh untuk konsep/arena baru, wajib render dan periksa preflight 6-panel (dengan HUD penuh) dan dapatkan persetujuan visual pengguna terlebih dahulu.

### HUKUM DISIPLIN VISUAL UNIVERSAL (v16.7.0 — BERLAKU UNTUK SEMUA EPISODE & SCENE)
7. **Kunci Prop ke Fungsi Permukaan Solid (`wop.snap_prop_to_surface`)**: Dilarang meletakkan prop (karang, batu, tanaman, lentera, bangkai) dengan koordinat manual tebakan. Semua prop wajib memanggil fungsi permukaan lantai/tebing solid agar tidak pernah tampak mengambang di udara atau air.
8. **Sinkronisasi Sebab-Akibat Pose & Efek (Cause-and-Effect Parity)**: Setiap efek lingkungan (riak air, percikan, debu langkah, cahaya sentuhan) WAJIB cocok secara fisik dengan pose karakter di frame yang sama (misal: riak celupan air hanya muncul jika kaki/tangan karakter benar-benar menjulur menyentuh air).
9. **Genggaman Prop Nyata & Kostum Sesuai Bioma**: Saat karakter memegang/mengangkat objek penting (mutiara, piala, buku, cangkir), atur `arm_angles` agar kedua tangan benar-benar menopang objek itu, bukan sekadar menempelkan objek di atas kepala. Pilih potongan kostum sesuai bioma (misal *turtleneck/wetsuit* di air, bukan tudung hoodie darat).
10. **Batas Aman Bawah (`wop.clamp_zoom_out_bottom_margin`) & Pemisahan Sisi Teks**: Di *zoom-out* atau *wide shot*, kunci karakter terbawah minimal `110 px` di atas tepi bawah agar tidak terpotong atau menabrak watermark. Jika karakter punya simbol pikiran + SFX di frame yang sama, letakkan simbol di satu sisi (kiri) dan SFX di sisi berlawanan (kanan) agar mustahil bertabrakan.

11. **Silent Beat Hanya Membisukan Musik, Bukan SFX Klimaks**: Di mesin audio, `apply_silent_beat` WAJIB dijalankan pada musik/ambience **sebelum** pencampuran cue SFX dramatis (`gasp`, `ting`, `crack`) agar foley di tengah hening tetap terdengar tajam.
12. **Audit Kontinuitas Gerak 1-Frame (`wop.audit_motion_continuity`)**: Setiap skenario arena/dunia wajib bebas *1-frame jump* pada kamera, zoom, posisi karakter, dan rotasi tubuh (`max_pitch_rad <= 0.12`, `max_char_px <= 18.0`, kecuali jendela *whip-pan* yang disengaja), dan diverifikasi otomatis di `selftest_studio.py`.
13. **100% Data-Driven & Preflight Satu Pintu Masuk**: Nama karakter, balon dialog, label SFX, dan teks CTA tidak boleh *hardcoded* di skrip Python—harus dibaca dari `story.json`—dan `scripts/render_episode.py <story.json> --preflight out.png` wajib berfungsi di semua mode utama & plugin.

14. **Isolasi Tipe Episode (Zero Cross-Mode Regression)**: Skill ini mendukung beberapa tipe episode berbeda di bawah satu pintu masuk `scripts/render_episode.py` (memilih dari field `"mode"` di `story.json`):
    - **Tipe 1 — `living_world` (Mini-Drama Reflektif)**: Ep 18 (*The Unsent Draft*), Ep 19 (*The Quiet Tax*) via `render_living_world.py` + `music_composer.py`.
    - **Tipe 2 — `format_a` (Arena Kompetisi Vertikal)**: Ep 20 (*The Abyssal Pearl*) via `render_format_a.py` / `arena_ocean_dive.py` + `render_audio_engine.py` (`arena_pulse` dengan *tension riser*).
    - **Tipe 3 — `parallel_contrast` (alias `format_b` — Kontras Paralel Layar Terbelah)**: via `render_format_b.py`.
    Saat mengembangkan atau merevisi satu tipe episode, DILARANG merusak jalur render atau preset tipe episode lainnya, dan `selftest_studio.py` WAJIB memverifikasi semua tipe lolos bersamaan.
15. **Validasi *Safe Area* 12% Atas & 18% Bawah (`wop.validate_safe_area_box`)**: Setiap kartu CTA/HUD penting wajib berada di rentang `y >= 154 px` dan `y_bot <= 1050 px` pada `720x1280` dan diverifikasi otomatis di `selftest_studio.py` agar tidak tertutup UI Reels/TikTok/Shorts.
16. **Hukum Aksesori Terikat Rig (ZERO Detached Props)**: Semua aksesori yang dikenakan tokoh (kacamata/masker selam, sirip *flipper*, ponsel/prop genggaman) WAJIB dirender di dalam transformasi kepala/kaki/tangan `studio_interior_rig.py` (`glasses="dive_mask"`, `footwear="flippers"`, `prop_fn`) agar tidak pernah meleset saat karakter mencondong atau berputar.
17. **Hukum Glif Aman (`audit_ascii_glyph_safety`) & Gerbang Forensik 2x**: Dilarang memakai karakter Unicode non-Latin (seperti `Δ`) yang menjadi kotak kosong di font brand; sebelum menyerahkan video, wajib periksa **lembar forensik zoom-in 2x** pada karakter/aksesoris serta **frame transisi/klimaks/loop** (bukan hanya thumbnail kecil).
