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
