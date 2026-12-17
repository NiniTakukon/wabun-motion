"""Standalone regression tests for glyph.radical_groups.

Runs representative characters through preflight, layer compilation, proofing,
and the CLI, then writes reports/radicals.json.
"""
import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
REPORT_PATH = ROOT / "reports" / "radicals.json"


def _ensure_deps():
    try:
        import numpy  # noqa: F401
        import skia  # noqa: F401
        import shapely  # noqa: F401
        import fontTools  # noqa: F401
        return
    except ImportError:
        for base in (ROOT.parents[1], ROOT, Path.cwd()):
            deps = base / ".deps"
            if deps.is_dir():
                sys.path.insert(0, str(deps))
                return


_ensure_deps()
sys.path.insert(0, str(SCRIPTS))

import glyph_source  # noqa: E402
import letter  # noqa: E402
import numpy as np  # noqa: E402


def child_env():
    env = os.environ.copy()
    deps = ROOT.parents[1] / ".deps"
    if deps.is_dir():
        current = env.get("PYTHONPATH")
        env["PYTHONPATH"] = str(deps) + (os.pathsep + current if current else "")
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def run_python(script, *args):
    command = [sys.executable, "-B", "-X", "utf8", str(SCRIPTS / script), *map(str, args)]
    return subprocess.run(command, cwd=str(ROOT), env=child_env(), capture_output=True,
                          text=True, encoding="utf-8", errors="replace")


class Case:
    def __init__(self, report, ident, title, **meta):
        self.report = report
        self.row = {"id": ident, "title": title, "status": "pass", **meta, "checks": []}
        report["cases"].append(self.row)

    def check(self, name, condition, detail=None):
        ok = bool(condition)
        entry = {"name": name, "ok": ok}
        if detail is not None:
            entry["detail"] = detail
        self.row["checks"].append(entry)
        if not ok:
            self.row["status"] = "fail"
            self.row.setdefault("errors", []).append(name)
            self.report["failures"].append(f"{self.row['id']}: {name}")
        return ok

    def fail(self, message):
        self.row["status"] = "fail"
        self.row.setdefault("errors", []).append(message)
        self.report["failures"].append(f"{self.row['id']}: {message}")


def frame_row(layer, frame):
    for row in layer["frames"]:
        if row[0] == frame:
            return row
    raise KeyError(f"frame {frame} missing from layer {layer['id']}")


def anchors(paths):
    return np.vstack([np.asarray(loop, float).reshape(-1, 6)[:, :2] for loop in paths])


def layer_by_id(layers, ident):
    return next(layer for layer in layers if layer["id"] == ident)


def jsx_payload(path):
    text = path.read_text(encoding="utf-8-sig")
    start = text.rindex("})(") + 3
    end = text.rindex(");")
    return json.loads(text[start:end])


def make_kaisho_plan():
    group = lambda name, strokes, color, keys=None: {
        "name": name,
        "strokes": strokes,
        "color": color,
        **({"keys": keys, "curve": "out"} if keys else {}),
    }
    return {
        "size": [1320, 640],
        "fps": 30,
        "frames": 16,
        "settle": 12,
        "proof": [4, 8],
        "typography": {"style": "kaisho", "locale": "ja", "granularity": "stroke"},
        "glyphs": [
            {
                "char": "海",
                "count": 9,
                "box": [30, 60, 380, 480],
                "word": "radicals-kaisho",
                "radical_groups": [
                    group("氵", [1, 2, 3], [0.92, 0.24, 0.28],
                          [[0, -36, 0, 1, 1, 0, 0], [8, 0, 0, 1, 1, 0, 100]]),
                    group("每", [4, 5, 6, 7, 8, 9], [0.24, 0.62, 0.92],
                          [[2, 0, 26, 1, 1, 0, 0], [9, 0, 0, 1, 1, 0, 100]]),
                ],
                "strokes": {"2": {"name": "第二点", "color": [0.1, 0.95, 0.5]}},
            },
            {
                "char": "語",
                "count": 14,
                "box": [470, 60, 380, 480],
                "word": "radicals-kaisho",
                "radical_groups": [
                    group("言", [1, 2, 3, 4, 5, 6, 7], [0.95, 0.55, 0.15],
                          [[0, -34, 0, 1, 1, 0, 0], [8, 0, 0, 1, 1, 0, 100]]),
                    group("吾", [8, 9, 10, 11, 12, 13, 14], [0.35, 0.8, 0.45],
                          [[3, 34, 0, 1, 1, 0, 0], [10, 0, 0, 1, 1, 0, 100]]),
                ],
            },
            {
                "char": "明",
                "count": 8,
                "box": [910, 60, 380, 480],
                "word": "radicals-kaisho",
                "radical_groups": [
                    group("日", [1, 2, 3, 4], [0.9, 0.3, 0.2],
                          [[0, -28, 0, 1, 1, 0, 0], [8, 0, 0, 1, 1, 0, 100]]),
                    group("月", [5, 6, 7, 8], [0.3, 0.5, 0.9],
                          [[2, 28, 0, 1, 1, 0, 0], [10, 0, 0, 1, 1, 0, 100]]),
                ],
            },
        ],
    }


