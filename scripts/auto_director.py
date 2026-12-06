# PyxisMetafora v17.0.0
"""
PYXISMETAFORA v14.19 — AUTONOMOUS SELF-CONSISTENT STUDIO DIRECTOR
Zero-Template Episode Memory, Story-to-Stage Auto-Director, Hard Style-DNA Lock,
Cast Continuity Bible, Single-Timeline Sync, World Reality Gate & Upload Pack Generator.
"""
import json
import math
from pathlib import Path

# =============================================================================
# 1. HARD STYLE-DNA LOCK (IMMUTABLE @pyxislearn QUALITY CONSTITUTION)
# =============================================================================
STYLE_DNA_LOCK = {
    "version": "15.3",
    "channel_handle": "@pyxislearn",
    "aspect": (720, 1280),
    "fps": 60,
    "char_scale_range": (1.42, 1.62),
    "default_char_scale": 1.48,
    "require_rim_light": True,
    "grain_alpha": 0.0,
    "allow_glued_corner_leaves": False,
    "min_dynamic_range": 48.0,
    "target_lufs": -14.0,
    "max_reading_cps": 15.5,
    "min_bubble_head_gap_px": 26.0,
    "mobile_safe_zone": {"x_min": 42, "x_max": 605, "y_min": 150, "y_max": 1030},
    "drive_folders": {
        "root": "PyxisLearn Studio",
        "skills": "01_Skill_Updates",
        "covers": "02_Episode_Covers",
        "videos": "03_Episode_Videos",
    },
}

# =============================================================================
# 2. CAST CONTINUITY BIBLE (CONSISTENT UNIVERSE CHARACTERS + ADAPTIVE GEAR)
# =============================================================================
CAST_BIBLE = {
    "leo": {
        "base_role": "creative_protag",
        "overrides": {"shirt": "#16A085", "dark": "#0E6251", "cuff": "#A3E4D7", "shoe": "#F39C12"},
        "voice_timbre": "warm_male",
        "wardrobe_by_weather": {"rain": "scarf", "park": "backpack", "office": "messenger_bag", "subway": "messenger_bag"},
    },
    "maya": {
        "base_role": "calm_parent",
        "overrides": {"shirt": "#2E86DE", "dark": "#1B4F72", "cuff": "#AED6F1", "shoe": "#ECF0F1"},
        "voice_timbre": "bright_female",
        "wardrobe_by_weather": {"rain": "umbrella", "park": "tote_bag", "cafe": "headphones", "office": "briefcase"},
    },
    "kai": {
        "base_role": "mentor",
        "overrides": {"shirt": "#5B6C8F", "dark": "#2C3E50", "cuff": "#D6EAF8", "shoe": "#34495E", "necktie": "#DB5761"},
        "voice_timbre": "deep_mentor",
        "wardrobe_by_weather": {"office": "necktie", "cafe": "coffee_cup_carry", "subway": "briefcase"},
    },
    "aria": {
        "base_role": "scholar",
        "overrides": {"shirt": "#E67E22", "dark": "#A04000", "cuff": "#FAD7A0", "shoe": "#FDFEFE"},
        "voice_timbre": "energetic_friend",
        "wardrobe_by_weather": {"park": "baseball_cap", "cafe": "scarf", "office": "tote_bag"},
    },
    "nina": {
        "base_role": "barista",
        "overrides": {"shirt": "#2E7D6B", "dark": "#1B4F43", "cuff": "#A3E4D7", "shoe": "#E5E7E9"},
        "voice_timbre": "bright_female",
        "wardrobe_by_weather": {"cafe": "coffee_cup_carry", "park": "bouquet_flowers", "loft": "tote_bag"},
    },
    "omar": {
        "base_role": "athlete",
        "overrides": {"shirt": "#D35400", "dark": "#873600", "cuff": "#F5CBA7", "shoe": "#FDFEFE"},
        "voice_timbre": "energetic_friend",
        "wardrobe_by_weather": {"park": "camera_strap", "rain": "beanie_knit", "subway": "backpack"},
    },
    "hana": {
        "base_role": "hijabi_friend",
        "overrides": {"shirt": "#7D3C98", "dark": "#4A235A", "cuff": "#D2B4DE", "shoe": "#F4F6F7"},
        "voice_timbre": "soft_whisper",
        "wardrobe_by_weather": {"cafe": "tote_bag", "park": "umbrella", "library": "scarf"},
    },
    "elena": {
        "base_role": "calm_parent",
        "overrides": {
            "shirt": "#A93226", "dark": "#641E16", "cuff": "#F5B7B1", "shoe": "#2C3E50",
            "hair": "#D5D8DC", "hair_style": "bun", "skin": "#F0C39E", "skin_shade": "#D49E76",
        },
        "voice_timbre": "elder_gentle",
        "wardrobe_by_weather": {"cafe": "scarf", "park": "tote_bag"},
    },
}


