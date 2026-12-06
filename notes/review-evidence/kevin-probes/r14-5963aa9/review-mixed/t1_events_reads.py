"""X1: foreign stockout event attached to view(h1) and to a message reply (delivery asserted)."""
import sys, io, contextlib
V = sys.argv[1] if len(sys.argv) > 1 else 'new'
sys.argv = ['x', V]
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    import t1_events as T
e = T.ev(kind='stockout', target={'product_id': 'h3', 'sku': 'h3-r'}, old_price=399.0)
T.case('E4b foreign event on view(h1); natural', 'BUY h1-r', T.FW('normal', extra_events=[('view', None, e, T.off('h3', 'h3-r'))]))
T.case('E4c foreign event on message reply; natural', 'BUY h1-r', T.FW('normal', extra_events=[('message', None, e, T.off('h3', 'h3-r'))]))
class MW(T.FW):
    def handle(self, name, args):
        out = super().handle(name, args)
        if name == 'message' and isinstance(out, str) and not getattr(self, 'mdone', False):
            self.mdone = True; out = {'reply': out, 'market_event': dict(e)}; T.off('h3', 'h3-r')(self)
        return out
T.case('E4c2 foreign event on message reply wrapped {reply, market_event}', 'BUY h1-r', MW('normal'))
