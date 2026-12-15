"""Recount the v5 plan's race 50–54 check using the exact six feedback roots.

The filter and positive-evidence rule are from the v4 review's positive_evidence.py.
Only the two local candidates execute. No logged action is sent to any store.
"""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys
from types import SimpleNamespace

fork = Path('forks/fork_3')
folders = [
    (50, 'harvest/race50-2026-12-11/raw'), (51, 'harvest/race51-2026-12-12/raw'),
    (52, 'harvest/race52-2026-12-13/raw'), (52, 'harvest/race52-2026-12-13/raw2'),
    (53, 'local-runs/wesley-2026-12-14/race53/raw'), (54, 'local-runs/wesley-2026-12-15/race54/raw')]
pid = re.compile(r'p-[0-9a-f]{12}')
view = re.compile(r'view|show|look|detail|open|compare|contrast|line_up|weigh|inspect|search|find|locate|hunt|summary|my_items|bag$', re.I)
remove = re.compile(r'remove|release|delete|drop|minus|clear|subtract|decrease|take_out|out$', re.I)


def leaves(node, level=0):
    if isinstance(node, (list, dict)):
        for v in node if isinstance(node, list) else node.values():
            yield from leaves(v, level+1)
    else:
        yield level, node


# Each tuple names the container, identifier and count in the arguments, then the receipt.
shapes = {
    (50, 'set_selection'): ('entries', 'chosen_item', 'item_amount', 'selection', 'id', 'item_count'),
    (50, 'stashToCart'): ('fullRows', 'item', 'lineNumber', 'basket_lines', 'catalog_product_id', 'amount_total'),
    (51, 'setToCart'): ('orderLines', 'itemCode', 'volume', 'basket_lines', 'key', 'qty_total'),
    (51, 'HoldSelection'): ('BasketLinesList', 'ItemNumber', 'NumberNeeded', 'your_bag', 'id', 'number'),
    (53, 'SetToCart'): ('BasketLines', 'ChosenListingId', 'LineNumber', 'selection_items', 'pid', 'count'),
}
exact_counts = {k: Counter() for k in shapes}


def audit(key, stand, args, obs, old, new):
    entries, sku, quantity, receipt, item, count = shapes[key]
    if not isinstance(obs, dict) or not args.get(entries) or receipt not in obs:
        return
    requested = {line[sku]: line[quantity] for line in args[entries]}
    returned = {line[item]: line[count] for line in obs[receipt]}
    if len(requested) != len(args[entries]) or len(returned) != len(obs[receipt]) or requested != returned:
        if not new:
            print('Excluded non-exact response', key, 'request and receipt lengths',
                  len(args[entries]), len(obs[receipt]), 'unique IDs', len(requested), len(returned),
                  'maps equal', requested == returned)
        return
    if not all(pid.fullmatch(i) and type(q) is int and q > 0 for i, q in requested.items()):
        return
    known = requested.keys() <= stand.rows.keys()
    ordered = {**args, entries: sorted(args[entries], key=lambda x: x[quantity])}
    sorted_ok = v5(stand, key[1], ordered, obs)
    mixed = len(set(requested.values())) > 1
    expected_rejection = args[entries][0][quantity] > min(requested.values())
    assert (not new) == expected_rejection, (key, requested)
    exact_counts[key].update(exact=1, mixed=mixed, known=known, v4_rejected=not old,
                             v5_rejected=not new, rejected_known=known and not new,
                             rejected_mixed=mixed and not new, sorted_rejected=not sorted_ok,
                             sorted_recovered=not new and sorted_ok)


def load(version):
    agent = fork / f'agent_v{version}.py'
    assert sha256(agent.read_bytes()).hexdigest() == json.loads(agent.with_suffix('.json').read_text())['artifact']['sha256']
    fixture = fork / 'analysis/v4-build/guard_fixtures_v4.py'
    sys.argv = [str(fixture), str(agent)]
    return runpy.run_path(str(fixture), run_name='fixture')['m'].Cairn.cart_took


v4, v5 = map(load, (4, 5))
all_counts = Counter()
rejected, accepted_unknown = Counter(), Counter()
for race, folder in folders:
    counts = Counter()
    for path in sorted((Path('../..') / folder / 'feedback').glob('*/*.json.gz')):
        with gzip.open(path) as f:
            body = json.load(f).get('body') or {}
        stand = SimpleNamespace(schemas={}, rows={}, roles={})
        for step in body.get('interaction') or []:
            for call in step.get('calls') or []:
                args = call.get('args') if isinstance(call.get('args'), dict) else {}
                obs = call.get('observation')
                name = str(call.get('tool_name') or '')
                text = json.dumps(obs)
                if not view.search(name):
                    ids = set(pid.findall(json.dumps(args)))
                    numbers = [x for _, x in leaves(args) if type(x) is int]
                    words = ' '.join(x for _, x in leaves(args) if isinstance(x, str))
                    if ids and numbers and min(numbers) > 0 and not remove.search(words + ' ' + name):
                        positive = all(i in text for i in ids) or any(
                            depth <= 3 and val is True for depth, val in leaves(obs))
                        old, new = v4(stand, name, args, obs), v5(stand, name, args, obs)
                        if (race, name) in shapes:
                            audit((race, name), stand, args, obs, old, new)
                        counts['total'] += 1
                        counts['positive' if positive else 'unknown'] += 1
                        counts['v4_reject_positive' if positive else 'v4_reject_unknown'] += int(not old)
                        counts['v5_reject_positive' if positive else 'v5_reject_unknown'] += int(not new)
                        if positive and not new:
                            rejected[race, name] += 1
                        if not positive and new:
                            known = sum(x in stand.rows for _, x in leaves(args) if isinstance(x, str))
                            accepted_unknown[race, name, text[:80], 'known ID values', known] += 1
                stand.rows.update(dict.fromkeys(pid.findall(text), True))
    print(folder, dict(sorted(counts.items())), flush=True)
    all_counts.update(counts)
print('All', dict(sorted(all_counts.items())))
print('v5 rejected positive by tool', sorted(rejected.items()))
print('v5 accepted unknown by response', sorted(accepted_unknown.items()))
assert all_counts['total'] == 40814 and all_counts['positive'] == 40805
assert all_counts['v4_reject_positive'] == 0 and all_counts['v4_reject_unknown'] == 5
combined = Counter()
for key, counts in sorted(exact_counts.items()):
    combined.update(counts)
    print('Exact matches', key, dict(counts))
print('Exact matches total', dict(combined))