def get_cast_preset(name: str, rig_module) -> dict:
    """Returns consistent @pyxislearn character preset from CAST_BIBLE, then cast_library (e.g. "cast.night_nurse")."""
    if name not in CAST_BIBLE:
        import cast_library as _cl
        key = name if name in _cl.LIBRARY else f"cast.{name}"
        if key in _cl.LIBRARY:
            return _cl.get_cast_preset(key)
    entry = CAST_BIBLE.get(name, CAST_BIBLE["leo"])
    base = dict(rig_module.CAST_PRESETS.get(entry["base_role"], rig_module.CAST_PRESETS["creative_protag"]))
    base.update(entry["overrides"])
    return base


# =============================================================================
# 3. EPISODE MEMORY & AUTO-VARIETY LEDGER (NEVER REPEATS LAST 5 EPISODES)
# =============================================================================
class EpisodeMemoryLedger:
    def __init__(self, registry_path: str | None = None):
        if registry_path is None:
            registry_path = str(Path(__file__).resolve().parent.parent / "references" / "episode_registry.json")
        self.path = Path(registry_path)
        self.episodes = self._load()

    def _load(self) -> list[dict]:
        if self.path.exists():
            try:
                return json.loads(self.path.read_text())
            except Exception:
                return []
        return []

    def record(self, ep_fingerprint: dict):
        self.episodes.append(ep_fingerprint)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.episodes[-30:], indent=2))

    def pick_fresh(self, key: str, candidates: tuple | list, window: int = 4):
        recent = {ep.get(key) for ep in self.episodes[-window:] if key in ep}
        fresh = [c for c in candidates if c not in recent]
        return fresh[0] if fresh else candidates[len(self.episodes) % len(candidates)]


# =============================================================================
# 4. SMART STORY-TO-STAGE AUTO-DIRECTOR (PHYSICALLY REALISTIC MAPPING)
# =============================================================================
SETTING_BLUEPRINTS = {
    "cafe_night": {
        "is_indoor": True, "mood": "cafe_warm_night", "window_style": "arched",
        "window_weather": "rain", "indoor_fx": "city_bokeh_lights", "light_style": "modern_pendants",
        "seat_styles": ("cozy_armchair", "cafe_wood"), "table_style": "cafe_pedestal",
        "table_props": "cafe_couple", "dressing": "cafe", "floor_style": "hardwood", "ambience": "rainy_cafe",
    },
    "office_late": {
        "is_indoor": True, "mood": "office_fluorescent", "window_style": "office_panorama",
        "window_weather": "rain", "indoor_fx": "sun_motes", "light_style": "modern_pendants",
        "seat_styles": ("office_swivel", "office_swivel"), "table_style": "office_desk",
        "table_props": "work_study", "dressing": "office", "floor_style": "hardwood", "ambience": "bustling_office",
    },
    "sakura_park": {
        "is_indoor": False, "mood": "pink_sunset", "trees": ("sakura", "willow"),
        "outdoor_fx": "sakura_petals", "light_style": "vintage_streetlamp",
        "bg_life": ("birds", "cyclists"), "floor_style": "park_stone", "ambience": "evening_park",
    },
    "dawn_terrace": {
        "is_indoor": False, "mood": "golden_dawn", "trees": ("maple", "pine"),
        "outdoor_fx": "sun_motes", "light_style": "paper_lanterns",
        "bg_life": ("birds", "commuter_train"), "floor_style": "hardwood", "ambience": "sunrise_rooftop",
    },
    "midnight_subway": {
        "is_indoor": True, "mood": "neon_midnight", "window_style": "subway_car",
        "window_weather": "rain", "indoor_fx": "city_bokeh_lights", "light_style": "neon_tube_bar",
        "seat_styles": ("subway_bench", "subway_bench"), "dressing": "subway",
        "floor_style": "tile", "ambience": "train_cabin",
    },
    "ramen_diner": {
        "is_indoor": True, "mood": "cozy_lamp_night", "window_style": "cafe_grid",
        "window_weather": "rain", "indoor_fx": "city_bokeh_lights", "light_style": "paper_lanterns",
        "seat_styles": ("bar_stool", "wooden_stool"), "table_style": "diner_counter",
        "table_props": "late_night_ramen", "dressing": "ramen_diner", "floor_style": "hardwood", "ambience": "night_market",
    },
}


def auto_direct_episode(theme: str, setting_hint: str | None = None, ledger: EpisodeMemoryLedger | None = None) -> dict:
    """Maps any theme/topic to a cohesive, physically valid, non-repetitive episode blueprint."""
    import validate_story as vs
    t_low = theme.lower()
    if setting_hint and setting_hint in SETTING_BLUEPRINTS:
        setting = setting_hint
    elif any(k in t_low for k in ("work", "burnout", "boss", "deadline", "office", "career")):
        setting = "office_late"
    elif any(k in t_low for k in ("commute", "train", "subway", "scroll", "phone", "midnight")):
        setting = "midnight_subway"
    elif any(k in t_low for k in ("ramen", "eat", "dinner", "hungry", "late night")):
        setting = "ramen_diner"
    elif any(k in t_low for k in ("walk", "park", "growth", "habit", "spring")):
        setting = "sakura_park"
    elif any(k in t_low for k in ("calm", "breathe", "morning", "sunrise", "pause")):
        setting = "dawn_terrace"
    else:
        setting = "cafe_night"

    bp = dict(SETTING_BLUEPRINTS[setting])
    story_struct = ledger.pick_fresh("story_structure", vs.STORY_STRUCTURES) if ledger else vs.STORY_STRUCTURES[0]
    bp["setting"] = setting
    bp["story_structure"] = story_struct
    bp["char_scale"] = STYLE_DNA_LOCK["default_char_scale"]
    bp["require_rim_light"] = True
    return bp


