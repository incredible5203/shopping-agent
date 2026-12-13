"""Phase-2 study (h): worlds with a budget of two messages, races 49-52. What do agents that ask one property per
message gain there?

For each world with a budget of two: every agent's share of one-property questions, its hearing (held-back
properties heard of those the tasks hold) and its passes, on the tasks with a held-back property and on all tasks.
Then, paired on the same tasks and validators, the agents that ask singly there (90% or more of their questions)
against sasu_v8 and against the list-asking agents.

usage: python3 -I -B budget_two.py CACHE_DIR
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import racedata as R  # noqa: E402
import questions as Q  # noqa: E402

CACHE = sys.argv[1]
runs_all = []
for race in R.RACES:
    runs, _, _ = R.load(race, CACHE)
    meta = {(m['agent'], m['task'], m['validator']): m for m in pickle.load(open(f'{CACHE}/runs{race}.pkl', 'rb'))}
    for r in runs:
        m = meta.get((r['agent'], r['task'], r['validator']))
        if m:
            sizes = [len(Q.listed(q)) for _, q, _ in r['msgs']]
            runs_all.append(dict(race=race, world=r['world'], agent=r['agent'], task=r['task'], validator=r['validator'], budget=m.get('budget'), shape=m['shape'],
                                 held=len(m.get('held_spread') or ()), heard=len((m.get('held_spread') or set()) & (m.get('heard_spread') or set())),
                                 passed=r['passed'], sizes=[s for s in sizes if s], msgs=len(r['msgs'])))
worlds = sorted({(r['race'], r['world']) for r in runs_all if r['budget'] == 2})
for race, w in worlds:
    rs = [r for r in runs_all if r['world'] == w]
    print(f'\n== race {race} {w[:8]} (budget 2): tasks {len({r["task"] for r in rs})}, with a held-back property {len({r["task"] for r in rs if r["held"]})} ==')
    print('   agent            one-property questions   heard (all tasks)      passes of 60   | one-item tasks with a held-back property: heard, passed')
    by = collections.defaultdict(list)
    for r in rs:
        by[r['agent']].append(r)
    for a, ar in sorted(by.items(), key=lambda kv: -sum(r['passed'] for r in kv[1])):
        qs = [s for r in ar for s in r['sizes']]
        one = [r for r in ar if r['shape'] == 'one' and r['held']]
        print(f"   {a[:15]:15s}     {sum(s == 1 for s in qs) / max(len(qs), 1):5.0%}                {sum(r['heard'] for r in ar):3d} of {sum(r['held'] for r in ar):3d} ({sum(r['heard'] for r in ar) / max(sum(r['held'] for r in ar), 1):4.0%})       {sum(r['passed'] for r in ar):3d}"
              f"         | {sum(r['heard'] for r in one):3d} of {sum(r['held'] for r in one):3d}, {sum(r['passed'] for r in one):2d} of {len(one):2d}")
print('\n== pooled over the budget-2 worlds: agents by how they ask there ==')
share = collections.defaultdict(list)
for r in runs_all:
    if r['budget'] == 2:
        share[(r['agent'], r['world'])] += r['sizes']
single = {k for k, v in share.items() if len(v) >= 20 and sum(s == 1 for s in v) / len(v) >= 0.9}
lists = {k for k, v in share.items() if len(v) >= 20 and sum(s == 1 for s in v) / len(v) <= 0.2}
print(f'   agent-worlds asking singly (90% or more one-property questions): {len(single)}: ' + ', '.join(sorted(f'{a}@{w[2:8]}' for a, w in single)))
for label, group in (('asking singly', single), ('asking in lists', lists)):
    rs = [r for r in runs_all if (r['agent'], r['world']) in group]
    one = [r for r in rs if r['shape'] == 'one' and r['held']]
    sev = [r for r in rs if r['shape'] == 'several' and r['held']]
    print(f"   {label:16s}: agent-worlds {len(group):3d}; heard {sum(r['heard'] for r in rs) / max(sum(r['held'] for r in rs), 1):4.0%}; passes per world of 60: {sum(r['passed'] for r in rs) / max(len(group), 1):5.1f}"
          f"; one-item with a held-back property: heard {sum(r['heard'] for r in one) / max(sum(r['held'] for r in one), 1):4.0%}, passed {sum(r['passed'] for r in one) / max(len(one), 1):4.0%}"
          f"; several-item: heard {sum(r['heard'] for r in sev) / max(sum(r['held'] for r in sev), 1):4.0%}, passed {sum(r['passed'] for r in sev) / max(len(sev), 1):4.0%}")
print('\n== paired on task and validator against sasu_v8 in the same budget-2 world ==')
print('   agent@world          tasks with a held-back property: heard (agent / sasu_v8), passes (agent / sasu_v8)   | all tasks: passes (agent / sasu_v8)')
sasu = {(r['world'], r['task'], r['validator']): r for r in runs_all if r['agent'] == 'sasu_v8'}
tot = collections.Counter()
for a, w in sorted(single):
    rs = [r for r in runs_all if r['agent'] == a and r['world'] == w and (w, r['task'], r['validator']) in sasu]
    hb = [r for r in rs if r['held']]
    if not rs:
        continue
    s_hb = [sasu[(w, r['task'], r['validator'])] for r in hb]
    s_all = [sasu[(w, r['task'], r['validator'])] for r in rs]
    print(f"   {a[:10]:10s}@{w[2:8]}     heard {sum(r['heard'] for r in hb):3d} / {sum(r['heard'] for r in s_hb):3d} of {sum(r['held'] for r in hb):3d}; passes {sum(r['passed'] for r in hb):2d} / {sum(r['passed'] for r in s_hb):2d} of {len(hb):2d}"
          f"                              | {sum(r['passed'] for r in rs):2d} / {sum(r['passed'] for r in s_all):2d} of {len(rs)}")
    tot['h_a'] += sum(r['heard'] for r in hb); tot['h_s'] += sum(r['heard'] for r in s_hb); tot['held'] += sum(r['held'] for r in hb)
    tot['p_a'] += sum(r['passed'] for r in hb); tot['p_s'] += sum(r['passed'] for r in s_hb); tot['n'] += len(hb)
    tot['all_a'] += sum(r['passed'] for r in rs); tot['all_s'] += sum(r['passed'] for r in s_all); tot['worlds'] += 1
if tot['worlds']:
    print(f"   all {tot['worlds']} agent-worlds: heard {tot['h_a']} / {tot['h_s']} of {tot['held']} ({tot['h_a'] / tot['held']:.0%} against {tot['h_s'] / tot['held']:.0%}); passes on those tasks {tot['p_a']} / {tot['p_s']} of {tot['n']};"
          f" all tasks {tot['all_a']} / {tot['all_s']}: {(tot['all_a'] - tot['all_s']) / tot['worlds']:+.1f} passes per world of 60")
