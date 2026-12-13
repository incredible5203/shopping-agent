"""Part 1 summary over task_history.out: per task, correct rate in builds with D1 (pick_swap) vs without,
single-task runs and basket parts separately, and the swap events. A build has D1 when its source defines pick_swap.
Usage: python3 -I -B task_summary.py"""
import sys; sys.dont_write_bytecode = True
import collections, glob, hashlib, json, os, re, subprocess
OUT = '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/trade/out/'
FORK = '/work/_tensor/oro/private/oro/forks/fork_2'
has = {}
for f in glob.glob(FORK + '/agent_v*.py'):
    has[os.path.basename(f)[:-3]] = 'def pick_swap' in open(f).read()
has['sasu_v8'] = 'def pick_swap' in open(FORK + '/control/agent_v8.py').read()
# dev builds (agent.py at a hash not frozen): decide by whether any recorded run of that hash has a pick_swap event, else by run order
dev_d1 = {'0681895d': True, '0620bab4': True, '2f087ea7': True, '2fd1bea7': True, '828e42d8': True}
def d1(ver):
    if ver in has:
        return has[ver]
    h = ver.split(':')[-1]
    return dev_d1.get(h)
cur = None
stats = collections.defaultdict(lambda: collections.Counter())
lines = open(OUT + 'task_history.out').read().splitlines()
for l in lines:
    if l.startswith('====='):
        cur = l.split()[1]; continue
    run, ver, kind, line, verdict, swaps = [x.strip() for x in l.split('|')]
    k = d1(ver)
    grp = 'sasu_v8' if ver == 'sasu_v8' else ('D1' if k else 'noD1' if k is False else 'unknown-build')
    stats[(cur, kind, grp)][verdict] += 1
    if swaps and 'pick_swap' in swaps:
        stats[(cur, kind, grp)]['(pick_swap fired)'] += 1
print('has pick_swap by frozen version:', {k: v for k, v in sorted(has.items())})
for key in sorted(stats):
    c = stats[key]
    n = sum(v for k, v in c.items() if not k.startswith('('))
    print(key, 'n=%d' % n, 'correct=%d' % c['correct'], dict(c))
