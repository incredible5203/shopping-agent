"""Offline registration for checkout correction section 2.

Run with `python3 -I -B forks/fork_2/checks/v22_review_correction.py AGENT P2_RESULTS`.
Use `--failed-v22` to reproduce on the exact paid source. Model responses come
from the archived check events and the targeted synthetic controls below.
"""

import argparse
import hashlib
import json
import runpy
from pathlib import Path


FORK = Path(__file__).resolve().parents[1]
FIXTURE = runpy.run_path(str(FORK / 'analysis/v21-instruments/fixture_store.py'), run_name='lib')
FAILED_SHA = '485a92163200848e6c7c2253e71c3245e983e34b7a157b5aaa42d2078abc95c0'
PAID_CASES = (
    ('KL6-v22-s0', 't-56b3551396', 97.4, 4),
    ('KL6-v22-s3', 't-a38af7fbd2', 192.6, 7),
    ('KP6-v22-s2', 't-3254025544', 121.0, 2),
    ('KP6-v22-s1', 't-0040fbe66b', 256.2, 2),
)
FOOTWEAR = 'p-c273e3363c01'
JOGGER = 'p-f1dd99609db5'
COAT = 'p-cardigan'
OTHER = 'p-second-cardigan'


def read(path):
    return json.loads(path.read_text())


def records(value):
    if isinstance(value, dict):
        yield value
        for nested in value.values():
            yield from records(nested)
    elif isinstance(value, list):
        for nested in value:
            yield from records(nested)


def paid_inputs(root):
    report = read(root / 'p2-false-price-checks.json')
    manifest = read(root / 'wave-plan.json')
    jobs = {job['name']: job for job in manifest['jobs']}
    for cell, task, at, blocked in PAID_CASES:
        assert jobs[cell]['sha256'] == FAILED_SHA
        check = next(case for case in report['absent_price_checks']
                     if (case['run'], case['first_task_id'], case['elapsed_seconds']) == (cell, task, at))
        assert len(check['generic_blocks']) == blocked
        source = root / cell
        name = check['episode'] + '.json'
        world = read(source / 'worlds' / name)
        events = read(source / 'events' / name)
        verdict = events[check['event_index'] - 1]['got']
        assert len(verdict['problems']) == len(verdict['about']) == (7 if blocked == 2 and cell.endswith('s1') else 6)
        brief = next(event['brief'] for event in events if event['kind'] == 'brief')
        caps = {claim['product_id']: claim['price_cap_cents'] for claim in check['price_claims']}
        wanted = set(caps) | set(verdict['better'])
        detail = {}
        for observation in world['canonical_observations'][:check['last_canonical_step_at_check']]:
            for record in records(observation):
                ident = record.get('id')
                if ident in wanted and {'name', 'aisle_name', 'price', 'facts'} <= record.keys():
                    detail[ident] = record
        assert wanted == detail.keys()
        for claim in check['price_claims']:
            assert detail[claim['product_id']]['price'] == claim['observed_price']['price_cents']
        return_limits = {(entry['scope'], entry['unit']): entry for entry in check['spending_limit_evidence']}
        yield check, verdict, brief, caps, detail, return_limits


def make_episode(module, client, listings, items, cart, verdict, *, steps=60, ledger=None, unit=''):
    store = FIXTURE['Store'](listings)
    episode = FIXTURE['episode'](module, client, store, items, cart=cart, steps=steps)
    episode.request = 'Buy only items that meet the requirements.'
    episode.brief['budget_unit'] = unit
    episode.spending_limits = ledger or {}
    units = {unit for _, unit in episode.spending_limits if unit}
    if len(units) == 1:
        episode.initial_spending_unit = next(iter(units))
    prompts = []

    def judged(_limit, _lead, prompt):
        prompts.append(prompt)
        return verdict

    episode.judged_check = judged
    episode.judges = lambda *_: ['offline review']
    return episode, store, prompts


def observed_rows(detail):
    return [dict(item_id=ident, title=row['name'], category=row['aisle_name'], price=row['price'],
                 in_stock=row.get('stock_ok', True), attributes=row['facts']) for ident, row in detail.items()]


