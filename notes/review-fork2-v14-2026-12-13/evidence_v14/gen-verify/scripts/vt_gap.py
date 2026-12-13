"""Replay-fidelity gap: per world, share of placed orders where the agent's value_template() is None in the replay
state (feed() does not fill ep.searched), and with ep.searched set to the run's own record-bearing search args.
cwd = work/raceR. Usage: python3 -I vt_gap.py R"""
import sys
sys.dont_write_bytecode = True
import collections, pickle
from multiprocessing import Pool
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E
E.PATHS['v14'] = '/work/_tensor/oro/private/oro/forks/fork_2/agent.py'
R = int(sys.argv[1])
EPS = pickle.load(open(f'eps{R}.pkl', 'rb'))
V = None
def init():
    global V
    V = E.Version('v14')
def work(e):
    b = e['body']
    calls = E.calls_of(b); k = E.final_buy(calls)
    if k is None: return None
    ep, _ = V.loom(calls, 60); E.feed(ep, calls, k)
    a = E.safe(ep.value_template)
    good = []
    for c in calls[:k]:
        if c['role'] == 'search' and c['obs'] is not None:
            try:
                if ep.records_in(ep.unspelled(c['tool'], c['obs'])): good.append(dict(c['args']))
            except Exception: pass
    ep.searched = good[-8:]
    bb = E.safe(ep.value_template)
    return b['family'], a is None or isinstance(a, str), bb is None or isinstance(bb, str)
if __name__ == '__main__':
    todo = [e for e in EPS if e['body'] and e['body']['termination_code'] == 'placed_order']
    c = collections.defaultdict(collections.Counter)
    with Pool(15, initializer=init) as pool:
        for r in pool.imap_unordered(work, todo, chunksize=8):
            if r:
                c[r[0]]['orders'] += 1; c[r[0]]['None, replay as is'] += r[1]; c[r[0]]['None, with run search history'] += r[2]
    for f in sorted(c): print(R, f, dict(c[f]))
