import json, re, pickle, collections, sys
PID = re.compile(r'^p-[0-9a-f]{12}$')
VIEW = {'BagList', 'ItemsBag', 'summaryBag', 'listBag', 'bagItems', 'my_items_summary', 'bagList', 'itemsBag', 'MyItemsSummary'}
WHOLE = {'StashItem', 'stashToCart', 'set_selection', 'selectionAdd', 'setToCart', 'HoldSelection'}
INCR = {'AddToCart', 'stashToBasket', 'addToCart'}
PLACE = {'CheckoutNow', 'BuySelection', 'orderNow', 'PassOrder', 'finalizeOrder', 'finalize_order', 'finalizeNow', 'buy', 'buyItem', 'OrderItem'}
QTY = ('count_total', 'item_amount', 'amount_total', 'item_count', 'pieces', 'qty_total', 'number', 'count',
       'LineNumber', 'lineNumber', 'itemNumber', 'NumberNeeded', 'volume', 'Volume', 'itemQty', 'howManyTotal')

def lines_in(o):
    """Find the first list of dicts each carrying a product id; return {pid: qty}."""
    if isinstance(o, list) and o and all(isinstance(x, dict) for x in o):
        out = {}
        ok = False
        for x in o:
            pid = next((v for v in x.values() if isinstance(v, str) and PID.match(v)), None)
            if pid is None:
                continue
            ok = True
            q = next((x[k] for k in QTY if isinstance(x.get(k), (int, float)) and not isinstance(x.get(k), bool)), 1)
            out[pid] = q
        if ok:
            return out
    if isinstance(o, dict):
        for v in o.values():
            r = lines_in(v)
            if r is not None:
                return r
    if isinstance(o, list):
        for v in o:
            if isinstance(v, (dict, list)):
                r = lines_in(v)
                if r is not None:
                    return r
    return None

def order_of(run):
    cart = {}
    placed = None
    for s in run['steps']:
        for name, args, obs in s['calls']:
            if name in VIEW:
                r = lines_in(obs)
                if r is not None:
                    cart = dict(r)
                elif isinstance(obs, dict) and not any(isinstance(v, (list, dict)) and v for v in obs.values()):
                    pass
            elif name in WHOLE:
                r = lines_in(obs)
                if r is None:
                    r = lines_in(args)
                if r is not None:
                    cart = dict(r)
            elif name in INCR:
                pid = next((v for v in (args or {}).values() if isinstance(v, str) and PID.match(v)), None)
                if pid is None and isinstance(obs, dict):
                    pid = next((v for v in obs.values() if isinstance(v, str) and PID.match(v)), None)
                q = None
                if isinstance(obs, dict):
                    q = next((obs[k] for k in ('count_total', 'item_amount', 'count') if isinstance(obs.get(k), (int, float))), None)
                if q is None:
                    q = next((args[k] for k in ('Volume', 'itemQty', 'howManyTotal') if isinstance((args or {}).get(k), (int, float))), 1)
                    if str((args or {}).get('OperationType', '')).lower().startswith('rem'):
                        q = 0
                if pid:
                    cart[pid] = q
            elif name in PLACE:
                placed = {p: q for p, q in cart.items() if q and q > 0}
    return placed

if __name__ == '__main__':
    for n in (49, 50, 51):
        runs = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/f4-verify/data/r{n}.pkl', 'rb'))
        bad = 0
        for r in runs:
            o = order_of(r)
            r['order'] = o
            if r['term'] == 'placed_order' and not o:
                bad += 1
        pickle.dump([{k: v for k, v in r.items()} for r in runs], open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/f4-verify/data/r{n}o.pkl', 'wb'))
        print(n, 'placed without reconstructed lines', bad, 'of', sum(r['term'] == 'placed_order' for r in runs))
