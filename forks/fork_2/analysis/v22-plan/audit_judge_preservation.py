"""Reproduce paid-judge evidence gaps and measure legacy timing ambiguity offline."""

import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
from p2_judge import checkout_hold_step, current_quotes, objective_review_issues, per_line_checks, read, world_for


REFRESH_HOLD = 'the store has not refreshed the affected cart lines'


def counterexamples():
    line = 'p-example'
    event = {'ground': 'price', 'line': line, 'step': 1}
    quote = {'order_cart_total': 18,
             'trolley_items': [{'product_id': line, 'amount': 1, 'list_price': 18}]}
    world = SimpleNamespace(
        contract_style='B',
        canonical_calls=[{'name': 'submit_purchase'}, {'name': 'put_quantity'}],
        canonical_observations=[{'refusal': ['Price changed']}, {'id': line, 'qty': 1}],
        observations=[{'refusal': ['Price changed']}, quote],
    )
    carts = {1: ((line, 1),), 2: ((line, 1),)}
    prices = {1: {line: 18}, 2: {line: 18}}
    flags = {'refused': True, 'fault_text': 'NO_SUCH_ID', 'was_applied': False}
    accepted = []
    for key, value in flags.items():
        world.observations[-1] = {**quote, key: value}
        if current_quotes(world, carts, prices, event, 2):
            accepted.append(key)
    world.observations[-1] = quote
    hold = {'at': 21.0}
    mapped = checkout_hold_step(hold, [(1, 20.9), (2, 21.0), (3, 21.0)], 2)
    reason = {'source': 'listing_alternative', 'evidence': {
        'candidate': 'p-6b10840a20f0', 'candidate_price': 2648, 'unit_price': 3212,
        'eligibility': {'requested_kind': 'dining room set', 'title_kind': 'Modern Minimalist Bookends',
                        'quantity': 1, 'stock': True, 'requirements': []},
    }}
    return {
        'failure_markers_accepted': accepted,
        'legacy_early_hold_given_later_quote': bool(
            not current_quotes(world, carts, prices, event, 1)
            and mapped is not None and current_quotes(world, carts, prices, event, mapped)),
        'contradictory_kind_flagged': bool(objective_review_issues([reason], None)),
    }


def price_hold_bounds(wave):
    rows = []
    for job in read(wave / 'wave-plan.json')['jobs']:
        directory = wave / job['name']
        for path in sorted((directory / 'worlds').glob('*.json')):
            trace = read(directory / 'events' / path.name)
            if isinstance(trace, dict):
                trace = trace.get('trace', trace.get('events', []))
            holds = [row for row in trace if row.get('kind') == 'checkout_blocked' and row.get('why') == REFRESH_HOLD]
            if not holds:
                continue
            record, prices = read(path), {}
            components = record['task'].split('+')
            world, carts = world_for(record, components, job['seed'], prices)
            assert world.canonical_calls == record['canonical_calls']
            assert world.canonical_observations == record['canonical_observations']
            event = world.checkout_event
            if not event or event['ground'] != 'price':
                continue
            steps = next(row['steps'] for row in reversed(trace) if row.get('kind') == 'calls')
            brief = next(row['brief'] for row in trace if row.get('kind') == 'brief')
            assert len(world.calls) == len(world.canonical_calls), 'audit expects one canonical action per store step'
            last_open_step = len(world.calls) - bool(record['orders'] or record['declines'])
            step_limit = record['max_steps'] if brief.get('steps') == record['max_steps'] else None
            counts = dict(holds=len(holds), time_only_lower=0, time_only_upper=0, corroborated=0)
            ambiguous = []
            for hold in holds:
                at = hold['at']
                earliest = max((step[0] for step in steps if step[0] <= last_open_step and step[1] < at), default=0)
                latest = max((step[0] for step in steps if step[0] <= last_open_step and step[1] <= at), default=earliest)
                options = {}
                for step in range(earliest, latest + 1):
                    quotes = current_quotes(world, carts, prices, event, step)
                    options[step] = None
                    if quotes:
                        quote = quotes[0]
                        order = {'charged': quote['total'], 'lines': [
                            {'id': ident, 'how_many': qty} for ident, qty in quote['basket'].items()
                        ]}
                        faults, unknown = per_line_checks(order, components, world, quote['prices'])
                        if not faults and not unknown:
                            options[step] = (quote['step'], quote['total'])
                counts['time_only_lower'] += all(value is not None for value in options.values())
                counts['time_only_upper'] += any(value is not None for value in options.values())
                corroborated = hold.get('step')
                if corroborated is None and step_limit is not None and type(hold.get('left')) is int:
                    corroborated = step_limit - hold['left']
                    assert corroborated in options
                counts['corroborated'] += options.get(corroborated) is not None
                if len(set(options.values())) > 1:
                    ambiguous.append({'at': at, 'quote_by_possible_step': options, 'corroborated_step': corroborated})
            rows.append({'job': job['name'], 'task': record['task'], **counts, 'ambiguous': ambiguous})
    return rows


def joint_limit_example(wave):
    """Use a real goal and products in a hypothetical two-line order."""
    directory = wave / 'KE6-v22-corrected-s1'
    record = read(next((directory / 'worlds').glob('X0-t-0040fbe66b+*.json')))
    components = record['task'].split('+')
    world, _ = world_for(record, components, 1, {})
    ids = ['p-7aa5c0f82559', 'p-b3255c567af0']
    prices = {}
    for ident in ids:
        product = world.store.catalogue[ident]
        row = product.get('row') or product.get('row_from_detail') or product.get('detail')
        assert row['aisle_name'] == world.aisles[0] and world.aisles.count(row['aisle_name']) == 1
        prices[ident] = row['price']
    cap = world.store.tasks[components[0]]['labels']['rules']['budget']
    order = {'charged': sum(prices.values()), 'lines': [{'id': i, 'how_many': 1} for i in ids]}
    assert max(prices.values()) <= cap < order['charged']
    faults, unresolved = per_line_checks(order, components, world, prices)
    return dict(goal=components[0], prices=prices, charged=order['charged'], cap=cap,
                faults=faults, unresolved=unresolved)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wave', type=Path, help='completed paid checkout wave directory')
    args = parser.parse_args()
    result = {'counterexamples': counterexamples()}
    if args.wave:
        result['price_hold_bounds'] = price_hold_bounds(args.wave)
        result['hypothetical_same_goal_order'] = joint_limit_example(args.wave)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
