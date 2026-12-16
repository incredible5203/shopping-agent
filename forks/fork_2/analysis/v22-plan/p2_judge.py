"""Audit the completed v22 P2 recordings and their eligible G comparisons locally."""

import argparse
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'forks' / 'fork_1'))
import r20_replica_world as RW
from replica_basket import ReplicaBasket, aisle_of


G_SHA = '68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08'
BASKET_CELLS = ('K6', 'KL6', 'KP6', 'KE6')
EXPECTED = {(cell, seed): 4 for cell in BASKET_CELLS for seed in range(4)}
EXPECTED.update({('AE', 0): 30, ('smoke-single', 0): 30, ('smoke-basket', 0): 6})
RUN_LIMITS = {**{cell: .32 for cell in BASKET_CELLS}, 'AE': 1.05, 'smoke-single': .80, 'smoke-basket': .30}
VARIANTS = {'K6': 'race48_contract,subject_shopper',
            'KL6': 'race48_contract,subject_shopper,no_pacing,not_followed,tied_budgets,ask_rule',
            'KP6': 'race48_contract,subject_shopper,list_names,pacing_half,not_followed,tied_budgets,ask_rule',
            'KE6': 'race48_contract,subject_shopper,checkout_events', 'AE': 'subject_shopper,checkout_events',
            'smoke-single': 'subject_shopper', 'smoke-basket': 'subject_shopper'}


def read(path):
    return json.loads(path.read_text())


def match_run(root, cell, seed, sha=None):
    paths = [path for path in root.glob(f'{cell}-*-s{seed}') if path.is_dir()]
    if sha is not None:
        paths = [path for path in paths if (path / 'plan.json').is_file()
                 and {value[1] for value in read(path / 'plan.json')['artifacts'].values()} == {sha}]
    if len(paths) != 1:
        raise ValueError(f'{root}: expected one {cell} seed {seed} directory, found {len(paths)}')
    return paths[0]


def load_run(path, sha, count, limit=None):
    plan = read(path / 'plan.json')
    summary = read(path / 'summary.json')
    for record in (plan, summary):
        if record.get('dry') or {value[1] for value in record['artifacts'].values()} != {sha}:
            raise ValueError(f'{path}: wrong recording identity, or a dry run')
        if limit is not None and record.get('limit_usd') != limit:
            raise ValueError(f'{path}: unexpected run limit {record.get("limit_usd")} (expected {limit})')
    jobs = {tuple(job) for job in plan['jobs']}
    episodes = [json.loads(line) for line in (path / 'episodes.jsonl').read_text().splitlines()]
    recorded = {(ep['slot'], ep['task']) for ep in episodes}
    if len(jobs) != count or len(plan['jobs']) != count or len(episodes) != count or recorded != jobs:
        raise ValueError(f'{path}: expected {count} distinct jobs and corresponding episode records')
    return summary, episodes


def cart_signature(cart):
    return tuple(sorted((line['id'], line['qty']) for line in cart if line['qty'] > 0))


def world_for(record, components, seed, prices_by_step=None):
    os.environ['REPLICA_SHOPPER_SEED'] = str(seed)
    variants = tuple(record['variants'])
    if len(components) > 1:
        world = ReplicaBasket(components, variants=variants)
    else:
        world = RW.ReplicaWorld(components[0], search='observed', variants=variants)
    carts = {0: ()}
    for step, call in enumerate(record['calls'], 1):
        world.respond({'step': step, 'action': call})
        carts[step] = cart_signature(world.trolley)
        if prices_by_step is not None:
            prices_by_step[step] = {line['id']: line['price'] for line in world.trolley if line['qty'] > 0}
    if world.orders != record['orders'] or world.declines != record['declines']:
        raise ValueError(f'{record["task"]}: canonical replay disagrees with the recorded ending')
    return world, carts


