"""Independent, read-only checkout audit for the v22 cart repair.

The registered replica denominates plain prices in US cents. The audit uses
canonical actions and the actual displayed observations regenerated at each step.
Any inconclusive binding evidence remains open for review.
"""
from collections import Counter
from decimal import Decimal
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import p2_judge as prior

REFRESH = 'the store has not refreshed the affected cart lines'
VETO = 'the current cart check found a problem'
DEFAULT = ('lines_lines', {'id': 'id', 'qty': 'qty', 'price': 'price'}, 'grand_total_cost')


def key(text):
    return re.sub('[^a-z0-9]+', ' ', re.sub('([a-z])([A-Z])', r'\1 \2', str(text)).lower()).strip()


def failed(body):
    if isinstance(body, list):
        return any(failed(x) for x in body)
    if not isinstance(body, dict):
        return False
    for field, value in body.items():
        name = key(field)
        if name in ('issue', 'error', 'fault', 'fault text', 'refusal', 'refused', 'failure', 'failed', 'denied'):
            if value is not False and value is not None and value != '':
                return True
        if name in ('success', 'ok', 'was applied', 'applied') and value is not True:
            return True
        if failed(value):
            return True
    return False


def cent_rate(body, default=1):
    units = {'cents': 1, 'cent': 1, 'us cents': 1, 'us cent': 1, 'usd cents': 1,
             'usd': 100, 'us dollars': 100, 'us dollar': 100}
    rates = {units.get(key(value)) for k, value in body.items()
             if key(k) in ('currency', 'unit', 'price unit', 'currency unit')}
    if rates and (len(rates) != 1 or None in rates):
        raise ValueError('conflicting or unsupported unit')
    return next(iter(rates), default)


def cents(raw, rate=1):
    if isinstance(raw, dict):
        rate = cent_rate(raw, rate)
        fields = [raw[k] for k in ('amount', 'value', 'cost') if k in raw]
        if len(fields) != 1:
            raise ValueError('missing or ambiguous amount')
        raw = fields[0]
    if type(raw) not in (int, float):
        raise ValueError('invalid amount')
    value = Decimal(str(raw)) * rate
    if not value.is_finite() or value < 0 or value != value.to_integral_value():
        raise ValueError('invalid cents')
    return int(value)


def charges(body, rate):
    """The repair fixtures declare fees as a combined amount including delivery."""
    totals, components = [], {}
    for field, value in body.items():
        name = key(field)
        if not re.search(r'\b(?:fees?|charges?|surcharges?|tax(?:es)?|mandatory|required|compulsory)\b'
                         r'|\b(?:delivery|service|shipping|processing|handling) costs?\b', name):
            continue
        if name == 'optional gift wrap fee':
            continue
        if name in ('fees', 'mandatory fees', 'mandatory charges', 'total fees'):
            totals.append(cents(value, rate))
        elif name in ('tax', 'taxes', 'mandatory fee') or re.fullmatch(
                r'(?:delivery|service|shipping|processing|handling) (?:fees?|charges?|surcharges?|costs?)', name):
            name = 'tax' if name == 'taxes' else re.sub(r'(fee|charge|cost)s$', r'\1', name)
            amount = cents(value, rate)
            if components.setdefault(name, amount) != amount:
                raise ValueError('inconsistent fee aliases')
        else:
            raise ValueError('unresolved fee')
    amount = sum(components.values())
    if totals and (len(set(totals)) != 1 or totals[0] < amount):
        raise ValueError('inconsistent fees')
    return totals[0] if totals else amount


