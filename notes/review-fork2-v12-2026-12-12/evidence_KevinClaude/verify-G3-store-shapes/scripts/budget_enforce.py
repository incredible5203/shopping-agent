"""Does the store refuse a checkout whose cart is over the newest budget limit? For every buy call made after a budget
note (any call), the cart total at that call against the limit, and the call's shape (plain/wrapped = accepted?, refusal)."""
import collections, pickle, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/scripts')
from semantics_lib import req_lines, lines_of
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/eps2.pkl', 'rb'))
LIM = re.compile(r'(\d[\d,]*)\s*(?:usd-cents|cents)', re.I)
SET_TOOLS = {'StashItem', 'stashToCart', 'set_selection', 'selectionAdd', 'setToCart', 'HoldSelection'}
PRICE_IN_VIEW = {'BagList': 'price', 'ItemsBag': 'cost_amount', 'summaryBag': 'charge_cents', 'listBag': 'unit_charge',
                 'bagItems': 'fee', 'my_items_summary': 'price', 'bagList': 'price_cents', 'itemsBag': 'charge_amount',
                 'MyItemsSummary': 'list_price', 'HoldSelection': 'list_price'}
def is_err(s):
    o = s.get('obs')
    return bool(s.get('err')) or (isinstance(o, dict) and any(k in o for k in ('error', 'call_failure', 'issue_text', 'problem_text', 'trouble', 'oops')))
res = collections.Counter(); ex = []
for e in eps:
    if e.get('missing') or e['race'] not in ('50', '51'): continue
    steps = e['steps']
    lim = None; cart = {}; prices = {}
    for k, s in enumerate(steps):
        if s['role'] in ('search', 'view'):
            pass
        if s['role'] == 'cartview' or s['tool'] == 'HoldSelection':
            v = lines_of(s['obs'])
            if v is not None and '__single__' not in v and not is_err(s):
                cart = {p: q for p, q in v.items() if q}
                lst = next(vv for vv in s['obs'].values() if isinstance(vv, list))
                for x in lst:
                    pid = next((y for y in x.values() if isinstance(y, str) and y.startswith('p-')), None)
                    if pid: prices[pid] = x[PRICE_IN_VIEW[s['tool']]]
        elif s['role'] == 'cart' and not is_err(s):
            req = req_lines(s['tool'], s['args']); echo = lines_of(s['obs'])
            if s['tool'] in SET_TOOLS:
                cart = ({p: q for p, q in echo.items() if q} if (echo is not None and '__single__' not in echo) else {p: q for p, q, _ in req if p and q})
            elif echo is not None and '__single__' in echo:
                pid, got = echo['__single__']
                if got: cart[pid] = got
                else: cart.pop(pid, None)
        if s['role'] == 'buy' and lim is not None:
            pp = {p: d.get('price') for p, d in e['prod'].items()}
            if cart and all(p in prices or pp.get(p) is not None for p in cart):
                tot = sum((prices[p] if p in prices else pp[p]) * q for p, q in cart.items())
                over = tot > lim
                bud_note = any(LIM.search(n) for n in s['notes'])
                res[(over, s['shape'], 'budget_note_on_this_buy' if bud_note else 'no_budget_note')] += 1
                if over and len(ex) < 12:
                    ex.append((e['race'], e['group'], e['task'], lim, tot, s['shape'], s['notes'][:1], e['term'], e['cat']))
        for n in s['notes']:
            m = LIM.search(n)
            if m:
                lim = float(m.group(1).replace(',', ''))
for k, v in sorted(res.items(), key=str):
    print('over_limit=%s shape=%s %s: %d' % (k[0], k[1], k[2], v))
for x in ex:
    print('  ', x)