def test_compile_semantics(report):
    case = Case(report, "compile-semantics", "Mincho verified strokes apply group keys, color and name",
                char="流", style="mincho", granularity="stroke")
    plan = {
        "size": [1000, 560],
        "fps": 30,
        "frames": 16,
        "settle": 12,
        "proof": [4],
        "typography": {"style": "mincho", "locale": "ja", "granularity": "stroke"},
        "glyphs": [
            {
                "char": "流",
                "count": 10,
                "box": [250, 60, 500, 440],
                "radical_groups": [
                    {
                        "name": "氵",
                        "strokes": [1, 2, 3],
                        "color": [0.85, 0.18, 0.24],
                        "keys": [[0, -30, 0, 1, 1, 0, 0], [8, 0, 0, 1, 1, 0, 100]],
                        "curve": "out",
                        "end": 16,
                    }
                ],
                "strokes": {
                    "2": {"color": [0.0, 0.8, 0.2], "name": "第二点"},
                    "3": {"color": [0.1, 0.1, 0.9],
                          "keys": [[0, 15, 0, 1, 1, 0, 100], [8, 15, 0, 1, 1, 0, 100]]},
                },
            }
        ],
    }
    with tempfile.TemporaryDirectory(prefix="wabun-radicals-") as tmp:
        root = Path(tmp)
        preflight, glyphs = glyph_source.preflight(plan, root, validate=letter.geom)
        case.check("preflight ok", preflight.get("ok") is True, preflight)
        row = preflight["glyphs"][0]
        case.check("preflight radical_groups normalized",
                   row["radical_groups"][0]["strokes"] == [1, 2, 3]
                   and row["radical_groups"][0]["name"] == "氵",
                   row["radical_groups"])
        case.check("preflight radical_summary",
                   row["radical_summary"]["group_count"] == 1
                   and row["radical_summary"]["grouped_strokes"] == [1, 2, 3]
                   and row["radical_summary"]["ungrouped_strokes"] == [4, 5, 6, 7, 8, 9, 10],
                   row["radical_summary"])
        g, unit, info = glyphs[0]
        radical_rows = []
        layers = letter.compile_layers(glyphs, plan, radical_report=radical_rows)
        base_g = {key: value for key, value in g.items() if key not in ("radical_groups", "strokes")}
        base_layers = letter.compile_layers([(base_g, unit, info)], plan)
        ids = [layer["id"] for layer in layers]
        case.check("independent stroke layers preserved", ids == [f"1.{n}" for n in range(1, 11)], ids)
        case.check("radical report enumerates member layers",
                   len(radical_rows) == 1
                   and radical_rows[0]["strokes"] == [1, 2, 3]
                   and [entry["id"] for entry in radical_rows[0]["layers"]] == ["1.1", "1.2", "1.3"]
                   and radical_rows[0]["independent_layers"] is True
                   and radical_rows[0]["stroke_count"] == 10
                   and radical_rows[0]["pivot_source"] == "group_centroid",
                   radical_rows[0] if radical_rows else None)
        layer1, layer2, layer3, layer4 = (layer_by_id(layers, ident) for ident in ("1.1", "1.2", "1.3", "1.4"))
        base1, base2, base3, base4 = (layer_by_id(base_layers, ident) for ident in ("1.1", "1.2", "1.3", "1.4"))
        case.check("group name and color applied",
                   layer1["name"] == "01 流 01 氵" and layer1["color"] == [0.85, 0.18, 0.24],
                   {"name": layer1["name"], "color": layer1["color"]})
        case.check("per-stroke color and name override group",
                   layer2["name"] == "01 流 02 第二点" and layer2["color"] == [0.0, 0.8, 0.2],
                   {"name": layer2["name"], "color": layer2["color"]})
        case.check("per-stroke keys override while inheriting group color/name",
                   layer3["color"] == [0.1, 0.1, 0.9] and layer3["name"] == "01 流 03 氵",
                   {"name": layer3["name"], "color": layer3["color"]})
        case.check("non-member stroke keeps default color/name",
                   layer4["color"] == [0.99, 0.976, 0.93]
                   and layer4["name"] == base4["name"]
                   and "氵" not in layer4["name"],
                   {"name": layer4["name"], "color": layer4["color"]})
        row0_base, row8_base = frame_row(base1, 0), frame_row(base1, 8)
        row0, row8 = frame_row(layer1, 0), frame_row(layer1, 8)
        case.check("group keys move and fade in",
                   row0[1] == 0.0 and row8[1] == 100.0
                   and np.allclose(anchors(row0[2])[:, 0] - anchors(row0_base[2])[:, 0], -30, atol=2e-3)
                   and np.allclose(anchors(row0[2])[:, 1], anchors(row0_base[2])[:, 1], atol=2e-3)
                   and np.allclose(anchors(row8[2]), anchors(row8_base[2]), atol=2e-3),
                   {"opacity": [row0[1], row8[1]]})
        row2_0, row2_8 = frame_row(layer2, 0), frame_row(layer2, 8)
        row2_0_base = frame_row(base2, 0)
        case.check("override stroke inherits group keys",
                   row2_0[1] == 0.0 and row2_8[1] == 100.0
                   and np.allclose(anchors(row2_0[2])[:, 0] - anchors(row2_0_base[2])[:, 0], -30, atol=2e-3),
                   {"opacity": [row2_0[1], row2_8[1]]})
        row3_0, row3_8 = frame_row(layer3, 0), frame_row(layer3, 8)
        row3_0_base, row3_8_base = frame_row(base3, 0), frame_row(base3, 8)
        case.check("stroke keys override group keys",
                   row3_0[1] == 100.0
                   and np.allclose(anchors(row3_0[2])[:, 0] - anchors(row3_0_base[2])[:, 0], 15, atol=2e-3)
                   and np.allclose(anchors(row3_8[2])[:, 0] - anchors(row3_8_base[2])[:, 0], 15, atol=2e-3),
                   {"opacity": row3_0[1]})
        case.check("group end bounds layer frames",
                   layer1["frames"][0][0] == 0 and layer1["frames"][-1][0] == 15,
                   [layer1["frames"][0][0], layer1["frames"][-1][0]])
        case.check("non-member geometry unchanged",
                   np.allclose(anchors(frame_row(layer4, 0)[2]), anchors(frame_row(base4, 0)[2]), atol=1e-9))
        case.row["layers"] = len(layers)
        case.row["groups"] = radical_rows


