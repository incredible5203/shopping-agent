"""After a refusal whose messages say only that the price changed: what the race runs did next, and whether they passed.

For the review of the v22 plan draft. stock_reread.py finds that the races' "the price changed" wordings ("marked
differently now", "the dollar amount ... seems to have moved", "has been altered", "is not the same as it was") came
with a lower price on a re-read in races 51 and 52, and a higher one in races 53 and 54. This reads, from the rows the
v21 review's refusal_reading.py saved (refusal_reading<RACE>.pkl, outside the repository), the runs whose first
refusal carried R3's "price" ground and no stock ground: whether the final order was the same cart or another one, or
none, and whether the run passed; and how v21 files every refusal of the race, all agents and `train`.

usage: python3 -I -B price_outcomes.py PICKLE_DIR
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
folder = sys.argv[1]
for race in (51, 52, 53, 54):
    rows = pickle.load(open(os.path.join(folder, f'refusal_reading{race}.pkl'), 'rb'))
    c = collections.Counter()
    for r in rows:
        x = r['refusals'][0]
        g = set(x['grounds'])
        if 'price' not in g or 'stock' in g:
            continue
        if r['end'] == 'ordered':
            kind = 'the same cart' if r['final_cart'] == x['cart'] else 'another cart'
        else:
            kind = r['end']
        c[(kind, 'passed' if r['passed'] else 'failed')] += 1
    print(f'race {race}, refusals with a price message and no stock message: ' + '; '.join(f'{k} {p} {n}' for (k, p), n in sorted(c.items())))
    filed = collections.Counter(x['v21'] for r in rows for x in r['refusals'])
    train = collections.Counter(x['v21'] for r in rows if r['agent'] == 'train' for x in r['refusals'])
    print(f'   v21 files these races\' refusals: {dict(filed.most_common())}; train\'s: {dict(train.most_common())}')
