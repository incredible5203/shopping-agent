import collections, json, pickle, re, sys
D = pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-A3-presub-none/out/eps_mine.pkl', 'rb'))
rows = D['rows']
ID = re.compile(r'p-[0-9a-f]{12}')
# explicit cart-line schemas: tool -> (list key, id key, qty key, price key or None, total key or None)
VIEW = {
 'BagList': ('selection_items', 'catalog_pid', 'item_amount', 'price', 'order_grand_total'),
 'ItemsBag': ('your_trolley', 'pid_ref', 'count_total', 'cost_amount', 'cart_amount_due'),
 'summaryBag': ('current_selection', 'id', 'item_amount', 'charge_cents', 'order_running_total'),
 'bagItems': ('basket_lines', 'id', 'count', 'fee', 'cart_total'),
 'listBag': ('basket_lines', 'catalog_product_id', 'amount_total', 'unit_charge', 'order_amount_due'),
 'my_items_summary': ('selection', 'id', 'item_count', 'price', 'cart_subtotal'),
 'MyItemsSummary': ('your_bag', 'id', 'number', 'list_price', 'order_amount_due'),
 'bagList': ('basket_lines', 'key', 'qty_total', 'price_cents', 'payable'),
 'itemsBag': ('trolley_lines', 'id', 'pieces', 'charge_amount', 'cart_total_cost'),
 'HoldSelection': ('your_bag', 'id', 'number', 'list_price', 'order_amount_due'),
}
def parse_view(tool, obs):
    if tool not in VIEW or not isinstance(obs, dict):
        return None
    lk, ik, qk, pk, tk = VIEW[tool]
    if lk not in obs:
        return None
    lines = [(x.get(ik), x.get(qk), x.get(pk)) for x in obs[lk] if isinstance(x, dict)]
    return lines, obs.get(tk)

fee = collections.Counter(); fee_ex = []
other_keys = collections.Counter()
for e in rows:
    for s in e['steps']:
        if s['role'] in ('cartview',) or s['tool'] == 'HoldSelection':
            p = parse_view(s['tool'], s['obs'])
            if p is None:
                fee[(e['race'], s['tool'], 'unparsed')] += 1
                continue
            lines, total = p
            if not isinstance(total, (int, float)):
                fee[(e['race'], s['tool'], 'no_total')] += 1; continue
            if any(q is None or pr is None for _, q, pr in lines):
                fee[(e['race'], s['tool'], 'line_missing')] += 1; continue
            sm = sum(q * pr for _, q, pr in lines)
            k = 'match' if abs(sm - total) < 0.5 else 'DIFF'
            fee[(e['race'], s['tool'], k)] += 1
            if k == 'DIFF' and len(fee_ex) < 10:
                fee_ex.append((e['race'], e['agent'], e['task'], s['tool'], total, sm, json.dumps(s['obs'])[:300]))
            for x in s['obs'].values():
                pass
            extra = set(s['obs'].keys()) - {VIEW[s['tool']][0], VIEW[s['tool']][4]}
            for k2 in extra:
                other_keys[(s['tool'], k2)] += 1
print('== fees: cart views (and HoldSelection) stated total vs sum(qty*unit price)')
tot = collections.Counter()
for k, v in sorted(fee.items()):
    print('  ', k, v); tot[k[2]] += v
print('   totals', dict(tot))
print('   views only (excl HoldSelection):', sum(v for k, v in fee.items() if k[1] != 'HoldSelection' and k[2] == 'match'), 'match;', sum(v for k, v in fee.items() if k[1] != 'HoldSelection' and k[2] == 'DIFF'), 'diff')
print('   extra keys in cart views:', dict(other_keys))
for x in fee_ex: print('   EX', x)

# any observation key or note text that mentions fee/shipping/tax/delivery charge
kw = re.compile(r'\b(shipping|postage|delivery (fee|charge|cost)|handling|tax(es)?|vat|surcharge|service fee|fees?)\b', re.I)
note_kw = collections.Counter(); note_ex = []
for e in rows:
    for s in e['steps']:
        for n in s['notes']:
            if kw.search(n):
                note_kw[(e['race'], n[:120])] += 1
print('== notes mentioning fee/shipping/tax:', sum(note_kw.values()))
for k, v in list(note_kw.items())[:10]: print('  ', v, k)

# keys in cart/buy observations containing fee/ship/tax
keyhits = collections.Counter()
def walk(o, path, r, tool):
    if isinstance(o, dict):
        for k, v in o.items():
            if re.search(r'(fee|ship|tax|deliver|surcharge|handling)', k, re.I):
                keyhits[(r, tool, k, type(v).__name__)] += 1
            walk(v, path + [k], r, tool)
    elif isinstance(o, list):
        for x in o: walk(x, path, r, tool)
for e in rows:
    for s in e['steps']:
        if s['role'] in ('cart', 'cartview', 'buy', 'decline'):
            walk(s['obs'], [], e['race'], s['tool'])
print('== fee/ship/tax-like keys in cart/buy/decline observations:', dict(keyhits))

