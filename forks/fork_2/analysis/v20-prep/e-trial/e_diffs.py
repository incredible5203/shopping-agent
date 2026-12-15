"""The runs whose end-path replay ending differs between v19 and the E arm, with their labels (after the judge).

Reads the replay's own pickles (finish_replayNN_v19.pkl, finish_replayNN_v19e.pkl) in each work directory. A run is
listed when its ending at the least end steps differs. For each: passed in the race or not, v19's ending and lines,
the E arm's, whether the arm's lines are all accepted (bought in a passing run of the task), and the harm or rescue
label by the replay's accounting (a passing run's lines turned into lines not all accepted is a harm; a failing run's
turned into all-accepted lines is a rescue).

Usage:  python3 -I -B e_diffs.py WORKROOT [RACE ...]
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
root = sys.argv[1]
races = [int(r) for r in sys.argv[2:]] or [49, 50, 51, 52, 53]
for race in races:
    for mode in ('', '_task'):
        try:
            a = pickle.load(open(os.path.join(root, f'replay{race}', f'finish_replay{race}_v19{mode}.pkl'), 'rb'))
            b = pickle.load(open(os.path.join(root, f'replay{race}', f'finish_replay{race}_v19e{mode}.pkl'), 'rb'))
        except FileNotFoundError:
            continue
        acc = a['acc']
        kinds = collections.Counter()
        rows = []
        for run, (passed, term, outs) in a['per_run'].items():
            other = b['per_run'].get(run)
            if not other or other[2][0] == outs[0]:
                continue
            new = other[2][0]
            lines = new[1] if isinstance(new, tuple) else []
            accepted = bool(lines) and all(i in acc.get(run[0], set()) for i in lines)
            label = 'harm' if passed and not accepted else 'rescue' if (not passed and accepted) else 'neutral'
            kinds[label] += 1
            rows.append((label, run, passed, outs[0], new))
        print(f'race {race}{" task items" if mode else ""}: endings that differ {len(rows)}: {dict(kinds)}')
        for label, run, passed, old, new in sorted(rows)[:40]:
            print(f'   {label:7} {run} passed={passed} | v19 {old} -> E {new}')
