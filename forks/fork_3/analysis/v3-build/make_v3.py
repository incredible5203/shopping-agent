"""fork_3 v3: v2 with the light decline review at reasoning effort "low" (L4).

Reads v2's bytes (forks/fork_3/agent.py as make_v2.py left it, checked by SHA-256), applies the edit below and writes
it back. The edit is made inside one named unit (found by syntax tree) and must match there exactly once.

- **L4, the light decline review at effort "low".** In `Cairn.call_model` a light call whose kind is the decline
  review (`AUDIT`, read by `_spend_kind` as `review`, as the guard reads it) sends effort `REVIEW_EFFORT` = "low".
  Every other light call of this engine keeps the source's effort. The token floor (8,000) is unchanged.
  - **Why** (forks/fork_3/build-log-agent-v2.md): on both baskets of v2's judges that reached a decline review, the
    light review at "high" spent its 8,000 tokens thinking and returned nothing, and both baskets were declined with
    an empty cart.
  - **The replay** (forks/fork_3/analysis/v3-prep/README.md): at "low" 45 of 45 reviews came back, in 13-20 s on
    the baskets. The one-item decisions matched "high" on 33 of 39. One basket call at 20.27 s was over the
    registered 20-second line, and the user approved that exception on December 15.

Usage (repository root): python3 -I -B forks/fork_3/analysis/v3-build/make_v3.py
"""
import ast
import hashlib
import io
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SOURCE = ROOT / 'forks/fork_3/agent.py'
PATH = ROOT / 'forks/fork_3/agent.py'
V2_SHA = '0312074672dd236257be720c8bdc09a3deef134c6fa466c01f97ddca9c57abd1'

EDITS = [
    ('Cairn.call_model',
     """body['reasoning'] = {'effort': _v14_effort(self, tools), 'exclude': True}""",
     """body['reasoning'] = {'effort': REVIEW_EFFORT if _spend_kind(messages) == 'review' else _v14_effort(self, tools), 'exclude': True}"""),
]

MODULE = [
    ("PLAN_EFFORT = 'low'\n", "PLAN_EFFORT = 'low'\nREVIEW_EFFORT = 'low'\n"),
]

CHANGED = {'Cairn.call_model'}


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
    raw = SOURCE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == V2_SHA, 'forks/fork_3/agent.py is not v2'
    text = raw.decode('utf-8')
    before, top_before = locate(text), module_level(text)
    for name, old, new in EDITS:
        text = edit_unit(text, name, old, new)
    for old, new in MODULE:
        assert text.count(old) == 1, old[:60]
        text = text.replace(old, new)
    after = locate(text)
    changed = sorted(n for n in after if n in before and ast.dump(after[n]) != ast.dump(before[n]))
    added = sorted(n for n in after if n not in before)
    removed = sorted(n for n in before if n not in after)
    assert set(changed) == CHANGED and not added and not removed, (changed, added, removed)
    top_after = module_level(text)
    top_gone, top_new = sorted(top_before - top_after), sorted(top_after - top_before)
    assert top_gone == [] and top_new == ["REVIEW_EFFORT = 'low'"], (top_gone, top_new)
    assert not [t for t in tokenize.generate_tokens(io.StringIO(text).readline) if t.type == tokenize.COMMENT], 'a comment'
    PATH.write_text(text, encoding='utf-8')
    data = PATH.read_bytes()
    print(f'units changed ({len(changed)}): {", ".join(changed)}; units added 0; units removed 0')
    print(f'module level: removed {top_gone}; added {top_new}')
    print(f'written: {PATH.relative_to(ROOT)}: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()
