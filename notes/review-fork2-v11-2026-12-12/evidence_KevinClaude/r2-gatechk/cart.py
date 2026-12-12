"""Own final-cart reconstruction for passed placed_order episodes (written independently of r2-replay/engine.py)."""
import pickle, collections, json, sys
BUY = {'CheckoutNow', 'BuySelection', 'orderNow', 'finalizeOrder', 'finalize_order', 'finalizeNow'}
VIEWKEY = {'BagList': ('selection_items', 'catalog_pid', 'item_amount'), 'ItemsBag': ('your_trolley', 'pid_ref', 'count_total'),
           'summaryBag': ('current_selection', 'id', 'item_amount'), 'listBag': ('basket_lines', 'catalog_product_id', 'amount_total'),
           'bagItems': ('basket_lines', 'id', 'count'), 'my_items_summary': ('selection', 'id', 'item_count')}
def strip_note(o):
    # world note wrapper: exactly two keys, one a list of strings, the other a dict
    if isinstance(o, dict) and len(o) == 2:
        a, b = list(o.values())
        if isinstance(a, list) and all(isinstance(x, str) for x in a) and isinstance(b, dict): return b
        if isinstance(b, list) and all(isinstance(x, str) for x in b) and isinstance(a, dict): return a
    return o
def apply(cart, tool, args, obs):
    """returns new cart (dict) or None if this call does not touch the cart"""
    o = strip_note(obs)
    if not isinstance(o, dict): return None
    if tool in VIEWKEY:
        k, ik, qk = VIEWKEY[tool]
        if isinstance(o.get(k), list): return {r[ik]: r[qk] for r in o[k]}
        return None
    c = dict(cart)
    if tool == 'StashItem':
        if o.get('worked') is True: return {r['ItemNumber']: r['LineNumber'] for r in args['Selection']}
        return None
    if tool == 'stashToBasket' and 'id' in o: c[o['id']] = o['item_amount']; return c
    if tool == 'AddToCart' and 'pid_ref' in o: c[o['pid_ref']] = o['count_total']; return c
    if tool == 'stashToCart' and isinstance(o.get('basket_lines'), list): return {r['catalog_product_id']: r['amount_total'] for r in o['basket_lines']}
    if tool == 'addToCart' and 'id' in o: c[o['id']] = o['count']; return c
    if tool == 'set_selection' and isinstance(o.get('selection'), list): return {r['id']: r['item_count'] for r in o['selection']}
    return None
def calls(b):
    return [(s['step_index'], c['tool_name'], c.get('args') or {}, c.get('observation')) for s in b['interaction'] for c in (s.get('calls') or [])]
def final_cart(b, check=None):
    cl = calls(b)
    last = max(i for i, x in enumerate(cl) if x[1] in BUY)
    cart = {}; mut = {}
    for i, (st, t, a, o) in enumerate(cl[:last]):
        if t in VIEWKEY and check is not None:
            v = apply(cart, t, a, o)
            if v is not None: check[({k: q for k, q in v.items() if q} == {k: q for k, q in mut.items() if q})] += 1
        n = apply(cart, t, a, o)
        if n is not None:
            cart = n
            if t not in VIEWKEY: mut = dict(n)
            else: mut = dict(n)
    return {k: q for k, q in cart.items() if q and q > 0}, cl[last][0], last
if __name__ == '__main__':
    out = {}
    for race in (49, 50):
        eps = pickle.load(open('eps%d.pkl' % race, 'rb'))
        chk = collections.Counter(); n = 0; lines = 0; uniq = set(); empty = 0
        for e in eps:
            b = e['body']
            if not (b['passed'] and b['termination_code'] == 'placed_order'): continue
            cart, step, last = final_cart(b, chk); n += 1
            if not cart: empty += 1
            lines += len(cart); uniq |= {(race, e['task'], l) for l in cart}
            out[e['eid']] = {'race': race, 'task': e['task'], 'agent': e['agent'], 'run': e['run'], 'cart': cart, 'step': step, 'lastidx': last}
        print(race, 'episodes', n, 'empty', empty, 'line instances', lines, 'unique (race,task,listing)', len(uniq), 'view==mutation-derived', dict(chk))
    pickle.dump(out, open('carts.pkl', 'wb'))
    print('total eps', len(out), 'lines', sum(len(v['cart']) for v in out.values()), 'uniq', len({(v['race'], v['task'], l) for v in out.values() for l in v['cart']}))
