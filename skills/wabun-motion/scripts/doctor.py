"""Zero-dependency environment and bundled-asset preflight for wabun-motion (和文モーション)."""
import argparse
import hashlib
import importlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PYTHON_MIN = (3, 10)
PYTHON_REQUIRED = ">=3.10"
NODE_MIN = (18, 0, 0)
NODE_REQUIRED = ">=18"
SHAPELY_MIN = (2, 0, 0)
SHAPELY_REQUIRED = ">=2"

PY_DEPS = [
    ("numpy", "core", "numpy"),
    ("fontTools", "core", "fonttools"),
    ("skia", "core", "skia-python"),
    ("shapely", "core", "shapely>=2"),
    ("scipy", "transfer/inkcheck", "scipy"),
    ("PIL", "inkcheck", "pillow"),
]
PY_MIN_VERSIONS = {"shapely": (SHAPELY_MIN, SHAPELY_REQUIRED)}

ANIMCJK_FILES = ("graphicsJa.txt", "graphicsJaKana.txt")
FONT_LICENSES = {
    "DelaGothicOne-Regular.ttf": "DelaGothicOne-OFL.txt",
    "KaiseiDecol-Regular.ttf": "KaiseiDecol-OFL.txt",
    "YujiSyuku-Regular.ttf": "YujiSyuku-OFL.txt",
    "ZenMaruGothic-Bold.ttf": "ZenMaruGothic-OFL.txt",
}
FONT_MAGICS = (b"\x00\x01\x00\x00", b"OTTO", b"ttcf", b"true")

_NODE_LOAD_BUNDLED = r"""
const fs = require('node:fs');
const path = require('node:path');
const dir = process.argv[1];
try {
  const pkg = JSON.parse(fs.readFileSync(path.join(dir, 'package.json'), 'utf8'));
  const resolved = require.resolve(dir);
  const mod = require(resolved);
  const Kage = mod && mod.Kage;
  if (typeof Kage !== 'function') throw new Error('CJS entry does not export Kage');
  const engine = new Kage();
  if (!engine || typeof engine.makeGlyph3 !== 'function') throw new Error('Kage instance is unusable');
  process.stdout.write(JSON.stringify({ok: true, entry: resolved, name: pkg.name || '', version: pkg.version || ''}));
} catch (err) {
  process.stdout.write(JSON.stringify({ok: false, error: String((err && err.message) || err)}));
  process.exitCode = 1;
}
"""

_NODE_LOAD_CWD = r"""
try {
  const resolved = require.resolve('@kurgm/kage-engine', {paths: [process.cwd()]});
  const mod = require(resolved);
  const Kage = mod && mod.Kage;
  if (typeof Kage !== 'function') throw new Error('CJS entry does not export Kage');
  const engine = new Kage();
  if (!engine || typeof engine.makeGlyph3 !== 'function') throw new Error('Kage instance is unusable');
  process.stdout.write(JSON.stringify({ok: true, entry: resolved}));
} catch (err) {
  process.stdout.write(JSON.stringify({ok: false, error: String((err && err.message) || err)}));
  process.exitCode = 1;
}
"""


def _parse_version(value):
    if isinstance(value, tuple):
        parts = [int(x) for x in value if isinstance(x, int) and not isinstance(x, bool)]
        return tuple(parts[:3]) if parts else None
    match = re.search(r"(\d+)(?:\.(\d+))?(?:\.(\d+))?", str(value))
    if not match:
        return None
    return tuple(int(x or 0) for x in match.groups())


def _pip_arg(name):
    return f'"{name}"' if any(ch in name for ch in "<>=!~ ") else name


def _format_pip(names):
    return " ".join(_pip_arg(name) for name in names)


