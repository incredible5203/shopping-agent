"""Offline v23 audit with store reactions and scripted shopper replies.

Run from private/oro with a source path. These are counterexamples on declared
local test contracts. They do not measure live traffic or end-to-end success.
"""
import hashlib
import json
from pathlib import Path
import runpy
import sys

CHECKS = Path('forks/fork_2/checks')
consent = runpy.run_path(str(CHECKS/'v23_consent.py'))
mut = runpy.run_path(str(CHECKS/'v22_mutation_quotes.py'))
fixture = mut['FIXTURE']
first, second = mut['HELD'], mut['OTHER']


def result(ep, store, expected, **extra):
    if not ep.finished:
        ep.bare_finish()
    state, actual = store.ended or ('unfinished', {})
    active = {i: q for i, q in actual.items() if q}
    calls = getattr(store, 'decision_totals', None)
    if calls is None:
        calls = [int(c.split()[1]) for c in store.calls if c.startswith('checkout ')]
    expected_calls = [sum(store.listings[i]['price'] * q for i, q in expected.items())] if expected else []
    correct = state == ('bought' if expected else 'declined') and active == expected and calls == expected_calls
    assert not ep.model_rows
    return dict(ok=correct, expected=expected, entered_order=active, state=state,
                charges=calls, expected_charges=expected_calls, **extra)


def receipts(agent):
    a, b = mut['HELD'], mut['HOOD']
    want = {a: 1, b: 1}
    matrices = [
        ('plain', {}, True),
        ('review metadata', {'product_metadata': {'status': 'rejected'}}, True),
        ('nested success', {'result': {'metadata': {'status': 'success'}}}, True),
        ('refused', {'status': 'refused'}, False),
        ('direct partial', {'status': 'partial'}, False),
        ('aliased partial', {'result_status': 'partial'}, False),
        ('unknown', {'operation_status': 'unknown'}, False),
        ('pending', {'status': 'pending'}, False),
        ('shallow rejection', {'operation': {'status': 'rejected'}}, False),
        ('deep rejection', {'result': {'metadata': {'status': 'rejected'}}}, False),
        ('deep unapplied', {'metadata': {'result': {'applied': False}}}, False),
    ]
    for style in 'AB':
        for name, signal, allowed in matrices:
            class Store(mut['MutationStore']):
                def respond(self, envelope):
                    before = self.cart.copy()
                    reply = super().respond(envelope)
                    if envelope['action']['name'] == self.cart_tool and b in self.cart:
                        raw = reply['observation']
                        next(iter(raw.values())).update(signal)
                        self.last = raw
                        if not allowed:
                            self.cart = before
                    return reply

            store = Store(style, '')
            ep = mut['episode'](*agent, store, 170, 'total', 1, True)
            ep.absorb([store.listing(i) for i in store.listings])
            tool = next(t['function'] for t in ep.tools if t['function']['name'] == store.cart_tool)
            tool['description'] += (' status, operation_status and result_status apply to the transaction, including '
                                    'under result, metadata or operation. A rejected, partial, unknown, pending '
                                    'or unapplied write can echo the proposal and does not establish a new cart. '
                                    'product_metadata describes the listing only.')
            calls = ep.cart_calls(want, [])
            assert len(calls) == 2 and calls[1][store.cart_args['article']] == b
            ep.carry_plan(dict(want), calls, ep.roles['cart'], ep.roles['buy'], [])
            received = ep.unspelled(store.cart_tool, store.last)
            before_dispatch = {k: v for k, v in ep.cart_lines.items() if v}
            assert store.cart == (want if allowed else {a: 1})
            yield style + ' ' + name, result(ep, store, want if allowed else {}, signal=signal,
                local=before_dispatch, actual_cart=dict(store.cart), failed_edits=ep.failed_edits,
                raw_refused=agent[0]._cart_refused(store.last),
                normalized_refused=agent[0]._cart_refused(received))


