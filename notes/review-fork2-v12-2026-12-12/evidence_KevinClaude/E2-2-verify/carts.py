import json, collections
def unwrap(o):
    if isinstance(o, dict) and len(o) == 2 and set(o) != {'observation', 'refusal'}:
        vs = list(o.values())
        for i in (0, 1):
            if isinstance(vs[i], list) and vs[i] and all(isinstance(x, str) for x in vs[i]) and isinstance(vs[1 - i], dict):
                return vs[1 - i]
    return o
def lines_in_args(a):
    out = {}
    def walk(x):
        if isinstance(x, dict):
            ids = [y for y in x.values() if isinstance(y, str) and y.startswith('p-')]
            qs = [y for k, y in x.items() if isinstance(y, int) and not isinstance(y, bool)]
            if ids:
                out[ids[0]] = qs[0] if qs else 1
            else:
                for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    walk(a)
    return out
def lines_in_view(o):
    o = unwrap(o)
    if not isinstance(o, dict):
        return None
    for k, v in o.items():
        if isinstance(v, list) and (not v or isinstance(v[0], dict)):
            if not v:
                return {}
            res = {}
            for x in v:
                i = x.get('id') or x.get('key') or next((y for y in x.values() if isinstance(y, str) and y.startswith('p-')), None)
                q = next((x[k2] for k2 in ('number', 'qty_total', 'pieces', 'qty', 'quantity', 'units', 'count') if k2 in x), 1)
                if i: res[i] = q
            return res
    return None
def refused(o):
    o = unwrap(o)
    if isinstance(o, dict):
        if 'refusal' in o or 'error' in o: return True
        for k in ('applied', 'fine_flag', 'fine_result', 'success_flag', 'accepted', 'worked', 'was_applied'):
            if o.get(k) is False: return True
    if isinstance(o, str) and ('refus' in o.lower() or 'error' in o.lower()): return True
    return False

TOOLS = {
    49: dict(cart={'StashItem', 'stashToBasket', 'AddToCart'}, view={'BagList', 'ItemsBag', 'summaryBag'}, buy={'CheckoutNow', 'orderNow', 'BuySelection'}),
    50: dict(cart={'addToCart', 'set_selection', 'stashToCart'}, view={'bagItems', 'my_items_summary', 'listBag'}, buy={'finalizeOrder', 'finalize_order', 'finalizeNow'}),
    51: dict(cart={'HoldSelection', 'setToCart', 'selectionAdd'}, view={'MyItemsSummary', 'bagList', 'itemsBag'}, buy={'OrderItem', 'buyItem', 'buy'}),
}
QK = ('number', 'qty_total', 'pieces', 'qty', 'quantity', 'units', 'count', 'count_total', 'item_amount', 'amount_total', 'item_count')
def single_line(o):
    o = unwrap(o)
    if isinstance(o, dict):
        i = next((y for y in o.values() if isinstance(y, str) and y.startswith('p-')), None)
        q = next((o[k] for k in QK if k in o and isinstance(o[k], int)), None)
        if i and q is not None:
            return i, q
    return None
def has_list_arg(a):
    return any(isinstance(v, list) for v in a.values())
def final_cart(calls, race):
    T = TOOLS[race]
    bi = [i for i, c in enumerate(calls) if c['tool_name'] in T['buy']]
    if not bi:
        return None, None
    k = bi[-1]
    cart = {}
    for c in calls[:k]:
        t = c['tool_name']; o = c['observation']
        if t in T['cart']:
            if refused(o):
                continue
            v = lines_in_view(o)
            if v is not None:
                cart = dict(v); continue
            s = single_line(o)
            if s:
                cart[s[0]] = s[1]; continue
            la = lines_in_args(c['args'])
            if has_list_arg(c['args']):
                cart = dict(la)
            else:
                op = str(c['args'].get('OperationType', '')).lower()
                for i, q in la.items():
                    cart[i] = 0 if op in ('remove', 'delete', 'drop') else q
        elif t in T['view']:
            v = lines_in_view(o)
            if v is not None:
                cart = dict(v)
    return {i: q for i, q in cart.items() if q}, k
