"""Run one of the builder's replay or pipeline scripts, unchanged, with the roles and carts of replay_roles.py.

For the v20 review. The builder's scripts are not edited: the engine module is patched in memory before the script
runs (see replay_roles.py for what and why). The pipeline's stages (vocab.py, reveals_run2.py, searches.py,
needs.py) never learn roles themselves, so for a race whose tool names the engine's table does not hold they read
most calls with no role; here the roles are learned from the race's bodies before any stage runs.

usage (in a replay work directory that holds eps<RACE>.pkl):
    python3 -I -B replay_fixed.py REPO_ROOT RACE stage SCRIPT_NAME          one pipeline stage, e.g. needs.py
    python3 -I -B replay_fixed.py REPO_ROOT RACE finish ARM NAME=PATH ... [--task-items]
    python3 -I -B replay_fixed.py REPO_ROOT RACE decline ARM NAME=PATH ...
"""
import os
import pickle
import runpy
import sys

sys.dont_write_bytecode = True
root, race, what = sys.argv[1], sys.argv[2], sys.argv[3]
HERE = os.path.dirname(os.path.abspath(__file__))
V17 = os.path.join(root, 'forks/fork_2/analysis/v17-build')
PIPE = os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay')
sys.path.insert(0, HERE)
sys.path.insert(0, V17)
sys.path.insert(0, PIPE)
import engine51 as E  # noqa: E402
import replay_roles  # noqa: E402

replay_roles.apply(E)
eps = pickle.load(open(f'eps{race}.pkl', 'rb'))
learned = E.learn_roles([e['body'] for e in eps if e['body']])
del eps
if what == 'stage':
    script = os.path.join(PIPE, sys.argv[4])
    sys.argv = [script, race] + sys.argv[5:]
    runpy.run_path(script, run_name='__main__')
elif what == 'finish':
    import finish_replay as F  # noqa: E402
    sys.argv = ['finish_replay.py', race] + sys.argv[4:]
    F.main()
elif what == 'decline':
    import decline_replay as D  # noqa: E402
    sys.argv = ['decline_replay.py', race] + sys.argv[4:]
    D.race_part()
else:
    raise SystemExit(f'unknown part {what}')
