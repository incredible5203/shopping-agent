"""Local diagnostics for the fork_2 v22 follow-up plan.

Run with python3 -I -B and a fork_2 source path. Each JSON line describes
an observation. The final row counts differences from the proposed outcomes.
Use --check to return a failing exit status for any difference.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy

CHECKS = Path(__file__).resolve().parents[2] / 'checks'


def suite(name):
    return runpy.run_path(str(CHECKS / (name + '.py')), run_name='lib')


def reviews(path):
    lib = suite('v22_cart_review_repair')
    agent = lib['fixture']['load'](str(path))
    a, b, garment = lib['A'], lib['B'], lib['garment']
    for start, end, stock, pick, expected in [
        (75, None, True, 'cheapest', False), (120, 75, True, 'cheapest', False),
        (75, 70, True, 'cheapest', False), (75, 125, True, 'cheapest', True),
        (75, None, False, 'cheapest', True), (75, None, True, 'any', True),
        (100, None, True, 'cheapest', True),
    ]:
        ep, store, prompts = lib['build'](
            agent, [garment(a, 100), garment(b, start, in_stock=stock)], {'ok': True})
        if pick == 'any':
            ep.items[0].pick = ep.brief['pick'] = pick
            ep.request = 'Buy a wool scarf.'
        ep.check_cart()
        if end is not None:
            lib['read'](ep, store, b, price=end)
        facts = ep.review_facts({a: 1}, {a: 1}, True) if hasattr(ep, 'review_facts') else {}
        result = lib['checks']['checkout'](ep, store, 'act')
        yield dict(case=f'{pick} stock={stock} {start} to {end or start}', expected=expected,
                   actual=result, facts=[v['state'] for v in facts.values()], reviews=len(prompts),
                   calls=store.calls, visible=lib['shown'](prompts[0]))
    for color, stock, expected in [('red', 2, False), ('blue', 1, False), ('blue', 2, True)]:
        row = garment(a, 100, attributes={**lib['FACTS'], 'color': color}, in_stock=stock)
        ep, store, prompts = lib['build'](agent, [row], {'ok': True},
                                          needs=('material: wool', 'color: blue'), quantity=2)
        ep.request = 'Buy two blue wool scarves.'
        ep.items[0].pick = ep.brief['pick'] = 'any'
        ep.check_cart()
        facts = ep.review_facts({a: 2}, {a: 1}, True) if hasattr(ep, 'review_facts') else {}
        result = lib['checks']['checkout'](ep, store, 'act')
        yield dict(case=f'two blue scarves, held {color}, stock={stock}', expected=expected,
                   actual=result, facts=[v['state'] for v in facts.values()], reviews=len(prompts),
                   calls=store.calls)


def messages(path):
    lib = suite('v22_cart_consent_repair')
    yes, ask, explicit, tell = (lib[k] for k in ('YES', 'APPROVE', 'EXPLICIT', 'NOTIFY'))
    for name, duty, answer, expected in [
        ('direct yes', explicit, yes, True), ('direct no', explicit, lib['NO'], False),
        ('explicit neutral', explicit, 'Thanks.', False), ('veto neutral', ask, 'Thanks.', True),
        ('wait control', ask, 'Wait, not yet.', False), ('wait', ask, 'Please wait.', False),
        ('defer', ask, 'Not now.', False), ('cancel', ask, 'Cancel the order.', False),
        ('notice cancel', tell, 'Cancel the order.', False),
        ('withdraw', explicit, 'Yes. Actually, cancel the order.', False),
        ('explicit paraphrase', 'Only place the order after I approve it.', 'Thanks.', False),
        ('strict', ask, 'Only if the total is under 149 US cents.', False),
        ('strict with yes', ask, 'Yes, if the total is under 149 US cents.', False),
        ('inclusive', ask, 'Only if the total is at most 150 US cents.', True),
        ('mixed', ask, 'Only if the total is at most 150 US cents and the item is red.', False),
        ('color only', ask, 'Only if the cardigan is red.', False),
    ]:
        ep, store = lib['setup'](path, [duty], left=2, replies=[answer])
        ep.chat[-1]['content'] = ep.request
        ep.gate('order')
        ep.bare_finish()
        assert store.ended and (store.ended[0] == 'bought') == bool(ep.buys)
        yield dict(case=name, duty=duty, answer=answer, expected=expected, actual=bool(ep.buys),
                   ending=store.ended, messages=store.messages)

    for question, expected in [
        ('May I place the order for a total of 150 US cents?', True),
        ('May I check stock?', False), ('May I check stock for your order?', False),
        ('Can you confirm the delivery address for this order?', False),
        ('May I place the order for a total of 10 US cents?', False),
        ('May I place the order for 10 US cents?', False),
    ]:
        ep, store = lib['setup'](path, [explicit], left=2, replies=[yes])
        ep.chat[-1]['content'] = ep.request
        ep.send([(1, '', question)], floor=1)
        ep.bare_finish()
        assert store.ended and (store.ended[0] == 'bought') == bool(ep.buys)
        yield dict(case=question, answer=yes, expected=expected, actual=bool(ep.buys),
                   ending=store.ended, messages=store.messages)


def procedures(path):
    lib = suite('v22_cart_consent_repair')
    fixture = lib['CHECKS']['FIXTURE']
    agent = fixture['load'](str(path))
    choose = 'Ask me which color I prefer before choosing an item.'
    price = 'If the price changes, check with me before buying.'
    for name, step, when, answer, notes, expected in [
        ('choice', choose, 'choose', 'Blue, please.', [], 'ask before write'),
        ('unconstrained', '', 'choose', 'Blue, please.', [], 'buy without asking'),
        ('exclude blue', lib['APPROVE'], 'order', 'Yes, but nothing in blue.', [], 'no blue order'),
        ('blue requested', lib['APPROVE'], 'order', 'Yes, blue please.', [], 'buy blue'),
        ('no event', price, 'order', lib['YES'], [], 'buy without asking'),
        ('stock event', price, 'order', lib['YES'], ['A different item went out of stock.'], 'buy without asking'),
        ('price event', price, 'order', lib['YES'], ['The price changed.'], 'ask before checkout'),
    ]:
        store = fixture['Store'](fixture['LIB']['CARDS'], replies=[answer, lib['YES']])
        cart = [] if when == 'choose' else [(lib['BLUE'], 1)]
        ep = fixture['episode'](*agent, store, [('cardigan', 'Cardigans', 1, [])],
                                budget=2000, cart=cart, steps=24)
        ep.request = 'Buy one cardigan under 2000 US cents. ' + step
        ep.brief.update(budget_unit='US cents', process=[dict(when=when, step=step, messages=1)] if step else [])
        ep.chat = [dict(role='system', content='guide'), dict(role='user', content=ep.request)]
        ep.read_process(ep.brief)
        ep.msg_limit = 2
        ep.keep_messages()
        ep.notes = notes.copy()
        start = len(store.calls)
        ep.finish()
        calls = store.calls[start:]
        order = {k: v for k, v in store.ended[1].items() if v > 0} if store.ended else {}
        if name in ('exclude blue', 'blue requested'):
            outcome = 'buy blue' if lib['BLUE'] in order else 'no blue order'
        elif not store.messages:
            outcome = 'buy without asking' if order else 'no order'
        elif when == 'choose':
            outcome = ('ask before write' if calls[0].startswith('message ') and
                       'color' in store.messages[0].lower() and lib['BLUE'] in order else 'other')
        else:
            outcome = 'ask before checkout' if calls[0].startswith('message ') and order else 'other'
        yield dict(case=name, expected=expected, actual=outcome, ending=store.ended,
                   calls=calls, answer=answer, notes=notes)


def markers():
    yield 'clean', {}
    yield 'known negative', dict(was_applied=False)
    yield 'applied', dict(applied=False)
    yield 'status', dict(status='refused')
    yield 'rejected', dict(rejected=True)
    yield 'nested', dict(meta={'refused': True})
    yield 'same id', dict(item_id='same')
    yield 'wrong id', dict(item_id='other')
    yield 'wrong count', dict(count=3)


def amend(body, lines, change, first):
    if 'item_id' in change or 'count' in change:
        row = body[lines][0]
        if change.get('item_id') == 'same':
            change = dict(item_id=first)
        row.update(change)
        return False
    body.update(change)
    return bool(change)


def writes(path):
    lib = suite('v22_cart_amount_repair')
    agent = lib['F']['load'](str(path))
    basket = lib['BASKET']
    for style in 'AB':
        for name, change in markers():
            class Store(lib['ReceiptStore']):
                def respond(self, envelope):
                    old = self.cart.copy()
                    result = super().respond(envelope)
                    if envelope['action']['name'] == self.cart_tool and self.cart == basket:
                        body = next(iter(result['observation'].values()))
                        if amend(body, self.fields, change, lib['A']):
                            # A rejected second write echoes the proposal but keeps the first line.
                            self.cart = old
                    return result

            store = Store(style, 'free', False)
            ep = lib['M']['episode'](*agent, store, 175, 'total', 1, True)
            ep.absorb([store.listing(ident) for ident in store.listings])
            assert set(basket) <= ep.rows.keys()
            tool = next(t['function'] for t in ep.tools if t['function']['name'] == store.cart_tool)
            tool['description'] += (' item_id and count, when present, repeat the product ID and quantity.'
                                    ' applied=false, rejected=true, status=refused or meta.refused=true'
                                    ' indicate that the proposed update did not take effect.')
            ep.carry_plan(dict(basket), ep.cart_calls(basket, []), ep.roles['cart'], ep.roles['buy'], [])
            expected = [170] if name in ('clean', 'same id') else []
            if store.decision_totals == [170]:
                assert store.ended == ('bought', basket)
            yield dict(case=f'{style} {name}', expected=expected, actual=store.decision_totals,
                       local=ep.cart_lines, store=store.cart, ending=store.ended,
                       failed_edits=getattr(ep, 'failed_edits', None))


def judge(_path, checker=None):
    lib = suite('v22_cart_judge_repair')
    for name, change in markers():
        sample = lib['ReceiptTests']('test_exact')
        sample.setUp()
        amend(sample.body, 'trolley_items', change, 'blue')
        quote = sample.quote() if checker is None else checker(
            sample.world, sample.carts, {1: sample.prices, 2: sample.prices}, 0, 1)
        yield dict(case=name, expected=name in ('clean', 'same id'), actual=bool(quote))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--v23-judge', action='store_true', help='Use the extended independent receipt checker')
    args = parser.parse_args()
    path = args.source.resolve()
    print(json.dumps(dict(source_sha256=sha256(path.read_bytes()).hexdigest())))
    gaps = {}
    for group in (messages, procedures, reviews, writes, judge):
        if group is judge and args.v23_judge:
            verify = runpy.run_path(str(CHECKS.parent / 'analysis/v23-build/receipts.py'))
            rows = list(judge(path, verify['current_quote']))
        else:
            rows = list(group(path))
        for row in rows:
            print(json.dumps(dict(group=group.__name__, **row), sort_keys=True))
        gaps[group.__name__] = dict(different=sum(r['actual'] != r['expected'] for r in rows), cases=len(rows))
    print(json.dumps(dict(differences=gaps), sort_keys=True))
    return int(args.check and any(r['different'] for r in gaps.values()))


if __name__ == '__main__':
    raise SystemExit(main())