def approval(agent):
    for name, text, bought in [
            ('accept', 'Yes, proceed.', True),
            ('decline', 'No.', False),
            ('satisfied', 'Yes, if the total is at most 175 US cents.', True),
            ('strict bound', 'Yes, if the total is under 175 US cents.', False),
            ('withdrawal', 'Yes. Actually no.', False),
            ('deferral', 'Yes, wait a moment.', False),
            ('revocation', 'Yes. On second thought, hold on.', False),
            ('attribute', 'Yes, only when the scarf is white.', False),
            ('price', 'Yes, subject to the total being under 170 US cents.', False)]:
        ep, store = consent['setup'](agent, consent['explicit'], [text])
        ep.ask = lambda *a, **k: None
        ep.gate('order')
        yield name, result(ep, store, {consent['first']: 1} if bought else {},
                           answer=text, messages=store.messages)
    for name, text, bought in [('veto neutral', 'Thanks.', True), ('veto no', 'No.', False),
                               ('veto refuse', 'I refuse.', False), ('veto cancel', 'Cancel please.', False)]:
        ep, store = consent['setup'](agent, consent['approve'], [text])
        ep.ask = lambda *a, **k: None
        ep.gate('order')
        yield name, result(ep, store, {consent['first']: 1} if bought else {},
                           answer=text, messages=store.messages)


def quoted(agent):
    for name, text, bought in [
            ('correct amount', 'May I place the order for USD 1.75?', True),
            ('quantity', 'May I place the order for 1 scarf at 175 US cents?', True),
            ('wrong amount', 'May I place the order for USD 5.25?', False),
            ('updated total', 'May I place the order? The total is now 525 US cents.', False),
            ('will pay', 'May I place the order? You will pay 525 US cents.', False),
            ('including delivery', 'May I place the order? The total including shipping is 525 US cents.', False)]:
        ep, store = consent['setup'](agent, consent['explicit'], [consent['yes']])
        assert ep.send([(1, '', text)], floor=1)
        yield name, result(ep, store, {consent['first']: 1} if bought else {}, messages=store.messages)


def assignment(agent):
    want = {first: 2, second: 1}
    for name, left, right, available, allowed in [
            ('different colors', 'blue', 'white', 2, True),
            ('short stock', 'blue', 'white', 1, False),
            ('missing white', 'blue', 'blue', 2, False),
            ('neither match', 'green', 'green', 2, False),
            ('no owner and short stock', 'green', 'green', 1, False),
            ('both match either', 'blue', 'white', 2, True),
            ('ambiguous and short stock', 'blue', 'white', 1, False)]:
        interchangeable = name in ('both match either', 'ambiguous and short stock')
        rows = [dict(mut['LISTING'](item, 'Cardigans', 100, dict(color=color, material='wool')),
                     in_stock=stock, title='Wool cardigan')
                for item, color, stock in [(first, left, available), (second, right, 2)]]
        terms = ['material: wool', 'material: wool'] if interchangeable else ['color: blue', 'color: white']
        items = [('cardigan', 'Cardigans', n, [term]) for n, term in zip([2, 1], terms)]
        store = fixture['Store'](rows)
        ep = fixture['episode'](*agent, store, items, budget=500, steps=14)
        ep.request = ('Buy two units of one wool cardigan and one of a different wool cardigan.'
                      if interchangeable else 'Buy two blue cardigans and one white cardigan.')
        ep.brief['budget_unit'] = 'US cents'
        assert ep.run_cart(dict(want), [], 1) and store.cart == want
        owners = ep.line_items()
        yield name, result(ep, store, want if allowed else {}, owner=owners,
                           colors=[left, right], available=[available, 2], calls=store.calls)


def main():
    source = Path(sys.argv[1]).resolve()
    pin = hashlib.sha256(source.read_bytes()).hexdigest()
    agent = fixture['load'](str(source))
    print(json.dumps(dict(source_sha256=pin)))
    summary = {}
    for group in (receipts, approval, quoted, assignment):
        rows = list(group(agent))
        for name, data in rows:
            print(json.dumps(dict(group=group.__name__, case=name, **data), sort_keys=True))
        summary[group.__name__] = dict(passed=sum(bool(r['ok']) for _, r in rows), cases=len(rows),
            unexpected_dispatch=sum(bool(r['charges']) and not r['expected'] for _, r in rows))
    print(json.dumps(dict(summary=summary), sort_keys=True))
    assert hashlib.sha256(source.read_bytes()).hexdigest() == pin
    return int('--check' in sys.argv and any(d['passed'] != d['cases'] for d in summary.values()))


if __name__ == '__main__':
    raise SystemExit(main())
