"""Failure anatomy per named agent against sasu_v8, on the races both ran (50-52), split by task shape.

Same stages as anatomy.py. Values are the agent's runs per race minus sasu_v8's (per 180 runs), so a negative number in
a failure stage is a gain over the source. The last block lists sasu_v8's own absolute numbers.

usage: python3 -I -B anatomy_agents.py CACHE_DIR
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bodies as B  # noqa: E402

CACHE = sys.argv[1]
STAGES = ['never shown', 'shown, not opened', 'opened, not carted', 'carted, dropped', 'cart accepted']
NAMED = ['train', 'emerald', 'Pinnacle', 'XING', 'MINATO', 'Star', 'Cooooool', 'sk8', 'Curlew2', 'kittiwake2', 'youth', 'child', 'ghost-v2', 'sword', 'ORO4', 'engineer', 'Knight']

rows = {}
for race in B.RACES:
    runs = B.load(race, CACHE)
    meta = {(r['agent'], r['task'], r['validator']): r for r in pickle.load(open(f'{CACHE}/runs{race}.pkl', 'rb'))}
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    accepted = {t: collections.Counter(frozenset(r['final']) for r in g if r['passed'] and r['term'] == 'placed_order' and r['final'])
                for t, g in by.items()}
    for r in runs:
        m = meta.get((r['agent'], r['task'], r['validator']), {})
        shape = m.get('shape', '?')
        if r['passed']:
            key = 'passed'
        elif not accepted[r['task']]:
            key = 'wall'
        else:
            acc = accepted[r['task']]
            best = max(acc, key=lambda s: (len(s & set(r['final'])), acc[s]))
            missing = best - set(r['final'])
            key = STAGES[4] if not missing else STAGES[min(3 if i in r['carted'] else 2 if i in r['opened'] else 1 if i in r['shown'] else 0 for i in missing)]
        end = 'declined' if r['term'] == 'declined' else (r['category'] or 'other')
        rows.setdefault((race, r['agent']), collections.Counter())[(shape, key)] += 1
        rows[(race, r['agent'])][(shape, key, end)] += 1

KEYS = ['passed'] + STAGES
print('agent minus sasu_v8, mean per shared race (per 180 runs); races = last digits of the shared races')
for sh in ('one', 'several'):
    print(f'\n== {sh}-item tasks ==')
    print('   agent        races  ' + '  '.join(k[:18].rjust(18) for k in KEYS) + '    | not-best at shown,not-opened   declined at shown,not-opened   proc-miss with cart accepted')
    for a in NAMED:
        races = [n for n in B.RACES if (n, a) in rows and (n, 'sasu_v8') in rows]
        if not races:
            continue
        d = lambda key: sum(rows[(n, a)][key] - rows[(n, 'sasu_v8')][key] for n in races) / len(races)
        print(f"   {a:11s}  {''.join(str(n)[-1] for n in races):5s}  " + '  '.join(f'{d((sh, k)):+18.1f}' for k in KEYS)
              + f"    | {d((sh, 'shown, not opened', 'not_the_best_option')):+10.1f}                    {d((sh, 'shown, not opened', 'declined')):+10.1f}                    {d((sh, 'cart accepted', 'process_requirement_missed')):+10.1f}")
    s = lambda key: sum(rows[(n, 'sasu_v8')][key] for n in B.RACES) / len(B.RACES)
    print(f"   sasu_v8 abs  012    " + '  '.join(f'{s((sh, k)):18.1f}' for k in KEYS)
          + f"    | {s((sh, 'shown, not opened', 'not_the_best_option')):10.1f}                    {s((sh, 'shown, not opened', 'declined')):10.1f}                    {s((sh, 'cart accepted', 'process_requirement_missed')):10.1f}")
