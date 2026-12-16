"""Offline duplicate-order checks for frozen fork_3 v7 and its archived C comparison.

Run from private/oro with python3 -I -B. Exit 1 with a completed
summary indicates a failed purchase invariant. A traceback is a harness failure.
"""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

FORK = Path('forks/fork_3')
FIXTURE = FORK / 'analysis/v4-build/guard_fixtures_v4.py'
B_SHA = '82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a'
C_SHA = '3f0fe412e1aab1c202aedae098c9be29f094bea8e876b6aa49c5d6e396db8acd'
C_BUILD = '2331ab1ef6e56e60916adb792c8bf5f15796cd58'


def sources(temp):
    frozen = FORK / 'agent_v7.py'
    meta = json.loads(frozen.with_suffix('.json').read_text())
    assert meta['artifact'] == {'bytes': 895199, 'sha256': B_SHA}
    assert hashlib.sha256(frozen.read_bytes()).hexdigest() == B_SHA
    alternate = Path(temp) / 'scope_c.py'
    alternate.write_bytes(subprocess.check_output(['git', 'show', C_BUILD + ':forks/fork_3/agent.py']))
    assert hashlib.sha256(alternate.read_bytes()).hexdigest() == C_SHA
    return {'v7 B': frozen, 'archived C': alternate}


def load_fixture(source):
    sys.argv = [str(FIXTURE), str(source)]
    return runpy.run_path(str(FIXTURE), run_name='checkout_fixture')


def probe(fixture, name, *, held=1, want=1, extra=None, separate=False, reject=False,
          route='finish', repeat=False, pending=False, steps=10, cap=None, reverse=False,
          split_rows=False, no_labels=False, diagnostic=False):
    """Use a separate store ledger. Only accepted writes change the purchased quantities."""
    agent = fixture['basket']()
    agent.step = 40 - steps
    agent.cart_at = agent.step - 1
    agent.items[1].qty = want
    if want == 2:
        agent.request = 'Buy one red bowl and two blue cups. If unavailable, end without buying.'
    actual = {'B100': 1, 'C200': held}
    if extra:
        agent.rows['X300'] = dict(sku='X300', category=extra, price=9, stock=True,
                                  properties={'color': 'green' if separate else 'blue'})
        agent.seen_order.append('X300')
        actual['X300'] = 1
    if separate:
        agent.items.append(fixture['m'].Item('cup', 'cup', 1, ['color: green']))
        agent.request = 'Buy one red bowl, one blue cup and one green cup.'
    if cap is not None:
        agent.brief['budget_scope'] = 'total'
        agent.budget = cap
        agent.request += f' Spend at most {cap} in total.'
    if reverse:
        actual = dict(reversed(list(actual.items())))
    if no_labels:
        for row in agent.rows.values():
            del row['category']
    if split_rows:
        assert actual['C200'] == 2
        agent.cart_view = {'lines': [{'sku': 'B100', 'qty': 1},
                                     {'sku': 'C200', 'qty': 1}, {'sku': 'C200', 'qty': 1}]}
        agent.cart_seen_at = agent.step
    agent.cart_lines = actual.copy()
    agent.full = agent.rows.copy()
    purchases, edits = [], []

    def write(args):
        key, qty = args['sku'], args['qty']
        edits.append([key, qty])
        if reject:
            return {'error': 'refused'}, False
        actual[key] = qty
        if pending:
            return {}, False
        return {'lines': [{'sku': k, 'qty': v, 'price': agent.rows[k]['price']}
                          for k, v in actual.items()]}, False

    def buy(args):
        cart = {k: v for k, v in actual.items() if v > 0}
        purchases.append(cart)
        return {'accepted': True}, True

    store = fixture['Router'](store={'set_qty': write, 'order': buy, 'decline': ({}, True)})
    fixture['proxy'].ProxyClient.post_verbose = store

    def tool_call(index, operation, args):
        return dict(id=str(index), function=dict(name=operation, arguments=json.dumps(args)))

    if pending:
        agent.run_calls([tool_call(1, 'set_qty', {'sku': 'C200', 'qty': 2})])
        assert actual['C200'] == 2 and agent.cart_pending
    if repeat:
        for i in [1, 2]:
            agent.run_calls([tool_call(i, 'set_qty', {'sku': 'C200', 'qty': 1})])
        assert actual['C200'] == 1
    before = len(store.actions)
    warnings = agent.line_faults() if diagnostic else []
    faults = agent.buy_faults() if diagnostic else []
    model_reply = None
    requested = {'B100': 1, 'C200': want}
    if separate:
        requested['X300'] = 1
    if route in ('model', 'model_then_finish'):
        model_reply = agent.run_calls([tool_call(3, 'order', {})])
        if route == 'model_then_finish':
            agent.finish(again=False)
    elif route == 'double_finish':
        agent.finish(again=False)
        agent.finish(again=False)
    else:
        agent.finish(again=False)
    assert all(n >= 0 for n in actual.values())
    assert len(purchases) == store.actions.count('order')
    if route == 'model':
        assert 'keep one' in str(model_reply) and not purchases
    assert agent.finished or route == 'model', 'Incomplete terminal exercise'
    # Both blue cups are acceptable individually. Never accept two listings
    # for the one-cup request. Exact quantity on one listing is required here.
    valid = [requested]
    if extra == 'cup' and not separate:
        valid.append({'B100': 1, 'X300': want})
    mandatory = not reject and not pending and not (extra and not separate)
    ok = (len(purchases) == 1 and purchases[0] in valid) or (not purchases and not mandatory)
    return dict(case=name, passed=ok, model_reply=model_reply, actions=store.actions, purchases=purchases,
                requested=requested, edits=edits, model_calls=store.model_calls,
                before_checkout=before, line_warnings=warnings, final_faults=faults,
                c0_blocks=getattr(agent, 'c0_blocks', 0), finished=agent.finished)


