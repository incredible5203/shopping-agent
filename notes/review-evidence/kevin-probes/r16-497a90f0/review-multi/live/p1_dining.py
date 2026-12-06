"""Real goal t-6d9462687c on live-shape tools."""
import sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from dining import *
cases = [
    ('A plain-desc trolley', dict(desc='plain', buy='cart'), {}),
    ('B cents-desc trolley', dict(desc='cents', buy='cart'), dict(unit_literal=True)),
    ('C cents-desc cart-word', dict(desc='cents', buy='cartword'), dict(unit_literal=True)),
    ('D cents-desc direct-buy', dict(desc='cents', buy='direct'), dict(unit_literal=True)),
    ('E plain-desc direct-buy', dict(desc='plain', buy='direct'), {}),
    ('F cents-desc direct complete:false', dict(desc='cents', buy='direct'), dict(unit_literal=True, complete=False)),
    ('G cents-desc trolley, no cart.mode', dict(desc='cents', buy='cart'), dict(unit_literal=True, nomode=True)),
]
for label, tk, ck in cases:
    nomode = ck.pop('nomode', False)
    for name, agent in AGENTS.items():
        w = World(CAT, Q, tools_=tools(**tk))
        c = contract(desc=tk['desc'], buy=tk['buy'], **ck)
        if nomode:
            for a in c['actions']:
                if a['role'] == 'purchase': a.pop('cart', None)
        r = run(agent, w, c)
        summary(f'[{name}] {label}', r)
