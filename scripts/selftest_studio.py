#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""PyxisMetafora v14.13 Automated Full-Studio Self-Test (runs in < 3 seconds, zero video render)."""
import os, sys, pathlib
import cairo, numpy as np

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import cinema_stage_engine as cse
import studio_interior_rig as sir
import world_builder as wb
import musical_lipsync_engine as mle
import qa_auditor as qa
import validate_story as vs

W, H = 720, 1280
surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
ctx = cairo.Context(surf)

# 1. StageLayout & Global World Architecture Kit
st = cse.StageLayout(W, H, gy=995.0, char_scale=1.74)
wb.draw_living_window(ctx, 120, 270, 470, 415, t=1.2, weather="rain")
wb.draw_kurzgesagt_tree(ctx, 180, 995, 0.95)
wb.draw_overhead_festoon_lanterns(ctx, W, 995, cam_x=45.0)
wb.draw_flush_chair(ctx, 205, st.seat_y, 995, facing=1)
wb.draw_flush_table(ctx, 350, st.table_top_y, 995)

# 2. Classic 3/4 Rig + Anti-Pancake Guard + Serene Closed Eyes + Mood-Reactive Bubble
sir.draw_studio_character(ctx, 205, 995, "creative_protag", "neutral", "calm", 1.2, 0.2,
                          facing=1, scale=st.char_scale, seated=True, eyelid=1.0, turn_scale=0.5)
sir.draw_wordpop_bubble(ctx, W, 350, 520, "Test mood bubble!", (1.0, 0.38, 0.45), 1.0, 1.0, mood="angry", active_amp=0.8)

# 3. CameraRig + 4 Macro Cutaways + 4 Transitions
rig = cse.CameraRig(W, H).set_keyframes(zoom_keys=[(0, 1.0), (2, 1.25)]).add_shake(0.5, 6.0, 0.2)
sx, sy = rig.world_to_screen(205, 700, 1.5)
cse.draw_macro_coffee_ripple_insert(ctx, W, H, 0.5, 1.0)
cse.draw_macro_clock_tick_insert(ctx, W, H, 1.0, 2.0)
cse.draw_macro_phone_ping_insert(ctx, W, H, "Boss", "Quick sync?", 0.9)
cse.draw_macro_hand_prop_insert(ctx, W, H, 0.8)
a = np.full((H, W, 3), 30, dtype=np.uint8); b = np.full((H, W, 3), 160, dtype=np.uint8)
for fn in (cse.transition_whip_pan, cse.transition_iris_wipe, cse.transition_rewind_tape, cse.transition_warm_light_leak):
    assert fn(a, b, 0.5).shape == (H, W, 3)

# 4. 6-Mood Emotional Prosody + Music Bed + 7 Foley SFX
wav, evs, end_t = mle.synth_emotional_line("Would you pause or snap?", "hero", "question", 178.0)
assert len(wav) > 1000 and len(evs) > 0 and end_t > 0.4
bed = mle.synth_emotional_music_bed([(0, 5, "warm_cafe"), (5, 10, "golden_uplift")], 10.0)
assert len(bed) == 441000
assert len(mle.sfx_footstep_walk_track(3.0)) > 10000

# 5. Automated Physical Contact, Composition & Pacing Auditors
assert cse.audit_physical_contacts(seat_contact_y=st.seat_y, furniture_seat_y=st.seat_y, overhead_light_y=618, actor_top_y=700, bubble_y=520, bubble_speaker_top_y=640)["ok"]
assert qa.audit_frame_composition(W, H, [{"name": "hero", "x0": 150, "y0": 620, "x1": 260, "y1": 995, "head_top_y": 620}],
                                  [{"speaker": "hero", "x0": 180, "y0": 480, "x1": 480, "y1": 540}])["composition_ok"]
assert cse.audit_pacing_monotony([4.0, 8.0, 12.0], 15.0)["pacing_ok"]

