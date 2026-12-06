"""List changed multi probe outputs: r16 rerun (497a90f0) vs r15-round rerun (62b7640) / saved r15 outputs."""
import os, sys, difflib, re
NEW = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/rerun'
OLD = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/rerun'
R15 = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi'
pairs = []
for sub in ['r11/M0', 'r11/M1', 'r12/review-multi/own', 'r12/review-multi/fork_a', 'r12/review-multi/fork_b', 'r13/review-multi', 'r14/review-multi']:
    for f in sorted(os.listdir(os.path.join(NEW, sub))):
        if f.endswith('.new.out'):
            pairs.append((sub, f, os.path.join(OLD, sub, f), os.path.join(NEW, sub, f)))
for sub in ['own', 'money', 'tf6']:
    for f in sorted(os.listdir(os.path.join(NEW, 'r15/review-multi', sub))):
        if f.endswith('.new.out'):
            stem = f[:-8]
            old = os.path.join(R15, sub, stem.replace('_old', '') + '.out')
            pairs.append(('r15/' + sub, f, old, os.path.join(NEW, 'r15/review-multi', sub, f)))
def norm(s):
    s = re.sub(r'cpu=[0-9.]+s', 'cpu=X', s); s = re.sub(r'\b0x[0-9a-f]+\b', '0x', s)
    s = re.sub(r'wall=[0-9.]+', 'wall=X', s); s = re.sub(r'[0-9.]+ ?s\b(?=[ )|,])', 'Ns', s)
    s = s.replace('v19', 'vNEW').replace('v18', 'vNEW').replace('v17', 'vALT').replace('v16', 'vALT')
    return s
same = changed = missing = 0
out = []
for sub, f, old, new in pairs:
    if not os.path.exists(old):
        missing += 1; out.append(f'MISSING-OLD {sub}/{f}'); continue
    a = norm(open(old, errors='replace').read()).splitlines(); b = norm(open(new, errors='replace').read()).splitlines()
    if a == b:
        same += 1; continue
    changed += 1
    d = [l for l in difflib.unified_diff(a, b, lineterm='', n=0) if not l.startswith(('---', '+++', '@@'))]
    out.append(f'CHANGED {sub}/{f}: {len(d)} diff lines')
if __name__=="__main__": print(f"{len(pairs)} outputs: same={same} changed={changed} missing_old={missing}")
if __name__=="__main__": print("\n".join(out))
