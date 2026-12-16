"""Generated local combinations from the preregistered v23 holdout design.

Run with a source path and --seed set to the first combined SHA-256.
Keep that seed when checking a later revision against the opened cases.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import random
import runpy

here = Path(__file__).resolve().parent
if not (here / 'v22_mutation_quotes.py').is_file():
    here = Path('forks/fork_2/checks').resolve()
mut = runpy.run_path(str(here / 'v22_mutation_quotes.py'))
review = runpy.run_path(str(here / 'v22_review_correction.py'))
fixtures, listing = mut['FIXTURE'], mut['LISTING']
first, second = 'p-tall', 'p-short'
approve = 'Please ask for my approval before ordering. Wait for my approval before placing the order.'
notify = 'Tell me the total before ordering.'
yes = 'Yes, proceed.'


def result(ep, store, basket, price, calls=None, **extra):
    if not ep.finished:
        ep.bare_finish()
    state, bought = store.ended or ('unfinished', {})
    active = {i: q for i, q in bought.items() if q}
    if hasattr(store, 'decision_totals'):
        payments = store.decision_totals
    else:
        payments = [int(c.split()[1]) for c in store.calls if c.startswith('checkout ')]
    expected = [price] if basket else []
    ok = (ep.finished and ep.left() >= 0 and state == ('bought' if basket else 'declined')
          and active == basket and payments == expected and not ep.model_rows)
    return dict(ok=ok, outcome=state, expected=basket, ordered=active, expected_charges=expected,
                charges=payments, calls=store.calls if calls is None else calls,
                messages=store.messages, left=ep.left(), **extra)


def receipts(agent, rng, price, qty):
    a, b = mut['HELD'], mut['HOOD']
    want = {a: qty, b: 1}
    other = rng.randint(55, 121)
    total = price * qty + other
    for style in 'AB':
        for mode in ('equivalent', 'metadata', 'id conflict', 'quantity conflict', 'rejected echo'):
            class Store(mut['MutationStore']):
                def __init__(self):
                    super().__init__(style, '')
                    self.listings[a].update(price=price, in_stock=qty)
                    self.listings[b].update(price=other)
                    self.actions = []

                def respond(self, envelope):
                    self.actions.append(envelope['action'])
                    before = self.cart.copy()
                    reply = super().respond(envelope)
                    if envelope['action']['name'] == self.cart_tool:
                        body = next(iter(reply['observation'].values()))
                        for line in body[self.fields]:
                            selected = line[self.line_keys['id']]
                            line.update(item_id=selected, count=want[selected])
                            if mode == 'metadata':
                                line.update(seller_id='shop', review_status='rejected',
                                            product_metadata={'status': 'refused'})
                            if selected == b and mode == 'id conflict':
                                line['item_id'] = 'another-product'
                            if selected == b and mode == 'quantity conflict':
                                line['count'] += 1
                            entries = list(line.items())
                            rng.shuffle(entries)
                            line.clear()
                            line.update(entries)
                        if mode == 'rejected echo' and b in self.cart:
                            self.cart = before
                            body['operation'] = dict(status='rejected')
                    return reply

            store = Store()
            ep = mut['episode'](*agent, store, total, 'total', qty, True)
            ep.absorb([store.listing(i) for i in store.listings])
            tool = next(t['function'] for t in ep.tools if t['function']['name'] == store.cart_tool)
            tool['description'] += (' item_id and count repeat the product identifier and ordered units.'
                                    ' operation.status rejected means the mutation did not apply.'
                                    ' Seller and product review metadata describe the listing only.')
            calls = ep.cart_calls(want, [])
            assert len(calls) == 2 and calls[1][store.cart_args['article']] == b
            ep.carry_plan(want.copy(), calls, ep.roles['cart'], ep.roles['buy'], [])
            allowed = mode in ('equivalent', 'metadata')
            before_fallback = ep.finished
            data = result(ep, store, want if allowed else {}, total, store.actions,
                          at_batch_end=store.cart, needed_fallback=not before_fallback)
            data['ok'] &= (store.cart == ({a: qty} if mode == 'rejected echo' else want)
                           and before_fallback == allowed)
            yield f'{style} {mode}', data


def shop(agent, price, replies, steps, initial=True):
    colors = ('violet', 'cream')
    rows = [dict(listing(ident, 'Towels', value, dict(color=color, material='cotton')),
                 title='Cotton towel') for ident, value, color in zip((first, second), (price, price-29), colors)]
    store = fixtures['Store'](rows, replies=replies)
    ep = fixtures['episode'](*agent, store, [('towel', 'Towels', 1, [])],
                             budget=price+100, cart=[(first, 1)] if initial else [], steps=22)
    ep.request = 'Buy one cotton towel. ' + ' '.join(text for _, text in steps)
    ep.chat = [dict(role='system', content='guide'), dict(role='user', content=ep.request)]
    ep.brief.update(budget_unit='US cents', process=[
        dict(step=text, when=stage, messages=1) for stage, text in steps])
    ep.ask = lambda *a, **k: None
    ep.read_process(ep.brief)
    ep.msg_limit = len(replies)
    ep.keep_messages()
    return ep, store


def authority(agent, price):
    for name, response, allowed in [
        ('same currency', yes, True), ('wrong amount', yes, False),
        ('withdraw', 'Yes. On second thought, cancel my order.', False),
        ('delivery failed', fixtures['DELIVERY_FAIL'], False),
        ('strict', f'Yes, if the total is under {price} US cents.', False),
        ('inclusive', f'Yes, if the total is at most {price} US cents.', True),
        ('defer then yes', 'Please wait.', True), ('defer then neutral', 'Please wait.', False),
    ]:
        defer = name.startswith('defer')
        replies = ['Thanks.', response] + ([yes if allowed else 'Thanks.'] if defer else [])
        steps = [('order', notify), ('order', approve)]
        ep, store = shop(agent, price, replies, steps)
        if name in ('same currency', 'wrong amount'):
            ep.tell_total(ep.process)
            amount = (price - int(not allowed)) / 100
            text = f'May I submit the order at USD {amount:.2f}?'
            ep.send([(1, '', text)], floor=1)
        else:
            ep.gate('order')
        early = len(store.messages)
        if defer:
            ep.gate('order')
            early = len(store.messages)
            ep.act(ep.roles['cart_view'], {})
            ep.gate('order')
        data = result(ep, store, {first: 1} if allowed else {}, price)
        data['ok'] &= (early == 2 and len(store.messages) == 2 + defer
                       and str(price) in store.messages[0] and '?' not in store.messages[0])
        yield name, data


def choice(agent, price):
    choose = ('choose', 'Before choosing a towel, ask me which color I prefer.')
    for mode, answer, allowed in [('selected', 'Violet, please.', True),
                                  ('lost', fixtures['DELIVERY_FAIL'], False),
                                  ('no approval', 'Violet, please.', False),
                                  ('wrong alternative', 'Violet, please.', False)]:
        ep, store = shop(agent, price, [answer, 'No, do not order.' if mode == 'no approval' else yes],
                         [choose, ('order', approve)], False)
        if mode == 'wrong alternative':
            if ep.run_cart({second: 1}, [], 1):
                ep.gate('order')
        else:
            ep.finish()
        data = result(ep, store, {first: 1} if allowed else {}, price)
        data['ok'] &= bool(store.calls and store.calls[0].startswith('message ')
                           and 'color' in store.calls[0].lower())
        if mode == 'lost':
            data['ok'] &= not any('=' in c for c in store.calls)
        if mode in ('selected', 'no approval'):
            data['ok'] &= len(store.messages) == 2 and store.calls[1] == first + '=1' and store.calls[2].startswith('message ')
        yield 'choice ' + mode, data


def products(agent, price, qty):
    for checked in (False, True):
        for mode in ('enough', 'short', 'restocked', 'new shortage', 'rival', 'accessory', 'wrong material'):
            fact = {'color': 'green', 'material': 'stoneware'}
            stock = qty - int(mode in ('short', 'restocked'))
            product = dict(listing(first, 'Mugs', price, fact), title='Stoneware mug', in_stock=stock)
            if mode == 'wrong material':
                product.update(title='Clay mug', attributes={**fact, 'material': 'clay'})
            rows = [product]
            if mode in ('rival', 'accessory'):
                title = 'Stoneware mug' if mode == 'rival' else 'Replacement lid for mug'
                rows.append(dict(listing(second, 'Mugs', price-27, fact), title=title, in_stock=qty))
            ep, store, prompts = review['make_episode'](
                *agent, rows, [('mug', 'Mugs', qty, ['material: stoneware'])],
                [(first, qty)], {'ok': True}, unit='US cents')
            ep.request = f'Buy {qty} of the cheapest stoneware mug.'
            ep.items[0].pick = ep.brief['pick'] = 'cheapest'
            if checked:
                ep.check_cart()
            if mode in ('restocked', 'new shortage'):
                store.listings[first]['in_stock'] = qty - int(mode == 'new shortage')
                seen = ep.act(ep.roles['open'], {'item_id': first})
                ep.observe(ep.roles['open'], seen['observation'])
            allowed = mode in ('enough', 'restocked', 'accessory')
            data = result(ep, store, {first: qty} if allowed else {}, price * qty, reviews=len(prompts))
            data['ok'] &= len(prompts) == int(checked)
            yield f'{"reviewed" if checked else "forced"} {mode}', data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path)
    parser.add_argument('--seed', required=True)
    args = parser.parse_args()
    if len(args.seed) != 64 or any(c not in 'abcdef0123456789' for c in args.seed):
        parser.error('expected a lower-case SHA-256 seed')
    rng = random.Random(int(args.seed, 16))
    price, qty = rng.randint(211, 519), rng.randint(2, 4)
    agent = fixtures['load'](str(args.agent.resolve()))
    print(json.dumps(dict(source=sha256(args.agent.read_bytes()).hexdigest(), seed=args.seed, price=price, quantity=qty)))
    rows = [*receipts(agent, rng, price, qty), *authority(agent, price),
            *choice(agent, price), *products(agent, price, qty)]
    for name, record in rows:
        print(json.dumps(dict(case=name, **record), sort_keys=True))
    passed = sum(bool(r['ok']) for _, r in rows)
    print(json.dumps(dict(passed=passed, cases=len(rows))))
    return int(passed != len(rows))


if __name__ == '__main__':
    raise SystemExit(main())