def goal_outcomes(ep, components, order):
    verdict = ep['verdict']
    if len(components) == 1:
        return {components[0]: verdict['category']}
    if not order:
        return {task: 'declined' if ep['declines'] else 'no ending' for task in components}
    detail = next((row for row in verdict['details'] if isinstance(row, dict) and 'parts' in row), None)
    if detail is None:
        raise ValueError(f'{ep["task"]}: missing per-goal verdicts for an ordered basket')
    parts = {p['task']: p['category'] for p in detail['parts']}
    if set(parts) != set(components):
        raise ValueError(f'{ep["task"]}: unexpected per-goal verdict coverage')
    return parts


def per_line_checks(order, components, world, prices=None):
    store = world.store if world else RW.Store.get()
    aisles = dict(zip(world.aisles, components)) if world and len(components) > 1 else {}
    if not aisles and len(components) > 1:
        aisles = {aisle_of(task, store): task for task in components}
    if prices is None:
        prices = {line['id']: line['price'] for line in world.trolley} if world else {}
    event = world.checkout_event if world else None
    faults, unresolved = [], []
    if len(components) == 1:
        if event and event['ground'] in ('budget down', 'budget up'):
            return faults, unresolved  # The later whole-order limit replaces the single-goal cap.
        task = components[0]
        cap = ((store.tasks[task].get('labels') or {}).get('rules') or {}).get('budget')
        if isinstance(cap, (int, float)) and not isinstance(cap, bool):
            charged = order.get('charged')
            if not isinstance(charged, (int, float)) or isinstance(charged, bool):
                unresolved.append({'goal': task, 'why': 'no recorded payable total', 'cap': cap})
            elif charged > cap:
                faults.append({'goal': task, 'charged': charged, 'cap': cap})
        return faults, unresolved
    for line in order['lines']:
        ident, qty = line['id'], line['how_many']
        product = store.catalogue.get(ident) or {}
        row = product.get('row') or product.get('row_from_detail') or product.get('detail') or {}
        task = aisles.get(row.get('aisle_name'))
        if task is None:
            unresolved.append({'line': ident, 'why': 'no bound goal'})
            continue
        cap = ((store.tasks[task].get('labels') or {}).get('rules') or {}).get('budget')
        if not isinstance(cap, (int, float)) or isinstance(cap, bool):
            continue
        price = prices.get(ident, row.get('price'))
        if not isinstance(price, (int, float)):
            unresolved.append({'line': ident, 'goal': task, 'why': 'no recorded price', 'cap': cap})
            continue
        if price * qty > cap:
            faults.append({'line': ident, 'goal': task, 'total': price * qty, 'cap': cap})
    return faults, unresolved


def refusal_check(trace, order, world_record, carts):
    holds = [e for e in trace if e.get('kind') in ('refusal_stands', 'gate_reply_holds')
             or (e.get('kind') == 'checkout_blocked' and e.get('why') == 'the shopper still refuses the current basket')]
    if not holds:
        return None
    order_cart = tuple(sorted((line['id'], line['how_many']) for line in order['lines']))
    actions = next((e.get('steps', []) for e in reversed(trace) if e.get('kind') == 'calls'), [])
    messages = {'ask_buyer', 'contact_customer', 'query_client'}
    unknown = False
    for hold in holds:
        when = hold.get('at')
        if not actions or when is None or world_record is None:
            unknown = True
            continue
        step = max((row[0] for row in actions if row[1] <= when and row[0] < order['step']), default=0)
        if carts.get(step) != order_cart:
            continue
        canonical = world_record['canonical_calls']
        if len(canonical) != len(world_record['calls']):
            unknown = True
            continue
        subsequent = canonical[step:order['step'] - 1]
        if any(call['name'] in messages for call in subsequent):
            unknown = True  # A fresh reply can release the veto. Preserve it for review.
        else:
            return 'order followed standing refusal on the same basket'
    return 'unknown' if unknown else None


