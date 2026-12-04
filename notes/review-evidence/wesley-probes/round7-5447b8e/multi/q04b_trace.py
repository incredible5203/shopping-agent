"""Q04b: full action trace of Q04 case A (cost acquisition) and B (No) for both files."""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from h7 import *
import q04_before_cart as Q4
for agent in AGENTS:
    for label, kw, objective in Q4.CASES[:3]:
        w = Q4.CartWorld(Q4.PRODUCTS, Q4.Q, max_steps=40, **kw)
        r = run(agent, w, Q4.cart_contract(objective), interpret=interpreter({'Yes.': ('yes', []), 'No.': ('no', []), 'No preference.': ('unknown', [])}), fake_clock=True, tick=0.01)
        line(f'Q04b {label}', r)
        seq = acts(r, 60)
        compact = []
        for a in seq:
            if compact and compact[-1][0] == a: compact[-1][1] += 1
            else: compact.append([a, 1])
        print('      ', ' | '.join(a + (f' x{n}' if n > 1 else '') for a, n in compact))
        print('       events:', [ (e.get('event'), (e.get('reason') or '')[:80]) for e in r.events if e.get('event') not in ('inference','action_outcome')][-6:])
