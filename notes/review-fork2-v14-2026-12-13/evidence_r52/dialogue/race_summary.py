"""Cross-race summary, train vs sasu_v8 (refined classes): first-property known share, heard, never asked, property
questions, lost slots, one-property share in several-item tasks, refined first stage. Task-paired on both
validators (and on shared validators when any). Usage: python3 -I -B race_summary.py PKL"""
import sys, collections, pickle, math
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/r52wf/dialogue')
import core
runs = pickle.load(open(sys.argv[1], 'rb'))
ctx = core.annotate(runs)
core.annotate_refined(runs, ctx)
AG = ('train', 'sasu_v8')
budget = {w: collections.Counter(len(r['msgs']) for r in runs if r['world'] == w).most_common(1)[0][0] for w in {r['world'] for r in runs}}
by = collections.defaultdict(list)
for r in runs:
    by[r['task']].append(r)

def sign_p(a, b):
    n = a + b; k = min(a, b)
    return 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)

nq = lambda r: sum(1 for m in r['msgs'] if m['props'])
def st(r):
    qs = [m for m in r['msgs'] if m['props']]
    m1 = qs[0] if qs else None
    return {'m1_known_first': int(bool(m1) and m1['props'][0] in r['known2']),
            'm1_known_listed': int(bool(m1) and bool(set(m1['props']) & r['known2'])),
            'known_first_q': sum(1 for m in qs if m['props'][0] in r['known2']),
            'heard': len(r['heard2'] & r['held2']), 'never': len(r['held2'] - r['asked']),
            'nq': nq(r), 'width1': sum(1 for m in qs if len(m['props']) == 1), 'nqs': len(qs),
            'lost': int(nq(r) < budget[r['world']])}
for r in runs:
    r['st3'] = st(r)
shared = {v for v in {r['validator'] for r in runs if r['agent'] == 'train'} & {r['validator'] for r in runs if r['agent'] == 'sasu_v8'}}
print('budget', {w[:6]: b for w, b in budget.items()}, 'shared validators', [v[:6] for v in shared])
for w in sorted(budget) + ['ALL']:
    for sh in ('one', 'several', 'all'):
        line = []
        for a in AG:
            g = [r for r in runs if r['agent'] == a and (w == 'ALL' or r['world'] == w) and (sh == 'all' or r['shape'] == sh)]
            if not g:
                continue
            S = lambda k: sum(r['st3'][k] for r in g)
            line.append(f"{a}: runs {len(g)} pass {sum(r['passed'] for r in g)} m1 known-first {S('m1_known_first') / len(g):.0%} "
                        f"(listed {S('m1_known_listed') / len(g):.0%}) heard {S('heard') / len(g):.2f} never {S('never') / len(g):.2f} "
                        f"nq {S('nq') / len(g):.2f} width-1 {S('width1') / max(S('nqs'), 1):.0%} lost-slot runs {S('lost')}")
        print(f'  {w[:6]:6s} {sh:7s} ' + ' || '.join(line))
print('task-paired train - sasu_v8 (per-task mean over runs; both validators, then shared)')
for vm in ('both', 'shared'):
    if vm == 'shared' and not shared:
        continue
    for w in sorted(budget) + ['ALL']:
        out = []
        for k in ('m1_known_first', 'known_first_q', 'heard', 'never', 'nq', 'lost'):
            diffs = []
            for t, g in by.items():
                if w != 'ALL' and g[0]['world'] != w:
                    continue
                A = [r for r in g if r['agent'] == 'train' and (vm == 'both' or r['validator'] in shared)]
                B = [r for r in g if r['agent'] == 'sasu_v8' and (vm == 'both' or r['validator'] in shared)]
                if A and B:
                    diffs.append(sum(r['st3'][k] for r in A) / len(A) - sum(r['st3'][k] for r in B) / len(B))
            pos = sum(d > 0 for d in diffs); neg = sum(d < 0 for d in diffs)
            out.append(f'{k} {sum(diffs):+.1f} ({pos}/{neg} p={sign_p(pos, neg):.2f})')
        print(f'  {vm:6s} {w[:6]:6s} ' + '  '.join(out))
# refined first stage: dialogue failures
for a in AG:
    stages = collections.Counter()
    for r in runs:
        if r['agent'] != a or r['passed']:
            continue
        passers = [x for x in by[r['task']] if x['passed'] and x is not r]
        if not passers:
            continue
        usual = {p for p in r['held2'] if sum(p in x['heard2'] for x in passers) * 2 > len(passers)}
        lacking = usual - r['heard2']
        if lacking:
            never = any(p not in r['asked'] for p in lacking)
            stages[('dialogue', 'never asked' if never else 'asked', 'slot lost' if r['st3']['lost'] else 'full budget', r['world'][:6])] += 1
    tot = collections.Counter()
    for k, v in stages.items():
        tot[k[:3]] += v
    print(f'  {a} dialogue-stage failures: {sum(stages.values())}  ' + '; '.join(f'{"/".join(k[1:])} {v}' for k, v in sorted(tot.items())))
    print('      by world: ' + str(dict(collections.Counter({w: sum(v for k, v in stages.items() if k[3] == w) for w in {k[3] for k in stages}}))))
