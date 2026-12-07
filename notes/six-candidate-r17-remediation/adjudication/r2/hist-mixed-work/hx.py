"""Exploration helper (scratch): per-episode control vs current view of one historical invocation.
usage: python3 -I hx.py INV [all|req] [maxlen]"""
import gzip, json, sys
RUN = '/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/release-historical/'
PURCHASE = {'Finish', 'buy_listing', 'place_test_order', 'place_trolley_order', 'settle_trolley', 'checkout_trolley', 'checkout',
            'place_order', 'buy', 'purchase', 'commit_order', 'submit_order', 'confirm_order'}


def trace(side, inv):
    return json.load(gzip.open(f'{RUN}{side}/{inv:04d}.trace.json.gz'))


def osum(e):
    w = e.get('world') or {}
    out = []
    for od in w.get('orders') or []:
        if isinstance(od, dict) and 'lines' in od:
            out.append([(l.get('pid') or l.get('id') or l.get('product_id'), l.get('sku') or l.get('variant'),
                         l.get('qty') or l.get('how_many') or l.get('quantity'), l.get('price_at_order') or l.get('price'))
                        for l in od['lines']] + ([('charged', od.get('charged'))] if 'charged' in od else []) + [('step', od.get('step'))])
        else:
            out.append(od)
    if not out:
        for t in e.get('terminal_calls') or []:
            out.append(('T', t.get('name'), json.dumps(t.get('args'))[:80], json.dumps(t.get('observation'))[:120]))
    return out


def dsum(e, n=200):
    return [((x.get('text') or '')[:n], json.dumps(x.get('reply'))[:n]) for x in e.get('dialogue') or []]


def seq(e):
    return [s[0] + ('(' + ','.join(str(v) for v in (s[1] or {}).values())[:30] + ')' if isinstance(s[1], dict) else '') for s in e.get('env_sequence') or []]


if __name__ == '__main__':
    inv = int(sys.argv[1]); mode = sys.argv[2] if len(sys.argv) > 2 else 'req'; n = int(sys.argv[3]) if len(sys.argv) > 3 else 160
    c = json.load(open(RUN + 'comparison.json'))
    rec = c['records'][inv]
    assert rec['index'] == inv
    cmp = {e['index']: e for e in ((rec.get('comparison') or {}).get('episodes') or [])}
    A, B = trace('control', inv)['episodes'], trace('current', inv)['episodes']
    print(rec['script'], rec['arguments'], 'eps', len(A), len(B))
    for i in range(max(len(A), len(B))):
        ce = cmp.get(i)
        if mode == 'req' and not (ce and ce.get('adjudication_required')):
            continue
        a = A[i] if i < len(A) else {}; b = B[i] if i < len(B) else {}
        print(f'--- ep {i} cat={ce and ce["category"]} id={(b.get("candidate") or {}).get("identity")} steps {a.get("env_steps")}->{b.get("env_steps")} inf {a.get("inference_calls")}->{b.get("inference_calls")}')
        print('  A ord', json.dumps(osum(a))[:n * 2])
        print('  B ord', json.dumps(osum(b))[:n * 2])
        da, db = dsum(a, n), dsum(b, n)
        if da == db:
            print('  dlg=', json.dumps(da)[:n * 3])
        else:
            print('  A dlg', json.dumps(da)[:n * 3]); print('  B dlg', json.dumps(db)[:n * 3])
        sa, sb = seq(a), seq(b)
        if sa != sb:
            print('  A seq', ' '.join(sa)[:n * 3]); print('  B seq', ' '.join(sb)[:n * 3])
