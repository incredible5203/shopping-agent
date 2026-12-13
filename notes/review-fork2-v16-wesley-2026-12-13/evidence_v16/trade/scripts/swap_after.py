"""Part 1 detail: what happened after each pick_swap event (model turns touching the old or new line; code events).
Usage: python3 -I -B swap_after.py"""
import sys; sys.dont_write_bytecode = True
import glob, json, os
EV = '/work/_tensor/oro/private/oro/forks/fork_2/eval'
for f in sorted(glob.glob(EV + '/run*/events/*.json')):
    ev = json.load(open(f))
    ev = ev if isinstance(ev, list) else ev.get('trace') or []
    for i, e in enumerate(ev):
        if e.get('kind') != 'pick_swap':
            continue
        old, new = e['line'], e['best']
        print('==', f.split('/eval/')[1][:60], old, '->', new)
        for x in ev[i + 1:]:
            k = x.get('kind')
            if k == 'turn':
                cs = [c['name'] + c.get('arguments', '')[:90] for c in x.get('calls') or []]
                touch = [c for c in cs if old in c or new in c or 'purchase' in c or 'checkout' in c or 'buy' in c.lower() or 'order' in c.lower()]
                print('   turn:', (x.get('text') or '')[:160].replace('\n', ' '), '|', touch)
            elif k in ('end', 'calls'):
                if k == 'end':
                    print('   end', x.get('steps'))
            else:
                s = json.dumps({kk: vv for kk, vv in x.items() if kk not in ('at',)})
                if old in s or new in s or k in ('check', 'review', 'cart_review', 'notation_swap', 'pick_swap', 'silent_search', 'proven_order', 'refused', 'end_refused'):
                    print('   ev:', s[:220])
                else:
                    print('   ev:', k)
