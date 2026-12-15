"""Trace v4 basket misses and two repeated tasks using saved data only."""
from collections import Counter
import gzip
import json
from pathlib import Path
import runpy
import sys

base = Path(sys.argv[1])
prior = runpy.run_path('notes/fork-diagnostics-2026-12-15/scripts/recount-Codex.py')
baskets = sorted(base.glob('K[2345]-f3v4-s0'))
assert len(baskets) == 4
prior['inspect'](baskets)
table = 't-20fcb00ff0'
glasses = 't-fc0b16b797'
print('Decline label for glasses', prior['TASKS'][glasses]['labels']['decline'])
records = {}
with gzip.open('notes/qualifying-replica/data/catalogue.jsonl.gz', 'rt') as source:
    for line in source:
        detail = json.loads(line).get('detail') or {}
        if detail.get('id'):
            records[detail['id']] = detail.get('facts', {}).get('power_lenses')
misses = Counter()
reveal_counts = Counter()
points = Counter()
for folder, row in prior['records'](sorted(base.glob('*-f3v4-s0'))):
    cell = folder.name.split('-')[0]
    labels = prior['parts'](row)
    world = json.loads((folder / 'worlds' / ('X0-' + row['task'] + '.json')).read_text())
    if table in labels:
        print(cell, table, labels[table], 'table base asked',
              any('table base' in m.lower() for m in world['messages']),
              'trestle heard', any('trestle' in r.lower() for r in world['replies']),
              'questions', world['messages'])
    if glasses in labels:
        sku = row['orders'][-1]['lines'][0]['id']
        print(cell, glasses, labels[glasses], sku, 'catalogue power_lenses', records[sku])
    if len(labels) == 1:
        continue
    for goal, result in labels.items():
        needs = prior['TASKS'][goal]['hidden_needs']
        if needs:
            replies = {reply for reply, dest in zip(world['replies'], world['basket_verdict']['routed'],
                                                   strict=True) if dest == goal}
            hits = sum(bool(replies & ((set(n.get('reveals') or {}) | {n.get('reveal') or ''}) - {''}))
                       for n in needs)
            reveal_counts[result, bool(hits)] += 1
            points.update(available=len(needs), exact_reply=hits)
            if hits:
                print(cell, goal, result, 'exact replies', hits, 'of', len(needs))
        if result != 'needs_not_found':
            continue
        assert needs
        routed = goal in world['basket_verdict']['routed']
        questions = [m for m, dest in zip(world['messages'], world['basket_verdict']['routed'], strict=True)
                     if dest == goal]
        print(cell, goal, 'needed', [x['field'] for x in needs], 'routed questions', questions)
        misses[routed] += 1
print('needs_not_found by message destination', dict(misses))
print('Basket requirements and matching disclosures', dict(points))
print('Flagged goals by verdict and any exact disclosure', dict(sorted(reveal_counts.items())))
