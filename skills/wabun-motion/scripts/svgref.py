"""Load and validate AnimCJK SVG references for direct use and font transfer."""
from pathlib import Path
import math
import re
import sys
import xml.etree.ElementTree as ET

import animcjk


BASE = Path(__file__).resolve().parent
ASSETS = BASE.parent / 'assets'
SVG_FOLDERS = ('svgsJaKana', 'svgsJa')
_NUMBER = re.compile(r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?')
_ANIM_ID = re.compile(r'^z([0-9]+)(.*)$')
_POSITIVE = re.compile(r'^[1-9][0-9]*$')
_CLIP_URL = re.compile(r'^\s*url\(\s*[\'\"]?#?([^)\'\"\s]+)[\'\"]?\s*\)\s*$')


def _single_char(value, field='char'):
    if not isinstance(value, str) or len(value) != 1:
        raise ValueError('%s must be a single Unicode character, got %r' % (field, value))
    return value


def source_char(char, svg_char=None):
    _single_char(char, 'char')
    if svg_char is None:
        return char
    return _single_char(svg_char, 'svg_char')


def _cp_label(codepoint):
    try:
        value = int(codepoint)
        if 0 <= value <= 0x10FFFF:
            return 'U+%04X %r' % (value, chr(value))
    except (TypeError, ValueError, OverflowError):
        pass
    return 'U+?'


def _check_basename(path, ref_char):
    stem = path.stem
    if re.fullmatch(r'[0-9]+', stem):
        expected = str(ord(ref_char))
        if stem != expected:
            raise ValueError(
                'SVG basename mismatch: %r identifies %s, but %r expects %s.svg; '
                'set svg_char explicitly for an intentional character override'
                % (path.name, _cp_label(stem), ref_char, expected)
            )


def _clean_number(value):
    return int(value) if value.is_integer() else value


def parse_polyline(data, label='SVG stroke median'):
    """Parse a finite absolute M/L polyline with at least two points."""
    if not isinstance(data, str) or not data.strip():
        raise ValueError('%s must use an absolute M/L polyline' % label)
    tokens = []
    pos = 0
    while pos < len(data):
        if data[pos] in ' \t\r\n,':
            pos += 1
            continue
        match = _NUMBER.match(data, pos)
        if match:
            tokens.append(match.group(0))
            pos = match.end()
            continue
        if data[pos].isalpha():
            tokens.append(data[pos])
            pos += 1
            continue
        raise ValueError('%s has invalid SVG path token at %r' % (label, data[pos:]))
    if not tokens or tokens[0] != 'M':
        raise ValueError('%s must start with absolute M and use only M/L' % label)

    points = []
    command = 'M'
    index = 1

    def pair(at):
        if at + 1 >= len(tokens) or tokens[at].isalpha() or tokens[at + 1].isalpha():
            raise ValueError('%s has an incomplete coordinate pair' % label)
        x, y = float(tokens[at]), float(tokens[at + 1])
        if not (math.isfinite(x) and math.isfinite(y)):
            raise ValueError('%s contains a nonfinite coordinate' % label)
        return [_clean_number(x), _clean_number(y)]

    while index < len(tokens):
        token = tokens[index]
        if token.isalpha():
            if token not in ('M', 'L'):
                raise ValueError('%s must use absolute M/L commands only' % label)
            if token == 'M' and points:
                raise ValueError('%s must be one continuous M/L polyline' % label)
            command = token
            index += 1
        points.append(pair(index))
        index += 2
        if command == 'M':
            command = 'L'
    if len(points) < 2:
        raise ValueError('%s requires at least two points' % label)
    return points


def _check_viewbox(root, path):
    raw = root.get('viewBox')
    if not raw:
        raise ValueError('SVG viewBox must be a zero-origin square: ' + str(path))
    try:
        values = [float(v) for v in re.split(r'[\s,]+', raw.strip()) if v]
    except ValueError:
        values = []
    if len(values) != 4 or not all(math.isfinite(v) for v in values):
        raise ValueError('SVG viewBox must contain four finite numbers: ' + repr(raw))
    x, y, width, height = values
    if x != 0 or y != 0 or width <= 0 or height <= 0 or not math.isclose(width, height, rel_tol=1e-9, abs_tol=1e-9):
        raise ValueError('SVG viewBox must be a zero-origin square, got ' + repr(raw))
    return width


def _tag(element):
    return element.tag.rsplit('}', 1)[-1] if isinstance(element.tag, str) else ''


def _check_sequence(numbers, count, kind):
    expected = list(range(1, count + 1))
    if numbers == expected:
        return
    if sorted(numbers) == expected:
        raise ValueError('Out-of-order SVG %s stroke numbers: expected %s, got %s' % (kind, expected, numbers))
    raise ValueError('Incomplete or invalid SVG %s stroke numbers: expected %s, got %s' % (kind, expected, numbers))


def parse_svg_file(path, char, svg_char=None, require_medians=False):
    """Parse a local AnimCJK SVG with strict character and stroke validation."""
    path = Path(path)
    ref_char = source_char(char, svg_char)
    _check_basename(path, ref_char)
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as exc:
        raise ValueError('Invalid SVG XML in %s: %s' % (path, exc)) from exc

    expected_cp = ord(ref_char)
    expected_prefix = 'z%d' % expected_cp
    unit = _check_viewbox(root, path)
    if any(el.get('transform') for el in root.iter()):
        raise ValueError('Flatten the SVG transforms before import')

    shapes = []
    clips = []
    medians = []
    shape_seen = set()
    clip_seen = set()
    median_seen = set()
    seen_ids = set()

    for element in root.iter():
        tag = _tag(element)
        ident = element.get('id')
        shape_here = False
        if ident:
            match = _ANIM_ID.match(ident)
            if match:
                cp_text, suffix = match.groups()
                if cp_text != str(expected_cp):
                    raise ValueError(
                        'SVG glyph ID mismatch for %s (U+%04X, expected %s): got %r (%s)'
                        % (ref_char, expected_cp, expected_prefix, ident, _cp_label(cp_text))
                    )
                if ident in seen_ids:
                    raise ValueError('Duplicate SVG ID %r' % ident)
                seen_ids.add(ident)
                if suffix == '':
                    pass
                elif suffix.startswith('d'):
                    tail = suffix[1:]
                    if not _POSITIVE.fullmatch(tail):
                        raise ValueError(
                            'Invalid AnimCJK stroke ID %r: stroke numbers must be positive integers without leading zeros'
                            % ident
                        )
                    if tag != 'path' or not element.get('d'):
                        raise ValueError('AnimCJK stroke ID %r must be a non-empty <path>' % ident)
                    number = int(tail)
                    if number in shape_seen:
                        raise ValueError('Duplicate SVG stroke number %d (%r)' % (number, ident))
                    shape_seen.add(number)
                    shapes.append((number, ident, element.get('d')))
                    shape_here = True
                elif suffix.startswith('c'):
                    tail = suffix[1:]
                    if not _POSITIVE.fullmatch(tail):
                        raise ValueError(
                            'Invalid AnimCJK clip stroke ID %r: stroke numbers must be positive integers without leading zeros'
                            % ident
                        )
                    if tag != 'clipPath':
                        raise ValueError('AnimCJK clip ID %r must belong to a <clipPath>' % ident)
                    number = int(tail)
                    if number in clip_seen:
                        raise ValueError('Duplicate SVG clip stroke number %d (%r)' % (number, ident))
                    clip_seen.add(number)
                    clips.append((number, ident, element))
                else:
                    raise ValueError('Invalid AnimCJK SVG ID %r' % ident)

        if tag == 'path':
            clip_attr = element.get('clip-path')
            if clip_attr:
                match = _CLIP_URL.fullmatch(clip_attr)
                target = match.group(1) if match else None
                if target and re.match(r'^z[0-9]+c', target):
                    parsed = re.fullmatch(r'z([0-9]+)c(.*)', target)
                    cp_text, tail = parsed.groups()
                    if cp_text != str(expected_cp):
                        raise ValueError(
                            'SVG glyph ID mismatch for %s (U+%04X, expected %s): median clip %r (%s)'
                            % (ref_char, expected_cp, expected_prefix, target, _cp_label(cp_text))
                        )
                    if not _POSITIVE.fullmatch(tail):
                        raise ValueError('Invalid AnimCJK median clip stroke ID %r' % target)
                    if shape_here:
                        raise ValueError('AnimCJK stroke path %r cannot also be a median guide' % ident)
                    if not element.get('d'):
                        raise ValueError('AnimCJK median guide %r has empty path data' % target)
                    number = int(tail)
                    if number in median_seen:
                        raise ValueError('Duplicate SVG median guide for stroke %d (%r)' % (number, target))
                    median_seen.add(number)
                    medians.append((number, target, element.get('d')))
                elif clip_attr.strip().startswith('url(#z') or (target and target.startswith('z')):
                    raise ValueError('Invalid AnimCJK median clip-path %r' % clip_attr)

    if not shapes:
        raise ValueError('No contours for ' + repr(char))
    shape_numbers = [number for number, _, _ in shapes]
    _check_sequence(shape_numbers, len(shapes), 'path')

    median_points = []
    if require_medians or clips or medians:
        if clips:
            clip_numbers = [number for number, _, _ in clips]
            _check_sequence(clip_numbers, len(shapes), 'clipPath')
            for number, ident, element in clips:
                refs = []
                for child in element.iter():
                    for key, value in child.attrib.items():
                        if key.rsplit('}', 1)[-1] == 'href':
                            refs.append(value.strip())
                expected_ref = '#%sd%d' % (expected_prefix, number)
                if not refs:
                    raise ValueError('SVG clipPath %r must reference %s' % (ident, expected_ref))
                for ref in refs:
                    if ref != expected_ref:
                        match = re.fullmatch(r'#?z([0-9]+)d([0-9]+)', ref)
                        if match and match.group(1) != str(expected_cp):
                            raise ValueError(
                                'SVG glyph ID mismatch for %s (U+%04X, expected %s): clip reference %r (%s)'
                                % (ref_char, expected_cp, expected_prefix, ref, _cp_label(match.group(1)))
                            )
                        raise ValueError('SVG clipPath %r must reference %s, got %r' % (ident, expected_ref, ref))
        median_numbers = [number for number, _, _ in medians]
        _check_sequence(median_numbers, len(shapes), 'median')
        ordered_medians = {number: data for number, _, data in medians}
        for number in range(1, len(shapes) + 1):
            median_points.append(parse_polyline(
                ordered_medians[number], 'SVG median for stroke %d' % number
            ))

    info = {
        'char': char,
        'reference_char': ref_char,
        'unit': unit,
        'viewBox': root.get('viewBox'),
        'svg': str(path),
        'source': str(path),
        'requested_source': str(path),
        'actual_source': str(path),
        'warnings': [],
        'shapes': [[data] for _, _, data in shapes],
        'strokes': [data for _, _, data in shapes],
        'medians': median_points,
    }
    if svg_char is not None and ref_char != char:
        info['svg_char'] = ref_char
    return info


def validate_reference(reference, char=None, svg_char=None):
    """Validate and normalize a bundled AnimCJK dictionary reference."""
    if not isinstance(reference, dict):
        raise ValueError('Reference must be an SVG path or an AnimCJK reference dictionary')
    strokes = reference.get('strokes')
    medians = reference.get('medians')
    if strokes is None:
        shapes = reference.get('shapes')
        if isinstance(shapes, list) and shapes:
            strokes = [row[0] if isinstance(row, list) and len(row) == 1 else None for row in shapes]
    if not isinstance(strokes, list) or not isinstance(medians, list) or len(strokes) != len(medians):
        raise ValueError('Bundled AnimCJK reference has invalid stroke/median data')
    shapes = reference.get('shapes')
    if shapes is not None and (not isinstance(shapes, list) or len(shapes) != len(strokes)):
        raise ValueError('Bundled AnimCJK reference has invalid shapes')
    if not all(isinstance(d, str) and d.strip().lower().endswith('z') for d in strokes):
        raise ValueError('Bundled AnimCJK reference has an open or invalid stroke path')

    cleaned = []
    for index, median in enumerate(medians, 1):
        if isinstance(median, str):
            points = parse_polyline(median, 'Bundle median for stroke %d' % index)
        else:
            if not isinstance(median, (list, tuple)) or len(median) < 2:
                raise ValueError('Bundle median for stroke %d requires at least two points' % index)
            points = []
            for point in median:
                if not isinstance(point, (list, tuple)) or len(point) != 2:
                    raise ValueError('Bundle median for stroke %d has an invalid point' % index)
                x, y = point
                if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in (x, y)):
                    raise ValueError('Bundle median for stroke %d contains a nonfinite point' % index)
                points.append([_clean_number(float(x)), _clean_number(float(y))])
        cleaned.append(points)

    result = dict(reference)
    result['strokes'] = list(strokes)
    result['shapes'] = [list(row) for row in shapes] if shapes is not None else [[d] for d in strokes]
    result['medians'] = cleaned
    if char is not None:
        ref_char = source_char(char, svg_char)
        actual_char = reference.get('reference_char', reference.get('char'))
        if isinstance(actual_char, str) and len(actual_char) == 1 and actual_char != ref_char:
            raise ValueError(
                'Reference character mismatch: got %s (U+%04X), expected %s (U+%04X); '
                'set svg_char explicitly for an intentional character override'
                % (actual_char, ord(actual_char), ref_char, ord(ref_char))
            )
        result['char'] = char
        result['reference_char'] = ref_char
        if svg_char is not None and ref_char != char:
            result['svg_char'] = ref_char
    result.setdefault('warnings', [])
    return result


