"""fork_3 v1: v0 with the three changes of Wesley's v0 review, section 6
(notes/xing-v2-vs-fork2-wesley-2026-12-14/fork3-v0-review.md; assessed in assessment-kevin.md beside it).

Reads forks/fork_3/agent.py, which must be v0's frozen bytes (checked by SHA-256), applies the edits below and writes
it back. Every edit is made inside one named unit (found by syntax tree) and must match there exactly once.

- **L1, the heavy model plans whenever the plan's own estimate fits.** Rule 2a's extra condition (the loop's
  allowance for the request's number of goals and one light cart judgment must fit as well) leaves `_spend_fits`.
  `SPEND_LOOP`, then read nowhere, is removed. The plan call goes back to XING v2's order: the heavy model first.
- **L2, where the heavy plan does not fit, the light model plans at reasoning effort "low".** In
  `KmAsk.call_model` a light call whose kind is the question plan (read by `_spend_kind`, as the guard reads it)
  sends effort `PLAN_EFFORT` = "low". Every other light call keeps the source's effort. The token floor
  (`HAIKU_ROOM`, 8,000) is unchanged; the review's test ran L-low at that limit.
- **L3, rule 5 only where the second look would fall to the light model.** In `Cairn.check_cart` the cart that is
  exactly the listing a heavy review named is kept without another judgment only when the heavy cart judgment no
  longer fits (`HEAVY not in self.judges()`). Where it fits, the cart is judged as in the source.

Usage (repository root): python3 -I -B forks/fork_3/analysis/v1-build/make_v1.py
"""
import ast
import hashlib
import io
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PATH = ROOT / 'forks/fork_3/agent.py'
V0_SHA = '45b23a83a874f0d857e669942f9a92734bf5cb456f11dd6dad8e5ac3aeb737b5'

EDITS = [
    ('_spend_fits',
     """    if kind == 'plan' and _spend_side(model) == HEAVY:
        return guess + SPEND_LOOP[min(max(len(obj.items), 1), len(SPEND_LOOP)) - 1] + SPEND_GUESS['judge', LIGHT] <= room
""",
     ''),
    ('KmAsk.call_model',
     """body['reasoning'] = {'effort': _v14_effort(self, tools), 'exclude': True}""",
     """body['reasoning'] = {'effort': PLAN_EFFORT if _spend_kind(messages) == 'plan' else _v14_effort(self, tools), 'exclude': True}"""),
    ('Cairn.check_cart',
     """if named and named[0] == self.version and ids == [named[1]] and (key not in self.checked):""",
     """if named and named[0] == self.version and ids == [named[1]] and (key not in self.checked) and (HEAVY not in self.judges()):"""),
]

MODULE = [
    ("SPEND_LOOP = (0.0068, 0.0071, 0.0179, 0.0148, 0.029)\n", ''),
    ("HAIKU_ROOM = 8000\n", "HAIKU_ROOM = 8000\nPLAN_EFFORT = 'low'\n"),
]

CHANGED = {'_spend_fits', 'KmAsk.call_model', 'Cairn.check_cart'}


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
    assert body.count(old) == 1, (name, old[:60], body.count(old))
    return head + body.replace(old, new) + tail


def module_level(text):
    tree = ast.parse(text)
    return {ast.unparse(n) for n in tree.body if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}


def main():
    raw = PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == V0_SHA, 'forks/fork_3/agent.py is not v0'
    text = raw.decode('utf-8')
    before, top_before = locate(text), module_level(text)
    for name, old, new in EDITS:
        text = edit_unit(text, name, old, new)
    for old, new in MODULE:
        assert text.count(old) == 1, old[:60]
        text = text.replace(old, new)
    tree = ast.parse(text)
    assert not any(isinstance(n, ast.Name) and n.id == 'SPEND_LOOP' for n in ast.walk(tree)), 'SPEND_LOOP still read'
    after = locate(text)
    changed = sorted(n for n in after if n in before and ast.dump(after[n]) != ast.dump(before[n]))
    added = sorted(n for n in after if n not in before)
    removed = sorted(n for n in before if n not in after)
    assert set(changed) == CHANGED and not added and not removed, (changed, added, removed)
    top_after = module_level(text)
    top_gone, top_new = sorted(top_before - top_after), sorted(top_after - top_before)
    assert top_gone == ['SPEND_LOOP = (0.0068, 0.0071, 0.0179, 0.0148, 0.029)'] and top_new == ["PLAN_EFFORT = 'low'"], (top_gone, top_new)
    assert not [t for t in tokenize.generate_tokens(io.StringIO(text).readline) if t.type == tokenize.COMMENT], 'a comment'
    PATH.write_text(text, encoding='utf-8')
    data = PATH.read_bytes()
    print(f'units changed ({len(changed)}): {", ".join(changed)}; units added 0; units removed 0')
    print(f'module level: removed {top_gone}; added {top_new}')
    print(f'written: {PATH.relative_to(ROOT)}: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()
