import pickle, collections, statistics, sys
sys.path.insert(0, '.')
from seg import parse
from pace import key
from pacelabels import pacing_set
from width import width
for race in (49, 50):
    runs = pickle.load(open(f'mine{race}.pkl', 'rb'))
    P = pacing_set(race, runs)
    per = collections.defaultdict(list); rows = []
    for r in runs:
        msgs = [(parse(m), rep) for m, rep in r['steps']]
        msgs = [(a, rep) for a, rep in msgs if a]
        its = {i for a, _ in msgs for i, _ in a}
        per[r['task']].append(len(its)); rows.append((r, msgs, its))
    several = {t for t, v in per.items() if statistics.median(v) >= 2}
    ntask = {t: max(1, sorted(per[t])[int(len(per[t]) * 0.9) - 1]) for t in per}
    comp = collections.defaultdict(collections.Counter); paced = collections.Counter(); n = collections.Counter()
    firstw = collections.defaultdict(collections.Counter)
    for r, msgs, its in rows:
        t = r['task']
        if t not in several or not msgs: continue
        cover = 'all' if len(its) >= ntask[t] else 'some'
        depth = 'stacked' if sum(len(p) for a, _ in msgs for _, p in a) > len(msgs) else 'single'
        c = (cover, depth)
        comp[c][r['agent']] += 1; n[c] += 1
        paced[c] += any(key(rep) in P for m, rep in r['steps'])
        fw = next((width(m)[0] for m, rep in r['steps'] if width(m)[0]), 0)
        firstw[c]['first stacked' if fw >= 2 else 'first single' if fw == 1 else 'none'] += 1
    print(f'== race {race}')
    for c in sorted(comp):
        print(f'   {c}: n={n[c]} paced={paced[c]} ({paced[c]/n[c]:.0%}) firstq(my parser)={dict(firstw[c])}')
        print('       agents:', comp[c].most_common(14))