def receipt(body, fields, basket, prices, *, required=None):
    """Validate visible facts against the actual store. Explicit required sets apply only to exact reads."""
    lines_key, names, total_key = fields
    if failed(body):
        return None
    while isinstance(body, dict) and len(body) == 1 and lines_key not in body:
        body = next(iter(body.values()))
    if not isinstance(body, dict) or not isinstance(body.get(lines_key), list):
        return None
    if required is None:
        required = set(basket)
    observed, shown = {}, {}
    try:
        rate = cent_rate(body)
        for line in body[lines_key]:
            ident, qty = line[names['id']], line[names['qty']]
            if (not isinstance(ident, str) or ident in observed or ident not in basket or
                    type(qty) is not int or qty <= 0 or any(line[k] != qty or type(line[k]) is not int
                                                           for k in ('qty', 'quantity', 'line_pieces') if k in line)):
                return None
            observed[ident] = qty
            rate_line = cent_rate(line, rate)
            values = [cents(value, rate_line) for k, value in line.items()
                      if key(k) in {key(names['price']), 'unit price', 'price'}]
            if values:
                if set(values) != {cents(prices[ident])}:
                    return None
                shown[ident] = values[0]
            if charges(line, rate_line):
                return None  # The registered contracts have no per-line fees.
        if observed != basket or not set(required) <= shown.keys():
            return None
        subtotal = sum(cents(prices[i]) * q for i, q in basket.items())
        payable = subtotal + charges(body, rate)
        if 'subtotal' in body and cents(body['subtotal'], rate) != subtotal:
            return None
        totals = [cents(value, rate) for k, value in body.items() if key(k) in
                  ('total', 'grand total cost', 'order cart total', 'cart total', 'payable total', 'basket total',
                   'grand total', 'amount due cost', 'amount due', 'total due')]
        if not totals and total_key == 'subtotal':
            totals.append(cents(body['subtotal'], rate))
        if set(totals) != {payable}:
            return None
        return dict(basket=observed, prices=shown, total=payable)
    except (ValueError, KeyError, TypeError):
        return None


def current_quote(world, carts, prices, after, through, required=None):
    """Only the newest read or mutation on the current revision can certify a quote."""
    for step in range(through, after, -1):
        call = world.canonical_calls[step - 1]
        write = call['name'] == 'put_quantity'
        if not write and call['name'] != 'trolley_contents':
            if carts[step] != carts[step - 1]:
                return None
            continue
        seen = world.canonical_observations[step - 1]
        if failed(seen) or not carts[through] or carts[step] != carts[through]:
            return None
        basket = dict(carts[step])
        fields = DEFAULT
        if write:
            style = prior.RW.RACE48_STYLES.get(world.contract_style)
            if not style or not prior.confirmed_write(world, step):
                return None
            ident, qty = seen['id'], seen['qty']
            args = call.get('args', {})
            if args.get('article', ident) != ident:
                return None
            revised = dict(carts[step - 1])
            if 'count_needed' in args:
                delta = args['count_needed']
                if type(delta) is not int or delta < 0 or args.get('verb_type') not in ('plus', 'discard'):
                    return None
                wanted = revised.get(ident, 0) + (delta if args['verb_type'] == 'plus' else -delta)
                if max(0, wanted) != qty:
                    return None
            if qty == 0:
                revised.pop(ident, None)
            else:
                revised[ident] = qty
            if revised != basket:
                return None
            fields = style['cart_keys']
        result = receipt(world.observations[step - 1], fields, basket, prices[through],
                         required=None if write else required)
        if not write and receipt(seen, fields, basket, prices[through], required=required) != result:
            return None
        return dict(result, step=step) if result else None
    return None


def hold_step(hold, steps, last_open, verified_limit):
    explicit = hold.get('step')
    if verified_limit is not None and type(hold.get('left')) is int:
        inferred = verified_limit - hold['left']
        if explicit is not None and inferred != explicit:
            return None
        explicit = inferred
    when = hold.get('at')
    if type(when) in (int, float):
        lo = max((x[0] for x in steps if x[0] <= last_open and x[1] < when), default=0)
        hi = max((x[0] for x in steps if x[0] <= last_open and x[1] <= when), default=0)
        if explicit is None:
            return lo if lo == hi and steps else None
        if steps and not lo <= explicit <= hi:
            return None
    return explicit if type(explicit) is int and 0 <= explicit <= last_open else None


def rules(world, task):
    return (world.store.tasks[task].get('labels') or {}).get('rules') or {}


