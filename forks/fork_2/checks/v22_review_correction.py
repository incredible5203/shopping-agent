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


def objective_controls(module, client):
    listing = FIXTURE['LIB']['listing']
    wool = {'material': 'wool', 'color': 'blue', 'length': '20 inches'}
    current = dict(listing(COAT, 'Cardigans', 100, wool), title='Blue wool cardigan')
    rival = dict(listing(OTHER, 'Cardigans', 75, wool), title='Natural wool cardigan with pockets')
    claim = f'{OTHER} is a cheaper fitting cardigan than {COAT}.'
    reviewer = {'ok': False, 'problems': [claim], 'about': [''], 'better': [OTHER]}
    items = [('cardigan', 'Cardigans', 1, ['material: wool'])]

    for label, other, stock_refusal in (
            ('shared root is insufficient', dict(rival, title='Clasp and trim for a wool cardigan'), False),
            ('product name modifying an accessory is insufficient', dict(rival, title='Blue wool cardigan buttons'), False),
            ('new stock refusal overrides stale positive catalog', rival, True),
            ('type and newer stock evidence combine', dict(rival, title='Blue wool cardigan buttons'), True)):
        cart = [(OTHER if stock_refusal else COAT, 1)]
        episode, store, prompts = make_episode(module, client, [current, other], items, cart, reviewer)
        episode.items[0].pick = episode.brief['pick'] = 'cheapest'
        if stock_refusal:
            store.events.append(('stock', OTHER))
            episode.act(episode.roles['buy'], {})
            assert episode.checkout_pending.get(OTHER) == {'stock'} and episode.buyable(OTHER)
            assert episode.run_cart({COAT: 1}, [OTHER], 1)
        episode.check_cart()
        actual = checkout(episode, store, 'act')
        shown = OTHER in prompts[-1]
        reasons = next(row['reasons'] for row in episode.trace if row['kind'] == 'review_reconciled')
        yield label, actual and not shown and reasons[0]['state'] == 'unresolved', {'purchased': actual, 'shown': shown, 'reasons': reasons}

    for hard_veto in (False, True):
        complaint = f'{COAT} has brown color, not blue.'
        rules = ['material: wool', 'color: blue'] if hard_veto else ['material: wool']
        held = dict(current, attributes={**wool, 'color': 'brown'}) if hard_veto else current
        verdict = ({'ok': False, 'problems': [claim, complaint], 'about': ['', 'color: blue'], 'better': [OTHER]}
                   if hard_veto else reviewer)
        episode, store, _ = make_episode(module, client, [held, rival], [('cardigan', 'Cardigans', 1, rules)], [(COAT, 1)], verdict)
        episode.items[0].pick = episode.brief['pick'] = 'cheapest'
        episode.check_cart()
        key = episode.check_key([COAT])
        assert episode.verdicts.get(key) is False
        assert episode.run_cart({OTHER: 1}, [COAT], 1)
        store.listings[OTHER]['price'] = 130
        reply = episode.act(episode.roles['open'], {'item_id': OTHER})
        episode.observe(episode.roles['open'], reply['observation'])
        assert episode.run_cart({COAT: 1}, [OTHER], 1) and episode.check_key([COAT]) == key
        actual = checkout(episode, store, 'act')
        updated = next((row for row in reversed(episode.trace) if row.get('revalidated')), {})
        states = [reason['state'] for reason in updated.get('reasons', [])]
        expected = ['unresolved', 'confirmed'] if hard_veto else ['unresolved']
        yield ('restored cart retains unrelated hard veto' if hard_veto else 'restored cart releases stale cheaper veto'), (
            actual is not hard_veto and states == expected and updated.get('check_key') == key
        ), {'purchased': actual, 'reconciled': updated}

    for updated_price, already_kept in ((90, False), (130, False), (130, True)):
        remains_cheapest = updated_price < 100
        episode, store, prompts = make_episode(module, client, [current, rival], items, [(COAT, 1)], reviewer)
        episode.items[0].pick = episode.brief['pick'] = 'cheapest'
        reverse_claim = {'ok': False, 'problems': [f'{COAT} is a cheaper fitting cardigan than {OTHER}.'],
                         'about': [''], 'better': [COAT]}

        def heavy_review(_limit, _lead, prompt):
            episode.judged_by = module.HEAVY
            prompts.append(prompt)
            if OTHER not in episode.cart_ids():
                return reviewer
            return {'ok': True} if remains_cheapest else reverse_claim

        episode.judged_check = heavy_review
        episode.check_cart()
        initial = next(row for row in episode.trace if row['kind'] == 'review_reconciled')
        assert initial['veto'] and initial['reasons'][0]['evidence']['candidate'] == OTHER
        version = episode.version
        assert episode.run_cart({OTHER: 1}, [COAT], 1)
        if already_kept:
            episode.check_cart()
            assert any(row['kind'] == 'named_cart_kept' for row in episode.trace)
        store.listings[OTHER]['price'] = updated_price
        reply = episode.act(episode.roles['open'], {'item_id': OTHER})
        episode.observe(episode.roles['open'], reply['observation'])
        assert episode.price_of(OTHER) == updated_price and episode.price_of(COAT) == 100
        if not already_kept:
            episode.check_cart()
        actual = checkout(episode, store, 'act')
        kept = any(row['kind'] == 'named_cart_kept' for row in episode.trace)
        label = ('named alternative retains its live price advantage' if remains_cheapest
                 else 'named alternative loses its live price advantage')
        ok = actual == remains_cheapest and kept == (already_kept or remains_cheapest)
        if already_kept:
            label = 'checkout rechecks a previously approved named alternative'
            updated = next((row for row in reversed(episode.trace) if row.get('revalidated')), {})
            ok = ok and updated.get('veto') and updated['reasons'][0]['evidence']['candidate'] == COAT
        yield label, bool(ok), {
            'purchased': actual, 'named_cart_kept': kept, 'review_calls': len(prompts),
            'source_review_version': version, 'current_version': episode.version,
            'source_price': 100, 'alternative_price': updated_price, 'store_calls': store.calls,
        }

    longest = dict(rival, attributes={**wool, 'length': '25 inches'})
    compare = {'ok': False, 'problems': [f'{OTHER} is a better listing with the longest length.'], 'about': [''], 'better': [OTHER]}
    episode, store, _ = make_episode(module, client, [current, longest], items, [(COAT, 1)], compare)
    episode.items[0].pick = episode.brief['pick'] = 'most'
    episode.brief['pick_measure'] = 'length'
    episode.check_cart()
    actual = checkout(episode, store, 'act')
    reason = next(row['reasons'][0] for row in episode.trace if row['kind'] == 'review_reconciled')
    evidence = reason.get('evidence', {})
    yield 'eligible measured alternative retains objective veto', (
        not actual and reason['state'] == 'confirmed' and evidence.get('eligibility', {}).get('stock') is True
        and evidence.get('property') == 'length'
    ), {'purchased': actual, 'reason': reason}


