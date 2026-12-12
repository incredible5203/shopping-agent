"""Failures after hearing every known property (several-item tasks with a known property): share of all failures,
outcome split, and whether the task had any passing run (process misses in no-pass tasks fit an unknown point)."""
import pickle, collections
C = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-M1-5/cache'
def shape_of(g):
    c = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
    return c.most_common(1)[0][0] if c else 0
for race in (49, 50, 51):
    runs = pickle.load(open(f'{C}/cls{race}_s5.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    for r in runs: r['heard'] = {p for p, c in r['req']}
    held = {t: {p for p, n in collections.Counter(p for r in g for p in r['heard']).items() if n >= 2} for t, g in by.items()}
    fa = collections.Counter(); fm = 0; nall = 0; pall = 0
    for t, g in by.items():
        H = held[t]
        if shape_of(g) <= 1 or not H: continue
        anypass = any(r['passed'] for r in g)
        for r in g:
            if H <= r['heard']:
                nall += 1; pall += r['passed']
                if not r['passed']:
                    fa[(r['category'], 'task has a pass' if anypass else 'no run passed the task')] += 1
            elif not r['passed']:
                fm += 1
    nfa = sum(fa.values())
    proc = sum(v for k, v in fa.items() if k[0] == 'process_requirement_missed')
    print(f'race {race}: heard-all runs {nall}, passed {pall} ({pall / nall:.1%}), failed {nfa} ({nfa / nall:.1%}); '
          f'failures missing a known property {fm}; failures after hearing all = {nfa / (nfa + fm):.1%} of failures')
    print(f'    process misses among heard-all failures {proc} ({proc / nfa:.0%}); pass rate if those were excluded {pall / (nall - proc):.0%}')
    for k, v in sorted(fa.items(), key=lambda kv: -kv[1]):
        print(f'      {k}: {v}')
