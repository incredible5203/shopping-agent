"""Rebuild g1_race_measures.load() runs from the cache (same logic), plus extra fields for verification."""
import sys, pickle
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/mirror/forks/fork_2/analysis/tools')
import g1_race_measures as G
def load(race):
    raw = pickle.load(open(f'/tmp/claude-1001/s/316611170844/scratchpad/v16wf/judge-verify/cache/r{race}.pkl', 'rb'))
    runs = []
    for b in raw:
        msgs, carts, ends = [], [], []
        cart = {}
        for si, step in enumerate(b['steps']):
            for ci, (t, a, o) in enumerate(step['calls']):
                call = {'tool_name': t, 'args': a, 'observation': o}
                got = G.cart_of(call)
                if got is not None:
                    if '_update' in got:
                        i, q = got['_update']
                        cart = dict(cart, **{i: q})
                    else:
                        cart = got
                    carts.append((si, ci, frozenset((i, q) for i, q in cart.items() if q > 0)))
                role = G.role_of(call)
                if role in ('buy', 'refuse'):
                    ends.append((si, ci, role, G.has_note(o)))
            if step['sm']:
                text = ' '.join(str(v) for (t, a, o) in step['calls'] for v in (a or {}).values() if isinstance(v, str))
                msgs.append({'pos': (si, 0), 'text': text, 'reply': str(step['sm'])})
        runs.append({'agent': b['agent'], 'task': b['task'], 'world': b['world'], 'validator': b['val'], 'passed': b['passed'],
                     'category': b['cat'], 'term': b['term'], 'steps': b['nsteps'], 'msgs': msgs, 'carts': carts, 'ends': ends,
                     '_raw': b})
    return runs
