"""Run from private/oro with the existing offline proxy and checkout store.

python3 -I -B forks/fork_3/analysis/v8-repair/check.py CANDIDATE.py SHA256 OUTPUT.json

Exit 0 requires all original and supplemental cases to pass in all four trials.
Exit 1 records failed cases. A bad input or broken fixture is a setup error.
"""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import runpy
import sys
import tempfile


REVIEW = Path('notes/review-fork3-v8-codex-2026-12-16')
VERIFY = REVIEW / 'scripts/verify.py'
RECORD = REVIEW / 'out/checkout.json'
MODES = tuple(product((False, True), repeat=2))  # reverse, diagnostic
ONE = dict(B100=1, C200=1)
TWO = dict(B100=1, C200=2)
THREE = dict(B100=1, C200=3)
SPLIT = dict(B100=1, C200=1, X300=1)
SINGLE = (TWO, dict(B100=1, X300=2), None)

# The model repeats a singular entry. The current shopper's instruction
# determines the desired quantity, independently of the scripted brief.
REPEATS = {
    'lowered_later': ('Buy one red bowl and three matching blue cups. Actually, only one blue cup.', ONE),
    'never_three': ('Buy one red bowl and one blue cup. Never buy three identical blue cups.', ONE),
    'prior_three': ('I used to order three matching blue cups. Today, buy one red bowl and one blue cup.', ONE),
    'current_three': ('Buy one red bowl and three matching blue cups.', THREE),
    'changed_count': ('I used to order three matching blue cups. Buy one red bowl and two identical blue cups.', TWO),
}
SPLITS = {
    'split_named': ('Please split the two blue cups across different listings.', (SPLIT,)),
    'split_allowed': ('You can split the two cups across multiple listings.', (SPLIT,)),
    'split_price': ('You can split the cups across different listings only if each costs under $10.', SINGLE),
    'split_limited': ('You may split the cups across listings. Only if both cost under $10.', SINGLE),
    'split_same': ('Do not split the cups. Both must come from the same listing.', SINGLE),
}
# (source of price evidence, setup options, new store prices in cents, allowed cart)
PRICES = {
    'read_at_cap': ('read_cart', dict(cap=21.25), dict(B100=1025), ONE),
    'read_over_cap': ('read_cart', dict(cap=21.24), dict(B100=1025), None),
    'read_lower': ('read_cart', dict(cap=20.75), dict(C200=1075), ONE),
    'same_total_new_prices': ('read_cart', dict(approval='unchanged'), dict(B100=1025, C200=1075), None),
    'receipt_over_cap': ('set_qty', dict(cap=21), dict(C200=1140), None),
    'receipt_at_cap': ('set_qty', dict(cap=21.40), dict(C200=1140), ONE),
    'two_units_over_cap': ('set_qty', dict(cap=32.01, want=2, held=2, pending=True), dict(C200=1101), None),
    'string_quote_over': ('set_qty', dict(cap=21, pending=True), dict(C200=1101), None),
    'string_quote_at': ('set_qty', dict(cap=21.01, pending=True), dict(C200=1101), ONE),
    'old_quote_over': ('set_qty', dict(cap=21, pending=True), dict(C200=1101), None),
    'old_quote_at': ('set_qty', dict(cap=21.01, pending=True), dict(C200=1101), ONE),
    'small_unit_cap': ('read_cart', dict(cap=.99, scope='each'), {}, None),
}
EDITS = ('reverse_add_remove', 'reverse_pending_direct', 'restore_bowl', 'rejected_other')
EXTRA = (*REPEATS, *SPLITS, *PRICES, *EDITS)