def test_shared_pivot(report):
    case = Case(report, "shared-pivot", "Group rotation shares centroid or explicit pivot",
                char="音", style="mincho", granularity="stroke")
    plan = {
        "size": [1200, 700],
        "fps": 30,
        "frames": 10,
        "settle": 8,
        "proof": [2],
        "typography": {"style": "mincho", "locale": "ja", "granularity": "stroke"},
        "glyphs": [{"char": "音", "count": 9, "box": [350, 100, 500, 500]}],
    }
    with tempfile.TemporaryDirectory(prefix="wabun-radicals-") as tmp:
        preflight, glyphs = glyph_source.preflight(plan, Path(tmp), validate=letter.geom)
        case.check("preflight ok", preflight.get("ok") is True, preflight.get("glyphs"))
        g, unit, info = glyphs[0]
        base_layers = letter.compile_layers([(dict(g), unit, info)], plan)
        baseline = {n: anchors(frame_row(layer_by_id(base_layers, f"1.{n}"), 6)[2]) for n in range(1, 10)}
        default_pivot = np.vstack([baseline[n] for n in range(1, 6)]).mean(0)
        degrees = 90
        c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
        rotation = np.array([[c, s], [-s, c]])
        offset = np.array([7.0, -9.0])
        keys = [[0, 0, 0, 1, 1, 0, 100], [6, 7, -9, 1, 1, 90, 100]]
        groups = [
            {"name": "立", "strokes": [1, 2, 3, 4, 5], "color": [0.9, 0.5, 0.2], "keys": keys, "end": 9},
            {"name": "日", "strokes": [6, 7, 8, 9], "color": [0.2, 0.7, 0.4]},
        ]
        anim_g = dict(g, radical_groups=groups)
        rows = []
        layers = letter.compile_layers([(anim_g, unit, info)], plan, radical_report=rows)
        expected_default = {}
        for n in range(1, 6):
            expected_default[n] = (baseline[n] - default_pivot) @ rotation + default_pivot + offset
        geometry_ok = all(
            np.allclose(anchors(frame_row(layer_by_id(layers, f"1.{n}"), 6)[2]), expected_default[n], atol=4e-3)
            for n in range(1, 6)
        )
        case.check("rotation uses shared group centroid pivot", geometry_ok)
        case.check("group without keys keeps member geometry",
                   all(np.allclose(anchors(frame_row(layer_by_id(layers, f"1.{n}"), 6)[2]), baseline[n], atol=1e-9)
                       for n in range(6, 10)))
        case.check("color-only group still sets name and color",
                   layer_by_id(layers, "1.6")["color"] == [0.2, 0.7, 0.4]
                   and layer_by_id(layers, "1.6")["name"].endswith("日"),
                   {"name": layer_by_id(layers, "1.6")["name"], "color": layer_by_id(layers, "1.6")["color"]})
        case.check("end=9 stops layer before frame 9",
                   layer_by_id(layers, "1.1")["frames"][-1][0] == 8,
                   layer_by_id(layers, "1.1")["frames"][-1][0])
        case.check("reported pivot matches shared centroid",
                   np.allclose(rows[0]["pivot"], default_pivot, atol=2e-3) and rows[0]["pivot_source"] == "group_centroid",
                   {"reported": rows[0]["pivot"], "computed": default_pivot.round(4).tolist()})
        fixed_pivot = np.array([120.0, 260.0])
        fixed_g = dict(g, radical_groups=[
            {"name": "立", "strokes": [1, 2, 3, 4, 5], "pivot": [120, 260], "keys": keys}
        ])
        fixed_rows = []
        fixed_layers = letter.compile_layers([(fixed_g, unit, info)], plan, radical_report=fixed_rows)
        expected_fixed = {n: (baseline[n] - fixed_pivot) @ rotation + fixed_pivot + offset for n in range(1, 6)}
        case.check("explicit group pivot drives rotation",
                   all(np.allclose(anchors(frame_row(layer_by_id(fixed_layers, f"1.{n}"), 6)[2]),
                                   expected_fixed[n], atol=4e-3) for n in range(1, 6))
                   and fixed_rows[0]["pivot"] == [120.0, 260.0]
                   and fixed_rows[0]["pivot_source"] == "group",
                   fixed_rows[0]["pivot"])
        case.row["groups"] = rows


