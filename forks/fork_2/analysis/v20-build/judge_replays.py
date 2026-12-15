"""v20 judge (plan section 3, offline items 5 and 6): the race replays against their pre-registered bars.

End path (finish_replay.py, both modes), for A and B, in every race at both step counts:
  1. net at least v19's;
  2. no run whose ending is an order (bought or filled) under v19 ends declined under v20;
  3. declined endings not above v19's.
Decline path (decline_replay.py): net at least v19's in every race at both step counts.

v19's figures are the e-trial's v19 arm (../v20-prep/e-trial/out/, pickles in the work directories).
Usage (repository root):  python3 -I -B forks/fork_2/analysis/v20-build/judge_replays.py WORKROOT
"""
import os
import pickle
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
V19 = os.path.join(HERE, '..', 'v20-prep', 'e-trial', 'out')
V20 = os.path.join(HERE, 'out', 'replays')
work = sys.argv[1]
fails = []


def nets(path):
    return [tuple(map(int, m)) for m in re.findall(r'harms (\d+), rescues (\d+), net ([+-]?\d+)', open(path).read())[:2]]


for r in (49, 50, 51, 52, 53):
    for mode, name in (('end path, cart items', 'finish_replay{r}_{a}{t}'), ('end path, task items', 'finish_replay{r}_{a}{t}'), ('decline path', 'decline_replay{r}_{a}')):
        t = '_task' if 'task' in mode else ''
        a = nets(os.path.join(V19, name.format(r=r, a='v19', t=t) + '.out'))
        b = nets(os.path.join(V20, name.format(r=r, a='v20', t=t) + '.out'))
        line = f'race {r}, {mode}'
        for j, label in enumerate(('at the steps', 'with 20 left')):
            line += f' | {label}: v19 {a[j][0]}/{a[j][1]}/{a[j][2]:+d}, v20 {b[j][0]}/{b[j][1]}/{b[j][2]:+d}'
            if b[j][2] < a[j][2]:
                fails.append(f'race {r} {mode} {label}: net below v19')
        if mode.startswith('end path'):
            pa = pickle.load(open(os.path.join(work, f'replay{r}', name.format(r=r, a='v19', t=t) + '.pkl'), 'rb'))
            pb = pickle.load(open(os.path.join(work, f'replay{r}', name.format(r=r, a='v20', t=t) + '.pkl'), 'rb'))
            for j, label in enumerate(('at the steps', 'with 20 left')):
                turned = [run for run, (_, _, outs) in pa['per_run'].items()
                          if outs[j][0] in ('bought', 'filled') and pb['per_run'].get(run, (0, 0, [('?',)] * 2))[2][j][0] == 'declined']
                da = sum(1 for _, _, outs in pa['per_run'].values() if outs[j][0] == 'declined')
                db = sum(1 for _, _, outs in pb['per_run'].values() if outs[j][0] == 'declined')
                line += f' | {label}: order -> decline {len(turned)}, declined {da} -> {db}'
                if turned:
                    fails.append(f'race {r} {mode} {label}: {len(turned)} orders turned into declines, e.g. {turned[:3]}')
                if db > da:
                    fails.append(f'race {r} {mode} {label}: declines above v19')
        print(line)
print('result:', 'every bar passes' if not fails else 'BARS FAIL: ' + '; '.join(fails))
