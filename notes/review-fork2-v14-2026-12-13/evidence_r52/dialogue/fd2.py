"""field_divergence.py's first stage, copied and adapted: refined reply classes (refined.py), own cart parser (race 52
whole-cart tools), and the dialogue stage split by whether the run lost an interview slot (fewer property
questions than the world's modal budget). Per world. Usage: python3 -I -B fd2.py ANN_PKL [validator-prefix]"""
import sys, collections, pickle
sys.dont_write_bytecode = True
runs = pickle.load(open(sys.argv[1], 'rb'))
vp = sys.argv[2] if len(sys.argv) > 2 else ''
budget = {w: collections.Counter(len(r['msgs']) for r in runs if r['world'] == w).most_common(1)[0][0] for w in {r['world'] for r in runs}}
by = collections.defaultdict(list)
for r in runs:
    by[r['task']].append(r)

def how(r, p):
    forms = [m['props'] for m in r['msgs']]
    if any(f == [p] for f in forms):
        return 'alone'
    return 'in a stack' if any(p in f for f in forms) else 'never'

for name in ('train', 'sasu_v8', 'Curlew2'):
    stages = collections.defaultdict(collections.Counter)
    for r in runs:
        if r['agent'] != name or not r['validator'].startswith(vp) or r['passed']:
            continue
        passers = [x for x in by[r['task']] if x['passed'] and x is not r]
        if not passers:
            st = 'no run passed'
        else:
            usual = {p for p in r['held2'] if sum(p in x['heard2'] for x in passers) * 2 > len(passers)}
            lacking = usual - r['heard2']
            if lacking:
                worst = sorted({how(r, p) for p in lacking}, key=['never', 'in a stack', 'alone'].index)[0]
                lost = sum(1 for m in r['msgs'] if m['props']) < budget[r['world']]
                st = f'dialogue: asked {worst}' + (' (slot lost)' if lost else '')
            elif not r['placed']:
                st = 'ending (declined)'
            else:
                orders = {frozenset(x['cart']) for x in passers if x['placed']}
                st = 'same order' if frozenset(r['cart']) in orders else 'choice'
        stages[r['world'][:6]][st] += 1
        stages['ALL'][st] += 1
    print(f'== {name} {vp or "both validators"}')
    for w in sorted(stages):
        d = sum(v for k, v in stages[w].items() if k.startswith('dialogue'))
        print(f'   {w:6s} failed {sum(stages[w].values()):3d} dialogue {d:2d} | ' + '; '.join(f'{k} {v}' for k, v in sorted(stages[w].items())))