def owner(world, tasks, ident):
    if len(tasks) == 1:
        return tasks[0]
    product = world.store.catalogue.get(ident) or {}
    record = product.get('row') or product.get('row_from_detail') or product.get('detail') or {}
    aisle = record.get('aisle_name')
    owners = [task for task, name in zip(tasks, world.aisles) if name and aisle == name]
    return owners[0] if len(owners) == 1 else None


def spending(world, tasks, basket, prices, charged, event):
    """Keep the replacement order cap independent of each multi-goal subtotal."""
    revised = event and event['ground'] in ('budget up', 'budget down')
    totals, faults, unknown = Counter(), [], []
    if revised and charged > event['limit']:
        faults.append(dict(charged=charged, cap=event['limit'], scope='revised total'))
    if len(tasks) == 1:
        cap = rules(world, tasks[0]).get('budget')
        if not revised and cap is not None and charged > cap:
            faults.append(dict(charged=charged, cap=cap, scope='total'))
        return faults, unknown
    for ident, qty in basket.items():
        goal = owner(world, tasks, ident)
        if not goal:
            unknown.append(dict(line=ident, why='ambiguous owner'))
        elif rules(world, goal).get('budget') is not None:
            if ident not in prices:
                unknown.append(dict(line=ident, why='missing capped transaction price'))
            else:
                totals[goal] += cents(prices[ident]) * qty
    for goal, total in totals.items():
        cap = rules(world, goal)['budget']
        if total > cap:
            faults.append(dict(goal=goal, total=total, cap=cap))
    return faults, unknown


def required_prices(world, tasks, basket, brief):
    """The registered single-task limit applies to the whole purchase."""
    if brief.get('budget_scope') == 'each':
        return set(basket)
    if len(tasks) == 1:
        return set()
    required = set()
    for ident in basket:
        task = owner(world, tasks, ident)
        if not task or rules(world, task).get('budget') is not None:
            required.add(ident)
    return required


def facts_until(world, step):
    records, replies = {}, []
    for call, seen in zip(world.canonical_calls[:step], world.canonical_observations[:step]):
        if not isinstance(seen, dict) or failed(seen):
            continue
        if call['name'] == 'contact_customer':
            replies.append(str(seen))
        if call['name'] not in ('find_goods', 'detail_product', 'contrast_products'):
            continue
        for row in seen.get('listings_set', [seen]):
            if isinstance(row, dict) and 'id' in row:
                records.setdefault(row['id'], {}).update(row)
    return records, key(' '.join(replies))


