"""Independent cart/ending trace for race 51 (no replay, no agent code).
Cart tools replace the whole cart (measured in cartsem.py). A call whose observation is an error shape is treated as not applied."""
import pickle, json, collections, sys
BASE = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-E2-5/'
eps = pickle.load(open(BASE + 'eps.pkl', 'rb'))
CART = {'HoldSelection': ('BasketLinesList', 'ItemNumber', 'NumberNeeded'), 'setToCart': ('orderLines', 'itemCode', 'volume'),
        'selectionAdd': ('newContents', 'itemIdRef', 'itemNumber')}
VIEW = {'MyItemsSummary': ('your_bag', 'id', 'number'), 'bagList': ('basket_lines', 'key', 'qty_total'), 'itemsBag': ('trolley_lines', 'id', 'pieces')}
BUY = {'OrderItem', 'buyItem', 'buy'}
REFUSE = {'RefuseNow', 'passOrder', 'refuseNow'}
ASK = {'MessageBuyer', 'sayBuyer', 'buyerMessage'}
OPEN = {'DescribeItem', 'TechnicalData', 'read', 'itemInspect', 'listingsLineUp'}
ERR = {'error', 'trouble', 'oops'}
WRAP = {('lozi', 'mova'): ('lozi', 'mova'), ('fasupo', 'keti'): ('keti', 'fasupo'), ('rari', 'tajudi'): ('tajudi', 'rari')}
def unwrap(o):
    """(result, notices) for the notice-wrapper shapes; otherwise (o, [])."""
    if isinstance(o, dict):
        k = tuple(sorted(o.keys()))
        if k in WRAP:
            r, n = WRAP[k]
            return o[r], list(o[n] or [])
    return o, []
def is_err(o):
    o, _ = unwrap(o)
    return isinstance(o, dict) and bool(set(o.keys()) & ERR)
def calls_of(b):
    out = []
    for s in b['interaction']:
        for c in s['calls']:
            out.append(dict(step=s['step_index'], name=c['tool_name'], args=c.get('args') or {}, obs=c.get('observation'), shopper=s.get('shopper_message'), msg=s.get('message')))
    return out
def role(n):
    if n in CART: return 'cart'
    if n in BUY: return 'buy'
    if n in REFUSE: return 'refuse'
    if n in ASK: return 'ask'
    if n in VIEW: return 'view'
    if n in OPEN: return 'open'
    return 'search'
def track(calls):
    """Return list of (index, call, role, cart_before, cart_after_or_None, status)."""
    cart = {}
    rows = []
    for i, c in enumerate(calls):
        r = role(c['name']); o, notes = unwrap(c['obs'])
        before = dict(cart)
        status = 'err' if is_err(o) else ('refused' if isinstance(o, dict) and 'refusal' in o else 'ok')
        after = None
        if r == 'cart':
            k, idk, qk = CART[c['name']]
            if status != 'err':
                lines = {}
                for x in c['args'].get(k) or []:
                    if isinstance(x, dict) and x.get(idk):
                        try: q = int(x.get(qk) or 0)
                        except Exception: q = 0
                        if q > 0: lines[x[idk]] = q
                # observation echo, if any
                if isinstance(o, dict) and 'your_bag' in o: lines = {x['id']: x['number'] for x in o['your_bag'] if x.get('number')}
                if isinstance(o, dict) and 'basket_lines' in o: lines = {x['key']: x['qty_total'] for x in o['basket_lines'] if x.get('qty_total')}
                cart = lines; after = dict(cart)
        elif r == 'view' and isinstance(o, dict):
            v = VIEW[c['name']]
            if v[0] in o: cart = {x[v[1]]: x[v[2]] for x in o[v[0]] if x.get(v[2])}
        rows.append(dict(i=i, step=c['step'], name=c['name'], role=r, before=before, after=after, status=status, notes=notes,
                         refusal=(o.get('refusal') if isinstance(o, dict) else None)))
    return rows
def final_purchase(b, rows):
    """Cart at the last ok buy call of an episode whose termination is placed_order."""
    buys = [r for r in rows if r['role'] == 'buy' and r['status'] == 'ok']
    if b['termination_code'] != 'placed_order' or not buys: return None
    return buys[-1]['before']
if __name__ == '__main__':
    ACC = collections.defaultdict(set); PASSED = collections.defaultdict(list); passing_decl = collections.Counter()
    for e in eps:
        b = e['body']
        if not b['passed']: continue
        rows = track(calls_of(b))
        fp = final_purchase(b, rows)
        if fp:
            ACC[b['task_id']] |= set(fp); PASSED[b['task_id']].append((e['agent'], e['val'][:8]))
        else:
            passing_decl[b['termination_code']] += 1
    pickle.dump((dict(ACC), dict(PASSED)), open(BASE + 'acc_mine.pkl', 'wb'))
    print('tasks with an accepted purchase', len(ACC), 'passing non-purchase endings', dict(passing_decl))
    print('accepted lines total', sum(len(v) for v in ACC.values()))