def paid_objective_control(module, client, checkout_results):
    task = 't-38edeb49f9'
    held, sold, accessory = 'p-33e8e52c5d52', 'p-239119046405', 'p-6b10840a20f0'
    root = checkout_results / 'AE-v22-corrected-s0'
    filename = f'X0-{task}.json'
    world = read(root / 'worlds' / filename)
    trace = read(root / 'events' / filename)
    brief = next(row['brief'] for row in trace if row['kind'] == 'brief')
    verdict = next(row['got'] for row in trace if row['kind'] == 'check' and row['cart'] == [held])
    assert verdict['better'] == [sold, accessory]
    prior = next(row for row in trace if row['kind'] == 'checkout_refused')
    assert prior['stock'] == 'definite' and prior['basket'] == {sold: 1}
    lines = {}
    for observation in world['canonical_observations'][:28]:
        for row in records(observation):
            ident = row.get('id')
            if ident in (held, sold, accessory) and {'name', 'aisle_name', 'price', 'facts'} <= row.keys():
                lines[ident] = row
    assert lines.keys() == {held, sold, accessory}
    items = [(item['name'], item['shelf'], item['quantity'], item['musts']) for item in brief['items']]
    ledger = {('total', 'US CENTS'): {'scope': 'total', 'unit': 'US CENTS', 'cap': brief['budget'],
                                       'strict': False, 'unknown': False, 'channel': 'brief'}}
    episode, store, prompts = make_episode(module, client, observed_rows(lines), items, [(sold, 1)], verdict,
                                           ledger=ledger, unit='US cents')
    episode.items[0].pick = episode.brief['pick'] = 'cheapest'
    refusal = world['canonical_observations'][23]
    episode.checkout_refused({'observation': refusal}, dispatched=True)
    assert episode.checkout_pending.get(sold) == {'stock'} and episode.buyable(sold)
    store.listings[sold]['in_stock'] = False
    assert episode.run_cart({held: 1}, [sold], 1)
    episode.act(episode.roles['cart_view'], {})
    episode.check_cart()
    bought = checkout(episode, store, 'act')
    review = next(row for row in episode.trace if row['kind'] == 'review_reconciled')
    bought_lines = {ident: qty for ident, qty in (store.ended or ('', {}))[1].items() if qty > 0}
    actual = bought_lines == {held: 1} and 'checkout 3212' in store.calls
    shown = [ident for ident in (sold, accessory) if ident in prompts[-1]]
    yield 'paid AE evidence and recorded adverse response release false hold', (
        bought and actual and not shown and review.get('veto') is False
    ), {'rebuilt_review': review, 'store_calls': store.calls, 'shown_alternatives': shown}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path)
    parser.add_argument('p2_results', type=Path)
    parser.add_argument('--checkout-results', type=Path, help='completed correction checkout wave containing AE')
    parser.add_argument('--failed-v22', action='store_true')
    args = parser.parse_args()
    if args.failed_v22:
        assert hashlib.sha256(args.agent.read_bytes()).hexdigest() == FAILED_SHA
        if args.checkout_results:
            parser.error('the original v22 predates checkout reconciliation, use the correction build for that wave')
    module, client = FIXTURE['load'](str(args.agent))
    results = [*paid_controls(module, client, args.p2_results), *single_controls(module, client)]
    if not args.failed_v22:
        results.extend(objective_controls(module, client))
    if args.checkout_results:
        results.extend(paid_objective_control(module, client, args.checkout_results))
    for name, ok, detail in results:
        print(f'{"PASS" if ok else "FAIL"} {name} {json.dumps(detail, ensure_ascii=False)}')
    print(f'{sum(ok for _, ok, _ in results)}/{len(results)} controls passed')
    return not all(ok for _, ok, _ in results)


if __name__ == '__main__':
    raise SystemExit(main())
