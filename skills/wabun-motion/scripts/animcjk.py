"""Offline lookup for the bundled AnimCJK Japanese glyph tables."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import re

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / 'assets' / 'animcjk'
SOURCE_FILES = ('graphicsJa.txt', 'graphicsJaKana.txt')
VIEWBOX = 1024
Y_BASE = 900
ALIASES = {'animcjk', '@animcjk', 'bundled', 'builtin', 'built-in'}

_FILES = {}
_INDEX = None
_RAW = {}
_REFS = {}
_EDITS = None
_NUMBER = re.compile(r'-?\d+(?:\.\d+)?')


def is_alias(value):
    return isinstance(value, str) and value.strip().lower() in ALIASES


def _decode_char(line):
    marker = b'"character":'
    pos = line.find(marker)
    if pos >= 0:
        quote = pos + len(marker)
        if line[quote:quote + 1] == b'"':
            end = line.find(b'"', quote + 1)
            if end > quote:
                try:
                    return json.loads('"' + line[quote + 1:end].decode('utf-8') + '"')
                except Exception:
                    pass
    return json.loads(line.decode('utf-8-sig'))['character']


def _index():
    global _INDEX
    if _INDEX is not None:
        return _INDEX
    index = {}
    for filename in SOURCE_FILES:
        path = ASSETS / filename
        if not path.is_file():
            raise FileNotFoundError('Bundled AnimCJK data missing: ' + str(path))
        lines = path.read_bytes().splitlines()
        _FILES[filename] = lines
        for i, line in enumerate(lines):
            if not line.strip():
                continue
            char = _decode_char(line)
            if not isinstance(char, str) or len(char) != 1:
                raise ValueError('%s:%d has invalid character %r' % (filename, i + 1, char))
            if char in index:
                raise ValueError('Duplicate AnimCJK character %r in %s and %s' % (char, filename, index[char][0]))
            index[char] = (filename, i)
    _INDEX = index
    return index


def has(char):
    return isinstance(char, str) and len(char) == 1 and char in _index()


def source_for(char):
    hit = _index().get(char)
    if hit is None:
        raise KeyError('AnimCJK Japanese glyph not found: %r' % (char,))
    return hit[0]


def local_svg(char):
    for folder in ('svgsJaKana', 'svgsJa'):
        path = ASSETS / folder / (str(ord(char)) + '.svg')
        if path.is_file():
            return path
    return None


def _clean_number(value):
    value = float(value)
    return int(value) if value.is_integer() else round(value, 6)


def _format_number(value):
    value = float(value)
    if value.is_integer():
        return str(int(value))
    return format(value, '.6f').rstrip('0').rstrip('.')


def _flip_path(d):
    out = []
    last = 0
    token_index = 0
    for match in _NUMBER.finditer(d):
        out.append(d[last:match.start()])
        token = match.group(0)
        if token_index % 2:
            token = _format_number(Y_BASE - float(token))
        out.append(token)
        last = match.end()
        token_index += 1
    out.append(d[last:])
    if token_index % 2:
        raise ValueError('Odd coordinate count in AnimCJK path')
    return ''.join(out)


def _flip_median(median):
    if not isinstance(median, list) or len(median) < 2:
        raise ValueError('Invalid AnimCJK median')
    points = []
    for point in median:
        if not isinstance(point, list) or len(point) != 2:
            raise ValueError('Invalid AnimCJK median point')
        x, y = point
        if not all(isinstance(v, (int, float)) and math.isfinite(v) for v in (x, y)):
            raise ValueError('Nonfinite AnimCJK median point')
        points.append([_clean_number(x), _clean_number(Y_BASE - y)])
    return points


def raw_record(char):
    if not isinstance(char, str) or len(char) != 1:
        raise ValueError('Expected one Unicode character, got %r' % (char,))
    if char in _RAW:
        return _RAW[char]
    hit = _index().get(char)
    if hit is None:
        raise KeyError('AnimCJK Japanese glyph not found for U+%04X %s' % (ord(char), char))
    filename, line_index = hit
    record = json.loads(_FILES[filename][line_index].decode('utf-8-sig'))
    if record.get('character') != char:
        raise ValueError('AnimCJK index mismatch for %r' % char)
    strokes, medians = record.get('strokes'), record.get('medians')
    if not isinstance(strokes, list) or not isinstance(medians, list) or len(strokes) != len(medians):
        raise ValueError('AnimCJK stroke/median count mismatch for %r' % char)
    if not all(isinstance(d, str) and d.strip().lower().endswith('z') for d in strokes):
        raise ValueError('Open or invalid AnimCJK stroke path for %r' % char)
    _RAW[char] = record
    return record


def _contour_edits():
    """Hash-bound contour repairs for audited strokes. Upstream tables stay untouched."""
    global _EDITS
    if _EDITS is None:
        path = ASSETS / 'contour-edits.json'
        _EDITS = json.loads(path.read_text(encoding='utf-8-sig')) if path.is_file() else {}
    return _EDITS


def _apply_edit(char, index, d):
    for stroke_idx, digest, prefix, suffix, replacement in _contour_edits().get(char, []):
        if index != stroke_idx - 1 or hashlib.sha256(d.encode()).hexdigest() != digest:
            continue
        if not (0 <= prefix <= suffix <= len(d)):
            raise ValueError('Invalid contour edit bounds for %r' % char)
        return d[:prefix] + replacement + d[suffix:]
    return d


def reference(char):
    """Return stroke shapes and medians in the 1024-unit SVG coordinate system."""
    if char in _REFS:
        cached = _REFS[char]
        return dict(cached, strokes=list(cached['strokes']), shapes=[list(s) for s in cached['shapes']],
                    medians=[list(m) for m in cached['medians']])
    record = raw_record(char)
    source = source_for(char)
    strokes = [_apply_edit(char, i, _flip_path(d)) for i, d in enumerate(record['strokes'])]
    medians = [_flip_median(m) for m in record['medians']]
    edited = char in _contour_edits()
    ref = {
        'char': char,
        'unit': VIEWBOX,
        'viewBox': '0 0 %d %d' % (VIEWBOX, VIEWBOX),
        'svg': '@animcjk:' + char,
        'source': 'assets/animcjk/' + source,
        'contour_repaired': edited,
        'strokes': strokes,
        'shapes': [[d] for d in strokes],
        'medians': medians,
    }
    _REFS[char] = ref
    return dict(ref, strokes=list(strokes), shapes=[list(s) for s in ref['shapes']],
                medians=[list(m) for m in medians])


def manifest():
    path = ASSETS / 'manifest.json'
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding='utf-8-sig'))


def stats():
    counts = {filename: 0 for filename in SOURCE_FILES}
    for filename, _ in _index().values():
        counts[filename] += 1
    data = manifest()
    return {
        'total_records': sum(counts.values()),
        'counts': counts,
        'project': data.get('project'),
        'upstream': data.get('upstream'),
        'commit': data.get('commit'),
        'files': data.get('files', {}),
    }


def verify():
    indexed = _index()
    problems = []
    empty = []
    medians_points = 0
    edits = _contour_edits()
    edits_applied = 0
    data = manifest()
    for filename in SOURCE_FILES:
        expected = data.get('files', {}).get(filename, {})
        path = ASSETS / filename
        blob = path.read_bytes()
        digest = hashlib.sha256(blob).hexdigest()
        if expected.get('sha256') and digest != expected['sha256']:
            problems.append('%s sha256 mismatch' % filename)
        if expected.get('bytes') and len(blob) != expected['bytes']:
            problems.append('%s byte size mismatch' % filename)
        lines = _FILES[filename]
        if expected.get('records') and len(lines) != expected['records']:
            problems.append('%s record count mismatch' % filename)
        for i, line in enumerate(lines):
            try:
                record = json.loads(line.decode('utf-8-sig'))
            except Exception as exc:
                problems.append('%s:%d JSON error %s' % (filename, i + 1, exc))
                continue
            char = record.get('character')
            strokes, medians = record.get('strokes'), record.get('medians')
            if not isinstance(char, str) or len(char) != 1 or indexed.get(char) != (filename, i):
                problems.append('%s:%d bad character/index' % (filename, i + 1))
            if not isinstance(strokes, list) or not isinstance(medians, list):
                problems.append('%s:%d bad stroke fields' % (filename, i + 1))
                continue
            if len(strokes) != len(medians):
                problems.append('%s:%d stroke/median mismatch' % (filename, i + 1))
            if not strokes:
                empty.append(char)
            for j, d in enumerate(strokes):
                if not isinstance(d, str) or not d.strip().lower().endswith('z'):
                    problems.append('%s:%d:%d open path' % (filename, i + 1, j + 1))
                elif char in edits and any(e[0] == j + 1 for e in edits[char]):
                    flipped = _flip_path(d)
                    entry = next(e for e in edits[char] if e[0] == j + 1)
                    if hashlib.sha256(flipped.encode()).hexdigest() == entry[1]:
                        repaired = _apply_edit(char, j, flipped)
                        if repaired == flipped or not repaired.strip().lower().endswith('z'):
                            problems.append('%s:%d:%d contour edit did not apply' % (filename, i + 1, j + 1))
                        else:
                            edits_applied += 1
                    else:
                        problems.append('%s:%d:%d contour edit hash mismatch' % (filename, i + 1, j + 1))
            for j, median in enumerate(medians):
                try:
                    _flip_median(median)
                    medians_points += len(median)
                except Exception:
                    problems.append('%s:%d:%d invalid median' % (filename, i + 1, j + 1))
    return {
        'ok': not problems,
        'records': len(indexed),
        'drawable_records': len(indexed) - len(empty),
        'empty_records': ['U+%04X' % ord(char) for char in empty],
        'median_points': medians_points,
        'contour_edits': sum(len(v) for v in edits.values()),
        'contour_edits_applied': edits_applied,
        'problems': problems,
    }


def main():
    parser = argparse.ArgumentParser(description='Query the bundled AnimCJK Japanese stroke library offline.')
    parser.add_argument('text', nargs='?')
    parser.add_argument('--stats', action='store_true')
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    if args.verify:
        result = verify()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        raise SystemExit(0 if result['ok'] else 1)
    if args.stats or not args.text:
        print(json.dumps(stats(), ensure_ascii=False, indent=2))
        if not args.text:
            return
    rows = []
    missing = []
    for char in args.text:
        if char.isspace() and char != '\u3000':
            continue
        try:
            record = raw_record(char)
            rows.append({
                'char': char,
                'codepoint': 'U+%04X' % ord(char),
                'source': source_for(char),
                'strokes': len(record['strokes']),
                'median_points': sum(len(m) for m in record['medians']),
            })
        except KeyError:
            missing.append({'char': char, 'codepoint': 'U+%04X' % ord(char)})
    if args.json:
        print(json.dumps({'glyphs': rows, 'missing': missing}, ensure_ascii=False, indent=2))
    else:
        for row in rows:
            print('%-2s %-7s %2d strokes %4d median points  %s' % (
                row['char'], row['codepoint'], row['strokes'], row['median_points'], row['source']))
        for row in missing:
            print('%-2s %-7s not in bundled Japanese library' % (row['char'], row['codepoint']))
    if missing:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
