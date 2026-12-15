"""Races 49 and 50, which R3 left out: refused checkouts, and every distinct refusal message with R3's own ground.

For the review of the v22 plan draft (Y6, Y7). R3 (forks/fork_2/analysis/v21-instruments/r3_checkout_events.py)
measured races 51-54 and wrote its ground reader from their wording. This runs that same reader, loaded from its file
without running a race, on races 49 and 50 (the builder's v21 replay folders; read only): runs with a checkout, runs
with a refused one, and each distinct message with the ground R3 gives it and its count.

usage: python3 -I -B refusals_49_50.py REPO_ROOT WORK_ROOT
"""
import collections
import os
import pickle
import runpy
import sys

sys.dont_write_bytecode = True
root, work_root = sys.argv[1], sys.argv[2]
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/v21-instruments/replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

_argv = sys.argv
sys.argv = ['r3', root, work_root]
ground = runpy.run_path(os.path.join(root, 'forks/fork_2/analysis/v21-instruments/r3_checkout_events.py'), run_name='r3lib')['ground']
sys.argv = _argv
print("Races 49 and 50, left out of R3: refused checkouts, runs, and every distinct message with R3's own ground (counts)")
for race in (49, 50):
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    runs_checkout = runs_refused = calls_refused = 0
    per_run = collections.Counter()
    msgs = collections.Counter()
    for e in eps:
        b = e['body']
        if not b:
            continue
        calls = E.calls_of(b)
        buys = [k for k, c in enumerate(calls) if c['role'] == 'buy']
        if not buys:
            continue
        runs_checkout += 1
        refused = [k for k in buys if R.classify(E, calls[k]['obs']) == 'refused']
        if refused:
            runs_refused += 1
            per_run[len(refused)] += 1
            calls_refused += len(refused)
        for k in refused:
            o = E.unwrap(calls[k]['obs'])
            t = o.get('refusal') if isinstance(o, dict) else None
            t = t if isinstance(t, list) else [t] if isinstance(t, str) else []
            for x in t:
                if isinstance(x, str):
                    msgs[(ground(x), x[:150])] += 1
    del eps
    by_ground = collections.Counter()
    for (g, _), n in msgs.items():
        by_ground[g] += n
    print(f'race {race}: runs with a checkout {runs_checkout}; with a refused checkout {runs_refused} ({runs_refused / max(1, runs_checkout):.1%}); '
          f'refused calls {calls_refused}; refusals a run {dict(sorted(per_run.items()))}; messages by R3\'s ground {dict(by_ground.most_common())}')
    for (g, t), n in sorted(msgs.items(), key=lambda kv: -kv[1]):
        print(f'   {n:4d}  {g:12s} {t}')
