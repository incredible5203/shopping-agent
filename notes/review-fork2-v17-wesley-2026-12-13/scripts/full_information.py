"""One-item tasks where nothing was hidden from the run: the task has no held-back property, or the run heard every
one. What still fails there, per race (per 180 runs), for sasu_v8, train and the consistent leaders: these failures are
not dialogue failures, so they show the search, choice and ending defects alone.

usage: python3 -I -B full_information.py CACHE_DIR
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bodies as B  # noqa: E402

D = sys.argv[1]
STAGES = ['never shown', 'shown, not opened', 'opened, not carted', 'carted, dropped', 'cart accepted', 'no passing order']
tab = {g: collections.Counter() for g in ('train', 'sasu_v8', 'leaders')}
nag = collections.Counter()
for race in B.RACES:
    reach = {(r['agent'], r['task'], r['validator']): r for r in B.load(race, D)}
    runs = pickle.load(open(f'{D}/runs{race}.pkl', 'rb'))
    by = collections.defaultdict(list)
    for r in reach.values():
        by[r['task']].append(r)
    accepted = {t: collections.Counter(frozenset(r['final']) for r in g if r['passed'] and r['term'] == 'placed_order' and r['final']) for t, g in by.items()}
    seen = collections.defaultdict(set)
    for r in runs:
        g = B.group_of(r['agent'])
        if g not in tab or r['shape'] != 'one':
            continue
        seen[g].add(r['agent'])
        full = (not r['held_spread']) or r['held_spread'] <= r['heard_spread']
        c = tab[g]
        c['one-item runs'] += 1
        if not full:
            c['a held-back property unheard'] += 1
            c['a held-back property unheard: passed'] += r['passed']
            continue
        c['full information'] += 1
        if r['passed']:
            c['full information: passed'] += 1
            continue
        end = 'declined' if r['term'] == 'declined' else (r['category'] or 'other') if r['term'] == 'placed_order' else 'no order'
        c[('end', end)] += 1
        x = reach.get((r['agent'], r['task'], r['validator']))
        acc = accepted.get(r['task'])
        if not x or not acc:
            c[('stage', 'no passing order')] += 1
            continue
        best = max(acc, key=lambda s: (len(s & set(x['final'])), acc[s]))
        missing = best - set(x['final'])
        st = 4 if not missing else min(3 if i in x['carted'] else 2 if i in x['opened'] else 1 if i in x['shown'] else 0 for i in missing)
        c[('stage', STAGES[st])] += 1
        c[('cell', end, STAGES[st])] += 1
    for g in seen:
        nag[g] += len(seen[g])
print('one-item tasks, mean per race per agent (per 180 runs)')
for g, c in tab.items():
    k = 1 / max(nag[g], 1)
    print(f"\n{g}: one-item runs {c['one-item runs'] * k:.1f}; with a held-back property unheard {c['a held-back property unheard'] * k:.1f} (passed {c['a held-back property unheard: passed'] * k:.1f});"
          f" with full information {c['full information'] * k:.1f}, passed {c['full information: passed'] * k:.1f}, failed {(c['full information'] - c['full information: passed']) * k:.1f}")
    ends = sorted(((key[1], v) for key, v in c.items() if isinstance(key, tuple) and key[0] == 'end'), key=lambda kv: -kv[1])
    print('   failed with full information, by ending: ' + ', '.join(f'{e} {v * k:.1f}' for e, v in ends))
    print('   by stage: ' + ', '.join(f"{s} {c[('stage', s)] * k:.1f}" for s in STAGES))
    for e in ('not_the_best_option', 'declined', 'request_not_met', 'process_requirement_missed'):
        print(f'      {e:28s}: ' + ', '.join(f"{s} {c[('cell', e, s)] * k:.1f}" for s in STAGES[:5]))
