"""Runs that sent fewer property questions than the world's message budget (field max messages per run), and what
the paired sasu_v8 runs heard on the same tasks. Usage: python3 -I -B shortruns.py ANN_PKL"""
import sys, collections, pickle
sys.dont_write_bytecode = True
runs = pickle.load(open(sys.argv[1], 'rb'))
budget = {}
for w in {r['world'] for r in runs}:
    budget[w] = collections.Counter(len(r['msgs']) for r in runs if r['world'] == w).most_common(1)[0][0]
print('budget (modal messages per run):', {w[:6]: b for w, b in budget.items()})
by = collections.defaultdict(list)
for r in runs:
    by[r['task']].append(r)
agg = collections.defaultdict(collections.Counter)
for a in ('train', 'sasu_v8', 'Curlew2'):
    for r in runs:
        if r['agent'] != a:
            continue
        nq = sum(1 for m in r['msgs'] if m['props'])
        short = nq < budget[r['world']]
        if not short:
            continue
        why = 'fewer messages sent' if len(r['msgs']) < budget[r['world']] else 'a non-property message'
        agg[a][why] += 1
        agg[a]['passed'] += r['passed']
        agg[a]['missing held'] += len(r['held2'] - r['heard2'])
        if a == 'train':
            others = [x for x in by[r['task']] if x['agent'] == 'sasu_v8']
            print(f"  {r['world'][:6]} {r['task']} {r['validator'][:6]} {'P' if r['passed'] else '.'} {why:24s} nq={nq} held={sorted(r['held2'])} heard={sorted(r['heard2'] & r['held2'])} "
                  f"| sasu: " + ' '.join(f"{'P' if x['passed'] else '.'}nq={sum(1 for m in x['msgs'] if m['props'])}/heard={sorted(x['heard2'] & x['held2'])}" for x in others))
for a, c in agg.items():
    print(a, dict(c))
