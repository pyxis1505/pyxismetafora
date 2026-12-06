#!/usr/bin/env python3
"""
build_episode.py — PyxisMetafora v16.7.0 Backwards-Compatible Wrapper -> render_episode.py
Delegates all rendering & QA directly to the single entry point `render_episode.py`.
"""
import argparse
import subprocess
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser(description="Backwards-compatible wrapper for render_episode.py")
    ap.add_argument("--story", required=True, help="Path to story.json")
    ap.add_argument("--out-dir", default="out", help="Output directory")
    ap.add_argument("--preflight", default=None, help="Optional preflight PNG path")
    args = ap.parse_args()

    cmd = [sys.executable, str(SCRIPT_DIR / "render_episode.py"), args.story, "--out-dir", args.out_dir]
    if args.preflight:
        cmd += ["--preflight", args.preflight]
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