def test_kaisho_cli(report):
    case = Case(report, "kaisho-cli", "AnimCJK kaisho reps: 海, 語, 明 end-to-end",
                chars=["海", "語", "明"], style="kaisho", granularity="stroke")
    plan = make_kaisho_plan()
    with tempfile.TemporaryDirectory(prefix="wabun-radicals-") as tmp:
        root = Path(tmp)
        plan_path, out = root / "plan.json", root / "out"
        plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
        proc = run_python("letter.py", plan_path, out)
        case.check("letter.py exit 0", proc.returncode == 0, {"stderr": proc.stderr[-500:]})
        artifacts = {name: (out / name).is_file() for name in
                     ("segments.json", "sources.json", "check.json", "Build.jsx")}
        artifacts["proof-0004.png"] = (out / "proof-0004.png").is_file()
        artifacts["proof-0012.png"] = (out / "proof-0012.png").is_file()
        case.check("all outputs written", all(artifacts.values()), artifacts)
        if not all(artifacts.values()):
            return
        sources = json.loads((out / "sources.json").read_text(encoding="utf-8"))
        case.check("preflight report ok", sources.get("ok") is True, sources.get("warnings"))
        summaries_ok = all(
            row["radical_summary"]["group_count"] == 2
            and len(row["radical_groups"]) == 2
            and row["radical_summary"]["ungrouped_strokes"] == []
            for row in sources["glyphs"]
        )
        case.check("sources.json reports radical groups and summary", summaries_ok,
                   [row["radical_summary"] for row in sources["glyphs"]])
        check = json.loads((out / "check.json").read_text(encoding="utf-8"))
        case.check("31 independent layers preserved", check["layers"] == 31 and len(check["visible_at_settle"]) == 31,
                   {"layers": check["layers"], "visible": len(check["visible_at_settle"])})
        radicals = check.get("radicals", {})
        case.check("check.json radicals report independent layers",
                   radicals.get("independent_layers") is True
                   and radicals.get("problems") == {}
                   and len(radicals.get("groups", [])) == 6
                   and all(group["independent_layers"] for group in radicals.get("groups", [])),
                   radicals.get("problems"))
        flagged = [key for key in check.get("review", {})
                   if key.startswith("radical ") or key.startswith("absent ") or key.startswith("cropped ")]
        case.check("no radical/absent/cropped review flags", not flagged, check.get("review"))
        data = jsx_payload(out / "Build.jsx")
        layers = data["layers"]
        case.check("Build.jsx keeps 31 independent layers", len(layers) == 31, len(layers))
        by_id = {layer["id"]: layer for layer in layers}
        case.check("海 group names and colors applied",
                   by_id["1.1"]["name"] == "01 海 01 氵"
                   and by_id["1.1"]["color"] == [0.92, 0.24, 0.28]
                   and by_id["1.3"]["name"] == "01 海 03 氵"
                   and by_id["1.4"]["name"] == "01 海 04 每"
                   and by_id["1.9"]["color"] == [0.24, 0.62, 0.92],
                   [by_id[k]["name"] for k in ("1.1", "1.3", "1.4", "1.9")])
        case.check("per-stroke override applied in Build.jsx",
                   by_id["1.2"]["name"] == "01 海 02 第二点"
                   and by_id["1.2"]["color"] == [0.1, 0.95, 0.5],
                   {"name": by_id["1.2"]["name"], "color": by_id["1.2"]["color"]})
        case.check("group keyframes reach AE layers",
                   by_id["1.1"]["frames"][0][0] == 0 and by_id["1.1"]["frames"][0][1] == 0.0
                   and by_id["1.1"]["frames"][-1][1] == 100.0
                   and by_id["1.4"]["frames"][0][0] == 2 and by_id["1.4"]["frames"][0][1] == 0.0,
                   {"1.1 first": by_id["1.1"]["frames"][0], "1.4 first": by_id["1.4"]["frames"][0]})
        case.check("語 and 明 group names/colors applied",
                   by_id["2.1"]["name"] == "02 語 01 言"
                   and by_id["2.8"]["name"] == "02 語 08 吾"
                   and by_id["2.8"]["color"] == [0.35, 0.8, 0.45]
                   and by_id["3.1"]["name"] == "03 明 01 日"
                   and by_id["3.5"]["name"] == "03 明 05 月"
                   and by_id["3.5"]["color"] == [0.3, 0.5, 0.9],
                   [by_id[k]["name"] for k in ("2.1", "2.8", "3.1", "3.5")])
        case.row["review"] = check.get("review", {})
        case.row["group_count"] = len(radicals.get("groups", []))


