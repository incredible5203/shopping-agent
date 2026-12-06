import os, re, sys, difflib, json
OLD = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/rerun'
NEW = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/rerun'
DIRS = ['r11/X0', 'r11/X1'] + ['r12/' + d for d in os.listdir(OLD + '/r12') if 'mixed' in d] + ['r13/' + d for d in os.listdir(OLD + '/r13') if 'mixed' in d] + ['r14/' + d for d in os.listdir(OLD + '/r14') if 'mixed' in d]
def norm(s):
    s = re.sub(r'0x[0-9a-f]+', '0x', s)
    s = re.sub(r'\d+\.\d+ ?s\b', 'Ts', s)
    s = re.sub(r"elapsed[^,]*", 'elapsed', s)
    s = re.sub(r'mixed_adaptive\.(orchestrator|transaction_workflow)\.v\d+', r'mixed_adaptive.\1.vN', s)
    s = re.sub(r'\b[0-9a-f]{12,64}\b', 'HASH', s)
    s = re.sub(r'\b5\d\d,?\d{3} bytes', 'NBYTES', s)
    return s
res = {'same': [], 'changed': [], 'missing_new': [], 'missing_old': []}
for d in DIRS:
    od, nd = os.path.join(OLD, d), os.path.join(NEW, d)
    for root, _, files in os.walk(od):
        for f in files:
            if not f.endswith('.out'): continue
            rel = os.path.relpath(os.path.join(root, f), OLD)
            o = os.path.join(OLD, rel); n = os.path.join(NEW, rel)
            if not os.path.exists(n): res['missing_new'].append(rel); continue
            a, b = norm(open(o, errors='replace').read()), norm(open(n, errors='replace').read())
            (res['same'] if a == b else res['changed']).append(rel)
    for root, _, files in os.walk(nd):
        for f in files:
            if f.endswith('.out'):
                rel = os.path.relpath(os.path.join(root, f), NEW)
                if not os.path.exists(os.path.join(OLD, rel)): res['missing_old'].append(rel)
print({k: len(v) for k, v in res.items()})
for k in ('changed', 'missing_new', 'missing_old'):
    print('==', k); [print('  ', x) for x in sorted(res[k])]
json.dump(res, open('/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-mixed/liveness/cmp.json', 'w'), indent=1)