# partial adds
print('== partial adds')
part = collections.Counter(); part_ex = []
for e in rows:
    cart = {}
    for s in e['steps']:
        t, a, o = s['tool'], s['args'], s['obs']
        if s['role'] == 'cartview' or t == 'HoldSelection':
            p = parse_view(t, o)
            if p:
                newcart = {i: q for i, q, _ in p[0] if i}
        if s['role'] != 'cart':
            if s['role'] == 'cartview':
                p = parse_view(t, o)
                if p: cart = {i: q for i, q, _ in p[0] if i}
            continue
        if not isinstance(o, dict) or s['err']:
            part[(e['race'], t, 'error_or_nonobs')] += 1
            continue
        if t == 'AddToCart':
            op = str(a.get('OperationType', '')).lower(); vol = a.get('Volume'); pid = a.get('ItemIdCode')
            got = o.get('count_total')
            if got is None or vol is None:
                part[(e['race'], t, 'noqty')] += 1; continue
            prev = cart.get(pid, 0) or 0
            if re.search(r'insert|add|plus|increase', op):
                exp = prev + vol
            elif re.search(r'remov|delete|minus|decrease|subtract|take', op):
                exp = max(0, prev - vol)
            else:
                exp = None
                part[(e['race'], t, 'op:' + op)] += 1
            if exp is not None:
                part[(e['race'], t, 'compared')] += 1
                if got < exp and not re.search(r'remov|delete|minus|decrease|subtract|take', op):
                    part[(e['race'], t, 'SHORT')] += 1
                    if len(part_ex) < 10: part_ex.append((e['race'], e['agent'], e['task'], t, a, o, prev))
                elif got != exp:
                    part[(e['race'], t, 'other_mismatch')] += 1
                    if len(part_ex) < 10: part_ex.append((e['race'], e['agent'], e['task'], t, a, o, prev))
            cart[pid] = got
        elif t == 'stashToBasket':
            pid, want, got = a.get('chosenId'), a.get('howManyTotal'), o.get('item_amount')
            if want is None or got is None:
                part[(e['race'], t, 'noqty')] += 1; continue
            part[(e['race'], t, 'compared')] += 1
            if got < want:
                part[(e['race'], t, 'SHORT')] += 1
                if len(part_ex) < 10: part_ex.append((e['race'], e['agent'], e['task'], t, a, o))
            cart[pid] = got
        elif t == 'addToCart':
            pid, want, got = a.get('listingCode'), a.get('itemQty'), o.get('count')
            if want is None or got is None:
                part[(e['race'], t, 'noqty')] += 1; continue
            prev = cart.get(pid, 0) or 0
            part[(e['race'], t, 'compared')] += 1
            if got == want:
                part[(e['race'], t, 'eq_requested')] += 1
            elif got == prev + want:
                part[(e['race'], t, 'eq_prev_plus')] += 1
            else:
                part[(e['race'], t, 'SHORT' if got < want else 'other_mismatch')] += 1
                if len(part_ex) < 10: part_ex.append((e['race'], e['agent'], e['task'], t, a, o, prev))
            cart[pid] = got
        elif t in ('set_selection', 'stashToCart', 'setToCart', 'HoldSelection'):
            lk, ik, qk = {'set_selection': ('entries', 'chosen_item', 'item_amount'), 'stashToCart': ('fullRows', 'item', 'lineNumber'),
                          'setToCart': ('orderLines', 'itemCode', 'volume'), 'HoldSelection': ('BasketLinesList', 'ItemNumber', 'NumberNeeded')}[t]
            ok_, oi, oq = {'set_selection': ('selection', 'id', 'item_count'), 'stashToCart': ('basket_lines', 'catalog_product_id', 'amount_total'),
                          'setToCart': ('basket_lines', 'key', 'qty_total'), 'HoldSelection': ('your_bag', 'id', 'number')}[t]
            req = {x.get(ik): x.get(qk) for x in (a.get(lk) or []) if isinstance(x, dict)}
            got = {x.get(oi): x.get(oq) for x in (o.get(ok_) or []) if isinstance(x, dict)}
            for pid, want in req.items():
                if want is None:
                    continue
                if not isinstance(want, (int, float)):
                    part[(e['race'], t, 'nonnum_req')] += 1; continue
                if want <= 0:
                    continue
                part[(e['race'], t, 'compared')] += 1
                g = got.get(pid)
                if g is None:
                    part[(e['race'], t, 'MISSING_LINE')] += 1
                    if len(part_ex) < 20: part_ex.append((e['race'], e['agent'], e['task'], t, a, o))
                elif g < want:
                    part[(e['race'], t, 'SHORT')] += 1
                    if len(part_ex) < 20: part_ex.append((e['race'], e['agent'], e['task'], t, a, o))
                elif g > want:
                    part[(e['race'], t, 'MORE')] += 1
            cart = {i: q for i, q in got.items() if i}
        elif t in ('StashItem', 'selectionAdd'):
            part[(e['race'], t, 'no_qty_returned')] += 1
for k, v in sorted(part.items()):
    print('  ', k, v)
print('   compared total', sum(v for k, v in part.items() if k[2] == 'compared'))
for x in part_ex[:20]: print('   EX', json.dumps(x, default=str)[:400])

print('== stock field types in view/search observations')
for r, c in sorted(D['stock'].items()):
    print('  ', r, c)
