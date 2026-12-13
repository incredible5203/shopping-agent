"""Kept cheaper replacements whose last write is at most 3 steps before the first finishing call (the D1 shape:
swap on the checkout path, then the model's finishing call), with steps left before the swap writes."""
import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/trade-verify/scripts')
import race_carts, race_load, race_swaps
for race in (50, 51, 52):
    limit = collections.defaultdict(int)
    for who, it, b in race_load.bodies(race, names=None):
        limit[b['task_id']] = max(limit[b['task_id']], len(b.get('interaction') or []))
    rows = race_swaps.analyse(race)
    for who in ('train', 'sasu_v8'):
        hits = []
        for r in rows:
            if r['who'] != who or r['ff'] is None: continue
            for (s1, s2, old, new, order, po, pn) in r['reps']:
                if po is None or pn is None or pn >= po: continue
                if not (s2 < r['ff'] and r['ff'] - s2 <= 3): continue
                undone = any(x[2] == new and x[3] == old and x[0] > s2 for x in r['reps'])
                left_before = limit[r['task']] - s1
                hits.append((r['task'], r['val'], order, left_before, undone, r['passed'], r['cat']))
        kept = [h for h in hits if not h[4]]
        dist = collections.Counter('<=6' if h[3] <= 6 else '7-12' if h[3] <= 12 else '13+' for h in kept)
        print(f'race {race} {who}: late cheaper swaps {len(hits)} (undone {sum(h[4] for h in hits)}); kept {len(kept)}, kept+passed {sum(h[5] for h in kept)};'
              f' kept by steps left before the swap {dict(dist)}; kept+passed with >=7 left {sum(h[5] and h[3] >= 7 for h in kept)}, >=13 left {sum(h[5] and h[3] >= 13 for h in kept)}')
        for h in hits: print('    ', h)