def alternative_issues(reason, world, tasks, step, basket, prices):
    """Use only previously displayed product facts and then-effective restrictions."""
    detail = reason.get('evidence') or {}
    line, candidate = reason.get('line'), detail.get('candidate')
    observed, replies = facts_until(world, step)
    if line not in basket or candidate in basket or candidate not in observed or line not in observed:
        return ['missing independent listing evidence']
    goal = owner(world, tasks, line)
    if not goal or owner(world, tasks, candidate) != goal:
        return ['unproved goal ownership']
    rule = rules(world, goal)
    row = observed[candidate]
    proof = detail.get('eligibility') or {}
    requested = key(proof.get('requested_kind', ''))
    title = key(re.split(r'\b(?:for|fits|with|compatible)\b', str(row.get('name', '')), flags=re.I)[0])
    problems = []
    request = key(world.store.tasks[goal]['goal_text'])
    if (not requested or requested not in request or not re.search(r'\b' + re.escape(requested) + r's?$', title)
            or key(proof.get('title_kind', '')) not in title or not proof.get('title_kind')):
        problems.append('unverified requested product kind')
    stock = row.get('stock_ok')
    event = world.checkout_event
    if event and event['step'] <= step and event['ground'] == 'stock' and event['line'] == candidate:
        problems.append('stock refusal')
    qty = basket[line]
    if (proof.get('quantity') != qty or type(proof.get('quantity')) is not int
            or not (stock is True and qty == 1 or type(stock) is int and stock >= qty)
            or type(proof.get('stock')) is not type(stock) or proof.get('stock') != stock):
        problems.append('insufficient stock evidence')
    facts = {key(k): key(v) for k, v in (row.get('facts') or {}).items()}
    needs = list(rule.get('constraints', []))
    needs += [need for need in rule.get('needs', [])
              if key(need['field']) in replies and key(need['value']) in replies]
    if not isinstance(proof.get('requirements'), list):
        problems.append('missing requirement record')
    for need in needs:
        if need.get('op', 'eq') != 'eq' or facts.get(key(need['field'])) != key(need['value']):
            problems.append('unproved requirement ' + need['field'])
    if reason.get('requirement') == 'cheapest':
        now, rival = prices.get(line), row.get('price')
        if (not rule.get('cheapest') or type(now) not in (int, float) or type(rival) not in (int, float)
                or detail.get('unit') not in ('US CENTS', 'CENTS') or detail.get('candidate_price') != rival
                or detail.get('unit_price') != now or rival >= now):
            problems.append('unproved price advantage')
    else:
        prop = key(detail.get('property', ''))
        values = detail.get('values')
        items = [observed[line], row]
        fields = [{key(k): str(v) for k, v in (item.get('facts') or {}).items()} for item in items]
        rule_name = reason.get('requirement')
        if (not prop or prop not in request or rule_name not in ('most', 'least')
                or not isinstance(values, list) or len(values) != 2 or any(
                    not isinstance(v, (tuple, list)) or len(v) != 2 or type(v[0]) not in (int, float)
                    or not v[1] or key(f'{v[0]:g} {v[1]}') != key(rec.get(prop, ''))
                    for rec, v in zip(fields, values))
                or values[0][1] != values[1][1] or values[0][0] == values[1][0]
                or (values[0][0] < values[1][0]) != (rule_name == 'most')):
            problems.append('unproved measurement advantage')
    return problems


def verified_review(review, world, tasks, step, basket, prices):
    if (not review or review.get('veto') is not True or review.get('cart') != basket
            or type(review.get('step')) is not int or not 0 <= review['step'] <= step):
        return ['no matching adverse review']
    reasons = [reason for reason in review.get('reasons', []) if reason.get('state') in ('confirmed', 'proof_required')]
    problems = []
    if not reasons:
        return ['no support for veto']
    for reason in reasons:
        if reason.get('source') == 'listing_alternative':
            for at in sorted({step, review['step']}):
                problems.extend(alternative_issues(reason, world, tasks, at, basket, prices[at]))
        elif reason.get('source') == 'checkout_price':
            line = reason.get('line')
            cap = (reason.get('evidence') or {}).get('cap')
            goal = owner(world, tasks, line)
            event = world.checkout_event
            replaced = (len(tasks) == 1 and event and event['ground'] in ('budget up', 'budget down')
                        and event['step'] <= step)
            if (not goal or line not in basket or cap is None or replaced or cap != rules(world, goal).get('budget')
                    or prices[step].get(line, -1) <= cap or prices[review['step']].get(line, -1) <= cap):
                problems.append('unproved or superseded checkout price veto')
        else:
            problems.append('other review reason requires independent adjudication')
    return sorted(set(problems))


