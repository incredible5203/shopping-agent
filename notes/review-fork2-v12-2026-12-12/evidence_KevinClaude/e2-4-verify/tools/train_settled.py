"""Train v1's t-bea985d140 runs under v12's dispatch: the checkout at step 35 (where v0's gate swapped), the checkout at
step 38 (world refusal in the race), and the model's re-cart at step 39, with the swap recorded as v12 would have."""
import sys
sys.dont_write_bytecode = True
import os, json, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import myh
import cases as C
m, client = C.m, C.client
for val in ('5CA', '5FR'):
    e = next(x for x in C.EPS if x['name'] == 'train' and x['task'] == 't-bea985d140' and x['val'].startswith(val))
    body = e['body']; calls = myh.flat_calls(body)
    fam = body['family']; tools = C.TOOLS[fam]; keys = myh.KEYS[fam]
    idx = {c['step']: k for k, c in enumerate(calls)}
    items = [('Ceiling Lights', 'Ceiling Lights', 1, ['light effects: flashing'])]
    for lim in (40, 41):
        # (a) the model's checkout attempt before step 35 (v0's gate swapped there): cart p-80e541416719
        ep, store = myh.build(m, client, body, calls, idx[35], items, {'p-80e541416719': 1}, lim, tools, keys)
        t = myh.checkout(ep, ep.roles['buy'])
        print(val, 'limit', lim, 'checkout before step 35: left', 40 - 34 if lim == 40 else lim - 34, '->', t[:150].replace('\n', ' '), '| acts', store.log, '| swapped', dict(ep.ruled_swapped))
        # (b) step-38 checkout with p-749fe5a07580 in the cart
        ep, store = myh.build(m, client, body, calls, idx[38], items, {'p-749fe5a07580': 1}, lim, tools, keys)
        ep.ruled_swapped = {'p-80e541416719': 'p-749fe5a07580'}
        print('     stuck at step 38:', ep.ruled_lines(read=True), 'left', ep.left())
        t = myh.checkout(ep, ep.roles['buy'])
        print('     checkout at step 38 ->', t[:150].replace('\n', ' '), '| acts', store.log, '| ended', store.ended)
        # (c) step-39 re-cart of p-80e541416719 with the swap recorded
        ep, store = myh.build(m, client, body, calls, idx[39], items, {'p-749fe5a07580': 1}, lim, tools, keys)
        ep.ruled_swapped = {'p-80e541416719': 'p-749fe5a07580'}
        c39 = calls[idx[39]]
        call = {'id': 'r39', 'type': 'function', 'function': {'name': c39['tool'], 'arguments': json.dumps(c39['args'])}}
        t = ep.call_reply([call], 0, call, {})
        print('     re-cart at step 39 ->', t[:260].replace('\n', ' '), '| acts', store.log, '| cart now', store.cart)
        # (d) then a checkout at step 39 with p-749fe5a07580 still in the cart
        t = myh.checkout(ep, ep.roles['buy'], 2)
        print('     checkout at step 39 ->', t[:150].replace('\n', ' '), '| acts', store.log, '| ended', store.ended)
