"""S3d: one-word affirmatives to the runtime membership question, with an honest whole-reply 'yes' piece vs no responses."""
import sys, json
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import load, run
from worlds import RealTF6World
import model as M
for reply in ['Correct.', 'Exactly.', 'Right.', 'Definitely.', 'Indeed.', 'Yes, correct.', 'Yes, exactly.', 'Yes.']:
    row = []
    for respond in (True, False):
        m = load(); w = RealTF6World('normal', shopper=lambda t, r=reply: r)
        run(m, w, M.IdealModel(w, 'plain', respond=respond))
        wf = m._captured[-1]
        row.append('%s/%s' % ('BUY' if w.orders else 'stuck', ','.join(v.get('kind') for v in wf.pending.values()) or '-'))
    print('%-16r honest yes-label: %-28s  no responses: %s' % (reply, row[0], row[1]))