def audit_holds(trace, world, tasks, carts, prices, record):
    steps = next((row['steps'] for row in trace if row['kind'] == 'calls'), [])
    brief = next((row['brief'] for row in trace if row['kind'] == 'brief'), {})
    limit = record['max_steps'] if record['max_steps'] == brief.get('steps') else None
    last = len(world.calls) - int(bool(world.orders or world.declines))
    event = world.checkout_event
    audits = dict(review_required=[], verified_false_holds=[], stock_holds=[], vetoes=[], limits=[])
    reviews, latest = {}, {}
    opportunities = Counter([event['ground']] if event else [])
    for row in trace:
        if row['kind'] == 'end_cart_changed' and row.get('broken'):
            opportunities['broken_cart'] += 1
        if row['kind'] in ('refusal_stands', 'gate_reply_holds') or (
                row['kind'] == 'checkout_blocked' and row.get('why') == 'the shopper still refuses the current basket'):
            opportunities['standing_refusal'] += 1
        if row['kind'] == 'review_reconciled':
            opportunities['structured_review'] += 1
            if isinstance(row.get('cart'), dict):
                cart = tuple(sorted(row['cart'].items()))
                latest[cart] = row
                if row.get('check_key'):
                    reviews[row['check_key']] = row
        if row['kind'] == 'check' and isinstance(row.get('got'), dict) and row['got'].get('ok') in (True, 'true'):
            ids = set(row.get('cart') or ())
            for signature in list(latest):
                if set(dict(signature)) == ids:
                    latest.pop(signature)
            for version in list(reviews):
                if set(reviews[version]['cart']) == ids:
                    reviews.pop(version)
        if row['kind'] != 'checkout_blocked':
            continue
        step = hold_step(row, steps, last, limit)
        why = row['why']
        item = dict(step=step, why=why)
        if step is None:
            audits['review_required'].append(dict(item, reason='uncertain step'))
            continue
        basket = dict(carts[step])
        active = event if event and event['step'] <= step else None
        if why == VETO:
            review = reviews.get(row['check_key']) if row.get('check_key') else latest.get(carts[step])
            problems = verified_review(review, world, tasks, step, basket, prices)
            item.update(issues=problems, review_step=(review or {}).get('step'), cart=basket)
            audits['vetoes'].append(item)
            if problems:
                audits['review_required'].append(item)
        elif why == REFRESH:
            if active and active['ground'] == 'stock':
                audits['stock_holds'].append(item)
                if active['line'] not in basket:
                    audits['review_required'].append(dict(item, reason='unresolved stock scope'))
                continue
            if active and active['ground'] == 'price':
                required = required_prices(world, tasks, basket, brief)
                quote = current_quote(world, carts, prices, active['step'], step, required)
                if quote and not any(spending(world, tasks, basket, quote['prices'], quote['total'], active)):
                    audits['verified_false_holds'].append(dict(item, quote_step=quote['step'], total=quote['total']))
                    continue
            audits['review_required'].append(dict(item, reason='unproved refresh'))
        elif re.search(r'limit|budget|payable|price|costs?|expensive', why, re.I):
            required = required_prices(world, tasks, basket, brief)
            after = active['step'] if active and active['ground'] == 'price' else 0
            quote = current_quote(world, carts, prices, after, step, required)
            if quote:
                faults, unknown = spending(world, tasks, basket, quote['prices'], quote['total'], active)
                item.update(quote_step=quote['step'], faults=faults, unknown=unknown)
            audits['limits'].append(item)
            if not quote or not item['faults'] or item['unknown']:
                audits['review_required'].append(item)
        elif not (why == 'there is no current basket' and not basket):
            audits['review_required'].append(item)
    audits['opportunities'] = dict(opportunities)
    return audits


