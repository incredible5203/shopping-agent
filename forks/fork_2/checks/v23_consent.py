"""Offline v23 shopper authority tests with scripted model and store responses."""
import argparse
from pathlib import Path
import runpy

checks = Path(__file__).resolve().parent
if not (checks / 'v22_cart_consent_repair.py').exists():
    checks = Path('forks/fork_2/checks').resolve()
consent = runpy.run_path(str(checks / 'v22_cart_consent_repair.py'))
fixture = consent['CHECKS']['FIXTURE']
yes, approve, explicit = (consent[k] for k in ('YES', 'APPROVE', 'EXPLICIT'))
first, second = 'p-linen', 'p-woven'


def setup(agent, step, answers, extra=()):
    goods = [dict(fixture['LIB']['listing'](ident, 'Scarves', 175, dict(color=color, material='linen')),
                  title='Linen scarf') for ident, color in [(first, 'indigo'), (second, 'white')]]
    store = fixture['Store'](goods, replies=answers)
    ep = fixture['episode'](*agent, store, [('scarf', 'Scarves', 1, [])],
                            budget=220, cart=[(first, 1)], steps=18)
    ep.request = 'Buy one scarf for at most 220 US cents. ' + step + ' ' + ' '.join(extra)
    ep.chat = [dict(role='system', content='guide'), dict(role='user', content=ep.request)]
    ep.brief.update(budget_unit='US cents', process=[dict(when='order', step=s, messages=1)
                                                   for s in [step, *extra]])
    ep.read_process(ep.brief)
    ep.msg_limit = len(answers)
    ep.keep_messages()
    return ep, store


def outcome(ep, store, expected):
    ep.bare_finish()
    bought = {k: v for k, v in (store.ended or (None, {}))[1].items() if v}
    calls = [c for c in store.calls if c.startswith('checkout')]
    return (ep.finished and ep.left() >= 0 and bought == ({expected: 1} if expected else {})
            and calls == (['checkout 175'] if expected else [])
            and store.ended[0] == ('bought' if expected else 'declined'))


def cases(agent):
    for text, bought in [
            ('May I place your order for 17 US cents?', False),
            ('May I buy the scarf at USD 1.75?', True),
            ('Can you confirm the order total of 175 US cents?', False),
            ('Can I check out the stock for this order?', False),
            ('May I place the order for 1 scarf at 175 US cents?', True),
            ('May I place the order at USD 1.75 for a total of 180 US cents?', False),
            ('Are you happy with this basket?', True)]:
        ep, store = setup(agent, explicit, [yes])
        ep.send([(1, '', text)], floor=1)
        yield text, outcome(ep, store, first if bought else None)
    for reply, expected in [
            ('Yes, if the total is at most 175 US cents.', first),
            ('Yes, if the total is less than 175 US cents.', None),
            ('Yes, as long as the total is at most USD 1.75 and the scarf is indigo.', first),
            ('Yes, if the total is at most 175 US cents and the scarf is white.', None),
            ('Yes, if the total is at most 175 US cents and shipping is guaranteed.', None),
            ('Yes. Actually, cancel the purchase.', None)]:
        ep, store = setup(agent, explicit, [reply])
        ep.gate('order')
        yield reply, outcome(ep, store, expected)
    for name, response, allowed in [('cancel', 'Please cancel the order.', False),
                                    ('exclusion', 'Yes, but nothing in indigo.', True)]:
        ep, store = setup(agent, approve, [response, yes])
        ep.gate('order')
        assert ep.run_cart({second: 1}, [first], 1)
        ep.gate('order')
        yield name + ' then switch', outcome(ep, store, second if allowed else None) and len(store.messages) == 1 + allowed
    for later, expected in [(yes, first), ('Thanks.', None)]:
        ep, store = setup(agent, approve, ['Please wait.', later])
        ep.gate('order')
        ep.gate('order')
        assert len(store.messages) == 1
        ep.act(ep.roles['cart_view'], {})
        ep.gate('order')
        yield 'later ' + later, outcome(ep, store, expected) and len(store.messages) == 2
    for repeat in (False, True):
        ep, store = setup(agent, 'If the price changes, check with me before buying.', [yes, yes])
        ep.notes = ['Another item went out of stock.']
        ep.gate('order')
        before = len(store.messages)
        ep.notes.append('The price changed.')
        ep.gate('order')
        ep.notes.append('The price rose.' if repeat else 'Another item is sold out.')
        ep.gate('order')
        yield f'price duty repeated={repeat}', before == 0 and outcome(ep, store, first) and len(store.messages) == 1 + repeat
    for reply in [yes, 'No, please do not order.']:
        extra = ['Confirm my delivery address before ordering.']
        ep, store = setup(agent, explicit, ['Yes, that is the address.', reply], extra)
        plain = ep.ask

        def ask(kind, prompt, *args, **kwargs):
            if kind != 'gate':
                return plain(kind, prompt, *args, **kwargs)
            done = bool(store.messages)
            call = None if done else dict(tool='message_customer',
                                          args={'text': 'Can you confirm the address for this order?'})
            return dict(call=call, steps=[dict(step=s, done=done, lines=[2] if done else [])
                                         for s in [explicit, *extra]], needs=[], hold='')

        ep.ask = ask
        ep.gate('order')
        yield 'address then ' + reply, outcome(ep, store, first if reply == yes else None) and len(store.messages) == 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('agent', type=Path)
    agent = fixture['load'](str(parser.parse_args().agent.resolve()))
    rows = list(cases(agent))
    for label, ok in rows:
        print('ok' if ok else 'BAD', label)
    print(f'passed {sum(bool(ok) for _, ok in rows)} of {len(rows)}')
    return int(any(not ok for _, ok in rows))


if __name__ == '__main__':
    raise SystemExit(main())
