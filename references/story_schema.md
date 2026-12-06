# Story JSON Schema, Natural Acting Poses & Creative Metaphor Bank

## Format A Schema (`"format": "format_a"`)

- `slug`, `format` (`"format_a"`), `arena` (`"cliff_climb"` | `"underground_dig"` | `"sky_tower"`), `lang` (`"en"` default | `"id"`), `watermark` (`"@pyxislearn"`).
- `hook_line1`, `hook_line2`, `cta_line1`, `cta_line2`, `cta_sub`, `climax_sfx`, `crack_sfx`, `crash_sfx`, `goal_label`.
- `characters`: 4 items (`id`, `color`, `dark`, `hair`, `silhouette` in `compact|lean|balanced|broad`, `style` in `band|glasses|headlamp|spiky`, `role` in `sprinter|perfectionist|steady|ego`, `bubbles`: `[{beat, dur, text}]`).
- `bystander`: `{name, arrive_bubble, chill_bubble}`.
- `upload`: `{title, description, hashtags, category}`.

## Format B Pro Schema (`"format": "format_b"`)

- `slug`, `format` (`"format_b"`), `lang`, `watermark`, `duration_sec` (24–30s).
- `hook_title`, `moral_line`, `cta_text`.
- `top_panel` & `bottom_panel`: `{label, accent_color, metric_label, start_score, end_score, char_color, char_dark, style, scenes: [{t0, t1, clock, mood, pose, bubble}]}`.

### Natural Character Acting Poses & Expressions (`kurzgesagt_lighting.py`)
- **Poses**: `idle`, `angry`, `selfie`, `tape`, `plant`, `water`, `brace`, `recoil`, `defeat`, `exhausted`, `crouch`, `celebrate`.
- **Expressions**: `focused`, `happy`, `smug`, `determined`, `worried`, `shock`, `defeat`, `angry`.
- Every character automatically includes breathing torso squash-and-stretch, natural double-blinks, gaze-tracking pupils, dynamic eyebrows, glowing explorer energy capsule pack, and saturated colored floor shadows.

## Creative Metaphor Bank (Race & Non-Race)

1. **Invisible Roots (`format_b` / Kurzgesagt Pro)**: `SHORTCUTS` (taping a fake tree, chasing likes, snapping in storm) vs. `PATIENCE` (watering an invisible seed, growing glowing golden roots, blooming on Day 365).
2. **Compound Interest (`underground_dig`)**: `IMPULSE`, `OVERTHINKER`, `COMPOUNDER`, `FLEXER` + bystander `DAVE`.
3. **Learning a New Skill (`sky_tower`)**: `TUTORIAL HELL`, `CRAMMER`, `DAILY BUILDER`, `SHOW-OFF`.
4. **Reacting vs. Responding (`format_b`)**: 3-second pause emotional intelligence contrast with live `PEACE` radial ring gauge.
5. **Parenting Styles (`format_b`)**: `STRICT` vs. `CALM` across 8:00 AM–9:00 PM with live `TRUST` gauge.
6. **Focus & Attention (`cliff_climb`)**: `MULTITASK`, `DOOMSCROLL`, `DEEP WORK`, `BURNOUT`.
7. **Decision Making (`format_b`)**: `OVERTHINKING` vs. `ITERATING` over 30 days with live `PROGRESS` gauge.
8. **Relationships (`format_b`)**: `KEEPING SCORE` vs. `TEAMWORK` with live `BOND` gauge.

## v17.0.0 — Field Pustaka (opsional, mode `living_world`)
Semua nama ada di `references/catalog.md`. Field yang tidak diisi = hasil render identik dengan sebelumnya. Contoh lengkap yang lolos tes: `assets/eval/eval_08_library_showcase.json`.

```json
{
  "characters": {
    "left":  {"id": "aria", "preset": "cast.anxious_planner"},
    "right": {"id": "kai",  "preset": "cast.calm_mentor"}
  },
  "scenes": [{
    "type": "indoor_conversation", "t0": 0, "t1": 25,
    "room": "cozy_bookstore", "mood": "moonlit_silver", "weather": "rain", "angle": "eye_level",
    "set_props": [
      {"name": "prop.potted_monstera", "x": 92, "y": 965, "scale": 0.9},
      {"name": "creature.cat_sitting", "x": 600, "y": 965, "scale": 0.7, "facing": -1}
    ],
    "camera_moves": [
      {"name": "slow_push_in", "t0": 2.0, "dur": 6.0},
      {"name": "handheld_breath", "t0": 0.0, "dur": 25.0}
    ],
    "fx_cues": [
      {"name": "floating_dust_motes", "t0": 0.0, "dur": 25.0, "x": 360, "y": 520},
      {"name": "idea_bulb_glow", "t0": 18.0, "dur": 1.6, "x": 230, "y": 560}
    ]
  }, {
    "type": "rear_horizon_two_shot", "t0": 31.05, "t1": 46,
    "world": "beach_sunset_pier",
    "transition_in": {"kind": "soft_radial_wipe", "dur": 0.6}
  }]
}
```
| Field | Isi | Sumber |
|---|---|---|
| `characters.*.preset` | nama CAST_BIBLE atau `cast.<nama>` | `auto_director.py`, `cast_library.py` |
| `scene.room` / `scene.world` | interior / eksterior bawaan atau lokasi baru | `world_builder.py`, `location_library.py` |
| `scene.set_props` | benda dunia di belakang karakter, titik kontak lantai di (x, y): `prop.*`, `creature.*`, `vehicle.*`, `street.*`, `nature.*`, `food.*`, `furniture.*`. Figuran beraktivitas: `{"name": "cast.mom_busy", "action": "sweep_floor", "x": 620, "y": 965, "scale": 0.45}` | pustaka masing-masing, `daily_action_library.py` |
| `scene.camera_moves` | gerakan kamera yang bisa ditumpuk; berlaku ke seluruh frame, zoom dijaga ≥ 1 | `camera_moves.py` |
| `scene.fx_cues` | efek terjadwal di koordinat layar 720×1280 | `fx_library.py` |
| `scene.ui_cues` | layar HP, notifikasi, chat, saldo, teks kinetik di koordinat layar; `text` / `items` berisi datanya, contoh `{"name": "ui.chat_thread", "t0": 4, "dur": 4, "x": 360, "y": 640, "items": [{"from": "them", "text": "Udah makan?"}]}` | `ui_widget_library.py` |
| `foley_cues` (level atas) | suara harian: `{"name": "foley.rain_on_roof_tin", "t": 0, "dur": 20, "gain": 0.8, "pan": -0.2}`; dicampur sebelum normalisasi -14 LUFS, `gain` sampai ±2 untuk suara yang perlu menonjol | `foley_library.py` |
| `scene.transition_in.kind` | transisi bawaan atau baru | `cinema_transitions.py`, `transition_library.py` |

Selalu jalankan `python3 scripts/validate_story.py <story.json>`, yang menolak nama yang tidak ada di katalog.

Cara tercepat memulai: `scenario_library.build_story_skeleton("scenario.<nama>", lang="id")` menghasilkan story lengkap (cast, lokasi, props, figuran, efek, UI, kamera, transisi, foley, dialog 6–7 baris, CTA, upload) yang sudah lolos validasi.
