# PyxisMetafora v12.0 — Pure Procedural Cairo Craft, 4-Layer Object Craft & Multi-Scene Living World Cinema

## 1. 100% Pure Procedural Cairo Coding Law (ZERO SVG Sprites, ZERO AI Bitmaps!)
- **Pure Procedural Code Art Only**: NEVER use `cairosvg`, rasterized SVG sprites, or AI-generated static background images. Every world, architectural prop, furniture piece, sky, and animated character MUST be drawn natively in **100% pure Python/Cairo procedural vector code**.
- **Why Pure Procedural Cairo Wins**: Objects stay infinitely sharp at any camera push-in (`1.0x -> 1.4x`), inherit the exact live ambient lighting and color script of the scene (no "pasted-on sticker" mismatch), and support smooth 60fps micro-animation (curtains swaying, alarm digits ticking, steam curling, reflections rippling, fairy lights twinkling).
- **Bespoke-First (ZERO Template Recycling)**: Built-in helpers are optional building blocks, NEVER mandatory props. Every episode MUST design fresh, story-born architecture, bespoke props, and unique ecosystem details tailored exclusively to that episode's world.

## 2. Multi-Scene Living World Cinema & Anti-Empty-Room Law (v12.0 Mandatory!)
- **NEVER trap a multi-stage story in one empty static room!** Split multi-beat stories across **3–4 distinct handcrafted procedural worlds** (e.g., *Cozy Dawn Bedroom -> Midday Office Corridor -> Golden Sunset Park -> Starlit Balcony Terrace*) with an evolving **Time-of-Day Color Script** (cool morning -> crisp daylight -> warm amber dusk -> deep indigo night).
- **3-Layer Depth Sandwich + Parallax**: Every world MUST compose:
  1. **Far Background (`0.25x` parallax)**: Layered sky gradient, distant skyline/hills/trees/clouds, separated from midground via `vfx.draw_depth_fog_band`.
  2. **Midground Hero Stage (`1.0x` parallax)**: Grounded perspective floor/street/terrace + 4-Layer procedural furniture, architecture, active lighting, and living ambient life (particles, drifting clouds, swaying trees, subtle reflections).
  3. **Foreground Framing (`1.30x` parallax)**: Subtle blurred foreground foliage, railing edge, doorframe, or soft bokeh (`wb.draw_foreground_bokeh_frame`) + optical `vfx.apply_cinema_vignette` so frames feel like cinema rather than a flat empty wall.

## 3. The 4-Layer Object Craft Law (NEVER Draw Flat Basic Shapes!)
Every hero prop, furniture piece, or architectural focal point MUST be drawn in pure Cairo with **4 visual craft layers** (use `vfx.draw_4layer_procedural_box` or bespoke Bezier paths):
1. **Layer 1 — Contact Shadow & Ambient Occlusion**: Soft grounded drop shadow anchoring the object to the floor/table and dark AO crevices where parts join.
2. **Layer 2 — Sculpted Silhouette & Directional Form Gradient**: Multi-curve Bezier geometry showing physical thickness, bevels, and tapered form with clear light-facing vs. shadow-facing color stops (never a flat single-color rectangle/oval).
3. **Layer 3 — Rim / Specular Edge Highlight**: Crisp `1.5–2.5 px` warm or cool key-light rim along the top/lit edge so the silhouette pops cleanly off the background.
4. **Layer 4 — Procedural Micro-Texture & Living Accent**: Wood grain curves, diagonal glass glare, fabric stitching, brushed metal lines, Kurzgesagt halftone dots (`vfx.draw_halftone_dots`), plus 1–2 tactile hero accents (brass knob, glowing LED readout, curling steam, folded corner).

## 4. Cinematic Film Camera & Transition Grammar (`scripts/cinema_vfx_engine.py`)
- **Active Film Camera (`vfx.apply_cinema_camera`)**: Replace static locked-off shots with purposeful film camera moves:
  - *Slow Push-In (`1.00x -> 1.18x`)* during emotional realizations or close-ups.
  - *Smooth Tracking Pan* following a character walking across a corridor, street, or bridge.
  - *Subtle Handheld Breath (`breath_amp=1.2–2.0 px`)* for organic documentary warmth.
  - *Emotional Dutch-Angle Tilt (`±1.5°–2.8°`)* during anxiety, overthinking, or pressure peaks, leveling back to `0°` on calm resolution.
  - *Wide Pull-Back (`1.12x -> 1.00x`)* on the closing catharsis beat.
