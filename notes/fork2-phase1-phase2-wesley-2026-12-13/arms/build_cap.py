"""Arms whose spend ceiling takes a larger share of the validator's run cap (the user's decision of December 14).

fork_2's guard derives one ceiling for an episode from the validator's two run caps ($2 for 30 tasks, $5 for 90):
CAP_SHARE of the cap, divided by the tasks, less the validator's own share of a task. v17 has CAP_SHARE = 0.8, which
gives $0.0377 (the loop slows at 70% of it, $0.0264). With 1.0 the ceiling is $0.0489 and the soft limit $0.0342,
and the worst case of a run (every episode at the ceiling) equals the cap. Two forms:

  build_cap.py IN OUT SHARE              the one constant changes and nothing else. Every gate of the guard moves
                                         with it, and the first to open are those of the heavy model: the plan (a
                                         heavy plan costs about $0.010 more than a light one on a task of three or
                                         four items) and the cart judges.
  build_cap.py IN OUT SHARE HEAVY_SHARE  the ceiling rises for the light model only. Every gate that decides whether
                                         a call goes to the heavy model (the plan, the judges, the review of a dear
                                         line, the trail, and the last check before any call that is not the light
                                         model's) keeps the line HEAVY_SHARE gives; with 0.8 that is the $0.0377 the
                                         heavy calls have now. An episode that stays under the old soft limit runs
                                         exactly as before; one that reached it has the difference for its loop.

Both are evaluation arms for local paired runs.
"""
import ast
import hashlib
import sys

sys.dont_write_bytecode = True
text, share = open(sys.argv[1]).read(), float(sys.argv[3])
heavy = float(sys.argv[4]) if len(sys.argv) > 4 else None
EDITS = [('CAP_SHARE = 0.8\n', f'CAP_SHARE = {share}\n')]
WANT = set()
if heavy is not None:
    EDITS = [
        ('CAP_SHARE = 0.8\n', f'CAP_SHARE = {share}\nHEAVY_SHARE = {heavy}\n'),
        ('SPEND_CEILING = min((CAP_SHARE * cap / tasks - VALIDATOR_SHARE for cap, tasks in RUN_CAPS))\n',
         'SPEND_CEILING = min((CAP_SHARE * cap / tasks - VALIDATOR_SHARE for cap, tasks in RUN_CAPS))\n'
         'HEAVY_CEILING = min((HEAVY_SHARE * cap / tasks - VALIDATOR_SHARE for cap, tasks in RUN_CAPS))\n'),
        ('        self.spend_hard = SPEND_CEILING\n', '        self.spend_hard = SPEND_CEILING\n        self.heavy_hard = HEAVY_CEILING\n'),
        ('        if self.cost + guess + room <= self.limits.spend_hard:\n', '        if self.cost + guess + room <= self.limits.heavy_hard:\n'),
        ("        if self.cost + guess <= self.limits.spend_hard:\n            return True\n        self.trace.append({'kind': 'spend_skip'",
         "        if self.cost + guess <= (self.limits.spend_hard if model == LIGHT else self.limits.heavy_hard):\n            return True\n        self.trace.append({'kind': 'spend_skip'"),
        ('        if self.cost <= limit and self.cost + self.limits.heavy_room <= self.limits.spend_hard:\n',
         '        if self.cost <= limit and self.cost + self.limits.heavy_room <= self.limits.heavy_hard:\n'),
        ("        guess = self.heavy_guess(prompt, 'trail')\n        if self.cost + guess <= self.limits.spend_hard:\n",
         "        guess = self.heavy_guess(prompt, 'trail')\n        if self.cost + guess <= self.limits.heavy_hard:\n"),
        ("            guess = self.heavy_guess(prompt, 'audit.dear')\n            if self.cost + guess <= self.limits.spend_hard:\n",
         "            guess = self.heavy_guess(prompt, 'audit.dear')\n            if self.cost + guess <= self.limits.heavy_hard:\n"),
    ]
    WANT = {'_Limits.set_times', 'Loom.heavy_plan_fits', 'Loom.fits', 'Loom.judges', 'Loom.trail_models', 'Loom.dear_review'}
out = text
for old, new in EDITS:
    assert out.count(old) == 1, (out.count(old), old[:70])
    out = out.replace(old, new)
compile(out, 'arm', 'exec')


def parts(src):
    """every function, dumped, by name; and the top-level statements that are not definitions"""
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
changed = {n.split('.', 1)[-1] if False else n for n in fa if fa[n] != fb.get(n)}
short = {'.'.join(n.split('.')[-2:]) for n in changed}
assert sorted(fa) == sorted(fb), 'a function was added or removed'
assert (not WANT and not changed) or (WANT and len(changed) == len(WANT) and all(any(n.endswith(w.split('.', 1)[-1]) for n in changed) for w in WANT)), sorted(changed)
statements = [s for s in rb if s not in ra]
assert len(statements) == (1 if heavy is None else 3) and all('CAP_SHARE' in s or 'HEAVY_SHARE' in s or 'HEAVY_CEILING' in s for s in statements), statements
scope = {}
for node in ast.parse(out).body:                      # the constants only: nothing of the agent is run
    if isinstance(node, ast.Assign) and all(isinstance(t, ast.Name) and t.id.isupper() for t in node.targets):
        if {t.id for t in node.targets} & {'RUN_CAPS', 'CAP_SHARE', 'HEAVY_SHARE', 'VALIDATOR_SHARE', 'SPEND_CEILING', 'HEAVY_CEILING', 'SOFT_SHARE'}:
            exec(compile(ast.Module([node], []), 'constants', 'exec'), scope)
ceiling = scope['SPEND_CEILING']
worst = [(cap, tasks, tasks * (ceiling + scope['VALIDATOR_SHARE'])) for cap, tasks in scope['RUN_CAPS']]
open(sys.argv[2], 'w').write(out)
print(f"{sys.argv[2]}: {len(statements)} constant statement(s) differ; functions that differ: {sorted(short) or 'none'}")
print(f"   ceiling ${ceiling:.4f}, soft limit ${ceiling * scope['SOFT_SHARE']:.4f}" + (f", heavy calls held to ${scope['HEAVY_CEILING']:.4f}" if heavy is not None else '')
      + '; ' + '; '.join(f'worst case of a run of {tasks} tasks ${w:.3f} of ${cap:.0f}' for cap, tasks, w in worst))
print(f'   bytes {len(out.encode())}; sha256 {hashlib.sha256(out.encode()).hexdigest()}')
