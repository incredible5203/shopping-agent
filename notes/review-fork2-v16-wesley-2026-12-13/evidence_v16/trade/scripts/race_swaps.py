"""Part 2: checkout-time same-item replacements of a cart line by a cheaper listing, in race bodies.

Reads the race caches built from the harvest by notes/review-fork2-v15-2026-12-13/evidence_v15/remaining-verify/
scripts/build_cache.py (one record per run: task, agent, validator, verdict, failure category, and the steps'
calls with args and observations). For every run of every agent:
- prices: every listing id with a price seen in any non-cart observation (dict rows or 'key: value |' text records);
- the cart state after each cart write (from the write's observation when it shows the whole cart, else from the
  write's arguments when they list the whole cart, else a one-line update); checked against every cart view;
- finishing calls (buy or decline tools); the final order = cart state at the last accepted buy call;
- swaps: two states X -> Y reached within at most 2 consecutive cart writes with Y = X - {A} + {B} (one line out,
  one line in), price(B) < price(A) ('cheaper swap'), and its distance to the next finishing call;
  'checkout-time' = the swap completes within 8 steps before a finishing call;
- after the swap: 'reverted' when A is back in the cart and B out before the run ends; 'kept' when the final order
  holds B.
Race bodies do not show which side (code or model) made a cart write: any attribution is by signature only.
Usage: python3 -I -B race_swaps.py RACE   (writes out/race_swaps_RACE.json and prints the train/sasu rows)"""
import sys; sys.dont_write_bytecode = True
import collections, json, pickle, re
RACE = int(sys.argv[1])
CACHE = f'/tmp/claude-1001/s/316611170844/scratchpad/v15wf/remaining-verify/cache/r{RACE}.pkl'
OUT = f'/tmp/claude-1001/s/316611170844/scratchpad/v16wf/trade/out/race_swaps_{RACE}.json'
TRAIN = {50: '06b1a93e-1129-7e5d-8000-8f587de472cd', 51: '06b1c18e-4993-77b8-8000-9f3b3fb20d6a', 52: '06b1d546-b2a6-7e6d-8000-5092ead76fef'}[RACE]
SASU = '06b18422-cab0-7988-8000-c61201e76116'
CART_W = {'set_selection', 'addToCart', 'stashToCart', 'setToCart', 'selectionAdd', 'HoldSelection', 'stash_to_basket', 'HoldToBasket', 'hold_item'}
CART_V = {'my_items_summary', 'bagItems', 'listBag', 'bagList', 'itemsBag', 'MyItemsSummary', 'summary_my_items', 'SummaryMyItems'}
BUY = {'finalize_order', 'finalizeOrder', 'finalizeNow', 'buyItem', 'buy', 'OrderItem', 'order_item'}
DECL = {'refuse', 'abstainOrder', 'orderStandDown', 'passOrder', 'refuseNow', 'RefuseNow', 'pass_request'}
MODE = {'order_end', 'TaskWrapUp'}   # one end tool with a mode argument
IDK = ('id', 'ref_ref', 'key', 'catalog_product_id', 'item_id', 'item_product_id', 'ChosenListingId', 'itemCode', 'listingCode',
       'chosen_item', 'itemIdRef', 'ItemNumber', 'item')
CNTK = ('item_count', 'count', 'qty_total', 'amount_total', 'item_pieces', 'pieces', 'number', 'units_total', 'quantity', 'qty',
        'item_amount', 'itemNumber', 'QtyWanted', 'NumberNeeded', 'volume', 'lineNumber', 'itemQty', 'units')
PRK = ('price', 'fee', 'list_price', 'unit_charge', 'price_cents', 'charge_amount', 'cost', 'unit_price')
TXT_ID = re.compile(r'(?:^|\| )(?:id|item_id|item_product_id|catalog_product_id|ref_ref|key): (p-[0-9a-f]{12})')
TXT_PR = re.compile(r'\| (?:price|fee|list_price|unit_charge|price_cents|charge_amount|item_amount|cost): (\d+(?:\.\d+)?)')