- **Film Transitions Between Worlds**:
  - **Whip-Pan (`vfx.composite_whip_pan`)**: Snappy directional horizontal motion-blur sweep between energetic day scenes.
  - **Golden Light-Leak Dissolve (`vfx.composite_light_leak_dissolve`)**: Warm anamorphic flare crossfade for emotional time-jumps or dusk-to-night transitions.
  - **Seamless Loop Bridge**: Ensure `t=44.0s` (end) matches `t=0.0s` (start) cleanly (`TRUE LOOP MAE < 2.0 / 255`).

## 5. The 5 Limitless Creative Realms (Infinite Playground)
Rotate freely across **5 distinct visual realms** so `@pyxislearn` never repeats the same mundane room:
1. **Unexpected Real-World**: 2 AM neon laundromat, misty harbor pier, airport lounge, rainy night market, star observatory, antique watchmaker workshop, snowy night train.
2. **Surreal Metaphor Worlds**: Glass stepping-stone bridge appearing only after you step, Giant Library Inside the Mind, Hall of Mirrors, Elevator With No Stop Button, Shrinking Comfort Island.
3. **Scale-Shift Worlds**: Walking across an open giant book, climbing a tower of phone notifications, running inside a colossal hourglass, balancing on giant chess pieces.
4. **Epic Nature & Expedition**: Stormy lighthouse, misty cliffside toward sunrise, autumn forest blooming into spring, tiny boat on a starlit ocean.
5. **Real-to-Metaphor Seamless Morph**: Start in a grounded everyday scene, then dissolve the walls at the emotional turning point into an open surreal/nature metaphor world.

## 6. Adaptive Storytelling Modes & The 4 Unbreakable `@pyxislearn` Brand Anchors
- **Dialogue Drama vs. Visual-First Mode** + **Flexible Formats** (*Multi-Scene Living World Cinema*, *Split-Screen VS*, *Cross-Cut Full-Screen VS*, *Continuous Tracking Shot*).
- **4 Brand Anchors**:
  1. 100% pure procedural lineless Kurzgesagt-inspired Cairo craft + directional rim-light & volumetric beams + ZERO muddy grain (`grain = 0.0`).
  2. Unified brand typography resolved automatically via `kde.resolve_brand_font` (`Quicksand` / `Inter Display` / `Inter` for UI/bubbles/hooks + `Comfortaa` Bold bottom-center `@pyxislearn`).
  3. Natural conversational formant audio (`-14 LUFS`, spatial room reverb, zero dead-air cutouts, scene-bound weather ambience).
  4. True seamless loops (`LOOP MAE < 2.0 / 255`) + resonant, non-preachy human takeaway & micro-CTA.


## 7. v12.2 Universal Human-Scale Architecture, Sharp Stage & Physical Continuity Laws
- **Human-Scale Framing (`wb.compute_human_scale_metrics(char_scale, build)`)**: Size full-screen vertical characters to **`25–29%` of the 1280px frame height** (`char_scale ~ 1.65–1.85`) and lock EVERY room/exterior object to real human proportions:
  - *Exact Seat-Hip Coupling*: Bed mattress top, bench seat, sofa, or chair top MUST sit at `gy - m["seat_h"]` (`52 * eff_scale`) so thighs rest cleanly ON the surface (ZERO sinking through mattresses!).
  - *Waist-High Railings & Tables*: Balcony railings & counters sit at `m["waist_h"]` (`~50%` char height — NEVER chin-high!), nightstands `<= m["seat_h"]`, office glass/doors descend all the way to the floor baseboard (`m["door_h"]`), windows & shelves stay reachable (`m["window_sill_h"]`), and outdoor trees tower at `m["tree_h"]` (`2.35x` char height).
- **Sharp Stage Furniture Law**: ALL hero furniture/structures that characters touch, sit on, or stand beside MUST be drawn on the **SHARP `sctx` (`stage_surf`)**, reserving soft Gaussian blur (`fctx`) strictly for distant skies, hills, skylines, and far walls.
- **Floor-Locked Tracking Motion & Zero Prop Vanish**: When the camera tracks/scrolls a floor, EVERY visible character MUST either walk with synced footsteps facing the direction of travel (`walk_phase` + `walk_blend > 0`, unlocked for ALL gesturing actions in `studio_interior_rig.py`) OR scroll at exact world floor speed (`x_world - scroll_x`) — ZERO gliding statues. Held props NEVER vanish in 1 frame (`prop_fn=None`); rest them on furniture or drop/scatter them physically on the floor.
- **Mobile Safe-Zone UI**: Keep top HUD strictly at `y >= 92..110 px` (clear of mobile status bars/notches) and keep Hooks, Bubbles, and Moral/CTA cards cleanly outside character faces and overhead icons.
