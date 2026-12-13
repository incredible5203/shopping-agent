"""Fork-only lost interview slots: a run that sent fewer property questions than every run of the reference agent
on the same task. Outcome comparison against the reference runs of those tasks.
Usage: python3 -I -B lostslot.py ANN_PKL A REF"""
import sys, collections, pickle, math
sys.dont_write_bytecode = True
runs = pickle.load(open(sys.argv[1], 'rb'))
A, REF = sys.argv[2], sys.argv[3]
by = collections.defaultdict(list)
for r in runs:
    by[r['task']].append(r)
nq = lambda r: sum(1 for m in r['msgs'] if m['props'])
CART_BEFORE = None
rows = []
for t, g in sorted(by.items()):
    ref = [r for r in g if r['agent'] == REF]
    mine = [r for r in g if r['agent'] == A]
    if not ref or not mine:
        continue
    floor = min(nq(r) for r in ref)
    for r in mine:
        if nq(r) < floor:
            kind = 'fewer messages sent' if len(r['msgs']) < max(len(x['msgs']) for x in ref) else 'non-property message'
            rows.append((r, ref, kind))
c = collections.Counter()
for r, ref, kind in rows:
    c[kind] += 1
    c['runs'] += 1
    c['passed'] += r['passed']
    c['ref passed (mean of ref runs)'] += sum(x['passed'] for x in ref) / len(ref)
    c['held missing'] += len(r['held2'] - r['heard2'])
    c['ref held missing (mean)'] += sum(len(x['held2'] - x['heard2']) for x in ref) / len(ref)
    same = [x for x in ref if x['validator'] == r['validator']]
    if same:
        c['shared-validator pairs'] += 1
        c['shared: A passed'] += r['passed']
        c['shared: ref passed'] += same[0]['passed']
    print(f"  {r['world'][:6]} {r['task']} {r['validator'][:6]} {kind:22s} {A} {'P' if r['passed'] else '.'} nq={nq(r)} missing={sorted(r['held2'] - r['heard2'])} | {REF}: "
          + ' '.join(f"{x['validator'][:6]}{'P' if x['passed'] else '.'}nq={nq(x)}miss={sorted(x['held2'] - x['heard2'])}" for x in ref))
print({k: round(v, 2) for k, v in c.items()})
