"""The roles the builder's replay engine gives to a race's tools, per world, with one sample call of each tool.

For the v20 review. The end-path and decline-path replays rebuild every run's cart and reading from its calls, and
they know a call only by its role (search, open, compare, cart, cart_view, buy, refuse, ask). The engine holds a
table of tool names for races 49 to 52 and learns unknown names from the shapes of calls (`learn_roles`). A world
whose cart tool answers with a bare success flag gives that shape nothing to hold on to. This script shows, per
world of a race: every tool, the role the engine gives it, whether the role comes from the table or was learned,
the number of calls, and a sample of the arguments and of the reply, so a wrong role can be seen at a glance.

usage: python3 -I -B role_survey.py REPO_ROOT RACE=WORK_DIR [RACE=WORK_DIR ...]
"""
import collections
import json
import os
import pickle
import sys

sys.dont_write_bytecode = True
root = sys.argv[1]
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v17-build'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402

for spec in sys.argv[2:]:
    race, work = spec.split('=', 1)
    E.DERIVED.clear()
    E.DERIVED_MODE.clear()
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    learned = E.learn_roles([e['body'] for e in eps if e['body']])
    worlds = collections.defaultdict(collections.Counter)
    sample = {}
    runs = collections.Counter()
    for e in eps:
        b = e['body']
        if not b:
            continue
        fam = b.get('family') or '?'
        runs[fam] += 1
        for c in E.calls_of(b):
            worlds[fam][(c['tool'], c['role'])] += 1
            if (fam, c['tool']) not in sample and c['obs'] is not None:
                sample[(fam, c['tool'])] = (json.dumps(c['args'], ensure_ascii=False)[:110], json.dumps(E.unwrap(c['obs']), ensure_ascii=False)[:150])
    print(f'race {race}: {sum(runs.values())} runs, {len(worlds)} worlds')
    for fam in sorted(worlds):
        nameless = sum(n for (tool, role), n in worlds[fam].items() if role is None)
        print(f'   world {fam}: {runs[fam]} runs; calls with no role {nameless}')
        for (tool, role), n in sorted(worlds[fam].items(), key=lambda kv: -kv[1]):
            how = 'table' if tool in E.ROLE or tool in E.MODE_ROLE else 'learned' if tool in learned else 'none'
            args, obs = sample.get((fam, tool), ('', ''))
            print(f'      {tool:22s} {str(role):10s} {how:8s} {n:6d}  args {args} -> {obs}')
