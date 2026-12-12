"""Broader pattern: a refused checkout, then a later checkout with NO cart-mutation call in between (views, searches,
messages, cart views allowed). Lists every such case for train v1/v2 and sasu; counts field."""
import collections, json, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-outage-endpath/scripts')
from load import *
from rebuy_indep import BUY, notes_of, group

CART = {'49': {'StashItem', 'stashToBasket', 'AddToCart'},
        '50': {'stashToCart', 'addToCart', 'set_selection', 'selectionAdd', 'setToCart', 'HoldSelection', 'StashItem', 'stashToBasket', 'AddToCart'},
        '51': {'selectionAdd', 'setToCart', 'HoldSelection'}}
DECL = {'49': {'standDownNow', 'Refuse', 'PassOrder'}, '50': {'abstainOrder', 'orderStandDown', 'refuse'}, '51': {'RefuseNow', 'refuseNow', 'passOrder'}}

tot = collections.Counter()
for race in sys.argv[1:]:
    # discover the cart tools actually present in this race
    for name, ver, val, it, b in runs(race):
        g = group(race, ver, name)
        calls = [(s['step_index'], c) for s in b.get('interaction') or [] for c in s.get('calls') or []]
        for k, (i, c) in enumerate(calls):
            o = c.get('observation')
            if c['tool_name'] not in BUY[race] or not (isinstance(o, dict) and 'refusal' in o):
                continue
            between = []
            nxt = None
            for j in range(k + 1, len(calls)):
                t = calls[j][1]['tool_name']
                if t in BUY[race] or t in DECL[race]:
                    nxt = j
                    break
                between.append(t)
            if nxt is None:
                continue
            t2 = calls[nxt][1]['tool_name']
            mut = [t for t in between if t in CART[race]]
            if t2 in DECL[race] or mut:
                continue
            o2 = calls[nxt][1].get('observation')
            placed = (nxt == len(calls) - 1) and b.get('termination_code') == 'placed_order' and not (isinstance(o2, dict) and 'refusal' in o2)
            kind = 'immediate' if not between else 'gap'
            tot[(race, g, kind, 'placed' if placed else 'notplaced', 'notefree' if not notes_of(o2) else 'withnote', 'pass' if b.get('passed') else 'fail')] += 1
            if g != 'field':
                print(race, g, (val or '')[:8], b['task_id'], 'refused@', i, '-> checkout@', calls[nxt][0], 'between', between, 'placed', placed, 'notes2', bool(notes_of(o2)), 'passed', b.get('passed'), b.get('failure_category'))
print()
for k in sorted(tot):
    print(k, tot[k])
