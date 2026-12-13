"""All silent_hold fires (trace 'silent_search' events) in the race replay, including those field_silent.py labels
'silent' because the replay's empty search pages leave nothing to show. Per version, at the steps the run had and
with 20 steps left, split by passed/failed order. Run in a replay work directory: python3 -I field_fires.py RACE"""
import sys
sys.dont_write_bytecode = True
import collections, importlib.util
from multiprocessing import Pool
RACE = sys.argv[1]
V14 = '/work/_tensor/oro/private/oro/forks/fork_2/agent.py'
sys.argv = ['field_silent.py', RACE, 'v13', f'v14={V14}']
spec = importlib.util.spec_from_file_location('fs', '/work/_tensor/oro/private/oro/forks/fork_2/analysis/v14-candidates/field_silent.py')
fs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fs)
E = fs.E
VS = {}


def init():
    for v in ('v13', 'v14'):
        VS[v] = E.Version(v)


def fires(v, calls, k, cart, task, left):
    fs.V = VS[v]
    ep, store, items = fs.build(calls, k, cart, task, left)
    if not any(m for _, _, _, m in items):
        return ()
    n0 = len(ep.trace)
    txt = E.safe(ep.silent_hold)
    return tuple((t.get('line'), t.get('need'), bool(t.get('moved'))) for t in ep.trace[n0:] if t.get('kind') == 'silent_search')


def work(e):
    b = e['body']
    t = b['task_id']
    calls = E.calls_of(b)
    k = E.final_buy(calls)
    if k is None:
        return None
    cart = E.cart_at(calls, k)
    if not cart:
        return None
    left = fs.MAXS[t] - (calls[k]['step'] - 1)
    out = {}
    for v in ('v13', 'v14'):
        out[(v, 'own')] = fires(v, calls, k, cart, t, left)
        out[(v, '20')] = fires(v, calls, k, cart, t, 20)
    return b['passed'], t, e['agent'], e['run'], out


if __name__ == '__main__':
    todo = [e for e in fs.EPS if e['body'] and e['body']['termination_code'] == 'placed_order']
    c = collections.Counter()
    ex = collections.defaultdict(list)
    with Pool(14, initializer=init) as pool:
        for r in pool.imap_unordered(work, todo, chunksize=4):
            if r is None:
                continue
            passed, t, agent, run, out = r
            p = 'passed' if passed else 'failed'
            for (v, mode), f in out.items():
                if f:
                    c[(v, mode, p)] += 1
                    if mode == '20' and passed:
                        ex[v].append((t, agent, run, f))
    print(f'race {RACE}: orders with a silent_hold search (fires), by version / steps mode / order outcome')
    for k2 in sorted(c):
        print('   ', k2, c[k2])
    for v in ('v13', 'v14'):
        tasks = collections.Counter((x[0], x[3][0][1]) for x in ex[v])
        print(f'  {v} passed orders with a fire at 20 steps, by task and first need:', dict(tasks))
