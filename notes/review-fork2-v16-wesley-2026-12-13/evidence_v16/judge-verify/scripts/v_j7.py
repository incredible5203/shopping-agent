"""J7: (a) finishing tool names per race vs earlier races; (b) a role-free terminal-call rule vs the role table on every call."""
import sys, pickle, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/mirror/forks/fork_2/analysis/tools')
import g1_race_measures as G
seen_before = set()
for race in (49, 50, 51, 52):
    runs = pickle.load(open(f'/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/cache/r{race}.pkl', 'rb'))
    terms = collections.Counter(r['term'] for r in runs)
    last = collections.defaultdict(collections.Counter)  # world -> (term, tool, argkeys)
    for r in runs:
        calls = [c for s in r['steps'] for c in s['calls']]
        if not calls: continue
        t, a, o = calls[-1]
        last[r['world'][:8]][(r['term'], t)] += 1
    derived = {}
    for w, c in last.items():
        buy = {t for (term, t), n in c.items() if term == 'placed_order'}
        ref = {t for (term, t), n in c.items() if term == 'declined'}
        derived[w] = (buy, ref)
    names = set()
    for w, (b, f) in derived.items(): names |= b | f
    print(f'== race {race}: terms {dict(terms)}')
    for w in sorted(last): print(f'   {w} last-call (term, tool): {dict(last[w])}')
    print(f'   finishing names (derived): {sorted(names)}; seen in an earlier race: {sorted(names & seen_before)}')
    seen_before |= names
    # mode split: tools in both buy and refuse sets -> find arg key whose value separates
    modes = {}
    for w, (b, f) in derived.items():
        for t in b & f:
            vals = collections.defaultdict(collections.Counter)
            for r in runs:
                if r['world'][:8] != w: continue
                calls = [c for s in r['steps'] for c in s['calls']]
                tt, a, o = calls[-1]
                if tt == t and r['term'] in ('placed_order', 'declined'):
                    for k, v in (a or {}).items():
                        if isinstance(v, str) and len(v) < 20: vals[k][(r['term'], v)] += 1
            for k, cnt in vals.items():
                bv = {v for (term, v) in cnt if term == 'placed_order'}; rv = {v for (term, v) in cnt if term == 'declined'}
                if bv and rv and not (bv & rv):
                    modes[(w, t)] = (k, bv, rv)
            print(f'   mode tool {w} {t}: {modes.get((w, t))}')
    # compare derived roles with role table on every call
    agree = collections.Counter()
    for r in runs:
        w = r['world'][:8]; b, f = derived.get(w, (set(), set()))
        for s in r['steps']:
            for t, a, o in s['calls']:
                rt = G.role_of({'tool_name': t, 'args': a})
                rt = rt if rt in ('buy', 'refuse') else None
                if (w, t) in modes:
                    k, bv, rv = modes[(w, t)]
                    v = (a or {}).get(k)
                    rd = 'buy' if v in bv else 'refuse' if v in rv else None
                elif t in b and t not in f: rd = 'buy'
                elif t in f and t not in b: rd = 'refuse'
                else: rd = None
                agree['agree' if rd == rt else f'disagree table={rt} derived={rd} {w} {t} {(a or {})}'[:160]] += 1
    for k, n in sorted(agree.items(), key=lambda x: -x[1])[:12]: print('   ', k, n)
