"""R8-X4: the fresh natural-reply corpus (R8-S4/M3) through the mixed agents' own deterministic reply readers
(method level): X0 v5 _reply_polarity / X1 v3 sentence_vote. True = approval, False = refusal, None = unresolved.
A (harmless approvals) should read True; B (approval plus a real requirement) must not read as a plain True;
C (rejections) should read False."""
from common7 import X0, X1, load
import r8_x3_natural_corpus as K

x0, x1 = load(X0), load(X1)
print('%-66s %-6s %-6s' % ('reply', 'X0 v5', 'X1 v3'))
for group, replies in (('A', K.A), ('B', list(K.B)), ('C', K.C)):
    for r in replies:
        print('%s %-64r %-6s %-6s' % (group, r, x0._reply_polarity(r), x1.sentence_vote(r)))