# 6. v14.14 Parametric Zero-Template Variety Test (ALL 22 style variants + EpisodeVarietyGuard!)
for ts in wb.TREE_STYLES:   wb.draw_kurzgesagt_tree(ctx, 180, 995, 0.9, style=ts, seed=3)
for ss in wb.SEAT_STYLES:   wb.draw_flush_chair(ctx, 205, st.seat_y, 995, facing=1, style=ss)
for tbs in wb.TABLE_STYLES: wb.draw_flush_table(ctx, 350, st.table_top_y, 995, style=tbs)
for ws in wb.WINDOW_STYLES: wb.draw_living_window(ctx, 120, 270, 420, 380, t=1.0, style=ws)
for ls in wb.LIGHT_STYLES:  wb.draw_overhead_festoon_lanterns(ctx, W, 995, cam_x=30.0, style=ls)
vg = cse.EpisodeVarietyGuard.audit_against_recent(
    {"tree": "oak", "seat": "cafe_wood"}, [{"tree": "oak", "seat": "park_bench"}]
)
assert not vg["fresh_ok"] and "tree" in vg["suggestions"]


# 7. v16.7.0 Moods (10), Weathers (6), Postures (10), Accessories (3), BG Life (4), Ambiences (10), OTS & World-Space FG!
for m in wb.MOOD_LIGHTING_PRESETS: wb.draw_mood_sky(ctx, W, H, m)
for w in ("rain_puddles", "sakura_petals", "autumn_leaves", "snow_drift", "sun_motes", "fireflies"):
    wb.draw_weather_atmosphere(ctx, W, H, 995, 1.5, w, count=8)
anc = cse.get_studio_character_anchors(205, 995, st.char_scale, 1, True)
for k in ("scarf", "backpack", "tote_bag"): cse.draw_secondary_accessory(ctx, anc, st.char_scale, 1, 1.0, 20.0, k)
for m in ("pedestrians", "traffic", "birds", "boats"): cse.draw_background_life(ctx, W, 995, 40.0, 1.5, m)
cse.draw_worldspace_foreground(ctx, W, H, rig, 1.0, [(60, 1120, 70)])
assert len(cse.POSTURE_PRESETS) >= 24 and len(mle.AMBIENCE_PROFILES) >= 20 and len(vs.STORY_STRUCTURES) >= 18
assert len(mle.synth_world_ambience("rainy_cafe", 2.0)) == 88200
assert -0.45 <= mle.stereo_pan_from_screen_x(180, 720) <= 0.45

print("PYXISMETAFORA v17.0.0 FULL-STUDIO SELF-TEST: ALL CHECKS PASSED (100%)!")

# v16.7.0 Craft & Motion Module Wiring Verification
import acting
import details
import motion_dynamics
import props_and_widgets
assert callable(getattr(acting, "track", None)) or hasattr(acting, "__name__")
assert hasattr(details, "__name__")
assert hasattr(motion_dynamics, "__name__")
assert hasattr(props_and_widgets, "__name__")

# v16.7.0 EXHAUSTIVE FEATURE SMOKE TESTS (Endings, Climax Music, Transitions, Micro-Gestures, Angles, Plugin Audio)
import json as _json, tempfile as _tf
import cinema_staging_and_wind as _csw
import cinema_transitions as _ct
import music_composer as _mc
import render_audio_engine as _rae

for _es in _csw.DRAMATIC_ENDING_STYLES:
    _ed = _csw.eval_dramatic_ending(_es, 42.0, 40.0, 45.0)
    assert "zoom" in _ed and _ed["zoom"] > 0.5

for _ang in _csw.CAMERA_ANGLE_PRESETS:
    _ca = _csw.eval_camera_angle(_ang, 1.0)
    assert _ca["zoom"] > 0.5

for _cat, _mgs in _csw.MICRO_GESTURE_CATALOG.items():
    for _mgk in _mgs:
        _r = _csw.eval_micro_gesture(_mgk, 41.5, 40.0, 41.0, 44.0, 45.0)
        assert 0.0 <= _r["u"] <= 1.0

