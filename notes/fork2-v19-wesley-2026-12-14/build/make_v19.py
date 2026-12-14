"""fork_2 v19: v18's bytes with two repairs, and nothing else (notes/fork2-v19-wesley-2026-12-14/v19-build-brief.md).

  E  A reply of the cart judge that could not be read is not "the call that answered".
     `CartCheck.check_cart` asks whether a review came from the heavy model by the last judgment call of this check
     that answered. A row the agent marked `unread` (a reply that is not the JSON asked for) counted as an answer, so
     a light verdict followed by an unread heavy reply was treated as a heavy review. The filter now leaves such a row
     out. One unit: `CartCheck.check_cart`.

  F  One state for "the loop's call no longer fits under the spend line".
     `Runtime.think` sets `starved` when the spend guard has refused every model of the loop's call, and records it
     once in the trace (kind `starved`). On that state `Loom.turns` leaves the loop at once: no second attempt of the
     same call, no sleep (both belong to a provider that may come back). `Loom.code_pass` runs on that state, although
     more than `light_room` is left under the line. Four units: `Runtime.start_counts`, `Runtime.think`, `Loom.turns`,
     `Loom.code_pass`.

Nothing of the agent is run here. v18 is read as text and checked by SHA-256; each edit is made inside the unit named,
where its old text must occur exactly once; the result is compiled and compared with v18 by its syntax tree (exactly the
five units above differ, no unit is added or removed, no top-level statement differs); and its size and SHA-256 must be
the brief's. Only then is the file written. If any check fails, nothing is written.

Usage (repository root):
  python3 -I -B forks/fork_2/analysis/v19-build/make_v19.py              writes forks/fork_2/agent.py
  python3 -I -B forks/fork_2/analysis/v19-build/make_v19.py --out PATH   writes PATH instead (a dry check)
"""
import ast
import hashlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').is_file() and (p / 'forks' / 'fork_2').is_dir())
V18 = ROOT / 'forks/fork_2/agent_v18.py'
V18_SHA = '9ea1bde8769a937686a5c316140eea3629138006986c6cf15c098f341716b8d7'
V18_BYTES = 788651
OUT = ROOT / 'forks/fork_2/agent.py'
V19_SHA = '43a738e744f85f00d3252508d95f4d320103fef1ffceff0605b6117e34f92110'
V19_BYTES = 789029
CHANGED = ['CartCheck.check_cart', 'Loom.code_pass', 'Loom.turns', 'Runtime.start_counts', 'Runtime.think']

EDITS = [
    # E
    ('CartCheck.check_cart',
     "        answered = [row for row in self.model_rows[rows_before:] if row.get('call') in ('check', 'check.judges') and 'status' not in row]",
     "        answered = [row for row in self.model_rows[rows_before:] if row.get('call') in ('check', 'check.judges') and 'status' not in row and (not row.get('unread'))]"),
    # F
    ('Runtime.start_counts',
     "        self.misses = 0",
     "        self.misses = 0\n"
     "        self.starved = False"),
    ('Runtime.think',
     "        call = CALLS[kind]\n"
     "        for model in call.models if models is None else models:",
     "        call = CALLS[kind]\n"
     "        asked = call.models if models is None else models\n"
     "        refused = 0\n"
     "        for model in asked:"),
    ('Runtime.think',
     "            if not self.fits(model, messages, kind):\n"
     "                continue",
     "            if not self.fits(model, messages, kind):\n"
     "                refused += 1\n"
     "                continue"),
    ('Runtime.think',
     "                if self.key_spent(status):\n"
     "                    self.no_credit = True\n"
     "                    return None\n"
     "        return None",
     "                if self.key_spent(status):\n"
     "                    self.no_credit = True\n"
     "                    return None\n"
     "        if kind == 'loop' and refused == len(asked) and (not self.starved):\n"
     "            self.starved = True\n"
     "            self.trace.append({'kind': 'starved', 'cost': round(self.cost, 4), 'left': self.left()})\n"
     "        return None"),
    ('Loom.turns',
     "                if self.no_credit or self.calls >= self.limits.all_calls:\n"
     "                    break",
     "                if self.no_credit or self.starved or self.calls >= self.limits.all_calls:\n"
     "                    break"),
    ('Loom.code_pass',
     "or self.cost + self.limits.light_room <= self.limits.spend_hard:",
     "or (self.cost + self.limits.light_room <= self.limits.spend_hard and (not self.starved)):"),
]


def units(text):
    out = {}
    for node in ast.parse(text).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            out[node.name] = node
        elif isinstance(node, ast.ClassDef):
            for member in node.body:
                if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    out[f'{node.name}.{member.name}'] = member
    return out


def edit(text, name, old, new):
    node = units(text)[name]
    lines = text.split('\n')
    head, body, tail = '\n'.join(lines[:node.lineno - 1]), '\n'.join(lines[node.lineno - 1:node.end_lineno]), '\n'.join(lines[node.end_lineno:])
    assert body.count(old) == 1, f'{name}: the text to replace occurs {body.count(old)} times, not once: {old[:70]!r}'
    return head + '\n' + body.replace(old, new) + '\n' + tail


def top_level(text):
    return [ast.dump(node, include_attributes=False) for node in ast.parse(text).body
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]


def main():
    out = Path(sys.argv[sys.argv.index('--out') + 1]).resolve() if '--out' in sys.argv else OUT
    raw = V18.read_bytes()
    assert len(raw) == V18_BYTES and hashlib.sha256(raw).hexdigest() == V18_SHA, 'forks/fork_2/agent_v18.py is not v18'
    v18 = raw.decode('utf-8', errors='strict')
    text = v18
    for name, old, new in EDITS:
        text = edit(text, name, old, new)
    compile(text, 'agent_v19', 'exec')
    dump = lambda node: ast.dump(node, include_attributes=False)
    before, after = units(v18), units(text)
    assert sorted(before) == sorted(after), 'a unit was added or removed'
    changed = sorted(name for name in after if dump(after[name]) != dump(before[name]))
    assert changed == CHANGED, f'units that differ from v18: {changed}'
    assert top_level(v18) == top_level(text), 'a top-level statement differs from v18'
    data = text.encode('utf-8')
    digest = hashlib.sha256(data).hexdigest()
    assert len(data) == V19_BYTES and digest == V19_SHA, f'the result is not the brief\'s v19: {len(data)} bytes, {digest}'
    out.write_bytes(data)
    assert out.read_bytes() == data
    print(f'v18 read: {len(raw)} bytes, {V18_SHA[:16]}… (equal)')
    print(f'edits made: {len(EDITS)}; units that differ from v18: {", ".join(changed)}')
    print('units added or removed: none; top-level statements that differ: none')
    shown = out.relative_to(ROOT) if out.is_relative_to(ROOT) else out
    print(f'written {shown}: {len(data)} bytes, SHA-256 {digest}')


if __name__ == '__main__':
    main()
