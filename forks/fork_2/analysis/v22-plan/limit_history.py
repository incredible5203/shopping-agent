"""Reproduce the v21 limit decisions offline from private/oro.

python3 -I -B forks/fork_2/analysis/v22-plan/limit_history.py

The first group feeds synthetic refusal observations directly to the reader.
It measures parser state only. The second uses the I9 store through the
forced ending and scripted model loop, following the v21 Codex budget probe
(notes/review-fork2-v21-codex-2026-12-15/scripts/budget-Codex.py).
Assertions pin historical behavior, including bugs. Neither group measures
how often a case occurs in a race.
"""
import hashlib
import runpy
from pathlib import Path


FORK = Path('forks/fork_2')
AGENT = FORK / 'agent_v21.py'
SHA = '68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08'
FS = runpy.run_path(str(FORK / 'analysis/v21-instruments/fixture_store.py'), run_name='lib')
LIB = FS['LIB']
ITEM = [('cardigan', 'Cardigans', 1, ['color: blue'])]
REQUEST = 'Buy one blue cardigan for at most 2000 in total.'


def fixture(module, client, alternative=None, left=35):
    rows = list(LIB['CARDS'])
    if alternative is not None:
        rows.append(LIB['listing'](FS['CHEAP'], 'Cardigans', alternative, {'color': 'blue', 'material': 'cotton'}))
    store = FS['Store'](rows, events=[('budget', 1200)], refusal_shape='race', budget_holds=False)
    ep = FS['episode'](module, client, store, ITEM, budget=2000, cart=[(FS['BLUE'], 1)], steps=left + 1)
    ep.request = REQUEST
    assert store.cart_state()['total'] == 1500 and ep.left() == left
    return ep, store


def reader(module, client, name, sequence):
    ep, store = fixture(module, client)
    for text, expected in sequence:
        ep.checkout_refused({'observation': {'refusal': [text]}})
        ground = ep.trace[-1]['ground']
        limit = getattr(ep, 'stated_limit', None)
        over = ep.over_stated_limit()
        print(f'{name} | {text} | ground={ground}, stated_limit={limit}, over_stated_limit={over}')
        assert (ground, limit, over) == expected
    assert not store.calls


def checkout(module, client, name, expected, *, alternative=None, retry_steps=None):
    ep, store = fixture(module, client, alternative, retry_steps or 35)
    if retry_steps is None:
        FS['force_end'](ep, module, REQUEST)
    else:
        ep.no_credit, ep.msg_limit = False, 0
        ep.chat = [dict(role='system', content='guide'), dict(role='user', content=REQUEST)]

        def post(self, route, body):
            if route == '/environment/call':
                return LIB['Reply'](store.respond(body))
            msg = dict(role='assistant', content='{}')
            if body.get('tools'):
                call = dict(id=f'step{ep.loop_calls}', type='function', function=dict(name='checkout', arguments='{}'))
                msg = dict(role='assistant', tool_calls=[call])
            choice = dict(message=msg, finish_reason='tool_calls' if 'tool_calls' in msg else 'stop')
            return LIB['Reply'](dict(choices=[choice], usage=dict(cost=0.0004)))

        client.post_verbose = post
        ep.turns(8, ep.limits.spend_hard)
    result = FS['outcome'](ep, store)
    paid = sum(store.listings[k]['price'] * q for k, q in result['bought'].items())
    holds = sum(row['kind'] == 'line_hold' for row in ep.trace)
    print(f"{name} | stated_limit={ep.stated_limit}, holds={holds}, {result['outcome']}, paid={paid} | {store.calls}")
    assert not store.events and ep.stated_limit == 1200
    assert (result['outcome'], paid, holds) == expected


def main():
    assert hashlib.sha256(AGENT.read_bytes()).hexdigest() == SHA
    module, client = FS['load'](str(AGENT))
    print(f'{AGENT} sha256={SHA}')
    print('Synthetic cases. Original total budget 2000. One line held at 1500.')
    print('Reader state only, no checkout. Each named case starts fresh.')
    reader(module, client, 'dimension', [('The shelf must be at least 1200 mm wide.', ('limit', 1200, True))])
    reader(module, client, 'relaxation', [
        ('My new budget is 1200 in total.', ('limit', 1200, True)),
        ('My new budget is now 1600 in total.', ('budget up', 1200, True)),
    ])
    reader(module, client, 'within new cap', [('My new budget is 1600 in total.', ('budget up', None, False))])
    reader(module, client, 'old and new', [
        ('My new budget is 1200 in total. The previous limit was 2000.', ('budget up', None, False)),
    ])
    print('Store outcomes. The first checkout states a new total limit of 1200. The store accepts retries.')
    checkout(module, client, 'forced ending, replacement 1200', ('bought', 1200, 0), alternative=1200)
    checkout(module, client, 'forced ending, replacement 1300', ('declined', 0, 0), alternative=1300)
    checkout(module, client, 'loop with 2 actions', ('bought', 1500, 0), retry_steps=2)
    checkout(module, client, 'loop with 35 actions', ('bought', 1500, 2), retry_steps=35)


if __name__ == '__main__':
    main()
