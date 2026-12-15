"""After the race refusals whose messages v21 files under a wrong ground: what the race runs did next, and whether they
passed. Reads the rows refusal_reading.py saved (refusal_reading<RACE>.pkl, outside the repository).

"the same cart": the run's final accepted order holds exactly the cart that was refused; "another cart": it differs.

usage: python3 -I -B misread_outcomes.py PICKLE_DIR
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
folder = sys.argv[1]
KEYS = {'got cheaper': 'gone and got cheaper', 'fuss over sheet type': 'fuss over sheet type', 'fussed over style': 'fussed over style',
        'no more (budget)': 'think 868 cents', 'stop filtering': 'stop filtering', 'drop condition': 'You may drop condition'}
print('After refusals whose messages v21 misreads: what the race runs did next, and whether they passed (all agents).')
print('"the same cart" = the run\'s final accepted order holds exactly the cart refused; "another cart" = it differs.')
for race in (51, 52, 53, 54):
    rows = pickle.load(open(os.path.join(folder, f'refusal_reading{race}.pkl'), 'rb'))
    c = collections.defaultdict(collections.Counter)
    v21 = collections.defaultdict(collections.Counter)
    agents = collections.defaultdict(collections.Counter)
    for r in rows:
        x = r['refusals'][0]
        for name, key in KEYS.items():
            if any(key in t for t in x['texts']):
                kind = ('the same cart' if r['final_cart'] == x['cart'] else 'another cart') if r['end'] == 'ordered' else r['end']
                c[name][(kind, 'passed' if r['passed'] else 'failed')] += 1
                v21[name][x['v21']] += 1
                agents[name][r['agent']] += 1
    for name in c:
        print(f'race {race}, "{name}" (v21 files it as {dict(v21[name])}; train met it {agents[name]["train"]} times): '
              + '; '.join(f'{k} {p} {n}' for (k, p), n in sorted(c[name].items())))
