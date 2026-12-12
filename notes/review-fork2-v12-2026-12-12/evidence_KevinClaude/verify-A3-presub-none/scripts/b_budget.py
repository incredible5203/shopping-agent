import collections, json, pickle, re, sys
D = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/out/eps_mine.pkl', 'rb'))
exec(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/scripts/cartlib.py').read())
MONEY = re.compile(r'(\d[\d,]*)\s*(?:usd-cents|cents)', re.I)
FULLSET = {'StashItem', 'selectionAdd'}
OBSSET = {'set_selection': ('selection', 'id', 'item_count'), 'stashToCart': ('basket_lines', 'catalog_product_id', 'amount_total'),
          'setToCart': ('basket_lines', 'key', 'qty_total'), 'HoldSelection': ('your_bag', 'id', 'number')}
def success_buy(s):
    return s['role'] == 'buy' and s['kind'] != 'refusal' and not s['err'] and isinstance(s['obs'], dict) and any(v is True for v in s['obs'].values())
res = collections.Counter(); rows_out = []
for e in D['rows']:
    cart = {}; price = {pid: v.get('price') for pid, v in e['listings'].items() if v.get('price') is not None}
    limit = None; limit_step = None; out = None
    for k, s in enumerate(e['steps']):
        for n in s['notes']:
            m = MONEY.search(n)
            if m:
                limit = float(m.group(1).replace(',', '')); limit_step = k
        t, o, a = s['tool'], s['obs'], s['args']
        if s['role'] == 'cartview' or t == 'HoldSelection':
            p = parse_view(t, o)
            if p:
                cart = {i: q for i, q, _ in p[0] if i and q}
                for i, q, pr in p[0]:
                    if i and pr is not None: price[i] = pr
                continue
        if s['role'] == 'cart' and isinstance(o, dict) and not s['err'] and not (len(o) == 1 and list(o)[0] in ('error', 'issue_text', 'call_failure', 'oops', 'trouble', 'problem_text')):
            if t in FULLSET:
                cart = {i: q for i, q in req_lines(t, a).items() if i and isinstance(q, (int, float)) and q > 0}
            elif t in OBSSET:
                lk, ik, qk = OBSSET[t]
                cart = {x.get(ik): x.get(qk) for x in (o.get(lk) or []) if isinstance(x, dict) and x.get(qk)}
            elif t == 'addToCart':
                pid, c = o.get('id'), o.get('count')
                if pid is not None:
                    if c: cart[pid] = c
                    else: cart.pop(pid, None)
            elif t == 'AddToCart':
                pid, c = o.get('pid_ref'), o.get('count_total')
                if pid is not None:
                    if c: cart[pid] = c
                    else: cart.pop(pid, None)
            elif t == 'stashToBasket':
                pid, c = o.get('id'), o.get('item_amount')
                if pid is not None:
                    if c: cart[pid] = c
                    else: cart.pop(pid, None)
        if success_buy(s) and limit is not None and limit_step is not None and limit_step <= k:
            unknown = [i for i in cart if price.get(i) is None]
            total = None if unknown or not cart else sum(q * price[i] for i, q in cart.items())
            out = (k, dict(cart), total, limit)
    if limit is not None:
        res[(e['race'], e['grp'], 'runs_with_budget_note')] += 1
        if e['term'] == 'placed_order':
            res[(e['race'], e['grp'], 'placed_after_note')] += 1
            if out is None:
                res[(e['race'], e['grp'], 'placed_but_no_success_buy_after_note')] += 1
            else:
                k, c, total, lim = out
                if total is None:
                    res[(e['race'], e['grp'], 'total_unknown')] += 1
                else:
                    res[(e['race'], e['grp'], 'total_known')] += 1
                    rows_out.append((e['race'], e['grp'], e['agent'], e['task'], lim, total, total / lim if lim else None, e['passed'], e['cat']))
                    if total > lim + 0.5:
                        res[(e['race'], e['grp'], 'OVER_LIMIT')] += 1
for k, v in sorted(res.items()): print(k, v)
ratios = [x[6] for x in rows_out if x[6] is not None]
print('known-total orders after a budget note:', len(rows_out), 'max ratio', max(ratios) if ratios else None, 'over 1:', sum(1 for x in ratios if x > 1.0001))
by = collections.Counter((x[0], x[7], x[8]) for x in rows_out)
print('outcomes of those orders:', dict(by))
