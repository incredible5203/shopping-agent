"""X1: message tool declares response_schema {type:string}; recorded plain-string reply. Placement under function and top level."""
from h1 import *
class SW(W1):
    def __init__(self, where, **kw):
        super().__init__('normal', **kw)
        for t in self.tools:
            if t['function']['name'] == 'message':
                if where == 'function': t['function']['response_schema'] = {'type': 'string'}
                if where == 'top': t['response_schema'] = {'type': 'string'}
for where in (None, 'function', 'top'):
    for v in ('v14', 'new'):
        w, wf = go(SW(where), v)
        print('schema at %-9s %-4s -> orders=%s steps=%d msgs=%d diag=%s' % (where, v, w.orders, len(w.calls), len(w.messages), [d[:60] for d in wf.diagnostics[-1:]]))
