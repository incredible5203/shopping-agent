"""R10-M4: held-out budget phrases (heldout10) on the recorded TF6 request. Inclusive: h1-r; strict: the 459 BL22B
variants are excluded, so the red QX9 h3-r (399) is the best remaining choice.
R8-M1: inclusive budget wording on the recorded TF6 request (q12 world). Only the budget phrase changes.
Recorded request: 'I need headphones at or below 459 PHP, in stock. I strongly prefer the red BL22B. ...'
h1-r (red BL22B, 459), h2-b (beige BL22B, 459), h3-r (red QX9, 399). Correct with no stockout: h1-r."""
import sys as _sys, copy
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from h7 import *
import q12_end_to_end as Q
import os as _os
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import heldout10 as H10

P6 = [Q.vprod('h1', 'BL22B headphones red', 'h1-r', 459, color='red', model='BL22B'), Q.vprod('h2', 'BL22B headphones beige', 'h2-b', 459, color='beige', model='BL22B'),
      Q.vprod('h3', 'QX9 headphones red', 'h3-r', 399, color='red', model='QX9')]
for agent in AGENTS:
    for phrase in H10.INCLUSIVE + H10.STRICT:
        query = Q.TF6Q.replace('at or below 459 PHP', phrase)
        w = Q.TF6World(copy.deepcopy(P6), query, stockout_on_add=None, shopper=lambda t, w: 'No preference.', max_steps=30)
        r = run(agent, w, Q.tf6_contract(), relate=Q.tf6_relate, fake_clock=True)
        got = (w.order or {}).get('sku')
        want = 'h1-r' if phrase in H10.INCLUSIVE else 'h3-r'
        Q.summary(f'R10 TF6 "{phrase}"', r, ('CORRECT ' if got == want else 'WRONG ' if got else 'no-finish ') + str(got) + f' (want {want})')
