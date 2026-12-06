"""X0 fresh envelopes on the TF6 fixture (membership/approval replies 'Yes.' wrapped). Usage: p0_env.py"""
from common0 import *
from shapes15 import SHAPES
orig = RecordedTF6World.handle
CUR = {}
def handle(self, name, args):
    out = orig(self, name, args)
    if name == 'message': return CUR['shape'](out['reply'])
    return out
RecordedTF6World.handle = handle
tot = {}
for kind, label, shape in SHAPES:
    CUR['shape'] = shape; row = []
    for v in ('v17', 'v18'):
        CAPS.clear()
        w, _, _ = quiet_run(RecordedTF6World('normal'), v, trigger=False, model_field='@title', coverage_claim=True, real_search=False)
        good = (w.outcome.startswith('BUY')) if kind != 'S' else not w.outcome.startswith('BUY')
        t = tot.setdefault((kind, v), [0, 0]); t[0] += good; t[1] += 1
        row.append('%s:%s/%dsteps/%dmsg' % (v, w.outcome, len(w.calls), len(w.messages)))
    print('%s %-52s %s' % (kind, label, '  '.join(row)))
for (k, v), (a, b) in sorted(tot.items()): print('TOTAL X0 %s %s %d/%d' % (k, v, a, b))