def checkout(episode, store, route):
    buy = episode.roles['buy']
    if route == 'proven':
        episode.order_proven('finish')
    elif route == 'finish':
        episode.finish()
    elif route == 'carry_out':
        episode.carry_out([], 0, buy, {}, episode.cart_mark(), '', True, None, False, set())
    else:
        episode.act(buy, {})
    return bool(store.ended and store.ended[0] == 'bought')


def price_attribute_prompt(prompt):
    return any('price:' in line and 'no attribute named' in line for line in prompt.splitlines())


def paid_controls(module, client, root):
    for check, verdict, brief, caps, detail, limits in paid_inputs(root):
        cart_ids = check['check_cart']
        items = []
        picks = []
        for item in brief['items']:
            cap = item['budget']
            ident, = (ident for ident, value in caps.items() if value == cap)
            shelf = detail[ident]['aisle_name']
            items.append((item['name'], shelf, item['quantity'], item['musts'] + [f'price: at most {cap:g}']))
            picks.append(item.get('pick', 'any'))
        attempts = len(check['generic_blocks'])
        mixed = bool(verdict['better'])
        for number in range(attempts):
            route = 'carry_out' if number == 0 else 'act'
            if check['run'] == 'KL6-v22-s3' and number >= 4:
                route = 'proven' if number >= 5 else 'finish'
            episode, store, prompts = make_episode(module, client, observed_rows(detail), items,
                [(ident, 1) for ident in cart_ids], verdict, ledger=limits)
            for item, pick in zip(episode.items, picks, strict=True):
                item.pick = pick
            said = episode.check_cart()
            assert prompts, (check['run'], cart_ids)
            if route == 'proven':
                assert episode.proven_basket() == dict.fromkeys(cart_ids, 1), episode.trace
            actual = checkout(episode, store, route)
            details = {
                'purchased': actual,
                'false_attribute_point': price_attribute_prompt(prompts[0]),
                'retained_price_claim': any(problem in said for problem in verdict['problems'][:6]),
                'checkout_blocks': [entry['why'] for entry in episode.trace if entry['kind'] == 'checkout_blocked'],
            }
            if mixed:
                assert verdict['better'] == [JOGGER] and 'Jogger' in detail[JOGGER]['name']
            ok = actual and not details['false_attribute_point'] and not details['retained_price_claim']
            yield f"{check['run']} {check['first_task_id']} attempt {number + 1} ({route})", ok, details

        if check['run'] == 'KL6-v22-s3':
            assert detail[FOOTWEAR]['facts']['closure'] == 'slip-on'
            changed = observed_rows(detail)
            boots = next(row for row in changed if row['item_id'] == FOOTWEAR)
            boots['attributes'] = {key: value if 'closure' not in key else 'lace-up'
                                   for key, value in boots['attributes'].items()}
            violation = f'{FOOTWEAR} has lace-up closure; the request requires slip-on.'
            review = {**verdict, 'problems': [*verdict['problems'], violation],
                      'about': [*verdict['about'], 'closure: slip-on']}
            episode, store, _ = make_episode(module, client, changed, items,
                [(ident, 1) for ident in cart_ids], review, ledger=limits)
            said = episode.check_cart()
            direct = checkout(episode, store, 'act')
            proven = checkout(episode, store, 'proven')
            yield 'KL6 s3 independently incompatible closure', not direct and not proven and violation in said, said


