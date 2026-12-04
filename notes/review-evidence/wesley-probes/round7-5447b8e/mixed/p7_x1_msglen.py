"""R7-X1 approval text length: v2 renders title + every tested field (incl. @stock) into flexible approval text.
Suite world, generic item with colour/@stock tests and the LED test added; prints full and compact lengths, and
the v1 text, then runs the suite world at maxLength 60/100/120 (generic kind, approval duty) on v1 and v2."""
from common7 import X1, old_path, load
from x1world import SuiteWorld, Shopper, run, summary, catalogue


def texts(M):
    w = SuiteWorld(generic=True)
    wf = M.TransactionWorkflow(w.episode()['environment']['policy_view'])
    g = w.goals()
    g['tests']['bulb'] = {'item': '1', 'field': 'bulb type', 'op': 'eq', 'value': 'LED', 'hard': True, 'quote': 'desk lamp'}
    wf.install({'goals': g, 'interfaces': w.interfaces()})
    row = catalogue()['L02']
    wf.listings[('L02', '')] = {'attributes': row['attributes'], 'title': row['title'], 'price': 2400, 'currency': 'US cents', 'stock': 2, 'seller': None,
                                'opened': True, 'step': 1, 'source': 's1', 'raw': row, 'units': {}}
    action = {'tool': 'message_shopper', 'args': {'message': ''}, 'question': {'kind': 'approval', 'duty': 'approval'}, 'lines': [{'id': 'L02', 'sku': '', 'quantity': 1, 'item': '1'}]}
    interface = wf.interface('message_shopper', action['args'])
    out = [wf.scoped_message(action, interface)]
    try:
        out.append(wf.scoped_message(action, interface, compact=True))
    except TypeError:
        pass
    return out


if __name__ == '__main__':
    for tag, path in (('v1', old_path('x1')), ('v2', X1)):
        for t in texts(load(path)):
            print('%s %3d chars: %s' % (tag, len(t), t))
    for L in (60, 100, 120):
        for tag, path in (('v1', old_path('x1')), ('v2', X1)):
            w = SuiteWorld(generic=True, max_length=L)
            M, d, t, e, c = run(w, path=path)
            s = summary(w, t, e, c)
            print('maxLength=%-3d %s bought=%-7s steps=%-2d msgs=%d calls=%d diags=%s' % (L, tag, s['bought'] or '-', s['steps'], s['messages'], s['model_calls'], s['last_diags'][-1:]))
