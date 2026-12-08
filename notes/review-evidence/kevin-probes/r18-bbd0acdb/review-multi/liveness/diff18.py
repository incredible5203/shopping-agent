"""Changed multi probe outputs: r17 central rerun (e8bb2e5b) vs r16-round rerun (497a90f0)."""
import os, re, difflib, collections, sys
NEW = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r18-bbd0acdb/rerun'
OLD = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/rerun'
SUBS = ['r11/M0', 'r11/M1', 'r12/review-multi/own', 'r12/review-multi/fork_a', 'r12/review-multi/fork_b', 'r13/review-multi', 'r14/review-multi',
        'r15/review-multi/own', 'r15/review-multi/money', 'r15/review-multi/tf6']
def norm(s):
    s = re.sub(r'cpu=[0-9.]+s', 'cpu=X', s); s = re.sub(r'\b0x[0-9a-f]+\b', '0x', s)
    s = re.sub(r'wall=[0-9.]+', 'wall=X', s); s = re.sub(r'[0-9.]+ ?s\b(?=[ )|,])', 'Ns', s)
    s = re.sub(r'\d+ bytes', 'N bytes', s); s = re.sub(r'sha256=\w+', 'sha', s); s = re.sub(r'(constraint_table|basket_frontier)\.v\d+', r'\1.vX', s)
    s = re.sub(r"bounded inference unresolved: [^'\]]*", 'BLOCKED', s); s = s.replace('contract_or_evidence_unresolved', 'BLOCKED')
    return s
same = changed = missing = 0; out = []
for sub in SUBS:
    d = os.path.join(NEW, sub)
    if not os.path.isdir(d): out.append('NO-NEW-DIR ' + sub); continue
    for f in sorted(os.listdir(d)):
        if not f.endswith('.new.out'): continue
        old = os.path.join(OLD, sub, f)
        if not os.path.exists(old): missing += 1; out.append(f'MISSING-OLD {sub}/{f}'); continue
        a = norm(open(old, errors='replace').read()).splitlines(); b = norm(open(os.path.join(d, f), errors='replace').read()).splitlines()
        if a == b: same += 1; continue
        changed += 1
        dl = [l for l in difflib.unified_diff(a, b, lineterm='', n=0) if not l.startswith(('---', '+++', '@@'))]
        out.append(f'CHANGED {sub}/{f}: {len(dl)} diff lines')
print(f"{same+changed+missing} outputs: same={same} changed={changed} missing_old={missing}")
print('\n'.join(out))
