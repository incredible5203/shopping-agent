"""An arm with the spend guard's estimates set to the costs the recorded runs show (a prototype for the plan's WP1).

The guard itself is unchanged: before every call it adds the call's guess to the spend so far and refuses the call
if the sum passes the per-episode ceiling. Only what it guesses changes, in three places:

  IN_PRIOR[HEAVY]  1e-06 -> 7e-07 a char    (recorded: $2.00 a million input tokens at about 3 chars a token)
  OUT_KIND         new: the output cost assumed for a heavy call kind before one was seen in the episode:
                   plan and check.judges $0.0085 (the largest output recorded for either is 828 tokens, $0.0083);
                   any other kind keeps the old prior of $0.012
  STEP_ROOM        0.00015 -> 0.00008 a step left (recorded: the loop costs about $0.00012 a step used, and runs use
                   about 65% of the steps they have left when the plan is made)

The margin of 25% on every guess and the ceiling stay. Input: an arm file (the control arm or v17); output: the
same file with those three changes, checked function by function.

usage: python3 -I -B build_gc.py IN_PATH OUT_PATH
"""
import ast
import hashlib
import sys

text = open(sys.argv[1]).read()
EDITS = [
    ("IN_PRIOR = {HEAVY: 1e-06, LIGHT: 6e-08}", "IN_PRIOR = {HEAVY: 7e-07, LIGHT: 6e-08}\nOUT_KIND = {(HEAVY, 'plan'): 0.0085, (HEAVY, 'check.judges'): 0.0085}"),
    ("STEP_ROOM = 0.00015", "STEP_ROOM = 8e-05"),
    ("        out = max(seen) if seen else max([OUT_PRIOR.get(model, OUT_PRIOR_OTHER)] + [v for (m, _), v in self.out_seen.items() if m == model])",
     "        out = max(seen) if seen else OUT_KIND.get((model, kind)) or max([OUT_PRIOR.get(model, OUT_PRIOR_OTHER)] + [v for (m, _), v in self.out_seen.items() if m == model])"),
]
out = text
for old, new in EDITS:
    assert out.count(old) == 1, (out.count(old), old[:60])
    out = out.replace(old, new)
compile(out, 'arm', 'exec')


def funcs(src):
    got = {}

    def walk(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                got[prefix + child.name] = ast.dump(child)
                walk(child, prefix + child.name + '.')
            elif isinstance(child, ast.ClassDef):
                walk(child, prefix + child.name + '.')
    walk(ast.parse(src), '')
    return got


a, b = funcs(text), funcs(out)
assert sorted(a) == sorted(b) and [n for n in a if a[n] != b[n]] == ['Runtime.call_guess'], [n for n in a if a[n] != b[n]]
open(sys.argv[2], 'w').write(out)
data = out.encode()
print(f'{sys.argv[2]}: only Runtime.call_guess and the constants IN_PRIOR, OUT_KIND, STEP_ROOM differ; bytes {len(data)}; sha256 {hashlib.sha256(data).hexdigest()}')
