"""Own re-implementation of field_divergence's first-stage rule (docstring definition) for train and sasu_v8 failed runs:
dialogue stage split by never / in a stack / alone; counts per race and Crucible-only; task-level sign tests."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-cost/work')
from common import *

W2 = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-cost'
import pickle
def asked_sets(race):
    # widths only were stored; need the asked property sets per message -> rebuild from pairs via the tool parser
    sys.path.insert(0, W2 + '/m/forks/fork_2/analysis/tools')
    import field_divergence as FD, race_process_probe as P
    raw = {50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw', 51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}[race]
    runs = FD.load(raw)
    return [[P.asked_properties(m) for m, _ in r['pairs']] for r in runs]

for race in (50, 51):
    D = load(race)
    forms_all = asked_sets(race)
    assert len(forms_all) == len(D['runs'])
    for r, f in zip(D['runs'], forms_all):
        r['forms'] = f
    for vf, vname in (('', 'both validators'), ('5CAQ', 'Crucible only')):
        if race == 50 and vf: continue
        cnt = {}; per_task = collections.defaultdict(lambda: collections.Counter())
        for name in ('train', 'sasu_v8'):
            c = collections.Counter()
            for r in D['runs']:
                if r['agent'] != name or not r['val'].startswith(vf) or r['passed']:
                    continue
                passers = [x for x in D['by'][r['task']] if x['passed'] and x is not r]
                if not passers:
                    c['no run passed'] += 1; continue
                H = D['held'][r['task']]
                usual = {p for p in H if sum(p in x['heard'] for x in passers) * 2 > len(passers)}
                lacking = usual - r['heard']
                if lacking:
                    def how(p):
                        if any(f == {p} for f in r['forms']): return 'alone'
                        return 'in a stack' if any(p in f for f in r['forms']) else 'never'
                    worst = sorted({how(p) for p in lacking}, key=['never', 'in a stack', 'alone'].index)[0]
                    c['dialogue'] += 1; c['dialogue/' + worst] += 1
                    per_task[r['task']][(name, 'dialogue')] += 1
                    if worst == 'never': per_task[r['task']][(name, 'never')] += 1
                else:
                    c['later'] += 1
            cnt[name] = c
        t, s = cnt['train'], cnt['sasu_v8']
        def binom2(a, b):
            n = a + b; k = min(a, b)
            return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n) if n else 1.0
        for key in ('never', 'dialogue'):
            a = t['dialogue/never'] if key == 'never' else t['dialogue']
            b = s['dialogue/never'] if key == 'never' else s['dialogue']
            more = sum(1 for tk, cc in per_task.items() if cc[('train', key)] > cc[('sasu_v8', key)])
            less = sum(1 for tk, cc in per_task.items() if cc[('train', key)] < cc[('sasu_v8', key)])
            print(f'race {race} {vname:16s} {key:8s}: train {a}, sasu_v8 {b} (excess {a-b:+d}); run-level exact binomial p={binom2(a,b):.3f}; '
                  f'tasks train>sasu {more}, sasu>train {less}, sign p={binom2(more,less):.3f}')
        print(f'      train stages {dict(t)}\n      sasu  stages {dict(s)}')