def end_kind(tool, args):
    if tool in BUY:
        return 'buy'
    if tool in DECL:
        return 'decline'
    if tool in MODE:
        v = json.dumps(args or {}).lower()
        return 'buy' if ('checkout' in v or 'commit' in v) else 'decline'
    return None

def ident(d):
    for k in IDK:
        v = d.get(k)
        if isinstance(v, str) and v.startswith('p-'):
            return v
    return None

def prices_from(x, out):
    if isinstance(x, dict):
        i = ident(x)
        if i:
            for k in PRK:
                v = x.get(k)
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    out[i] = v; break
        for v in x.values():
            prices_from(v, out)
    elif isinstance(x, list):
        for v in x:
            prices_from(v, out)
    elif isinstance(x, str) and 'p-' in x:
        for seg in re.split(r'(?=(?:^|\| |")(?:id|item_id|item_product_id|catalog_product_id|ref_ref|key): p-)', x):
            m = TXT_ID.search(seg)
            if m:
                p = TXT_PR.search(seg)
                if p:
                    out[m.group(1)] = float(p.group(1))

def line_list(x):
    """The first list of dicts with listing ids (and counts) found in x: {id: count}."""
    if isinstance(x, list) and x and all(isinstance(v, dict) for v in x) and any(ident(v) for v in x):
        st = {}
        for v in x:
            i = ident(v)
            if not i:
                continue
            c = next((v[k] for k in CNTK if isinstance(v.get(k), (int, float)) and not isinstance(v.get(k), bool)), 1)
            st[i] = c
        return st
    if isinstance(x, list) and not x:
        return {}
    if isinstance(x, dict):
        for k, v in x.items():
            if isinstance(v, (list, dict)):
                got = line_list(v)
                if got is not None:
                    return got
    return None

def cart_after(tool, args, obs, prev):
    o = obs
    if isinstance(o, dict) and any(k in o for k in ('error', 'call_issue', 'issue', 'fault')) and len(o) <= 3:
        return prev, 'error'
    st = line_list(o) if isinstance(o, (dict, list)) else None
    if st is not None and not (isinstance(o, dict) and ident(o)):
        return {k: v for k, v in st.items() if v and v > 0}, 'obs'
    if isinstance(o, dict) and ident(o) and any(isinstance(o.get(k), (int, float)) for k in CNTK):
        new = dict(prev); c = next(o[k] for k in CNTK if isinstance(o.get(k), (int, float)))
        if c > 0: new[ident(o)] = c
        else: new.pop(ident(o), None)
        return new, 'obs-line'
    st = line_list(args)
    if st is not None and tool not in ('stash_to_basket', 'addToCart'):
        return {k: v for k, v in st.items() if v and v > 0}, 'args'
    if isinstance(args, dict) and ident(args):
        new = dict(prev); c = next((args[k] for k in CNTK if isinstance(args.get(k), (int, float))), 1)
        if c > 0: new[ident(args)] = c
        else: new.pop(ident(args), None)
        return new, 'args-line'
    return prev, 'unknown'

def accepted(obs):
    """An end call the store accepted: a true flag and no list of store notes (a refusal) at the top level."""
    if not isinstance(obs, dict):
        return False
    if any(isinstance(v, list) and v and all(isinstance(x, str) for x in v) for v in obs.values()):
        return False
    if any(isinstance(v, str) and re.search(r'not placed|refus', v, re.I) for v in obs.values()):
        return False
    return bool(re.search(r': true', json.dumps(obs)))