def test_kage_candidate_cli(report):
    case = Case(report, "kage-candidate-cli", "KAGE candidate 花 applies radical groups to 7 motion units",
                char="花", style="mincho", granularity="candidate")
    plan = {
        "size": [960, 540],
        "fps": 30,
        "frames": 14,
        "settle": 10,
        "proof": [4],
        "typography": {"style": "mincho", "locale": "ja", "granularity": "candidate"},
        "glyphs": [
            {
                "char": "花",
                "count": 7,
                "box": [280, 60, 400, 420],
                "radical_groups": [
                    {"name": "艹", "strokes": [1, 2, 3], "color": [0.2, 0.75, 0.35],
                     "keys": [[0, -20, 0, 1, 1, 0, 0], [7, 0, 0, 1, 1, 0, 100]]},
                    {"name": "化", "strokes": [4, 5, 6, 7], "color": [0.9, 0.45, 0.2],
                     "keys": [[2, 20, 0, 1, 1, 0, 0], [9, 0, 0, 1, 1, 0, 100]]},
                ],
            }
        ],
    }
    with tempfile.TemporaryDirectory(prefix="wabun-radicals-") as tmp:
        root = Path(tmp)
        plan_path, out = root / "plan.json", root / "out"
        plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
        proc = run_python("letter.py", plan_path, out)
        case.check("letter.py exit 0", proc.returncode == 0, {"stderr": proc.stderr[-500:]})
        if proc.returncode:
            return
        sources = json.loads((out / "sources.json").read_text(encoding="utf-8"))
        row = sources["glyphs"][0]
        case.check("candidate group status reported",
                   sources.get("ok") is True and row["group_status"] == "candidate" and row["count"] == 7,
                   {"ok": sources.get("ok"), "group_status": row.get("group_status"), "count": row.get("count")})
        check = json.loads((out / "check.json").read_text(encoding="utf-8"))
        radicals = check.get("radicals", {})
        case.check("7 independent layers with 2 radical groups",
                   check["layers"] == 7 and len(check["visible_at_settle"]) == 7
                   and radicals.get("independent_layers") is True
                   and len(radicals.get("groups", [])) == 2
                   and check.get("review") == {},
                   {"layers": check["layers"], "review": check.get("review")})
        data = jsx_payload(out / "Build.jsx")
        by_id = {layer["id"]: layer for layer in data["layers"]}
        case.check("candidate layer names/colors applied",
                   by_id["1.1"]["name"] == "01 花 01 艹"
                   and by_id["1.3"]["color"] == [0.2, 0.75, 0.35]
                   and by_id["1.4"]["name"] == "01 花 04 化"
                   and by_id["1.7"]["color"] == [0.9, 0.45, 0.2],
                   [by_id[k]["name"] for k in ("1.1", "1.4")])


