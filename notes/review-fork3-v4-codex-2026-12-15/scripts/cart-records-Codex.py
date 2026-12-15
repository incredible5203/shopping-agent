"""Read saved cart receipts only. Run from private/oro.

Pass the directory of Anthony's 2026-12-15 saved runs and the directory
containing a local trusted eps54.pkl from the public harvest.
"""
from collections import Counter
import json
from pathlib import Path
import pickle
import sys

root, replay54 = map(Path, sys.argv[1:])
cells = ('A', 'B', 'C', 'D', 'K2', 'K3', 'K4', 'K5')
totals = Counter()
for cell in cells:
    path = root / 'f3v4' / f'{cell}-f3v4-s0' / 'worlds'
    for world in sorted(path.glob('*.json')):
        totals['episodes'] += 1
        data = json.loads(world.read_text())
        calls, replies = data['canonical_calls'], data['canonical_observations']
        assert len(calls) == len(replies)
        cart = {}
        for call, seen in zip(calls, replies):
            if call['name'] != 'put_quantity':
                continue
            args = call['args']
            i, op, units = args['article'], args['verb_type'], args.get('count_needed', 1)
            assert op in ('plus', 'discard')
            want = max(0, cart.get(i, 0) + (units if op == 'plus' else -units))
            totals[op] += 1
            totals['matching_receipt'] += int(seen == {'id': i, 'qty': want})
            cart[i] = seen['qty']
assert totals['episodes'] == 153
print('Paid v4', dict(totals))

# These tools are specific to the harvested stores. This count establishes
# that the response shapes exist. Other agents' malformed arguments can
# cause rejection and these counts are not failures by the v4 candidate.
checks = {50: ('stashToCart', 'issue_text'), 52: ('stash_to_basket', 'complaint'),
          53: ('set', 'problem_text'), 54: ('HoldToBasket', 'call_issue')}
for race, (tool, key) in checks.items():
    folder = replay54 if race == 54 else root / f'replay{race}'
    with (folder / f'eps{race}.pkl').open('rb') as f:
        episodes = pickle.load(f)
    seen = Counter()
    total = 0
    for e in episodes:
        for step in (e['body'] or {}).get('interaction', []):
            for call in step.get('calls') or []:
                if call.get('tool_name') != tool:
                    continue
                total += 1
                reply = call.get('observation')
                if isinstance(reply, dict) and list(reply) == [key]:
                    seen[str(reply[key])] += 1
    print('Public race', race, tool, 'calls', total, 'receipts with only', key, dict(sorted(seen.items())))
    del episodes