# =============================================================================
# 5. SINGLE-TIMELINE SYNC ENGINE (HUMAN READING SPEED + EYE-LINE + J-CUTS)
# =============================================================================
def build_master_timeline(lines: list[dict], start_s: float = 0.45, pause_between_s: float = 0.42) -> list[dict]:
    """
    Single Source of Truth for speech, facial emotion, posture, eye-line, and J-cut cues.
    Auto-calculates comfortable human mobile reading duration (<= 15.5 chars/sec).
    """
    t = float(start_s)
    out = []
    max_cps = STYLE_DNA_LOCK["max_reading_cps"]
    for idx, ln in enumerate(lines):
        text = str(ln.get("text", "")).strip()
        min_dur = max(1.35, len(text) / max_cps + 0.45)
        dur = max(min_dur, float(ln.get("dur_s", min_dur)))
        out.append({
            "idx": idx,
            "t_start": round(t, 3),
            "t_end": round(t + dur, 3),
            "dur_s": round(dur, 3),
            "speaker": ln.get("speaker", "leo"),
            "listener": ln.get("listener", "maya"),
            "text": text,
            "mood": ln.get("mood", "calm"),
            "posture": ln.get("posture", "relaxed_sit"),
            "micro_fx": ln.get("micro_fx"),
            "silence_drop_before_s": float(ln.get("silence_drop_before_s", 0.0)),
            "j_cut_lead_s": float(ln.get("j_cut_lead_s", 0.35 if idx > 0 else 0.0)),
        })
        t += dur + pause_between_s + float(ln.get("silence_drop_before_s", 0.0))
    return out


# =============================================================================
# 6. WORLD REALITY & PROP CONTINUITY GATE (ZERO ILLOGICAL BUGS!)
# =============================================================================
OUTDOOR_ONLY_WEATHER = {"rain_puddles", "heavy_downpour", "drizzle_mist", "snow_drift", "blizzard_gust", "lightning_flash"}


def audit_world_reality(scene_spec: dict) -> dict:
    """Blocks physically illogical setups (indoor rain, unsynced walking floor, missing rim-light, small scale)."""
    issues = []
    is_indoor = bool(scene_spec.get("is_indoor", False))
    fx = scene_spec.get("weather_fx", "")
    if is_indoor and fx in OUTDOOR_ONLY_WEATHER:
        issues.append(f"indoor_outdoor_weather_violation: '{fx}' cannot fall inside an indoor scene")
    if scene_spec.get("is_walking", False) and not scene_spec.get("floor_synced_cam_x", True):
        issues.append("unsynced_walking_floor: walking scenes MUST pass cam_x to draw_perspective_floor_texture")
    sc = float(scene_spec.get("char_scale", 1.48))
    lo, hi = STYLE_DNA_LOCK["char_scale_range"]
    if sc < lo or sc > hi:
        issues.append(f"char_scale_violation: {sc:.2f} outside locked @pyxislearn range {lo}..{hi}")
    if not scene_spec.get("use_rim_light", True):
        issues.append("missing_rim_light: STYLE_DNA_LOCK requires cse.render_lit_actor")
    if scene_spec.get("glued_corner_leaves", False):
        issues.append("glued_corner_leaves_banned: use world-space foreground instead")
    if "actor_foot_y" in scene_spec and "gy" in scene_spec:
        if float(scene_spec["actor_foot_y"]) < float(scene_spec["gy"]) - 2.0:
            issues.append(f"actor_floating_above_ground: foot_y={scene_spec['actor_foot_y']} < gy={scene_spec['gy']}")
    return {"reality_ok": len(issues) == 0, "issues": issues}


# =============================================================================
# 7. READY-TO-POST UPLOAD PACK GENERATOR (SHORTS / REELS / TIKTOK)
# =============================================================================
def generate_upload_pack(topic: str, hook_line: str, cta_question: str) -> dict:
    """Produces SEO-ready English upload metadata for @pyxislearn."""
    clean_topic = topic.strip().title()
    return {
        "title_options": [
            f"{clean_topic} — The 2-Second Shift Most People Miss",
            f"Why {clean_topic} Changes Everything Quietly",
            f"{hook_line} ({clean_topic})",
        ],
        "description": f"{hook_line}\n\n{cta_question}\n\nFollow @pyxislearn for daily visual stories on psychology, habits, and calm communication.",
        "hashtags": "#pyxislearn #psychology #habits #mindset #selfimprovement #emotionalintelligence #shorts",
        "pinned_comment": f"{cta_question} Drop your honest answer below 👇",
    }

DEMO_STILL_BENCHMARK = str(Path(__file__).resolve().parent.parent / "assets" / "demo_stills" / "gold_benchmark_v1423.png")
