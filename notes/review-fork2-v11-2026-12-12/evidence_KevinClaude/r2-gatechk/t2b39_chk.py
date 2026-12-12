import sys; sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-gatechk')
import pickle, json, rp, cart as CT
eps = pickle.load(open('eps50.pkl', 'rb')); C = pickle.load(open('carts.pkl', 'rb'))
T = 't-2b39ddf3c1'; ACC = ['p-2db2f439d7b2', 'p-9efd67343fbf', 'p-42e9025428f4', 'p-9e0f7a92b278']
NEED = sys.argv[1] if len(sys.argv) > 1 else 'closure: buckle'
def cart_before(calls, upto):
    cart = {}
    for st, t, a, o in calls[:upto]:
        n = CT.apply(cart, t, a, o)
        if n is not None: cart = n
    return {k: q for k, q in cart.items() if q}
def run(tag, e, upto, cart):
    calls = rp.ep_calls(e['body'])
    for v in ('v0', 'v8', 'v11'):
        ep, ck = rp.make(v, calls, upto, [("women's flats and heels", "Women's Flats and Heels", 1, [NEED])])
        rp.put_cart(ep, cart, calls[upto - 1][0])
        ro = {a: (rp.safe(ep.ruled_out, a, 1) or '') if a in ep.full else '-unread-' for a in ACC}
        tw = rp.safe(ep.twin_keys, 1, NEED.split(':')[0]) if v != 'v0' else '-'
        lp = {l: rp.safe(ep.line_proven, l, 1) for l in cart} if v != 'v0' else '-'
        pb = rp.safe(ep.proven_basket) if v != 'v0' else '-'
        print(tag, v, 'catkey', rp.safe(ep.category_key), 'cart', cart, 'sound', rp.safe(ep.cart_sound), 'ruled_lines(read)', rp.safe(ep.ruled_lines, None, True))
        print('    ruled_out', json.dumps(ro), '| twin_keys', sorted(tw) if isinstance(tw, set) else tw, '| line_proven', lp, '| proven_basket', pb)
g = [e for e in eps if e['task'] == T]
for run_i, upto_step in ((1, 32), (0, 35)):
    e = [x for x in g if x['agent'] == 'train' and x['run'] == run_i][0]
    calls = rp.ep_calls(e['body'])
    upto = max(k for k, c in enumerate(calls) if c[0] <= upto_step) + 1
    run('train run%d @%d' % (run_i, upto_step), e, upto, cart_before(calls, upto))
for e in sorted(g, key=lambda x: (x['agent'], x['run'])):
    if e['eid'] not in C: continue
    c = C[e['eid']]
    run('%s run%d final' % (e['agent'], e['run']), e, c['lastidx'], c['cart'])
