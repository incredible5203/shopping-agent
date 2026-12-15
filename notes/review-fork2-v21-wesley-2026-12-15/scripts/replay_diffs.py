"""The race-replay endings where v21 differs from v20, read from the builder's own replay pickles (read only).

For the v21 review (finding X6). The builder's judge (analysis/v21-build/out/judge_v20_v21.out) counts harms and
rescues, and the counts are equal in races 50-54; equal counts can hide differing endings. For each race and mode
(cart items, task items) at the run's own steps, this lists the differing endings: whether the run passed, both
endings, and for orders whether the lines are all accepted by the race (the replay's `acc`). Where v20 orders two or
more lines and v21 fewer, it also says whether v20's lines share one section (the needs file's `line_sections`, the
shelf each line was seen on).

usage: python3 -I -B replay_diffs.py WORK_ROOT RACE [RACE ...]   (WORK_ROOT holds v21-replay<RACE>/)
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
work_root = sys.argv[1]
for race in [int(r) for r in sys.argv[2:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    needs = pickle.load(open(os.path.join(work, f'needs{race}.pkl'), 'rb'))
    for mode in ('', '_task'):
        a = pickle.load(open(os.path.join(work, f'finish_replay{race}_v20{mode}.pkl'), 'rb'))
        b = pickle.load(open(os.path.join(work, f'finish_replay{race}_v21{mode}.pkl'), 'rb'))
        acc = a.get('acc', {})
        kinds = collections.Counter()
        shown = []
        for run, (passed, term, outs) in a['per_run'].items():
            other = b['per_run'].get(run)
            if not other or other[2][0] == outs[0]:
                continue
            x, y = outs[0], other[2][0]
            lx = list(x[1]) if isinstance(x, tuple) and len(x) > 1 else []
            ly = list(y[1]) if isinstance(y, tuple) and len(y) > 1 else []
            ok = acc.get(run[0], set())
            sections = (needs.get(run[0]) or {}).get('line_sections') or {}
            shelf = ''
            if len(lx) >= 2 and len(ly) < len(lx):
                found = {str(sections.get(i) or '').lower() for i in lx}
                shelf = 'v20 lines on one section' if len(found) == 1 and '' not in found else 'v20 lines on several sections' if '' not in found else 'v20 lines, section unknown'
            key = ('passed' if passed else 'failed', x[0], y[0],
                   'v20 accepted' if lx and set(lx) <= ok else 'v20 not all accepted',
                   'v21 accepted' if ly and set(ly) <= ok else 'v21 not all accepted',
                   f'lines {len(lx)} -> {len(ly)}', shelf)
            kinds[key] += 1
            if len(shown) < 3:
                shown.append((run, x, y))
        total = sum(kinds.values())
        print(f'race {race}, {"task" if mode else "cart"} items: endings that differ {total}')
        for key, n in kinds.most_common():
            print(f'   {n:3d}  ' + '; '.join(k for k in key if k))
        for run, x, y in shown:
            print(f'      e.g. {run}: v20 {x} | v21 {y}')
