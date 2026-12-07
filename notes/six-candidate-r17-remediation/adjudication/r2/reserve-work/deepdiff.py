import json, sys
from rows import rows
def paths(a, b, p=''):
    if type(a) != type(b):
        return [p]
    if isinstance(a, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append(p + '.' + k)
            else:
                out += paths(a[k], b[k], p + '.' + k)
        return out
    if isinstance(a, list):
        if len(a) != len(b):
            return [p + '[len]']
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += paths(x, y, p + '[]')
        return out
    return [] if a == b else [p]
for inv in map(int, sys.argv[1:]):
    ca, _ = rows('control', inv); cb, _ = rows('current', inv)
    allp = {}
    for i, (x, y) in enumerate(zip(ca, cb)):
        for q in paths(x, y):
            allp.setdefault(q, []).append(i)
    print(inv, len(ca), len(cb), {k: v for k, v in allp.items()})