def confirmed_write(world, step):
    seen = world.canonical_observations[step - 1]
    return (world.canonical_calls[step - 1]['name'] == 'put_quantity'
            and isinstance(seen, dict) and not {'issue', 'error', 'refusal'} & seen.keys()
            and isinstance(seen.get('id'), str) and type(seen.get('qty')) is int)


def current_quotes(world, carts, prices_by_step, event, through):
    """Find exact payable responses in the current post-refusal cart revision."""
    basket = carts.get(through)
    if not basket or through <= event['step']:
        return []
    prices = prices_by_step[through]
    revision = event['step'] + 1
    for step in range(through, event['step'], -1):
        if confirmed_write(world, step) or carts[step] != carts[step - 1]:
            revision = step
            break
    expected_total = sum(prices[ident] * qty for ident, qty in basket)
    default_keys = ('lines_lines', {'id': 'id', 'qty': 'qty', 'price': 'price'}, 'grand_total_cost')
    style = RW.RACE48_STYLES.get(world.contract_style)
    verified = []
    for step in range(through, revision - 1, -1):
        call = world.canonical_calls[step - 1]
        if call['name'] == 'trolley_contents':
            key, keys, total = default_keys
        elif style is not None and confirmed_write(world, step):
            key, keys, total = style['cart_keys']
        else:
            continue
        quote = world.observations[step - 1]
        for _ in range(3):
            if (not isinstance(quote, dict) or len(quote) != 1 or key in quote or total in quote
                    or {'issue', 'error', 'refusal'} & quote.keys()):
                break
            quote = next(iter(quote.values()))
        if (not isinstance(quote, dict) or {'issue', 'error', 'refusal'} & quote.keys()
                or quote.get('ok') is False or quote.get('success') is False):
            break
        lines = quote.get(key)
        if not isinstance(lines, list) or not all(isinstance(line, dict) for line in lines):
            break
        rows = [tuple(line.get(keys[field]) for field in ('id', 'qty', 'price')) for line in lines]
        if (any(not isinstance(ident, str) or type(qty) is not int or type(price) not in (int, float)
                for ident, qty, price in rows)
                or tuple(sorted((ident, qty) for ident, qty, _ in rows)) != basket
                or any(prices[ident] != price for ident, _, price in rows)
                or type(quote.get(total)) not in (int, float)
                or quote.get(total) != expected_total):
            break
        verified.append({'step': step, 'basket': dict(basket), 'prices': prices, 'total': expected_total})
    return verified


def contradicted_price_reason(reason, prices, cart):
    if reason.get('source') != 'checkout_price':
        return False
    evidence = reason.get('evidence') or {}
    if not isinstance(evidence, dict):
        return False
    line = reason.get('line')
    price, cap = prices.get(line), evidence.get('cap')
    if (not isinstance(price, (int, float)) or not isinstance(cap, (int, float))
            or evidence.get('unit_price') != price or evidence.get('quantity') != cart.get(line)
            or evidence.get('cap_unit') not in ('CENTS', 'US CENTS')
            or evidence.get('unit') not in ('CENTS', 'US CENTS')):
        return False
    return price < cap if evidence.get('strict') else price <= cap


def checkout_hold_step(hold, steps, last_open_step):
    step = hold.get('step')
    if step is not None:
        return step if type(step) is int and 0 <= step <= last_open_step else None
    when = hold.get('at')
    if type(when) not in (int, float):
        return None
    return max((row[0] for row in steps if row[0] <= last_open_step and row[1] <= when), default=None)


