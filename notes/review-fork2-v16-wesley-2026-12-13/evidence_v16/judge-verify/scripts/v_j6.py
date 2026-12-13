"""J6: message steps' roles, calls per step, cart writes by role, ask calls without a reply; races 49-52."""
import sys, pickle, collections, json
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/mirror/forks/fork_2/analysis/tools')
import g1_race_measures as G
for race in (49, 50, 51, 52):
    runs = pickle.load(open(f'/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/cache/r{race}.pkl', 'rb'))
    c = collections.Counter()
    for r in runs:
        for si, s in enumerate(r['steps']):
            c[('calls per step', len(s['calls']))] += 1
            roles = tuple(G.role_of({'tool_name': t, 'args': a}) for t, a, o in s['calls'])
            if s['sm']: c[('message step roles', roles)] += 1
            for t, a, o in s['calls']:
                rl = G.role_of({'tool_name': t, 'args': a})
                if G.cart_of({'tool_name': t, 'args': a, 'observation': o}) is not None: c[('cart write read, role', rl)] += 1
                if rl == 'ask' and not s['sm']:
                    c[('ask without reply', r['world'][:8], json.dumps(o)[:60])] += 1
            if s.get('i') is not None and s['i'] != si + 1: c['step index mismatch'] += 1
        if r['nsteps'] != len(r['steps']): c['step_count mismatch'] += 1
    print(f'== race {race}')
    for k, n in sorted(c.items(), key=str): print('  ', k, n)
