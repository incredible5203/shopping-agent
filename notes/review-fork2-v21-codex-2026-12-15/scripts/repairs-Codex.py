"""Recheck the two build stops in the freeze log. Run from private/oro.
Use the normal replay setup, replacing its bulk driver by a single-task driver.
"""
from collections import Counter, defaultdict
from pathlib import Path
import pickle
import runpy
import subprocess
import sys

root = Path.cwd()
work = (root / '../../local-runs/anthony-2026-12-15').resolve()
targets = {49: ('t-3927233f70', 'Mel', 1), 52: ('t-22197c9574', 'Vanguard', 1), 53: ('t-e58ec9a056',)}
if len(sys.argv) == 1:
    for number in targets:
        subprocess.run([sys.executable, '-I', '-B', Path(__file__).resolve(), str(number), str(root)],
                       cwd=work / f'v21-replay{number}', check=True)
    sys.exit()

race = int(sys.argv[1])
root = Path(sys.argv[2])
fork = root / 'forks/fork_2'
tools = fork / 'analysis/v21-instruments/replay'
sys.path[:0] = [str(fork / 'analysis/e2-judge/replay'), str(fork / 'analysis/v17-build'), str(tools)]
import engine51 as E
import decline_replay as D
import finish_replay as F


def read(name):
    with open(name, 'rb') as stream:
        return pickle.load(stream)


def selected():
    eps = read(f'eps{race}.pkl')
    E.learn_roles([e['body'] for e in eps if e['body']])
    target = targets[race]
    task = target[0]
    D.G.update(ne=read(f'needs{race}.pkl'), parsed=read(f'parsed{race}.pkl')[1],
               acc=read(f'finish_replay{race}_v21_task.pkl')['acc'], task_items=race != 53,
               maxs=defaultdict(int))
    cases = []
    for e in eps:
        b = e['body']
        if not b or b['task_id'] != task:
            continue
        D.G['maxs'][task] = max(D.G['maxs'][task], b['step_count'])
        if race == 53 or (task, e['agent'], e['run']) == target:
            cases.append(e)
    normal = E.build
    seen = []

    def capture(*args, **kwargs):
        ep, store = normal(*args, **kwargs)
        seen.append((ep, E.cart_at(args[1], args[2])))
        return ep, store

    E.build = capture
    for v in ['v20', 'v21']:
        E.PATHS[v] = str(fork / f'agent_{v}.py')
        D.G['ver'] = v
        D._init()
        summary = Counter()
        for e in cases:
            seen.clear()
            _, result = (D if race == 53 else F)._work(e)
            if result is None:
                continue
            passed, term, both, key = result
            out = both[0]
            if race == 53:
                if D._label(passed, term, out, task) != 'rescue':
                    continue
                ep, initial = seen[0]
                held = sorted(i for i, q in initial.items() if q)
                prices = tuple(ep.price_of(i) for i in held)
                summary[prices, tuple(out[1]), tuple(held) == tuple(out[1])] += 1
            else:
                assert out == read(f'finish_replay{race}_{v}_task.pkl')['per_run'][key][2][0]
                ep = seen[0][0]
                print(v, key, both, [(t['kind'], t.get('broken')) for t in ep.trace
                                      if t['kind'] in ('end_counts_fixed', 'end_cart_changed', 'forced_buy')])
                assert out[0] == 'bought'
        if race == 53:
            print(v, task, 'rescues by initial prices, bought IDs, kept', dict(summary))
            assert sum(n for (prices, _, kept), n in summary.items() if prices == (780,) and kept) >= 6
        else:
            assert len(cases) == 1


D.race_part = F.main = selected
sys.argv = ['replay_v21.py', str(root), str(race), 'decline' if race == 53 else 'finish']
runpy.run_path(str(tools / 'replay_v21.py'))