def _bundled_svg_path(ref_char):
    codepoint = str(ord(ref_char))
    for folder in SVG_FOLDERS:
        path = ASSETS / 'animcjk' / folder / (codepoint + '.svg')
        if path.is_file():
            return path, 'assets/animcjk/%s/%s.svg' % (folder, codepoint)
    return None, None


def _bundled_table(char, ref_char):
    if not animcjk.has(ref_char):
        return None
    reference = validate_reference(animcjk.reference(ref_char), char=char, svg_char=ref_char)
    source = reference.get('source') or 'assets/animcjk/graphicsJa.txt'
    reference['source'] = source
    reference['actual_source'] = source
    reference['requested_source'] = '@animcjk:' + ref_char
    reference['warnings'] = []
    return reference


def _bundled_reference(char, ref_char, prefer_file, require_medians):
    if prefer_file:
        path, actual = _bundled_svg_path(ref_char)
        if path is not None:
            info = parse_svg_file(path, char, svg_char=ref_char, require_medians=require_medians)
            info['source'] = actual
            info['actual_source'] = actual
            info['requested_source'] = '@animcjk:' + ref_char
            info['svg'] = '@animcjk:' + ref_char
            info['warnings'] = []
            return info
    reference = _bundled_table(char, ref_char)
    if reference is not None:
        return reference
    if not prefer_file:
        path, actual = _bundled_svg_path(ref_char)
        if path is not None:
            info = parse_svg_file(path, char, svg_char=ref_char, require_medians=require_medians)
            info['source'] = actual
            info['actual_source'] = actual
            info['requested_source'] = '@animcjk:' + ref_char
            info['svg'] = '@animcjk:' + ref_char
            info['warnings'] = []
            return info
    return None


