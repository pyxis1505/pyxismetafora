# Adaptive World, Metaphor Engine & Cast Design Guide

Keep the **@pyxislearn Kurzgesagt Cinema Style** constant (lineless vector gradients, OpenCV optical bloom, optical DOF, saturated colored shadows, 60 fps spring-damped motion, `-14 LUFS` spatial foley audio), while making **every episode's concept, environment, characters, and props completely fresh and tailored to the topic and language**.

## 1. Choose 1 of 5 Storytelling Architectures (Never Default to Only Races or Trees)

1. **Parallel Split-Screen Contrast (`split_screen`)**: 2 opposing mindsets/habits evolving across time with a dynamic split ratio (e.g., `50:50 -> 45:55` on climax) and radial ring gauges. Best for: habits, parenting, communication, investing vs. spending, shortcuts vs. patience.
2. **Vertical Arena / Journey (`vertical_arena`)**: 3–5 conceptual characters navigating a vertical world (cliff, mine, tower, ocean vortex, space elevator) + optional comedic bystander. Best for: comparing 4 distinct traits or strategies.
3. **Single-Protagonist System / Transformation (`system_lens`)**: One character + cutaway/X-ray view of an internal system (brain pathways, energy battery, compounding flywheel, emotional glass jar). Best for: neuroscience, focus, burnout, mental models.
4. **Physical Object / Scale Metaphor (`object_metaphor`)**: Visual physics drives the lesson (iceberg tip vs. underwater mass, snowball rolling downhill, domino chain of small habits, fragile glass bridge vs. stone bridge, hourglass). Best for: stoicism, compounding, risk, discipline.
5. **Shared Social Stage (`social_stage`)**: 2+ characters interacting directly in one unified space (parent & child, leader & team, two partners) with live relationship/trust energy visuals. Best for: empathy, leadership, relationships, persuasion.

## 2. Select a Bespoke Biome & Lighting Palette (Match the Topic!)

Never reuse the same hills and soil for unrelated topics:
- **Botanical / Underground** (growth, patience, compounding): Teal-to-navy sky (`#041538 -> #00D4C8`) + deep plum/indigo soil strata + chartreuse sunlit grass (`#BEF264 -> #059669`) + golden roots & songbird.
- **Cosmic / Astral Nebula** (perspective, stoicism, time): Midnight violet (`#09041E -> #3B1266 -> #FF6B9D`) + glowing planetary rings, starfields, floating asteroids, cyan energy trails.
- **Deep Ocean / Stormy Sea** (resilience, anxiety, leadership): Emerald-indigo depths (`#02182B -> #0A5C75 -> #48CAE4`) + layered waves, lighthouse beam, bioluminescent fish/jellyfish.
- **Neon City / Focus Lab** (deep work, career, finance, tech): Slate-indigo dusk (`#0B1026 -> #1E2952 -> #38BDF8`) + glowing geometric skyscrapers, floating notification holograms, warm desk lamp pools.
- **Cozy Warm Interior / Studio** (parenting, studying, relationships): Warm terracotta-plum ambient (`#24112B -> #6E2B4B -> #FFB703`) + window god-rays, floating dust motes, bookshelves, mugs, plants.
- **Ancient Temple / Desert Dunes** (wisdom, clarity, minimalism): Sunset coral-amber (`#1F0D2E -> #B5384B -> #FFD166`) + sweeping dunes, glowing stone monoliths, drifting sand motes.

## 3. Design a Fresh Cast Every Episode

Vary at least 3 traits per character so no two episodes share recycled avatars:
- **Silhouettes**: `compact` (0.94x), `lean` (0.88x), `balanced` (1.00x), `broad` (1.14x), `tall` (0.92x, 1.06y).
- **Costumes & Follow-Through**: sporty cropped jacket + fluttering scarf, gardening apron + pocket, cozy hoodie + drawstrings, tailored blazer + tie, explorer suit + glowing energy pack, lab coat, minimalist robe.
- **Hair & Accessories**: spiky wind-reactive hair, round glasses, headlamp, beanie, cap, bun, bob, visor/helmet.
- **Interactive Props (with Prop Continuity)**: Characters must carry their props logically in and out of scenes—watering can (exact nozzle stream), umbrella (rain-bounce physics), smartphone (face glow + floating hearts), ledger/book, hourglass, compass, coins, barbell, paintbrush, megaphone.

## 4. Language & Cultural Adaptation

- **Default**: Global English (`"lang": "en"`) for international `@pyxislearn` reach unless the user requests Indonesian (`"lang": "id"`) or another language.
- Localize **everything** cleanly to the target language: opening hook, speech bubbles (`<= 24 chars`), timeline/gauge labels, comic SFX, moral line, CTA, and 3 A/B upload titles + description + hashtags.
