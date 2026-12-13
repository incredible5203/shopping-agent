# Per-task / per-goal outcome table from eval/run*/episodes.jsonl, capped episodes excluded (a capped episode is one
# with a call recorded as 'capped' in calls.jsonl). Reruns override. Writes out/outcomes.json.
import json, os, sys, collections
EV = '/work/_tensor/oro/private/oro/forks/fork_2/eval/'
OUT = '/tmp/claude-1001/s/316611170844/scratchpad/v15wf/smoke/out/'
REPLICA = {  # version label -> list of runs (later runs override earlier for the same task)
    'v0': ['run53-f2v0-subject-replica'], 'v6': ['run53-f2v6-subject-replica'], 'v8': ['run53-f2v8-subject-replica'],
    'v9': ['run54-f2v9-subject-replica'],
    'v10a': ['run57-f2v10-subject-replica'], 'v10b': ['run59-f2v10-subject-replica'], 'v10c': ['run61-f2v10-subject-replica'],
    'v11': ['run62-f2v11-subject-replica'], 'v12': ['run64-f2v12-subject-replica'], 'v13': ['run66-f2v13-subject-replica'],
    'v14': ['run68-f2v14-subject-replica', 'run70-f2v14-subject-replica-rerun'], 'v15': ['run72-f2v15-subject-replica'],
}
BASKET = {
    'v8': ['run56-f2v8-basket4-subject'], 'v9': ['run55-f2v9-basket4-subject'],
    'v10a': ['run58-f2v10-basket4-subject'], 'v10b': ['run60-f2v10-basket4-subject'], 'v11': ['run63-f2v11-basket4-subject'],
    'v12': ['run65-f2v12-basket4-subject'], 'v13': ['run67-f2v13-basket4-subject'],
    'v14': ['run69-f2v14-basket4-subject', 'run71-f2v14-basket4-rerun'], 'v15': ['run73-f2v15-basket4-subject'],
}
def capped(run):
    s = set()
    for l in open(EV + run + '/calls.jsonl'):
        r = json.loads(l)
        if 'capped' in r:
            s.add(r['episode'])
    return s
def episodes(run):
    return [json.loads(l) for l in open(EV + run + '/episodes.jsonl')]
def ordered_ids(ep):
    return [ln['id'] for o in ep.get('orders', []) for ln in o['lines']]
res = {'replica': {}, 'basket': {}, 'excluded': {}}
for v, runs in REPLICA.items():
    t = {}
    for run in runs:
        cap = capped(run)
        res['excluded'].setdefault(run, sorted(cap))
        for ep in episodes(run):
            if ep['episode'] in cap:
                continue
            t[ep['task']] = {'cat': ep['verdict']['category'], 'run': run, 'ids': ordered_ids(ep),
                             'declined': bool(ep.get('declines')), 'details': ep['verdict'].get('details')}
    res['replica'][v] = t
for v, runs in BASKET.items():
    t = {}
    for run in runs:
        cap = capped(run)
        res['excluded'].setdefault(run, sorted(cap))
        for ep in episodes(run):
            if ep['episode'] in cap:
                continue
            d = ep['verdict']['details'][0] if ep['verdict'].get('details') else {}
            parts = {p['task']: p['category'] for p in d.get('parts', [])} if isinstance(d, dict) else {}
            if not parts:  # declined or no order
                parts = {g: ep['verdict']['category'] for g in ep['task'].split('+')}
            t[ep['task']] = {'cat': ep['verdict']['category'], 'run': run, 'parts': parts, 'ids': ordered_ids(ep),
                             'declined': bool(ep.get('declines'))}
    res['basket'][v] = t
json.dump(res, open(OUT + 'outcomes.json', 'w'), indent=1)
# print the v13/v14/v15 tables
tasks = sorted(res['replica']['v15'])
print('REPLICA (correct=1)')
print('%-14s %-18s %-18s %-18s' % ('task', 'v13', 'v14', 'v15'))
tot = collections.Counter()
for task in tasks:
    row = [res['replica'][v].get(task, {}).get('cat', '-') for v in ('v13', 'v14', 'v15')]
    for v, c in zip(('v13', 'v14', 'v15'), row):
        tot[v] += c == 'correct'
    mark = '  <-- changed v14->v15' if (row[1] == 'correct') != (row[2] == 'correct') else ''
    print('%-14s %-18s %-18s %-18s%s' % (task, *row, mark))
print('totals', dict(tot))
print()
print('BASKETS (goal categories)')
gt = collections.Counter()
for b in sorted(res['basket']['v15']):
    print(b)
    for g in b.split('+'):
        row = [res['basket'][v].get(b, {}).get('parts', {}).get(g, '-') for v in ('v13', 'v14', 'v15')]
        for v, c in zip(('v13', 'v14', 'v15'), row):
            gt[v] += c == 'correct'
        mark = '  <-- changed v14->v15' if (row[1] == 'correct') != (row[2] == 'correct') else ''
        print('   %-14s %-18s %-18s %-18s%s' % (g, *row, mark))
    print('   episode:', [res['basket'][v].get(b, {}).get('cat', '-') for v in ('v13', 'v14', 'v15')])
print('goal totals', dict(gt))
print('excluded (capped):', {k: v for k, v in res['excluded'].items() if v})
