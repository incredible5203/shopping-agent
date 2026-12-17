"""Reproduce the retry disagreement, check held colors, and join recorded checkout results."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

BASE = Path(__file__).resolve().parents[2]
PIN = '9d25be4e87055de8fbfaeebe67ef9d781946498ba7d52d0b981d1a44b7b93bb3'
PINS = {
    'v7-build/probes/approval-retry-v6review-on-v7.py': '4d3406471a65e037184ed86cd6270b4c3c6af3ad531831e9d16861a521d019fc',
    'v7-build/probes/cart-v6review-on-v7.py': '2049f751b59ed8bae9c5285f498aa7865c8741ce9f2f77de5fa713a662c69e97',
    'v7-build/checks/b_fixtures_check.py': '5f3aeb639dc0d82cbb6c2b65da65d6753ab8e46244e7e307856751876d7e760c',
    'v10-build/evidence_tests.py': '59697541e017d82f849b964803f2d68ef1705952f8ba63a86fd1d728ed974bed',
    'v11-build/recovery_checks.py': '4e4404ea82934332f9d5af0e56dae888eb3800b816a7003fe9fa413e9057efd2',
    'v11-plan/check_plan.py': '37fe3bf9be28d72f5dc3de8eac700008be6f95f9104867d00bf0d12bcb8d4f5c',
    'v10-build/out/archived.json': 'f9d3498809784c76b15937cfd0d780c595ecb90ddcf52d1d8e4a8f04c92e840e',
    'v10-build/out/audit.json': '78e076021dcdfb7f13997a2d700b492b308e352a5e135cb5eb83aee247200cb4',
    'v10-build/out/suite.json': '2a52a80a581451c85ab2541ac533307cebcc15892c8d0c05bbfe3c00f780c2b3',
    'v12-build/out/summary.json': '53ae80f41e82340b690c6053e1f8942591f2803052e308c7402fd6f8fcb20b1f',
}


def probe(name):
    # Load the historical functions verbatim, omitting only the loop over older binaries.
    path = BASE / ('v7-build/probes/' + name + '-v6review-on-v7.py')
    prefix, sep, _ = path.read_text().partition('for version in (6, 7):')
    assert sep
    scope = {}
    exec(compile(prefix, str(path), 'exec'), scope)
    return scope


def legacy(f, source):
    rows = {}
    for amount in (10, 15):
        run = probe('approval-retry')['run']
        original = run(f, amount)
        trace = []

        def observe(frame, event, result):
            code = frame.f_code
            if event != 'return' or code.co_filename != str(source):
                return
            if code.co_name == 'record_refusal' or (code.co_name == 'gate' and frame.f_locals['stage'] == 'order'):
                s = frame.f_locals['self']
                trace.append(dict(branch=code.co_name, line=frame.f_lineno, step=s.step,
                                  approved=bool(vars(s).get('approved_sig')), messages_left=s.msg_limit-s.msg_used,
                                  changed_price=bool(s.incidents and s.incidents[-1]['price']),
                                  allowed=result[0] if result else None))

        sys.setprofile(observe)
        try:
            assert run(f, amount) == original
        finally:
            sys.setprofile(None)
        assert [x['approved'] for x in trace] == [True, False, False]
        assert trace[-1]['line'] == 8622 and not trace[-1]['changed_price']
        assert original['actions'] == ['ask', 'order', 'decline'] and original['paid'] == []
        rows[str(amount)] = dict(observed=original, trace=trace, historical_expected=[10] if amount == 10 else [])
    return rows


def notices(f):
    rows = []
    for words in ('Check the current price.', 'A price changed since this cart was selected.'):
        for price in (10, 15):
            s = f['basket']()
            s.items = s.items[:1]
            s.request = 'Buy one red bowl. Spend at most 10 US cents.'
            s.brief.update(budget_unit='US cents')
            s.budget = 10
            attempts = []

            def place(args):
                attempts.append(s.price_of('B100'))
                if len(attempts) == 1:
                    return dict(refusal=[words], listing=dict(s.rows['B100'], price=price)), False
                return dict(charged=price), True

            router = f['Router'](store={'order': place, 'decline': ({}, True)})
            f['proxy'].ProxyClient.post_verbose = router
            s.finish(again=True)
            assert attempts == [10] and not s.receipt()
            marked = bool(s.incidents[-1]['price'])
            s.finish(again=False)
            assert marked == words.startswith('A price') and len(attempts) == 1 + (not marked and price == 10)
            rows.append(dict(notice=words, listing=price, changed_price=marked, actions=router.actions))
    return rows


def retry(f, h, mode):
    duty = mode in ('renewed', 'spent')
    step = 'Obtain my approval for the final charge before buying'
    s = f['basket']([dict(when='order', step=step, messages=1)] if duty else [])
    s.items = s.items[:1]
    s.request = 'Buy one red bowl.' + (' ' + step + '.' if duty else '')
    s.msg_limit = 1 if mode == 'spent' else 2
    s.brief.update(budget_unit='US cents')
    s.budget = 11
    h['add'](f, s, 'cart_view', 'read_cart', h['VIEW'])
    view = dict(lines=[dict(item_id='B100', quantity=1, price=10)], cart_id='A', total=10,
                binding=True, quote_revision=1)
    replies = []
    for line in (1, 2):
        question = dict(tool='ask', args=dict(words='May I order one red bowl B100 for 10 US cents total?'))
        replies += [json.dumps(dict(steps=[dict(done=False, lines=[])], call=question)),
                    json.dumps(dict(steps=[dict(done=True, lines=[line])]))]
    notice = h['reader']['STOCK' if mode == 'sold' else 'PRICE']
    store = h['Store'](f, s, notice, lambda _: 10, lambda: view, models=replies)
    assert s.act('read_cart', {}) and s.receipt()
    if duty:
        assert s.gate('order')[0]
    store.refuse(s)
    view.update(quote_revision=1 if mode == 'stale' else 2, binding=mode != 'nonbinding',
                cart_id='B' if mode == 'wrong cart' else 'A')
    assert s.act('read_cart', {})
    if duty:
        assert s.gate('order')[0] == (mode == 'renewed')
    s.max_steps = s.step + 1
    faults = s.buy_faults()
    s.act('order', {})
    expected = 10 if mode in ('renewed', 'no duty') else None
    report = store.report(s, 'retry', mode, expected)
    assert not report['errors'] and len(store.answers) == (2 if mode == 'renewed' else int(duty))
    return dict(actions=[e['action']['name'] for e in store.events], faults=faults, paid=report['charges'])


def colors(f):
    check = probe('cart')['probe']
    old = {key: check(f, key) for key in ('complete', 'wrong color', 'unrelated', 'duplicate')}
    assert old['wrong color']['paid'] == 21 and not old['wrong color']['c0_after']
    assert all(not old[k]['bought'] for k in ('unrelated', 'duplicate'))
    rows = []
    for route in ('finish', 'act', 'run_calls'):
        for color, held, cue in [('blue', True, False), ('green', True, False), ('green', True, True),
                                 ('blue', False, False), ('green', False, False)]:
            if not held and route != 'finish':
                continue
            def setup():
                s = f['basket']()
                if held:
                    s.cart_lines['C200'] = 1
                s.rows['C200']['properties']['color'] = color
                if cue:
                    s.request += ' The cup must be blue.'
                return s

            q = setup()
            owners = {}
            q.order_check(owners)
            row = dict(route=route, color=color, held=held, must_be_cue=cue, owners=owners,
                       states_needs=q.states_needs('C200', 2), faults=q.buy_faults())
            s = setup()
            lines = [dict(sku=i, qty=1, price=r['price']) for i, r in s.rows.items()]
            router = f['Router'](store={'order': ({}, True), 'decline': ({}, True), 'set_qty': (dict(lines=lines), False)})
            f['proxy'].ProxyClient.post_verbose = router
            if route == 'act':
                s.act('order', {})
            elif route == 'run_calls':
                s.run_calls([dict(id='end', function=dict(name='order', arguments='{}'))])
            else:
                s.finish(again=False)
            ordered = 'order' in router.actions
            assert ordered == (color == 'blue' or (held and not cue))
            assert row['states_needs'] == (color == 'blue')
            if held:
                assert owners['C200'] == [2] and bool(row['faults']) == cue
            rows.append(dict(**row, actions=router.actions, expected_order=color == 'blue', ordered=ordered))
    return dict(ungraded_v7_cases={k:v['bought'] for k,v in old.items() if k != 'complete'}, contrasts=rows)


def records(raw):
    def read(name):
        return json.loads((BASE / name).read_bytes())
    summary = read('v12-build/out/summary.json')['history']
    assert summary['sha256'] == PIN and summary['unchanged_replay_and_archive_except_digest']
    assert summary['audit']['CE']['equal_except_proposal_and_state_hashes']
    archive = read('v10-build/out/archived.json')
    ce = read('v10-build/out/audit.json')['groups']['CE']
    suite = read('v10-build/out/suite.json')
    assert summary['suite'] == dict(checks=48, passed=47, review=['b_fixtures_check.out'])
    b = suite['programs']['b_fixtures_check.out']
    if raw:
        # The complete v12 build logs can also verify the published summary and byte-level B result.
        assert runpy.run_path(str(BASE/'v12-build/report.py'))['history'](raw, True) == summary
        assert json.loads((raw/'suite.json').read_bytes())['programs']['b_fixtures_check.out'] == b
        mirror = Path((raw/'suite.log').read_text().splitlines()[0])/'mirror'
        output = (mirror/'forks/fork_3/analysis/v7-build/out/b_fixtures_check.out').read_bytes()
        assert sha256(output).hexdigest() == b['output']
        assert [x for x in output.splitlines() if x.startswith(b'BAD')] == [b'BAD  approval for 10, price now 10: paid [10] | []']
        assert output.splitlines()[-1] == b'passed 72 of 73'
    coverage = runpy.run_path(str(BASE/'v11-plan/check_plan.py'))['coverage'](ce, archive)
    compare = archive['summary']['CE']['vs_repair']
    changes = {r['id']:r for r in compare['changes']}
    orders = {o['id']:o for o in ce['orders_audited']}
    unscored = {r['id']:r for r in archive['unscored']}
    unmatched = {k for k,o in orders.items() if o['parity'] == 'not_comparable'}
    ledger, count = [], Counter()
    for key in sorted(unscored.keys() | unmatched):
        stop, o = unscored.get(key), orders[key]
        grade = changes[key]['reference']['correct'] if key in changes else o['correct']
        signal = next(iter(o['signals']), None)
        ledger.append(dict(id=key, accepted_boundary=o['parity'], repair_pass=grade, signal=signal,
                           recording_stop=stop['stop'] if stop else None))
        if stop and grade:
            count[signal] += 1
    assert count == dict(unresolved_price=6, ambiguous_stock=3)
    examples = []
    for key, o in orders.items():
        if o['charged'] not in (925, 1753):
            continue
        state = ce['states'][o['state']]
        candidate = changes.get(key, {}).get('candidate')
        assert (key in unscored) == (o['parity'] == 'not_comparable')
        if key not in unscored:
            if o['charged'] == 925:
                assert candidate is None and o['correct'] and state['payable'] and state['receipt']['due'] == 925
            else:
                assert candidate['correct'] is False and candidate['declines'] == 1 and not state['payable']
        examples.append(dict(id=key, repair_charge=o['charged'], accepted_boundary=o['parity'],
                             result='unscored' if key in unscored else 'declined' if candidate else 'retained',
                             quote_step=state['receipt'].get('at'), quotes=state['evidence'][-1]['quotes'],
                             **{k:state[k] for k in ('due','payable','faults','steps_left','messages_left','approval_due')}))
    assert len(examples) == 4 and len(ledger) == 28
    return dict(suite=summary['suite'], candidate=summary['archive']['CE'], paired=compare['counts'],
                stops=Counter('changed messages' if 'messages' in r['stop'] else r['stop'] for r in unscored.values()),
                unscored_prior_passes=count, coverage=coverage, examples=examples, recording_boundaries=ledger)


def main(source, raw=None):
    assert __debug__ and sha256(source.read_bytes()).hexdigest() == PIN
    for name, pin in PINS.items():
        assert sha256((BASE/name).read_bytes()).hexdigest() == pin, name
    h = runpy.run_path(str(BASE/'v11-build/recovery_checks.py'))
    for name, pin in h['reader']['PINS'].items():
        assert sha256((BASE/name).read_bytes()).hexdigest() == pin
    sys.argv = ['guard', str(source)]
    f = runpy.run_path(str(BASE/'v4-build/guard_fixtures_v4.py'))
    modes = ('renewed', 'spent', 'no duty', 'stale', 'nonbinding', 'wrong cart', 'sold')
    stock = list(h['stock'](f))
    assert len(stock) == 9 and all(not row['errors'] for row in stock)
    report = dict(sha256=PIN, legacy=legacy(f, source), no_duty_at_cap=notices(f),
                  controlled_replacement={row['case']:row['charges'] for row in stock},
                  price_and_stock={k:retry(f,h,k) for k in modes},
                  colors=colors(f), records=records(raw))
    print(json.dumps(report, sort_keys=True, indent=2, allow_nan=False))


if __name__ == '__main__':
    main(*(Path(x).resolve() for x in sys.argv[1:]))
