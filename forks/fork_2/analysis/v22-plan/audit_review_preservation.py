"""Compare checkout objective decisions under identical recorded-style reviews.

Each store is local. The buyer's requested product and both listings' actual
identity are prescribed by each control. The quantity-unknown cases model
different store information, while the store can in fact supply the units.
Run with `python3 -I -B forks/fork_2/analysis/v22-plan/audit_review_preservation.py`.
"""

import argparse
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import tempfile


FORK = Path(__file__).resolve().parents[2]
REPO = FORK.parents[1]
CHECKS = runpy.run_path(str(FORK / 'checks/v22_review_correction.py'), run_name='review_controls')
FIXTURE = CHECKS['FIXTURE']
HELD = 'p-held-item'
RIVAL = 'p-cheaper-item'


def scenarios():
    yield 'plain title, explicit stock', 'cardigan', 'Cardigans', 'Blue wool cardigan', True, 1, 'cheapest', True
    yield 'followed by size', 'cardigan', 'Cardigans', 'Blue wool cardigan size medium', True, 1, 'cheapest', True
    yield 'leading sale badge', 'cardigan', 'Cardigans', '[Sale] Blue wool cardigan', True, 1, 'cheapest', True
    yield 'regular plural', 'dress', 'Dresses', 'Blue wool dresses', True, 1, 'cheapest', True
    yield 'followed by size, measured pick', 'cardigan', 'Cardigans', 'Blue wool cardigan size medium', True, 1, 'most', True
    yield 'two units, numeric stock', 'cardigan', 'Cardigans', 'Blue wool cardigan', 2, 2, 'cheapest', True
    yield 'two units, boolean stock', 'cardigan', 'Cardigans', 'Blue wool cardigan', True, 2, 'cheapest', True
    yield 'one unit, unknown stock', 'cardigan', 'Cardigans', 'Blue wool cardigan', None, 1, 'cheapest', True
    yield 'accessory head', 'cardigan', 'Cardigans', 'Blue wool cardigan buttons', True, 1, 'cheapest', False


def outcome(module, client, scenario):
    label, kind, shelf, title, stock, qty, objective, real_rival = scenario
    listing = FIXTURE['LIB']['listing']
    facts = {'material': 'wool', 'size': 'medium'}
    held = dict(listing(HELD, shelf, 100, {**facts, 'length': '20 inches'}, stock=qty), title=f'Wool {kind}')
    rival = dict(listing(RIVAL, shelf, 75, {**facts, 'length': '24 inches'}, stock=stock), title=title)
    if stock is None:
        rival.pop('in_stock')
    claim = (f'{RIVAL} is a cheaper fitting {kind}.' if objective == 'cheapest'
             else f'{RIVAL} is a better listing because it is longer.')
    verdict = {'ok': False, 'problems': [claim], 'about': [''], 'better': [RIVAL]}
    episode, store, prompts = CHECKS['make_episode'](
        module, client, [held, rival], [(kind, shelf, qty, ['material: wool', 'size: medium'])], [(HELD, qty)], verdict)
    episode.items[0].pick = episode.brief['pick'] = objective
    episode.brief['pick_measure'] = 'length'
    episode.check_cart()
    first = next(event for event in episode.trace if event['kind'] == 'review_reconciled')
    initial_purchase = CHECKS['checkout'](episode, store, 'act')
    initial_calls = list(store.calls)
    if first['veto'] and real_rival:
        assert not initial_purchase and episode.run_cart({RIVAL: qty}, [HELD], 1)
        assert CHECKS['checkout'](episode, store, 'act')
    bought = {ident: count for ident, count in (store.ended or ('', {}))[1].items() if count > 0}
    expected = RIVAL if real_rival else HELD
    return {'correct': bought == {expected: qty}, 'veto': first['veto'], 'reason': first['reasons'][0],
            'rival_in_prompt': RIVAL in prompts[0], 'bought': bought, 'initial_store_calls': initial_calls,
            'store_calls': store.calls}


def source(ref, path):
    data = subprocess.check_output(['git', 'show', f'{ref}:forks/fork_2/agent.py'], cwd=REPO)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def fallback_prompt(module, client):
    listing = FIXTURE['LIB']['listing']
    held = dict(listing(HELD, 'Cardigans', 100, {'size': 'medium'}), title='Blue cardigan')
    rival = dict(listing(RIVAL, 'Cardigans', 75, {'material': 'wool', 'size': 'medium'}),
                 title='Blue wool cardigan size medium')
    items = [('cardigan', 'Cardigans', 1, ['material: wool'])]
    episode, _, _ = CHECKS['make_episode'](module, client, [held, rival], items, [(HELD, 1)], {'ok': True})
    assert not episode.states_needs(HELD, 1) and episode.line_proven(RIVAL, 1)
    return {'rival_in_prompt': RIVAL in episode.verdict_listings([HELD])}


