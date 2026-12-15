"""fork_3 v7: v6 corrected (the assessment of the v6 reviews, notes/fork-diagnostics-2026-12-15/
assessment-anthony-fork_3-v6-and-v7-draft-reviews.md, section 5.2).

Reads v6's bytes (forks/fork_3/agent.py, checked by SHA-256 against agent_v6.py), applies the edits below and writes it
back. Each edit is made inside one named unit (found by syntax tree) and must match there exactly once.

- **X1** (Wesley's v6 review, A3; the user's decision, notes/fork-diagnostics-2026-12-15/decision-fork3-v6-x1-fix-wesley.md):
  C0's requirement test no longer calls a listing broken when the field lists several numbers or a range and one of
  them satisfies the requirement. New `_c0_broken(block, need)` (Wesley's candidate, notes/review-fork3-v6-wesley-
  2026-12-15/patch/c0_broken.py, applied as written), inserted after `_v16_limit_state`; `Cairn.buy_faults` calls it in
  place of `_v16_limit_state(block, need) == 'broken'`. It returns broken only when v6's test does and no listed
  number or range satisfies the requirement, so it never blocks more than v6. Nothing else calls it.

Usage (from private/oro): python3 -I -B forks/fork_3/analysis/v7-build/make_v7.py
"""
import ast
import hashlib
import io
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PATH = ROOT / 'forks/fork_3/agent.py'
V6_SHA = 'a08512e5ed012e94ac81fba9d846eee48474a2b50d54966916d2698686380913'

C0_BROKEN = r'''def _c0_broken(block, need):
    if _v16_limit_state(block, need) != 'broken':
        return False
    prop, _, value = str(need).partition(':')
    low = value.strip().lower()
    want = _v16_number(low)
    cmp = _v21_limit_cmp(low) if V21_LIMIT_NOT else ''
    if not want or cmp not in ('eq', 'ge', 'le'):
        return True
    num = '(\\d{1,3}(?:,\\d{3})+(?:\\.\\d+)?|\\d+(?:[.,]\\d+)?)'
    span = num + '\\s*([a-z%"]{0,8})\\s*(?:-|\\u2013|to)\\s*' + num + '\\s*([a-z%"]{0,8})'
    read = lambda t: float(t.replace(',', '')) if re.fullmatch('\\d{1,3}(?:,\\d{3})+(?:\\.\\d+)?', t) else float(t.replace(',', '.'))
    for text in _v16_exact(block, prop.strip()):
        low_text = str(text).lower()
        options = [(min(read(h.group(1)), read(h.group(3))), max(read(h.group(1)), read(h.group(3))), h.group(4) or h.group(2)) for h in re.finditer(span, low_text)]
        options += [(read(h.group(1)), read(h.group(1)), h.group(2)) for h in re.finditer(num + '\\s*([a-z%"]{0,8})', re.sub(span, ' ', low_text))]
        if len(options) < 2 and all((lo == hi for lo, hi, _ in options)):
            continue
        for lo, hi, unit in options:
            if unit and want[1] and unit != want[1]:
                continue
            if (cmp == 'eq' and lo - 1e-09 <= want[0] <= hi + 1e-09) or (cmp == 'ge' and hi >= want[0]) or (cmp == 'le' and lo <= want[0]):
                return False
    return True
'''

INSERT_AFTER = {'_v16_limit_state': C0_BROKEN}
EDITS = [
    ('Cairn.buy_faults', "_shuns_ok(block, need, True) is False or _v16_limit_state(block, need) == 'broken'",
     "_shuns_ok(block, need, True) is False or _c0_broken(block, need)"),
]


def locate(text):
    tree = ast.parse(text)
    out = {}
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out[n.name] = n
        elif isinstance(n, ast.ClassDef):
            for m in n.body:
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out[f'{n.name}.{m.name}'] = m
    return out


def segment(text, node):
    lines = text.split('\n')
    start = min([node.lineno] + [d.lineno for d in node.decorator_list]) - 1
    return '\n'.join(lines[:start]) + '\n', '\n'.join(lines[start:node.end_lineno]) + '\n', '\n'.join(lines[node.end_lineno:])


def edit_unit(text, name, old, new):
    head, body, tail = segment(text, locate(text)[name])
    assert body.count(old) == 1, (name, old[:70], body.count(old))
    return head + body.replace(old, new) + tail


def replace_unit(text, name, code):
    head, _, tail = segment(text, locate(text)[name])
    if code is None:
        return head.rstrip('\n') + '\n\n\n' + tail.lstrip('\n')
    return head + code + tail


def remove_unit(text, name):
    head, _, tail = segment(text, locate(text)[name])
    return head + tail.lstrip('\n')



def insert_after(text, name, code):
    head, body, tail = segment(text, locate(text)[name])
    return head + body + '\n\n' + code + tail


def main():
    raw = PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == V6_SHA, 'forks/fork_3/agent.py is not v6'
    text = raw.decode('utf-8')
    before = locate(text)
    for name, old, new in EDITS:
        text = edit_unit(text, name, old, new)
    for name, code in INSERT_AFTER.items():
        text = insert_after(text, name, code)
    after = locate(text)
    changed = sorted(n for n in after if n in before and ast.dump(after[n]) != ast.dump(before[n]))
    added = sorted(n for n in after if n not in before)
    removed = sorted(n for n in before if n not in after)
    assert not removed, removed
    assert not [t for t in tokenize.generate_tokens(io.StringIO(text).readline) if t.type == tokenize.COMMENT], 'a comment'
    compile(text, 'agent.py', 'exec')
    PATH.write_text(text, encoding='utf-8')
    data = PATH.read_bytes()
    print(f'units changed ({len(changed)}): {", ".join(changed)}')
    print(f'units added ({len(added)}): {", ".join(added)}')
    print(f'written: {PATH.relative_to(ROOT)}: {len(data)} bytes ({900000 - len(data)} under the limit), SHA-256 {hashlib.sha256(data).hexdigest()}')
    assert len(data) < 900000, len(data)


if __name__ == '__main__':
    main()