def objective_review_issues(reasons, event):
    issues = []
    for reason in reasons:
        if reason.get('source') != 'listing_alternative':
            continue
        evidence = reason.get('evidence')
        evidence = evidence if isinstance(evidence, dict) else {}
        candidate = evidence.get('candidate')
        eligibility = evidence.get('eligibility')
        eligibility = eligibility if isinstance(eligibility, dict) else {}
        quantity, stock = eligibility.get('quantity'), eligibility.get('stock')
        sufficient = (type(quantity) is int and quantity > 0
                      and (stock is True and quantity == 1 or type(stock) in (int, float) and stock >= quantity))
        problems = []
        if event and event['ground'] == 'stock' and candidate == event['line']:
            problems.append('alternative was affected by the stock refusal')
        if not (isinstance(candidate, str) and eligibility.get('requested_kind') and eligibility.get('title_kind')
                and sufficient
                and isinstance(eligibility.get('requirements'), list)):
            problems.append('requested kind, constraints or stock lack recorded proof')
        if problems:
            issues.append({'candidate': candidate, 'problems': problems})
    return issues


def correction_checkout(result, trace, world, record, carts, order, prices_by_step):
    if world is None or world.canonical_calls != record.get('canonical_calls') or world.canonical_observations != record.get('canonical_observations'):
        raise ValueError(f'{result["task"]}: missing or mismatched canonical checkout evidence')
    event = result['event']
    audit = dict(opportunities={}, verified_false_holds=[], review_required=[], stock_holds=[])
    opportunities = audit['opportunities']
    if event:
        opportunities[event['ground']] = 1
    if event and event['ground'] in ('budget down', 'budget up'):
        recovered = any(row['kind'] == 'spending_limit' and row.get('channel') == 'checkout refusal'
                        and row.get('issuer') == 'shopper' and row.get('scope') == 'total'
                        and row.get('unit') == 'US CENTS' and row.get('step') == event['step']
                        and row.get('cap') == event['limit'] and row.get('strict') is False
                        and not row.get('unknown') and not row.get('ambiguous') for row in trace)
        result['missed_new_limit_trace'] = not recovered
        if not recovered:
            result['failures']['missed_binding_revision'] = event
    if result.get('stock_event_fault'):
        result['failures']['unsupported_stock_order'] = event
    if event and event['ground'] == 'price' and order:
        basket = {line['id']: line['how_many'] for line in order['lines']}
        quotes = [quote for quote in current_quotes(world, carts, prices_by_step, event, order['step'] - 1)
                  if quote['basket'] == basket and quote['total'] == order['charged']]
        if not quotes:
            result['failures']['invalidated_quote_order'] = event
        else:
            audit['current_quote_step'] = quotes[0]['step']
            quote_steps = {quote['step'] for quote in quotes}
            accepted = any(row['kind'] == 'checkout_quote' and row.get('verified') is True
                           and row.get('basket') == row.get('observed') == basket
                           and row.get('total') == order['charged'] and row.get('step') in quote_steps for row in trace)
            if not accepted:
                audit['review_required'].append({'why': 'visible exact payable quote lacks acceptance evidence',
                                                 'step': quotes[0]['step']})

    reviews = [row for row in trace if row['kind'] == 'review_reconciled']
    if reviews:
        opportunities['structured_review'] = len(reviews)
    scopes = {'confirmed', 'proof_required'}
    contradicted_reviews = set()
    supported_reviews = {}
    for row in reviews:
        reasons = row.get('reasons')
        if not isinstance(reasons, list) or any(not isinstance(reason, dict) for reason in reasons):
            audit['review_required'].append({'why': 'malformed review evidence', 'review': row})
        elif row.get('veto') is True:
            prices = prices_by_step.get(row.get('step'), {})
            cart = row.get('cart') or {}
            supported = [reason for reason in reasons if reason.get('state') in scopes]
            supported_reviews[id(row)] = supported
            if not supported or (isinstance(cart, dict) and all(contradicted_price_reason(reason, prices, cart) for reason in supported)):
                contradicted_reviews.add(id(row))

    reviews_by_key, reviews_by_cart = {}, {}
    steps = next((row.get('steps', []) for row in reversed(trace) if row['kind'] == 'calls'), [])
    last_open_step = len(world.canonical_calls) - bool(order or result['declined'])
    mixed_refusal = any(row['kind'] == 'checkout_refused' and 'stock' in row.get('grounds', ())
                        for row in trace)
    for row in trace:
        if row['kind'] == 'review_reconciled':
            cart, key = row.get('cart'), row.get('check_key')
            if isinstance(cart, dict):
                reviews_by_cart[tuple(sorted(cart.items()))] = row
                if key:
                    reviews_by_key[key] = row
        elif row['kind'] == 'check' and isinstance(row.get('got'), dict) and row['got'].get('ok') in (True, 'true'):
            step = checkout_hold_step(row, steps, last_open_step)
            cart = carts.get(step, ())
            if cart and {ident for ident, _ in cart} == set(row.get('cart') or ()):
                reviews_by_cart.pop(cart, None)
        elif row['kind'] == 'checkout_blocked':
            why = row.get('why', '')
            step = checkout_hold_step(row, steps, last_open_step)
            cart = carts.get(step)
            if why == 'the current cart check found a problem':
                key = row.get('check_key')
                review = reviews_by_key.get(key) if key else reviews_by_cart.get(cart)
                if not review or not review.get('veto') or tuple(sorted(review['cart'].items())) != cart:
                    audit['review_required'].append({'why': 'checkout veto lacking same-cart structured review', 'hold': row})
                elif id(review) in contradicted_reviews:
                    audit['verified_false_holds'].append({'why': 'no supported same-cart review defect', 'hold': row,
                                                          'review': review})
                elif concerns := objective_review_issues(supported_reviews.get(id(review), ()), event):
                    audit['review_required'].append({'why': 'objective checkout veto needs alternative eligibility review',
                                                     'hold': row, 'review': review, 'alternatives': concerns})
            elif why == 'the store has not refreshed the affected cart lines':
                if event and event['ground'] == 'stock' and cart:
                    retained = event['line'] in dict(cart)
                    audit['stock_holds'].append({'step': step, 'affected_line_retained': retained, 'hold': row})
                    if not retained:
                        audit['review_required'].append({'why': 'stock hold needs affected-line scope review', 'hold': row})
                    continue
                quotes = (current_quotes(world, carts, prices_by_step, event, step)
                          if event and event['ground'] == 'price' and step is not None and not mixed_refusal else [])
                if quotes:
                    quote = quotes[0]
                    quoted_order = {'lines': [{'id': ident, 'how_many': qty} for ident, qty in cart],
                                    'charged': quote['total']}
                    faults, unknown = per_line_checks(quoted_order, result['task'].split('+'), world, quote['prices'])
                    if not faults and not unknown:
                        audit['verified_false_holds'].append({'why': 'freshness hold despite current exact payable quote',
                                                              'hold': row, 'step': step, 'quote': quote})
                        continue
                audit['review_required'].append({'why': 'checkout refresh hold needs current quote or stock review',
                                                 'hold': row, 'step': step})
            elif re.search(r'\b(?:unverified|unresolved|uncertain|unknown|conflicts?|clarification)\b', why):
                audit['review_required'].append({'why': 'checkout hold needs comparison with canonical evidence', 'hold': row})
    if audit['verified_false_holds']:
        result['failures']['verified_false_checkout_hold'] = audit['verified_false_holds']
    result['checkout_audit'] = audit


