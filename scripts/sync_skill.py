#!/usr/bin/env python3
r"""
sync_skill.py — PyxisMetafora v17.0.0 Automated Integrity Validator, Manifest & Packager
Usage:
    python3 scripts/sync_skill.py --note "ringkasan perubahan" [--out-dir dist]
    python3 scripts/sync_skill.py --check

Checks (exits non-zero if ANY check fails):
  1. Reads single-source VERSION (e.g. 15.5.0) and validates consistency across README.md, SKILL.md, HANDOFF.md, AGENTS.md, and scripts/*.py headers.
  2. Compiles every Python file in scripts/ via py_compile.
  3. Detects orphan modules (scripts/*.py never imported/invoked by any entry point or library) and reports unreferenced internal helper functions.
  4. Scans the entire skill tree for forbidden hardcoded absolute paths (/working_dir, /home/, /Users/, C:\).
  5. Verifies HANDOFF.md contains a concrete "## Langkah berikutnya" section.
  6. Writes deterministic MANIFEST.json (SHA-256 of every file in skill).
  7. Appends entry to CHANGELOG.md (when --note is provided).
  8. Updates the <!-- AUTO-SYNC:START --> ... <!-- AUTO-SYNC:END --> block in HANDOFF.md.
  9. Packages a clean pyxismetafora-vX.Y.Z.zip into --out-dir (default dist/; no __pycache__, dot-dirs or old zips).
Use --check to run checks 1-5 without writing anything (CI / pre-commit).
"""
import argparse
import ast
import datetime
import hashlib
import json
import os
import py_compile
import re
import shutil
import sys
import zipfile
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"

ENTRY_SCRIPTS = {
    "render_episode.py",
    "build_episode.py",
    "doctor.py",
    "selftest_studio.py",
    "validate_story.py",
    "sync_skill.py",
}

FORBIDDEN_PATH_PATTERNS = [
    re.compile(r"/working_dir/"),
    re.compile(r"/home/[A-Za-z0-9_.-]+/"),
    re.compile(r"/Users/[A-Za-z0-9_.-]+/"),
    re.compile(r"[A-Za-z]:\\\\Users\\\\"),
]


# Repo-level artefacts that are not part of the distributable skill.
EXCLUDED_TOP_DIRS = {"dist", "out", "venv", ".venv"}


def _iter_skill_files():
    for f in sorted(SKILL_ROOT.rglob("*")):
        if not f.is_file():
            continue
        parts = f.relative_to(SKILL_ROOT).parts
        if any(p.startswith(".") for p in parts) or parts[0] in EXCLUDED_TOP_DIRS:
            continue
        if "__pycache__" in parts or f.suffix in (".pyc", ".zip"):
            continue
        yield f


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _clean_pycache():
    for p in list(SKILL_ROOT.rglob("__pycache__")):
        shutil.rmtree(p, ignore_errors=True)
    for p in list(SKILL_ROOT.rglob("*.pyc")):
        p.unlink(missing_ok=True)


def check_versions(version: str) -> list[str]:
    errs = []
    v_tag = f"v{version}"
    for doc_name in ("README.md", "SKILL.md", "HANDOFF.md", "AGENTS.md"):
        p = SKILL_ROOT / doc_name
        if not p.exists():
            errs.append(f"Missing required file: {doc_name}")
            continue
        head = "\n".join(p.read_text(encoding="utf-8").splitlines()[:20])
        if v_tag not in head:
            errs.append(f"Version mismatch in {doc_name}: expected '{v_tag}' in top 20 lines")

    for py in sorted(SCRIPTS_DIR.glob("*.py")):
        head = "\n".join(py.read_text(encoding="utf-8").splitlines()[:10])
        if v_tag not in head:
            errs.append(f"Version header mismatch in scripts/{py.name}: expected '{v_tag}' in top 10 lines")
    return errs


def check_compile() -> list[str]:
    errs = []
    for py in sorted(SCRIPTS_DIR.glob("*.py")):
        try:
            py_compile.compile(str(py), doraise=True)
        except Exception as exc:
            errs.append(f"Compile error in scripts/{py.name}: {exc}")
    return errs


