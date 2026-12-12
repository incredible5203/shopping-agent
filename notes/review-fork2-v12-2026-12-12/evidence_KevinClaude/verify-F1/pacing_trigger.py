import sys, pickle, collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F1')
import shopper_replies as S
import race_process_probe as P
from pacing_pool import POOL
for race in ('race49', 'race50', 'race51'):
    runs = pickle.load(open(race + '.pkl', 'rb'))
    pool = set(POOL[race])
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    spread = S.reply_spread(runs)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True) for t, g in by.items()}
    size = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        size[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
    heard = {}
    for r in runs:
        h = set()
        for _, rep in r['pairs']:
            k, props = S.reply_class(rep, spread, vocab[r['task']])
            if k == 'requirement': h |= props
        heard[id(r)] = h
    held = {t: {p for p, n in collections.Counter(p for r in g for p in heard[id(r)]).items() if n >= 2} for t, g in by.items()}
    for shape in ('several', 'one'):
        c = collections.Counter(); p = collections.Counter(); first = collections.Counter(); firstp = collections.Counter()
        for r in runs:
            if size[r['task']] != shape: continue
            for i, (m, rep) in enumerate(r['pairs']):
                props = P.asked_properties(m)
                if len(props) < 2: continue
                k = min(2, len(props & held[r['task']]))
                w = min(4, len(props))
                c[(k,)] += 1; p[(k,)] += S.key(rep) in pool
                c[('w', w)] += 1; p[('w', w)] += S.key(rep) in pool
                c[('pos', min(i, 3))] += 1; p[('pos', min(i, 3))] += S.key(rep) in pool
        print(f'{race} {shape}-item stacked questions, pacing share by held-back properties named:',
              ', '.join(f'{k[0]}: {p[k]}/{c[k]} ({p[k]/max(1,c[k]):.0%})' for k in sorted(x for x in c if len(x) == 1)),
              '| by width:', ', '.join(f'{k[1]}: {p[k]/max(1,c[k]):.0%} of {c[k]}' for k in sorted(x for x in c if x[0] == 'w')),
              '| by message index:', ', '.join(f'{k[1]}: {p[k]/max(1,c[k]):.0%} of {c[k]}' for k in sorted(x for x in c if x[0] == 'pos')))
