"""Q6's title preference over every recorded replica order, as `d123_replay` does for D1 and D2.

v9 adds `title_conflict` (a listing whose title holds another observed value of a required key than its record
states) and uses it twice:
- **`title_swap`,** at checkout, before `pick_swap`: a carted line with a conflict is swapped for the first proven
  candidate without one;
- **`proven_candidates`,** D2's order: candidates with a conflict sort after all others, before price.

Each recorded single-item episode is rebuilt with `forks/fork_2/checks/d123_replay.py`'s `build`: its reading, the
hidden needs it heard, and every listing it named, fully read. Then:
- an episode that ended in one ordered line gets that line carted, and `title_swap` runs once. Each move is
  labelled with the replica's labels;
- for every episode, the cheapest proven candidate is compared with the first in `proven_candidates`' order. They
  differ only through the title preference.

The output lists each move with the observed value that made the title conflict.

Usage: python3 -I title_swap_replay.py AGENT_PATH
"""
import collections
import json
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
D = runpy.run_path(str(ROOT / 'forks/fork_2/checks/d123_replay.py'), run_name='lib')
RW, LIB = D['RW'], D['LIB']
st = RW.Store.get()
m, client = LIB['load'](sys.argv[1])


def why(ep, ident, number):
    title = m._plain_words(str((ep.full.get(ident) or {}).get('title') or ''))
    for owner, need in ep.needs_now():
        prop, colon, value = need.partition(':')
        want = m._plain_words(m._bare_value(value))
        if owner != number or not colon or not want or want <= title:
            continue
        for j in ep.named_ids(number):
            for k, v in (ep.fact_keys(j).items() if j in ep.full else []):
                o = str(v).strip().lower()
                if m._spelled(k) == m._spelled(prop) and m._plain_words(o) and m._plain_words(o) <= title and not m._plain_words(o) <= want:
                    return f'{need!r}: title holds {o!r}'
    return ''


moves, order = collections.Counter(), collections.Counter()
rows = []
for run, task, events, result in D['episodes']():
    if task not in st.tasks:
        continue
    labelled = {json.loads(k)[0][0]: v.get('category') for k, v in st.tasks[task]['labels']['orders'].items() if len(json.loads(k)) == 1}
    ordered = [l['id'] for o in result.get('orders') or [] for l in o.get('lines') or []]
    ep, store = D['build'](m, client, st, task, events)
    if ep is None:
        continue
    cands = ep.proven_candidates(1, 0.0)
    if cands:
        cheapest = min(cands, key=lambda i: (ep.price_of(i) or 0.0, i))
        if cands[0] != cheapest:
            order[f'D2 order: first is not the cheapest ({labelled.get(cheapest, "unlabelled")} -> {labelled.get(cands[0], "unlabelled")})'] += 1
            rows.append((run, task, 'D2 order', cheapest, cands[0], why(ep, cheapest, 1)))
        else:
            order['D2 order: first is the cheapest'] += 1
    if ordered and len(set(ordered)) == 1 and ordered[0] in ep.full:
        ep.set_cart({ordered[0]: ep.items[0].qty}, 0)
        said = ep.title_swap()
        now = [i for i, q in store.cart.items() if q > 0]
        before = labelled.get(ordered[0], (result.get('verdict') or {}).get('category') or 'unlabelled')
        after = labelled.get(now[0], 'unlabelled') if len(now) == 1 else 'no single line'
        if now != [ordered[0]]:
            moves[f'title_swap moved the line: {before} -> {after}'] += 1
            rows.append((run, task, 'title_swap', ordered[0], now, why(ep, ordered[0], 1)))
        else:
            moves[f'title_swap kept the line ({before})'] += 1
for k, v in sorted(moves.items()) + sorted(order.items()):
    print(f'{v:5}  {k}')
print('\nmoves and reorders:')
for r in rows:
    print('  ', r)
