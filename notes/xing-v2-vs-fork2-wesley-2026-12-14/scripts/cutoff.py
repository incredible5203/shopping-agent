"""Episodes the validator stopped for a spent run key (end_reason 'budget_exhausted'), per agent and validator, and
what the stop cost the agent.

Part 1 reads the feedback bodies' end_reason for every harvested agent of the races given. Part 2, for one agent in
one race: each stopped run with its task's item count, steps used and step limit; the pass rate of the other
harvested agents on that task; the agent's own run of the same task under the other validator. Three estimates of
the passes lost: by the other agents' pass rate on the same tasks, by the agent's own pass rate on its finished runs
of the same shape, and the count of stopped runs whose twin run passed.

usage: python3 -I -B cutoff.py CACHE AGENT RACE RACE=RAW[,RAW...] [RACE=RAW...]
"""
import collections
import gzip
import json
import os
import pickle
import statistics
import sys

cache, agent, race = sys.argv[1], sys.argv[2], int(sys.argv[3])
print('== 1. episodes that did not end by themselves, by end reason (agents with any) ==')
for spec in sys.argv[4:]:
    n, raws = spec.split('=', 1)
    for raw in raws.split(','):
        for a in json.load(open(raw + '/race-selection.json'))['agents']:
            p = f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"
            if not os.path.exists(p):
                continue
            c = collections.Counter()
            v = collections.Counter()
            for g in json.load(gzip.open(p))['body'].get('generated_results') or []:
                for it in g['items']['items']:
                    e = it.get('episode_result_id')
                    f = f"{raw}/feedback/{e[:2]}/{e}.json.gz" if e else ''
                    if not e or not os.path.exists(f):
                        continue
                    b = json.load(gzip.open(f))['body']
                    c[b.get('end_reason')] += 1
                    if b.get('end_reason') != 'finished':
                        v[(g['identity']['validator_hotkey'][:6], b.get('end_reason'))] += 1
            if set(c) - {'finished'}:
                print(f"   race {n} {a['agent_name']:14s} {dict(c)}  by validator: {dict(v)}")
runs = pickle.load(open(f'{cache}/runs{race}.pkl', 'rb'))
by = collections.defaultdict(list)
lim = collections.defaultdict(int)
for r in runs:
    by[r['task']].append(r)
    lim[r['task']] = max(lim[r['task']], r['steps'])
mine = [r for r in runs if r['agent'] == agent]
cut = [r for r in mine if r['term'] not in ('placed_order', 'declined')]
done = [r for r in mine if r['term'] in ('placed_order', 'declined')]
print(f'\n== 2. race {race}, {agent}: runs {len(mine)}, passed {sum(r["passed"] for r in mine)}, stopped without an ending {len(cut)} ==')
rate = {s: sum(r['passed'] for r in done if r['shape'] == s) / max(1, sum(1 for r in done if r['shape'] == s)) for s in ('one', 'several')}
print(f"   {agent}'s pass rate on its finished runs: one item {rate['one']:.1%}, several items {rate['several']:.1%}; on all {len(done)} finished runs {sum(r['passed'] for r in done) / max(len(done), 1):.1%}")
print('   world     task          items  steps/limit  validator  others passed  own run under the other validator')
field = own = 0.0
own_known = own_pass = 0
for r in sorted(cut, key=lambda r: (r['world'], r['task'])):
    others = [o for o in by[r['task']] if o['agent'] != agent]
    fr = sum(o['passed'] for o in others) / max(1, len(others))
    twin = [o for o in by[r['task']] if o['agent'] == agent and o is not r]
    t = twin[0] if twin else None
    state = 'also stopped' if t is None or t['term'] not in ('placed_order', 'declined') else ('passed' if t['passed'] else 'failed')
    own_known += state != 'also stopped'
    own_pass += state == 'passed'
    field += fr
    own += rate[r['shape']]
    print(f"   {r['world'][:8]}  {r['task']}  {r['items']:3d}    {r['steps']:3d}/{lim[r['task']]:<3d}     {r['validator']}     {sum(o['passed'] for o in others):2d} of {len(others):2d}      {state}")
print(f"   stopped runs by shape: {dict(collections.Counter(r['shape'] for r in cut))}; by world: {dict(collections.Counter(r['world'][:8] for r in cut))}; by validator: {dict(collections.Counter(r['validator'] for r in cut))}")
print(f"   step limit of the stopped runs' tasks (median) {statistics.median(lim[r['task']] for r in cut) if cut else 0}; of all tasks {statistics.median(lim[r['task']] for r in mine)}")
print(f"   passes lost, three estimates: other agents' pass rate on the same tasks {field:.1f}; {agent}'s own pass rate by shape {own:.1f}; stopped runs whose twin run finished {own_known}, of which passed {own_pass}")
