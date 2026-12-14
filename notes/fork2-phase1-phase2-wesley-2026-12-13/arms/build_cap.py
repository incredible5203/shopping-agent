"""An arm whose spend ceiling takes a larger share of the validator's run cap (the user's decision of December 14).

fork_2's guard derives one ceiling for an episode from the validator's two run caps ($2 for 30 tasks, $5 for 90):
CAP_SHARE of the cap, divided by the tasks, less the validator's own share of a task. v17 has CAP_SHARE = 0.8, which
gives $0.0377 (the loop slows at 70% of it, $0.0264). This build changes that one constant and nothing else: with
1.0 the ceiling is $0.0489 and the soft limit $0.0342, and the worst case of a run (every episode at the ceiling)
equals the cap. It is an evaluation arm for local paired runs.

usage: python3 -I -B build_cap.py IN_PATH OUT_PATH SHARE
"""
import ast
import hashlib
import sys

sys.dont_write_bytecode = True
text, share = open(sys.argv[1]).read(), float(sys.argv[3])
old, new = 'CAP_SHARE = 0.8\n', f'CAP_SHARE = {share}\n'
assert text.count(old) == 1, text.count(old)
out = text.replace(old, new)


def parts(src):
    """every top-level statement and every function, dumped, by name"""
    got = {}

    def walk(node, prefix):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                got[prefix + child.name] = ast.dump(child)
                walk(child, prefix + child.name + '.')
            elif isinstance(child, ast.ClassDef):
                walk(child, prefix + child.name + '.')
    tree = ast.parse(src)
    walk(tree, '')
    for n, node in enumerate(tree.body):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            got[f'statement {n}'] = ast.dump(node)
    return got


a, b = parts(text), parts(out)
changed = sorted(n for n in a if a[n] != b.get(n))
assert sorted(a) == sorted(b) and len(changed) == 1 and 'CAP_SHARE' in a[changed[0]], changed
scope = {}
for node in ast.parse(out).body:                      # the constants only: nothing of the agent is run
    if isinstance(node, ast.Assign) and all(isinstance(t, ast.Name) and t.id.isupper() for t in node.targets):
        names = {t.id for t in node.targets}
        if names & {'RUN_CAPS', 'CAP_SHARE', 'VALIDATOR_SHARE', 'SPEND_CEILING', 'SOFT_SHARE'}:
            exec(compile(ast.Module([node], []), 'constants', 'exec'), scope)
ceiling = scope['SPEND_CEILING']
worst = [(cap, tasks, tasks * (ceiling + scope['VALIDATOR_SHARE'])) for cap, tasks in scope['RUN_CAPS']]
open(sys.argv[2], 'w').write(out)
print(f"{sys.argv[2]}: one statement differs (CAP_SHARE = {share}); ceiling ${ceiling:.4f}, soft limit ${ceiling * scope['SOFT_SHARE']:.4f}; "
      + '; '.join(f'worst case of a run of {tasks} tasks ${w:.3f} of ${cap:.0f}' for cap, tasks, w in worst)
      + f'; bytes {len(out.encode())}; sha256 {hashlib.sha256(out.encode()).hexdigest()}')