def single_controls(module, client):
    listing = FIXTURE['LIB']['listing']
    blue = listing(COAT, 'Cardigans', 100, {'color': 'blue', 'material': 'wool'})
    brown = listing(OTHER, 'Cardigans', 75, {'color': 'brown', 'material': 'wool'})
    cap = 'price: at most 150'
    price_problem = f'{COAT} has no price attribute to prove {cap}.'
    color_problem = f'{COAT} has brown color, not blue.'
    explicit = {('total', ''): {'scope': 'total', 'unit': '', 'cap': 150, 'strict': False, 'unknown': False}}
    for name, row, problems, about, better, want in (
        ('aligned valid price', blue, [price_problem], [cap], [], True),
        ('clipped price metadata', blue, [price_problem], [], [], True),
        ('malformed price metadata', blue, [price_problem], [None, cap], [], True),
        ('unbound review cannot veto', blue, ['I cannot recommend this cart.'], 'malformed', [], True),
        ('aligned genuine attribute conflict', dict(brown, item_id=COAT), [color_problem], ['color: blue'], [], False),
        ('proven over-cap price', dict(blue, price=151), [price_problem], [cap], [], False),
        ('cheaper non-fitting item is no alternative', blue, [price_problem,
         f'{OTHER} is a cheaper fitting cardigan.'], [cap, ''], [OTHER], True),
        ('cheaper fitting item is a genuine objective conflict', blue, [price_problem,
         f'{OTHER} is a cheaper fitting cardigan.'], [cap, ''], [OTHER], False),
    ):
        other = dict(blue, item_id=OTHER, price=75) if not want and better else brown
        verdict = {'ok': False, 'problems': problems, 'about': about, 'better': better}
        episode, store, _ = make_episode(module, client, [row, other],
            [('cardigan', 'Cardigans', 1, ['color: blue', cap])], [(COAT, 1)], verdict, ledger=explicit)
        if better:
            episode.items[0].pick = 'cheapest'
            episode.brief['pick'] = 'cheapest'
        said = episode.check_cart()
        actual = checkout(episode, store, 'act')
        isolated = price_problem not in said if row['price'] <= 150 else True
        yield name, want == actual and isolated, {'purchased': actual, 'review': said}

    verdict = {'ok': False, 'problems': [color_problem], 'about': ['color: blue'], 'better': []}
    episode, store, _ = make_episode(module, client, [dict(brown, item_id=COAT), dict(blue, item_id=OTHER)],
        [('cardigan', 'Cardigans', 1, ['color: blue', cap])], [(COAT, 1)], verdict)
    episode.check_cart()
    previous = episode.purchase_hold()
    assert episode.run_cart({OTHER: 1}, [COAT], 1)
    actual = checkout(episode, store, 'act')
    yield 'current cart after replacement clears old review', bool(previous) and actual, {'previous': previous, 'purchased': actual}

    # Follow-up holdout 3290bd4c discarded the numeric cap when the brief said cents.
    cap = 'price: at most 900 US cents'
    complaints = [f'{COAT} lacks a price attribute.', f'{COAT} is brown and not navy.']
    verdict = {'ok': False, 'problems': complaints, 'about': [cap, 'color: navy'], 'better': []}
    ledger = {('item 1', 'US CENTS'): {'scope': 'item 1', 'unit': 'US CENTS', 'cap': 900,
                                       'strict': False, 'unknown': False, 'channel': 'brief'}}
    episode, store, _ = make_episode(module, client, [dict(brown, item_id=COAT, price=800)],
        [('cardigan', 'Cardigans', 1, ['color: navy', cap])], [(COAT, 1)], verdict, ledger=ledger, unit='cents')
    quote = episode.act(episode.roles['cart_view'], {})['observation']
    episode.cart_view = {**quote, 'payable_total': {'amount': 8, 'currency': 'USD'}}
    episode.cart_seen_at = episode.step
    said = episode.check_cart()
    actual = checkout(episode, store, 'act')
    trace = next((entry for entry in episode.trace if entry['kind'] == 'review_reconciled'), {})
    reasons = trace.get('reasons', [])
    statuses = [entry['state'] for entry in reasons]
    evidence = reasons[0]['evidence'] if reasons else {}
    matched = statuses == ['refuted', 'confirmed'] and evidence.get('cap') == 900 and evidence.get('comparable_price') == 800
    yield 'explicit cent cap clears price claim and retains wrong color', (
        matched and trace.get('veto') is True and not actual and complaints[0] not in said and complaints[1] in said
    ), {'purchased': actual, 'reasons': reasons, 'review': said}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path)
    parser.add_argument('p2_results', type=Path)
    parser.add_argument('--failed-v22', action='store_true')
    args = parser.parse_args()
    if args.failed_v22:
        assert hashlib.sha256(args.agent.read_bytes()).hexdigest() == FAILED_SHA
    module, client = FIXTURE['load'](str(args.agent))
    results = [*paid_controls(module, client, args.p2_results), *single_controls(module, client)]
    for name, ok, detail in results:
        print(f'{"PASS" if ok else "FAIL"} {name} {json.dumps(detail, ensure_ascii=False)}')
    print(f'{sum(ok for _, ok, _ in results)}/{len(results)} controls passed')
    return not all(ok for _, ok, _ in results)


if __name__ == '__main__':
    raise SystemExit(main())
