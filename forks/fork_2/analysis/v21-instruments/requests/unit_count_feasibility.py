"""For the fork_3 session's unit_counts request: how many replica goals keep a correct listing within their budget when
the goal asks for 1, 2 or 3 units and the budget applies to the line's total (unit price x count). Read-only.
usage (from private/oro): python3 -I -B forks/fork_2/analysis/v21-instruments/requests/unit_count_feasibility.py"""
import collections
import json
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, 'tests')
import r20_replica_world as RW  # noqa: E402

st = RW.Store.get()
fits, n, other = collections.Counter(), 0, 0
for t, v in st.tasks.items():
    labels = v.get('labels') or {}
    budget = (labels.get('rules') or {}).get('budget')
    correct = [json.loads(k)[0][0] for k, lab in (labels.get('orders') or {}).items() if lab.get('category') == 'correct' and len(json.loads(k)) == 1]
    prices = [((st.catalogue.get(i) or {}).get('row') or st.catalogue.get(i) or {}).get('price') for i in correct]
    prices = [p for p in prices if isinstance(p, (int, float))]
    if not isinstance(budget, (int, float)) or not prices:
        other += 1
        continue
    n += 1
    for k in (1, 2, 3):
        fits[k] += any(p * k <= budget for p in prices)
print(f'replica tasks with a budget and a priced correct listing: {n} (others {other})')
for k in (1, 2, 3):
    print(f'   a correct listing within the budget at {k} unit(s), line total: {fits[k]} of {n}')