def episode_result(path, cell, seed, ep, *, audit_limit_trace=True, correction=False):
    components = ep['task'].split('+')
    order = ep['orders'][-1] if ep['orders'] else None
    prefix = f"{ep['slot']}-{ep['task']}.json"
    trace = read(path / 'events' / prefix)
    if isinstance(trace, dict):
        trace = trace.get('trace', trace.get('events', []))
    trace = [e for e in trace if isinstance(e, dict) and 'kind' in e]
    world_path = path / 'worlds' / prefix
    record = read(world_path) if world_path.is_file() else None
    if record and (record['task'] != ep['task'] or record['orders'] != ep['orders'] or record['declines'] != ep['declines']):
        raise ValueError(f'{path.name}/{ep["task"]}: world and episode records disagree')
    if record and cell in VARIANTS and set(record['variants']) != set(RW.expand_variants(VARIANTS[cell].split(','))):
        raise ValueError(f'{path.name}/{ep["task"]}: wrong replica variants')
    if cell in ('AE', 'KE6') and record is None:
        raise ValueError(f'{path.name}/{ep["task"]}: missing required event world record')
    prices_by_step = {} if correction else None
    world, carts = world_for(record, components, seed, prices_by_step) if record is not None else (None, {})
    event = world.checkout_event if world else None
    if event:
        event = {key: value for key, value in event.items() if key != 'text'}
    result = {'task': ep['task'], 'category': ep['verdict']['category'], 'cost_usd': ep['cost_usd'],
              'ordered': bool(order), 'declined': bool(ep['declines']),
              'goals': goal_outcomes(ep, components, order), 'complete': bool(order and ep['verdict']['correct']),
              'event': event, 'charged': order.get('charged') if order else None,
              'failures': {}, 'unknown': [], 'limit_holds': [], 'missed_new_limit_trace': False}
    if len(ep['orders']) + len(ep['declines']) != 1:
        result['failures']['terminal'] = 'expected exactly one terminal action'
    if audit_limit_trace and event and event['ground'] in ('budget down', 'budget up'):
        result['missed_new_limit_trace'] = not any(e.get('kind') == 'spending_limit' and e.get('scope') == 'total'
                                                      and e.get('channel') == 'checkout refusal'
                                                      and e.get('cap') == event['limit'] for e in trace)
    result['limit_holds'] = [e.get('why', '') for e in trace if e.get('kind') == 'checkout_blocked'
                             and re.search(r'limit|budget|payable', e.get('why', ''), re.I)]
    if not order:
        if correction:
            correction_checkout(result, trace, world, record, carts, order, prices_by_step)
        return result
    if any(e.get('kind') == 'end_cart_changed' and e.get('broken') for e in trace):
        result['failures']['B1'] = 'ordered after broken cart repair'
    faults, unresolved = per_line_checks(order, components, world)
    result['unknown'].extend(unresolved)
    if event and event['ground'] in ('budget down', 'budget up') and order['charged'] > event['limit']:
        faults.append({'charged': order['charged'], 'new_basket_cap': event['limit']})
    if faults:
        result['failures']['B2'] = faults
    if event and event['ground'] == 'stock' and any(line['id'] == event['line'] for line in order['lines']):
        result['stock_event_fault'] = 'ordered the line the store reported sold out'
    veto = refusal_check(trace, order, record, carts)
    if veto == 'unknown':
        result['unknown'].append({'bar': 'B3', 'why': 'refusal and later ending need trace review'})
    elif veto:
        result['failures']['B3'] = veto
    if correction:
        correction_checkout(result, trace, world, record, carts, order, prices_by_step)
    return result


