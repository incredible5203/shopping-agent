"""Apply VR (the v17 plan): `silent_on`'s value-only test takes GUIDE's rule.

GUIDE (the agent's own text, shared with the source): "the wanted value stated under another attribute … or in the
title or description counts. A number of another kind does not …, nor a bare figure whose text does not say what it
measures."

`_value_stated(want, text, whole)` replaces `_near_holds` in `silent_on`'s value-only test:
- **"X or Y".** Values are split on "or"; one alternative stated counts.
- **Never by value alone:** yes/no/true/false/none, and bare figures ("10", "2.5").
- **"K: V" parts.** A segment of a field (split on ; | and new lines) that reads "K: V" or "K = V" offers only its V.
- **Facts and short fields** (`whole`): the value counts when the field's value, or one of its comma- or
  slash-separated parts, is the wanted value as a whole.
- **Titles and descriptions:** the value counts as a whole-word phrase. An occurrence right after "no", "not", "non",
  "without", "faux", "never" or "zero" does not count.
- **Normalization.** Hyphens and underscores read as spaces, and case is ignored.

`silent_on` is called only from `silent_hold`, so VR changes `silent_hold` alone.
The script refuses any source but the SR stage; each target must occur exactly once.
Usage: python3 -I -B forks/fork_2/analysis/v17-build/make_vr.py   (from the repository root, after make_sr.py)
"""
import ast
import hashlib
from pathlib import Path

SOURCE = Path('forks/fork_2/agent.py')
SR = '2b23198ad586b55e19b5de27902d1259aa18056c1531c4b015fb98a59c0889a9'
HELPER = '''

_TEXT_KEYS = {'title', 'name', 'description', 'about_text', 'details', 'summary', 'heading', 'product_name_text'}
_NEGATORS = {'no', 'not', 'non', 'without', 'faux', 'never', 'zero'}
_BARE_FIGURE = re.compile('^[\\\\d\\\\s.,/%+x-]+$')


def _value_stated(want: str, text: Any, whole: bool) -> bool:
    norm = lambda t: ' '.join(re.sub('[_\\\\-]+', ' ', str(t).lower()).split())
    alts = [a.strip(' .') for a in re.split('\\\\s+or\\\\s+', norm(_bare_value(want))) if a.strip(' .')]
    for alt in alts:
        if alt in ('yes', 'no', 'true', 'false', 'none', 'n/a', 'na') or _BARE_FIGURE.match(alt):
            continue
        for seg in re.split('[;|\\\\n]', str(text)):
            pair = re.match('^\\\\s*[^:=]{1,40}[:=]\\\\s*(.+)$', seg)
            seg = pair.group(1) if pair else seg
            if whole:
                if any((norm(part).strip(' .') == alt for part in [seg] + re.split('[,/]', seg))):
                    return True
                continue
            low = norm(seg)
            for hit in re.finditer('(?<![a-z0-9])' + re.escape(alt) + '(?![a-z0-9])', low):
                before = low[:hit.start()].split()[-1:]
                if before and before[0] in _NEGATORS:
                    continue
                return True
    return False
'''
OLD = """        record = self.full.get(line) or self.rows.get(line) or {}
        text = ' '.join((str(v) for k, v in record.items() if isinstance(v, str)))
        if _near_holds(value, text):
            return False
        return not any((_near_holds(value, str(v)) for v in (_fact_block(record) or {}).values()))
"""
NEW = """        record = self.full.get(line) or self.rows.get(line) or {}
        fields = [(str(v), k.lower() not in _TEXT_KEYS) for k, v in record.items() if isinstance(v, str)]
        fields += [(str(x), True) for v in (_fact_block(record) or {}).values() for x in (v if isinstance(v, list) else [v])]
        return not any((_value_stated(value, text, whole) for text, whole in fields))
"""
ANCHOR = '\n\ndef _near_holds('


def main():
    data = SOURCE.read_bytes()
    if hashlib.sha256(data).hexdigest() != SR:
        raise SystemExit('the working source is not the SR stage')
    text = data.decode('utf-8')
    for old in (OLD, ANCHOR):
        if text.count(old) != 1:
            raise SystemExit(f'target occurs {text.count(old)} times: {old.strip()[:60]!r}')
    text = text.replace(OLD, NEW)
    text = text.replace(ANCHOR, HELPER.rstrip('\\n') + ANCHOR)
    out = text.encode('utf-8')
    ast.parse(out)
    SOURCE.write_bytes(out)
    print(f'VR applied: {len(out)} bytes, sha256 {hashlib.sha256(out).hexdigest()}')


if __name__ == '__main__':
    main()
