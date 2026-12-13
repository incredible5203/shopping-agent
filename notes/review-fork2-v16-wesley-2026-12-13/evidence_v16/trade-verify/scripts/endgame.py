"""Own E-1..E-3 per race (train vs sasu_v8 vs field), from my cart reconstruction, with run lists and task-level counts.
E-1 no final order; E-2 first finishing call carried a store note and was on the last step of the task's limit
(limit = longest run of the task in the race); E-3 cart states A,B,A among writes in the 8 steps before the first finish."""
import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/trade-verify/scripts')
import race_carts, race_load
for race in (50, 51, 52):
    runs = []
    for who, it, b in race_load.bodies(race, names=None):
        r = race_carts.reconstruct(b)
        r.update(who=who, task=b['task_id'], val=(it.get('validator_hotkey') or '')[:6], term=b.get('termination_code'),
                 n=len(b.get('interaction') or []), passed=bool(b.get('passed')), cat=b.get('failure_category'))
        runs.append(r)
    limit = collections.defaultdict(int)
    for r in runs: limit[r['task']] = max(limit[r['task']], r['n'])
    def eg(r):
        e1 = r['term'] == 'no_final_order'
        f = r['ends'][0] if r['ends'] else None
        e2 = bool(f and f[2] and limit[r['task']] - (f[0] + 1) <= 0)
        e3 = False
        if f:
            st = [frozenset(a.items()) for si, n, b, a in r['writes'] if si < f[0] and si >= f[0] - 8]
            e3 = any(st[i] == st[i + 2] and st[i] != st[i + 1] for i in range(len(st) - 2))
        return e1, e2, e3
    print(f'== race {race}')
    for who in ('train', 'sasu_v8', 'field'):
        g = [r for r in runs if (r['who'] == who if who != 'field' else r['who'] not in ('train', 'sasu_v8'))]
        e = [eg(r) for r in g]
        tasks = [len({r['task'] for r, v in zip(g, e) if v[k]}) for k in range(3)]
        print(f'  {who}: runs {len(g)} E-1 {sum(v[0] for v in e)} E-2 {sum(v[1] for v in e)} E-3 {sum(v[2] for v in e)} | distinct tasks E-1 {tasks[0]} E-2 {tasks[1]} E-3 {tasks[2]}')
        if who != 'field':
            for r, v in zip(g, e):
                if any(v): print('     ', r['task'], r['val'], 'n', r['n'], 'limit', limit[r['task']], 'term', r['term'], 'cat', r['cat'], 'E', v, 'ends', r['ends'][:3])
