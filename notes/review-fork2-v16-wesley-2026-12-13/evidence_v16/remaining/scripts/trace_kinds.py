"""Count trace event kinds across local smoke runs 53-73 (events/*.json)."""
import json, glob, os, re, collections, sys
sys.dont_write_bytecode = True
EV = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
want = ['decline_proven_basket', 'decline_bought', 'proven_order', 'proven_order_no_room', 'cart_rebuilt', 'rebuilt_buy', 'surplus_dropped', 'review_unproven', 'refusal_stands', 'pick_swap', 'silent_search', 'code_gate', 'late_decline_held', 'forced_refuse', 'decline_filled', 'review_bought_held', 'swap_refused']
c = collections.Counter(); moved = collections.Counter()
for d in sorted(glob.glob(EV + '/run*')):
    m = re.match(r'run(\d+)', os.path.basename(d))
    if not m or int(m.group(1)) < 53: continue
    for f in glob.glob(d + '/events/*.json'):
        try: ev = json.load(open(f))
        except Exception: continue
        for e in ev:
            k = e.get('kind') if isinstance(e, dict) else None
            if k in want:
                c[k] += 1
                if k == 'decline_filled': moved[('decline_filled', e.get('filled'))] += 1
                if k == 'pick_swap': moved[('pick_swap moved', e.get('moved'))] += 1
for k in want: print(k, c[k])
print(dict(moved))
