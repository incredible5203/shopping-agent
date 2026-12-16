"""Offline v9 price and shopper-limit review. See README.md for the invocation."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
A = HERE.parents[1]
PINS = {
    'v9': '163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10',
    'v8': 'edefc6c9688178a6ad67734a81ac95dffa49c9938f6fa0de8ba10c244b7df938',
    'v3-build/guard_fixtures_v3.py': '925ec4be1526ffebae08565e0536ec0e0d1aae1412093ef8d2a474d9922b5d47',
    'v4-build/guard_fixtures_v4.py': 'c2696c689a83e3796c1be3cbd1213c8a91b9d32dd13782542ddf65658b187bdc',
    'v9-build/payable_tests.py': '769568bc442a047d333a1a3645452ca182ba4bd50301b00d37919af22abda374',
    'v9-build/out/payable_tests.json': 'cbd925ba17b23f1c75c39d0add0fc8803fece45b30a929c7d8ae6e7dff7e2aae',
}
DESCRIPTION = (
    "Read the cart in US cents. The lines show unit price and quantity. Subtotal excludes fees. "
    "Shipping fee and surcharge are mandatory. Total or amount_due includes all charges. "
    "The highest quote_revision supersedes lower ones, even on a delayed response. "
    "If provided, charges contains the mandatory fees and final total."
)
BASE = 'Buy a red bowl and a blue cup.'
LIMIT = 'For the red bowl I can spend 10 US cents.'
CUP = 'For the blue cup I can spend 14 US cents.'


def receipt(price=15, fee=0, **extra):
    result = dict(lines=[dict(item_id='B100', quantity=1, price=10),
                         dict(item_id='C200', quantity=1, price=price)],
                  total=10 + price + fee)
    if fee:
        result.update(shipping_fee=fee)
    result.update(extra)
    return result


def scenarios():
    normal = receipt()
    fee = receipt(fee=4)
    yield 'plain', True, 25, [normal]
    yield 'fee exact', True, 29, [fee]
    yield 'fee over', False, 27, [fee]
    yield 'fee exact with subtotal', True, 29, [dict(fee, subtotal=25)]
    yield 'fee exact with line totals', True, 29, [dict(fee, lines=[dict(r, line_total=r['price']) for r in fee['lines']])]
    yield 'explicit conflict', False, 27, [dict(normal, total=29)]
    yield 'conflicting amount due', False, 27, [dict(normal, amount_due=29)]
    yield 'nested charges', False, 27, [dict(lines=normal['lines'], charges=dict(shipping_fee=4, total=29))]
    yield 'surcharge', False, 27, [dict(lines=normal['lines'], surcharge=4, amount_due=29)]
    yield 'new item price supersedes', True, 27, [receipt(price=19, quote_revision=6), receipt(price=15, quote_revision=7)]
    yield 'current fee falls', True, 27, [dict(fee, quote_revision=6), receipt(fee=2, quote_revision=7)]
    yield 'older fee arrives last', False, 27, [dict(fee, quote_revision=7), receipt(fee=2, quote_revision=6)]
    yield 'current fee rises', False, 27, [receipt(fee=2, quote_revision=6), dict(fee, quote_revision=7)]
    for change in (0, 1, 25):
        yield 'initial answer ' + str(change), change >= 25, 30, [normal]
    yield 'initial fee exact', True, 29, [fee]
    yield 'initial fee over', False, 27, [fee]
    yield 'initial line over', False, 24, [normal]
    yield 'initial item over', False, None, [normal], LIMIT + ' Also, ' + CUP.replace('For', 'for')
    yield 'item over with also', False, None, [normal], LIMIT + ' Also, ' + CUP.replace('For', 'for')
    yield 'item over adjacent sentences', False, None, [normal], LIMIT + ' ' + CUP
    yield 'item over with conjunction', False, None, [normal], LIMIT[:-1] + ' and ' + CUP.replace('For', 'for')
    yield 'cup first in prose', False, None, [normal], CUP + ' ' + LIMIT
    yield 'cup first also in plan', False, None, [normal], CUP + ' ' + LIMIT
    yield 'item and total', False, 27, [normal], LIMIT + ' ' + CUP
    yield 'item under strict limit', False, None, [normal], LIMIT + ' Also, keep the blue cup under 15 US cents.'
    yield 'both items exact', True, None, [normal], LIMIT + ' Also, ' + CUP.replace('For', 'for').replace('14', '15')
    yield 'both exact cup first', True, None, [normal], CUP.replace('14', '15') + ' ' + LIMIT


def run(f, route, case, allowed, budget, views, wording=''):
    s = f['basket']()
    s.cart_lines['C200'] = 1
    if case == 'cup first also in plan':
        s.items.reverse()
    s.request = BASE + (' ' + wording if wording else '') + (
        f' The total including fees must not exceed {budget} US cents.' if budget is not None else '')
    s.budget = budget
    s.brief.update(budget_unit='US cents', budget_scope='total')
    tool = f['tool']('read_cart')
    tool['function']['description'] = DESCRIPTION
    tool['function']['parameters']['properties']['refresh'] = dict(type='boolean')
    s.tools.append(tool)
    s.schemas['read_cart'] = tool['function']['parameters']
    s.roles['cart_view'] = 'read_cart'
    pending = iter(deepcopy(views))
    first = case.startswith('initial ')
    attempts = []

    def order(args):
        attempts.append(s.step)
        if not first and len(attempts) == 1:
            return dict(refusal=['A price changed since this cart was selected.']), False
        return dict(done=True), True

    router = f['Router'](store=dict(order=order, read_cart=lambda _: (next(pending), False)))
    f['proxy'].ProxyClient.post_verbose = router
    dialogue = None
    if case.startswith('initial answer'):
        new_cap = int(case.split()[-1])
        answer = f'Any size. My new maximum for the whole order is {new_cap} US cents.'
        router.store['ask'] = (dict(reply=answer), False)
        heard = dict(needs=[], drop=[], free=[dict(item=1, property='size')], crowded=[], budget=new_cap)
        router.models = [json.dumps(heard)]
        engine = s.km_engine()
        engine.follow_up = [(1, ['size'], False)]
        batch = engine.ask_next([])
        assert len(batch) == 1 and answer in batch[0][2] and router.model_calls == 1, (batch, router.model_calls)
        dialogue = dict(batch=batch, scripted_extraction=heard, updated_budget=s.budget)
    if not first:
        s.act('order', {})
        assert len(attempts) == 1 and not s.finished, case

    def send(name, index):
        args = dict(refresh=True) if name == 'read_cart' and index else {}
        return s.run_calls([dict(id=f'call{index}', function=dict(name=name, arguments=json.dumps(args)))])

    snapshots = []
    for index, _ in enumerate(views):
        before = len(router.actions)
        result = send('read_cart', index)
        assert router.actions[before:] == ['read_cart'], (case, result)
        snapshots.append(dict(step=s.step, bill=deepcopy(s.payable()) if hasattr(s, 'payable') else None,
                              fee=s.fees() if hasattr(s, 'fees') else None))
    s.max_steps = s.step + 1
    before = len(router.actions)
    if route == 'act':
        s.act('order', {})
        reason = vars(s).get('c0_faults', [])
    else:
        result = send('order', len(views))
        reason = [r[1].split('\n')[0] for r in result] if not s.finished else []
    sent = router.actions[before:]
    assert sent in ([], ['order']) and bool(sent) == bool(s.finished)
    return dict(dialogue=dialogue, item_order=[x.name for x in s.items],
                owners={k[0]:v for k,v in s.owners_seen.items() if isinstance(k, tuple) and 'spend' in k[0]},
                sent=bool(sent), matches=bool(sent) == allowed, actions=router.actions, snapshots=snapshots,
                final_prices={i: s.price_of(i) for i in s.cart_lines}, model_stubs=router.model_calls,
                reason=reason, request=s.request)


def main(source):
    paths = {'v9': source, 'v8': A.parent / 'candidates/v8-recovery/agent.py'}
    paths.update({key: A / key for key in PINS if key not in paths})
    digest = lambda p: sha256(p.read_bytes()).hexdigest()
    assert {k: digest(p) for k, p in paths.items()} == PINS
    tests = runpy.run_path(str(A / 'v9-build/payable_tests.py'))
    results = dict(inputs=PINS, script=digest(Path(__file__)), description=DESCRIPTION, cases={})
    for version in ('v9', 'v8'):
        sys.argv = ['replay.py', str(paths[version])]
        f = runpy.run_path(str(tests['FIXTURE']), run_name='review')
        assert f['AGENT'] == paths[version].resolve()
        if version == 'v9':
            current = [tests['trial'](f, route, *spec) for route in ('direct', 'model') for spec in tests['cases']()]
            assert all(x['success'] for x in current)
            assert current == json.loads(paths['v9-build/out/payable_tests.json'].read_text())['tests']
            results['reproduced_controls'] = len(current)
        for spec in scenarios():
            case, allowed, cap, views, *_ = spec
            row = results['cases'].setdefault(case, dict(expect_send=allowed, cap=cap, views=views))
            pair = {r:run(f, r, *spec) for r in ('act', 'run_calls')}
            assert pair['act']['sent'] == pair['run_calls']['sent']
            row[version] = pair
    results['summary'] = {}
    for version in ('v9', 'v8'):
        outcomes = [r[version]['act'] for r in results['cases'].values()]
        results['summary'][version] = dict(
            scenarios=len(outcomes), sent_against_expected_hold=sum(v['sent'] and not v['matches'] for v in outcomes),
            held_against_expected_send=sum(not v['sent'] and not v['matches'] for v in outcomes),
            matched=sum(v['matches'] for v in outcomes))
    assert {k: digest(p) for k, p in paths.items()} == PINS
    # Keep one complete case per line for direct lookup.
    cases = results.pop('cases')
    print(json.dumps(results, sort_keys=True)[:-1] + ', "cases": {')
    print(',\n'.join(json.dumps(k) + ': ' + json.dumps(v, sort_keys=True) for k,v in cases.items()))
    print('}}')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with assertions enabled.')
    with tempfile.TemporaryDirectory(dir=HERE) as folder:
        tempfile.tempdir = folder
        main(Path(sys.argv[1]).resolve())
