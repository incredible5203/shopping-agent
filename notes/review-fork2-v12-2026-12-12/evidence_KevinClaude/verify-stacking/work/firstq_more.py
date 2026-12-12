import pickle, collections, statistics, sys
sys.path.insert(0, '.')
from stats import mean, t_ci, boot, mh_rd
from seg import parse
from firstq import compare, show, prep
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/'
for race in (49, 50, 51):
    runs, S, by, reqtask = prep(race)
    theirs = pickle.load(open(f'{W}race{race}.pkl', 'rb'))
    sev = [t for t in by if S[t] > 1]
    held = [t for t in sev if theirs['held'].get(t)]
    nonheld = [t for t in sev if not theirs['held'].get(t)]
    per = collections.defaultdict(list)
    for r in runs:
        msgs = [a for a in (parse(m) for m, rep in r['steps']) if a]
        per[r['task']].append(len({i for a in msgs for i, _ in a}))
    seg_sev = {t for t, v in per.items() if statistics.median(v) >= 2}
    comp = [t for t in sev if t not in seg_sev]
    agents = {r['agent'] for r in runs}; nc = agents - {'cruz'}
    A = lambda r: r['agent'] in nc and r['fw'] >= 2
    B = lambda r: r['agent'] in nc and r['fw'] == 1
    print(f'== race {race}')
    show('several, NOT held (complement of the 35/40/41)', compare(by, nonheld, A, B))
    show('cart-several NOT in Dec 11 several set', compare(by, comp, A, B))
    show('held: first stacked AND paced vs first single', compare(by, held, lambda r: A(r) and r['paced'], B))
    show('held: first stacked, never paced vs first single', compare(by, held, lambda r: A(r) and not r['paced'], B))
    show('all several: first stacked AND paced vs first single', compare(by, sev, lambda r: A(r) and r['paced'], B))
    show('all several: first stacked, never paced vs first single', compare(by, sev, lambda r: A(r) and not r['paced'], B))
    # composition of B in held tasks
    compB = collections.Counter(r['agent'] for t in held for r in by[t] if B(r))
    compA = collections.Counter(r['agent'] for t in held for r in by[t] if A(r))
    print('   B agents (held tasks):', compB.most_common(8))
    print('   A agents (held tasks):', len(compA), compA.most_common(4))
