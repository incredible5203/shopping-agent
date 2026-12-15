"""Declines after hearing, part 6: phase R's two sized gaps, race by race.

Phase R (notes/fork2-v22-phase-r-wesley-2026-12-15, section 4) sized two gaps over races 50-54 together:
  - runs that heard a held-back requirement, then declined (`request_not_met`) on a task with a passing order, with an
    accepted line opened or shown somewhere in the run (r7_seen.py's reading: the line's id anywhere in a reply or in
    the arguments);
  - on tasks with two or more held-back properties, runs that heard at least one and heard all of them
    (r7_coverage.py's reading).
`train` raced a different version in each race (v0, v8, v13, v17, v18), so this splits both by race, for `train`, the
source and the best five (per agent). Read only: the builder's v21 replay folders.

usage: python3 -I -B d6_phase_r_by_race.py REPO_ROOT WORK_ROOT RACE [RACE ...]
"""
import collections
import json
import os
import pickle
import sys

sys.dont_write_bytecode = True
root, work_root = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v21-instruments/replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

GROUPS = ('train', 'sasu_v8', 'best five')
total = collections.Counter()
print('Phase R\'s two gaps by race (best five: per agent for the declines, totals for the hearing)')
for race in [int(r) for r in sys.argv[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    _, parsed, _ = pickle.load(open(os.path.join(work, f'parsed{race}.pkl'), 'rb'))
    passes = collections.Counter(e['agent'] for e in eps if e['body'] and e['body'].get('passed'))
    best = {a for a, _ in sorted(((a, n) for a, n in passes.items() if a not in ('train', 'sasu_v8')), key=lambda x: -x[1])[:5]}
    accepted = collections.defaultdict(set)
    for e in eps:
        b = e['body']
        if b and b.get('passed') and b.get('termination_code') == 'placed_order':
            calls = E.calls_of(b)
            k = E.final_buy(calls)
            if k is not None:
                accepted[b['task_id']] |= set(E.cart_at(calls, k))
    held_props = collections.defaultdict(set)
    for (t, _), x in parsed.items():
        if not x.get('ref'):
            held_props[t].add(str(x.get('prop')).lower())
    c = collections.Counter()
    for e in eps:
        b = e['body']
        if not b:
            continue
        g = 'train' if e['agent'] == 'train' else 'sasu_v8' if e['agent'] == 'sasu_v8' else 'best five' if e['agent'] in best else None
        if not g:
            continue
        t = b['task_id']
        calls = E.calls_of(b)
        heard = set()
        for x in calls:
            if x['role'] != 'ask':
                continue
            obs = E.unwrap(x['obs'])
            reply = obs.get('value') if isinstance(obs, dict) else obs if isinstance(obs, str) else ''
            p = parsed.get((t, reply)) if isinstance(reply, str) else None
            if p and not p.get('ref'):
                heard.add(str(p.get('prop')).lower())
        if heard and t in accepted and b.get('termination_code') == 'declined' and b.get('failure_category') == 'request_not_met':
            seen = any(i in json.dumps(x['args']) or (x['obs'] is not None and i in json.dumps(x['obs'], ensure_ascii=False))
                       for x in calls for i in accepted[t])
            c[(g, 'seen')] += seen
        if heard and len(held_props[t]) >= 2:
            c[(g, 'multi')] += 1
            c[(g, 'all')] += len(heard) >= len(held_props[t])
    for k, v in c.items():
        total[k] += v
    per = lambda g: 5.0 if g == 'best five' else 1.0
    print(f'   race {race}: ' + ' | '.join(f'{g}: declined, line seen {c[(g, "seen")] / per(g):.1f}; several requirements: heard all in {c[(g, "all")]} of {c[(g, "multi")]}'
                                         + (f' ({c[(g, "all")] / c[(g, "multi")]:.0%})' if c[(g, "multi")] else '') for g in GROUPS))
    del eps
per = lambda g: 5.0 if g == 'best five' else 1.0
print('   all:     ' + ' | '.join(f'{g}: declined, line seen {total[(g, "seen")] / per(g):.1f}; several requirements: heard all in {total[(g, "all")]} of {total[(g, "multi")]}'
                                  f' ({total[(g, "all")] / max(1, total[(g, "multi")]):.0%})' for g in GROUPS))
