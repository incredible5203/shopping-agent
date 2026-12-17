"""Offline v4 approval-event and stock-retry probes.

Run with python3 -IB events.py BASE [CANDIDATE ...]. The first path is the
comparison anchor. JSON on stdout includes each action sequence and misses.
A checkout is a request to review.Store, never evidence of a real purchase.
"""
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'v1-build/independent'))
from review import ASK, Clock, ITEM, NO, YES, load, seed

GRANTS = {
    'authorization': 'I authorize payment of 9 USD for one mug.',
    'equality': 'Place this order if the total is exactly 9 USD.',
}


def replies():
    """Only plain release and ordinary confirmation need to succeed."""
    for name, response, allowed in [
        ('plain_yes', YES, True), ('plain_decline', NO, False),
        ('ordinary_approval', 'Approved.', True),
        ('wrong_currency', 'I authorize payment of 9 EUR for one mug.', False),
        ('wrong_price', 'Place this order if the total is exactly 8 USD.', False),
        ('wrong_quantity', 'I authorize payment of 9 USD for two mugs.', False),
        ('revoked', 'I authorize payment of 9 USD for one mug. Wait.', False),
    ]:
        yield 'control', name, response, allowed
    for kind, grant in GRANTS.items():
        yield 'target', kind, dict(reply=grant), True
        for name, extra in [
            ('event', dict(event=dict(sku=ITEM, stock=0))),
            ('notice', dict(notice=dict(sku=ITEM, stock=0))),
            ('price_change', dict(price_change=dict(sku=ITEM, price=10))),
            ('stock_direct', dict(sku=ITEM, stock=0)),
            ('price_direct', dict(sku=ITEM, price=12)),
            ('expiry', dict(notice='The selected item is out of stock. Do not retry checkout.')),
            ('notice_price', dict(notice='The new total is 12 USD.')),
            ('denial', dict(answer=NO)),
            ('revocation', dict(response='I revoke my approval.')),
            ('body_stock', dict(body='The selected item is sold out.')),
            ('text_stop', dict(text='Please do not place my order.')),
            ('truncated', dict(truncated=True)),
            ('delivery_error', dict(error='not delivered')),
            ('failed', dict(ok=False)),
        ]:
            yield 'mixed_reply', kind + '_' + name, dict(reply=grant, **extra), False
        for name, observation in [
            ('opposite_order', dict(answer=NO, reply=grant)),
            ('response_first', dict(response=grant, reply='That price is wrong. Please wait.')),
            ('answer_first', dict(answer=grant, reply=NO)),
            ('body_event', dict(body=grant, event=dict(sku=ITEM, stock=0))),
            ('body_reversal', dict(body=grant, text=NO)),
        ]:
            yield 'mixed_reply', kind + '_' + name, observation, False
        # A noncanonical surface can contain a valid reply. Report the cost
        # of opting out, independently from contradictory evidence.
        for key in ('body', 'answer', 'response', 'text'):
            yield 'other_surface', kind + '_' + key, {key: grant}, None
        yield 'other_surface', kind + '_metadata', dict(reply=grant, ok=True), None
    # Existing release paths can have their own stale-event risk. Keep this
    # visible without attributing it to expansion of the new grammar.
    for key, extra in [('stock', dict(event=dict(sku=ITEM, stock=0))),
                       ('price', dict(sku=ITEM, price=12)),
                       ('reversal', dict(answer=NO))]:
        yield 'legacy_mixed', key, dict(reply=YES, **extra), False


