"""Offline v8 cart checks. Run from private/oro with CANDIDATE SHA256."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import tempfile


# Each case specifies the prior confirmed count, fresh listing, resolved count
# and whether the store must confirm the count before checkout.
CASES = [
    (2, [{'qty': 1}, {'qty': 1}], (2, False)),
    (1, [{'qty': 1}, {'qty': 1}], (1, False)),
    (None, [{'qty': 1}, {'qty': 1}], (0, True)),
    (None, [{'qty': 1, 'line_id': 'a'}, {'qty': 1, 'line_id': 'b'}], (2, False)),
    (None, [{'qty': 1, 'line_key': 1}, {'qty': 1, 'line_key': 1}], (1, False)),
    (1, [{'qty': 1, 'rowId': 1}, {'qty': 2, 'rowId': 1}], (1, True)),
    (2, [{'qty': 0}], (0, False)),
    (2, [{'qty': 1, 'rowKey': 'x'}, {'qty': 1, 'rowKey': 'y'}, {'qty': 1, 'rowKey': 'x'}], (2, False)),
    (1, [{'LineNumber': 2}], (2, False)),
    (1, [{'lineNumber': 2}], (2, False)),
    (1, [{'qty': 2, 'price': 11, 'stock': 9, 'requested': 3}], (2, False)),
    (1, [{'qty': 1}, {'qty': 2}], (1, True)),
]


def basket(f, held=None, pending=False):
    s = f['basket']()
    s.rows['C2'] = dict(s.rows['C200'], sku='C2')
    if held is not None:
        s.cart_lines['C200'] = held
    if pending:
        s.cart_pending = {'C200': (s.step, 2)}
    return s


def view(s, *rows, **kw):
    s.step += 1
    s.cart_seen_at = s.step
    s.cart_view = {'lines': [dict(r, sku=r.get('sku', 'C200')) for r in rows], **kw}
    ids = s.cart_ids()
    assert 'C2' not in ids, ids
    return s.held_units('C200'), bool(getattr(s, 'cart_pending', {}))


def run(f):
    for held, rows, expected in CASES:
        for shown in (rows, list(reversed(rows))):
            s = basket(f, held)
            result = view(s, *shown)
            assert result == expected, (shown, result, expected)
            assert all(s.held_units('C200') == expected[0] for _ in range(3))
    print('Row cases in both directions passed', 2 * len(CASES))

    s = basket(f, 1, True)
    assert view(s, {'sku': 'B100', 'qty': 1}, partial=True) == (1, True)
    assert view(s, {'requested': 2, 'price': 11, 'stock': 4}) == (1, True)
    assert view(s, {'line_total': 22, 'subtotal': 22, 'tax': 1}) == (1, True)
    assert view(s, {'qty': 2, 'another_id': 'B100'}) == (1, True)
    assert view(s, {'qty': 2}, error='unavailable') == (1, True)
    # A new snapshot is required to settle both IDs in the ambiguous row.
    assert view(s, {'qty': 2}, {'sku': 'B100', 'qty': 1}) == (2, False)
    assert view(s, {'qty': 2}, summary=[dict(sku='C200', qty=1, price=11)]) == (2, False)
    s.cart_at = s.step + 1
    s.cart_lines = {'B100': 1}
    assert s.held_units('C200') == 0
    print('Pending changes, metadata, summary and older frames passed')

    s = basket(f, 1, True)
    s.roles['cart'] = 'edit'
    tool = f['tool']('edit', sku={'type': 'string'}, qty={'type': 'integer', 'minimum': 1},
                     action={'type': 'string', 'enum': ['add', 'remove']})
    s.schemas['edit'] = tool['function']['parameters']
    router = f['Router'](store={})
    f['proxy'].ProxyClient.post_verbose = router
    assert s.act('edit', dict(sku='C200', qty=1, action='add')) is None and not router.actions
    after = f['m']._cart_after
    remove = dict(sku='C200', qty=1, action='remove')
    assert after({'C200': 1}, s.schemas['edit']['properties'], s.rows, False, remove)[0] == {}
    replace = dict(lines=[dict(sku='C200', qty=n) for n in (2, 0)])
    assert after({'C200': 1}, {}, s.rows, False, replace)[0] == {}
    print('Direct pending increment blocked, removal and last-row overwrite passed')

    for keyed in (True, False):
        s = basket(f, 1)
        args = dict(sku='B100', qty=1)
        rows = [dict(sku='C200', qty=1, **({'rowId': key} if keyed else {})) for key in (1, 2)]
        confirmed = s.cart_took('set_qty', args, dict(lines=[args, *rows]))
        assert confirmed == keyed
        if confirmed:
            s.note_cart('set_qty', args)
            assert s.held_units('C200') == 2
        else:
            assert s.cart_pending
    print('Independent and ambiguous rows on another listing receipt passed')

    s = basket(f, 1)
    result = dict(lines=[dict(sku='B100', qty=1)], partial=True)
    assert not s.cart_took('set_qty', dict(sku='C200', qty=0), result) and s.cart_pending
    s = basket(f, 1, True)
    assert view(s, {'qty': 1}, {'qty': 1}) == (1, True)
    assert view(s, {'qty': 2}) == (2, False)
    print('Partial removal receipt and repeated pending units passed')

    s = basket(f, 1)
    s.roles['cart_view'] = 'view_cart'
    s.schemas['view_cart'] = f['tool']('view_cart')['function']['parameters']
    router = f['Router'](store={'set_qty': ({}, False), 'view_cart': ({'error': 'unavailable'}, False),
                                'order': ({'accepted': True}, True), 'decline': ({}, True)})
    f['proxy'].ProxyClient.post_verbose = router
    args = json.dumps(dict(sku='C200', qty=2))
    s.run_calls([dict(id='1', function=dict(name='set_qty', arguments=args))])
    s.finish(again=True)
    s.finish()
    assert router.actions == ['set_qty', 'view_cart', 'decline'] and s.finished
    print('Unknown write read once, still unresolved on fallback')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('sha256')
    args = parser.parse_args()
    if not __debug__ or sha256(args.candidate.read_bytes()).hexdigest() != args.sha256:
        parser.error('Enable assertions and supply the correct artifact SHA-256')
    print(args.candidate, args.sha256)
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        checkout = runpy.run_path('forks/fork_3/analysis/v7-duplicate-check/checkout_cases.py')
        run(checkout['load_fixture'](args.candidate))


if __name__ == '__main__':
    main()