def _sha256_file(path: Path):
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_python():
    ver = sys.version_info
    version_tuple = (ver.major, ver.minor, ver.micro)
    version_ok = version_tuple >= PYTHON_MIN
    pkgs = {}
    missing_core = []
    missing_ext = []
    incompatible_core = []
    for mod, group, pip_name in PY_DEPS:
        min_version, requires = PY_MIN_VERSIONS.get(mod, (None, None))
        try:
            m = importlib.import_module(mod)
        except Exception as exc:
            info = {"ok": False, "error": str(exc), "group": group, "pip": pip_name}
            if requires:
                info["requires"] = requires
            pkgs[mod] = info
            (missing_core if group == "core" else missing_ext).append(pip_name)
            continue
        raw_version = getattr(m, "__version__", "unknown")
        version_str = str(raw_version)
        info = {"ok": True, "version": version_str, "group": group}
        if min_version is not None:
            info["requires"] = requires
            parsed = _parse_version(version_str)
            if parsed is None or parsed < min_version:
                info["ok"] = False
                info["error"] = f"requires {mod} {requires} (found {version_str})"
                info["pip"] = pip_name
                incompatible_core.append(pip_name)
        pkgs[mod] = info
    core_ok = not missing_core and not incompatible_core
    return {
        "ok": version_ok and core_ok,
        "version_ok": version_ok,
        "required": PYTHON_REQUIRED,
        "executable": sys.executable,
        "version": f"{ver.major}.{ver.minor}.{ver.micro}",
        "pythonpath": os.environ.get("PYTHONPATH", ""),
        "packages": pkgs,
        "missing_core": missing_core,
        "incompatible_core": incompatible_core,
        "missing_optional": missing_ext,
    }


def _cjs_entry(pkg):
    exports = pkg.get("exports") if isinstance(pkg, dict) else None
    candidates = []
    if isinstance(exports, str):
        candidates.append(exports)
    elif isinstance(exports, dict):
        root = exports.get(".", exports)
        if isinstance(root, str):
            candidates.append(root)
        elif isinstance(root, dict):
            req = root.get("require")
            if isinstance(req, str):
                candidates.append(req)
            elif isinstance(req, dict):
                candidates.append(req.get("default"))
    if isinstance(pkg, dict):
        candidates.append(pkg.get("main"))
    for candidate in candidates:
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip()
    return ""


