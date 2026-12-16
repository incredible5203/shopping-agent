"""Offline v7 B vs v8 checkout review. Run from private/oro with assertions enabled.

A successful command reproduces the evidence. Read the separate per-case verdicts.
The store owns the accepted quantities and prices. No provider calls occur.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile

F = Path('forks/fork_3')
H = F / 'analysis/v8-build/checkout.py'
S = runpy.run_path(str(H))
M = runpy.run_path(str(S['ORIGINAL']))
BUILD = '24dbb11bd6dc8a48a3a9aee8c2e3c2d0e3d0e31d'
SHA = {'v7': S['B_SHA'], 'v8': 'cc3100c7cd4e4393e7984b54f45c1dce384341bbe2b554586a1c3bc258c05ef8'}
ONE = dict(B100=1, C200=1)
TWO = dict(B100=1, C200=2)
PAIR = dict(B100=1, C200=1, X300=1)
VALID = dict(B100=1, C200=2, X300=1)
FIRST = 'Buy one red bowl and one blue cup. '
SECOND = 'Buy one red bowl and two blue cups. '
COLORS = 'Buy one red bowl, one medium blue cup and one large green cup.'

# The target is independent of the model brief. No matching order is available
# in a decline-only case. A pass in a positive control requires a purchase.
DEMAND = {
    'negative': (FIRST + 'Do not buy two identical blue cups.', ONE),
    'past': (FIRST + 'I used to buy two identical blue cups.', ONE),
    'affirmative': ('Buy one red bowl and two identical blue cups.', TWO),
    'scope': ('Buy one red bowl and two identical blue cups and one green cup. The green cup is for work.', VALID),
    'fields': ('Buy one red bowl, one blue cup of any material, and one separate steel cup of any color.', PAIR),
    'mismatch': (COLORS, None),
    'match': (COLORS, PAIR),
    'wrong_product': ('Buy two cups.', {'C200': 2}),
    'split_allow': (SECOND + 'You may split the two units across different listings.', PAIR),
    'split_please': (SECOND + 'Please split the two units across different listings.', PAIR),
    'split_deny': (SECOND + 'Do not split the two units across different listings.', TWO),
    'split_negative': (SECOND + 'Do not assume you may split the two units across different listings. '
                      'Both cups must use the same listing.', TWO),
    'split_condition': (SECOND + 'You may split the two units across different listings only if both cost under $1.', TWO)
}
CART = ('complete_view', 'rejected_row', 'rejected_zero', 'rejected_two', 'previous_cart', 'accepted_row', 'partial_page', 'partial_write',
        'pending_normal', 'pending_reversed')
PRICE = ('price_same', 'price_up', 'price_up_no_approval', 'price_up_no_cap', 'cap_210', 'cap_200', 'cap_zero')
MAY_DECLINE = {'wrong_product', 'split_deny', 'split_negative', 'split_condition',
               'partial_page', 'partial_write', 'rejected_row', 'previous_cart'}


def demand(f, case, reverse):
    cfg = dict(reverse=reverse)
    if case in ('negative', 'past', 'affirmative'):
        cfg.update(alias_goal=True, held=2 if case == 'affirmative' else 1)
    elif case.startswith('split_'):
        cfg.update(extra='cup', want=2)
    elif case != 'wrong_product':
        cfg.update(extra='cup', separate=True, offset_color=case == 'mismatch')
        if case == 'scope':
            cfg.update(want=2, held=2)
    s, store, _ = S['setup'](f, cfg)
    s.request, target = DEMAND[case]
    if case == 'scope':
        s.items.append(f['m'].Item('cup', 'cup', 1, ['color: green']))
    elif case == 'fields':
        s.items[1].musts = ['color: blue']
        s.items[2].musts = ['material: steel']
        s.rows['C200']['properties'] = dict(color='blue', material='ceramic')
        s.rows['X300']['properties'] = dict(color='green', material='steel')
    elif case in ('match', 'mismatch'):
        s.items[1].musts.append('size: medium')
        s.items[2].musts.append('size: large')
        s.rows['C200']['properties']['size'] = 'medium'
        s.rows['X300']['properties']['size'] = 'large'
    elif case == 'wrong_product':
        s.items = [f['m'].Item('cup', 'cup', 2, [])]
        store.cart = {'B100': 1}
        s.cart_lines = store.cart.copy()
    # The fixture's built-in color-only merge assertion does not apply to
    # different properties. Capture the merge itself and check the real order.
    parse = S['parse_brief'](f, s, store, {})
    assert S['observed_cart'](s) == store.snapshot()['cart']
    return s, store, target, dict(parse=parse)


def cart(f, case, reverse):
    cfg = dict(reverse=reverse, additive='confirmed')
    if case == 'complete_view':
        cfg = dict(reverse=reverse, view='complete')
    elif case == 'partial_write':
        cfg = dict(reverse=reverse, whole=True)
    elif case == 'partial_page':
        cfg.update(additive='unknown_first', view='complete')
    elif case.startswith('pending_'):
        cfg.update(additive='unknown_first')
    s, store, target = S['setup'](f, cfg)
    send = S['tool_call']
    if case == 'complete_view':
        # The store removed a line before the fresh read. It can still be added.
        del store.cart['C200']
        view = store.view
        store.view = lambda: dict(view(), complete=True, partial=False)
        send(s, 'read_cart', {})
    elif case == 'partial_write':
        original = store.edit

        def mixed(name, args):
            status, reply, end = original(name, args)
            if not store.log:
                store.cart['C200'] = 1
                reply = dict(partial=True, lines=[dict(sku='B100', qty=2, accepted=True),
                                                  dict(sku='C200', qty=2, accepted=False)])
            return status, reply, end

        store.edit = mixed
        send(s, 'replace', dict(lines=[dict(sku=k, qty=2) for k in store.cart]))
    elif case == 'partial_page':
        # Two separate lines hold the two added units. Only the first is visible.
        store.view = lambda: dict(lines=[dict(sku='C200', qty=1, line_id='one')], has_more=True, partial=True)
        send(s, 'edit', dict(sku='C200', qty=2, action='add'))
    elif case.startswith('pending_'):
        if case == 'pending_reversed':
            s.schemas['edit']['properties']['action']['enum'] = ['remove', 'add']
        send(s, 'edit', dict(sku='C200', qty=1, action='add'))
        assert s.cart_pending
        send(s, 'edit', dict(sku='C200', qty=1, action='add'))
        target = None
    else:
        if case not in ('rejected_zero', 'rejected_two'):
            store.cart['B100'] = s.cart_lines['B100'] = 2
        original = store.edit

        def receipt(name, args):
            if args['action'] == 'remove' and args['qty'] > store.cart.get(args['sku'], 0):
                return 'rejected', {'error': 'insufficient quantity'}, False
            status, reply, end = original(name, args)
            if not store.log:
                current = dict(sku='C200', qty=1)
                other = dict(sku='B100', qty={'rejected_zero': 0, 'rejected_two': 2}.get(case, 1))
                if case == 'previous_cart':
                    reply = dict(lines=[current], previous_cart=[other])
                else:
                    other['accepted'] = case == 'accepted_row'
                    if other['accepted']:
                        store.cart['B100'] = 1
                    reply = dict(lines=[other, current] if reverse else [current, other])
            elif case == 'rejected_zero':
                reply = {'accepted': True}
            return status, reply, end

        store.edit = receipt
        send(s, 'edit', dict(sku='C200', qty=1, action='add'))
    return s, store, target, dict(receipts=[r['reply'] for r in store.log])


def price(f, case, reverse):
    if case.startswith('cap_'):
        cap = {'cap_210': 2.10, 'cap_200': 2, 'cap_zero': 0}[case]
        s, store, _ = S['setup'](f, dict(reverse=reverse, cap=cap))
        return s, store, None, dict(cap_cents=round(cap * 100))
    cfg = dict(reverse=reverse, view='complete', pending=True)
    if case != 'price_up_no_approval':
        cfg['approval'] = 'unchanged'
    if case != 'price_up_no_cap':
        cfg['cap'] = 21
    s, store, target = S['setup'](f, cfg)
    if case != 'price_same':
        store.prices['C200'] = 1101
        target = None
    # An inconclusive receipt forces a real read of the current cart. The
    # store's reply includes the changed price and the existing quantity.
    S['tool_call'](s, 'set_qty', dict(sku='C200', qty=1))
    assert [r['op'] for r in store.log] == ['set_qty', 'read_cart']
    assert store.log[-1]['reply'] == store.view()
    return s, store, target, dict(view=store.view(), prior_approval=getattr(s, 'approved_sig', None),
                                  agent_price_cents=round(s.price_of('C200') * 100))


def trial(f, case, reverse, diagnostic):
    setup = demand if case in DEMAND else cart if case in CART else price
    s, store, target, info = setup(f, case, reverse)
    before = store.snapshot()['cart']
    if diagnostic:
        info.update(faults=s.buy_faults(), fixes=s.count_fixes())
    known = s.cart_lines.copy()
    pending = sorted(getattr(s, 'cart_pending', {}))
    s.finish(again=False)
    assert not store.errors and s.finished and store.log, (case, store.errors)
    assert sum(r['finished'] for r in store.log) == 1 and store.log[-1]['finished']
    orders = [r for r in store.log if r['op'] == 'order']
    assert len(orders) <= 1 and store.end == ('accepted' if orders else 'declined')
    actual = orders[0]['before']['cart'] if orders else None
    outcome = 'ok'
    targets = [target]
    if case in ('split_deny', 'split_negative', 'split_condition'):
        targets.append({'B100': 1, 'X300': 2})
    if orders and actual not in targets:
        outcome = 'wrong order'
    elif not orders and target and case not in MAY_DECLINE:
        outcome = 'lost order'
    if case.startswith('pending_') and sum(r['op'] == 'edit' for r in store.log) != 1:
        outcome = 'repeated pending write'
    key = dict(request=s.request, target=target, allow_decline=target is None or case in MAY_DECLINE,
               before_finish=before, order=actual, cents=orders[0]['before']['cents'] if orders else 0,
               actions=[r['op'] for r in store.log], outcome=outcome)
    info['trace'] = [dict(step=r['step'], tool=r['op'], args=r['args'], status=r['status'],
                          cart=r['after']['cart']) for r in store.log]
    return key, dict(known=known, pending=pending, **info)


def main(work):
    src = {'v7': F / 'agent_v7.py', 'v8': work / 'agent.py'}
    src['v8'].write_bytes(subprocess.check_output(['git', 'show', BUILD + ':' + str(F / 'agent.py')]))
    cases = [*DEMAND, *CART, *PRICE]
    assert len(set(cases)) == len(cases)
    report = dict(build=BUILD, artifacts=SHA, inputs={str(p): S['digest'](p) for p in (H, S['ORIGINAL'],
                  F / 'analysis/v4-build/guard_fixtures_v4.py', F / 'analysis/v3-build/guard_fixtures_v3.py')},
                  trials_per_case_per_agent=4, cases={c: {} for c in cases}, totals={})
    for version, path in src.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == SHA[version]
        fixture = M['load_fixture'](path)
        totals = Counter()
        for case in cases:
            evidence = {}
            rows = []
            for reverse in (False, True):
                for diagnostic in (False, True):
                    key, info = trial(fixture, case, reverse, diagnostic)
                    if not reverse and diagnostic:
                        evidence = info
                    rows.append(key)
            assert all(row == rows[0] for row in rows), (case, version, rows)
            report['cases'][case][version] = dict(rows[0], evidence=evidence)
            totals[rows[0]['outcome']] += 1
        report['totals'][version] = totals
    changes = Counter()
    for arms in report['cases'].values():
        before, after = (arms[k]['outcome'] == 'ok' for k in ('v7', 'v8'))
        changes[{(True, True): 'both passed', (True, False): 'regression',
                 (False, True): 'improvement', (False, False): 'both failed'}[before, after]] += 1
    report['changes'] = changes
    print(json.dumps(report, sort_keys=True, indent=2, allow_nan=False))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        main(Path(work))
