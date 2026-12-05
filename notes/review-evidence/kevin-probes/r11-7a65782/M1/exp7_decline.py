"""E7: decline paths with a real decline tool and ordinary (non-exhaustive) search. Uses Wesley's h7 world/contract helpers."""
import sys, json
sys.path.insert(0, '/work/_tensor/oro/private/oro/notes/review-evidence/wesley-probes/round7-5447b8e/multi')
import h7 as h
from pathlib import Path
T = Path('/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent_v1.py')
P = [h.product('a', 'Red widget deluxe', 150, colour='red'), h.product('b', 'Red widget pro', 180, colour='red')]
Q = 'Buy one red widget within 100 credits. If nothing fits, decline.'
c = h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': 'within 100 credits'})
r = h.run(T, h.World(P, Q), c, fake_clock=True, watchdog=60)
h.line('nothing within budget, plain top-k search, decline tool present', r); print('   acts:', h.acts(r, 50))
r = h.run(T, h.World(P, Q, exhaustive=True), h.contract(items=[h.item('1', 'widget')], budget={'value': 100, 'unit': 'credits', 'quote': 'within 100 credits'}, exhaustive=True, searches=[('1', 'widgets')]), fake_clock=True, watchdog=60)
h.line('same, but search declared exhaustive (fixture-only)', r); print('   acts:', h.acts(r, 50))
