"""Rebuild a race's replay inputs with roles learned once, before any stage: v21 instruments I1, I5 and I13.

The cause of I1: run_pipeline.sh runs each stage as its own process, and only the replay scripts learn roles, so
`searches.py` and `needs.py` read a race whose tool names engine51's table lacks with almost no role (race 53's
search file: 5 bytes). Here one process learns the roles (roles_v21.py) or loads them from roles<RACE>.json, then runs
the original stages unchanged (replies, vocab, reveals_run2), searches_v21.py and needs_v21.py, each through runpy with the
same engine module. Nothing fails silently: each stage's yield is checked (C6-C8 below) and the run stops on a floor.

Inputs: WORK_DIR/eps<RACE>.pkl (load.py's output). Outputs, in WORK_DIR: the stages' usual files, roles<RACE>.json,
coverage<RACE>.json. Use a new work folder: the v20 build's inputs stay as they were.

The checks (printed; exit 1 if one fails):
  C6  every world has free-text searches read (searches.py);
  C7  needs: no task is `unlocated` (a task with passing orders whose lines could not be placed);
  C8  the roles' own checks C1-C3 (learn_race.py): placed runs found, no unknown last checkout, every world scored.

usage: python3 -I -B pipeline_v21.py REPO_ROOT RACE WORK_DIR [--from replies|vocab|reveals|searches|needs]
"""
import collections
import json
import os
import pickle
import runpy
import sys

sys.dont_write_bytecode = True
root, race, work = sys.argv[1], int(sys.argv[2]), os.path.realpath(sys.argv[3])
sys_args = list(sys.argv)
HERE = os.path.dirname(os.path.abspath(__file__))
PIPE = os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay')
sys.path.insert(0, HERE)
sys.path.insert(0, PIPE)
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

os.chdir(work)
eps = pickle.load(open(f'eps{race}.pkl', 'rb'))
bodies = [e['body'] for e in eps if e['body']]
path = f'roles{race}.json'
if os.path.exists(path):
    state = R.load(E, path)
    print(f'roles loaded from {path}')
else:
    state = R.learn(E, bodies)
    R.save(state, path)
    print(f'roles learned and saved to {path}')


def stage(script, *args):
    sys.argv = [script, str(race)] + [str(a) for a in args]
    print(f'--- {os.path.basename(script)}', flush=True)
    runpy.run_path(script, run_name='__main__')


STAGES = [('replies', os.path.join(PIPE, 'replies.py')), ('vocab', os.path.join(PIPE, 'vocab.py')),
          ('reveals', os.path.join(PIPE, 'reveals_run2.py')), ('searches', os.path.join(HERE, 'searches_v21.py')),
          ('needs', os.path.join(HERE, 'needs_v21.py'))]
start = sys_args[sys_args.index('--from') + 1] if '--from' in sys_args else 'replies'   # rerun from a stage on
for name, script in STAGES[[n for n, _ in STAGES].index(start):]:
    stage(script)

S = pickle.load(open(f'search{race}.pkl', 'rb'))
needs = pickle.load(open(f'needs{race}.pkl', 'rb'))
task_world = {b['task_id']: b.get('family') for b in bodies}
searched = collections.Counter(task_world.get(t) for t in S)
worlds = sorted({str(b.get('family')) for b in bodies})
status = collections.Counter(r.get('located') for r in needs.values())
inferred = sum(len(v) for r in needs.values() for v in r['inferred'].values())
placed = found = unknown_last = 0
for b in bodies:
    if b.get('termination_code') != 'placed_order':
        continue
    calls = E.calls_of(b)
    placed += 1
    found += E.final_buy(calls) is not None
    unknown_last += bool(calls) and R.classify(E, calls[-1]['obs']) == 'unknown'
unscored = sorted(str(f) for f, r in state['worlds'].items() if r['status'] not in R.SCORED)
cov = {'race': race, 'worlds': {w: {'tasks_with_searches': searched.get(w, 0), 'status': state['worlds'].get(w, {}).get('status')} for w in worlds},
       'needs_status': dict(status), 'search_inferred_needs': inferred, 'placed': placed, 'placed_found': found,
       'unknown_last_checkout': unknown_last, 'unscored_worlds': unscored,
       'search_file_bytes': os.path.getsize(f'search{race}.pkl')}
json.dump(cov, open(f'coverage{race}.json', 'w'), indent=1)
checks = [
    (f"C6 every world has searches read ({ {w: searched.get(w, 0) for w in worlds} })", all(searched.get(w, 0) > 0 for w in worlds)),
    (f"C7 no task unlocated (tasks by status {dict(status)})", status.get('unlocated', 0) == 0),
    (f"C8 placed runs found {found} of {placed}; unknown last checkouts {unknown_last}; worlds not scored {unscored or 'none'}",
     found == placed and unknown_last == 0 and not unscored),
]
print(f'\nrace {race}: search file {cov["search_file_bytes"]} bytes; search-inferred needs {inferred}')
for name, ok in checks:
    print(f"   {'PASS' if ok else 'FAIL'}  {name}")
sys.exit(0 if all(ok for _, ok in checks) else 1)
