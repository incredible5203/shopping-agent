"""R9: checks of three mixed claims in Kevin's round-3 assessment (notes/wesley-six-candidate-r3-assessment/mixed.md),
run against the unchanged e139b4b candidates with the round-8 mixed harness (../round8-e139b4b/mixed).
1. X0-A2 attribution: which clause of the hidden-need answer stays unresolved?
2. A price-matched approval ('Yes, 2400 US cents is fine.') in the suite world, where L02 costs 2400 US cents.
3. X1-A2: the whole-quote model proposes both eq(LED) and ne(halogen); comma-joined versus full-stop source."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'round8-e139b4b' / 'mixed'))
import x0world as W0
import x1world as W1
from common7 import X0, X1
import p7_x1_residual as R

print('--- 1. X0-A2 attribution (suite world, withdrawal answered "No, I still want that.")')
for hidden in ('Any bulb is fine, as long as it stays within my budget.', 'Any bulb is fine.', 'No preference. Keep it within my budget.', 'No preference.'):
    w = W0.SuiteWorld(shopper=W0.Shopper(revise_budget=False, hidden=hidden, withdraw='No, I still want that.'))
    B, d, t = W0.run(w, path=X0)
    s = W0.summary(w, t)
    print('X0 hidden=%-58r -> bought=%s msgs=%d outcome=%s' % (hidden, s['bought'] or '-', s['messages'], s['outcome']))
    if not s['bought']:
        print('      questions:', [m[:95] for m, _ in w.shopper.log])
print('--- 2. price-matched approval in the suite world (L02 costs 2400 US cents)')
W0.Shopper.ACCEPT = W0.Shopper.ACCEPT + ('yes, 24', 'perfec')
for reply in ('Yes, 2400 US cents is fine.', 'Perfect, please buy it.', 'Yes.'):
    w = W0.SuiteWorld(shopper=W0.Shopper(revise_budget=False, approve=[reply, 'Yes.'], withdraw='Yes.'))
    B, d, t = W0.run(w, path=X0)
    s = W0.summary(w, t)
    print('X0 approve=%-32r -> bought=%s msgs=%d outcome=%s' % (reply, s['bought'] or '-', s['messages'], s['outcome']))
    w = W1.SuiteWorld(generic=True, shopper=W1.Shopper(approve=[reply, 'Yes.'], withdraw='Yes.'))
    M, d, t, e, c = W1.run(w)
    s = W1.summary(w, t, e, c)
    print('X1 approve=%-32r -> bought=%s msgs=%d outcome=%s (generic)' % (reply, s['bought'] or '-', s['messages'], s['outcome']))
print('--- 3. X1-A2: both rules proposed with the whole quote; comma versus full stop')
R.CASES['LED only. I do not want halogen.'] = R.CASES['LED only, I do not want halogen.']
for reply in ('LED only, I do not want halogen.', 'LED only. I do not want halogen.'):
    print('proposed targets:', [t for _, t, _ in R.CASES[reply]])
    R.one(X1, 'v3', reply, 'whole', False)