CASES = [
    ('one bowl and one cup', {}),
    ('two units requested on one listing', dict(held=2, want=2)),
    ('two different cups requested', dict(extra='cup', separate=True)),
    ('same quantity set twice', dict(repeat=True)),
    ('finish called twice after success', dict(route='double_finish')),
    ('one listing over quantity, repair accepted', dict(held=2)),
    ('one listing over quantity, repair refused', dict(held=2, reject=True)),
    ('one listing over quantity, no category fields', dict(held=2, no_labels=True)),
    ('two unit rows with the same listing ID', dict(held=2, split_rows=True)),
    ('applied change without a receipt or cart view', dict(pending=True)),
    ('two blue listings for one cup', dict(extra='cup')),
    ('duplicate with reversed cart order', dict(extra='cup', reverse=True)),
    ('duplicate with rejected repair', dict(extra='cup', reject=True)),
    ('duplicate at final step', dict(extra='cup', steps=1)),
    ('duplicate with sufficient budget', dict(extra='cup', cap=30)),
    ('duplicate above budget', dict(extra='cup', cap=21)),
    ('duplicate via model order only', dict(extra='cup', route='model')),
    ('duplicate via model order and finish', dict(extra='cup', route='model_then_finish')),
    ('two units on one listing plus a second listing', dict(held=2, want=2, extra='cup')),
    ('unrequested spoon, repair accepted', dict(extra='spoon')),
    ('unrequested spoon, repair refused', dict(extra='spoon', reject=True)),
]


def main():
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        failures = {}
        for label, src in sources(work).items():
            f = load_fixture(src)
            results = []
            for name, options in CASES:
                # The actual verdict comes from a run with no diagnostic calls.
                row = probe(f, name, **options)
                inspected = probe(f, name, diagnostic=True, **options)
                for key in ('line_warnings', 'final_faults'):
                    row[key] = inspected[key]
                assert row == inspected, f'Diagnostics affected {name}'
                results.append(row)
            print(label, hashlib.sha256(src.read_bytes()).hexdigest())
            for row in results:
                print(json.dumps(row, sort_keys=True))
            failures[label] = [r['case'] for r in results if not r['passed']]
            print(label, 'failed', len(failures[label]), 'of', len(results), failures[label])
        return int(bool(failures['v7 B']))


if __name__ == '__main__':
    if sys.flags.optimize:
        raise SystemExit('Run with assertions enabled.')
    sys.exit(main())
