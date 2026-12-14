"""fork_2 v18: v17 with changes B, C and D of the v18 briefing (notes/fork2-phase1-phase2-wesley-2026-12-13/v18-briefing.md),
built as the briefing's reference is built, and the two points the briefing leaves to the build.

1. **The reference, rebuilt from v17's bytes** with Wesley's own build scripts, in the briefing's order:
   `arms/build_j.py ej5` (B: the cart judge is told each cheaper listing's category; a heavy review is not undone by a
   light one), `arms/build_k.py k6` (C: the planner picks among the keys read, names a misspelt key in a field of its
   own, and replies with nothing but the JSON) and `arms/build_cap.py 1.0 0.8` (D: the ceiling rises to $0.0489 for
   calls of the light model; every heavy call keeps $0.0377). The result must equal `arms/v17_j5k6_capl.py`
   (`646b572c…`) byte for byte.
2. **The build's two points** (briefing, section 2.1, "What the prototype leaves to the build"):
   - `CartCheck.check_cart` reads whether a review came from the heavy model from the call itself: the last judgment
     call of this check that answered (`model_rows`, kind `check` or `check.judges`, no `status`), not from what the
     check cost (at least $0.004).
   - The state the prototype made on first use through `self.__dict__` lives where its class keeps its state:
     `review_named` and `review_stands` in `CartCheck._state`, `said_as` in `Interview._state`.

Usage (repository root): python3 -I -B forks/fork_2/analysis/v18-build/make_v18.py
"""
import ast
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
V17 = ROOT / 'forks/fork_2/agent_v17.py'
V17_SHA = '2b23198ad586b55e19b5de27902d1259aa18056c1531c4b015fb98a59c0889a9'
ARMS = ROOT / 'notes/fork2-phase1-phase2-wesley-2026-12-13/arms'
REF_SHA = '646b572c3f86514b39f85f13702fa4abc6f2e2baeca9cd3abf9397c50f3beb39'
OUT = ROOT / 'forks/fork_2/agent.py'

EDITS = [
    ('CartCheck._state', """        self.checked: set[str] = set()
""", """        self.checked: set[str] = set()
        self.review_named: tuple[int, set[str]] = (-1, set())
        self.review_stands: dict[str, list[Any]] = {}
"""),
    ('Interview._state', """        self.asked = False
""", """        self.asked = False
        self.said_as: dict[str, str] = {}
"""),
    ('CartCheck.check_cart', """        named = self.__dict__.get('review_named') or (None, set())
""", """        named = self.review_named
"""),
    ('CartCheck.check_cart', """        stands = self.__dict__.setdefault('review_stands', {})
""", """        stands = self.review_stands
"""),
    ('CartCheck.check_cart', """        spent_before = self.cost
""", """        rows_before = len(self.model_rows)
"""),
    ('CartCheck.check_cart', """        by_heavy = self.cost - spent_before >= 0.004
""", """        answered = [row for row in self.model_rows[rows_before:] if row.get('call') in ('check', 'check.judges') and 'status' not in row]
        by_heavy = bool(answered) and answered[-1].get('model') == HEAVY
"""),
    ('CartCheck.check_cart', """            self.__dict__.setdefault('review_stands', {})[key] = [0, text]
""", """            self.review_stands[key] = [0, text]
"""),
    ('Interview.told_about', """self.__dict__.get('said_as', {})""", """self.said_as"""),
    ('Interview.ask_text', """self.__dict__.get('said_as', {})""", """self.said_as"""),
    ('Interview.question', """self.__dict__.get('said_as', {})""", """self.said_as"""),
    ('Interview.lanes_in_order', """(self.__dict__.setdefault('said_as', {}).get(key) != said)""", """(self.said_as.get(key) != said)"""),
    ('Interview.lanes_in_order', """if self.__dict__.setdefault('said_as', {}).get(alike[0]) != label:""", """if self.said_as.get(alike[0]) != label:"""),
]


def units(text):
    out = {}
    for n in ast.parse(text).body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out[n.name] = n
        elif isinstance(n, ast.ClassDef):
            for m in n.body:
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out[f'{n.name}.{m.name}'] = m
    return out


def edit(text, name, old, new):
    node = units(text)[name]
    lines = text.split('\n')
    head, body, tail = '\n'.join(lines[:node.lineno - 1]), '\n'.join(lines[node.lineno - 1:node.end_lineno]), '\n'.join(lines[node.end_lineno:])
    assert body.count(old) == 1, (name, old[:50], body.count(old))
    return head + '\n' + body.replace(old, new) + '\n' + tail


def main():
    assert hashlib.sha256(V17.read_bytes()).hexdigest() == V17_SHA, 'agent_v17.py is not v17'
    with tempfile.TemporaryDirectory() as tmp:
        j, k, cap = Path(tmp) / 'j5.py', Path(tmp) / 'j5k6.py', Path(tmp) / 'j5k6_capl.py'
        for args in ((ARMS / 'build_j.py', V17, j, 'ej5'), (ARMS / 'build_k.py', j, k, 'k6'), (ARMS / 'build_cap.py', k, cap, '1.0', '0.8')):
            subprocess.run([sys.executable, '-I', '-B'] + [str(a) for a in args], check=True, capture_output=True, text=True)
        reference = cap.read_text(encoding='utf-8')
    assert hashlib.sha256(reference.encode()).hexdigest() == REF_SHA, 'the rebuilt reference differs from v17_j5k6_capl.py'
    print(f'reference rebuilt from v17 with build_j ej5, build_k k6, build_cap 1.0 0.8: {len(reference.encode())} bytes, {REF_SHA[:16]}… (equal)')
    text = reference
    for name, old, new in EDITS:
        text = edit(text, name, old, new)
    tree = ast.parse(text)
    left = [n.lineno for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in ('get', 'setdefault')
            and isinstance(n.func.value, ast.Attribute) and n.func.value.attr == '__dict__' and n.args and isinstance(n.args[0], ast.Constant)
            and n.args[0].value in ('said_as', 'review_named', 'review_stands')]
    assert not left, f'state still made through __dict__ at lines {left}'
    v17, ref, mine = units(V17.read_text()), units(reference), units(text)
    dump = lambda n: ast.dump(n, include_attributes=False)
    print('against the reference, units changed:', sorted(n for n in mine if n in ref and dump(mine[n]) != dump(ref[n])))
    print('against v17, units changed:', sorted(n for n in mine if n in v17 and dump(mine[n]) != dump(v17[n])), '; added:', sorted(set(mine) - set(v17)))
    OUT.write_text(text, encoding='utf-8')
    data = OUT.read_bytes()
    print(f'written {OUT.relative_to(ROOT)}: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()
