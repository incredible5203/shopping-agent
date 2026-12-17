"""Cross-check shopper, quoted product and active lines through the actual wire with no model credit."""
import json
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'v1-build'/'independent'))
from review import ASK, Clock, ITEM, YES, check, load, seed


def run(a):
    rows = []

    def store(answers):
        a.time = Clock()
        a._PACE.at = 0
        q, s = seed(a, answers, steps=8, messages=len(answers))
        q.cost, q.no_credit = .048855, True
        q.rows[ITEM].update(currency='USD', color='blue')
        return q, s

    def finish(case, q, s, legal):
        if not q.finished:
            q.bare_finish()
        acts = [k for k, _ in s.wire]
        errors = [t['kind'] for t in q.trace if 'fault' in t['kind'] or 'crash' in t['kind']]
        terminal = 'checkout' if legal else 'decline'
        ok = (q.finished and not s.model and not errors and acts[-1:] == [terminal]
              and sum(k in ('decline','checkout') for k in acts) == 1)
        rows.append(dict(case=case, expected=terminal, wire=s.wire, errors=errors, models=s.model, ok=ok))

    for name, question, reply, legal in [
        ('named_sku', f'May I order one blue mug ({ITEM}) for 9 USD?', 'Yes.', True),
        ('different_sku', 'May I order one blue mug (M-99999) for 9 USD?', 'Yes.', False),
        ('different_product', 'May I order one blue hat for 9 USD?', 'Yes.', False),
        ('different_colour', 'May I order one red mug for 9 USD?', 'Yes.', False),
        ('different_quantity', 'May I buy two blue mugs for 9 USD?', 'Yes.', False),
        ('tag_confirmation', 'Do you approve the price for this order?', 'Yes.', False),
        ('divided_question', 'May I buy the mug or should I wait?', 'Yes.', False),
        ('fee', 'May I order one mug for 9 USD plus 2 USD delivery?', 'Yes.', False),
        ('currency', 'May I order the mug at 9 sek?', 'Yes.', False),
        ('wrong_target', ASK, 'Please place the order for the plate.', False),
        ('charge_changed', ASK, 'Buy it for 9 USD plus 1 USD shipping.', False),
        ('same_total', ASK, 'Please place the order for the mug.', True),
    ]:
        q, s = store([reply])
        q.act('ask', dict(message=question))
        finish(name, q, s, legal)

    for label, change, fix, renew in [
        ('original_after_removal', True, False, True),
        ('edit_without_permission', True, True, False),
        ('edit_and_renew', True, True, True),
        ('unrelated_receipt', False, False, False),
    ]:
        edit = 'Please remove the plate.' if change else 'Email the receipt for the plate.'
        q, s = store([YES, edit, YES])
        sku = 'P-4637'
        q.rows[sku] = dict(sku=sku, title='Plate', category='plates', price=5, currency='USD', stock=2)
        q.items.append(a.Item('plate', 'plates', 1, []))
        q.brief['items'].append(dict(name='plate', shelf='plates', quantity=1, musts=[]))
        q.seen_order.append(sku)
        q.cart_lines[sku] = 1
        q.request = q.view['query'] = 'Buy one mug and one plate. ' + check.DUTY
        q.act('ask', dict(message='May I order one mug and one plate for 14 USD?'))
        assert not q.gate_due('order')
        q.act('ask', dict(message='Would you like an email receipt?'))
        if fix:
            # The seeded setter returns the complete new basket as the merchant's receipt.
            q.act('set_quantity', dict(sku=ITEM, qty=1))
            assert q.cart_lines == {ITEM: 1}
        if renew:
            q.act('ask', dict(message=ASK if fix else 'May I order one mug and one plate for 14 USD?'))
        finish(label, q, s, not change or fix and renew)
    return rows


if __name__ == '__main__':
    a = load(sys.argv[1])
    rows = run(a)
    print(json.dumps(dict(sha256=a.source_digest, fixture_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                          passed=sum(r['ok'] for r in rows), cases=len(rows),
                          failed=[r['case'] for r in rows if not r['ok']], rows=rows), indent=2))
