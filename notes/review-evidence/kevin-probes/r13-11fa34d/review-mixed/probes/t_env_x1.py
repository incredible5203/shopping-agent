"""X1 message envelopes with other metadata keys (shopper says 'Yes.'); last two rows carry substantive siblings (must not be dropped)."""
from hx1 import *
from envshapes import SHAPES
import model as M
for label, shape in SHAPES:
    row = []; leak = ''
    for v in ('old', 'new'):
        m = load(v); w = RealTF6World('normal', shopper=lambda text, s=shape: s('Yes.'))
        run(m, w, TModel(w, lambda q: M.goals('plain', q)))
        row.append('%s:%s/%dsteps/%dmsg' % (v, w.orders[0] if w.orders else 'none', len(w.calls), len(w.messages)))
        if v == 'new': leak = [x[:100] for x in w.messages[1:3]]
    print('%-64s %s  new later msgs=%s' % (label, '  '.join(row), leak))