def analyse(rec, lim):
    ev = rec.get('ev') or []
    prices = {}
    for e in ev:
        if e[1] and e[1] not in CART_W:
            prices_from(e[3], prices)
    cart = {}
    states = []       # (step, state) after each cart write
    view_ok = view_bad = 0
    ends = []         # (step, kind, accepted?, obs)
    order = None
    for e in ev:
        step, tool, args, obs = e[0], e[1], e[2], e[3]
        if tool in CART_W:
            cart, how = cart_after(tool, args, obs, cart)
            states.append((step, frozenset(cart)))
        elif tool in CART_V:
            seen = line_list(obs)
            if seen is not None:
                if frozenset(k for k, v in seen.items() if v and v > 0) == frozenset(cart): view_ok += 1
                else: view_bad += 1
                cart = {k: v for k, v in seen.items() if v and v > 0}
        k = end_kind(tool, args) if tool else None
        if k:
            s = json.dumps(obs) if obs is not None else ''
            acc = accepted(obs)
            ends.append((step, k, acc, s[:160]))
            if k == 'buy' and acc:
                order = frozenset(cart)
    swaps = []
    for i in range(len(states)):
        X = states[i - 1][1] if i else frozenset()
        for j in (i, i + 1):
            if j >= len(states):
                break
            if j == i + 1 and states[j][0] - states[i][0] > 1:
                break
            Y = states[j][1]
            out, inn = X - Y, Y - X
            if len(out) == 1 and len(inn) == 1:
                A, B = next(iter(out)), next(iter(inn))
                pa, pb = prices.get(A), prices.get(B)
                s1 = states[j][0]
                nxt = next((x for x in ends if x[0] > s1), None)
                prev_end = [x for x in ends if x[0] < s1]
                later = [st for (sx, st) in states if sx > s1]
                reverted = any(A in st and B not in st for st in later)
                swaps.append(dict(step=s1, A=A, B=B, pA=pa, pB=pb, cheaper=(pa is not None and pb is not None and pb < pa),
                                  writes=j - i + 1, to_next_end=(nxt[0] - s1) if nxt else None, next_end=nxt[1] if nxt else None,
                                  after_refused_end=any(not x[2] for x in prev_end), left=(lim - s1) if lim else None,
                                  reverted=reverted, kept=(order is not None and B in order), order_has_A=(order is not None and A in order)))
                break
    first = ends[0] if ends else None
    return dict(task=rec['task'], aid=rec['aid'], val=(rec.get('val') or '')[:6], verdict=rec.get('verdict'), fail=rec.get('fail'),
                term=rec.get('term'), steps=rec.get('bsteps'), lim=lim, swaps=swaps, ends=[(a, b, c) for a, b, c, _ in ends],
                first_end=first[:3] if first else None, first_end_obs=first[3] if first else None, order=sorted(order) if order else None,
                order_price=sum(prices.get(x) or 0 for x in order) if order else None, order_priced=all(x in prices for x in order) if order else None,
                view_ok=view_ok, view_bad=view_bad)

d = pickle.load(open(CACHE, 'rb'))
runs = d['runs']; del d
lim = collections.defaultdict(int)
for r in runs:
    lim[r['task']] = max(lim[r['task']], r.get('bsteps') or 0)
res = []
for r in runs:
    if r.get('ev') is None:
        continue
    a = analyse(r, lim[r['task']])
    a['who'] = 'train' if r['aid'] == TRAIN else 'sasu' if r['aid'] == SASU else 'field'
    res.append(a)
json.dump(res, open(OUT, 'w'))
vc = collections.Counter()
for a in res:
    vc[(a['who'], 'ok')] += a['view_ok']; vc[(a['who'], 'bad')] += a['view_bad']
print('race', RACE, 'runs', len(res), 'cart-view agreement', dict(vc))
for who in ('train', 'sasu'):
    rs = [a for a in res if a['who'] == who]
    cs = [(a, s) for a in rs for s in a['swaps'] if s['cheaper'] and s['to_next_end'] is not None and s['to_next_end'] <= 8]
    print(f'== {who}: runs {len(rs)}; runs with a checkout-time cheaper swap {len({a["task"] + a["val"] for a, s in cs})}; swaps {len(cs)}')
    for a, s in cs:
        print('  ', a['task'], a['val'], a['verdict'], a['fail'], a['term'], '| swap at', s['step'], 'of lim', a['lim'], 'left', s['left'], '| writes', s['writes'],
              '| to next end', s['to_next_end'], s['next_end'], '| after refused end', s['after_refused_end'], '|', s['A'], s['pA'], '->', s['B'], s['pB'],
              '| reverted' if s['reverted'] else '', '| kept' if s['kept'] else '', '| order has A' if s['order_has_A'] else '', '| first end', a['first_end'])
