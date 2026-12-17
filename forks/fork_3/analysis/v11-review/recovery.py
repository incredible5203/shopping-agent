"""Public stock and first-quote trials. No miner edits, live store or model calls."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parents[1]
HELPER = BASE / 'v10-build/evidence_tests.py'
assert __debug__ and sha256(HELPER.read_bytes()).hexdigest() == '59697541e017d82f849b964803f2d68ef1705952f8ba63a86fd1d728ed974bed'
h = runpy.run_path(str(HELPER))
assert all(h['digest'](BASE / path) == pin for path, pin in h['PINS'].items())
PINS = {
    'v10': '08e45cd77673df6c7346e851d49646bc128a0877ed8e131e78b76752f1809dcb',
    'core': '876a20d82b3ea03f87f2ad7a0ae6e769e7eeb7d69f0a87349d3d3b9ef19c6bea',
    'evidence': '8b0d942cf7520a3a10b531c82931c381c02fdb7a5f48819f2a2259f62c00a57c',
    'schedule': '044f55f0e4adcdb94516d59f9b654970008db54a2830bfb9447fb246bb800940',
    'v11': '28a03ce02657f11f067da85e0b8ed5ade3d55b27e4ef1b31a707f1b1b21a853c'
}


def stock(f, case, notice, doc, meta, bad):
    s = f['basket']()
    s.cart_lines['C200'] = 1
    s.brief.update(budget_unit='US cents')
    s.budget = 30
    s.full['C202'] = s.rows['C202'] = dict(s.rows['C200'], sku='C202', price=12)
    s.seen_order.append('C202')
    h['add_tool'](f, s, 'cart_view', 'read_cart', doc)
    view = dict(lines=[dict(sku=i, stock=i=='B100', quantity=q) for i, q in s.cart_lines.items()], **meta)
    store = h['Store'](f, s, notice, lambda c: sum(s.rows[i]['price']*q for i,q in c.items()), lambda: view)
    store.refuse(s)
    assert s.act('read_cart', {})
    event = s.incidents[-1]
    obs = dict(minimum=event.get('minimum'), proof=event.get('inventory'), unresolved=sorted(event['stock']))
    h['patch_cart'](s, 'C200', 0)
    h['patch_cart'](s, 'C202', 1)
    # Isolate permission at the last step. Do not let a second read change the evidence.
    s.max_steps = s.step + 1
    obs['risks'] = s.checkout_risks()
    s.act('order', {})
    assert s.left() >= 0 and store.attempts[0] == {'B100': 1, 'C200': 1}
    if len(store.attempts) > 1:
        assert store.attempts[1:] == [{'B100': 1, 'C202': 1}]
    wire = [e['action']['name'] for e in store.events]
    return dict(case=case, **obs, wire=wire, expected_retry=not bad, retried=len(store.attempts)>1)


def stocks(f):
    v, a = h['VIEW'], h['STOCK']
    # In the explanatory and cached cases only the cart contract changes.
    for r in [
        ('plain', a, v, {}, False),
        ('one of', 'One of the items has sold out.', v, {}, False),
        ('both', 'Both items have sold out.', v, {}, True),
        ('display', a, v+' Ribbon is display information.', {'ribbon':'blue'}, False),
        ('partial', a, v, {'partial':True}, True),
        ('explanatory', a, v+' No purchase is made by this read.', {}, False),
        ('cached', a, 'Read cached stock. Current stock is unavailable.', {}, True),
    ]:
        yield stock(f, *r)


def first(f, steps, result, route):
    s = f['basket']()
    s.items = s.items[:1]
    s.request = 'Buy one red bowl for at most 11 US cents.'
    s.budget = 11
    s.brief.update(budget_unit='US cents')
    h['add_tool'](f, s, 'cart_view', 'read_cart', h['VIEW']+' Each new quote_revision supersedes the last and binds checkout.')
    table = dict(lines=[dict(item_id='B100', quantity=1, price=10)], cart_id='A', quote_revision=2, total=10)
    # A confirmed quantity write with a conflicting amount. No earlier view.
    s.cart_lines.clear()
    setup = f['Router'](store=dict(set_qty=(dict(table, total=12, quote_revision=1),False)))
    f['proxy'].ProxyClient.post_verbose = staticmethod(setup)
    h['patch_cart'](s, 'B100', 1)
    assert setup.actions == ['set_qty'] and s.cart_lines == {'B100': 1}
    assert s.invoice and not s.receipt() and not s.__dict__.get('cart_pending')
    if result == 'over':
        table.update(total=12, tax=2)
    if result == 'stale':
        table.update(quote_revision=0)
    if result == 'unknown':
        table.update(total='unknown')
    s.max_steps = s.step + steps
    router = f['Router'](store=dict(read_cart=(table,False), order=(dict(ordered=True),True),
                                     decline=(dict(declined=True),True)))
    f['proxy'].ProxyClient.post_verbose = staticmethod(router)
    if route == 'read then finish':
        assert s.act('read_cart', {})
    if route == 'direct':
        s.act('order', {})
    else:
        s.finish()
    assert s.left() >= 0 and len(router.actions) <= steps
    assert router.actions.count('order') == int('order' in router.actions)
    return dict(steps=steps, result=result, route=route, wire=router.actions, left=s.left(),
                due=s.receipt().get('due'), model_calls=router.model_calls)


def main(paths):
    assert len(paths) == len(PINS)
    out = {}
    for (name, pin), path in zip(PINS.items(), paths):
        assert h['digest'](Path(path)) == pin
        sys.argv = [sys.argv[0], path]
        f = runpy.run_path(str(BASE / 'v4-build/guard_fixtures_v4.py'), run_name='fixture')
        rows = [first(f,n,r,w) for n in (1,2,3) for r in ('valid','over','stale','unknown')
                for w in ('direct','finish','read then finish') if n>1 or w!='read then finish']
        assert not any('order' in x['wire'] and x['result']!='valid' for x in rows)
        out[name] = dict(sha256=pin, stock=list(stocks(f)), first=rows)
    print(json.dumps(out, sort_keys=True, separators=(',', ':')).replace('},{', '},\n{'))


if __name__ == '__main__':
    main(sys.argv[1:])
