import sys, json, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/trade-verify/scripts')
import race_carts, race_load
for race in (50, 51, 52):
    runs = list(race_carts.runs(race))
    # limits from all agents
    limit = collections.defaultdict(int)
    for who, it, b in race_load.bodies(race, names=None):
        limit[b['task_id']] = max(limit[b['task_id']], len(b.get('interaction') or []))
    for who in ('train', 'sasu_v8'):
        g = [r for r in runs if r['who'] == who and r['ends']]
        left = [limit[r['task']] - (r['ends'][0][0] + 1) for r in g]
        bins = collections.Counter('0' if x <= 0 else '1-2' if x <= 2 else '3-5' if x <= 5 else '6' if x == 6 else '7-12' if x <= 12 else '13+' for x in left)
        print(f'race {race} {who}: runs with a finish {len(g)}; steps left after the first finishing call (limit = longest run of the task, all agents):',
              {k: bins.get(k, 0) for k in ('0', '1-2', '3-5', '6', '7-12', '13+')})
