#!/usr/bin/env python3
# PyxisMetafora v16.7.0
"""PyxisMetafora v14.13 Cross-Platform Environment, Font & Module Health Check."""
import os, sys, shutil, importlib, py_compile, pathlib

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

print(f"python {sys.version.split()[0]:16s} OK")
ok = True
for mod, label in [("cairo", "pycairo"), ("cv2", "opencv"), ("numpy", "numpy"), ("scipy", "scipy")]:
    try:
        importlib.import_module(mod)
        print(f"{label:24s} OK")
    except Exception as e:
        print(f"{label:24s} MISSING ({e})"); ok = False

ff = shutil.which("ffmpeg")
print(f"{'ffmpeg':24s} {'OK' if ff else 'MISSING'}")
if not ff: ok = False

import cinema_stage_engine as cse
print(f"{'brand_font[display]':24s} {cse.resolve_brand_font('display')}")
print(f"{'brand_font[watermark]':24s} {cse.resolve_brand_font('watermark')}")

py_files = sorted(SCRIPT_DIR.glob("*.py"))
for pyf in py_files:
    py_compile.compile(str(pyf), doraise=True)
print(f"{'compile_all_scripts':24s} OK ({len(py_files)} scripts)")
sys.exit(0 if ok else 1)
