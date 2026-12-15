"""The race refusals that carry a budget figure, against the cart then held, and how v21 files them; and how often
`train` met a refusal v21 misfiles.

For the v21 review (findings X1 and X2). Reads the rows refusal_reading.py saved (refusal_reading<RACE>.pkl, outside
the repository). A refusal counts here when one of its messages is "budget down" by R3's reading (a figure with no word
of a raise) and states a figure; the figure is compared with the cart's total as v21 read it at the refusal.

Printed per race and in total:
  - such refusals by the figure against the cart (at or above, below, total unknown), with the messages that came
    together (R3's grounds) and the ground v21 files;
  - the refusals v21 misfiles outright: a refusal whose messages are all "drop" filed otherwise, and race 53's
    "... gone and got cheaper ..." (a price fall that R3 also files as stock);
  - `train`'s exposure: its misfiled refusals and the refusals whose figure was below the cart and that v21 did not
    read as a limit, each listed.

usage: python3 -I -B budget_figures.py PICKLE_DIR
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
folder = sys.argv[1]
grand = collections.Counter()
for race in (51, 52, 53, 54):
    rows = pickle.load(open(os.path.join(folder, f'refusal_reading{race}.pkl'), 'rb'))
    c = collections.Counter()
    for r in rows:
        for x in r['refusals']:
            grounds = set(x['grounds'])
            cheaper = any('got cheaper' in t for t in x['texts'])
            misfiled = (grounds == {'drop'} and x['v21'] != 'drop') or cheaper
            grand['refusals'] += 1
            grand['misfiled outright'] += misfiled
            if 'budget down' in grounds and x['figure'] is not None:
                if x['total'] is None:
                    rel = 'total unknown'
                elif x['figure'] < x['total'] - 1e-6:
                    rel = 'figure below the cart'
                else:
                    rel = 'figure at or above the cart'
                c[(rel, '+'.join(sorted(grounds)), x['v21'])] += 1
                grand[(rel, x['v21'])] += 1
                grand[rel] += 1
                missed = rel == 'figure below the cart' and x['v21'] != 'limit'
            else:
                missed = False
            if r['agent'] == 'train' and (misfiled or missed):
                kind = 'misfiled' if misfiled else 'limit not read'
                grand[('train', kind)] += 1
                print(f'   train, race {race}, {r["task"]} run {r["run"]}: {kind}; filed {x["v21"]}; R3 {"+".join(sorted(grounds))}; '
                      f'figure {x["figure"]} cart {x["total"]}; {" || ".join(t[:80] for t in x["texts"])}')
    print(f'race {race}: refusals with a "budget down" message stating a figure, by the figure against the cart, the messages, and v21\'s ground')
    for (rel, combo, v21), n in sorted(c.items()):
        print(f'   {n:4d}  {rel:28s} {combo:28s} filed {v21}')
print('\nraces 51-54 together:')
print(f'   refusals {grand["refusals"]}; misfiled outright {grand["misfiled outright"]}')
for rel in ('figure at or above the cart', 'figure below the cart', 'total unknown'):
    if grand[rel]:
        print(f'   {rel}: {grand[rel]}; filed ' + ', '.join(f'{k[1]} {v}' for k, v in sorted((k, v) for k, v in grand.items() if isinstance(k, tuple) and k[0] == rel)))
print(f'   train: misfiled {grand[("train", "misfiled")]}, a figure below the cart not read as a limit {grand[("train", "limit not read")]}')
