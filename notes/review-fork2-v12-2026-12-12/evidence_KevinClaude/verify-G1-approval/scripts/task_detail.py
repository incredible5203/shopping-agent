import sys, collections
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G1-approval/scripts')
from common2 import *
race, task = sys.argv[1], sys.argv[2]
eps = [e for e in load() if e['race'] == race and e['task'] == task]
print(len(eps), collections.Counter((e['cat'], e['term']) for e in eps))
for e in sorted(eps, key=lambda e: (str(e['cat']), e['agent'])):
    seq = []
    first_cart = None
    for k, s in enumerate(e['steps']):
        ro = role(s['tool'])
        if ro == 'cart' and first_cart is None:
            first_cart = k
        if ro == 'msg':
            seq.append(('M' + ('*' if first_cart is not None else ''), msg_text(s)[:150], str(s['reply'])[:90]))
        elif ro in ('cart', 'buy', 'decline'):
            seq.append((ro, '', ''))
    print(f"--- {group(e):8s} {e['agent'][:14]:14s} {e['validator'][:8]} {e['cat']} {e['term']} steps={e['nsteps']}")
    for x in seq:
        if x[0].startswith('M'):
            print(f"     {x[0]:3s} {x[1]}  ->  {x[2]}")
        else:
            print(f"     [{x[0]}]")
