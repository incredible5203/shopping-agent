"""M4 recomputed: every cart view (and every cart receipt that states a total) of races 49-51: stated total against
sum(unit price x qty). Price keys are read per tool from the schema survey (no name heuristics beyond that)."""
import collections, pickle, json, re, sys
eps = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G3-store-shapes/out/eps2.pkl', 'rb'))
SCHEMA = {  # tool: (lines key, pid key, qty key, unit price key, total key)
    'BagList': ('selection_items', 'catalog_pid', 'item_amount', 'price', 'order_grand_total'),
    'ItemsBag': ('your_trolley', 'pid_ref', 'count_total', 'cost_amount', 'cart_amount_due'),
    'summaryBag': ('current_selection', 'id', 'item_amount', 'charge_cents', 'order_running_total'),
    'listBag': ('basket_lines', 'catalog_product_id', 'amount_total', 'unit_charge', 'order_amount_due'),
    'bagItems': ('basket_lines', 'id', 'count', 'fee', 'cart_total'),
    'my_items_summary': ('selection', 'id', 'item_count', 'price', 'cart_subtotal'),
    'bagList': ('basket_lines', 'key', 'qty_total', 'price_cents', 'payable'),
    'itemsBag': ('trolley_lines', 'id', 'pieces', 'charge_amount', 'cart_total_cost'),
    'MyItemsSummary': ('your_bag', 'id', 'number', 'list_price', 'order_amount_due'),
    'HoldSelection': ('your_bag', 'id', 'number', 'list_price', 'order_amount_due'),
}
res = collections.Counter(); other = collections.Counter(); ex = []
for e in eps:
    if e.get('missing'): continue
    for s in e['steps']:
        if s['tool'] not in SCHEMA: continue
        obs = s['obs']
        lk, pk, qk, uk, tk = SCHEMA[s['tool']]
        if not isinstance(obs, dict) or lk not in obs or tk not in obs:
            other[(e['race'], s['tool'], 'no_lines_or_total', json.dumps(obs)[:60] if not isinstance(obs, dict) else tuple(sorted(obs)))] += 1
            continue
        extra = sorted(set(obs) - {lk, tk})
        lines = obs[lk]
        if any(set(x) - {pk, qk, uk, 'title', 'name_line', 'heading', 'item_label', 'headline_text'} for x in lines):
            other[(e['race'], s['tool'], 'odd_line_keys')] += 1
        sm = sum(x[uk] * x[qk] for x in lines)
        tag = 'empty' if not lines else ('match' if sm == obs[tk] else 'DIFF')
        res[(e['race'], s['tool'], tag)] += 1
        res[(e['race'], s['tool'], 'extra_top_keys=' + ','.join(extra))] += 1 if extra else 0
        if tag == 'DIFF':
            ex.append((e['race'], e['group'], e['task'], s['tool'], obs[tk], sm, json.dumps(obs)[:300]))
for k, v in sorted(res.items()):
    if v: print(k, v)
print('other:')
for k, v in sorted(other.items()):
    print('  ', k, v)
print('DIFF examples:', len(ex))
for x in ex[:10]:
    print('  ', x)
tot = sum(v for k, v in res.items() if k[2] == 'match'); diff = sum(v for k, v in res.items() if k[2] == 'DIFF'); emp = sum(v for k, v in res.items() if k[2] == 'empty')
print('views+receipts with lines: match', tot, 'DIFF', diff, 'empty', emp)
vt = sum(v for k, v in res.items() if k[2] == 'match' and k[1] != 'HoldSelection')
print('cart views only, match', vt)