def check_bundled_assets(skill_root: Path):
    assets_dir = skill_root / "assets"
    animcjk_dir = assets_dir / "animcjk"
    fonts_dir = assets_dir / "fonts"
    kage_dir = assets_dir / "kage-engine"

    animcjk_files = {}
    animcjk_hashes = {}
    animcjk_problems = []
    manifest_path = animcjk_dir / "manifest.json"
    manifest = None
    manifest_files = None
    if not manifest_path.is_file():
        animcjk_problems.append("manifest.json: missing")
    else:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
            if not isinstance(manifest, dict):
                raise ValueError("root is not an object")
            manifest_files = manifest.get("files")
            if not isinstance(manifest_files, dict):
                animcjk_problems.append("manifest.json: no files table")
        except Exception as exc:
            manifest = None
            animcjk_problems.append(f"manifest.json: {exc}")

    for filename in ANIMCJK_FILES:
        path = animcjk_dir / filename
        expected = {}
        if isinstance(manifest_files, dict) and isinstance(manifest_files.get(filename), dict):
            expected = manifest_files[filename]
        exp_sha = expected.get("sha256") if isinstance(expected.get("sha256"), str) else ""
        exp_bytes = expected.get("bytes")
        if not isinstance(exp_bytes, int) or isinstance(exp_bytes, bool):
            exp_bytes = None
        record = {
            "exists": path.is_file(),
            "bytes": 0,
            "expected_bytes": exp_bytes,
            "sha256": "",
            "expected_sha256": exp_sha,
            "ok": False,
        }
        if not path.is_file():
            animcjk_files[filename] = 0
            record["error"] = "file missing"
            animcjk_problems.append(f"{filename}: missing")
            animcjk_hashes[filename] = record
            continue
        size = path.stat().st_size
        animcjk_files[filename] = size
        record["bytes"] = size
        try:
            digest = _sha256_file(path)
        except Exception as exc:
            record["error"] = f"cannot read: {exc}"
            animcjk_problems.append(f"{filename}: cannot read ({exc})")
            animcjk_hashes[filename] = record
            continue
        record["sha256"] = digest
        problems = []
        if not exp_sha:
            problems.append("manifest has no expected sha256")
        elif digest != exp_sha:
            problems.append("sha256 mismatch")
        if exp_bytes is not None and size != exp_bytes:
            problems.append(f"size mismatch (expected {exp_bytes}, got {size})")
        if problems:
            record["error"] = "; ".join(problems)
            animcjk_problems.append(f"{filename}: " + "; ".join(problems))
        else:
            record["ok"] = True
        animcjk_hashes[filename] = record

    animcjk_ok = (
        not animcjk_problems
        and len(animcjk_hashes) == len(ANIMCJK_FILES)
        and all(record["ok"] for record in animcjk_hashes.values())
    )

    fonts_info = {}
    missing_fonts = []
    missing_font_licenses = []
    for ttf, license_name in FONT_LICENSES.items():
        path = fonts_dir / ttf
        license_path = fonts_dir / license_name
        entry = {"ok": False, "bytes": 0, "license": license_name, "license_ok": license_path.is_file()}
        if not path.is_file():
            entry["error"] = "file missing"
            missing_fonts.append(ttf)
        else:
            size = path.stat().st_size
            entry["bytes"] = size
            try:
                with path.open("rb") as fh:
                    magic = fh.read(4)
            except Exception as exc:
                magic = b""
                entry["error"] = f"cannot read: {exc}"
            if magic in FONT_MAGICS and size > 0:
                entry["ok"] = True
            elif "error" not in entry:
                entry["error"] = "not a valid TTF/OTF file"
        if not license_path.is_file():
            missing_font_licenses.append(license_name)
        fonts_info[ttf] = entry
    bundled_fonts = sorted(p.name for p in fonts_dir.glob("*.ttf")) if fonts_dir.is_dir() else []
    fonts_ttf_ok = all(entry["ok"] for entry in fonts_info.values())
    fonts_licenses_ok = not missing_font_licenses
    fonts_ok = fonts_ttf_ok and fonts_licenses_ok

    kage_static = {
        "package_json": (kage_dir / "package.json").is_file(),
        "name": "",
        "version": "",
        "entry": "",
        "entry_exists": False,
        "copying_ok": (kage_dir / "COPYING").is_file(),
        "error": "",
        "ok": False,
    }
    pkg_path = kage_dir / "package.json"
    if not pkg_path.is_file():
        kage_static["error"] = "package.json missing"
    else:
        try:
            pkg = json.loads(pkg_path.read_text(encoding="utf-8-sig"))
            if not isinstance(pkg, dict):
                raise ValueError("root is not an object")
            kage_static["name"] = str(pkg.get("name", ""))
            kage_static["version"] = str(pkg.get("version", ""))
            entry_rel = _cjs_entry(pkg)
            kage_static["entry"] = entry_rel
            kage_static["entry_exists"] = bool(entry_rel) and (kage_dir / entry_rel).is_file()
            if kage_static["name"] != "@kurgm/kage-engine":
                kage_static["error"] = f"unexpected package name {kage_static['name']!r}"
            elif not entry_rel:
                kage_static["error"] = "package.json has no CJS entry"
            elif not kage_static["entry_exists"]:
                kage_static["error"] = f"CJS entry missing: {entry_rel}"
            else:
                kage_static["ok"] = True
        except Exception as exc:
            kage_static["error"] = f"package.json invalid: {exc}"

    return {
        "animcjk_ok": animcjk_ok,
        "animcjk_files": animcjk_files,
        "animcjk_hashes": animcjk_hashes,
        "animcjk_problems": animcjk_problems,
        "animcjk_manifest": str(manifest_path),
        "kage_bundled_ok": kage_static["ok"],
        "kage_bundled": kage_static,
        "bundled_fonts": bundled_fonts,
        "fonts_ok": fonts_ok,
        "fonts_ttf_ok": fonts_ttf_ok,
        "fonts_licenses_ok": fonts_licenses_ok,
        "fonts": fonts_info,
        "missing_fonts": missing_fonts,
        "missing_font_licenses": missing_font_licenses,
    }


