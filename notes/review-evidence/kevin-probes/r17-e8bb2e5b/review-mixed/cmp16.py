import os, re, difflib
OLD = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-mixed'
NEW = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-mixed/rerun16'
def norm(s):
    s = re.sub(r'0x[0-9a-f]+', '0x', s); s = re.sub(r'\d+\.\d+ ?s\b', 'Ts', s)
    s = re.sub(r'mixed_adaptive\.(orchestrator|transaction_workflow)\.v\d+', r'mixed_adaptive.\1.vN', s)
    s = re.sub(r'\b[0-9a-f]{12,64}\b', 'HASH', s); s = re.sub(r'\b\d{6} bytes', 'NBYTES', s)
    return s
for sub in ('fresh', 'anthony'):
    for f in sorted(os.listdir(os.path.join(NEW, sub))):
        if not f.endswith('.out'): continue
        o = os.path.join(OLD, sub, f); n = os.path.join(NEW, sub, f)
        if not os.path.exists(o): print('NO-OLD', sub, f); continue
        a, b = norm(open(o).read()), norm(open(n).read())
        print(('same   ' if a == b else 'CHANGED'), sub, f, len(a.splitlines()), len(b.splitlines()))
