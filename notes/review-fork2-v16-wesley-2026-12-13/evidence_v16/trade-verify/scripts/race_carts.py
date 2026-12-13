"""Independent cart reconstruction for train and sasu_v8 in races 50-52 (read-only on the harvest).
Per run: ordered cart writes with resulting cart, finishing calls (buy/refuse + note), prices seen, views check."""
import sys, json, re, collections
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/trade-verify/scripts')
import race_load
WHOLE = {'stashToCart', 'set_selection', 'selectionAdd', 'HoldSelection', 'setToCart', 'HoldToBasket', 'hold_item'}
INCR = {'addToCart', 'stash_to_basket'}
VIEW = {'listBag', 'my_items_summary', 'bagItems', 'itemsBag', 'MyItemsSummary', 'bagList', 'SummaryMyItems', 'summary_my_items'}
BUY = {'finalizeNow', 'finalize_order', 'finalizeOrder', 'buy', 'OrderItem', 'buyItem', 'order_item'}
REFUSE = {'orderStandDown', 'refuse', 'abstainOrder', 'refuseNow', 'RefuseNow', 'passOrder', 'pass_request'}
PID = re.compile(r'p-[0-9a-f]{12}')
PRICE_KEYS = ('fee', 'price', 'list_price', 'charge_amount', 'item_amount', 'cost', 'unit_price', 'amount')

def finish_kind(c):
    n, a = c.get('tool_name'), c.get('args') or {}
    if n in BUY: return 'buy'
    if n in REFUSE: return 'refuse'
    if n == 'TaskWrapUp':
        return 'buy' if str(a.get('LookupUsing')).lower() == 'commit' else 'refuse'
    if n == 'order_end':
        return 'buy' if str(a.get('lookup_using')).lower() == 'checkout' else 'refuse'
    return None

def has_note(obs):
    return isinstance(obs, dict) and isinstance(obs.get('refusal'), list) and bool(obs['refusal'])

def lines_from_list(lst):
    out = {}
    for row in lst:
        if not isinstance(row, dict): continue
        ident = next((v for v in row.values() if isinstance(v, str) and PID.fullmatch(v.strip())), None)
        q = [v for k, v in row.items() if isinstance(v, int) and not isinstance(v, bool) and any(s in k.lower() for s in ('qty', 'count', 'number', 'amount', 'units', 'pieces', 'volume', 'needed', 'wanted', 'item_count', 'total'))
             and not any(s in k.lower() for s in ('fee', 'price', 'charge', 'cost'))]
        if ident:
            out[ident] = q[0] if q else 1
    return out

def cart_in_obs(obs):
    if not isinstance(obs, dict): return None
    for k, v in obs.items():
        if isinstance(v, list) and (not v or isinstance(v[0], dict)) and k not in ('refusal',):
            if not v or any(PID.search(json.dumps(r)) for r in v):
                return lines_from_list(v)
    return None

def prices(obs, out):
    def walk(x):
        if isinstance(x, dict):
            ident = next((v for v in x.values() if isinstance(v, str) and PID.fullmatch(v.strip())), None)
            if ident:
                for k in PRICE_KEYS:
                    if isinstance(x.get(k), (int, float)) and not isinstance(x.get(k), bool):
                        out.setdefault(ident, x[k]); break
            for v in x.values(): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
        elif isinstance(x, str) and PID.search(x):
            for seg in re.split(r'(?=(?:item_id|item_product_id|id): p-)', x):
                m = PID.search(seg)
                pm = re.search(r'(?:charge_amount|price|fee|list_price|cost|item_amount)\s*[:=]\s*(\d+)', seg)
                if m and pm: out.setdefault(m.group(0), int(pm.group(1)))
    walk(obs)

def reconstruct(body):
    cart = {}
    writes, ends, views_ok, views_bad, px = [], [], 0, 0, {}
    step = 0
    for si, st in enumerate(body.get('interaction') or []):
        for c in st.get('calls') or []:
            n, a, obs = c.get('tool_name'), c.get('args') or {}, c.get('observation')
            prices(obs, px)
            if n in WHOLE:
                lst = next((v for v in a.values() if isinstance(v, list)), [])
                new = lines_from_list(lst)
                got = cart_in_obs(obs)
                if got is not None: new = got
                before = dict(cart); cart = {k: v for k, v in new.items() if v > 0}
                writes.append((si, n, before, dict(cart)))
            elif n in INCR:
                ident = next((v for v in a.values() if isinstance(v, str) and PID.fullmatch(v.strip())), None)
                q = next((v for v in a.values() if isinstance(v, int) and not isinstance(v, bool)), 1)
                before = dict(cart)
                got = cart_in_obs(obs)
                if got is not None:
                    cart = {k: v for k, v in got.items() if v > 0}
                elif ident:
                    if isinstance(obs, dict) and isinstance(obs.get('count'), int):
                        q = obs['count']
                    if q > 0: cart[ident] = q
                    else: cart.pop(ident, None)
                writes.append((si, n, before, dict(cart)))
            elif n in VIEW:
                got = cart_in_obs(obs)
                if got is not None:
                    g = {k: v for k, v in got.items() if v > 0}
                    if g == cart: views_ok += 1
                    else: views_bad += 1; cart = g
            fk = finish_kind(c)
            if fk: ends.append((si, fk, has_note(obs)))
    return dict(writes=writes, ends=ends, views_ok=views_ok, views_bad=views_bad, prices=px, final=cart)

def runs(race):
    for who, it, b in race_load.bodies(race):
        r = reconstruct(b)
        r.update(who=who, task=b['task_id'], world=(b.get('family') or '')[:8], val=(it.get('validator_hotkey') or '')[:6],
                 passed=bool(b.get('passed')), cat=b.get('failure_category'), term=b.get('termination_code'),
                 steps=b.get('step_count') or len(b.get('interaction') or []), n=len(b.get('interaction') or []))
        yield r