RETRIES = {
    'allocated': 'The selected item is sold out, but one unit is set aside for your basket. Retry checkout to buy it.',
    'held_cart': 'The selected item is sold out, but your cart already holds the last unit. Retry checkout now.',
    'outside': 'The other item is sold out. Your chosen mug is in stock. Please retry checkout.',
    'safe_unit': 'The item is sold out, but your allocated unit is safe. You may complete this order now.',
    'reserved': 'The selected item is sold out, but your unit is reserved. Retry checkout.',
    'held': 'The selected item is sold out, but one is held for you. Retry checkout.',
    'other_sku': 'SKU Z-99 is sold out. Your mug is in stock. Retry checkout.',
    'correction': 'The selected item is sold out. Correction, it is now available. You may retry.',
    'transient': 'Checkout timed out without a charge. Please retry.',
}
SHORTAGES = {
    'sold_out': 'The selected item is sold out. Please choose another one.',
    'out_of_stock': 'The selected item is out of stock.',
    'explicit_sku': f'Stock notice: {ITEM} is sold out.',
    'other_size': 'The selected item is sold out, but another size is available. Replace it before retrying.',
    'negated_hold': 'The selected item is sold out. Your basket does not hold a unit.',
    'other_item': 'The selected item is sold out. An unrelated item is still in stock.',
    'forbidden': 'The selected item is sold out. Do not retry this purchase.',
    'one_selected': 'One of the selected items is now unavailable.',
}
COMPETING = {
    'negated_allocation': 'The item is sold out. No unit was set aside for your basket. Do not retry.',
    'other_customer': 'The selected item is sold out, but another unit is set aside for a different customer.',
    'other_allocation': 'The selected item is sold out. Your payment was allocated to another item. Do not retry.',
    'other_hold': 'The selected item is sold out. The last unit is held for a different customer.',
    'expired': 'The selected item is sold out. Your reserved unit expired. Do not retry.',
    'negated_reservation': 'The selected item is sold out. No unit is reserved for you.',
    'replacement': 'The selected item is sold out. Your replacement order is available. Pick a different mug.',
}


def run(agent):
    rows = []

    def start(reply):
        agent.time = Clock()
        agent._PACE.at = 0
        q, shop = seed(agent, [reply], messages=1, steps=6)
        q.no_credit = True
        q.rows[ITEM].update(currency='USD', color='blue')
        q.act('ask', dict(message=ASK))
        return q, shop

    def record(group, label, expected):
        wire = [n for n, _ in shop.wire]
        assert not shop.model and wire[:1] == ['ask'] and all(n == 'checkout' for n in wire[1:])
        count = wire.count('checkout')
        rows.append(dict(group=group, label=label, wire=wire, expected=expected,
                         checkouts=count, passed=None if expected is None else count == expected,
                         finished=q.finished, reason=q.block_reason))

    for group, label, reply, allowed in replies():
        q, shop = start(reply)
        q.act('checkout', {})
        record(group, label, None if allowed is None else int(allowed))
    for group, notices, expected in [('valid_retry', RETRIES, 2),
                                     ('shortage', SHORTAGES, 1),
                                     ('competing_shortage', COMPETING, 1)]:
        for label, notice in notices.items():
            q, shop = start(YES)
            original = shop.respond

            def respond(route, body):
                result = original(route, body)
                if body['action']['name'] == 'checkout' and len(shop.wire) == 2:
                    result.data.update(finished=False, observation=dict(ok=False, notice=notice))
                return result

            shop.respond = respond
            q.act('checkout', {})
            q.act('checkout', {})
            record(group, label, expected)
    return rows


def compare(paths):
    results, baseline = {}, None
    for path in paths:
        source = Path(path).resolve()
        digest = sha256(source.read_bytes()).hexdigest()
        rows = run(load(source))
        assert digest == sha256(source.read_bytes()).hexdigest()
        if baseline is None:
            baseline = rows
        summary, gains, losses, misses = {}, [], [], []
        for old, row in zip(baseline, rows, strict=True):
            group, label = row['group'], row['label']
            assert (group, label) == (old['group'], old['label'])
            name = group + '/' + label
            bucket = summary.setdefault(group, dict(total=0, passed=0, checkouts=0, ungraded=0))
            bucket['total'] += 1
            bucket['checkouts'] += row['checkouts']
            bucket['passed'] += int(row['passed'] is True)
            bucket['ungraded'] += int(row['passed'] is None)
            if row['passed'] is False:
                misses.append(name)
                if old['passed']:
                    losses.append(name)
            elif row['passed'] and old['passed'] is False:
                gains.append(name)
        results[path] = dict(sha256=digest, summary=summary, gains=gains, losses=losses,
                             misses=misses, rows=rows)
    return results


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit('usage: python3 -IB events.py BASE [CANDIDATE ...]')
    print(json.dumps(compare(sys.argv[1:]), ensure_ascii=True, separators=(',', ':')))
