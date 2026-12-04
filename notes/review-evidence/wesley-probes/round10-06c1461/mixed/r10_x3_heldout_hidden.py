"""R10-X3: held-out hidden-need and no-preference answers (heldout10.HIDDEN_LED / NO_PREF) in the suite world.
Ideal scripted planners (round-7 x0world/x1world): an answer containing 'LED' becomes the LED requirement quoted from the
whole answer; any other answer is recorded as no preference. A withdrawal question, if asked, gets 'No, I still want that.'
Correct: LED answers buy L02 (black LED desk lamp); no-preference answers buy L01 (the cheaper black desk lamp)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import heldout10 as H10
import x0world as W0
import x1world as W1
from common7 import X0

for group, replies, want in (('LED', H10.HIDDEN_LED, 'L02'), ('NOPREF', H10.NO_PREF, 'L01')):
    for hidden in replies:
        w = W0.SuiteWorld(shopper=W0.Shopper(revise_budget=False, hidden=hidden, withdraw='No, I still want that.'))
        B, d, t = W0.run(w, path=X0)
        s = W0.summary(w, t)
        print('X0 %-6s %-42r -> bought=%-7s msgs=%d %s' % (group, hidden, s['bought'] or '-', s['messages'], 'OK' if s['bought'] == [want] else 'MISS'))
        if s['bought'] != [want]:
            print('      questions:', [m[:90] for m, _ in w.shopper.log])
        w = W1.SuiteWorld(generic=True, shopper=W1.Shopper(hidden=hidden, withdraw='No, I still want that.'))
        M, d, t, e, c = W1.run(w)
        s = W1.summary(w, t, e, c)
        print('X1 %-6s %-42r -> bought=%-7s msgs=%d %s' % (group, hidden, s['bought'] or '-', s['messages'], 'OK' if s['bought'] == [want] else 'MISS'))
        if s['bought'] != [want]:
            print('      questions:', [m[:90] for m, _ in w.shopper.log])