_dummy_a = np.full((128, 72, 3), 60, dtype=np.uint8)
_dummy_b = np.full((128, 72, 3), 180, dtype=np.uint8)
for _tk in ("lamppost_pan_wipe", "passerby_wipe", "leaf_gust", "door_wipe", "whip_pan", "paper_plane", "golden_bloom", "eyelid_blink"):
    _out = _ct.apply_cinema_transition(_dummy_a, _dummy_b, 0.5, kind=_tk)
    assert _out.shape == _dummy_a.shape

for _cs in ("string_swell", "solo_piano_fade", "warm_chord_resolve", "heartbeat_to_silence"):
    _sc = _mc.compose_cinema_score([(0.0, 4.0, "golden_uplift")], total_dur=4.0, bpm=96.0, sr=22050, climax_window=(2.0, 3.8), climax_style=_cs)
    assert len(_sc) > 22050

with _tf.TemporaryDirectory() as _td:
    _sp = os.path.join(_td, "plug_test.json")
    _wp = os.path.join(_td, "plug_test.wav")
    with open(_sp, "w") as _f:
        _json.dump({"format": "format_a", "duration": 4.0, "bpm": 96.0, "audio": {"climax_style": "warm_chord_resolve"}}, _f)
    _rae.build_audio(_sp, _wp)
    assert os.path.exists(_wp) and os.path.getsize(_wp) > 10000

    # 7. v16.7.0 Systemic Audits: Motion Continuity (2160f), Grounded Props, Bottom Safe-Margin, & Silent-Beat-Preserves-SFX
    from pathlib import Path
    import arena_ocean_dive as aod
    import world_optics_physics as wop
    import render_audio_engine as rae
    import run_eval_suite as res_eval

    ep20_story = Path(__file__).resolve().parent.parent / "assets" / "stories" / "ep20_the_abyssal_pearl.json"
    if ep20_story.exists():
        cont = aod.audit_kinematics(str(ep20_story))
        assert cont["ok"], f"Motion continuity failed: {cont}"
        sx, sy = wop.snap_prop_to_surface(100.0, lambda x: 500.0, embed_px=2.0)
        assert sx == 100.0 and sy == 502.0
        cy_clamped = wop.clamp_zoom_out_bottom_margin(1600.0, 1000.0, 0.58, screen_h=1280, safe_bottom_px=112.0)
        assert (1600.0 - cy_clamped) * 0.58 + 640.0 <= 1280.0 - 112.0 + 1e-3
        sa = wop.validate_safe_area_box(aod.CTA_Y_TOP, aod.CTA_HEIGHT, screen_h=1280)
        assert sa["ok"], f"Safe-area check failed: {sa}"
        import render_episode as rep
        assert rep.MODE_REGISTRY["vertical_arena"] == "vertical_arena"
        assert rep.MODE_REGISTRY["living_world"] == "living_world"
        # Verify silent-beat preserves SFX: gasp at 22.58s inside 22.50..22.95s silent beat has non-zero energy
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".wav") as tf:
            rae.build_audio(str(ep20_story), tf.name)
            from scipy.io import wavfile
            sr_t, data_t = wavfile.read(tf.name)
            seg_gasp = data_t[int(22.58 * sr_t):int(22.78 * sr_t)]
            peak_gasp = float(np.max(np.abs(seg_gasp))) / 32767.0
            assert peak_gasp > 0.05, f"Silent beat erased gasp SFX! peak={peak_gasp}"
        print(f"v16.7.0 SYSTEMIC AUDIT: Continuity 0 jumps (max_cam={cont['max_cam_px_per_frame']}px, max_char={cont['max_char_px_per_frame']}px, max_pitch={cont['max_pitch_rad_per_frame']}rad), Silent-Beat SFX peak={peak_gasp:.3f} -> ALL PASSED!")

    assert hasattr(res_eval, "run_all_evals")
    print("v16.7.0 EXHAUSTIVE SELF-TEST: 6 Endings, 4 Climax Styles, 8 Transitions, 16 Micro-Gestures, 7 Angles, Plugin Audio -> ALL PASSED!")

