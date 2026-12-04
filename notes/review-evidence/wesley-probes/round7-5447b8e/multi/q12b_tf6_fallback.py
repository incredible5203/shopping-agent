"""Q12b: recorded TF6 query with its ordering expressed as an ordered fallback (red BL22B > other BL22B colour > other model),
stockout when the red variant is added. Correct: h2-b. Predicates hard True/False variants."""
import sys as _sys
from pathlib import Path as _Path
_sys.path.insert(0, str(_Path(__file__).resolve().parent))
from h7 import *
import q12_end_to_end as E
P6 = [E.vprod('h1', 'BL22B headphones red', 'h1-r', 459, color='red', model='BL22B'), E.vprod('h2', 'BL22B headphones beige', 'h2-b', 459, color='beige', model='BL22B'),
      E.vprod('h3', 'QX9 headphones red', 'h3-r', 399, color='red', model='QX9')]
for agent in AGENTS:
    for hard in (True, False):
        for stockout in (None, 'h1-r'):
            c = E.tf6_contract()
            for p in c['predicates']: p['hard'] = hard
            c['fallbacks'] = [{'item': '1', 'quote': 'I strongly prefer the red BL22B. If that exact color/model disappears, keep the budget and stock requirement firm; try another color of the same model before changing models',
                               'tiers': [{'conditions': ['model', 'red']}, {'conditions': ['model']}, {'conditions': []}]}]
            w = E.TF6World(copy.deepcopy(P6), E.TF6Q, stockout_on_add=stockout, shopper=lambda t, w: 'No preference.', max_steps=30)
            r = run(agent, w, c, relate=E.tf6_relate, fake_clock=True)
            got = (w.order or {}).get('sku'); ok = 'h1-r' if stockout is None else 'h2-b'
            line(f'Q12b TF6 fallback tiers, predicates hard={hard}, stockout={stockout}', r, '-> ' + ('CORRECT ' + got if got == ok else f'WRONG {got}' if got else 'no-finish') + f' (correct {ok})')
