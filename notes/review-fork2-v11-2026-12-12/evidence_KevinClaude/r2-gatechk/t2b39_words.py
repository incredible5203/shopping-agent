import sys; sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-gatechk')
import pickle, json, rp, cart as CT
eps = pickle.load(open('eps50.pkl', 'rb')); C = pickle.load(open('carts.pkl', 'rb'))
T = 't-2b39ddf3c1'; ACC = ['p-2db2f439d7b2', 'p-9efd67343fbf', 'p-42e9025428f4', 'p-9e0f7a92b278']
W = ['closure: buckle', 'closure: buckle closure', 'buckle closure: yes', 'closure type: buckle', 'fastening: buckle', 'buckle: yes', 'style: buckle']
g = {(e['agent'], e['run']): e for e in eps if e['task'] == T}
def cb(calls, upto):
    cart = {}
    for st, t, a, o in calls[:upto]:
        n = CT.apply(cart, t, a, o)
        if n is not None: cart = n
    return {k: q for k, q in cart.items() if q}
states = []
e = g[('train', 1)]; calls = rp.ep_calls(e['body']); upto = max(k for k, c in enumerate(calls) if c[0] <= 32) + 1
states.append(('train run1@32', calls, upto, cb(calls, upto)))
for key in (('sasu_v8', 0), ('StaffOnly', 1)):
    e = g[key]; calls = rp.ep_calls(e['body']); c = C[e['eid']]
    states.append(('%s run%d final' % key, calls, c['lastidx'], c['cart']))
for tag, calls, upto, cart in states:
    for w in W:
        row = {}
        for v in ('v0', 'v8', 'v11'):
            ep, _ = rp.make(v, calls, upto, [("women's flats and heels", "Women's Flats and Heels", 1, [w])])
            rp.put_cart(ep, cart, calls[upto - 1][0])
            row[v] = tuple(a[2:6] for a in ACC if a in ep.full and ep.buyable(a) and ep.price_of(a) is not None and rp.safe(ep.ruled_out, a, 1))
        print(tag, '|', repr(w), '| ruled:', row)
