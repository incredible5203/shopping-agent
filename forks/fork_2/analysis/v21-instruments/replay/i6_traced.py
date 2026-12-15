"""I6's check on the runs the v20 build traced: does the refusing store stop the order of a line the run saw go?

The v20 build's replay bar failed by one rescue in races 51 and 52 (build log, "The race replays"):
  race 51, t-ab6b4f744f, Heron, run 0: v19 orders p-62f8634cad73, whose `in_stock` turned false during the run;
  race 52, t-c5cf522d5b, ghost-v2, run 0: v19 orders p-1c9372cf7be6, whose `orderable` turned false.
The replay's store then accepted those orders, and the user approved a rule after the data to stop counting them.
On the repaired instrument the store refuses them itself. This prints both arms' endings for those runs, from the
v21 work folders and the v20 build's, and every run whose two arms' endings differ in races 49-54.

usage: python3 -I -B i6_traced.py WORK_ROOT
"""
import os
import pickle
import sys

sys.dont_write_bytecode = True
root = sys.argv[1]
TRACED = {51: ('t-ab6b4f744f', 'Heron', 0), 52: ('t-c5cf522d5b', 'ghost-v2', 0)}
for race in (49, 50, 51, 52, 53, 54):
    for tag in ('', '_task'):
        new = {arm: os.path.join(root, f'v21-replay{race}', f'finish_replay{race}_{arm}{tag}.pkl') for arm in ('v19', 'v20')}
        if not all(os.path.exists(p) for p in new.values()):
            print(f'race {race}{tag}: not replayed yet')
            continue
        a, b = (pickle.load(open(new[arm], 'rb'))['per_run'] for arm in ('v19', 'v20'))
        differ = [(run, a[run][2], b[run][2]) for run in a if run in b and a[run][2] != b[run][2]]
        print(f'race {race}{" (task items)" if tag else ""}: endings that differ {len(differ)}')
        for run, oa, ob in differ[:12]:
            print(f'   {run}: passed {a[run][0]}; v19 {oa}; v20 {ob}')
        if race in TRACED:
            key = next((k for k in a if k[0] == TRACED[race][0] and k[1] == TRACED[race][1] and k[2] == TRACED[race][2]), None)
            old = os.path.join(root, f'replay{race}', f'finish_replay{race}_v19{tag}.pkl')
            before = pickle.load(open(old, 'rb'))['per_run'].get(key) if os.path.exists(old) and key else None
            print(f'   traced run {TRACED[race]}: v20 build (prices only) v19 {before[2] if before else None}; '
                  f'repaired v19 {a[key][2] if key else None}; repaired v20 {b[key][2] if key else None}')
