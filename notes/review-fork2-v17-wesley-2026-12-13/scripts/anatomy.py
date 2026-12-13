"""Failure anatomy on passable tasks, races 50-52: how far each failed run got with the accepted listings.

A task is passable by ordering when some harvested run passed it with an order. Its accepted carts are the final carts
of those runs. Each failed run of such a task is compared with the closest accepted cart (most shared lines) and put in
the earliest stage at which a missing line was lost:

  never shown        the missing accepted listing appeared in no reply of the run       -> search coverage
  shown, not opened  it appeared in a reply but was never named in a later call         -> triage of result rows
  opened, not carted it was viewed or compared but never put in the cart                -> choice / proof
  carted, dropped    it was in the cart and is not in the final order                   -> cart churn / ending
  cart accepted      the final cart equals an accepted cart, and the run still failed   -> hearing / process

Each stage is split by how the run ended. Counts are per 180 runs (one agent's race). Groups: train, sasu_v8, the
consistent leaders (bodies.LEADERS) and the rest of the harvested field.

usage: python3 -I -B anatomy.py CACHE_DIR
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
ENDS = ['declined', 'process_requirement_missed', 'request_not_met', 'not_the_best_option', 'other']
GROUPS = ['train', 'sasu_v8', 'leaders', 'field']


def ending(r):
    if r['term'] == 'declined':
        return 'declined'
    return r['category'] if r['category'] in ENDS else 'other'


pooled = {g: collections.Counter() for g in GROUPS}
pooled_n = collections.Counter()
by_shape = {g: collections.Counter() for g in GROUPS}
by_world = collections.defaultdict(lambda: collections.Counter())
for race in B.RACES:
    runs = B.load(race, CACHE)
    meta = {(r['agent'], r['task'], r['validator']): r for r in pickle.load(open(f'{CACHE}/runs{race}.pkl', 'rb'))}
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    accepted = {t: collections.Counter(frozenset(r['final']) for r in g if r['passed'] and r['term'] == 'placed_order' and r['final'])
                for t, g in by.items()}
    print(f'\n################ race {race} (per 180 runs)')
    for grp in GROUPS:
        rs = [r for r in runs if B.group_of(r['agent']) == grp]
        if not rs:
            continue
        n_agents = len({r['agent'] for r in rs})
        k = 1 / n_agents
        c = collections.Counter()
        for r in rs:
            m = meta.get((r['agent'], r['task'], r['validator']), {})
            shape = m.get('shape', '?')
            if r['passed']:
                c['passed'] += 1
                key = ('passed', '')
            elif not accepted[r['task']]:
                c['failed: no run passed the task by ordering'] += 1
                key = ('wall', '')
            else:
                acc = accepted[r['task']]
                best = max(acc, key=lambda s: (len(s & set(r['final'])), acc[s]))
                missing = best - set(r['final'])
                if not missing:
                    stage = 4
                else:
                    stage = min(3 if i in r['carted'] else 2 if i in r['opened'] else 1 if i in r['shown'] else 0 for i in missing)
                key = (STAGES[stage], ending(r))
                c[key] += 1
                if stage == 4:
                    held = m.get('held_spread') or set()
                    heard = m.get('heard_spread') or set()
                    c[('cart accepted: a held-back property unheard', '')] += bool(held - heard)
            pooled[grp][key] += k
            by_shape[grp][(shape,) + key] += k
            by_world[(race, r['world'], grp)][key[0]] += k
        pooled_n[grp] += 1
        print(f"\n  {grp} ({n_agents} agent{'s' if n_agents > 1 else ''}): passed {c['passed'] * k:.1f}; failed on tasks nobody passed by ordering {c['failed: no run passed the task by ordering'] * k:.1f}")
        print('     stage                 ' + ''.join(e[:12].rjust(13) for e in ENDS) + '        total')
        for s in STAGES:
            row = [c[(s, e)] * k for e in ENDS]
            print(f'     {s:20s}  ' + ''.join(f'{x:13.1f}' for x in row) + f'   {sum(row):10.1f}')
        print(f"     (of 'cart accepted': a held-back property unheard {c[('cart accepted: a held-back property unheard', '')] * k:.1f})")

print('\n################ pooled over races 50-52: mean per race (per 180 runs)')
for grp in GROUPS:
    n = pooled_n[grp]
    print(f"\n  {grp}: passed {pooled[grp][('passed', '')] / n:.1f}; wall {pooled[grp][('wall', '')] / n:.1f}")
    print('     stage                 ' + ''.join(e[:12].rjust(13) for e in ENDS) + '        total')
    for s in STAGES:
        row = [pooled[grp][(s, e)] / n for e in ENDS]
        print(f'     {s:20s}  ' + ''.join(f'{x:13.1f}' for x in row) + f'   {sum(row):10.1f}')

print('\n################ pooled, stage totals by task shape (mean per race, per 180 runs)')
print('  group     shape      passed   wall   ' + '  '.join(s.rjust(18) for s in STAGES))
for grp in GROUPS:
    n = pooled_n[grp]
    for sh in ('one', 'several'):
        tot = lambda key0: sum(v for k, v in by_shape[grp].items() if k[0] == sh and k[1] == key0) / n
        print(f"  {grp:8s}  {sh:8s}  {tot('passed'):6.1f}  {tot('wall'):5.1f}   " + '  '.join(f'{tot(s):18.1f}' for s in STAGES))

print('\n################ per world: train minus sasu_v8, and sasu_v8 minus leaders (runs per world, of 60)')
print('  race world      who                 passed   wall  ' + '  '.join(s[:16].rjust(16) for s in STAGES))
worlds = sorted({(r, w) for (r, w, g) in by_world})
for race, w in worlds:
    for a, b in (('train', 'sasu_v8'), ('sasu_v8', 'leaders')):
        ca, cb = by_world.get((race, w, a)), by_world.get((race, w, b))
        if not ca or not cb:
            continue
        d = lambda key: ca[key] - cb[key]
        print(f"  {race}   {w[:8]}   {a + ' - ' + b:18s}  {d('passed'):+6.1f} {d('wall'):+6.1f}  " + '  '.join(f'{d(s):+16.1f}' for s in STAGES))