def test_legacy_cli(report):
    case = Case(report, "legacy-cli", "Legacy KAGE 月 plan supports radical_groups without typography",
                char="月", style="mincho", granularity="legacy")
    plan = {
        "db": str((ROOT / "references" / "moonlight-glyphs.json").resolve()),
        "size": [960, 540],
        "fps": 30,
        "frames": 12,
        "settle": 8,
        "proof": [4],
        "glyphs": [
            {
                "char": "月",
                "count": 4,
                "box": [280, 60, 400, 420],
                "radical_groups": [
                    {"name": "月身", "strokes": [1, 2], "color": [0.9, 0.4, 0.2],
                     "keys": [[0, 0, 0, 1, 1, 0, 0], [6, 0, 0, 1, 1, 0, 100]]},
                    {"name": "内横", "strokes": [3, 4], "color": [0.25, 0.55, 0.9]},
                ],
            }
        ],
    }
    with tempfile.TemporaryDirectory(prefix="wabun-radicals-") as tmp:
        root = Path(tmp)
        plan_path, out = root / "plan.json", root / "out"
        plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
        proc = run_python("letter.py", plan_path, out)
        case.check("letter.py exit 0", proc.returncode == 0, {"stderr": proc.stderr[-500:]})
        if proc.returncode:
            return
        segments = json.loads((out / "segments.json").read_text(encoding="utf-8"))
        case.check("legacy segments.json reports radical summary",
                   segments[0].get("radical_summary", {}).get("group_count") == 2
                   and segments[0].get("radical_summary", {}).get("grouped_strokes") == [1, 2, 3, 4],
                   segments[0].get("radical_summary"))
        check = json.loads((out / "check.json").read_text(encoding="utf-8"))
        radicals = check.get("radicals", {})
        case.check("legacy check.json reports independent layers",
                   check["layers"] == 4 and radicals.get("independent_layers") is True
                   and len(radicals.get("groups", [])) == 2 and check.get("review") == {},
                   {"layers": check["layers"], "review": check.get("review")})
        data = jsx_payload(out / "Build.jsx")
        by_id = {layer["id"]: layer for layer in data["layers"]}
        case.check("legacy layer names/colors/keyframes applied",
                   by_id["1.1"]["name"] == "01 月 01 月身"
                   and by_id["1.1"]["color"] == [0.9, 0.4, 0.2]
                   and by_id["1.3"]["name"] == "01 月 03 内横"
                   and by_id["1.3"]["color"] == [0.25, 0.55, 0.9]
                   and by_id["1.1"]["frames"][0][1] == 0.0
                   and by_id["1.1"]["frames"][-1][1] == 100.0,
                   {"name": by_id["1.1"]["name"], "frames": [by_id["1.1"]["frames"][0], by_id["1.1"]["frames"][-1]]})


