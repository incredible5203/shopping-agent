"""v20's race-replay bars under the correction the user approved (December 15, after the build's stop).

The correction: an arm's ending that orders a line which the run's own observations showed out of stock or
unorderable (the agent holds it in `unavailable` at the replayed state) is counted as neither a rescue nor a harm,
because the replay's store holds prices only and cannot tell such an order from one that goes through.

Only runs whose ending differs between v19 and v20 can move a bar, so only they are rebuilt; for each, the arm's
bought lines are checked against the listings unavailable at the replayed state. The end-path bars of
judge_replays.py are then read with the corrected counts (the decline path and the order -> decline and decline
counts are unchanged by the correction and are read there).

Two rules can be read (--rule):
  approved  the rule as the user approved it: such an ending counts as neither a rescue nor a harm;
  refined   such an order fails at the store, so it cannot rescue a failing run, but it still harms a passing run
            (proposed after the approved rule was found to drop two v19 harms as well, races 50 and 51).

Usage (repository root):  python3 -I -B forks/fork_2/analysis/v20-build/judge_replays_corrected.py WORKROOT V20_PATH [--rule approved|refined]
"""
import os
import pickle
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
V17 = os.path.join(HERE, '..', 'v17-build')
sys.path.insert(0, V17)
sys.path.insert(0, os.path.join(V17, '..', 'e2-judge', 'replay'))
import decline_replay as D  # noqa: E402
import engine51 as E  # noqa: E402
import finish_replay as F  # noqa: E402

work, v20 = sys.argv[1], os.path.realpath(sys.argv[2])
rule = sys.argv[sys.argv.index('--rule') + 1] if '--rule' in sys.argv else 'approved'
print(f'rule: {rule}')
E.PATHS['v20'] = v20
G = F.G


def label(passed, out, acc):
    lines = out[1] if isinstance(out, tuple) and out[0] in ('bought', 'filled') else None
    if lines is None:
        return 'harm' if (passed and isinstance(out, tuple) and out[0] in ('bought', 'filled')) else 'neutral'
    accepted = bool(lines) and all(i in acc for i in lines)
    return 'harm' if passed and not accepted else 'rescue' if (not passed and accepted) else 'neutral'


fails = []
for race in (49, 50, 51, 52, 53):
    os.chdir(os.path.join(work, f'replay{race}'))
    G['ver'] = 'v20'
    G['ne'] = pickle.load(open(f'needs{race}.pkl', 'rb'))
    _, G['parsed'], _ = pickle.load(open(f'parsed{race}.pkl', 'rb'))
    eps = pickle.load(open(f'eps{race}.pkl', 'rb'))
    E.learn_roles([e['body'] for e in eps if e['body']])
    D._init()
    by_run = {(e['body']['task_id'], e['agent'], e['run']): e for e in eps if e['body']}
    for t in ('', '_task'):
        G['task_items'] = bool(t)
        a = pickle.load(open(f'finish_replay{race}_v19{t}.pkl', 'rb'))
        b = pickle.load(open(f'finish_replay{race}_v20{t}.pkl', 'rb'))
        for j, when in enumerate(('at the steps', 'with 20 left')):
            na = a['counts'][j]['rescue'] - a['counts'][j]['harm']
            nb = b['counts'][j]['rescue'] - b['counts'][j]['harm']
            moved = []
            for run, (passed, term, outs) in a['per_run'].items():
                other = b['per_run'].get(run)
                if not other or other[2][j] == outs[j]:
                    continue
                e = by_run[run]
                calls = E.calls_of(e['body'])
                k = E.final_buy(calls)
                if k is None:
                    ks = [i for i, c in enumerate(calls) if c['role'] == 'refuse']
                    k = ks[0] if ks else len(calls) - 1
                keys, ep0 = E.keys_for(G['V'], calls, k)
                gone = set(ep0.unavailable) | set(ep0.gone)
                acc = a['acc'].get(run[0], set())
                for arm, out, sign in (('v19', outs[j], -1), ('v20', other[2][j], +1)):
                    lab = label(passed, out, acc)
                    lines = out[1] if isinstance(out, tuple) else []
                    if lab != 'neutral' and any(i in gone for i in lines) and (rule == 'approved' or lab == 'rescue'):
                        delta = (1 if lab == 'rescue' else -1)
                        moved.append((run, arm, lab, [i for i in lines if i in gone]))
                        if arm == 'v19':
                            na -= delta
                        else:
                            nb -= delta
            ok = nb >= na
            if not ok:
                fails.append(f'race {race}{t} {when}')
            print(f'race {race}, end path{" (task items)" if t else ""}, {when}: corrected net v19 {na:+d}, v20 {nb:+d} -> {"pass" if ok else "FAIL"}; endings not counted: {moved}')
print(f'result under the {rule} rule:', 'every end-path net bar passes' if not fails else 'FAIL: ' + '; '.join(fails))
