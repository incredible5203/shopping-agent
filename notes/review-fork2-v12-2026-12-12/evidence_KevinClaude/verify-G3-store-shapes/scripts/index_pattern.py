"""Line-index-as-quantity: set-type cart calls whose quantities, in argument order, are exactly 1..n (n>=3), by race,
tool and group; whether the run later sets other counts for those items (a mend) and whether it bought the 1..n cart."""
import collections, pickle, json, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/scripts')
from semantics_lib import req_lines, lines_of
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/eps2.pkl', 'rb'))
SET_TOOLS = {'StashItem', 'stashToCart', 'set_selection', 'selectionAdd', 'setToCart', 'HoldSelection'}
orders = {o['eid']: o for o in pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/orders.pkl', 'rb'))}
out = collections.defaultdict(collections.Counter); ex = []
calls_n = collections.Counter()
for e in eps:
    if e.get('missing'): continue
    idx_calls = []
    multi = 0
    for k, s in enumerate(e['steps']):
        if s['tool'] in SET_TOOLS:
            req = [(p, q) for p, q, _ in req_lines(s['tool'], s['args']) if p]
            if len(req) >= 3:
                multi += 1
                calls_n[(e['race'], s['tool'], e['group'])] += 1
                if [q for _, q in req] == list(range(1, len(req) + 1)):
                    idx_calls.append((k, req))
    if not idx_calls: continue
    c = out[(e['race'], e['group'])]
    c['runs_with_1..n_call'] += 1
    c['1..n_calls'] += len(idx_calls)
    o = orders.get(e['eid'])
    if o is not None:
        last_k, last_req = idx_calls[-1]
        bought_idx = all(o['cart'].get(p) == q for p, q in last_req) and len(o['cart']) == len(last_req)
        if bought_idx:
            # did the run ever set other counts for these items?
            other = False
            for s in e['steps']:
                if s['tool'] in SET_TOOLS:
                    for p, q, _ in req_lines(s['tool'], s['args']):
                        if p in dict(last_req) and q and q != dict(last_req)[p]:
                            other = True
            c['BOUGHT_1..n_cart'] += 1
            c['BOUGHT_1..n_cart_after_setting_other_counts'] += other
            c['BOUGHT_1..n_cart_passed'] += e['passed']
            ex.append((e['race'], e['group'], e['agent'], e['task'], e['cat'], e['passed'], 'other_counts_set_before' if other else '', e['nsteps']))
        else:
            c['placed_other_cart'] += 1
    else:
        c['no_order(term=%s)' % e['term']] += 1
for k in sorted(out):
    print(k, dict(out[k]))
print('multi-line (>=3) set calls by race/tool/group:')
for k, v in sorted(calls_n.items()):
    print('  ', k, v)
print('bought 1..n carts (non-field first):')
for x in sorted(ex, key=lambda x: (x[1] == 'field', x)):
    if x[1] != 'field' or x[6]:
        print('  ', x)
