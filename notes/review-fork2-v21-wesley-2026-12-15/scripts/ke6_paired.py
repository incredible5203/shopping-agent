"""v21's six-goal event baskets (KE6) at stage f and at stage G, basket by basket, from the builder's run folders.

For the v21 review (finding X3). The replica draws a basket's checkout ground and wording per basket and shopper seed,
so both stages meet the same grounds. Per basket: the replica's correct parts of the order (its verdict's parts), the
parts judged, how the episode ended, and the grounds v21 recorded (`checkout_refused`). Then the goals met at each
stage, split between the baskets where stage G read a stated limit and the others.

usage: python3 -I -B ke6_paired.py STAGE_F_ROOT STAGE_G_ROOT   (folders KE6-v21-s<seed> under each)
"""
import collections
import glob
import json
import os
import sys

sys.dont_write_bytecode = True


def read(folder):
    out = {}
    for path in sorted(glob.glob(f'{folder}/KE6-v21-s?')):
        seed = path[-1]
        for line in open(path + '/episodes.jsonl'):
            r = json.loads(line)
            v = r.get('verdict') or {}
            parts = [p for d in v.get('details') or [] for p in d.get('parts') or []]
            met = sum(1 for p in parts if p.get('category') == 'correct')
            ev_path = f"{path}/events/{r['slot']}-{r['task']}.json"
            ev = json.load(open(ev_path)) if os.path.exists(ev_path) else []
            grounds = [e.get('ground') for e in ev if isinstance(e, dict) and e.get('kind') == 'checkout_refused']
            end = 'ordered' if r.get('orders') else 'declined' if r.get('declines') else 'none'
            out[(seed, r['task'][:30])] = (met, len(parts), end, grounds)
    return out


f, g = read(sys.argv[1]), read(sys.argv[2])
tot = collections.Counter()
print('KE6, v21 at stage f and at stage G, basket by basket')
print('seed basket                           | stage f: goals met / parts, ending, v21 grounds | stage G: the same')
for key in sorted(set(f) | set(g)):
    a, b = f.get(key), g.get(key)
    print(f'{key[0]} {key[1]:32s} | {a[0] if a else "-"}/{a[1] if a else "-"} {a[2] if a else ""} {a[3] if a else ""} | '
          f'{b[0] if b else "-"}/{b[1] if b else "-"} {b[2] if b else ""} {b[3] if b else ""}')
    group = 'baskets with a limit read at G' if b and 'limit' in b[3] else 'other baskets'
    tot[(group, 'f')] += a[0] if a else 0
    tot[(group, 'G')] += b[0] if b else 0
print({f'{k[0]}, stage {k[1]}': v for k, v in sorted(tot.items())})
