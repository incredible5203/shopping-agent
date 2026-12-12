import sys, pickle, collections, re
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-F1')
import shopper_replies as S
import race_process_probe as P
from pacing_pool import POOL

def shape_of(runs):
    by = collections.defaultdict(list)
    for r in runs: by[r['task']].append(r)
    size = {}
    for t, g in by.items():
        sizes = collections.Counter(len(r['order']) for r in g if r['placed'] and r['order'])
        size[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
    return by, size

for race in ('race49', 'race50', 'race51'):
    runs = pickle.load(open(race + '.pkl', 'rb'))
    pool = set(POOL[race])
    by, size = shape_of(runs)
    spread = S.reply_spread(runs)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True) for t, g in by.items()}
    ntask = collections.Counter(size.values())
    print(f'==== {race}: tasks one {ntask["one"]} several {ntask["several"]}; runs {len(runs)}')
    for who in ('sasu_v8', 'train', 'FIELD'):
        c = collections.Counter()
        firstpos = collections.Counter()
        for r in runs:
            if who != 'FIELD' and r['agent'] != who: continue
            if size[r['task']] != 'several': continue
            c['runs'] += 1
            mine_paced = repo_paced = False
            first = None
            for i, (m, rep) in enumerate(r['pairs']):
                n = len(P.asked_properties(m))
                mine = S.key(rep) in pool
                repo = S.reply_class(rep, spread, vocab[r['task']])[0] == 'pacing'
                c['messages'] += 1
                c['pacing replies (mine)'] += mine
                c['pacing replies (repo)'] += repo
                if n >= 2:
                    c['stacked q'] += 1
                    c['stacked q paced (mine)'] += mine
                    c['stacked q paced (repo)'] += repo
                    if mine and not mine_paced: first = i
                    mine_paced |= mine; repo_paced |= repo
                elif n == 1:
                    c['single q'] += 1
                    c['single q paced (mine)'] += mine
                else:
                    c['other msg'] += 1
                    c['other msg paced (mine)'] += mine
            c['runs paced by stacked (mine)'] += mine_paced
            c['runs paced by stacked (repo)'] += repo_paced
            c['runs any pacing (mine)'] += any(S.key(rep) in pool for _, rep in r['pairs'])
            if first is not None: firstpos[first] += 1
        if not c['runs']: continue
        def f(a, b): return f'{c[a]}/{c[b]} ({c[a]/max(1,c[b]):.0%})'
        print(f'  {who:8s} several-item runs {c["runs"]}: runs paced on a stacked q: mine {f("runs paced by stacked (mine)", "runs")}, repo {f("runs paced by stacked (repo)", "runs")}; any pacing reply (mine) {f("runs any pacing (mine)", "runs")}')
        print(f'           stacked q paced: mine {f("stacked q paced (mine)", "stacked q")}, repo {f("stacked q paced (repo)", "stacked q")}; single q paced {f("single q paced (mine)", "single q")}; other msgs paced {f("other msg paced (mine)", "other msg")}; first paced msg index {dict(sorted(firstpos.items()))}')
