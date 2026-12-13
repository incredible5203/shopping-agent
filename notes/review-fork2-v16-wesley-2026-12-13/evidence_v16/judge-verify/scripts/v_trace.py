"""Print late-step traces (cart writes, views, finishing calls, messages) for given race/agent/task."""
import sys, pickle, json
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/mirror/forks/fork_2/analysis/tools')
import g1_race_measures as G
E = G.E
race, agent = sys.argv[1], sys.argv[2]; tasks = sys.argv[3].split(',')
start = int(sys.argv[4]) if len(sys.argv) > 4 else 35
runs = pickle.load(open(f'/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/cache/r{race}.pkl', 'rb'))
limit = {}
for r in runs: limit[r['task']] = max(limit.get(r['task'], 0), r['nsteps'])
for r in runs:
    if r['agent'] != agent or not any(r['task'].startswith(t) for t in tasks): continue
    print(f"### {r['agent']} {r['task']} {r['world'][:8]} val {r['val']} passed {r['passed']} cat {r['cat']} term {r['term']} steps {r['nsteps']} limit {limit[r['task']]}")
    for si, s in enumerate(r['steps']):
        if si + 1 < start: continue
        for t, a, o in s['calls']:
            rl = G.role_of({'tool_name': t, 'args': a})
            rr = E.ROLE.get(t, rl)
            print(f"  {si+1:>3} [{rl or rr}] {t} {json.dumps(a)[:160]} -> {json.dumps(o)[:260]}")
        if s['sm']: print(f"      shopper: {str(s['sm'])[:200]}")