def test_validation(report):
    case = Case(report, "validation", "radical_groups validation and preflight error reporting")
    valid_glyph = {"radical_groups": [
        {"name": " 氵 ", "strokes": [3, 1, 2], "color": [0.9, 0.2, 0.1],
         "keys": [[0, 0, 0, 1, 1, 0, 0], [4, 10, 0, 1, 1, 0, 100]],
         "curve": "out", "end": 8, "pivot": [10, 20]}
    ]}
    groups = glyph_source.validate_radical_groups(valid_glyph, 5, 10)
    case.check("valid definition normalized",
               groups == [{"strokes": [1, 2, 3], "name": "氵", "color": [0.9, 0.2, 0.1],
                           "keys": [[0, 0, 0, 1, 1, 0, 0], [4, 10, 0, 1, 1, 0, 100]],
                           "curve": "out", "end": 8, "pivot": [10.0, 20.0]}],
               groups)
    invalid = [
        ("not-array", {"radical_groups": {}}, 5, 10, "radical_groups"),
        ("group-not-object", {"radical_groups": ["x"]}, 5, 10, "radical_group"),
        ("unknown-field", {"radical_groups": [{"strokes": [1], "extra": 1}]}, 5, 10, "radical_group"),
        ("missing-strokes", {"radical_groups": [{"name": "x"}]}, 5, 10, "radical_strokes"),
        ("empty-strokes", {"radical_groups": [{"strokes": []}]}, 5, 10, "radical_strokes"),
        ("stroke-zero", {"radical_groups": [{"strokes": [0]}]}, 5, 10, "radical_strokes"),
        ("stroke-out-of-range", {"radical_groups": [{"strokes": [6]}]}, 5, 10, "radical_strokes"),
        ("stroke-duplicate", {"radical_groups": [{"strokes": [1, 1]}]}, 5, 10, "radical_strokes"),
        ("stroke-string", {"radical_groups": [{"strokes": ["1"]}]}, 5, 10, "radical_strokes"),
        ("stroke-bool", {"radical_groups": [{"strokes": [True]}]}, 5, 10, "radical_strokes"),
        ("overlap", {"radical_groups": [{"strokes": [1, 2]}, {"strokes": [2, 3]}]}, 5, 10, "radical_overlap"),
        ("bad-name", {"radical_groups": [{"strokes": [1], "name": "   "}]}, 5, 10, "radical_name"),
        ("name-not-string", {"radical_groups": [{"strokes": [1], "name": 3}]}, 5, 10, "radical_name"),
        ("bad-color-length", {"radical_groups": [{"strokes": [1], "color": [1, 0]}]}, 5, 10, "radical_color"),
        ("bad-color-range", {"radical_groups": [{"strokes": [1], "color": [1.2, 0, 0]}]}, 5, 10, "radical_color"),
        ("bad-color-bool", {"radical_groups": [{"strokes": [1], "color": [True, 0, 0]}]}, 5, 10, "radical_color"),
        ("empty-keys", {"radical_groups": [{"strokes": [1], "keys": []}]}, 5, 10, "radical_keys"),
        ("keys-width", {"radical_groups": [{"strokes": [1], "keys": [[0, 0, 0, 1, 1, 0]]}]}, 5, 10, "radical_keys"),
        ("keys-order", {"radical_groups": [{"strokes": [1], "keys": [[4, 0, 0, 1, 1, 0, 100], [2, 0, 0, 1, 1, 0, 100]]}]}, 5, 10, "radical_keys"),
        ("keys-negative-frame", {"radical_groups": [{"strokes": [1], "keys": [[-1, 0, 0, 1, 1, 0, 100]]}]}, 5, 10, "radical_keys"),
        ("keys-past-frames", {"radical_groups": [{"strokes": [1], "keys": [[10, 0, 0, 1, 1, 0, 100]]}]}, 5, 10, "radical_keys"),
        ("keys-scale", {"radical_groups": [{"strokes": [1], "keys": [[0, 0, 0, 0, 1, 0, 100]]}]}, 5, 10, "radical_keys"),
        ("keys-opacity", {"radical_groups": [{"strokes": [1], "keys": [[0, 0, 0, 1, 1, 0, 101]]}]}, 5, 10, "radical_keys"),
        ("bad-curve", {"radical_groups": [{"strokes": [1], "curve": "bounce"}]}, 5, 10, "radical_curve"),
        ("end-before-key", {"radical_groups": [{"strokes": [1], "keys": [[0, 0, 0, 1, 1, 0, 100], [6, 0, 0, 1, 1, 0, 100]], "end": 6}]}, 5, 10, "radical_end"),
        ("end-past-frames", {"radical_groups": [{"strokes": [1], "end": 11}]}, 5, 10, "radical_end"),
        ("end-float", {"radical_groups": [{"strokes": [1], "end": 5.5}]}, 5, 10, "radical_end"),
        ("bad-pivot", {"radical_groups": [{"strokes": [1], "pivot": [1]}]}, 5, 10, "radical_pivot"),
        ("pivot-bool", {"radical_groups": [{"strokes": [1], "pivot": [True, 2]}]}, 5, 10, "radical_pivot"),
    ]
    details = []
    for name, glyph, count, frames, expected_code in invalid:
        actual_code = None
        try:
            glyph_source.validate_radical_groups(glyph, count, frames)
        except glyph_source.GlyphError as exc:
            actual_code = exc.code
        ok = actual_code == expected_code
        entry = {"name": name, "expected_code": expected_code, "actual_code": actual_code, "ok": ok}
        details.append(entry)
        report["validation"].append(entry)
        case.check("reject " + name, ok, entry)

    bad_plan = {
        "size": [960, 540], "fps": 30, "frames": 12, "settle": 8,
        "typography": {"style": "kaisho", "locale": "ja", "granularity": "stroke"},
        "glyphs": [{
            "char": "海", "count": 9, "box": [200, 60, 480, 420],
            "radical_groups": [{"name": "氵", "strokes": [1, 2, 3, 10], "color": [0.9, 0.2, 0.2]}],
        }],
    }
    with tempfile.TemporaryDirectory(prefix="wabun-radicals-") as tmp:
        root = Path(tmp)
        preflight, loaded = glyph_source.preflight(bad_plan, root, validate=letter.geom)
        row = preflight["glyphs"][0]
        case.check("preflight reports out-of-range radical stroke",
                   preflight.get("ok") is False and row.get("code") == "radical_strokes"
                   and "outside 1..9" in row.get("error", "") and loaded == [],
                   {"code": row.get("code"), "error": row.get("error")})
        overlap_plan = json.loads(json.dumps(bad_plan))
        overlap_plan["glyphs"][0]["radical_groups"] = [
            {"name": "A", "strokes": [1, 2]}, {"name": "B", "strokes": [2, 3]}
        ]
        preflight, _ = glyph_source.preflight(overlap_plan, root, validate=letter.geom)
        case.check("preflight reports overlapping radical groups",
                   preflight.get("ok") is False and preflight["glyphs"][0].get("code") == "radical_overlap",
                   preflight["glyphs"][0].get("code"))
        plan_path = root / "bad.json"
        plan_path.write_text(json.dumps(bad_plan, ensure_ascii=False), encoding="utf-8")
        proc = run_python("glyph_source.py", plan_path)
        try:
            cli_report = json.loads(proc.stdout)
        except json.JSONDecodeError:
            cli_report = {}
        case.check("glyph_source CLI exits 1 with JSON error report",
                   proc.returncode == 1 and cli_report.get("ok") is False
                   and cli_report["glyphs"][0].get("code") == "radical_strokes",
                   {"returncode": proc.returncode, "code": cli_report.get("glyphs", [{}])[0].get("code")})
        letter_plan = json.loads(json.dumps(bad_plan))
        letter_plan["typography"] = {"style": "mincho", "locale": "ja", "granularity": "candidate"}
        letter_plan["glyphs"][0].update(char="花", count=7, box=[280, 60, 400, 420],
                                        radical_groups=[{"name": "艹", "strokes": [1, 2, 3, 8]}])
        lp, lout = root / "bad-letter.json", root / "bad-out"
        lp.write_text(json.dumps(letter_plan, ensure_ascii=False), encoding="utf-8")
        proc = run_python("letter.py", lp, lout)
        case.check("letter.py exits 2 before creating output on invalid radical_groups",
                   proc.returncode == 2 and not lout.exists() and "radical_strokes" in proc.stderr,
                   {"returncode": proc.returncode, "output_exists": lout.exists()})
    case.row["rejected_cases"] = len(details)


