"""An evaluation arm for finding F3 of the v18 review: one state for "the loop's call no longer fits".

The change stated in f3-root-cause.md, section 6, points 1 to 3, and nothing else:

  1. the state is set where the fact is known: `think` sets `starved` when the guard refused every model of the
     loop's call for money (a provider failure or the call count does not set it), and records it once in the trace;
  2. the loop ends there: on a miss with `starved` set it leaves at once, without a second attempt or a sleep;
  3. the pass by code runs on that state: its gate is `starved`, or less than `light_room` left as before.

Nothing of the agent is run here: the input is read as text, four functions are edited, and the result is compared
with the input by its syntax tree (exactly those four functions differ, none is added or removed, no top-level
statement changes). The arm is for local paired runs only.

usage: python3 -I -B build_starved.py IN OUT
"""
import ast
import hashlib
import sys

sys.dont_write_bytecode = True
text = open(sys.argv[1]).read()
EDITS = [
    ('        self.misses = 0\n        self.cost = 0.0\n',
     '        self.misses = 0\n        self.starved = False\n        self.cost = 0.0\n'),
    ("        call = CALLS[kind]\n        for model in call.models if models is None else models:\n            if self.calls >= self.limits.all_calls:\n                return None\n",
     "        call = CALLS[kind]\n        asked = call.models if models is None else models\n        refused = 0\n        for model in asked:\n            if self.calls >= self.limits.all_calls:\n                return None\n"),
    ("            if not self.fits(model, messages, kind):\n                continue\n            self.calls += 1\n            tries = 0\n",
     "            if not self.fits(model, messages, kind):\n                refused += 1\n                continue\n            self.calls += 1\n            tries = 0\n"),
    ("                if self.key_spent(status):\n                    self.no_credit = True\n                    return None\n        return None\n\n    def key_spent(",
     "                if self.key_spent(status):\n                    self.no_credit = True\n                    return None\n"
     "        if kind == 'loop' and refused == len(asked) and (not self.starved):\n            self.starved = True\n"
     "            self.trace.append({'kind': 'starved', 'cost': round(self.cost, 4), 'left': self.left()})\n        return None\n\n    def key_spent("),
    ("                self.misses += 1\n                if self.no_credit or self.calls >= self.limits.all_calls:\n                    break\n",
     "                self.misses += 1\n                if self.no_credit or self.starved or self.calls >= self.limits.all_calls:\n                    break\n"),
    ("or self.cost + self.limits.light_room <= self.limits.spend_hard:\n            return\n        self.trace.append({'kind': 'code_pass'",
     "or (self.cost + self.limits.light_room <= self.limits.spend_hard and (not self.starved)):\n            return\n        self.trace.append({'kind': 'code_pass'"),
]
WANT = {'start_counts', 'think', 'turns', 'code_pass'}
out = text
for old, new in EDITS:
    assert out.count(old) == 1, (out.count(old), old[:80])
    out = out.replace(old, new)
compile(out, 'arm', 'exec')


def parts(src):
    funcs, rest = {}, []

    def walk(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                funcs[prefix + child.name] = ast.dump(child)
                walk(child, prefix + child.name + '.')
            elif isinstance(child, ast.ClassDef):
                walk(child, prefix + child.name + '.')
    tree = ast.parse(src)
    walk(tree, '')
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            rest.append(ast.dump(node))
    return funcs, rest


(fa, ra), (fb, rb) = parts(text), parts(out)
assert sorted(fa) == sorted(fb), 'a function was added or removed'
assert ra == rb, 'a top-level statement changed'
changed = sorted(n for n in fa if fa[n] != fb[n])
assert {n.rsplit('.', 1)[-1] for n in changed} == WANT and len(changed) == len(WANT), changed
open(sys.argv[2], 'w').write(out)
print(f"{sys.argv[2]}: functions that differ from {sys.argv[1].rsplit('/', 1)[-1]}: {changed}")
print(f'   bytes {len(out.encode())}; sha256 {hashlib.sha256(out.encode()).hexdigest()}')