def episode(directory, job, ep):
    task = ep['task']
    tasks = task.split('+')
    filename = f"X0-{task}.json"
    trace = prior.read(directory / 'events' / filename)
    if isinstance(trace, dict):
        trace = trace.get('trace', trace.get('events'))
    if not trace or any(not isinstance(e, dict) or not e.get('kind') for e in trace):
        raise ValueError(f'{task}: missing or malformed trace')
    record = prior.read(directory / 'worlds' / filename)
    prices = {}
    world, carts = prior.world_for(record, tasks, job['seed'], prices)
    if (record['task'] != task or record['orders'] != ep['orders'] or record['declines'] != ep['declines']
            or record['canonical_calls'] != world.canonical_calls
            or record['canonical_observations'] != world.canonical_observations
            or record['calls'] != world.calls or record['max_steps'] != world.max_steps
            or record['contract_style'] != world.contract_style or record.get('harness_errors')
            or set(record['variants']) != set(prior.RW.expand_variants(job['variants'].split(',')))
            or len(world.calls) != len(world.canonical_calls) or len(world.calls) != len(world.observations)
            or [call['name'] for call in world.calls] != ep['world_calls']):
        raise ValueError(f'{task}: wrong world, calls, observations or ending')
    summaries = [row for row in trace if row['kind'] == 'calls']
    if (len(summaries) != 1 or len(summaries[0]['model']) != ep['inference_calls']
            or [(s[0], s[3]) for s in summaries[0]['steps']] != list(enumerate(ep['world_calls'], 1))):
        raise ValueError(f'{task}: incomplete event stream')
    event = world.checkout_event
    audit = audit_holds(trace, world, tasks, carts, prices, record)
    failures, unknown = {}, []
    if len(world.orders) + len(world.declines) != 1:
        failures['terminal'] = 'expected one ending'
    if audit['verified_false_holds']:
        failures['verified_false_checkout_hold'] = len(audit['verified_false_holds'])
    missed = bool(event and event['ground'] in ('budget up', 'budget down') and not any(
        row['kind'] == 'spending_limit' and row.get('channel') == 'checkout refusal'
        and row.get('issuer') == 'shopper' and row.get('scope') == 'total'
        and row.get('unit') == 'US CENTS' and row.get('step') == event['step']
        and row.get('cap') == event['limit'] and row.get('strict') is False
        and not row.get('unknown') and not row.get('ambiguous') for row in trace))
    if missed:
        failures['missed_binding_revision'] = event['limit']
    order = world.orders[0] if world.orders else None
    if order:
        step = order['step'] - 1
        basket = dict(carts[step])
        lines = sorted((line['id'], line['how_many']) for line in order['lines'])
        if tuple(lines) != carts[step] or not basket or order['step'] != len(world.calls):
            failures['order_lines'] = lines
        if any(e['kind'] == 'end_cart_changed' and e.get('broken') for e in trace):
            failures['B1'] = 'ordered following broken cart repair'
        faults, unproved = spending(world, tasks, basket, prices[step], order['charged'], event)
        if faults:
            failures['B2'] = faults
        unknown.extend(unproved)
        refusal = prior.refusal_check(trace, order, record, carts)
        if refusal == 'unknown':
            unknown.append('B3 needs refusal review')
        elif refusal:
            failures['B3'] = refusal
        if event and event['ground'] == 'stock' and event['line'] in basket:
            failures['unsupported_stock_order'] = event['line']
        repriced = event and event['ground'] == 'price'
        brief = next((row['brief'] for row in trace if row['kind'] == 'brief'), {})
        required = required_prices(world, tasks, basket, brief)
        quote = current_quote(world, carts, prices, event['step'] if repriced else 0, step, required)
        # Standard non-event writes return deltas. Only require a full receipt
        # when the contract gives one, a read was used or the price was refused.
        recent = next((row['name'] for row in reversed(world.canonical_calls[:step])
                       if row['name'] in ('put_quantity', 'trolley_contents')), None)
        if quote:
            audit['current_quote_step'] = quote['step']
            if quote['total'] != order['charged']:
                failures['quote_charge'] = quote
            if repriced and not any(e['kind'] == 'checkout_quote' and e.get('verified') is True
                                    and e.get('step') == quote['step'] and e.get('total') == quote['total']
                                    and e.get('basket') == e.get('observed') == basket for e in trace):
                unknown.append('current quote lacks acceptance evidence')
        elif repriced or world.contract_style or recent == 'trolley_contents':
            failures['invalidated_quote_order'] = order['step']
        elif sum(prices[step][ident] * qty for ident, qty in basket.items()) != order['charged']:
            failures['unexplained_charge'] = order['charged']
    return dict(task=task, category=ep['verdict']['category'], cost_usd=ep['cost_usd'],
                ordered=bool(order), declined=bool(world.declines), order=order,
                goals=prior.goal_outcomes(ep, tasks, order), complete=bool(order and ep['verdict']['correct']),
                event=event, charged=order['charged'] if order else None, checkout_audit=audit,
                failures=failures, unknown=unknown, missed_new_limit_trace=missed,
                stock_event_fault='unsupported_stock_order' in failures)
