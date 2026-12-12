"""Robustness: (1) never-asked a 'usual' held-back property, regardless of pass/fail, on passable tasks;
(2) all dialogue-stage failures by shape; (3) pooled several-item hearing share over races 50+51."""
import collections, pickle, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-never-asked/work')
import mystats as M
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-never-asked/work'
st = pickle.load(open(f'{W}/stages.pkl', 'rb'))
def mean(x):
    x = list(x); return sum(x) / len(x)
pool_share = collections.defaultdict(list)
pool_tasks = collections.defaultdict(lambda: [0, 0])
for race in (50, 51):
    d = pickle.load(open(f'{W}/r{race}.pkl', 'rb'))
    by_task = collections.defaultdict(list)
    for r in d['runs']:
        by_task[r['task']].append(r)
    for vname, vp in [('all', '')] + ([('Crucible', '5CAQ')] if race == 51 else []):
        print(f'== race {race} [{vname}]')
        # (1) never asked a usual held-back property, any outcome, passable tasks (passers other than the run itself)
        for shp in ('several', 'one', 'any'):
            cnt = {'train': [0, 0], 'sasu_v8': [0, 0]}
            diffs = []
            for t, g in by_task.items():
                if shp != 'any' and d['shape'][t] != shp:
                    continue
                per = {}
                for who in ('train', 'sasu_v8'):
                    vals = []
                    for r in g:
                        if r['agent'] != who or not r['validator'].startswith(vp):
                            continue
                        passers = [x for x in g if x['passed'] and x is not r]
                        if not passers:
                            continue
                        U = {p for p in d['held'][t] if 2 * sum(p in x['heard'] for x in passers) > len(passers)}
                        if not U:
                            continue
                        asked = set().union(*r['asked_forms']) if r['asked_forms'] else set()
                        miss_never = any(p not in r['heard'] and p not in asked for p in U)
                        vals.append(miss_never)
                        cnt[who][0] += miss_never; cnt[who][1] += 1
                    per[who] = vals
                if per.get('train') and per.get('sasu_v8'):
                    diffs.append(mean(per['train']) - mean(per['sasu_v8']))
            pos, neg, sp = M.sign(diffs)
            a, n1 = cnt['train']; b, n2 = cnt['sasu_v8']
            print(f'  (1) {shp:7s} runs never-asked a usual held-back prop (any outcome): train {a}/{n1} sasu {b}/{n2}; Fisher p={M.fisher_2x2(a, n1-a, b, n2-b):.3f};'
                  f' tasks {pos}+/{neg}- sign p={sp:.3f}' + (f'; paired t {M.paired_t(diffs)[0]:+.3f} p={M.paired_t(diffs)[3]:.3f}' if len(diffs) > 2 else ''))
        # (2) all dialogue-stage by shape (first-stage rule)
        rows = st[(race, vname)]
        for shp in ('several', 'one'):
            per_task = collections.defaultdict(lambda: [0, 0])
            for (w, t, v, p), s in rows.items():
                if s and s[0] == 'dialogue' and d['shape'][t] == shp:
                    per_task[t][0 if w == 'train' else 1] += 1
            a = sum(x[0] for x in per_task.values()); b = sum(x[1] for x in per_task.values())
            pos, neg, sp = M.sign([x[0] - x[1] for x in per_task.values()])
            print(f'  (2) {shp:7s} all dialogue-stage: train {a} sasu {b} run p={M.binom_two_sided(a, a+b):.3f}; tasks {pos} vs {neg} p={sp:.3f}')
            if vname == 'all':
                pool_tasks[shp][0] += pos; pool_tasks[shp][1] += neg
        # (3) hearing share several-item, for pooling
        if vname == 'all':
            for t in by_task:
                if d['shape'][t] != 'several' or not d['held'][t]:
                    continue
                H = d['held'][t]
                A = [r for r in by_task[t] if r['agent'] == 'train']; B = [r for r in by_task[t] if r['agent'] == 'sasu_v8']
                pool_share['several'].append(mean(len(r['heard'] & H) / len(H) for r in A) - mean(len(r['heard'] & H) / len(H) for r in B))
print('== pooled 50+51')
m, lo, hi, p = M.paired_t(pool_share['several'])
print(f'  several-item held-back heard share, task-paired: {m:+.3f} [{lo:+.3f},{hi:+.3f}] p={p:.3f} n={len(pool_share["several"])}; sign {M.sign(pool_share["several"])}')
for shp, (a, b) in pool_tasks.items():
    print(f'  all dialogue-stage {shp}: tasks {a} vs {b} p={M.binom_two_sided(a, a+b):.3f}')
