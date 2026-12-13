"""Keys of fact blocks on one shelf in one task (all read listings across the task's orders), and the values of
colour-like and option keys. cwd = work/raceR. Usage: python3 -I shelfkeys.py R TASK SHELF LINE"""
import sys
sys.dont_write_bytecode = True
import collections, pickle
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
E.PATHS['v14'] = '/work/_tensor/oro/private/oro/forks/fork_2/agent.py'
R, TASK, SHELF, LINE = int(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
EPS = pickle.load(open(f'eps{R}.pkl', 'rb'))
V = E.Version('v14'); m = V.m
blocks = {}
for e in EPS:
    b = e['body']
    if not b or b['task_id'] != TASK: continue
    calls = E.calls_of(b)
    ep, _ = V.loom(calls, 60)
    E.feed(ep, calls, len(calls))
    for i, rec in ep.full.items():
        if E.section_of(ep, i) == SHELF:
            blk = m._fact_block(rec)
            if blk: blocks[i] = blk
    if len(blocks) > 80: break
kc = collections.Counter(k for blk in blocks.values() for k in blk)
print('listings', len(blocks), 'key counts', kc.most_common(40))
print('LINE block', blocks.get(LINE))
for i, blk in list(blocks.items())[:12]:
    print(i, {k: v for k, v in blk.items() if 'olo' in k.lower() or 'option' in k.lower()})
