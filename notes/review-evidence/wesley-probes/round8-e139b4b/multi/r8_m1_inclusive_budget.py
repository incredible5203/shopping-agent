"""R8-M1: inclusive budget wording on the recorded TF6 request (q12 world). Only the budget phrase changes.
Recorded request: 'I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. ...'
h1-r (red BL22B, 459), h2-b (beige BL22B, 459), h3-r (red QX9, 399). Correct with no stockout: h1-r."""
import sys as _sys, copy
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from h7 import *
import q12_end_to_end as Q

P6 = [Q.vprod('h1', 'BL22B headphones red', 'h1-r', 459, color='red', model='BL22B'), Q.vprod('h2', 'BL22B headphones beige', 'h2-b', 459, color='beige', model='BL22B'),
      Q.vprod('h3', 'QX9 headphones red', 'h3-r', 399, color='red', model='QX9')]
for agent in AGENTS:
    for phrase in ('at or below 459 PHP', 'at most 459 PHP', 'no more than 459 PHP', 'up to 459 PHP'):
        query = Q.TF6Q.replace('at or below 459 PHP', phrase)
        w = Q.TF6World(copy.deepcopy(P6), query, stockout_on_add=None, shopper=lambda t, w: 'No preference.', max_steps=30)
        r = run(agent, w, Q.tf6_contract(), relate=Q.tf6_relate, fake_clock=True)
        got = (w.order or {}).get('sku')
        Q.summary(f'R8 TF6 "{phrase}"', r, ('CORRECT ' if got == 'h1-r' else 'WRONG ' if got else 'no-finish ') + str(got))