def check_absolute_paths() -> list[str]:
    errs = []
    scan_exts = {".py", ".md", ".json", ".txt"}
    for f in _iter_skill_files():
        if f.suffix not in scan_exts:
            continue
        if f.name in ("MANIFEST.json", "sync_skill.py"):
            continue
        rel = f.relative_to(SKILL_ROOT)
        try:
            txt = f.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for lineno, line in enumerate(txt.splitlines(), 1):
            for pat in FORBIDDEN_PATH_PATTERNS:
                if pat.search(line):
                    errs.append(f"Hardcoded absolute path in {rel}:{lineno}: {line.strip()[:90]}")
                    break
    return errs


def check_orphans() -> tuple[list[str], list[str]]:
    """
    Checks:
      1. Orphan modules (hard error): scripts/*.py not reachable from ENTRY_SCRIPTS via import or subprocess reference.
      2. Orphan private helper functions (`def _foo` defined in a module and never referenced anywhere in that module or others).
    """
    py_files = {p.name: p for p in sorted(SCRIPTS_DIR.glob("*.py"))}
    mod_names = {Path(name).stem for name in py_files}
    graph: dict[str, set[str]] = {name: set() for name in py_files}
    all_sources: dict[str, str] = {}

    for name, p in py_files.items():
        src = p.read_text(encoding="utf-8")
        all_sources[name] = src
        tree = ast.parse(src, filename=name)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    base = alias.name.split(".")[0]
                    if base in mod_names:
                        graph[name].add(f"{base}.py")
            elif isinstance(node, ast.ImportFrom) and node.module:
                base = node.module.split(".")[0]
                if base in mod_names:
                    graph[name].add(f"{base}.py")
            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value in mod_names:
                # Registry-style lazy imports: importlib.import_module("fx_library") / LIBRARY_MODULES tables.
                graph[name].add(f"{node.value}.py")
        # Also detect subprocess invocations like "render_format_a.py"
        for other in py_files:
            if other != name and other in src:
                graph[name].add(other)

    # BFS from ENTRY_SCRIPTS
    reachable = set()
    queue = [e for e in ENTRY_SCRIPTS if e in py_files]
    while queue:
        cur = queue.pop(0)
        if cur in reachable:
            continue
        reachable.add(cur)
        for nxt in graph.get(cur, ()):
            if nxt not in reachable:
                queue.append(nxt)

    orphan_mods = sorted(set(py_files.keys()) - reachable)
    errs = [f"Orphan module not wired to any entry point: scripts/{m}" for m in orphan_mods]

    # Check private helper functions defined in scripts that are never referenced anywhere
    orphan_priv_warns = []
    combined_src = "\n".join(all_sources.values())
    for name, p in py_files.items():
        tree = ast.parse(all_sources[name], filename=name)
        for node in tree.body:
            if isinstance(node, ast.FunctionDef) and node.name.startswith("_") and not node.name.startswith("__"):
                # Must appear at least twice (definition + >=1 call/reference)
                hits = len(re.findall(rf"\b{re.escape(node.name)}\b", all_sources[name]))
                if hits < 2 and len(re.findall(rf"\b{re.escape(node.name)}\b", combined_src)) < 2:
                    orphan_priv_warns.append(f"Orphan private helper in scripts/{name}:{node.lineno}: {node.name}()")
    return errs, orphan_priv_warns


def check_handoff() -> list[str]:
    p = SKILL_ROOT / "HANDOFF.md"
    if not p.exists():
        return ["Missing HANDOFF.md"]
    txt = p.read_text(encoding="utf-8")
    if "## Langkah berikutnya" not in txt:
        return ["HANDOFF.md missing required section '## Langkah berikutnya'"]
    after = txt.split("## Langkah berikutnya", 1)[1].split("## ", 1)[0].strip()
    if len(after) < 15:
        return ["HANDOFF.md '## Langkah berikutnya' is empty or not concrete"]
    return []


def update_changelog(version: str, note: str):
    p = SKILL_ROOT / "CHANGELOG.md"
    today = datetime.date.today().isoformat()
    entry = f"\n## v{version} ({today})\n- {note}\n"
    if not p.exists():
        p.write_text(f"# CHANGELOG — PyxisMetafora v{version}\n{entry}", encoding="utf-8")
        return
    txt = p.read_text(encoding="utf-8")
    if note and note not in txt:
        lines = txt.splitlines()
        if lines and lines[0].startswith("# "):
            lines[0] = f"# CHANGELOG — PyxisMetafora v{version}"
            new_txt = lines[0] + "\n" + entry + "\n".join(lines[1:]).lstrip("\n") + "\n"
        else:
            new_txt = f"# CHANGELOG — PyxisMetafora v{version}\n{entry}\n" + txt
        p.write_text(new_txt, encoding="utf-8")


