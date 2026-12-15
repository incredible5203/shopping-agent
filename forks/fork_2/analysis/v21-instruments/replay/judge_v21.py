"""The race-replay bars on the repaired instrument, for two arms: v21 phase I (the judge of plan section 4, item 6).

Reads, in each v21 work folder, the outputs replay_v21.py writes for both arms:
finish_replay<RACE>_<ARM>.pkl, finish_replay<RACE>_<ARM>_task.pkl and decline_replay<RACE>_<ARM>.pkl.

For each race, mode (cart items, task items) and step count (the run's least end steps, 20 left):
harms, rescues and net per arm; runs excluded (world not scored, task unlocated: I4, I5); endings that differ; orders
turned into declines; declines. The decline path likewise. Every count comes from the replayed store's own outcome:
no rule is applied after the data (the v20 build's refined rule is retired; I6's store refuses instead).

The bars (B against A): net at least A's in every race, mode and step count; no ending turned from an order into a
decline; declines not above A's; the decline path's net at least A's.

usage: python3 -I -B judge_v21.py ARM_A ARM_B WORK_ROOT RACE [RACE ...]     (WORK_ROOT holds v21-replay<RACE>/)
"""
import collections
import os
import pickle
import sys

sys.dont_write_bytecode = True
a, b, root = sys.argv[1], sys.argv[2], sys.argv[3]
races = [int(r) for r in sys.argv[4:]]
fails = []
for race in races:
    work = os.path.join(root, f'v21-replay{race}')
    for tag, mode in (('', 'cart items'), ('_task', 'task items')):
        pa, pb = (pickle.load(open(os.path.join(work, f'finish_replay{race}_{arm}{tag}.pkl'), 'rb')) for arm in (a, b))
        for j, when in enumerate(('at the least end steps', 'with 20 left')):
            ca, cb = pa['counts'][j], pb['counts'][j]
            na, nb = ca['rescue'] - ca['harm'], cb['rescue'] - cb['harm']
            differ = to_decline = 0
            dec_a = dec_b = 0
            for run, (passed, term, outs) in pa['per_run'].items():
                other = pb['per_run'].get(run)
                ra = outs[j]
                rb = other[2][j] if other else None
                kind_a = ra[0] if isinstance(ra, tuple) else ra
                kind_b = rb[0] if isinstance(rb, tuple) else rb
                dec_a += kind_a == 'declined'
                dec_b += kind_b == 'declined'
                if other and rb != ra:
                    differ += 1
                    if kind_a in ('bought', 'filled') and kind_b == 'declined':
                        to_decline += 1
            ok = nb >= na and to_decline == 0 and dec_b <= dec_a
            if not ok:
                fails.append(f'race {race} {mode} {when}')
            print(f"race {race}, end path, {mode}, {when}: {a} harms {ca['harm']} rescues {ca['rescue']} net {na:+d} | "
                  f"{b} harms {cb['harm']} rescues {cb['rescue']} net {nb:+d} | excluded {cb.get('excluded', 0)} | endings differ {differ}; "
                  f"order to decline {to_decline}; declines {dec_a} -> {dec_b} -> {'pass' if ok else 'FAIL'}")
    da, db = (pickle.load(open(os.path.join(work, f'decline_replay{race}_{arm}.pkl'), 'rb')) for arm in (a, b))
    for j, when in enumerate(('at the run\'s steps', 'with 20 left')):
        ca, cb = da['counts'][j], db['counts'][j]
        na, nb = ca['rescue'] - ca['harm'], cb['rescue'] - cb['harm']
        ok = nb >= na
        if not ok:
            fails.append(f'race {race} decline {when}')
        print(f"race {race}, decline path, {when}: {a} harms {ca['harm']} rescues {ca['rescue']} net {na:+d} | "
              f"{b} harms {cb['harm']} rescues {cb['rescue']} net {nb:+d} | excluded {cb.get('excluded', 0)} -> {'pass' if ok else 'FAIL'}")
print('result:', 'every replay bar passes' if not fails else 'FAIL: ' + '; '.join(fails))
sys.exit(0 if not fails else 1)