def resolve_reference(char, spec, root, svg_char=None, require_medians=False, missing_ok=False, emit_warning=True, allow_fallback=True):
    """Resolve an explicit local SVG first, then compatible bundled AnimCJK data."""
    _single_char(char, 'char')
    ref_char = source_char(char, svg_char)
    root = Path(root)

    if spec is None or (isinstance(spec, str) and animcjk.is_alias(spec)):
        requested = str(spec) if spec is not None else '@animcjk:' + ref_char
        reference = _bundled_reference(char, ref_char, prefer_file=False, require_medians=require_medians)
        if reference is None:
            if missing_ok:
                return None
            raise FileNotFoundError(
                'AnimCJK glyph not found in local SVG or bundled Japanese library: %r (requested: %s)'
                % (char, requested)
            )
        reference['requested_source'] = requested
        reference['svg'] = requested
        return reference

    if not isinstance(spec, (str, Path)) or not str(spec).strip():
        raise ValueError('SVG path must be a non-empty string, got %r' % (spec,))
    requested = str(spec)
    local = Path(spec)
    path = local if local.is_absolute() else root / local
    _check_basename(path, ref_char)
    if path.is_file():
        info = parse_svg_file(path, char, svg_char=svg_char, require_medians=require_medians)
        info['requested_source'] = requested
        info['actual_source'] = str(path)
        info['source'] = str(path)
        info['svg'] = requested
        info['warnings'] = []
        return info

    if not allow_fallback:
        raise FileNotFoundError('Reference SVG missing: ' + str(path))
    reference = _bundled_reference(char, ref_char, prefer_file=True, require_medians=require_medians)
    if reference is None:
        if missing_ok:
            return None
        raise FileNotFoundError(
            'AnimCJK glyph not found in local SVG or bundled Japanese library: %r (requested: %s)'
            % (char, requested)
        )
    actual = reference.get('actual_source') or reference.get('source') or 'bundled AnimCJK'
    warning = (
        'WARNING: Local SVG not found: %s; using bundled AnimCJK glyph for %s (U+%04X) from %s'
        % (requested, ref_char, ord(ref_char), actual)
    )
    if emit_warning:
        print(warning, file=sys.stderr)
    reference['requested_source'] = requested
    reference['actual_source'] = actual
    reference['source'] = actual
    reference['svg'] = requested
    reference['warnings'] = [warning]
    reference['fallback'] = True
    return reference