def update_handoff_auto_block(version: str, script_count: int, note: str):
    p = SKILL_ROOT / "HANDOFF.md"
    txt = p.read_text(encoding="utf-8")
    now_utc = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    auto_body = (
        f"<!-- AUTO-SYNC:START -->\n"
        f"- **Synced Version**: `v{version}`\n"
        f"- **Last Sync**: `{now_utc}`\n"
        f"- **Scripts Compiled & Wired**: `{script_count}` modules (0 orphan modules, 0 absolute paths)\n"
        f"- **Last Sync Note**: {note}\n"
        f"<!-- AUTO-SYNC:END -->"
    )
    if "<!-- AUTO-SYNC:START -->" in txt and "<!-- AUTO-SYNC:END -->" in txt:
        txt = re.sub(r"<!-- AUTO-SYNC:START -->.*?<!-- AUTO-SYNC:END -->", auto_body, txt, flags=re.S)
    else:
        txt = txt.rstrip() + "\n\n## Blok Otomatis\n" + auto_body + "\n"
    p.write_text(txt, encoding="utf-8")


def write_manifest(version: str) -> int:
    entries = {}
    for f in _iter_skill_files():
        rel = str(f.relative_to(SKILL_ROOT)).replace("\\", "/")
        if rel == "MANIFEST.json":
            continue
        entries[rel] = {
            "sha256": _sha256(f),
            "bytes": f.stat().st_size,
        }
    manifest = {
        "name": "pyxismetafora",
        "version": version,
        "file_count": len(entries),
        "files": entries,
    }
    (SKILL_ROOT / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return len(entries)


def package_zip(version: str, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    zip_path = out_dir / f"pyxismetafora-v{version}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in _iter_skill_files():
            rel = str(f.relative_to(SKILL_ROOT)).replace("\\", "/")
            zf.write(f, arcname=f"pyxismetafora/{rel}")
    return zip_path


def main():
    ap = argparse.ArgumentParser(description="PyxisMetafora v17.0.0 Sync, Audit & Packager")
    ap.add_argument("--note", help="Short changelog/sync note (required unless --check)")
    ap.add_argument("--out-dir", default="dist", help="Directory to write pyxismetafora-vX.Y.Z.zip")
    ap.add_argument("--check", action="store_true", help="Run integrity checks only; write nothing (CI mode)")
    args = ap.parse_args()
    if not args.check and not args.note:
        ap.error("--note is required unless --check is given")

    _clean_pycache()
    ver_file = SKILL_ROOT / "VERSION"
    if not ver_file.exists():
        print("ERROR: VERSION file missing!", file=sys.stderr)
        sys.exit(1)
    version = ver_file.read_text(encoding="utf-8").strip()

    errors = []
    errors.extend(check_versions(version))
    errors.extend(check_compile())
    errors.extend(check_absolute_paths())
    orphan_errs, orphan_privs = check_orphans()
    errors.extend(orphan_errs)
    errors.extend(orphan_privs)
    errors.extend(check_handoff())

    if errors:
        print(f"SYNC FAILED ({len(errors)} issue(s)):", file=sys.stderr)
        for e in errors:
            print("  -", e, file=sys.stderr)
        sys.exit(1)

    script_count = len(list(SCRIPTS_DIR.glob("*.py")))
    if args.check:
        _clean_pycache()
        print(f"SYNC CHECK OK: pyxismetafora v{version} ({script_count} scripts, 0 issues)")
        return
    update_changelog(version, args.note)
    update_handoff_auto_block(version, script_count, args.note)
    _clean_pycache()
    file_count = write_manifest(version)
    zip_path = package_zip(version, Path(args.out_dir).resolve())

    print(f"SYNC OK: pyxismetafora v{version}")
    print(f"  Scripts wired : {script_count}")
    print(f"  Manifest files: {file_count}")
    print(f"  Issues        : 0")
    print(f"  ZIP created   : {zip_path} ({zip_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
