"""Cart views (role table used as an oracle only) against the cart rebuilt from writes: the frozen reader against the
reader that also reads cart-emptying writes (endgame_cases.cart_of_fixed). Races 49-52."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge/mirror_new/forks/fork_2/analysis/tools')
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge/scripts')
import collections, glob, gzip, json
import g1_race_measures as G
import endgame_cases as EC
E, M = G.E, G.O.M
H = '/work/_tensor/oro/harvest'
RAWS = {49: f'{H}/race49-2026-12-10/raw', 50: f'{H}/race50-2026-12-11/raw', 51: f'{H}/race51-2026-12-12/raw', 52: f'{H}/race52-2026-12-13/raw2'}
for race, raw in RAWS.items():
    T = collections.Counter()
    for f in glob.glob(f'{raw}/feedback/*/*.json.gz'):
        b = json.load(gzip.open(f))['body']
        w = (b.get('family') or '')[:8]
        carts = {'frozen': {}, 'fixed': {}}
        for s in b['interaction']:
            for c in s['calls']:
                for name, rd in (('frozen', G.cart_of), ('fixed', EC.cart_of_fixed)):
                    got = rd(c)
                    if got is not None:
                        if '_update' in got:
                            i, q = got['_update']; carts[name] = dict(carts[name], **{i: q})
                        else:
                            carts[name] = got
                if E.ROLE.get(c.get('tool_name')) == 'cart_view':
                    o = E.unwrap(c.get('observation'))
                    view = M.cart_lines(o)
                    if view is None and isinstance(o, dict) and any(isinstance(v, list) and not v for v in o.values()):
                        view = []
                    if view is None:
                        continue
                    vv = {i: q for i, q in view if q > 0}
                    for name in carts:
                        T[(w, name, 'match' if {i: q for i, q in carts[name].items() if q > 0} == vv else 'MISMATCH')] += 1
    print(f'== race {race}:', ', '.join(f'{k[0]} {k[1]} {k[2]} {v}' for k, v in sorted(T.items()) if k[2] == 'MISMATCH' or True))
