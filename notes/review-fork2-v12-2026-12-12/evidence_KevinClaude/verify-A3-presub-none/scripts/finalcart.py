import re
exec(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/scripts/cartlib.py').read())
FULLSET = {'StashItem', 'selectionAdd'}
OBSSET = {'set_selection': ('selection', 'id', 'item_count'), 'stashToCart': ('basket_lines', 'catalog_product_id', 'amount_total'),
          'setToCart': ('basket_lines', 'key', 'qty_total'), 'HoldSelection': ('your_bag', 'id', 'number')}
ERRKEYS = ('error', 'issue_text', 'call_failure', 'oops', 'trouble', 'problem_text')
def success_buy(s):
    return s['role'] == 'buy' and s['kind'] != 'refusal' and not s['err'] and isinstance(s['obs'], dict) and any(v is True for v in s['obs'].values())
def track(e):
    """Return (cart at the last successful buy or None, uncertain flag, list of carts at each successful buy)."""
    cart = {}; uncertain = False; buys = []
    for k, s in enumerate(e['steps']):
        t, o, a = s['tool'], s['obs'], s['args']
        if s['role'] == 'cartview' or t == 'HoldSelection':
            p = parse_view(t, o)
            if p:
                cart = {i: q for i, q, _ in p[0] if i and q}
                uncertain = False
                continue
        if s['role'] == 'cart':
            if not isinstance(o, dict) or s['err'] or (len(o) == 1 and list(o)[0] in ERRKEYS):
                continue
            if t in FULLSET:
                rq = req_lines(t, a)
                if any(not (isinstance(i, str) and re.fullmatch(r'p-[0-9a-f]{12}', i)) for i in rq):
                    uncertain = True
                cart = {i: q for i, q in rq.items() if i and isinstance(q, (int, float)) and q > 0}
            elif t in OBSSET:
                lk, ik, qk = OBSSET[t]
                cart = {x.get(ik): x.get(qk) for x in (o.get(lk) or []) if isinstance(x, dict) and x.get(qk)}
            elif t in ('addToCart', 'AddToCart', 'stashToBasket'):
                pid = o.get('id') or o.get('pid_ref'); c = o.get('count', o.get('count_total', o.get('item_amount')))
                if pid is not None:
                    if c: cart[pid] = c
                    else: cart.pop(pid, None)
        if success_buy(s):
            buys.append(dict(cart))
    return (buys[-1] if buys else None), uncertain, buys