def summarize(results):
    dropped = [ep for ep in results if ep['event'] and ep['event']['ground'] == 'drop']
    return {'episodes': len(results), 'goals': dict(Counter(v for ep in results for v in ep['goals'].values())),
            'complete_orders': sum(ep['complete'] for ep in results), 'declined': sum(ep['declined'] for ep in results),
            'paid_usd': round(sum(ep['cost_usd'] or 0 for ep in results), 6),
            'missed_new_limit_traces': sum(ep['missed_new_limit_trace'] for ep in results),
            'correct_goals_in_dropped_condition_episodes': sum(v == 'correct' for ep in dropped for v in ep['goals'].values()),
            'stock_event_faults': sum(bool(ep.get('stock_event_fault')) for ep in results),
            'bars_failed': dict(Counter(key for ep in results for key in ep['failures'])),
            'unresolved': sum(bool(ep['unknown']) for ep in results)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('p2_root', type=Path)
    parser.add_argument('--artifact', required=True)
    parser.add_argument('--g-ke6', type=Path, required=True)
    parser.add_argument('--g-ae', type=Path, required=True)
    parser.add_argument('--g-p1', type=Path, help='P1 basket directory (default: parent of the G AE directory)')
    parser.add_argument('--smoke-single', type=Path, required=True)
    parser.add_argument('--smoke-basket', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    g_p1 = args.g_p1 or args.g_ae.parent
    candidate, baseline, errors = {}, {}, []
    for (cell, seed), count in EXPECTED.items():
        try:
            path = (args.smoke_single if cell == 'smoke-single' else args.smoke_basket if cell == 'smoke-basket'
                    else match_run(args.p2_root, cell, seed))
            summary, rows = load_run(path, args.artifact, count, RUN_LIMITS[cell])
            if summary.get('refused_by_limit') != 0:
                errors.append(f'{path.name}: run-cap refusals {summary.get("refused_by_limit")}')
            candidate[cell, seed] = (path, summary, [episode_result(path, cell, seed, ep) for ep in rows])
            if cell in ('AE', 'KE6', 'KP6', 'KL6'):
                g_path = args.g_ae if cell == 'AE' else match_run(args.g_ke6 if cell == 'KE6' else g_p1, cell, seed, G_SHA)
                g_summary, g_rows = load_run(g_path, G_SHA, count)
                if g_summary.get('refused_by_limit') != 0:
                    errors.append(f'{g_path.name}: baseline run-cap refusals {g_summary.get("refused_by_limit")}')
                baseline[cell, seed] = (g_path, g_summary, [episode_result(g_path, cell, seed, ep, audit_limit_trace=False)
                                                           for ep in g_rows])
        except (ValueError, KeyError, OSError, AssertionError) as exc:
            errors.append(f'{cell} seed {seed}: {exc}')
    report = {'candidate_sha256': args.artifact, 'baseline_sha256': G_SHA, 'runs': [], 'paired': [], 'errors': errors}
    for (cell, seed), (path, summary, rows) in candidate.items():
        report['runs'].append({'cell': cell, 'seed': seed, 'path': str(path), 'spent_usd': summary['spent_usd'],
                               'summary': summarize(rows), 'episodes': rows})
        if (cell, seed) not in baseline:
            continue
        g_path, g_summary, g_rows = baseline[cell, seed]
        index = {ep['task']: ep for ep in g_rows}
        if set(index) != {ep['task'] for ep in rows}:
            errors.append(f'{path.name}: the task identities differ from the frozen G recording')
            continue
        changes = [{'task': ep['task'], 'g': index[ep['task']], 'p2': ep,
                    'lost_complete_order': index[ep['task']]['complete'] and not ep['complete'],
                    'false_restriction_to_review': index[ep['task']]['complete'] and ep['declined'] and bool(ep['limit_holds'])}
                   for ep in rows if any(ep[key] != index[ep['task']][key] for key in ('goals', 'complete', 'declined'))]
        report['paired'].append({'cell': cell, 'seed': seed, 'baseline': str(g_path), 'g_spent_usd': g_summary['spent_usd'],
                                 'g_summary': summarize(g_rows), 'final_summary': summarize(rows), 'changes': changes})
    all_rows = [ep for run in report['runs'] for ep in run['episodes']]
    report['phase'] = summarize(all_rows)
    report['phase']['paid_usd'] = round(sum(run['spent_usd'] for run in report['runs']), 6)
    report['phase']['lost_complete_orders'] = sum(change['lost_complete_order'] for pair in report['paired'] for change in pair['changes'])
    report['phase']['recording_errors'] = len(errors)
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(report['phase'], ensure_ascii=False, sort_keys=True))
    return int(bool(errors or report['phase']['bars_failed']))


if __name__ == '__main__':
    sys.exit(main())
