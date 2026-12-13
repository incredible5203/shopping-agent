"""Search volume per world: distinct listings shown and opened per run, steps and finish timing, for train, sasu_v8 and
the consistent leaders (races 50-52). Tests whether a pass deficit in a world goes with less of the store being seen.

usage: python3 -I -B coverage.py CACHE_DIR
"""
import collections
import os
import pickle
import statistics
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bodies as B  # noqa: E402

CACHE = sys.argv[1]
mean = lambda xs: (sum(xs) / len(xs)) if xs else float('nan')
print('race world     shape    | passes(of runs) train/sasu/leaders | distinct listings shown: train sasu leaders | opened: train sasu leaders | steps: train sasu leaders | steps left at first finish (median): train sasu leaders')
tot = collections.defaultdict(list)
for race in B.RACES:
    runs = B.load(race, CACHE)
    meta = {(r['agent'], r['task'], r['validator']): r for r in pickle.load(open(f'{CACHE}/runs{race}.pkl', 'rb'))}
    for r in runs:
        m = meta.get((r['agent'], r['task'], r['validator']), {})
        r['shape'] = m.get('shape', '?')
        r['room'] = (m['limit'] - m['first_end_step']) if m.get('first_end_step') else None
        r['limit'] = m.get('limit')
    for w in sorted({r['world'] for r in runs}):
        for sh in ('one', 'several'):
            cells = {}
            for g in ('train', 'sasu_v8', 'leaders'):
                rs = [r for r in runs if r['world'] == w and r['shape'] == sh and B.group_of(r['agent']) == g]
                if not rs:
                    cells[g] = None
                    continue
                n_agents = len({r['agent'] for r in rs})
                cells[g] = dict(p=sum(r['passed'] for r in rs) / n_agents, n=len(rs) / n_agents, shown=mean([len(r['shown']) for r in rs]),
                                opened=mean([len(r['opened']) for r in rs]), steps=mean([r['steps'] for r in rs]),
                                room=statistics.median([r['room'] for r in rs if r['room'] is not None] or [float('nan')]))
            if not cells['train']:
                continue
            f = lambda k, fmt='{:6.1f}': ' '.join(fmt.format(cells[g][k]) for g in ('train', 'sasu_v8', 'leaders'))
            print(f"{race}   {w[:8]}  {sh:8s} | {cells['train']['p']:4.0f}/{cells['sasu_v8']['p']:.0f}/{cells['leaders']['p']:.1f} of {cells['train']['n']:.0f}"
                  f"   | {f('shown')} | {f('opened')} | {f('steps')} | {f('room', '{:5.0f}')}")
            for g in cells:
                tot[(sh, g)].append(cells[g])
print()
for sh in ('one', 'several'):
    print(f'pooled {sh}: ' + '; '.join(f"{g}: shown {mean([c['shown'] for c in tot[(sh, g)]]):.1f}, opened {mean([c['opened'] for c in tot[(sh, g)]]):.1f}, steps {mean([c['steps'] for c in tot[(sh, g)]]):.1f}" for g in ('train', 'sasu_v8', 'leaders')))