def main():
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "schema": 1,
        "skill": "wabun-motion",
        "feature": "glyph.radical_groups",
        "cases": [],
        "validation": [],
        "failures": [],
    }
    for test in (test_compile_semantics, test_shared_pivot, test_kaisho_cli,
                 test_kage_candidate_cli, test_legacy_cli, test_validation):
        try:
            test(report)
        except Exception as exc:  # Keep writing a report when a case crashes.
            report["failures"].append(f"{test.__name__}: {type(exc).__name__}: {exc}")
            report["cases"].append({
                "id": test.__name__, "title": test.__name__, "status": "error",
                "errors": [f"{type(exc).__name__}: {exc}"], "checks": [],
            })
    passed = sum(case["status"] == "pass" for case in report["cases"])
    validation_passed = sum(item["ok"] for item in report["validation"])
    characters = sorted({case.get("char") for case in report["cases"] if case.get("char")}
                        | {char for case in report["cases"] for char in case.get("chars", [])})
    report["summary"] = {
        "ok": not report["failures"] and passed == len(report["cases"])
              and validation_passed == len(report["validation"]),
        "cases": len(report["cases"]),
        "passed_cases": passed,
        "failed_cases": len(report["cases"]) - passed,
        "validation_checks": len(report["validation"]),
        "passed_validation": validation_passed,
        "failed_validation": len(report["validation"]) - validation_passed,
        "representative_characters": characters,
    }
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{passed}/{len(report['cases'])} cases passed; "
          f"{validation_passed}/{len(report['validation'])} validation checks passed; "
          f"report: {REPORT_PATH}")
    if report["failures"]:
        for failure in report["failures"]:
            print("FAIL:", failure)
    return 0 if report["summary"]["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
