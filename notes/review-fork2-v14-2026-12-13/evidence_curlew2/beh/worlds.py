import sys; sys.path.insert(0, "/tmp/claude-1001/s/316611170844/scratchpad/cw/beh")
"""Per world (family): runs, pass rate, pacing share of replies, held-back properties heard per run, per agent.
Usage: python3 -I -B worlds.py RUNS.pkl [...]"""
import collections
from common import *
for path in sys.argv[1:]:
    runs, by_task, vocab, spread, held, shape, accepted = prepare(path)
    print('==', path)
    fams = sorted({r['family'] for r in runs})
    for f in fams:
        ft = {r['task'] for r in runs if r['family'] == f}
        print(f'  world {f}: tasks {len(ft)} ({collections.Counter(shape[t] for t in ft)})')
        for a in AG:
            g = [r for r in runs if r['agent'] == a and r['family'] == f]
            cls = collections.Counter(c for r in g for c in r['classes']); n = sum(cls.values())
            print(f'     {a:8s} runs {len(g):3d} passed {sum(r["passed"] for r in g):3d} ({sum(r["passed"] for r in g) / len(g):.0%}); pacing {cls["pacing"] / n:.0%}, confused {cls["confused"] / n:.0%}, requirement {cls["requirement"] / n:.0%}; held heard/run {sum(len(held[r["task"]] & r["heard"]) for r in g) / len(g):.2f}; declines {sum(not r["placed"] for r in g)}')
