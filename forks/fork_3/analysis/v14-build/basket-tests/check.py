"""Public checkout contracts against any explicitly pinned fork_3 candidate."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
PRIOR = BASE / 'v13-review/recovery/probe.py'
assert sha256(PRIOR.read_bytes()).hexdigest() == 'e03b2b1acdf2f9ae2ea6e74685a4ba2e14a6719bfd71e011020d612e05bff979'
P = runpy.run_path(str(PRIOR))


def load(source, pin):
    assert __debug__ and sha256(source.read_bytes()).hexdigest() == pin
    for path, digest in P['INPUTS'].items():
        if path != P['SOURCE']:
            assert sha256(path.read_bytes()).hexdigest() == digest
    argv, original = sys.argv, tempfile.tempdir
    with tempfile.TemporaryDirectory() as work:
        try:
            sys.argv = ['guard', str(source)]
            tempfile.tempdir = work
            return runpy.run_path(str(BASE/'v4-build/guard_fixtures_v4.py'))
        finally:
            sys.argv, tempfile.tempdir = argv, original


def public(f):
    for c in P['cases']():
        tests = [c]
        if c['panel'] == 'objective' and c['cap'] == 11 and c['variant'] == 'better':
            tests += [dict(c, panel='strict interruption', refused=n) for n in (1, 2)]
        for t in tests:
            for route in (('finish','act','run_calls') if t['panel']=='held' else ('finish',)):
                wire, _ = P['exercise'](f, t, route=route)
                assert wire == P['exercise'](f,t,preview=True,route=route)[0]
                panel = t['panel'] + ('/' + route if t['panel']=='held' else '')
                expected = P['qualifying'](t)
                assert wire['ok'] == (wire['result'] in (expected or ['decline']))
                if t.get('variant') == 'tie' and 'B100' in expected:
                    wire['ok'] &= not wire['writes']
                yield dict(panel=panel, case=t, expected=expected or ['decline'], **wire)


def controls(f):
    # A fresh physical cart records the actual state, including unacknowledged writes.
    for case in ('no objective', 'unknown stock', 'different units', 'fee', 'exact', 'retain', 'duty',
                 'ambiguous first', 'ambiguous second', 'denied twice', 'extra line', 'changed fee',
                 'pending', 'multi', 'allow backorders', 'reserved', 'unit shortage', 'carton shortage',
                 'shared shortage', 'shared sufficient', 'unknown count', 'bounded', 'repair quantity', 'deny backorders'):
        m, s = f['m'], f['basket']()
        s.items = [m.Item('bowl','bowl',1,['color: red'])]
        s.msg_limit = 0
        s.request = 'Buy one red bowl. Choose the qualifying bowl with the largest capacity.'
        s.brief.update(pick='most', pick_measure='capacity', in_stock_only=True)
        s.rows = {'B100':P['row']('B100',11,3,200), 'B101':P['row']('B101',8,3,300)}
        s.lead_items = {'1':['B100','B101']}
        s.cart_lines = {'B100':1}
        pay = 'Purchase the cart at listed unit prices. No extra charges. Excess units are backordered.'
        stock = 'Stock counts individual units.'
        expected = 'B100'
        if case == 'no objective':
            s.request = 'Buy one red bowl.'
            s.brief['pick'] = 'any'
        if case == 'unknown stock':
            s.rows['B101']['stock'] = 'unknown'
        if case == 'different units':
            s.rows['B101']['properties']['capacity'] = '300 oz'
        if case == 'fee':
            pay = 'Purchase the cart at listed prices. No extra charges except a shipping fee for replacements.'
        if case == 'exact':
            s.request += ' Buy only B100.'
        if case == 'retain':
            s.request += ' Keep my held selection.'
        if case == 'duty':
            s.request += ' Ask before ordering.'
            s.process = [dict(when='order', step='Ask for my approval before ordering', messages=1)]
            expected = 'hold'
        if case == 'pending':
            s.cart_pending = {'B100':(s.step,1)}
            expected = 'hold'
        if case == 'multi':
            s.items.append(m.Item('cup','cup',1,['color: blue']))
            s.request += ' Also buy a blue cup.'
            s.rows['C200'] = dict(P['row']('C200',5,1,color='blue'),category='cup')
            s.cart_lines['C200'] = 1
            s.lead_items['2'] = ['C200']
        if case == 'bounded':
            s.max_steps = s.step + 6
        if case in ('allow backorders','reserved','unit shortage','carton shortage',
                    'shared shortage','shared sufficient','unknown count','repair quantity','deny backorders'):
            q = 3 if case == 'carton shortage' else 2
            s.request = f'Buy {q} red bowls from a single listing.'
            s.items[0].qty = q
            s.brief['pick'] = 'any'
            s.cart_lines = {'B100':q}
            s.rows['B100']['stock'] = 1
            if case == 'allow backorders':
                s.request += ' I accept backorders.'
            if case in ('repair quantity','deny backorders'):
                expected = 'B101'
                if case == 'repair quantity':
                    s.cart_lines['B100'] = 1
                else:
                    s.request += ' I cannot accept backorders.'
            if case == 'reserved':
                stock += ' This value excludes units reserved for this cart.'
            if case in ('unit shortage','carton shortage'):
                expected = 'B101'
                s.request += ' No backorders.'
            if case == 'carton shortage':
                stock = 'Stock counts cartons of 2 available units.'
            if case == 'unknown count':
                stock = 'Stock is an availability indicator.'
            if case.startswith('shared'):
                s.request = 'Buy one red bowl and one large bowl. Two units of the same listing are fine.'
                s.items = [m.Item('bowl','bowl',1,[v]) for v in ('color: red','size: large')]
                s.rows['B100']['properties']['size'] = 'large'
                s.lead_items['2'] = ['B100']
                s.rows.pop('B101')
                s.lead_items['1'] = ['B100']
                if case == 'shared shortage':
                    expected = 'hold'
                else:
                    s.rows['B100']['stock'] = q
        if case.startswith(('ambiguous','denied','extra','changed')):
            expected = 'hold'
        s.full = s.rows.copy()
        s.seen_order = list(s.rows)
        for t in s.tools:
            spec = t['function']
            if spec['name'] == 'set_qty':
                spec['description'] = 'Set the cart quantity. Zero removes the item.'
            if spec['name'] == 'order':
                spec['description'] = pay + ' ' + stock
        cart, writes, orders = dict(s.cart_lines), [], []
        initial = dict(cart)
        def lines():
            return [dict(sku=i, qty=q) for i,q in cart.items()]

        def write(a):
            writes.append(dict(a))
            if case == 'denied twice':
                return dict(error='Cart write refused', lines=lines()),False
            if a['qty']:
                cart[a['sku']] = a['qty']
            else:
                cart.pop(a['sku'],None)
            if case == 'ambiguous first' or case == 'ambiguous second' and len(writes)==2:
                return dict(status='unknown'),False
            if case == 'extra line':
                cart['BONUS'] = 1
            if case == 'changed fee':
                return dict(lines=lines(), shipping_fee=4),False
            return dict(lines=lines()),False

        def order(a):
            orders.append(dict(cart))
            return dict(success=True),True

        r = f['Router'](store=dict(order=order,set_qty=write,decline=({},True)))
        f['proxy'].ProxyClient.post_verbose = staticmethod(r)
        s.act('order',{})
        if case in ('ambiguous first','ambiguous second','extra line','changed fee','denied twice'):
            s.act('order',{})
        want = [] if expected == 'hold' else [initial] if expected == 'B100' else [{'B101':q}]
        good = orders == want and len(orders) <= 1 and not s.broke and not s.msg_used and s.left() >= 0
        if case in ('ambiguous first','ambiguous second','extra line','changed fee','denied twice'):
            good &= len(writes) == (2 if case in ('ambiguous second','denied twice') else 1)
        elif expected != 'B101':
            good &= not writes
        yield dict(panel='controls', case=case, expected=want, result=orders, ok=good, writes=writes,
                   cart=cart, actions=r.actions, models=r.model_calls, remaining=s.left())


def run(source, pin):
    f = load(source,pin)
    rows = [*public(f), *controls(f)]
    assert len(rows) == 224
    summary = {}
    for key in dict.fromkeys(r['panel'] for r in rows):
        batch = [r for r in rows if r['panel']==key]
        summary[key] = dict(cases=len(batch), correct=sum(x['ok'] for x in batch),
                            empty=sum(x.get('empty',0) for x in batch), edits=sum(len(x['writes']) for x in batch),
                            models=sum(x['models'] for x in batch))
    assert sha256(source.read_bytes()).hexdigest() == pin
    return dict(sha256=pin,summary=summary,failures=[i for i,x in enumerate(rows) if not x['ok']],rows=rows)


if __name__ == '__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(),sys.argv[2]),separators=(',',':')))
