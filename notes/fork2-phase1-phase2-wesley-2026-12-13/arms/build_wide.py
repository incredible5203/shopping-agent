"""The control arm with the source's own spend limits, to measure what the team's ceiling costs (class G's contrast).

The control arm is the source's functions under fork_2's spend guard, whose limits come from the team's ceiling
($0.0377 an episode; the loop slows above 70% of it). The source's own limits are $0.055 and $0.078. This arm
keeps the guard's code and sets the two limits back to the source's values; nothing else differs. An episode of
this arm can cost up to $0.078, which is above the team's ceiling: it is an evaluation arm for local paired runs
and nothing that could be submitted.

usage: python3 -I -B build_wide.py IN_PATH OUT_PATH
"""
import ast
import hashlib
import sys

text = open(sys.argv[1]).read()
EDITS = [("        self.spend_soft = SPEND_CEILING * SOFT_SHARE\n        self.spend_hard = SPEND_CEILING\n",
          "        self.spend_soft = 0.055\n        self.spend_hard = 0.078\n")]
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
changed = sorted(n for n in a if a[n] != b[n])
assert sorted(a) == sorted(b) and changed == ['_Limits.set_times'], changed
open(sys.argv[2], 'w').write(out)
print(f'{sys.argv[2]}: only _Limits.set_times differs (the two spend limits); bytes {len(out.encode())}; sha256 {hashlib.sha256(out.encode()).hexdigest()}')
