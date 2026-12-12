"""For a race: each agent's declined episodes, the cart at the decline (whole-cart set semantics, or a cart view),
the steps left by MAXS, and whether every cart line is field-accepted (in the final cart of some passing order on the
same task) and the cart has as many lines as passing carts. Public harvest only."""
import sys, json, re, collections, pickle
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-7/tools')
import ep
PID = re.compile(r'^p-[0-9a-f]{12}$')
BUY = {'finalizeOrder', 'finalize_order', 'finalizeNow', 'CheckoutNow', 'orderNow', 'BuySelection', 'buy', 'buyItem', 'OrderItem'}
REF = {'abstainOrder', 'orderStandDown', 'refuse', 'standDownNow', 'PassOrder', 'Refuse', 'RefuseNow', 'refuseNow', 'passOrder'}
SET = {'setToCart', 'selectionAdd', 'HoldSelection', 'set_selection', 'stashToCart', 'StashItem'}  # whole-cart setters
ADD = {'addToCart', 'AddToCart', 'stashToBasket'}  # single-line setters
VIEW = {'bagList', 'itemsBag', 'MyItemsSummary', 'listBag', 'bagItems', 'my_items_summary', 'BagList', 'ItemsBag', 'summaryBag'}
def unwrap(o):
    if isinstance(o, dict) and len(o) == 2 and set(o) != {'observation', 'refusal'}:
        v = list(o.values())
        for i in (0, 1):
            if isinstance(v[i], list) and all(isinstance(x, str) for x in v[i]) and isinstance(v[1 - i], dict):
                return v[1 - i]
    if isinstance(o, dict) and 'observation' in o and isinstance(o['observation'], dict):
        return o['observation']
    return o
def rows_of(node):
    best = None
    st = [node]
    while st:
        x = st.pop()
        if isinstance(x, dict):
            st.extend(v for v in x.values() if isinstance(v, (dict, list)))
        elif isinstance(x, list):
            if x and all(isinstance(r, dict) for r in x):
                out = {}
                okk = True
                for r in x:
                    ids = [y for y in r.values() if isinstance(y, str) and PID.match(y)]
                    qs = [y for k, y in r.items() if isinstance(y, int) and not isinstance(y, bool) and not re.search('price|cost|charge|fee|cent|amount_due|total_cost|line_?number', k, re.I)]
                    if len(ids) != 1:
                        okk = False; break
                    out[ids[0]] = qs[0] if qs else 1
                if okk:
                    best = out
            st.extend(v for v in x if isinstance(v, (dict, list)))
    return best
def carts(body):
    cart = {}
    hist = []
    for s in body['interaction']:
        for c in s['calls']:
            t = c['tool_name']; o = unwrap(c['observation'])
            if t in SET:
                got = rows_of(c['args'])
                if got is not None:
                    cart = {k: v for k, v in got.items() if v}
                seen = rows_of(o)
                if seen is not None and seen:
                    cart = {k: v for k, v in seen.items() if v}
            elif t in ADD:
                a = c['args']; ids = [v for v in a.values() if isinstance(v, str) and PID.match(v)]
                qs = [v for v in a.values() if isinstance(v, int) and not isinstance(v, bool)]
                op = ' '.join(str(v) for v in a.values() if isinstance(v, str)).lower()
                if ids:
                    if 'remove' in op or 'delete' in op or (qs and qs[0] == 0):
                        cart.pop(ids[0], None)
                    else:
                        cart[ids[0]] = qs[0] if qs else 1
            elif t in VIEW:
                seen = rows_of(o)
                if seen is not None:
                    cart = {k: v for k, v in seen.items() if v}
            hist.append((s['step_index'], t, dict(cart)))
    return hist
if __name__ == '__main__':
    race = int(sys.argv[1]); agents = sys.argv[2].split(',')
    meta = ep.meta(race)
    mx = collections.defaultdict(int)
    for r in meta: mx[r[-1]['task_id']] = max(mx[r[-1]['task_id']], r[-1]['steps'])
    acc = collections.defaultdict(set); nlines = collections.defaultdict(collections.Counter)
    for r in meta:
        m = r[-1]
        if m['passed'] and m['tc'] == 'placed_order':
            h = carts(ep.body(race, r[5]))
            final = [x for x in h if x[1] in BUY]
            if final:
                acc[m['task_id']] |= set(final[-1][2]); nlines[m['task_id']][len(final[-1][2])] += 1
    pickle.dump((acc, nlines), open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-7/acc{race}.pkl', 'wb'))
    for a in agents:
        rows = [r for r in meta if r[1] == a and r[-1]['tc'] == 'declined']
        tally = collections.Counter()
        for r in rows:
            m = r[-1]; t = m['task_id']
            h = carts(ep.body(race, r[5]))
            last = h[-1] if h else None
            cart = last[2] if last else {}
            left = mx[t] - m['steps'] + 1
            need = nlines[t].most_common(1)[0][0] if nlines[t] else None
            allacc = bool(cart) and all(i in acc[t] for i in cart)
            full = need is not None and len(cart) >= need
            key = ('late<=3' if left <= 3 else 'early', 'cart all accepted' if allacc and full else ('cart some accepted' if cart and any(i in acc[t] for i in cart) else ('cart not accepted' if cart else 'empty cart')), 'passed' if m['passed'] else 'failed')
            tally[key] += 1
            if allacc and full:
                print(f'   {a} {t} run{r[2]} declined at step {m["steps"]} left={left} cart={cart} lines_in_passing_carts={dict(nlines[t])} passed={m["passed"]}')
        print(race, a, 'declines', len(rows), dict(sorted(tally.items())))
