"""J5: first finishing call: has_note vs refused (not ok_finish), and whether the run continued after it; all agents, races 49-52."""
import sys, pickle, collections, json
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/mirror/forks/fork_2/analysis/tools')
import g1_race_measures as G
E = G.E
for race in (49, 50, 51, 52):
    runs = pickle.load(open(f'/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/cache/r{race}.pkl', 'rb'))
    c = collections.Counter(); ex = {}
    allc = collections.Counter()
    for r in runs:
        first = None; n = 0
        flat = [(si, t, a, o) for si, s in enumerate(r['steps']) for (t, a, o) in s['calls']]
        for k, (si, t, a, o) in enumerate(flat):
            rl = G.role_of({'tool_name': t, 'args': a})
            if rl in ('buy', 'refuse'):
                note = G.has_note(o); ok = E.ok_finish(o)
                last = k == len(flat) - 1
                key = ('first' if first is None else 'later', rl, 'note' if note else 'no note', 'accepted' if ok else 'not accepted', 'last call' if last else 'continued')
                if first is None:
                    first = k; c[key] += 1
                    if key not in ex: ex[key] = json.dumps(o)[:160]
                allc[key[1:]] += 1
    print(f'== race {race}: first finishing calls')
    for k, n in sorted(c.items()): print('  ', k, n, ex.get(k, ''))
    print('   all finishing calls (role, note, accepted, last):')
    for k, n in sorted(allc.items()): print('     ', k, n)