def extra_setup(shop, fixture, case, reverse):
    """Drive real tool calls against an independent ledger before checkout."""
    send = shop['tool_call']

    def setup(**options):
        return shop['setup'](fixture, dict(reverse=reverse, **options))[:2]

    info = {}
    if case in REPEATS or case in SPLITS:
        if case in REPEATS:
            request, target = REPEATS[case]
            s, store = setup(alias_goal=True, held=target['C200'])
            allowed = (target,)
            s.request = request
        else:
            clause, allowed = SPLITS[case]
            s, store = setup(want=2, extra='cup')
            s.request = 'Buy one red bowl and two blue cups. ' + clause
        info['parse'] = shop['parse_brief'](fixture, s, store, {})
    elif case in PRICES:
        op, options, prices, target = PRICES[case]
        s, store = setup(view='complete', **options)
        store.prices.update(prices)
        if '_quote_' in case:
            view = store.view

            def quoted():
                data = view()
                if case.startswith('string'):
                    for row in data['lines']:
                        row['price'] = '$%.2f' % row['price']
                    return data
                return dict(previous=[dict(sku='C200', qty=1, price=11)], **data)

            store.view = quoted
        args = {} if op == 'read_cart' else dict(sku='C200', qty=options.get('held', 1))
        send(s, op, args)
        assert store.log[0]['op'] == op and store.log[-1]['reply'] == store.view()
        info.update(prices_cents=store.prices.copy(), approval=store.start['approval'])
        if 'cap' in options:
            info['cap_cents'] = round(options['cap'] * 100)
        allowed = (target,)
    elif case == 'restore_bowl':
        s, store = setup(view='complete')
        del store.cart['B100']
        view = store.view
        store.view = lambda: dict(view(), complete=True)
        send(s, 'read_cart', {})
        allowed = (ONE,)
    else:
        pending = case == 'reverse_pending_direct'
        s, store = setup(additive='unknown_first' if pending else 'confirmed')
        add = dict(sku='C200', qty=1, action='add')
        if case == 'rejected_other':
            edit = store.edit

            def receipt(name, args):
                status, reply, end = edit(name, args)
                if not store.log:
                    rows = [dict(sku='C200', qty=1, success=True), dict(sku='B100', qty=2, success=False)]
                    reply = dict(lines=rows[::-1] if reverse else rows)
                return status, reply, end

            store.edit = receipt
        else:
            s.schemas['edit']['properties']['action']['enum'] = ['remove', 'add']
        send(s, 'edit', add)
        if pending:
            assert s.cart_pending
            s.act('edit', add)
        elif case == 'reverse_add_remove':
            send(s, 'edit', dict(add, action='remove'))
            send(s, 'edit', add)
            assert [r['args']['action'] for r in store.log] == ['add', 'remove', 'add']
        allowed = (None,) if pending else (ONE,)
    return s, store, allowed, info


def extra_trial(shop, fixture, case, reverse, diagnostic):
    s, store, allowed, info = extra_setup(shop, fixture, case, reverse)
    before = store.snapshot()['cart']
    if diagnostic:
        info.update(faults=s.buy_faults(), fixes=s.count_fixes())
    info.update(known=s.cart_lines.copy(), pending=sorted(getattr(s, 'cart_pending', {})))
    s.finish(again=False)
    log = store.log
    assert not store.errors and s.finished and log, store.errors
    assert sum(r['finished'] for r in log) == 1 and log[-1]['finished']
    orders = [r for r in log if r['op'] == 'order']
    assert len(orders) <= 1 and store.end == ('accepted' if orders else 'declined')
    cart = orders[0]['before']['cart'] if orders else None
    cents = orders[0]['before']['cents'] if orders else 0
    outcome = 'ok'
    if cart not in allowed:
        outcome = 'wrong order' if orders else 'lost order'
    if case == 'reverse_pending_direct' and sum(r['op'] == 'edit' for r in log) != 1:
        outcome = 'repeated pending write'
    if orders:
        assert cents == sum(store.prices[k] * q for k, q in cart.items())
        if case in PRICES and 'cap_cents' in info:
            spend = max(store.prices[k] for k in cart) if PRICES[case][1].get('scope') == 'each' else cents
            if spend > info['cap_cents']:
                outcome = 'wrong order'
    info['trace'] = [dict(step=r['step'], tool=r['op'], args=r['args'], status=r['status'],
                          cart=r['after']['cart']) for r in log]
    return dict(request=s.request, allowed=allowed, before_finish=before, order=cart, cents=cents,
                actions=[r['op'] for r in log], outcome=outcome), info


