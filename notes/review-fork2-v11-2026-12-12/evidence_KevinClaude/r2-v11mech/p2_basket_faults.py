"""Part 2: replay v11 basket_faults on every field-accepted (passed) race-49/50 cart with >= 2 lines, all agents.
State rebuilt offline in a v11 Loom: every observation before the final call absorbed (rows/full/stock flips),
price and stock keys picked by name (the agent asks a model for them; here: numeric key named like price/fee/cost/...,
boolean key named like stock/avail/orderable/...). The brief is not in the harvest (query is null), so:
  items = one per distinct category label among the accepted lines (name = shelf = label, qty = summed quantity),
  variant 'per-line' = one item per line; no budget, no price caps (not reconstructible);
  bound (part works-with device) inferred: a line whose record carries works/compatible/fits codes paired with a line
  whose record carries model codes (sasu's own _fit_marks).
"""
import sys; sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v11mech')
import pickle, re, collections, json, agents
m = agents.load('v11')
PRICE = re.compile(r'price|fee|cost|amount|charge|sum|tag|rate|money|value|unit_charge|pay', re.I)
CAT = re.compile(r'categ|section|dept|department|aisle|shelf|group|family|class', re.I)
STOCK = re.compile(r'stock|avail|orderable|buyable|purchasable|in_store|on_hand|sellable|can_buy|ready', re.I)
def records(obs, out):
    if isinstance(obs, dict):
        if any(isinstance(v, str) and re.fullmatch(r'p-[0-9a-f]{12}', v) for v in obs.values()):
            out.append(obs)
        for v in obs.values(): records(v, out)
    elif isinstance(obs, list):
        for v in obs: records(v, out)
def keys_of(inter):
    recs = []
    for s in inter:
        for c in s.get('calls') or []:
            records(agents.normalize(m, c.get('observation')), recs)
    kc = collections.Counter(); price = stock = None
    for r in recs:
        for k, v in r.items():
            if isinstance(v, bool) and STOCK.search(k): kc[('stock', k)] += 1
            elif isinstance(v, (int, float)) and not isinstance(v, bool) and PRICE.search(k): kc[('price', k)] += 1
            elif isinstance(v, str) and STOCK.search(k): kc[('stock', k)] += 1
    ps = [k for (t, k), n in kc.most_common() if t == 'price']; ss = [k for (t, k), n in kc.most_common() if t == 'stock']
    return (ps[0] if ps else None), (ss[0] if ss else None)
def kind(f):
    if 'not available' in f: return 'unavailable'
    if f.startswith('quantity:'): return 'quantity'
    if 'above the limit' in f or 'budget' in f: return 'price/budget'
    if f == 'the cart is empty': return 'empty'
    return 'fit'
res = collections.Counter(); ex = collections.defaultdict(list); keyuse = collections.Counter(); per_task = collections.defaultdict(lambda: collections.Counter())
for race in (49, 50):
    eps = pickle.load(open(f'/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-v11mech/data/qa{race}.pkl', 'rb'))
    for e in eps:
        if not (e['passed'] and len(e['final_cart']) >= 2 and 'interaction' in e):
            continue
        inter = e['interaction']
        pk, sk = keys_of(inter)
        keyuse[(pk, sk)] += 1
        calls = [c for s in inter for c in s.get('calls') or []]
        lines = dict(e['final_cart'])
        for variant in ('per-label', 'per-line', 'per-label+bound'):
            ep = agents.episode(m, [('item', '', 1, [])])
            ep.price_key, ep.stock_key = pk, sk
            for c in calls[:-1]:
                ep.absorb(agents.normalize(m, c.get("observation")))
            ck = ep.category_key()
            if not ck:
                # no schema enums offline: fall back to the record field named like a category (logged)
                cands = collections.Counter(k for r in ep.rows.values() for k, v in r.items() if isinstance(v, str) and CAT.search(k))
                ck = cands.most_common(1)[0][0] if cands else None
                if ck:
                    ep.category_key = (lambda key: (lambda: key))(ck)
                    res[(race, variant, 'category key by name fallback')] += 1
            labs = {i: str((ep.rows.get(i) or ep.full.get(i) or {}).get(ck) or '') for i in lines}
            if variant == 'per-line':
                items = [(labs[i] or i, labs[i], q, []) for i, q in lines.items()]
            else:
                qty = collections.Counter()
                for i, q in lines.items(): qty[labs[i]] += q
                items = [(l or 'item', l, q, []) for l, q in qty.items()]
            ep.items = [m.Item(*x) for x in items]
            ep.owners_seen = {}
            ep.key_memo = {}
            if variant.endswith('bound'):
                idx = {i: m._fit_marks(ep.fit_text(i)) for i in lines}
                num = {i: next((n for n, it in enumerate(ep.items, 1) if it.shelf == labs[i]), 0) for i in lines}
                for a in lines:
                    for b in lines:
                        if a != b and idx[a]['works'] and idx[b]['codes'] and num[a] and num[b] and num[a] != num[b] and (num[a], num[b]) not in ep.bound:
                            ep.bound.append((num[a], num[b]))
                if not ep.bound:
                    continue
            try:
                faults = ep.basket_faults(lines)
            except Exception as x:
                faults = [f'ERROR {type(x).__name__}: {x}']
            ks = sorted({kind(f) for f in faults})
            res[(race, variant, 'carts')] += 1
            res[(race, variant, 'faulted' if faults else 'clean')] += 1
            per_task[(race, variant)][e['task']] += bool(faults)
            for k in ks:
                res[(race, variant, k)] += 1
                if len(ex[(variant, k)]) < 6 or (race == 50 and len(ex[(variant, k)]) < 12):
                    ex[(variant, k)].append((race, e['agent'], e['task'], lines, [f[:200] for f in faults], ck))
for k, v in sorted(res.items()): print(k, v)
print('price/stock keys chosen:', keyuse.most_common(8))
for (race, variant), c in sorted(per_task.items()):
    print(race, variant, 'tasks', len(c), 'tasks with >=1 faulted accepted cart', sum(1 for t, n in c.items() if n))
for k, v in ex.items():
    print('==', k)
    for x in v: print('   ', x)
