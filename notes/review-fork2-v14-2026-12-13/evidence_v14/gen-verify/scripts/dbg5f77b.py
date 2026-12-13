"""t-5f773bdbce passing order: v13/v14 silent_hold with real value_search, recorded search page, and a search
history of non-label queries (the run's own first searches)."""
import sys
sys.dont_write_bytecode = True
import copy
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/gen-verify/scripts')
sys.argv = ['x', '51', '/dev/null']
import field_real as F
F.init()
for e in F.EPS:
    b = e['body']
    if not b or b['task_id'] != 't-5f773bdbce' or not b['passed'] or b['termination_code'] != 'placed_order': continue
    calls = F.E.calls_of(b); k = F.E.final_buy(calls); cart = F.E.cart_at(calls, k)
    srch = [c for c in calls[:k] if c['role'] == 'search']
    for vn in ('v13', 'v14'):
        ver = F.V[vn]
        keys, ep0 = F.E.keys_for(ver, calls, k)
        secs = {line: (F.E.section_of(ep0, line) or '') for line in cart}
        order = list(dict.fromkeys(secs.values()))
        src = F.own('t-5f773bdbce', calls, k, order)
        items = [(s.lower(), s, sum(q for line, q in cart.items() if secs[line] == s), list(src.get(s.lower(), []))) for s in order]
        ep, store = F.E.build(ver, calls, k, items, keys=keys)
        store.listings = {i: {'price': ep.price_of(i) or 0} for i in ep.rows}
        store.cart = dict(cart); F.E.set_cart(ep, cart, 0); ep.max_steps = ep.step + 20
        ep.searched = [dict(c['args']) for c in srch[:2]]
        page = srch[1]['obs']
        base = store.respond
        def respond(body, base=base, store=store):
            nm = (body.get('action') or {}).get('name')
            if nm == 'SearchListings':
                store.step += 1
                return {'observation': copy.deepcopy(page), 'finished': False, 'step': store.step}
            return base(body)
        ver.client.handler = respond
        print(vn, 'searched', ep.searched, 'template', ep.value_template())
        txt = F.E.safe(ep.silent_hold)
        print(vn, 'silent_hold ->', repr(txt)[:400])
        print(vn, 'store calls', store.calls)
