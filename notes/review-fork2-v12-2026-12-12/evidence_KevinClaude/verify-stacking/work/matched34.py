import pickle, collections, sys
sys.path.insert(0, '.')
from stats import mean, t_ci, boot, mh_rd
from firstq import compare, show, prep
from width import width
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/c1-evidence/work/'
for race in (49, 50, 51):
    runs, S, by, reqtask = prep(race)
    theirs = pickle.load(open(f'{W}race{race}.pkl', 'rb'))
    held = [t for t in by if S[t] > 1 and theirs['held'].get(t)]
    for r in runs:
        ws = [width(m)[0] for m, rep in r['steps']]; ws = [w for w in ws if w]
        r['hist'] = None
        if ws:
            sh = sum(w == 1 for w in ws) / len(ws)
            r['hist'] = 'single' if sh >= 2/3 else 'stacked' if sh <= 1/3 else None
    matched = [t for t in held if {'single', 'stacked'} <= {r['hist'] for r in by[t]}]
    print(f'== race {race}: matched tasks (both history groups) {len(matched)}')
    show('history: single minus stacked (v12 plan table sign)', compare(by, matched, lambda r: r['hist'] == 'single', lambda r: r['hist'] == 'stacked'))
    show('first: stacked minus single (all agents), matched set', compare(by, matched, lambda r: r['fw'] >= 2, lambda r: r['fw'] == 1))
    nc = {r['agent'] for r in runs} - {'cruz'}
    show('first: stacked minus single (no cruz), matched set', compare(by, matched, lambda r: r['agent'] in nc and r['fw'] >= 2, lambda r: r['agent'] in nc and r['fw'] == 1))
