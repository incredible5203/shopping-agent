"""Orders placed after a budget note delivered on ANY call (not only checkout/decline), races 50-51: the order total
against the newest limit. Total from the last cart view when no mutation followed it, else from the latest prices seen."""
import collections, pickle, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/scripts')
from semantics_lib import req_lines, lines_of
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/eps2.pkl', 'rb'))
LIM = re.compile(r'(\d[\d,]*)\s*(?:usd-cents|cents)', re.I)
SET_TOOLS = {'StashItem', 'stashToCart', 'set_selection', 'selectionAdd', 'setToCart', 'HoldSelection'}
PRICE_IN_VIEW = {'BagList': 'price', 'ItemsBag': 'cost_amount', 'summaryBag': 'charge_cents', 'listBag': 'unit_charge',
                 'bagItems': 'fee', 'my_items_summary': 'price', 'bagList': 'price_cents', 'itemsBag': 'charge_amount',
                 'MyItemsSummary': 'list_price', 'HoldSelection': 'list_price'}
TOTAL_IN_VIEW = {'BagList': 'order_grand_total', 'ItemsBag': 'cart_amount_due', 'summaryBag': 'order_running_total',
                 'listBag': 'order_amount_due', 'bagItems': 'cart_total', 'my_items_summary': 'cart_subtotal',
                 'bagList': 'payable', 'itemsBag': 'cart_total_cost', 'MyItemsSummary': 'order_amount_due', 'HoldSelection': 'order_amount_due'}
def is_err(s):
    o = s.get('obs')
    return bool(s.get('err')) or (isinstance(o, dict) and any(k in o for k in ('error', 'call_failure', 'issue_text', 'problem_text', 'trouble', 'oops')))
rows = []
cnt = collections.defaultdict(collections.Counter)
for e in eps:
    if e.get('missing'): continue
    steps = e['steps']
    lims = []
    for k, s in enumerate(steps):
        for n in s['notes']:
            m = LIM.search(n)
            if m:
                lims.append((k, float(m.group(1).replace(',', '')), s['role']))
    if not lims: continue
    key = (e['race'], e['group'])
    c = cnt[key]
    c['runs_with_budget_note'] += 1
    c['note_roles=' + '+'.join(sorted({r for _, _, r in lims}))] += 1
    if e['term'] != 'placed_order':
        c['term=' + str(e['term'])] += 1
        continue
    buys = [k for k, s in enumerate(steps) if s['role'] == 'buy']
    last = buys[-1]
    before = [x for x in lims if x[0] < last]
    if not before:
        c['note_only_at_or_after_placing_buy'] += 1
        continue
    lim = before[-1][1]
    # rebuild cart and prices up to the placing buy
    cart = {}; prices = {}; viewed_total = None; mutated_after_view = True
    for k, s in enumerate(steps[:last]):
        if s['role'] in ('cartview',) or s['tool'] == 'HoldSelection':
            v = lines_of(s['obs'])
            if v is not None and '__single__' not in v and not is_err(s):
                cart = {p: q for p, q in v.items() if q}
                lst = next(vv for vv in s['obs'].values() if isinstance(vv, list))
                for x in lst:
                    pid = next((y for y in x.values() if isinstance(y, str) and y.startswith('p-')), None)
                    if pid: prices[pid] = x[PRICE_IN_VIEW[s['tool']]]
                viewed_total = s['obs'].get(TOTAL_IN_VIEW[s['tool']]); mutated_after_view = False
                continue
        if s['role'] == 'cart' and not is_err(s):
            req = req_lines(s['tool'], s['args']); echo = lines_of(s['obs'])
            if s['tool'] in SET_TOOLS:
                cart = ({p: q for p, q in echo.items() if q} if (echo is not None and '__single__' not in echo) else {p: q for p, q, _ in req if p and q})
            elif echo is not None and '__single__' in echo:
                pid, got = echo['__single__']
                if got: cart[pid] = got
                else: cart.pop(pid, None)
            mutated_after_view = True
    if not mutated_after_view and viewed_total is not None:
        tot = viewed_total; how = 'view'
    else:
        pp = {p: d.get('price') for p, d in e['prod'].items()}
        if cart and all(p in prices or pp.get(p) is not None for p in cart):
            tot = sum((prices[p] if p in prices else pp[p]) * q for p, q in cart.items()); how = 'prices'
        else:
            tot = None; how = 'unknown'
    c['placed_after_note'] += 1
    c['placed_after_note_total_' + how] += 1
    c['note_on_checkout_or_decline'] += any(r in ('buy', 'decline') for _, _, r in before)
    if tot is not None:
        ratio = tot / lim
        rows.append((e['race'], e['group'], e['task'], lim, tot, ratio, e['passed'], e['cat'], how, [r for _, _, r in before]))
        if tot > lim:
            c['OVER_LIMIT'] += 1; c['OVER_LIMIT_passed'] += e['passed']
for k in sorted(cnt):
    print(k, dict(sorted(cnt[k].items())))
print('orders after a budget note with a known total:', len(rows), 'max ratio', max(r[5] for r in rows))
print('over the limit:')
for r in sorted(rows, key=lambda x: -x[5])[:15]:
    print('  ', r)
only_noncheckout = [r for r in rows if not any(x in ('buy', 'decline') for x in r[9])]
print('orders whose budget notes all came on non-checkout calls:', len(only_noncheckout))
