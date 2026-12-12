"""Own full replay over all passed placed_order episodes (races 49, 50) for v0/v8/v11 under RS1/RS2 needs (needs taken from
r2-replay/needs{49,50}.pkl as the requirement-set INPUT; everything else is own code)."""
import sys; sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-gatechk')
import pickle, json, rp, collections, time
C = pickle.load(open('carts.pkl', 'rb'))
NE = {r: pickle.load(open('/tmp/claude-0/s/135468745016/scratchpad/fork2-rca/r2-replay/needs%d.pkl' % r, 'rb')) for r in (49, 50)}
STATE = 'not read, not priced or not on the shelf'
out = open('replay.jsonl', 'w'); t0 = time.time(); bad_ck = 0
for race in (49, 50):
    eps = pickle.load(open('eps%d.pkl' % race, 'rb'))
    for e in eps:
        if e['eid'] not in C: continue
        c = C[e['eid']]; calls = rp.ep_calls(e['body']); cart = c['cart']; upto = c['lastidx']
        ep0, ck = rp.make('v11', calls, upto, [])
        sec = {l: str((ep0.rows.get(l) or {}).get(ck) or '') for l in cart}
        order = []
        for l in cart:
            if sec[l] not in order: order.append(sec[l])
        owner = {l: order.index(sec[l]) + 1 for l in cart}
        for rs in ('RS1', 'RS2'):
            T = NE[race][e['task']][rs]
            items = [(s.lower(), s, sum(q for l, q in cart.items() if sec[l] == s), list(T.get(s.lower(), []))) for s in order]
            for v in ('v0', 'v8', 'v11'):
                ep, _ = rp.make(v, calls, upto, items)
                rp.put_cart(ep, cart, c['step'] - 1)
                agent_ck = rp.safe(ep.category_key)
                if agent_ck != ck: bad_ck += 1
                lines = {}
                for l, n in owner.items():
                    d = {'ro': rp.safe(ep.ruled_out, l, n) or '', 'ro_read': rp.safe(ep.ruled_out, l, n, True) or ''}
                    if v != 'v0': d['proven'] = rp.safe(ep.line_proven, l, n)
                    lines[l] = d
                rl = rp.safe(ep.ruled_lines, None, True)
                rec = {'race': race, 'task': e['task'], 'agent': e['agent'], 'run': e['run'], 'eid': e['eid'], 'rs': rs, 'v': v, 'cart': cart,
                       'owner': owner, 'items': [(i[1], i[3]) for i in items], 'lines': lines, 'rl': rl if isinstance(rl, str) else [list(x) for x in rl],
                       'sound': rp.safe(ep.cart_sound), 'ck': agent_ck}
                if v == 'v11': rec['bf'] = rp.safe(ep.basket_faults)
                if v != 'v0' and isinstance(rl, list) and rl: rec['pb'] = rp.safe(ep.proven_basket)
                out.write(json.dumps(rec, default=str) + '\n')
print('done secs', round(time.time() - t0), 'category key mismatches', bad_ck)
