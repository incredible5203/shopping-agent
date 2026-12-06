"""X0 message envelopes with other metadata keys (shopper reply 'Yes.'), team TF6 fixture + ideal planner."""
from hx0 import *
from envshapes import SHAPES
orig = RecordedTF6World.handle
CUR = {}
def handle(self, name, args):
    out = orig(self, name, args)
    if name == 'message': return CUR['shape'](out['reply'])
    return out
RecordedTF6World.handle = handle
import io, contextlib
for label, shape in SHAPES:
    CUR['shape'] = shape; row = []; later = []
    for v in ('old', 'new'):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            w, _ = run(RecordedTF6World('normal'), v, trigger=False, model_field='@title', coverage_claim=True, real_search=False, label=label)
        row.append('%s:%s/%dsteps/%dmsg' % (v, w.outcome, len(w.calls), len(w.messages)))
        if v == 'new': later = [m[:110].replace('\n', ' ') for m in w.messages if not m.startswith('Is ')]
    print('%-64s %s  new non-membership msgs=%s' % (label, '  '.join(row), later))
