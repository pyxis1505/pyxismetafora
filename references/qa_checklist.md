# PyxisMetafora v14.13 — Global Zero-Revision QA Checklist

## Gate 0: Pre-Code Blueprint & Story Craft
- [ ] Run `python3 scripts/doctor.py` on any new machine (verifies deps, brand fonts, and all 20 scripts).
- [ ] Run `validate_story.check_story_retention_craft()` — cold-open hook `< 2.5s`, bubble length `<= 68` chars, no static shot `> 5.2s` (`cse.audit_pacing_monotony`).
- [ ] Plan 4-Shot Cinema Variety using `cse.CameraRig`, 4 Macro Cutaways (`coffee_ripple`, `clock_tick`, `phone_ping`, `hand_prop`), and 4 Cinema Transitions (`whip_pan`, `iris_wipe`, `rewind_tape`, `warm_light_leak`).

## Gate 1: Broadcast Audio & Lip-Sync Pre-Audit
- [ ] Synthesize dialogue via `mle.synth_emotional_line(..., mood='angry'|'tense'|'sad'|'calm'|'happy'|'question')` + `mle.synth_emotional_music_bed` + 7 Foley SFX.
- [ ] Master via `mle.normalize_broadcast_lufs` -> `qa.audit_loudness_lufs` MUST pass `-16.0` to `-12.5 LUFS` (`-14 LUFS` target), `peak <= -0.4 dBTP`, `dropout_ok == True`.
- [ ] Verify `qa.audit_bubble_sync` (`dead_mouth_gap_s <= 0.55s`).

## Gate 2: Forensic Pre-Flight & Zero-Clipping Verification
- [ ] **6-Plane Z-Order & Flush Seating**: Use `wb.draw_flush_chair` (locked to `st.seat_y` thigh underside — ZERO butt sinking!), `wb.draw_flush_table` (under-shadow onto laps), `wb.draw_overhead_festoon_lanterns` (above heads), `wb.draw_kurzgesagt_tree` (multi-crown, NEVER lollipop), `wb.draw_living_window`.
- [ ] **Anti-Pancake & Synced Ground**: `turn_scale == 1.0` (enforced inside `studio_interior_rig.py`), ALWAYS pass `cam_x=cam_x` to `cse.draw_perspective_floor_texture`, NEVER glue screen-space corner leaves, NEVER moonwalk.
- [ ] **Automated Checks**: `cse.audit_physical_contacts` == `True`, `qa.audit_frame_composition` == `True` (zero edge-sliced faces, bubbles `30–200px` above speaker via `CameraRig.world_to_screen`), `qa.draw_mobile_safe_zone_guide` verified via `view_file` + 1:1 forensic crops.

## Gate 3: 60fps Master & Final Delivery
- [ ] Render with `cse.render_parallel_mp4` (`crf=17`, `60 fps`, ZERO muddy grain).
- [ ] `qa.run_full_episode_audit` -> `all_passed == True` (`0` black frames, `loop_mae < 1.5`, `flicker_ok == True`).
- [ ] Generate clean cover via `cse.render_clean_cover` and upload to Google Drive.



## RUTHLESS SELF-CRITIQUE & DEMO-STILL BENCHMARK PROTOCOL (MANDATORY ON EVERY PREFLIGHT & QA!)
Whenever inspecting ANY preflight frame, styleframe, or rendered video, you MUST follow this zero-sugarcoating critique loop:
1. **No Praise First — Biggest Problem First**: Do NOT tell the user what looks good first. List what is STILL weak, ranked strictly from the **biggest visual/physical/audio problem first**.
2. **Mandatory Demo-Still Comparison (`assets/demo_stills/gold_benchmark_v1423.png`)**: Always inspect the new frame side-by-side against `assets/demo_stills/gold_benchmark_v1423.png` (and prior approved covers) and report the **3 biggest differences**, with the **exact code/visual change** needed for each.
3. **Hard QA + Honest Weak-Spot Report**: Always display the exact programmatic QA results (`contacts_ok`, `framing_ok`, `reality_ok`, `visual_rich_ok`, `lufs`, `loop_mae`, `black_frames`), immediately followed by an honest assessment of **what still looks weak** so the skill and episode keep improving with zero blind spots.