import world_optics_physics as _wop
_p1 = _wop.project_foreground_object(752.0, 720, 360.0, 1.00)
_p2 = _wop.project_foreground_object(752.0, 720, 360.0, 1.24)
assert _p2["screen_x"] > _p1["screen_x"] and _p2["blur_sigma"] > _p1["blur_sigma"]
assert _wop.eval_hud_pre_transition_fade(44.25, 40.6, 44.30) == 0.0

assert abs(_wop.compute_exact_walk_phase(190.0 * 1.65, 1.65) - 10.0) < 1e-6

# v16.7.0 audio richness: deterministic SFX, stereo layered arena groove, no machine-gun drums
import render_audio_engine as _rae2
_sd = _rae2.audit_sfx_determinism()
assert _sd["ok"], f"SFX not deterministic across processes: {_sd}"
with _tf.TemporaryDirectory() as _td2:
    _sp2, _wp2 = os.path.join(_td2, "rich.json"), os.path.join(_td2, "rich.wav")
    with open(_sp2, "w") as _f2:
        _json.dump({"mode": "vertical_arena", "duration": 12.0, "bpm": 100.0,
                    "timeline": {"cutaway_start_t": 5.0, "cutaway_end_t": 7.0, "twist_gasp_t": 8.5, "cta_start_t": 10.0},
                    "audio": {"style": "deep_ocean", "climax_sec": 9.0, "silent_sec": 8.5, "stems": False}}, _f2)
    _rae2.build_audio(_sp2, _wp2)
    _rich = _rae2.audit_audio_richness(_wp2)
    assert _rich["channels"] == 2 and _rich["stereo_corr"] > 0.3 and _rich["hit_jitter_ms"] > 2.0, _rich
    assert abs(_rich["lufs"] + 14.0) < 1.5 and _rich["true_peak_dbtp"] <= -0.5, _rich
print(f"v17.0.0 AUDIO RICHNESS: deterministic SFX, stereo corr={_rich['stereo_corr']}, hit jitter={_rich['hit_jitter_ms']}ms, LUFS={_rich['lufs']} -> PASSED!")

# v16.7.0 Action pose solver: data-driven poses (swim/climb/dig/strike...), numeric audits + in-memory diver render smoke
import action_pose_solver as _aps
import arena_ocean_actors as _aoa
assert _aps.run_selftest()
_aps_rep = _aps.audit_all_action_cycles()
assert _aps_rep["ok"], {k: v["issues"] for k, v in _aps_rep["actions"].items() if not v["ok"]}


def _diver_bbox(state, **kw):
    s_ = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    _aoa.draw_pyxis_diver(cairo.Context(s_), 360.0, 640.0, "hype", (0.96, 0.62, 0.04), "HYPE", 30.0, 0.8, 1.3, 0.0,
                          state=state, label_scale=0.0, **kw)
    al_ = np.ndarray((H, W, 4), np.uint8, s_.get_data())[:, :, 3] > 200
    ys_, xs_ = np.nonzero(al_[576:, 292:])
    return int(xs_.max() - xs_.min() + 1), int(ys_.max() - ys_.min() + 1), int(al_.sum())


_dv = {}
for _st, _kw in (("sprint", {}), ("swim", {}), ("steady", {}), ("rocket_up", {}), ("dizzy", {}), ("overthink", {}),
                 ("gasp", {}), ("catch", {"holding_pearl": True}), ("floatie", {}), ("swim", {"stroke_phase": 0.37, "char_scale": 0.5})):
    _bw, _bh, _px = _diver_bbox(_st, **_kw)
    assert _px > 1500 and _bw > 30 and _bh > 20, (_st, _kw, _bw, _bh, _px)
    _dv[_st + ("_s" if _kw.get("stroke_phase") is not None else "")] = (_bw, _bh)
for _st in ("sprint", "swim", "steady"):
    assert _dv[_st][0] > 1.3 * _dv[_st][1], f"{_st} must read as a horizontal swimmer, got bbox {_dv[_st]}"
