"""How much the store categories of races 49, 50 and 51 overlap.

The v13 plan's A1 candidate R4 is "a per-category prior of the properties that tend to be held back, built on races 49
and 50 and judged on race 51". A prior learned per category can only be judged, and only act, on categories that
recur. This counts, from the public feedback harvests (outside the repository), the store categories each race's
tasks touched:
- the categories of listings shown to runs, under each world's own field name (`category`, `ShelfLabel`,
  `productAisle`, `item_section`, `productDepartment`, `itemDepartment`) or a text record's "category: …";
- per task, the category most shown, as the task's item category.

Usage: python3 -I category_overlap.py HARVEST_DIR_RACE49 HARVEST_DIR_RACE50 HARVEST_DIR_RACE51
"""
import glob
import gzip
import json
import os
import re
import sys
from collections import Counter, defaultdict


CATEGORY_KEYS = ('category', 'ShelfLabel', 'productAisle', 'aisle', 'aisle_name', 'item_section', 'productDepartment',
                 'itemDepartment', 'department', 'section')
TEXT_CATEGORY = re.compile(r'(?i)\b(?:category|aisle|section|department|shelf label)\s*[:=]\s*([^|;\n]{2,60})')


def walk(x, out):
    if isinstance(x, dict):
        for key in CATEGORY_KEYS:
            c = x.get(key)
            if isinstance(c, str) and c.strip():
                out[c.strip()] += 1
        for v in x.values():
            walk(v, out)
    elif isinstance(x, list):
        for v in x:
            walk(v, out)
    elif isinstance(x, str):
        for m in TEXT_CATEGORY.finditer(x):
            out[m.group(1).strip().rstrip('.,')] += 1


def race(path):
    shown = Counter()
    per_task = defaultdict(Counter)
    for f in glob.glob(os.path.join(path, 'raw', 'feedback', '**', '*.json*'), recursive=True):
        try:
            d = json.load(gzip.open(f) if f.endswith('.gz') else open(f))
        except Exception:
            continue
        body = d.get('body') or {}
        if body.get('phase') not in (None, 'RACE'):
            continue
        c = Counter()
        walk(body.get('interaction'), c)
        shown.update(c)
        if body.get('task_id'):
            per_task[body['task_id']].update(c)
    tasks = {t: {k for k, n in c.items() if n >= max(c.values()) * 0.2} for t, c in per_task.items() if c}
    return set(shown), tasks


names = ['49', '50', '51']
data = {n: race(p) for n, p in zip(names, sys.argv[1:4])}
for n in names:
    cats, tasks = data[n]
    print(f'race {n}: {len(tasks)} of 90 tasks with a category read, {len(cats)} categories shown')
for a, b in (('49', '50'), ('49', '51'), ('50', '51')):
    ca, cb = data[a][0], data[b][0]
    print(f'races {a} and {b}: {len(ca & cb)} shared categories of {len(ca | cb)}')
learned = data['49'][0] | data['50'][0]
tasks51 = data['51'][1]
covered = sum(1 for cats in tasks51.values() if cats & learned)
print(f'race 51 tasks whose main categories include one shown in races 49-50: {covered} of {len(tasks51)}')