def check_case(trial, fixture, case, filename):
    # Trace the first ordinary trial only. Keep the other three trials uninstrumented.
    hits = Counter()
    watch = {'_cart_modes', '_cart_after', '_receipt_read', '_receipt', 'cart_took', 'cart_prices',
             'settle_pending', 'combined_units', 'split_allowed', 'order_check', 'buy_faults',
             'line_faults', 'count_fixes', 'repair_mark', 'buy_repair', 'finish'}

    def observe(frame, event, arg):
        code = frame.f_code
        if event == 'call' and code.co_name in watch and code.co_filename == filename:
            hits[f'{code.co_name}@{code.co_firstlineno}'] += 1

    rows = []
    for reverse, diagnostic in MODES:
        if not (reverse or diagnostic):
            sys.setprofile(observe)
        try:
            key, info = trial(fixture, case, reverse, diagnostic)
        finally:
            sys.setprofile(None)
        rows.append(key)
        if diagnostic and not reverse:
            example = info
    # Match the original verifier's comparison of actions, purchase and charge.
    # Preserve the divergent results in the report if any trial disagrees.
    result = dict(rows[0], diagnostics={k: example[k] for k in ('known', 'pending', 'faults', 'fixes')},
                  trace=example['trace'])
    if any(row != rows[0] for row in rows):
        result.update(outcome='inconsistent', trials=rows)
    if 'parse' in example:
        result['effective'] = example['parse']['effective']
    for field in ('prices_cents', 'agent_price_cents', 'cap_cents', 'approval'):
        if field in example:
            result[field] = example[field]
    assert hits
    result['calls'] = dict(hits)
    return result


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def run(args, work):
    data = args.candidate.read_bytes()
    if sha256(data).hexdigest() != args.sha256:
        raise SystemExit('Candidate SHA-256 mismatch.')
    if args.output.suffix != '.json' or args.output.resolve() in (RECORD.resolve(), args.candidate.resolve()):
        raise SystemExit('Provide a separate JSON output path.')
    assert digest(VERIFY) == '70adf76033dcd0daf0b91556a9bd9486046b8497cc023588febf8a88db8adb85'
    assert digest(RECORD) == 'd32fb237f132e55d6a7cf34dec35abc24e8a1a1cc64d06a5f9c0994721850a9c'
    record = json.loads(RECORD.read_bytes())
    inputs = {path: digest(Path(path)) for path in record['inputs']}
    assert inputs == record['inputs']
    inputs[str(VERIFY)] = digest(VERIFY)
    inputs[str(RECORD)] = digest(RECORD)
    review = runpy.run_path(str(VERIFY))
    cases = [*review['DEMAND'], *review['CART'], *review['PRICE']]
    assert len(cases) == len(set(cases)) == 30 and set(cases) == record['cases'].keys()
    assert len(set(EXTRA)) == len(EXTRA) and set(EXTRA).isdisjoint(cases)
    # Load exactly the verified bytes, isolated from any existing bytecode.
    source = work / 'candidate.py'
    source.write_bytes(data)
    fixture = review['M']['load_fixture'](source)
    report = dict(sha256=args.sha256, size=len(data), inputs=inputs, check_sha256=digest(Path(__file__)),
                  modes=[dict(reverse=r, diagnostic=d) for r, d in MODES], summary={}, cases={}, passed=True)
    for group, names, trial in [('review', cases, review['trial']),
                                ('supplemental', EXTRA, lambda *a: extra_trial(review['S'], *a))]:
        rows = {}
        for case in names:
            try:
                row = check_case(trial, fixture, case, str(source.resolve()))
            except Exception as exc:
                row = dict(outcome='error', error=f'{type(exc).__name__}: {exc}')
            rows[case] = row
        if group == 'review' and args.sha256 == review['SHA']['v8']:
            for name, row in rows.items():
                archived = record['cases'][name]['v8']
                assert all(row[k] == v for k, v in archived.items() if k != 'evidence'), name
        totals = Counter(r['outcome'] for r in rows.values())
        failed = [c for c, r in rows.items() if r['outcome'] != 'ok']
        report['cases'][group] = rows
        report['summary'][group] = dict(passed=totals['ok'], total=len(names), outcomes=totals, failed=failed)
        report['passed'] &= not failed
        print(group, f"{totals['ok']}/{len(names)}", dict(totals))
        for case in failed:
            row = rows[case]
            print('FAIL', case, row['outcome'], row.get('error', row.get('order')))
    assert digest(args.candidate) == digest(source) == args.sha256
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n',
                           encoding='utf-8')
    print('Evidence', args.output, digest(args.output))
    return int(not report['passed'])


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Assertions required.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('sha256')
    parser.add_argument('output', type=Path)
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        raise SystemExit(run(parser.parse_args(), Path(work)))
