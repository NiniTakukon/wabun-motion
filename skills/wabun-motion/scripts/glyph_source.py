"""Resolve an explicit typography plan and report every glyph before rendering."""
import argparse
from collections import defaultdict
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess

SKILL = Path(__file__).resolve().parent.parent
BUILTIN = SKILL / "assets/glyphwiki/ja-index.json"
GROUP_RULE = "kage-0.7.0-segments-v1"
KAGE_STYLES = {"mincho", "gothic"}
STYLES = KAGE_STYLES | {"kaisho", "font", "svg"}
LEVELS = {"stroke", "whole", "component", "candidate"}
ROOT_ID = re.compile(r"u([0-9a-f]{4,6})(?:-[a-z0-9-]+)?(?:@[1-9][0-9]*)?$")
RADICAL_FIELDS = {"strokes", "name", "color", "keys", "curve", "end", "pivot"}
CURVES = {"out", "in", "smooth", "linear", "hold"}


class GlyphError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def digest(records):
    data = json.dumps(records, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(data.encode("ascii")).hexdigest()


def closure(db, glyph):
    """Return the exact dependency set. Historical names are never normalized."""
    done = {}

    def walk(key, chain):
        trace = " -> ".join((*chain, key))
        if key in chain:
            raise GlyphError("cycle", trace)
        if key in done:
            return
        if key not in db:
            code = "missing_history" if "@" in key else ("missing_component" if chain else "missing_root")
            raise GlyphError(code, trace)
        data = db[key]
        if not isinstance(data, str) or not data.strip():
            raise GlyphError("empty_definition", trace)
        for row in data.split("$"):
            fields = row.split(":")
            if fields[0] == "99":
                if len(fields) < 8 or not fields[7]:
                    raise GlyphError("invalid_component", trace + ": " + row)
                walk(fields[7], (*chain, key))
        done[key] = data

    walk(glyph, ())
    return done


@lru_cache(maxsize=4)
def index(path):
    if not path.is_file():
        raise GlyphError("missing_index", "Japanese KAGE index unavailable. Restore assets/glyphwiki/ja-index.json.")
    data = read(path)
    if data.get("schema") != 1:
        raise GlyphError("index_version", "Unsupported Japanese KAGE index schema.")
    return data


def run_kage(db, jobs, frames=None):
    proc = subprocess.run(["node", str(SKILL / "scripts/kage.cjs")],
                          input=json.dumps({"db": db, "jobs": jobs, "audit": True, "frames":frames}),
                          encoding="utf-8", capture_output=True)
    if proc.returncode:
        raise GlyphError("engine_failed", proc.stderr.strip() or "KAGE engine failed.")
    return json.loads(proc.stdout)


def resolve_settings(plan, glyph):
    project = plan.get("typography", {})
    if not isinstance(project,dict):
        raise GlyphError("typography", "typography must be an object.")
    roles = project.get("roles", {})
    role = glyph.get("role", "body")
    if role != "body" and role not in roles and "typography" not in glyph:
        raise GlyphError("undefined_role", f"Set typography for role {role!r}.")
    settings = {**project, **roles.get(role, {}), **glyph.get("typography", {})}
    if glyph.get("file") or settings.get("file"):
        settings["style"] = "font"
    style = settings.get("style")
    locale = settings.get("locale", "ja")
    level = settings.get("granularity", "stroke")
    if style not in STYLES or level not in LEVELS:
        raise GlyphError("typography", "Specify a supported typography.style and granularity.")
    if style != "font" and locale != "ja":
        raise GlyphError("locale", "The built-in outlines support locale 'ja'. Select a regional font for other locales.")
    if level == "component" and style != "font":
        raise GlyphError("granularity", "Component mode uses the connected regions of a specified font.")
    if level == "candidate" and style not in KAGE_STYLES:
        raise GlyphError("granularity", "Candidate mode previews KAGE grouping proposals.")
    return settings, style, locale, level, role


def check_count(glyph, actual):
    if "count" in glyph and (type(glyph["count"]) is not int or glyph["count"] != actual):
        raise GlyphError("count", f"Asserted count {glyph['count']!r}; resolved {actual}. Check the source and motion unit.")
    glyph.setdefault("count", actual)


def _finite_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _radical_keys(keys, frames, label):
    if not isinstance(keys, (list, tuple)) or not keys:
        raise GlyphError("radical_keys", f"{label}: keys must be a nonempty array of [frame,dx,dy,sx,sy,deg,opacity].")
    result, previous = [], None
    for index, row in enumerate(keys, 1):
        if (not isinstance(row, (list, tuple)) or len(row) != 7
                or not all(_finite_number(value) for value in row)):
            raise GlyphError("radical_keys", f"{label}: key {index} must contain seven finite numbers.")
        frame = row[0]
        if not float(frame).is_integer() or frame < 0:
            raise GlyphError("radical_keys", f"{label}: key {index} frame must be a nonnegative integer.")
        frame = int(frame)
        if previous is not None and frame <= previous:
            raise GlyphError("radical_keys", f"{label}: key frames must strictly increase.")
        if frames is not None and frame >= frames:
            raise GlyphError("radical_keys", f"{label}: key {index} frame {frame} is outside plan frames (0..{frames - 1}).")
        if row[3] <= 0 or row[4] <= 0:
            raise GlyphError("radical_keys", f"{label}: key {index} needs positive scales.")
        if not 0 <= row[6] <= 100:
            raise GlyphError("radical_keys", f"{label}: key {index} opacity must be 0..100.")
        previous = frame
        result.append([frame, *row[1:]])
    return result


def validate_radical_groups(glyph, count, frames=None):
    """Validate glyph.radical_groups against resolved strokes and return normalized groups."""
    raw = glyph.get("radical_groups")
    if raw is None:
        return []
    if not isinstance(raw, (list, tuple)):
        raise GlyphError("radical_groups", "radical_groups must be an array of group objects.")
    if type(count) is not int or count < 1:
        raise GlyphError("radical_groups", "Resolved stroke count must be a positive integer.")
    groups, used = [], {}
    for index, item in enumerate(raw, 1):
        label = f"radical_groups[{index}]"
        if not isinstance(item, dict):
            raise GlyphError("radical_group", f"{label} must be an object.")
        unknown = sorted(set(item) - RADICAL_FIELDS)
        if unknown:
            raise GlyphError("radical_group", f"{label} has unsupported field(s): {', '.join(unknown)}.")
        if "strokes" not in item:
            raise GlyphError("radical_strokes", f"{label} requires a nonempty strokes array.")
        strokes = item["strokes"]
        if not isinstance(strokes, (list, tuple)) or not strokes:
            raise GlyphError("radical_strokes", f"{label}: strokes must be a nonempty array of stroke numbers.")
        cleaned = []
        for number in strokes:
            if type(number) is not int or not 1 <= number <= count:
                raise GlyphError("radical_strokes", f"{label}: stroke {number!r} is outside 1..{count}.")
            if number in cleaned:
                raise GlyphError("radical_strokes", f"{label}: duplicate stroke {number}.")
            if number in used:
                raise GlyphError("radical_overlap", f"{label}: stroke {number} is already in radical_groups[{used[number]}].")
            cleaned.append(number)
        cleaned.sort()
        group = {"strokes": cleaned}
        if "name" in item:
            name = item["name"]
            if not isinstance(name, str) or not name.strip():
                raise GlyphError("radical_name", f"{label}: name must be a nonempty string.")
            group["name"] = name.strip()
        if "color" in item:
            color = item["color"]
            if (not isinstance(color, (list, tuple)) or len(color) != 3
                    or not all(_finite_number(value) and 0 <= value <= 1 for value in color)):
                raise GlyphError("radical_color", f"{label}: color must contain three finite numbers in 0..1.")
            group["color"] = [float(value) for value in color]
        if "keys" in item:
            group["keys"] = _radical_keys(item["keys"], frames, label)
        if "curve" in item:
            curve = item["curve"]
            if curve not in CURVES:
                raise GlyphError("radical_curve", f"{label}: curve must be one of {', '.join(sorted(CURVES))}.")
            group["curve"] = curve
        last_key = group["keys"][-1][0] if "keys" in group else 0
        if "end" in item:
            end = item["end"]
            if type(end) is not int or end <= last_key or (frames is not None and end > frames):
                limit = f" and at most {frames}" if frames is not None else ""
                raise GlyphError("radical_end", f"{label}: end must be an integer greater than {last_key}{limit}.")
            group["end"] = end
        if "pivot" in item:
            pivot = item["pivot"]
            if (not isinstance(pivot, (list, tuple)) or len(pivot) != 2
                    or not all(_finite_number(value) for value in pivot)):
                raise GlyphError("radical_pivot", f"{label}: pivot must contain two finite coordinates.")
            group["pivot"] = [float(value) for value in pivot]
        for number in cleaned:
            used[number] = index
        groups.append(group)
    return groups


def radical_group_summary(groups, count):
    """Return a compact per-glyph report of how radical groups cover strokes."""
    covered = sorted(number for group in groups for number in group["strokes"])
    marked = set(covered)
    return {
        "group_count": len(groups),
        "grouped_strokes": covered,
        "ungrouped_strokes": [number for number in range(1, count + 1) if number not in marked],
        "groups": [
            {
                "name": group.get("name"),
                "strokes": list(group["strokes"]),
                "has_keys": "keys" in group,
                "key_count": len(group.get("keys", [])),
                "has_color": "color" in group,
                "has_name": "name" in group,
                "has_pivot": "pivot" in group,
            }
            for group in groups
        ],
    }


def entry_for(plan, g, root, style, level, builtin_path):
    char = g["char"]
    if "db" in plan or "db" in g:
        name = g.get("db", plan.get("db"))
        path = root / name
        if not path.is_file():
            bundled = SKILL / "assets/glyphwiki" / Path(name).name
            if bundled.is_file() and len(Path(name).parts) == 1:
                path = bundled
        records = read(path)
        gid = g.get("id", f"u{ord(char):04x}")
        match = ROOT_ID.fullmatch(gid)
        if not match or int(match[1],16) != ord(char) or re.search(r"-(?:g|t|k|v|h|kp)(?:[-@]|$)", gid):
            raise GlyphError("regional_id", f"Confirm the Japanese ID of {char}; got {gid}.")
        return records, {"id": gid}, str(name), {}
    library = index(builtin_path)
    entry = library["glyphs"].get(char)
    if not entry:
        raise GlyphError("missing_glyph", f"No indexed Japanese {style} shape for U+{ord(char):04X}. Supply a compatible source explicitly.")
    if g.get("id", entry["id"]) != entry["id"]:
        raise GlyphError("regional_id", "Use the indexed Japanese ID or explicitly supply a database.")
    return library["db"], entry, "assets/glyphwiki/ja-index.json", entry.get("styles", {}).get(style, {})


def prepare_kage(plan, g, root, style, level, builtin_path, report):
    if g.get("face",style) in KAGE_STYLES - {style}:
        raise GlyphError("style_conflict", "Set typography.style to the intended KAGE face.")
    db, entry, source, verified = entry_for(plan, g, root, style, level, builtin_path)
    gid = entry["id"]
    report.update(glyph_id=gid, outline_source=source)
    if entry.get("locale") not in (None,"ja"):
        raise GlyphError("regional_id", f"{gid} is awaiting Japanese variant review. Choose a confirmed local font or a reviewed exact KAGE ID.")
    records = closure(db, gid)
    raw_digest = digest(records)
    report.update(dependencies_sha256=raw_digest)
    groups = g.get("groups")
    status = verified.get("status", "outline_only")
    if level == "stroke":
        if status != "verified_strokes":
            raise GlyphError("mapping_pending", "Stroke order or assignment is pending. Use whole for settled outline or candidate for review.")
        if (verified.get("rule") != GROUP_RULE or verified.get("sha256") != raw_digest
                or groups not in (None, verified.get("groups"))
                or any(g.get(k) for k in ("font","edit","replace"))
                or g.get("face", style) != style):
            raise GlyphError("stale_mapping", "The verified mapping applies to the indexed default geometry. Recheck the requested source or finish in a review plan.")
        groups = verified["groups"]
        report.update(reference_source=verified["reference"], group_status=status)
    elif level == "candidate":
        groups = groups if groups is not None else verified.get("groups")
        report.update(group_status="candidate", reference_source=verified.get("reference"))
    else:
        if any(g.get(k) for k in ("edit","replace","groups")):
            raise GlyphError("whole_edit", "Apply whole-glyph motion or supply the complete tuned database record.")
        report["group_status"] = "outline_only"
    return records, dict(g, id=gid, face=style, groups=groups, whole=(level=="whole"))


def external(g, root, settings, style, level, report):
    import animcjk
    import svgref
    if style == "font":
        from fonts import extract, open_face, resolve_font
        if not g.get("file"):
            g["file"] = settings.get("file")
        if not g.get("file"):
            raise GlyphError("font_required", "Specify file for typography.style 'font'.")
        if any(g.get(k) for k in ("animcjk", "svg", "id", "db")) or g.get("face") in KAGE_STYLES:
            raise GlyphError("style_conflict", "Use transfer for a font reference. Use a separate style override for other outlines.")
        report["outline_source"] = str(g["file"])
        if level == "stroke" and not g.get("recipe"):
            with open_face(resolve_font(g, root), g.get("index",0), g.get("axes")) as font:
                if ord(g["char"]) not in font.getBestCmap():
                    raise GlyphError("missing_glyph", f"Missing glyph {g['char']} in {g['file']}. Supply a compatible font explicitly.")
            raise GlyphError("mapping_pending", "Target font has the glyph. Supply a verified recipe or allow whole/component motion.")
        if level == "stroke" and not g.get("sha256"):
            raise GlyphError("stale_mapping", "Bind the recipe to the target font SHA-256.")
        if level != "stroke" and any(g.get(k) for k in ("recipe","transfer")):
            raise GlyphError("font_mapping", "Use a stroke plan for a recipe and reference transfer.")
        _, unit, info = extract(g, root, strict_reference=True, whole=(level == "whole"))
        report.update(glyph_id=info["glyph"], reference_source=info.get("reference_source"),
                      group_status="font_recipe" if level == "stroke" else "outline_only")

        return unit, info
    spec = g.get("svg")
    if style == "svg" and (not spec or animcjk.is_alias(spec) or g.get("animcjk")):
        raise GlyphError("style_conflict", "Supply a local SVG path, or choose kaisho for bundled AnimCJK.")
    if style == "kaisho" and spec and not animcjk.is_alias(spec):
        raise GlyphError("style_conflict", "Choose svg for a local outline.")
    report["outline_source"] = str(spec or "AnimCJK")
    if style == "svg" and not (root / spec).is_file():
        raise GlyphError("missing_svg", f"Local SVG {spec!r} is missing. Restore the file or explicitly choose another source.")
    info = svgref.resolve_reference(g["char"], spec, root, svg_char=g.get("svg_char"),
                                    require_medians=(level=="stroke"), allow_fallback=False)
    report.update(outline_source=info["actual_source"], glyph_id=f"U+{ord(info['reference_char']):04X}",
                  reference_source=info["actual_source"] if level == "stroke" else None,
                  group_status="verified_strokes" if style == "kaisho" and level == "stroke"
                  else ("supplied_svg" if level == "stroke" else "outline_only"))
    if level == "whole" and info["shapes"]:
        info["shapes"] = [[path for group in info["shapes"] for path in group]]
    return info["unit"], info


def mix_warnings(reports):
    """Flag different outline styles within caller-tagged words or repetitions."""
    buckets = defaultdict(list)
    for report in reports:
        if report.get("error") or report.get("intentional_mix"):
            continue
        for field in ("word","repeat"):
            if report.get(field):
                key = (field, report[field], report["role"])
                buckets[key].append(report)
    return [dict(scope=field, key=key, role=role, indices=[r["index"] for r in values],
                 message="Review the source change across these glyphs.")
            for (field,key,role),values in buckets.items()
            if len({(r["requested_style"], r["outline_source"]) for r in values}) > 1]


def preflight(plan, root, builtin_path=BUILTIN, validate=None):
    rows, loaded, pending = [], {}, defaultdict(list)
    for i, glyph in enumerate(plan["glyphs"]):
        g = dict(glyph)
        char = g.get("char")
        report = dict(index=i+1, char=char, requested_style=None, outline_source=None,
                      reference_source=None, glyph_id=None, granularity=None,
                      group_status="unresolved", fallback_reason=None,
                      radical_groups=[], radical_summary=None)
        rows.append(report)
        try:
            if not isinstance(char,str) or len(char)!=1 or 0xD800<=ord(char)<=0xDFFF:
                raise GlyphError("char", "Use one Unicode scalar per glyph. Lay out spaces separately.")
            settings, style, locale, level, role = resolve_settings(plan, g)
            report.update(requested_style=style, locale=locale, granularity=level, role=role,
                          word=g.get("word"), repeat=g.get("repeat"),
                          intentional_mix=g.get("intentional_mix",False))
            if "elong" in g:
                if style not in KAGE_STYLES or g.get("replace"):
                    raise GlyphError("elong","Use elong on KAGE outlines without replace.")
                report["elong_request"]=g["elong"]
            if style in KAGE_STYLES:
                if any(g.get(k) for k in ("svg","animcjk","transfer")):
                    raise GlyphError("style_conflict", "Choose the typography style that owns the outlines. Use a glyph or role override for intentional contrast.")
                db, job = prepare_kage(plan, g, root, style, level, builtin_path, report)
                pending[report["outline_source"]].append((i,g,db,job))
            else:
                unit, info = external(g,root,settings,style,level,report)
                loaded[i] = (g,unit,info)
        except (ValueError, OSError, KeyError, TypeError) as exc:
            record_error(report,exc)
    for batch in pending.values():
        subset, jobs, clients = {}, {}, defaultdict(list)
        for i,g,db,job in batch:
            subset.update(db)
            key = digest({k:job[k] for k in ("id","face","font","edit","groups","whole","elong") if k in job})
            jobs.setdefault(key,job)
            clients[key].append((i,g))
        try:
            for key,info in zip(jobs,run_kage(subset,list(jobs.values()),plan.get("frames")),strict=True):
                for i,g in clients[key]:
                    if "error" in info:
                        record_error(rows[i], GlyphError("engine_failed", info["error"]))
                    else:
                        loaded[i] = (g,200,dict(info))
        except (ValueError, OSError) as exc:
            for i,_,_,_ in batch:
                loaded.pop(i,None)
                record_error(rows[i],exc)
    for i,(g,unit,info) in list(loaded.items()):
        try:
            shapes = info.get("curves", info.get("shapes"))
            if not shapes or not all(shapes):
                raise GlyphError("empty_outline", "The outline or a requested motion unit has no ink.")
            check_count(g,len(shapes))
            rows[i]["count"] = len(shapes)
            groups = validate_radical_groups(g, len(shapes), plan.get("frames"))
            rows[i]["radical_groups"] = groups
            rows[i]["radical_summary"] = radical_group_summary(groups, len(shapes)) if groups else None
            info.update(rows[i])
            if validate is not None:
                validate(g,unit,info)
        except (ValueError, OSError, KeyError, TypeError, RuntimeError) as exc:
            record_error(rows[i],exc)
            loaded.pop(i)
    return {"ok":len(loaded)==len(rows), "glyphs":rows, "warnings":mix_warnings(rows)}, [loaded[i] for i in sorted(loaded)]


def record_error(report, exc):
    message = str(exc)
    code = getattr(exc,"code",None)
    if code is None:
        code = "missing_median" if "median" in message.lower() or "centerline" in message.lower() else "invalid_source"
    report.update(error=message, code=code, group_status="unresolved")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    args = parser.parse_args()
    from letter import geom
    plan = read(args.plan)
    if "typography" not in plan:
        parser.error("Preflight requires an explicit typography plan.")
    report,_ = preflight(plan,args.plan.parent,validate=geom)
    print(json.dumps(report,ensure_ascii=True,indent=2))
    return int(not report["ok"])


if __name__ == "__main__":
    raise SystemExit(main())


