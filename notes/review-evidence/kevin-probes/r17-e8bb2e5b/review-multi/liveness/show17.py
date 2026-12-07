import sys, difflib
sys.path.insert(0, '.')
from diff17 import norm, NEW, OLD
for rel in sys.argv[1:]:
    a = norm(open(f'{OLD}/{rel}', errors='replace').read()).splitlines(); b = norm(open(f'{NEW}/{rel}', errors='replace').read()).splitlines()
    print('#####', rel)
    for l in difflib.unified_diff(a, b, lineterm='', n=0):
        if not l.startswith(('---', '+++')): print(l[:330])
