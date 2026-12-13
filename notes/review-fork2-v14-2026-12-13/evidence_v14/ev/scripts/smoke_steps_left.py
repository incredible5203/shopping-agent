"""Steps left at the first checkout attempt in the paid smoke runs (replica): brief step limit minus world calls made
before the first checkout call. Shows whether fork_2 itself reaches checkout with silent_hold's room (>= 14)."""
import json, statistics, sys
EVAL = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
BUY = {'submit_purchase', 'checkout', 'place_order'}
for run in sys.argv[1:]:
    lefts = []
    for l in open(f'{EVAL}/{run}/episodes.jsonl'):
        ep = json.loads(l)
        ev = json.load(open(f"{EVAL}/{run}/events/{ep['episode'].replace(':', '-')}.json"))
        brief = next((e['brief'] for e in ev if e['kind'] == 'brief'), {})
        limit = brief.get('steps')
        calls = ep['world_calls']
        first = next((i for i, c in enumerate(calls) if c in BUY), None)
        if limit and first is not None:
            lefts.append(limit - first)
    print(run, 'episodes with a checkout', len(lefts), 'median left', statistics.median(lefts), '>=14:', sum(x >= 14 for x in lefts), '>=20:', sum(x >= 20 for x in lefts))
