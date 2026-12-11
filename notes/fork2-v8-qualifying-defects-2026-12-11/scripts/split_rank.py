"""Where a task's held-back property ranks among the shelf's attribute keys, by two orderings.

For each of the seven qualifying tasks with held-back properties:
- **The candidates** are the task's aisle listings that are in stock, within the stated budget and state the stated
  requirement's value word. This is what an agent that read the whole aisle would hold before asking.
  - The aisle is taken from the task's labelled orders.
  - The value word is written below from the request's own requirement.
- **The default pick** is the cheapest candidate, the pick an agent makes when nothing else is known.

The two orderings of the attribute keys carried by at least a quarter of the candidates:
- **coverage:** most carried first, then fewer distinct values. This is close to the planner's listed-key rule:
  "favour keys carried by most of the item's read listings whose values repeat in a handful of different values".
- **split:** the share of candidates whose value differs from the default pick's value comes first, then coverage. A
  key on which every candidate agrees with the default pick cannot change the pick, whatever the shopper says.

Keys spelled twice ("table base", "table_base") are merged. Each line prints the held-back key's rank under each
ordering, then the top five keys of each.

Usage: python3 -I split_rank.py TASKS_JSON_GZ CATALOGUE_JSONL_GZ
"""
import gzip
import json
import re
import sys

STATED = {'t-20fcb00ff0': 'bench seating', 't-0040fbe66b': '5v', 't-6fd2a792df': 'sugar free', 't-108fbf1075': 'halal',
          't-3254025544': 'single', 't-4c419a2ae3': 'square', 't-e622afe641': 'polyester'}
SKIP = {'model', 'options', 'name', 'brand', 'condition', 'id'}
tasks = json.load(gzip.open(sys.argv[1]))
cat = {}
for line in gzip.open(sys.argv[2], 'rt'):
    d = (json.loads(line).get('detail') or {})
    if d.get('id'):
        cat[d['id']] = d


def facts(d):
    out = {}
    for k, v in (d.get('facts') or {}).items():
        key = re.sub(r'[_\s]+', ' ', k.lower()).strip()
        if key in SKIP or key.endswith(' gr'):
            continue
        out.setdefault(key, str(v).strip().lower())
    return out


for tid, word in STATED.items():
    t = tasks[tid]
    hidden = [h['field'] for h in t['hidden_needs']]
    ids = [json.loads(k)[0][0] for k in t['labels']['orders']]
    aisle = next(cat[i]['aisle_name'] for i in ids if i in cat)
    budget = int(re.search(r'(\d+) US cents', t['goal_text']).group(1))
    cands = [d for d in cat.values() if d.get('aisle_name') == aisle and d.get('stock_ok') is not False
             and (d.get('price') or 10 ** 9) <= budget and any(word in v for v in facts(d).values())]
    if not cands:
        print(tid, 'no candidates'); continue
    default = min(cands, key=lambda d: d['price'])
    dv = facts(default)
    keys = {}
    for d in cands:
        for k in facts(d):
            keys[k] = keys.get(k, 0) + 1
    rows = []
    for k, carried in keys.items():
        if carried < len(cands) / 4:
            continue
        vals = [facts(d).get(k) for d in cands]
        distinct = len({v for v in vals if v})
        split = sum(1 for v in vals if v != dv.get(k)) / len(cands)
        rows.append((k, carried, distinct, split))
    by_cov = sorted(rows, key=lambda r: (-r[1], r[2]))
    by_split = sorted(rows, key=lambda r: (-r[3], -r[1]))

    def rank(order, field):
        names = [r[0] for r in order]
        return names.index(field) + 1 if field in names else None
    print(f'{tid} {aisle!r}: {len(cands)} candidates, default {default["id"]} at {default["price"]}, {len(rows)} keys')
    for f in hidden:
        print(f'   held back {f!r}: coverage rank {rank(by_cov, f)}, split rank {rank(by_split, f)}; the default states {dv.get(f)!r}')
    print('   coverage top 5:', [r[0] for r in by_cov[:5]])
    print('   split top 5:   ', [f'{r[0]} {r[3]:.2f}' for r in by_split[:5]])
