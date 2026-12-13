"""P4 follow-up: steps a run spends on cart writes immediately before its first end call (order or decline),
and 'cart then clear right before a decline' events, train vs sasu, race 52."""
import pickle, collections, json, sys
sys.dont_write_bytecode = True
runs = pickle.load(open('out/r52_all.pkl', 'rb'))
CART = {'hold_item', 'HoldToBasket', 'stash_to_basket'}
DECL = {('pass_request', None), ('TaskWrapUp', 'no_order'), ('order_end', 'no_order')}
BUY = {'order_item', 'TaskWrapUp', 'order_end'}
def is_decline(c):
    n = c['tool_name']; a = c.get('args') or {}
    if n == 'pass_request': return True
    if n == 'TaskWrapUp' and a.get('LookupUsing') == 'no_order': return True
    if n == 'order_end' and a.get('lookup_using') not in (None, 'checkout'): return True
    return False
out = collections.Counter()
for r in runs:
    if r['agent'] not in ('train', 'sasu_v8'): continue
    calls = [(s['step_index'], c) for s in r['body']['interaction'] or [] for c in s['calls']]
    first_end = next((i for i, (st, c) in enumerate(calls) if c['tool_name'] in BUY | {'pass_request'}), None)
    if first_end is None: continue
    st, c = calls[first_end]
    kind = 'decline' if is_decline(c) else 'order'
    run_of_cart = 0; j = first_end - 1
    while j >= 0 and calls[j][1]['tool_name'] in CART | {'summary_my_items', 'SummaryMyItems', 'show_item'} :
        if calls[j][1]['tool_name'] in CART: run_of_cart += 1
        j -= 1
    out[(r['agent'], kind, 'runs')] += 1
    out[(r['agent'], kind, 'cart writes just before')] += run_of_cart
    if kind == 'decline':
        prev = [calls[k][1] for k in range(max(0, first_end - 2), first_end)]
        cleared = any(p['tool_name'] in CART and (p.get('args') or {}).get('FullPicks') == [] or (p['tool_name'] in CART and (p.get('args') or {}).get('stuff') == []) or (p['tool_name'] == 'stash_to_basket' and (p.get('args') or {}).get('units') == 0) for p in prev)
        out[(r['agent'], 'decline', 'cleared cart in 2 calls before decline')] += cleared
    out[(r['agent'], kind, 'steps left after first end call (sum)')] += r['body']['step_count'] - st
for k in sorted(out): print(k, out[k])
