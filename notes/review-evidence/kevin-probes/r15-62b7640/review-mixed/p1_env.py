"""X1 fresh envelopes on the TF6 fixture (Kevin's t_env_x1 configuration). Usage: p1_env.py"""
from common1 import *
from shapes15 import SHAPES
import hx1, model as M
from worlds import RealTF6World
tot = {}
for kind, label, shape in SHAPES:
    row = []
    for v in ('v15', 'v16'):
        m = hx1.load(v); w = RealTF6World('normal', shopper=lambda text, s=shape: s('Yes.'))
        import io, contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            hx1.run(m, w, TModel(w, lambda q: M.goals('plain', q)))
        good = bool(w.orders) if kind != 'S' else not w.orders
        t = tot.setdefault((kind, v), [0, 0]); t[0] += good; t[1] += 1
        row.append('%s:%s/%dsteps/%dmsg' % (v, w.orders[0] if w.orders else 'none', len(w.calls), len(w.messages)))
    print('%s %-52s %s' % (kind, label, '  '.join(row)))
for (k, v), (a, b) in sorted(tot.items()): print('TOTAL X1 %s %s %d/%d' % (k, v, a, b))
