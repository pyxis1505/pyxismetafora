#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""
arena_registry.py — PyxisMetafora v17.0.0 arena plugin contract + registry.

Every vertical-arena renderer is an *arena plugin* that provides:
    preflight(story_path, out_png)              -> contact sheet / sample frames
    render(story_path, audio_wav, out_mp4)      -> final MP4
    audit_kinematics(story_path)  -> {"ok": bool, ...}        (frame-by-frame motion/camera continuity)
    audit_frames(story_path)      -> {"passed": bool, ...}    (hero size, safe-area, craft layers, interaction)
Optional: audit_timeline_shift(story_path) -> {"ok": bool, ...}.

`register_arena(name, module_or_spec)` accepts a module object, a module name (imported lazily), an object with the
contract attributes or a dict of callables. `validate_arena_plugin(name)` lists missing contract members so
render_episode.py / run_eval_suite.py fail with a clear error instead of a special case. Adding a new arena
(e.g. a space-dive) = write its module with the four functions and `register_arena("space_dive", "arena_space_dive")`.
Legacy format_a arenas (cliff_climb / underground_dig / sky_tower) and parallel_contrast run through `ScriptArena`,
which wraps their stand-alone render scripts and reports audits as explicitly not applicable.
"""
import importlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
import cv2
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

CONTRACT = ("preflight", "render", "audit_kinematics", "audit_frames")
OPTIONAL_CONTRACT = ("audit_timeline_shift",)
ARENA_REGISTRY: dict = {}


class ScriptArena:
    """Adapter for arenas that are rendered by a stand-alone script (python script story.json audio.wav out.mp4)."""

    def __init__(self, script: str):
        self.script = script

    def preflight(self, story_path, out_png):
        """6 fps sample render through the script, then a 4-panel contact sheet."""
        with open(story_path, "r", encoding="utf-8") as f:
            story = json.load(f)
        with tempfile.TemporaryDirectory(prefix="pyxis_pf_") as td:
            wav_p, mp4_p, pf_json = (os.path.join(td, n) for n in ("pf.wav", "pf.mp4", "pf_story.json"))
            with open(pf_json, "w", encoding="utf-8") as pf_f:
                json.dump({**story, "fps": 6}, pf_f)
            subprocess.run([sys.executable, str(SCRIPT_DIR / "render_audio_engine.py"), pf_json, wav_p], check=True)
            subprocess.run([sys.executable, str(SCRIPT_DIR / self.script), pf_json, wav_p, mp4_p], check=True)
            cap = cv2.VideoCapture(mp4_p)
            tot = max(1, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))
            tiles = []
            for frac in (0.08, 0.35, 0.68, 0.92):
                cap.set(cv2.CAP_PROP_POS_FRAMES, min(tot - 1, int(tot * frac)))
                ok, fr = cap.read()
                if ok:
                    tiles.append(cv2.resize(fr, (360, 640)))
            cap.release()
        if len(tiles) != 4:
            raise RuntimeError(f"{self.script}: preflight produced {len(tiles)}/4 sample frames")
        cv2.imwrite(str(out_png), np.vstack([np.hstack(tiles[:2]), np.hstack(tiles[2:])]))
        return str(out_png)

    def render(self, story_path, audio_wav, out_mp4):
        subprocess.run([sys.executable, str(SCRIPT_DIR / self.script), str(story_path), str(audio_wav), str(out_mp4)], check=True)
        return str(out_mp4)

    def audit_kinematics(self, story_path):
        return {"ok": True, "applicable": False, "reason": f"{self.script} has no frame-level kinematics model"}

    def audit_frames(self, story_path):
        return {"passed": True, "applicable": False, "reason": f"{self.script} has no frame-level craft audit"}


class ArenaPlugin:
    """Resolved registry entry: attribute access to the contract functions (module imported on first use)."""

    def __init__(self, name: str, spec):
        self.name, self._spec, self._impl = name, spec, None

    def _resolve(self):
        if self._impl is None:
            spec = self._spec
            self._impl = importlib.import_module(spec) if isinstance(spec, str) else spec
        return self._impl

    def __getattr__(self, item):
        impl = self._resolve()
        if isinstance(impl, dict):
            if item in impl:
                return impl[item]
            raise AttributeError(item)
        return getattr(impl, item)

    def has(self, member: str) -> bool:
        impl = self._resolve()
        return (member in impl) if isinstance(impl, dict) else callable(getattr(impl, member, None))

    @property
    def script(self):
        impl = self._resolve()
        return getattr(impl, "script", None) if not isinstance(impl, dict) else None


def register_arena(name: str, module_or_spec) -> None:
    ARENA_REGISTRY[str(name).lower().strip()] = module_or_spec


def registered_arenas() -> list:
    return sorted(ARENA_REGISTRY)


def get_arena(name: str) -> ArenaPlugin:
    key = str(name).lower().strip()
    if key not in ARENA_REGISTRY:
        raise ValueError(f"Unknown arena '{name}'. Registered arenas: {registered_arenas()}")
    return ArenaPlugin(key, ARENA_REGISTRY[key])


def validate_arena_plugin(name: str) -> list:
    """Returns the missing contract members of an arena plugin ([] = complete)."""
    try:
        plugin = get_arena(name)
        return [m for m in CONTRACT if not plugin.has(m)]
    except ValueError as exc:
        return [str(exc)]
    except ImportError as exc:
        return [f"import failed: {exc}"]


def assert_script_arena(name: str, script: str) -> None:
    """Stand-alone render scripts call this so an arena owned by another plugin fails loudly, not silently wrong."""
    plugin = get_arena(name)
    if plugin.script != script:
        raise SystemExit(f"arena '{name}' is not rendered by {script}; use scripts/render_episode.py (arena registry).")


register_arena("ocean_dive", "arena_ocean_dive")
for _legacy in ("cliff_climb", "underground_dig", "sky_tower"):
    register_arena(_legacy, ScriptArena("render_format_a.py"))
register_arena("parallel_contrast", ScriptArena("render_format_b.py"))
