"""Audit the draft's denominator, request permutations and omitted quantities.

Run from private/oro with the six local feedback roots used for the v5 review.
Only JSON data is read. No agent or historical world is executed.
"""
from collections import Counter
import gzip
import json
from pathlib import Path
import re

roots = [
    (50, 'harvest/race50-2026-12-11/raw'), (51, 'harvest/race51-2026-12-12/raw'),
    (52, 'harvest/race52-2026-12-13/raw'), (52, 'harvest/race52-2026-12-13/raw2'),
    (53, 'local-runs/wesley-2026-12-14/race53/raw'), (54, 'local-runs/wesley-2026-12-15/race54/raw')]
pid = re.compile(r'p-[0-9a-f]{12}')
view = re.compile(r'view|show|look|detail|open|compare|contrast|line_up|weigh|inspect|search|find|locate|hunt|summary|my_items|bag$', re.I)
remove = re.compile(r'remove|release|delete|drop|minus|clear|subtract|decrease|take_out|out$', re.I)
# Restrict the duplicate-ID check to two real tools with explicit line counts.
tools = {
    (50, 'stashToCart'): ('fullRows', 'item', 'lineNumber', 'basket_lines', 'catalog_product_id', 'amount_total'),
    (53, 'SetToCart'): ('BasketLines', 'ChosenListingId', 'LineNumber', 'selection_items', 'pid', 'count'),
}


def leaves(node, depth=0):
    if isinstance(node, (list, dict)):
        for v in node if isinstance(node, list) else node.values():
            yield from leaves(v, depth + 1)
    else:
        yield depth, node


def check_rows(key, args, obs, counts):
    entries, sku, quantity, container, item, count = tools[key]
    rows = [(r[sku], r[quantity]) for r in args[entries]]
    counts['positive'] += 1
    if container not in obs:
        counts['no top-level lines'] += 1
        return
    receipt = {r[item]: r[count] for r in obs[container]}
    target = dict(rows)
    if len(target) == len(rows):
        counts['unique exact'] += int(target == receipt)
        return
    counts['repeated'] += 1
    if not any(target[i] != q for i, q in rows):
        return
    counts['conflicting'] += 1
    counts['matches last'] += int(receipt == target)
    counts['reverse changes target'] += int(dict(reversed(rows)) != target)


def check_set(args, obs, before, counts):
    if not isinstance(obs, dict) or type(obs.get('count')) is not int or args.get('itemIdCode') != obs.get('item_id'):
        return
    sku = obs['item_id']
    action = args['change']
    units = args.get('unitsTotal', 1)
    old = before.get(sku, 0)
    expected = max(0, old - units) if action == 'remove' else old + units
    before[sku] = obs['count']
    assert expected == obs['count']
    if action == 'remove':
        counts['partial' if expected else 'full', 'stated' if 'unitsTotal' in args else 'omitted'] += 1


total, removals = Counter(), Counter()
samples = {key: Counter() for key in tools}
for race, folder in roots:
    seen = Counter()
    for path in sorted((Path('../..') / folder / 'feedback').glob('*/*.json.gz')):
        with gzip.open(path) as stream:
            body = json.load(stream).get('body') or {}
        before = {}
        for step in body.get('interaction') or []:
            for call in step.get('calls') or []:
                name = str(call.get('tool_name') or '')
                args = call.get('args') if isinstance(call.get('args'), dict) else {}
                obs = call.get('observation')
                if race == 53 and name == 'set':
                    check_set(args, obs, before, removals)
                if view.search(name):
                    continue
                ids = set(pid.findall(json.dumps(args)))
                integers = [x for _, x in leaves(args) if type(x) is int]
                if not ids or not integers or min(integers) <= 0:
                    continue
                words = ' '.join(x for _, x in leaves(args) if isinstance(x, str))
                if remove.search(words + ' ' + name):
                    continue
                text = json.dumps(obs)
                positive = all(i in text for i in ids) or any(depth <= 3 and val is True for depth, val in leaves(obs))
                seen['positive' if positive else 'no positive evidence'] += 1
                if positive and (race, name) in tools:
                    check_rows((race, name), args, obs, samples[race, name])
    total.update(seen)
    print(folder, dict(sorted(seen.items())))
print('All explicit positive-quantity writes', sum(total.values()), dict(sorted(total.items())))
for key, counts in samples.items():
    print(*key, dict(sorted(counts.items())))
print('Race 53 set direct removal receipts by quantity argument', dict(sorted(removals.items())))
assert total == {'positive': 40805, 'no positive evidence': 9}
assert sum(c['matches last'] for c in samples.values()) == 1292
assert removals['partial', 'stated'] == 20 and removals['partial', 'omitted'] == 12
