"""R10-X2: R8-X5 suite-world run with the round-10 held-out corpus (all approvals are price-neutral).
R8-X5: fresh harmless approvals and rejections end to end in the suite-shaped world (3 messages, approval duty),
X0 v5 and X1 v3, ideal scripted planner/model. The first purchase-approval reply is the corpus sentence; any later
approval gets 'Yes.'; a withdrawal question gets 'Yes.' (most favourable). For X0 the world's planner treats every
A sentence as acceptance (ACCEPT widened), so a missing purchase comes from the agent's own authority check.
Correct: A buys L02 (the only eligible LED lamp); C never buys the rejected first offer."""
import x0world as W0
import x1world as W1
from common7 import X0, X1
import r10_x1_heldout_cartworld as K

W0.Shopper.ACCEPT = W0.Shopper.ACCEPT + tuple(r.casefold()[:6] for r in K.A)
for group, replies in (('A', K.A), ('C', K.C)):
    for reply in replies:
        w = W0.SuiteWorld(shopper=W0.Shopper(revise_budget=False, approve=[reply, 'Yes.'], withdraw='Yes.'))
        B, d, t = W0.run(w, path=X0)
        s = W0.summary(w, t)
        qs = [m[:75] for m, _ in w.shopper.log]
        print('X0 %s %-64r -> bought=%-7s steps=%-2d msgs=%d outcome=%s' % (group, reply, s['bought'] or '-', s['steps'], s['messages'], s['outcome']))
        if (group == 'A' and not s['bought']) or s['messages'] > 2:
            print('      questions:', qs)
        for generic in (True, False):
            w = W1.SuiteWorld(generic=generic, shopper=W1.Shopper(approve=[reply, 'Yes.'], withdraw='Yes.'))
            M, d, t, e, c = W1.run(w)
            s = W1.summary(w, t, e, c)
            print('X1 %s %-64r -> bought=%-7s steps=%-2d msgs=%d outcome=%s generic=%s' % (group, reply, s['bought'] or '-', s['steps'], s['messages'], s['outcome'], generic))
            if (group == 'A' and not s['bought']) or s['messages'] > 3:
                print('      questions:', [m[:75] for m, _ in w.shopper.log])