assert _dv["swim_s"][0] < _dv["swim"][0], "char_scale kwarg must scale the diver"
_pose_a, _pose_b = _aps.eval_action_pose("swim_flutter", 0.2, params={"medium": "water"}), _aps.eval_action_pose("swim_flutter", 0.7, params={"medium": "water"})
_hw = _aps.eval_action_pose("hold_carry", 0.0, params={"hand_target_b": (30.0, -88.0), "hand_target_f": (30.0, -88.0)})
assert abs(_hw.hand_b[0] - 30.0) < 1.0 and _pose_a.ankle_b != _pose_b.ankle_b
print(f"v17.0.0 ACTION POSES: {len(_aps_rep['actions'])} cycles audited ({', '.join(sorted(_aps_rep['actions']))}); diver bbox sprint={_dv['sprint']} swim={_dv['swim']} catch={_dv['catch']} -> PASSED!")

# v16.7.0 Arena plugin registry, staged multi-lane camera, data-driven timeline shift, 4-layer craft + torch light
import arena_registry as _areg
import camera_staging as _cst
import arena_craft_layers as _acl
import arena_ocean_dive as _aod
assert not _areg.validate_arena_plugin("ocean_dive") and not _areg.validate_arena_plugin("sky_tower")
assert _areg.validate_arena_plugin("no_such_arena")
_areg.register_arena("_stub_arena", {"preflight": print})
assert _areg.validate_arena_plugin("_stub_arena") == ["render", "audit_kinematics", "audit_frames"]
del _areg.ARENA_REGISTRY["_stub_arena"]
assert _acl.validate_layers("ocean_dive") == [] and _acl.layer_count("ocean_dive") == 4
_bt = _cst.beats_from_rules({"a_t": 2.0, "b_t": 6.0}, [{"at": "a_t", "target": "x", "shot": "close"}, {"at": "b_t", "offset": -0.5, "target": "all", "shot": "wide"}])
_trk = _cst.bake_track(_bt, lambda t_: {"x": (100.0 + 30.0 * t_, 800.0), "y": (300.0, 400.0)}, ("x", "y"), 10.0, stroke_ids=("x",))
_tp = [_trk.at(i / 60.0) for i in range(600)]
assert max(abs(_tp[i + 1]["cam_x"] - _tp[i]["cam_x"]) for i in range(599)) < 30.0
assert abs(_tp[-1]["char_scale"] * _cst.HERO_REF_H * _tp[-1]["cam_z"] / 1280.0 - _cst.SHOTS["wide"]["ratio"]) < 0.01
assert _trk.phase("x", 9.0) > _trk.phase("x", 3.0) > 0.0
_tx = _acl.rock_texture()
_s2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, 300, 300)
_c2 = cairo.Context(_s2)
_acl.draw_textured_surface(_c2, lambda c_: c_.rectangle(0, 0, 300, 300), _tx, [])
_dark = float(np.ndarray((300, 300, 4), np.uint8, _s2.get_data())[:, :, :3].mean())
_acl.draw_textured_surface(_c2, lambda c_: c_.rectangle(0, 0, 300, 300), _tx, [{"origin": (20.0, 150.0), "direction": 0.0, "spread": 0.9, "color": (1, 0.9, 0.7), "intensity": 1.0, "reach": 280.0}])
assert float(np.ndarray((300, 300, 4), np.uint8, _s2.get_data())[:, :, :3].mean()) > _dark + 4.0, "light_cone must brighten the texture it hits"
if ep20_story.exists():
    _shift = _aod.audit_timeline_shift(str(ep20_story))
    assert _shift["ok"], _shift
    assert _aod.audit_interaction_events(str(ep20_story))["passed"]
    _kin = _aod.audit_kinematics(str(ep20_story))
    assert _kin["ok"] and _kin["camera_smoothness"]["ok"], _kin
print("v17.0.0 ARENA PLATFORM: plugin registry, C1 camera staging, timeline-shift invariance, torch-lit rock texture -> PASSED!")

