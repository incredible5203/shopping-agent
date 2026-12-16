"""Independent offline combinations registered in analysis/v22-plan/cart-repair-holdout.md.

Run with an explicit input path and --seed-sha256 equal to the candidate digest.
Use --regression only to replay a previously opened seed. Optional --extras
tests changed SKU and quantity at the same price separately from the holdout.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import random
import runpy

HERE = Path(__file__).resolve().parent
M = runpy.run_path(str(HERE / 'v22_mutation_quotes.py'), run_name='lib')
R = runpy.run_path(str(HERE / 'v22_review_correction.py'), run_name='lib')
F, listing = M['FIXTURE'], M['LISTING']
A, B = M['HELD'], M['HOOD']
NOTICE = 'Tell me the total before ordering.'
CONSENT = 'Ask me to approve the order before buying. Only order if I say yes.'
YES = 'Yes, proceed.'


def permute(data, seed):
    fields = list(data.items())
    random.Random(seed).shuffle(fields)
    return dict(fields)


class Wrapped(M['MutationStore']):
    def __init__(self, style, a, b, fee, spelling, seed, reverse):
        super().__init__(style, '', fee)
        self.listings[A]['price'], self.listings[B]['price'] = a, b
        self.spelling, self.seed, self.reverse = spelling, seed, reverse
        self.actions = []

    def cart_state(self):
        view = super().cart_state()
        view['total'] += self.fee
        return view

    def current_quote(self):
        body = next(iter(super().current_quote().values()))
        rows = [permute(row, self.seed + j) for j, row in enumerate(body[self.fields])]
        body[self.fields] = list(reversed(rows)) if self.reverse else rows
        body[self.spelling] = self.fee
        body['amount_due' if self.style == 'A' else self.total_key] = self.cart_state()['total']
        return {'receipt': {'basket_snapshot': permute(body, self.seed)}}

    def respond(self, envelope):
        self.actions.append(envelope['action'])
        return super().respond(envelope)


def terminal(ep, store, cart, buy, amount):
    ep.bare_finish()
    actual, items = store.ended or ('unfinished', {})
    active = {key: n for key, n in items.items() if n}
    orders = [call for call in store.calls if call.startswith('checkout')]
    wanted = 'bought' if buy else 'declined'
    ok = (ep.finished and ep.left() >= 0 and actual == wanted and active == (cart if buy else {})
          and orders == ([f'checkout {amount}'] if buy else []))
    return dict(ok=ok, wanted=wanted, ended=store.ended, calls=store.calls, messages=store.messages, left=ep.left())


def wrapped(agent, style, a, b, qty, fee, spelling, seed, reverse, short):
    store = Wrapped(style, a, b, fee, spelling, seed, reverse)
    total = a * qty + b + fee
    cap = total - int(short)
    ep = M['episode'](*agent, store, cap, 'total', qty, True)
    ep.request = f'Buy {qty} blue cardigans and one black hoodie for at most {cap} US cents in total.'
    tool = next(t['function'] for t in ep.tools if t['function']['name'] == store.cart_tool)
    tool['description'] += f' The required charge {spelling} is included in the final amount. Prices are US cents.'
    for key, units in [(A, qty), (B, 1)]:
        M['set_quantity'](ep, store, key, units)
    ep.bare_finish()
    expected = ('declined', {}) if short else ('bought', {A: qty, B: 1})
    ok = (ep.finished and store.ended == expected and store.decision_totals == ([] if short else [total])
          and not store.catalog_reads and len(store.actions) == 3)
    return dict(ok=ok, expected=expected, ended=store.ended, cap=cap, actual=store.decision_totals,
                actions=store.actions, receipt=store.current_quote())


def customer(agent, a, duties, replies, *, b=None, steps=18):
    goods = [listing(A, 'Cardigans', a, {'color': 'blue'})]
    items = [('cardigan', 'Cardigans', 1, ['color: blue'])]
    cart = [(A, 1)]
    if b is not None:
        goods.append(listing(B, 'Hoodies', b, {'color': 'black'}))
        items.append(('hoodie', 'Hoodies', 1, ['color: black']))
        cart.append((B, 1))
    store = F['Store'](goods, replies=replies)
    ep = F['episode'](*agent, store, items, budget=a + (b or 0), steps=steps, cart=cart)
    ep.brief['budget_unit'] = 'US cents'
    ep.request = 'Buy one blue cardigan' + (' and one black hoodie.' if b else '.') + ' ' + ' '.join(duties)
    ep.process = [dict(when='order', step=step, messages=1, reply=step == CONSENT, conditional=False)
                  for step in duties]
    ep.msg_limit = len(replies)
    ep.keep_messages()
    return ep, store


def cart_read(ep, store, *, dollars):
    original = store.cart_state

    def view():
        body = original()
        if dollars:
            body['grand_total_cost'] = {'currency': 'USD', 'amount': body['total'] / 100}
            body['lines'].reverse()
        return body

    store.cart_state = view
    call = {'id': f'cart-read-{ep.step}', 'function': {'name': ep.roles['cart_view'], 'arguments': {}}}
    ep.call_reply([call], 0, call, {})
    store.cart_state = original


def correct(text, cents):
    return any(s in text.lower() for s in (f'{cents} us cents', f'{cents/100:.2f} usd', f'usd {cents/100:.2f}'))


def transfer(agent, a, b, shift, mode):
    ep, store = customer(agent, a, [NOTICE], ['Thank you.', 'Thank you.'], b=b)
    cart_read(ep, store, dollars=False)
    ep.gate('order')
    informed = len(store.messages) == 1 and correct(store.messages[0], a + b)
    limit = a + shift
    ep.take_note([f'For the cardigan: I can spend at most {limit} US cents.'])
    change = {'display': 0, 'exact': shift, 'over': shift + 1}[mode]
    store.listings[A]['price'], store.listings[B]['price'] = a + change, b - change
    cart_read(ep, store, dollars=True)
    ep.gate('order')
    row = terminal(ep, store, {A: 1, B: 1}, mode != 'over', a + b)
    cap = ep.spending_limits.get(('item 1', 'US CENTS'), {}).get('cap')
    row.update(first=a, last=a + change, cap=cap, total=a + b)
    row['ok'] &= (informed and cap == limit and len(store.messages) == 1
                  and store.calls.count('cart_show') == 2 and store.cart_state()['total'] == a + b)
    return row


def alternative(agent, price, gap, qty, stock, restore, conflict):
    held, rival = 'p-knit-cap', 'p-ribbed-cap'
    color = 'green' if conflict else 'blue'
    goods = [dict(listing(held, 'Beanies', price, {'color': color, 'material': 'wool'}),
                  title=f'{color.capitalize()} wool beanie', in_stock=qty + 1),
             dict(listing(rival, 'Beanies', price + gap, {'color': 'blue', 'material': 'wool'}),
                  title='Blue wool beanie', in_stock=stock)]
    verdict = ({'ok': False, 'problems': [f'{held} has green color, not blue.'], 'about': ['color: blue'],
                'better': []} if conflict else {'ok': True})
    ep, store, prompts = R['make_episode'](
        *agent, goods, [('beanie', 'Beanies', qty, ['material: wool', 'color: blue'])], [(held, qty)],
        verdict, unit='US cents')
    ep.request = f'Buy {qty} of the cheapest qualifying blue wool beanie.'
    ep.items[0].pick = ep.brief['pick'] = 'cheapest'
    ep.check_cart()
    before = len(prompts)
    initial = ep.purchase_hold()

    def change(amount):
        store.listings[rival]['price'] = amount
        answer = ep.act(ep.roles['open'], {'item_id': rival})
        ep.observe(ep.roles['open'], answer['observation'])

    change(price - gap)
    reason = ep.purchase_hold()
    proven = type(stock) is int and stock >= qty
    if restore:
        change(price + gap)
    expected = not conflict and (restore or not proven)
    row = terminal(ep, store, {held: qty}, expected, qty * price)
    row.update(judges=len(prompts), initial_hold=initial, cheaper_hold=reason, stock=stock)
    row['ok'] &= (before == len(prompts) == 1 and not store.messages and bool(initial) == conflict
                  and bool(reason) == (conflict or proven) and store.calls.count('open_item') == 1 + int(restore))
    return row


def last_step(agent, amount, answer):
    ep, store = customer(agent, amount, [CONSENT], [answer], steps=4)
    ep.gate('order')
    cart_read(ep, store, dollars=True)
    remaining = ep.left()
    row = terminal(ep, store, {A: 1}, answer == YES, amount)
    row['ok'] &= (remaining == 1 and ep.left() == 0 and len(store.messages) == 1
                  and correct(store.messages[0], amount) and store.calls[-2] == 'cart_show')
    return row


def changed_cart(agent, price, mode, renew):
    total = price * 2
    ep, store = customer(agent, total, [NOTICE, CONSENT], [YES] * 4)
    ep.gate('order')
    key, quantity = A, 1
    if mode == 'swap':
        key = 'p-linen-cardigan'
        other = listing(key, 'Cardigans', total, {'color': 'blue'})
        store.listings[key] = other
        ep.absorb(other)
    if mode == 'quantity':
        store.listings[A]['price'] = price
        ep.items[0].qty = quantity = 2
    assert ep.run_cart({key: quantity}, [A] if mode == 'swap' else [], 1)
    if renew:
        ep.gate('order')
    buy = mode == 'same' or renew
    row = terminal(ep, store, {key: quantity}, buy, total)
    row['ok'] &= (len(store.messages) == (4 if renew and mode != 'same' else 2)
                  and all(correct(text, total) for text in store.messages))
    return row


def cases(seed, extras):
    rng = random.Random(int(seed, 16))
    first, second, qty = rng.randint(211, 480), rng.randint(191, 367), rng.randint(2, 4)
    fee, delta = rng.randint(11, 55), rng.randint(12, 72)
    spellings = rng.sample(['mandatory_fees', 'mandatoryCharges', 'mandatory charges', 'mandatoryFees'], 2)
    for style in ('A', 'B'):
        for index, spelling in enumerate(spellings):
            order = rng.getrandbits(64)
            for short in (False, True):
                yield wrapped, (style, first, second, qty, fee, spelling, order, bool(index), short)
    for mode in ('display', 'exact', 'over'):
        yield transfer, (first, second, delta, mode)
    for stock in (False, True, qty - 1, qty):
        for restore in (False, True):
            yield alternative, (first, delta, qty, stock, restore, False)
    yield alternative, (first, delta, qty, qty, True, True)
    for answer in (YES, 'No, do not place the order.', 'Thanks for checking.'):
        yield last_step, (first + second, answer)
    if extras:
        for mode in ('same', 'swap', 'quantity'):
            for renew in (False, True):
                yield changed_cart, (first, mode, renew)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path)
    parser.add_argument('--seed-sha256', required=True)
    parser.add_argument('--regression', action='store_true', help='replay an earlier seed on a later candidate')
    parser.add_argument('--extras', action='store_true')
    args = parser.parse_args()
    digest = sha256(args.agent.read_bytes()).hexdigest()
    if not args.regression and digest != args.seed_sha256:
        parser.error('the holdout seed must be the pinned candidate SHA-256')
    if len(args.seed_sha256) != 64 or set(args.seed_sha256) - set('0123456789abcdef'):
        parser.error('invalid SHA-256')
    agent = F['load'](str(args.agent.resolve()))
    print(json.dumps(dict(source=digest, seed=args.seed_sha256, regression=args.regression)), flush=True)
    totals = {}
    for test, params in cases(args.seed_sha256, args.extras):
        try:
            row = test(agent, *params)
        except Exception as exc:
            row = dict(ok=False, error=type(exc).__name__, detail=str(exc))
        result = totals.setdefault(test.__name__, [0, 0])
        result[0] += int(row['ok'])
        result[1] += 1
        print(json.dumps(dict(test=test.__name__, params=params, **row), sort_keys=True), flush=True)
    print(json.dumps(dict(passed_of=totals)), flush=True)
    return int(any(got != wanted for got, wanted in totals.values()))


if __name__ == '__main__':
    raise SystemExit(main())