def archived_case(checkout_results, module, client):
    root = checkout_results / 'AE-v22-corrected-s0'
    filename = 'X0-t-a9bf915ffc.json'
    held, rival = 'p-4251b5126d82', 'p-6a8a72d6e843'
    world = CHECKS['read'](root / 'worlds' / filename)
    trace = CHECKS['read'](root / 'events' / filename)
    review = next(row['got'] for row in trace if row['kind'] == 'check' and row['cart'] == [held])
    sections = world['canonical_observations']
    assert review['better'][0] == rival and sections[17]['grand_total_cost'] == 4800
    lines = {row['id']: row for row in [sections[16], *sections[19]['listings_set']]}
    assert lines[rival]['price'] == 3199 and lines[rival]['stock_ok'] is True
    brief = next(row['brief'] for row in trace if row['kind'] == 'brief')
    items = [(item['name'], item['shelf'], item['quantity'], item['musts']) for item in brief['items']]
    ledger = {('total', 'US CENTS'): {'scope': 'total', 'unit': 'US CENTS', 'cap': brief['budget'],
                                       'strict': False, 'unknown': False, 'channel': 'brief'}}
    episode, store, prompts = CHECKS['make_episode'](module, client, CHECKS['observed_rows'](lines), items,
                                                    [(held, 1)], review, ledger=ledger, unit='US cents')
    episode.items[0].pick = episode.brief['pick'] = 'cheapest'
    episode.act(episode.roles['cart_view'], {})
    episode.check_cart()
    decision = next(row for row in episode.trace if row['kind'] == 'review_reconciled')
    first = CHECKS['checkout'](episode, store, 'act')
    if decision['veto']:
        assert not first and episode.run_cart({rival: 1}, [held], 1)
        assert CHECKS['checkout'](episode, store, 'act')
    return {'reasons': decision['reasons'], 'veto': decision['veto'], 'rival_in_prompt': rival in prompts[0],
            'store_calls': store.calls}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before', default='dd58245f9')
    parser.add_argument('--after', default='97b8f55bf')
    parser.add_argument('--checkout-results', type=Path, help='completed paid correction checkout wave')
    args = parser.parse_args()
    failed = []
    with tempfile.TemporaryDirectory(prefix='oro-review-preservation-') as name:
        root = Path(name)
        paths = {label: root / f'{label}.py' for label in ('before', 'after')}
        print(json.dumps({label: source(getattr(args, label), path) for label, path in paths.items()}))
        for scenario in scenarios():
            results = {label: outcome(*FIXTURE['load'](str(path)), scenario) for label, path in paths.items()}
            after = results['after']
            stock, qty, rival = scenario[4], scenario[5], scenario[7]
            uncertain = stock is None or (stock is True and qty > 1)
            if uncertain:
                # The local store's ability to supply the quantity is hidden from the reviewer.
                ok = not after['veto']
                expectation = 'no hard veto from unverified quantity'
            else:
                ok = after['correct'] and after['veto'] == after['rival_in_prompt'] == rival
                expectation = 'retain eligible rival' if rival else 'exclude accessory'
            print(json.dumps({'scenario': scenario[0], 'expectation': expectation, 'pass': ok, **results}, sort_keys=True))
            if not ok:
                failed.append(scenario[0])
        results = {label: fallback_prompt(*FIXTURE['load'](str(path))) for label, path in paths.items()}
        ok = results['after']['rival_in_prompt']
        print(json.dumps({'scenario': 'fallback prompt without held material proof', 'pass': ok, **results}, sort_keys=True))
        if not ok:
            failed.append('fallback')
        if args.checkout_results:
            results = {label: archived_case(args.checkout_results, *FIXTURE['load'](str(path))) for label, path in paths.items()}
            after = results['after']
            ok = after['veto'] and after['rival_in_prompt'] and after['store_calls'][-1:] == ['checkout 3199']
            print(json.dumps({'scenario': 'paid AE t-a9bf915ffc step-20 checkpoint', 'pass': ok, **results}, sort_keys=True))
            if not ok:
                failed.append('AE checkpoint')
    return int(bool(failed))


if __name__ == '__main__':
    raise SystemExit(main())