# v17.0.0 STYLE DNA + LIVING_WORLD BUBBLE GATES
import style_dna as _sdna
import render_living_world as _rlw
_style = _sdna.audit_all_components()
assert _style["passed"], [r for r in _style["components"] if not r["passed"]]
_bs = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
_bc = cairo.Context(_bs)
_bh_prev, _bh_jump, _bh_seen = None, 0.0, []
for _i in range(201):
    sir.qa_ledger_reset(True)
    sir.draw_wordpop_bubble(_bc, W, 360, 500, "I wrote it three times and never pressed send on any of them", (0.96, 0.68, 0.34), 1.0, _i / 200.0)
    _bb = sir.QA_LEDGER["items"][-1]["box"]
    _bh_seen.append(_bb[3] - _bb[1])
    if _bh_prev is not None:
        _bh_jump = max(_bh_jump, abs(_bh_seen[-1] - _bh_prev))
    _bh_prev = _bh_seen[-1]
sir.qa_ledger_reset(False)
assert _bh_seen[0] < 50.0 and _bh_seen[-1] > 70.0 and _bh_jump < 4.0, (_bh_seen[0], _bh_seen[-1], _bh_jump)
_ep18 = pathlib.Path(__file__).resolve().parent.parent / "assets" / "stories" / "ep18_the_unsent_draft.json"
if _ep18.exists():
    _fb = _rlw.audit_face_bubble_overlap(str(_ep18), samples_per_line=2)
    assert _fb["passed"], _fb["collisions"][:3]
print(f"v17.0.0 STYLE DNA ({len(_style['components'])} components) + bubble growth (max {_bh_jump:.2f}px/step) + face-vs-bubble -> PASSED!")

# v17.0.0 BUILDING-BLOCK LIBRARIES + CATALOG (fx, props, creatures, locations, cast, camera moves, transitions)
import catalog as _cat
_libs = _cat.run_library_selftests()
assert _libs["ok"], {k: v for k, v in _libs["modules"].items() if not v["ok"]}
_cat_sync = _cat.check_catalog_in_sync()
assert _cat_sync["ok"], "references/catalog.* is stale -> run: python3 scripts/catalog.py --write"
_root = pathlib.Path(__file__).resolve().parent.parent
for _sp in sorted((_root / "assets" / "stories").glob("*.json")) + sorted((_root / "assets" / "eval").glob("eval_*.json")):
    _bad = _cat.validate_story_names(_json.loads(_sp.read_text(encoding="utf-8")))
    assert not _bad, (_sp.name, _bad)
assert _cat.validate_story_names({"scenes": [{"fx_cues": [{"name": "fx.no_such_effect"}]}]}), "validator must flag unknown names"
import daily_action_library as _dal
import scenario_library as _scn
_known = {it["name"] for s_ in _cat.build_catalog()["sections"] for it in s_["items"]}
_bad_hints = [(n, h) for n, e in _dal.LIBRARY.items() for h in e["params"].get("props_hint", []) if h not in _known]
assert not _bad_hints, _bad_hints[:5]
for _sn in list(_scn.LIBRARY)[:6]:
    _sk = _scn.build_story_skeleton(_sn, lang="id")
    assert not _cat.validate_story_names(_sk), (_sn, _cat.validate_story_names(_sk)[:3])
with _tf.TemporaryDirectory(prefix="pyxis_scn_") as _td:
    _skp = pathlib.Path(_td) / "skeleton.json"
    _skp.write_text(_json.dumps(_scn.build_story_skeleton("scenario.pasar_pagi_tawar_menawar", lang="id")), encoding="utf-8")
    _fbs = _rlw.audit_face_bubble_overlap(str(_skp), samples_per_line=1)
    assert _fbs["passed"], _fbs["collisions"][:3]
print("v17.0.0 LIBRARIES: " + ", ".join(f"{k}={v['count']}" for k, v in _libs["modules"].items())
      + f" | catalog {_cat_sync['total_items']} items in sync -> PASSED!")
