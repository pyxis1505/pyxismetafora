#!/usr/bin/env python3
# PyxisMetafora v17.0.0
"""Check a fusion story.json before spending minutes on a render. Standard library only."""
import json, sys

TYPES = {"closeup_phone_drain", "low_angle_monoliths", "overthinking_spiral", "sunrise_clarity"}
TRANSITIONS = {"zoom", "iris"}


def check(story):
    errors, warns = [], []
    if story.get("format") != "fusion":
        return errors, ["format is not 'fusion'; nothing checked"]
    shots = story.get("shots") or []
    if not shots:
        return ["'shots' is empty"], warns
    for i, s in enumerate(shots, 1):
        tag = f"shot {i}"
        dur = float(s.get("duration", 10.0))
        if s.get("type") not in TYPES:
            errors.append(f"{tag}: unknown type {s.get('type')!r}; choose from {sorted(TYPES)}")
        if s.get("transition", "zoom") not in TRANSITIONS:
            errors.append(f"{tag}: transition must be one of {sorted(TRANSITIONS)}")
        if dur < 9.0:
            warns.append(f"{tag}: duration {dur}s; the built-in acting is timed for about 10.5s")
        spans = []
        for cap in s.get("captions", []):
            a, b, words = float(cap["t0"]), float(cap["t1"]), len(cap["text"].split())
            if not 0 <= a < b <= dur:
                errors.append(f"{tag}: caption {cap['text']!r} is outside 0..{dur}s")
            if b - a < max(1.4, words * 0.3):
                warns.append(f"{tag}: caption {cap['text']!r} is too short to read ({b - a:.1f}s)")
            if cap.get("y") is None:
                spans.append((a, b, "caption " + repr(cap["text"])))
        for ln in s.get("lines", []):
            a, words = float(ln["t"]), len(ln["text"].split())
            b = a + 0.32 * words + 1.1
            if b > dur - 0.35:
                warns.append(f"{tag}: line {ln['text']!r} runs into the transition")
            if words > 9:
                warns.append(f"{tag}: line {ln['text']!r} has {words} words; keep bubbles under 10")
            if ln.get("y") is None:          # a custom y means it was placed away from captions
                spans.append((a, b, "line " + repr(ln["text"])))
        spans.sort()
        for x, y in zip(spans, spans[1:]):
            if y[0] < x[1] - 0.15:
                warns.append(f"{tag}: {x[2]} overlaps {y[2]}")
    return errors, warns


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        story_obj = json.load(f)
    errs, ws = check(story_obj)
    if story_obj.get("format") != "fusion":
        # v17 library names (cast., loc., fx., prop., creature., cam., trans.) for every non-fusion story
        import os
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import catalog
        errs = errs + catalog.validate_story_names(story_obj)
    for m in errs:
        print("ERROR:", m)
    for m in ws:
        print("warn :", m)
    print(f"{len(errs)} error(s), {len(ws)} warning(s)")
    sys.exit(1 if errs else 0)


def check_story_retention_craft(story: dict) -> list[str]:
    """v14.12 Viral Shorts Retention & Mobile Readability Validator (bubble length, shot pacing, CTA)."""
    warns = []
    shots = story.get("shots", [])
    for idx, sh in enumerate(shots):
        dur = float(sh.get("duration", 0))
        if dur > 12.0 and not sh.get("camera"):
            warns.append(f"shot[{idx}] duration={dur}s > 12s without camera cuts (monotony risk)")
        bub = sh.get("bubble", "")
        if len(bub) > 68:
            warns.append(f"shot[{idx}] bubble too long ({len(bub)} chars > 68 mobile limit)")
        for ln in sh.get("lines", []):
            if len(ln.get("text", "")) > 68:
                warns.append(f"shot[{idx}] line too long ({len(ln['text'])} chars > 68 mobile limit)")
    return warns

STORY_STRUCTURES = (
    "rewind_contrast", "escalating_3beat", "hidden_perspective_twist", "timelapse_evolution",
    "parallel_split_life", "quiet_slice_of_life", "invisible_cost_metaphor",
    "expectation_vs_reality", "butterfly_effect_chain", "inner_monologue_vs_action",
    "before_vs_after_habit", "domino_chain_reaction", "silent_observation", "role_reversal",
    "micro_decision_fork", "iceberg_underneath", "compound_interest_arc", "empathy_shift",
)
