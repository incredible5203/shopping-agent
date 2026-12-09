"""Rebuild the race and qualifying figures used in Kevin's fork-plan review (December 9, 2026).

Inputs are committed data only: notes/qualifying-replica/data/race.json.gz and tasks.json.gz, and
winners/research/consistency-2026-12-09/race48-episodes.json. No network, no model calls.
Run from the repository root: python3 -I notes/review-evidence/kevin-probes/fork-plans-2026-12-09/race_evidence.py
"""
import collections
import gzip
import json
import statistics

RACE = 'notes/qualifying-replica/data/race.json.gz'
TASKS = 'notes/qualifying-replica/data/tasks.json.gz'
R48 = 'winners/research/consistency-2026-12-09/race48-episodes.json'

data = json.load(gzip.open(RACE))
number = {r['race_id']: r.get('race_number') for r in data['races']}
race48 = next(r for r in data['races'] if r.get('race_number') == 48)
names = {a['agent_version_id']: a.get('agent_name') for a in race48['agents']}
episodes = [e for e in data['episodes'] if e['race_id'] == race48['race_id']]


def lines(e):
    try:
        return len(json.loads(e['order_key'])) if e['order_key'] else 0
    except (TypeError, ValueError):
        return 0


# Item count per task: lines of a passed order; else the modal line count of placed orders (approximation).
by_task = collections.defaultdict(list)
for e in episodes:
    by_task[e['task_id']].append(e)
items = {}
for task, es in by_task.items():
    passed = [e for e in es if e['passed']]
    orders = [lines(e) for e in es if e['termination_code'] == 'placed_order']
    items[task] = lines(passed[0]) if passed else (statistics.mode(orders) if orders else 0)


def family(e):
    return 'multi' if items[e['task_id']] > 1 else 'single'


print('== 1. Declines and orders by race (all harvested races)')
outcome = collections.Counter((number[e['race_id']], e['termination_code'], e['passed']) for e in data['episodes'])
for key in sorted(outcome, key=str):
    print(' ', key, outcome[key])

print('\n== 2. Race 48: single-item vs multi-item tasks (22 agents)')
for fam in ('single', 'multi'):
    es = [e for e in episodes if family(e) == fam]
    tasks = {e['task_id'] for e in es}
    with_pass = {e['task_id'] for e in es if e['passed']}
    steps = sorted(e['step_count'] for e in es if e['step_count'] is not None)
    print(f'  {fam}: tasks {len(tasks)}, with a pass {len(with_pass)}, episodes {len(es)}, passed {sum(e["passed"] for e in es)}, '
          f'declined {sum(e["termination_code"] == "declined" for e in es)}, median steps {statistics.median(steps)}, '
          f'p90 {steps[int(0.9 * len(steps))]}, max {steps[-1]}')
    print('    failure categories', collections.Counter(e['failure_category'] for e in es).most_common())
total = collections.Counter(e['failure_category'] for e in episodes)
multi = collections.Counter(e['failure_category'] for e in episodes if family(e) == 'multi')
for cat in ('process_requirement_missed', 'request_not_met', 'did_not_finish'):
    print(f'  share of {cat} in multi-item tasks: {multi[cat]}/{total[cat]}')

print('\n== 3. Race 48 per agent (180 episodes each: 60 single, 120 multi)')
per = collections.defaultdict(collections.Counter)
for e in episodes:
    a = names.get(e['agent_version_id'], e['agent_version_id'][:8])
    per[a][family(e) + '_n'] += 1
    per[a][family(e) + '_p'] += e['passed']
    per[a]['declined'] += e['termination_code'] == 'declined'
for a, c in sorted(per.items(), key=lambda kv: -(kv[1]['single_p'] + kv[1]['multi_p'])):
    print(f'  {a:32s} single {c["single_p"]:2d}/{c["single_n"]}  multi {c["multi_p"]:2d}/{c["multi_n"]}  declined {c["declined"]}')

print('\n== 4. Qualifying task item counts and step limits')
tasks = json.load(gzip.open(TASKS))
count = collections.Counter(max((len(json.loads(k)) for k in v['labels'].get('orders', {})), default=0) for v in tasks.values())
print('  most order lines per task:', dict(count), ' step limits:', dict(collections.Counter(v['step_limit'] for v in tasks.values())))

print('\n== 5. Race 48, four miners: confused replies by first-question width (within each miner)')
miners = json.load(open(R48))
for m, es in miners.items():
    width = collections.defaultdict(lambda: [0, 0])
    for e in es:
        if not e['messages'] or not e['properties_per_message']:
            continue
        w = e['properties_per_message'][0]
        band = '1' if w <= 1 else ('2-3' if w <= 3 else '4+')
        width[band][0] += 1
        width[band][1] += e['confused_replies'] > 0
    conf = [e for e in es if e['confused_replies'] > 0]
    calm = [e for e in es if e['confused_replies'] == 0]
    print(f'  {m}: confused by width', {k: f'{v[1]}/{v[0]}' for k, v in sorted(width.items())},
          f'| passed with confusion {sum(e["passed"] for e in conf)}/{len(conf)}, without {sum(e["passed"] for e in calm)}/{len(calm)}')

print('\n== 6. Race 48, same-task contrast: passed vs process-missed episodes (a lead, not a cause)')
MSG, CART = {'ask_buyer', 'MessageUser'}, {'stash_to_cart', 'SetToCart'}
groups = {'passed': [], 'process_missed': []}
for task, es in by_task.items():
    ps = [e for e in es if e['passed']]
    qs = [e for e in es if e['failure_category'] == 'process_requirement_missed']
    if ps and qs:
        groups['passed'] += ps
        groups['process_missed'] += qs
for g, es in groups.items():
    after = 0
    for e in es:
        t = e['tools']
        first = next((i for i, x in enumerate(t) if x in CART), None)
        after += first is not None and any(x in MSG for x in t[first + 1:])
    print(f'  {g}: episodes {len(es)}, message after the first cart action {after / len(es):.2f}, '
          f'mean messages {sum(sum(x in MSG for x in e["tools"]) for e in es) / len(es):.2f}')
