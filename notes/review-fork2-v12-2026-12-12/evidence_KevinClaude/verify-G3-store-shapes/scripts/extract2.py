"""Compact independent extraction of races 49-51 (read-only over harvests).
Keeps cart / cart-view / buy / decline / message steps whole; for search/view keeps per-product (price, category, stock)."""
import collections, json, pickle, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/scripts')
from load import *

ROLE = {}
def setrole(role, names):
    for n in names.split():
        ROLE[n] = role
setrole('search', 'SearchListings itemsQuery ItemsHunt RangeScreen hunt_items itemsSeek hunt queryItems ExploreShelf')
setrole('view', 'itemRead DataProperties WeighItems ExaminePage ItemInspect inspectOffer match_up_items offerRead optionsLineUp examine_offer read TechnicalData listingsLineUp itemInspect DescribeItem')
setrole('message', 'shopperSay UserAsk MessageUser say userSay message sayBuyer MessageBuyer buyerMessage')
setrole('cart', 'StashItem stashToBasket AddToCart stashToCart addToCart set_selection selectionAdd setToCart HoldSelection')
setrole('cartview', 'BagList ItemsBag summaryBag listBag bagItems my_items_summary bagList itemsBag MyItemsSummary')
setrole('buy', 'CheckoutNow BuySelection orderNow finalizeOrder finalize_order finalizeNow buy buyItem OrderItem')
setrole('decline', 'standDownNow Refuse PassOrder abstainOrder orderStandDown refuse RefuseNow refuseNow passOrder')

PID = re.compile(r'^p-[0-9a-f]{12}$')
PRICEKEYS = ('price', 'charge_cents', 'cost_amount', 'fee', 'unit_charge', 'list_price', 'price_cents', 'charge_amount')
CATKEYS = ('category', 'area', 'kind', 'item_section')
STOCKKEYS = ('can_buy', 'in_stock', 'on_hand', 'orderable', 'has_stock')

def unwrap(obs):
    """-> (inner, notes, shape) ; shape in plain / refusal / wrapped / error"""
    if not isinstance(obs, dict):
        return obs, [], 'plain'
    if 'refusal' in obs and 'observation' in obs:
        inner, notes2, _ = unwrap(obs['observation'])
        return inner, list(obs['refusal'] or []) + notes2, 'refusal'
    if len(obs) == 2:
        ks = list(obs)
        lists = [k for k in ks if isinstance(obs[k], list) and obs[k] and all(isinstance(x, str) for x in obs[k])]
        dicts = [k for k in ks if isinstance(obs[k], dict)]
        if len(lists) == 1 and len(dicts) == 1:
            return obs[dicts[0]], list(obs[lists[0]]), 'wrapped'
    return obs, [], 'plain'

def recs(o):
    if isinstance(o, dict):
        if any(isinstance(v, str) and PID.match(v) for v in o.values()):
            pid = next(v for v in o.values() if isinstance(v, str) and PID.match(v))
            yield pid, o
        for v in o.values():
            yield from recs(v)
    elif isinstance(o, list):
        for x in o:
            yield from recs(x)
    elif isinstance(o, str):
        m = re.match(r'^[A-Za-z_]+: (p-[0-9a-f]{12})( \||$)', o)
        if m:
            d = {}
            for p in o.split(' | '):
                mm = re.match(r'([A-Za-z_][A-Za-z0-9_ -]{0,40}): (.*)$', p, re.S)
                if mm:
                    d[mm.group(1)] = mm.group(2)
            yield m.group(1), d

def num(v):
    if isinstance(v, bool): return None
    if isinstance(v, (int, float)): return float(v)
    if isinstance(v, str) and re.fullmatch(r'-?\d+(\.\d+)?', v.strip()): return float(v)
    return None

rows = []
for race in ['49', '50', '51']:
    for a, gi, it, b in episodes(race):
        g = group(race, a['agent_version_id'])
        ep = {'race': race, 'group': g, 'agent': a['agent_name'], 'version': a['agent_version_id'], 'vgroup': gi,
              'validator': it.get('validator_hotkey'), 'item_status': it.get('status'), 'verdict': it.get('verdict_status'),
              'eid': it.get('episode_result_id')}
        if b is None:
            ep['missing'] = True; rows.append(ep); continue
        ep.update({'task': b.get('task_id'), 'family': b.get('family'), 'passed': bool(b.get('passed')),
                   'cat': b.get('failure_category') or ('correct' if b.get('passed') else None),
                   'term': b.get('termination_code'), 'end': b.get('end_reason'), 'nsteps': b.get('step_count'),
                   'outcome': b.get('outcome'), 'issues': b.get('observable_issues') or []})
        prod = {}
        steps = []
        for s in b.get('interaction') or []:
            for c in s.get('calls') or []:
                t = c.get('tool_name'); role = ROLE.get(t, 'other')
                inner, notes, shape = unwrap(c.get('observation'))
                st = {'i': s.get('step_index'), 'tool': t, 'role': role, 'shape': shape, 'notes': notes,
                      'err': c.get('error_code')}
                if role in ('search', 'view'):
                    for pid, d in recs(inner):
                        p = prod.setdefault(pid, {})
                        for k in PRICEKEYS:
                            if k in d and num(d[k]) is not None:
                                p['price'] = num(d[k])
                        for k in CATKEYS:
                            if k in d and d[k] not in (None, '', 'None'):
                                p.setdefault('cat', str(d[k]))
                        for k in STOCKKEYS:
                            if k in d:
                                p['stock'] = d[k]
                    st['args'] = c.get('args')
                    st['obs_keys'] = list(inner.keys()) if isinstance(inner, dict) else type(inner).__name__
                    if isinstance(inner, dict) and len(json.dumps(inner)) < 300:
                        st['obs'] = inner  # keep small (error) observations
                else:
                    st['args'] = c.get('args'); st['obs'] = inner; st['raw'] = c.get('observation') if shape != 'plain' else None
                if role == 'message':
                    st['msg'] = s.get('message'); st['reply'] = s.get('shopper_message')
                steps.append(st)
        ep['steps'] = steps; ep['prod'] = prod
        rows.append(ep)
    print('race', race, 'done', len(rows), flush=True)
pickle.dump(rows, open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/eps2.pkl', 'wb'))
print('episodes', len(rows))
