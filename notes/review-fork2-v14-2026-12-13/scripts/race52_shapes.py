"""Race-52 passes of train, sasu_v8 and Curlew2 by task shape (one item or several) and world.

A task's shape is the most common number of lines in the field's passing placed orders. Tasks nobody passed take the
most common line count of all placed orders, and are marked "(from all orders)". Cart contents are read from the
cart tools' replies (contents_lines, selection) or from a whole-cart call that the world accepted.

usage: python3 -I race52_shapes.py <harvest raw2 dir>
"""
import collections
import glob
import gzip
import json
import os
import sys

ROOT = sys.argv[1]
NAMES = ['train', 'sasu_v8', 'Curlew2']
sel = json.load(open(os.path.join(ROOT, 'race-selection.json')))['agents']
ids = {a['agent_name']: a['agent_version_id'] for a in sel}


def final_cart(body):
    cur = None
    for st in body.get('interaction') or []:
        for c in st.get('calls') or []:
            o, a = c.get('observation'), c.get('args') or {}
            if not isinstance(o, dict):
                continue
            for k in ('contents_lines', 'selection'):
                if isinstance(o.get(k), list):
                    cur = [x for x in o[k] if (x.get('line_count') or x.get('item_pieces') or 1)]
            if o.get('was_fine') and isinstance(a.get('FullPicks'), list):
                cur = [x for x in a['FullPicks'] if (x.get('QtyWanted') or 0) > 0]
    return cur or []


pass_sizes = collections.defaultdict(collections.Counter)
all_sizes = collections.defaultdict(collections.Counter)
family = {}
for f in glob.glob(os.path.join(ROOT, 'feedback', '*', '*.json.gz')):
    b = json.load(gzip.open(f))['body']
    family[b['task_id']] = b.get('family')
    if b.get('termination_code') == 'placed_order':
        n = len(final_cart(b))
        all_sizes[b['task_id']][n] += 1
        if b.get('passed'):
            pass_sizes[b['task_id']][n] += 1


def shape(t):
    c = pass_sizes.get(t)
    if c:
        return 'one' if c.most_common(1)[0][0] <= 1 else 'several'
    c = all_sizes.get(t)
    if c:
        return ('one' if c.most_common(1)[0][0] <= 1 else 'several') + ' (from all orders)'
    return 'unknown'


def verdicts(aid):
    p = glob.glob(os.path.join(ROOT, 'race', '*', aid, 'problems.json.gz'))[0]
    out = collections.Counter()
    runs = collections.Counter()
    for g in json.load(gzip.open(p))['body']['generated_results']:
        for it in g['items']['items']:
            out[it['item_id']] += it['verdict_status'] == 'passed'
            runs[it['item_id']] += 1
            family.setdefault(it['item_id'], it['family'])
    return out, runs


V = {n: verdicts(ids[n]) for n in NAMES}
tasks = sorted(V['train'][1])
print('tasks', len(tasks), '| shape counts', dict(collections.Counter(shape(t) for t in tasks)))
rows = collections.defaultdict(lambda: collections.Counter())
for t in tasks:
    for key in ((family[t], shape(t)), ('ALL', shape(t)), ('ALL', 'ALL')):
        rows[key]['tasks'] += 1
        for n in NAMES:
            rows[key][n] += V[n][0][t]
print(f"{'world':16s} {'shape':26s} tasks " + ' '.join(f'{n:>8s}' for n in NAMES))
for (w, s), c in sorted(rows.items()):
    print(f"{w:16s} {s:26s} {c['tasks']:5d} " + ' '.join(f'{c[n]:8d}' for n in NAMES))