def _node_json(node, script, arg, cwd):
    try:
        proc = subprocess.run(
            [node, "-e", script, str(arg)],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
    raw = (proc.stdout or "").strip()
    data = None
    if raw:
        try:
            data = json.loads(raw)
        except Exception:
            data = None
    if isinstance(data, dict):
        if proc.returncode != 0:
            data["ok"] = False
        return data
    err = (proc.stderr or "").strip() or raw
    if not err:
        err = f"node exited with code {proc.returncode}"
    return {"ok": False, "error": err.splitlines()[0][:300]}


def _node_version(node):
    try:
        proc = subprocess.run(
            [node, "--version"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )
    except Exception as exc:
        return "", f"failed to run node --version: {exc}"
    out = (proc.stdout or "").strip()
    if proc.returncode != 0:
        message = (proc.stderr or out or f"exit code {proc.returncode}").strip().splitlines()[0]
        return "", f"node --version failed: {message}"
    return out, ""


def check_node(skill_root: Path, cwd: Path):
    node = shutil.which("node")
    if not node:
        return {
            "ok": False,
            "found": False,
            "required": NODE_REQUIRED,
            "reason": "node not found on PATH (only needed for KAGE mode)",
            "executable": "",
            "version": "",
            "version_ok": False,
            "kage_engine_ok": False,
            "kage_engine": "",
            "kage_entry": "",
            "kage_error": "node not found",
        }
    raw_version, err = _node_version(node)
    parsed = _parse_version(raw_version) if raw_version else None
    version_ok = bool(parsed and parsed >= NODE_MIN and not err)
    result = {
        "ok": False,
        "found": True,
        "required": NODE_REQUIRED,
        "executable": node,
        "version": raw_version,
        "version_ok": version_ok,
        "kage_engine_ok": False,
        "kage_engine": "",
        "kage_entry": "",
        "kage_error": "",
    }
    if err:
        result["error"] = err
        result["reason"] = err
    elif parsed is None:
        result["reason"] = f"unable to parse Node version from {raw_version!r} (requires >=18)"
    elif not version_ok:
        result["reason"] = f"Node {raw_version} is older than required 18 (only needed for KAGE mode)"
    else:
        result["ok"] = True

    if not err:
        bundled = skill_root / "assets" / "kage-engine"
        if (bundled / "package.json").is_file():
            loaded = _node_json(node, _NODE_LOAD_BUNDLED, bundled, cwd)
            if loaded.get("ok"):
                entry = str(loaded.get("entry", ""))
                result["kage_engine_ok"] = True
                result["kage_entry"] = entry
                result["kage_version"] = str(loaded.get("version", ""))
                result["kage_engine"] = f"bundled ({entry})"
            else:
                result["kage_error"] = str(loaded.get("error", "failed to load bundled KAGE engine"))
        else:
            loaded = _node_json(node, _NODE_LOAD_CWD, "", cwd)
            if loaded.get("ok"):
                entry = str(loaded.get("entry", ""))
                result["kage_engine_ok"] = True
                result["kage_entry"] = entry
                result["kage_engine"] = f"cwd ({entry})"
            else:
                result["kage_error"] = str(loaded.get("error", "KAGE engine not installed"))
    else:
        result["kage_error"] = err
    return result


def check_ffmpeg():
    executable = shutil.which("ffmpeg")
    if not executable:
        try:
            import imageio_ffmpeg

            executable = imageio_ffmpeg.get_ffmpeg_exe()
        except Exception:
            executable = ""
    return {"ok": bool(executable), "executable": executable or ""}


def build_guidance(py, assets, node, ffmpeg, mode, ready):
    tips = []

    def add(message):
        if message and message not in tips:
            tips.append(message)

    if not py["version_ok"]:
        add(f"Python {PYTHON_REQUIRED} is required; found {py['version']}. Install a newer Python and recreate the project environment.")
    if py["missing_core"]:
        add("Install missing core Python packages: python -m pip install " + _format_pip(py["missing_core"]))
    if py["incompatible_core"]:
        add("Upgrade incompatible core Python packages: python -m pip install --upgrade " + _format_pip(py["incompatible_core"]))
    if py["missing_optional"]:
        add("Optional packages for transfer/inkcheck: python -m pip install " + _format_pip(py["missing_optional"]))
    if py["missing_core"] or py["incompatible_core"]:
        add("If the project has local dependencies (for example .deps or a venv), set PYTHONPATH or activate it before running doctor.py. Quote requirements containing > or < in PowerShell, for example \"shapely>=2\".")
    if not assets["animcjk_ok"]:
        detail = "; ".join(assets["animcjk_problems"][:4])
        add("Bundled AnimCJK data failed verification" + (f" ({detail})" if detail else "") + ". Restore assets/animcjk/ (graphicsJa.txt, graphicsJaKana.txt, manifest.json) from the release archive.")
    if not assets["fonts_ok"]:
        bad = assets["missing_fonts"] + assets["missing_font_licenses"]
        if not bad:
            bad = [name for name, entry in assets["fonts"].items() if not entry.get("ok")]
        add("Bundled fonts or OFL licenses are missing or damaged: " + ", ".join(bad) + ". Restore assets/fonts/ from the release archive.")
    if not node.get("kage_engine_ok"):
        if not node.get("found"):
            add("Node.js >= 18 is needed only for KAGE mode. Install Node 18+ if you use KAGE; the engine itself is bundled in assets/kage-engine/.")
        elif not node.get("version_ok"):
            add(f"Upgrade Node.js to >= 18 for KAGE mode (found {node.get('version') or 'unknown'}). The KAGE engine is bundled in assets/kage-engine/.")
        if not assets["kage_bundled_ok"]:
            add("Bundled KAGE engine is missing or incomplete. Restore assets/kage-engine/ (package.json and its CJS entry), or install it in the project with: npm install @kurgm/kage-engine")
        elif node.get("found") and node.get("version_ok") and node.get("kage_error"):
            add(f"Bundled KAGE engine CJS entry failed to load ({node.get('kage_error')}). Restore assets/kage-engine/ from the release archive.")
    if not ffmpeg["ok"]:
        add("ffmpeg was not found; it is optional and only needed to encode preview videos.")
    if mode != "lookup" and not ready and py["version_ok"] and assets["animcjk_ok"]:
        add("Pure glyph lookup and table verification need no external packages or Node: python -B doctor.py --mode lookup")
    return tips


def _safe_stdio():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(errors="replace")
            except Exception:
                pass


def _emit_json(report):
    payload = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    encoding = (getattr(sys.stdout, "encoding", "") or "").lower().replace("-", "").replace("_", "")
    buffer = getattr(sys.stdout, "buffer", None)
    if buffer is not None and not encoding.startswith("utf8"):
        buffer.write(payload.encode("utf-8"))
        buffer.flush()
    else:
        sys.stdout.write(payload)


def check_ja_index(node):
    from collections import Counter
    from glyph_source import BUILTIN, closure, index, run_kage
    status = {"ok": False, "present": BUILTIN.is_file()}
    try:
        library = index(BUILTIN)
        glyphs = library["glyphs"]
        counts = {
            style: dict(Counter(g.get("styles", {}).get(style, {}).get("status", "outline_only")
                                for g in glyphs.values() if g.get("locale") == "ja"))
            for style in ("mincho", "gothic")
        }
        actual = _sha256_file(BUILTIN)
        source_manifest = BUILTIN.with_name("ja-sources.json")
        expected = None
        if source_manifest.is_file():
            import json
            expected = json.loads(source_manifest.read_text(encoding="utf-8"))["index_sha256"]
        status.update(version=library["version"], sha256=actual, bytes=BUILTIN.stat().st_size,
                      records=len(library["db"]), indexed_chars=len(glyphs), coverage=counts)
        if expected is not None and expected != actual:
            raise ValueError("Japanese KAGE index SHA-256 differs from its source manifest")
        if not node.get("kage_engine_ok"):
            raise ValueError("Node/KAGE engine is unavailable for the smoke test")
        entry = glyphs["真"]
        record = closure(library["db"], entry["id"])
        jobs = [dict(id=entry["id"], face=style, groups=entry["styles"][style]["groups"])
                for style in ("mincho", "gothic")]
        checks = run_kage(record, jobs)
        if not all(len(result.get("shapes", [])) == 10 and all(result["shapes"]) for result in checks):
            raise ValueError("The two default forms of 真 must each produce ten inked strokes")
        status.update(ok=True, smoke="真: 10 Mincho / 10 Gothic")
    except (ValueError, KeyError, OSError) as exc:
        status["error"] = str(exc)
    return status


def main():
    _safe_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    parser.add_argument(
        "--mode",
        default="default",
        choices=("default", "lookup", "fonts", "transfer", "inkcheck", "kage", "all"),
        help="Which workflow to judge for readiness (default preserves core + AnimCJK exit semantics)",
    )
    args = parser.parse_args()

    cwd = Path.cwd()
    skill_root = Path(__file__).resolve().parent.parent
    py = check_python()
    assets = check_bundled_assets(skill_root)
    node = check_node(skill_root, cwd) if args.mode != "lookup" else {"skipped": True}
    ja = check_ja_index(node) if args.mode in ("default", "kage", "all") else {"skipped": True}
    ffmpeg = check_ffmpeg()

    modes = {
        "design_and_review": True,
        "animcjk_lookup": bool(py["version_ok"] and assets["animcjk_ok"]),
        "animcjk_japanese_offline": bool(py["ok"] and assets["animcjk_ok"]),
        "local_font_structure_and_recipe": bool(py["ok"] and assets["fonts_ok"]),
        "local_font_transfer_and_inkcheck": bool(
            py["ok"]
            and not py["missing_optional"]
            and assets["fonts_ok"]
            and assets["animcjk_ok"]
        ),
        "kage_engine": bool(py["ok"] and node.get("ok") and node.get("kage_engine_ok")),
    }
    if args.mode == "lookup":
        ready = modes["animcjk_lookup"]
    elif args.mode == "fonts":
        ready = modes["local_font_structure_and_recipe"]
    elif args.mode in ("transfer", "inkcheck"):
        ready = modes["local_font_transfer_and_inkcheck"]
    elif args.mode == "kage":
        ready = modes["kage_engine"] and ja["ok"]
    elif args.mode == "all":
        ready = ja["ok"] and all(value for key, value in modes.items() if key != "design_and_review")
    else:
        ready = modes["animcjk_japanese_offline"]

    guidance = build_guidance(py, assets, node, ffmpeg, args.mode, ready)
    report = {
        "skill": "wabun-motion",
        "display_name": "和文モーション",
        "skill_root": str(skill_root),
        "cwd": str(cwd),
        "mode": args.mode,
        "ready": bool(ready),
        "python": py,
        "assets": assets,
        "node": node,
        "japanese_kage": ja,
        "ffmpeg": ffmpeg,
        "modes": modes,
        "guidance": guidance,
    }

    if args.json:
        _emit_json(report)
    else:
        print(f"Skill          : {report['display_name']} ({report['skill']})")
        print(f"Skill root ($S): {report['skill_root']}")
        print(f"Working dir    : {report['cwd']}")
        print(f"Mode           : {args.mode} -> {'READY' if ready else 'NOT READY'}")
        print(f"Python         : {py['version']} ({'OK' if py['version_ok'] else 'TOO OLD, requires >=3.10'}; {'core modules OK' if py['ok'] else 'core modules NOT READY'})")
        for name, info in py["packages"].items():
            if info["ok"]:
                status = f"OK ({info['version']})"
            elif info.get("requires"):
                status = f"OUTDATED ({info.get('error')}) -> pip install --upgrade {_format_pip([info.get('pip', name)])}"
            else:
                status = f"MISSING ({info.get('error', 'import failed')}) -> pip install {info.get('pip', name)}"
            print(f"  - {name:10s} [{info['group']:17s}]: {status}")
        if assets["animcjk_ok"]:
            print("Bundled AnimCJK: OK (graphicsJa + graphicsJaKana, SHA-256 verified)")
        else:
            print("Bundled AnimCJK: FAILED -> " + ("; ".join(assets["animcjk_problems"][:4]) or "verification failed"))
        for filename, info in assets["animcjk_hashes"].items():
            if info.get("ok"):
                print(f"  - {filename}: OK ({info['bytes']} bytes, sha256 {info['sha256'][:16]}...)")
            else:
                print(f"  - {filename}: FAIL ({info.get('error', 'missing')})")
        if assets["fonts_ok"]:
            print(f"Bundled Fonts  : OK ({len(assets['fonts'])} ttf + OFL licenses) {', '.join(assets['bundled_fonts'])}")
        else:
            bad = assets["missing_fonts"] + assets["missing_font_licenses"]
            if not bad:
                bad = [name for name, entry in assets["fonts"].items() if not entry.get("ok")]
            print("Bundled Fonts  : FAILED -> " + ", ".join(bad))
        bundled_kage = assets["kage_bundled"]
        if assets["kage_bundled_ok"]:
            print(f"Bundled KAGE   : OK ({bundled_kage['name']} {bundled_kage['version']}, CJS {bundled_kage['entry']})")
        else:
            print(f"Bundled KAGE   : FAILED ({bundled_kage.get('error') or 'missing'})")
        if not ja.get("skipped"):
            print("Japanese KAGE  :", ja.get("version","unavailable"), ja.get("sha256",""))
            print("  -", ja.get("smoke",ja.get("error")), ja.get("coverage",{}))
        if node.get("skipped"):
            print("Node           : skipped in lookup mode")
        elif node.get("found"):
            version_status = "OK" if node.get("version_ok") else "TOO OLD, requires >=18"
            if node.get("kage_engine_ok"):
                kage_status = node["kage_engine"]
            else:
                kage_status = "NOT AVAILABLE -> " + (node.get("kage_error") or "missing")
            print(f"Node           : {node.get('version') or '?'} ({version_status}) | KAGE: {kage_status}")
        else:
            print("Node           : NOT FOUND (only needed for KAGE; requires >=18)")
        print(f"ffmpeg         : {ffmpeg['executable'] or 'NOT FOUND (optional, for video encoding)'}")
        print("Ready modes    :", ", ".join(name for name, value in modes.items() if value) or "(none)")
        if guidance:
            print("Guidance:")
            for tip in guidance:
                print("  - " + tip)
    raise SystemExit(0 if ready else 1)


if __name__ == "__main__":
    main()
