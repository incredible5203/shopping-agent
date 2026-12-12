"""Reconstruct the cart at the placing buy call of every placed order in races 49-51 (store semantics measured in
semantics.py/partial_adds.py). Saves orders.pkl: list of dicts (race, group, agent, task, validator, passed, cat,
cart{pid:qty}, cart_source, total, viewed_after_last_mutation)."""
import collections, pickle, json, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/scripts')
from semantics_lib import req_lines, lines_of
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/eps2.pkl', 'rb'))
SET_TOOLS = {'StashItem', 'stashToCart', 'set_selection', 'selectionAdd', 'setToCart', 'HoldSelection'}
PRICE_IN_VIEW = {'BagList': 'price', 'ItemsBag': 'cost_amount', 'summaryBag': 'charge_cents', 'listBag': 'unit_charge',
                 'bagItems': 'fee', 'my_items_summary': 'price', 'bagList': 'price_cents', 'itemsBag': 'charge_amount',
                 'MyItemsSummary': 'list_price', 'HoldSelection': 'list_price'}
def is_err(s):
    o = s.get('obs')
    return bool(s.get('err')) or (isinstance(o, dict) and any(k in o for k in ('error', 'call_failure', 'issue_text', 'problem_text', 'trouble', 'oops')))
orders = []
chk = collections.Counter()
for e in eps:
    if e.get('missing') or e['term'] != 'placed_order':
        continue
    cart = {}; src = None; prices = {}
    total_view = None; viewed = False
    buys = [k for k, s in enumerate(e['steps']) if s['role'] == 'buy']
    if not buys:
        chk['placed_without_buy_call'] += 1; continue
    last = buys[-1]
    ls = e['steps'][last]
    chk['last_buy_shape=' + ls['shape']] += 1
    if is_err(ls): chk['last_buy_error'] += 1
    for k, s in enumerate(e['steps'][:last]):
        if s['role'] == 'cartview':
            v = lines_of(s['obs'])
            if v is not None and '__single__' not in v:
                cart = {p: q for p, q in v.items() if q}; src = 'view'; viewed = True
                pk = PRICE_IN_VIEW[s['tool']]
                for x in next(vv for vv in s['obs'].values() if isinstance(vv, list)):
                    pid = next((y for y in x.values() if isinstance(y, str) and y.startswith('p-')), None)
                    if pid and pk in x: prices[pid] = x[pk]
                total_view = sum(prices.get(p, 0) * q for p, q in cart.items())
            continue
        if s['role'] != 'cart' or is_err(s):
            continue
        viewed = False
        req = req_lines(s['tool'], s['args'])
        echo = lines_of(s['obs'])
        if s['tool'] in SET_TOOLS:
            if echo is not None and '__single__' not in echo:
                cart = {p: q for p, q in echo.items() if q}; src = 'echo'
                if s['tool'] == 'HoldSelection':
                    for x in s['obs']['your_bag']:
                        prices[x['id']] = x['list_price']
            else:
                cart = {p: q for p, q, _ in req if p and q}; src = 'command'
        else:
            if echo is not None and '__single__' in echo:
                pid, got = echo['__single__']
                if got: cart[pid] = got
                else: cart.pop(pid, None)
                src = 'echo'
    for k, s in enumerate(e['steps'][:last]):
        if s['role'] in ('search', 'view'):
            pass
    # prices from product records seen (latest), as fallback
    allp = {p: d.get('price') for p, d in e['prod'].items()}
    tot = None
    if cart and all((p in prices) or (allp.get(p) is not None) for p in cart):
        tot = sum((prices.get(p) if p in prices else allp[p]) * q for p, q in cart.items())
    orders.append({'race': e['race'], 'group': e['group'], 'agent': e['agent'], 'task': e['task'], 'family': e['family'],
                   'validator': e['validator'], 'vgroup': e['vgroup'], 'passed': e['passed'], 'cat': e['cat'],
                   'cart': cart, 'src': src, 'total': tot, 'viewed_after_last_mutation': viewed,
                   'cats': {p: e['prod'].get(p, {}).get('cat') for p in cart}, 'eid': e['eid'], 'nsteps': e['nsteps']})
print(dict(chk))
pickle.dump(orders, open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/orders.pkl', 'wb'))
c = collections.Counter((o['race'], o['group']) for o in orders)
print(sorted(c.items()))
c2 = collections.Counter((o['race'], o['group'], o['src']) for o in orders)
print(sorted(c2.items()))
print('empty carts at placing buy:', collections.Counter((o['race'], o['group']) for o in orders if not o['cart']))
