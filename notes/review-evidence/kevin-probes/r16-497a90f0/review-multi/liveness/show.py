import sys, difflib, re
sys.path.insert(0, '.')
from diff_multi import norm
old, new = sys.argv[1], sys.argv[2]
a = norm(open(old, errors='replace').read()).splitlines(); b = norm(open(new, errors='replace').read()).splitlines()
for l in difflib.unified_diff(a, b, lineterm='', n=int(sys.argv[3]) if len(sys.argv) > 3 else 0):
    print(l[:400])
