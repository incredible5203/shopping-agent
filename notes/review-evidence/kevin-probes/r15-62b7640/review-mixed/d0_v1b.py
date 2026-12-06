"""Instrument X0 v18 queue_stock_refresh during V1 (targetless stockout on view(h1))."""
import sys
from ew0 import *
import hx0
LOG = []
orig = hx0.load
def load2(v='new'):
    m = orig(v)
    oq = m.LivePlan.queue_stock_refresh
    def q(self):
        before = [ (t.get('tool_name'), t.get('args')) for t in self.work if t.get('kind') == 'refresh']
        oq(self)
        after = [ (t.get('tool_name'), t.get('args')) for t in self.work if t.get('kind') == 'refresh']
        key = ('h1', '')
        LOG.append((len(LOG), 'refresh_tasks=%s' % after, 'floor=%s' % self.offer_floors.get((*key, 'in_stock')), 'stock=%r' % (self.engine._field(key, '@stock')[0],),
                    'rep=%s' % dict(self.read_repetitions)))
    m.LivePlan.queue_stock_refresh = q
    return m
hx0.load = load2
w, s = run0(EW(act='view', sku=None, pid='h1', event=ev(target=DROP)), 'v18')
print(calls(w))
for row in LOG[:14]: print(row)
