"""Offline v23 choice checks. Pass the candidate file and optionally --checkout-results."""
import argparse
import copy
import json
import os
from pathlib import Path
import runpy
import sys

FORK = Path('forks/fork_2').resolve() if Path('forks/fork_2').is_dir() else Path(__file__).resolve().parents[1]
F = runpy.run_path(str(FORK / 'analysis/v21-instruments/fixture_store.py'), run_name='lib')
BLUE, BROWN = (row['item_id'] for row in F['LIB']['CARDS'])
COLOR = 'Ask me which color I prefer before choosing an item.'
YES = 'Ask me to approve the order before buying. Only order if I say yes.'


def episode(agent, answers, *, steps=16, limit=2, duties=(COLOR,), order=False, cart=()):
    store = F['Store'](F['LIB']['CARDS'], replies=answers)
    ep = F['episode'](*agent, store, [('cardigan', 'Cardigans', 1, [])], budget=2000, cart=cart, steps=steps)
    process = [dict(when='choose', step=s, messages=1) for s in duties]
    if order:
        process.append(dict(when='order', step=YES, messages=1))
    ep.request = 'Buy one cardigan under 2000 US cents. ' + ' '.join(s['step'] for s in process)
    ep.brief.update(process=process, budget_unit='US cents')
    ep.chat = [dict(role='system', content='guide'), dict(role='user', content=ep.request)]
    ep.read_process(ep.brief)
    ep.msg_limit = limit
    ep.keep_messages()
    return ep, store


def examples(agent):
    for name, answers, kwargs, expected, messages in [
        ('before write', ['Blue please.'], {}, BLUE, 1),
        ('delegate', ['No preference.'], {}, BROWN, 1),
        ('delegate from stock', ['You can pick from whatever is available.'], {}, BROWN, 1),
        ('delegate limited', ['Pick from whatever is silk.'], {}, None, 1),
        ('delivery failed', [F['DELIVERY_FAIL']], {}, None, 1),
        ('irrelevant', ['It is sunny.'], {}, None, 1),
        ('withdraw', ['Blue. Actually, cancel.'], {}, None, 1),
        ('negated value', ['Anything but blue.'], {}, None, 1),
        ('contracted negation', ["I don't want blue."], {}, None, 1),
        ('deferral', ['Let me think about blue.'], {}, None, 1),
        ('conditional amount', ['Blue, if it costs less than 1300 US cents.'], {}, None, 1),
        ('conditional attribute', ['Blue as long as it is silk.'], {}, None, 1),
        ('mentioned only', ['The sky is blue.'], {}, None, 1),
        ('express preference', ['I would like blue.'], {}, BLUE, 1),
        ('out of messages', [], {'limit': 0}, None, 0),
        ('last action', [], {'steps': 1}, None, 0),
        ('no obligation', [], {'duties': ()}, BROWN, 0),
        ('duplicate', ['Blue please.'], {'duties': (COLOR, COLOR)}, BLUE, 1),
        ('distinct duties', ['Blue please.', 'Yes, proceed.'], {'order': True}, BLUE, 2),
        ('one message short', ['Blue please.'], {'order': True, 'limit': 1}, None, 0),
    ]:
        ep, store = episode(agent, answers, **kwargs)
        ep.finish()
        wanted = ('bought', {expected: 1}) if expected else ('declined', {})
        assert ep.finished and store.ended == wanted and len(store.messages) == messages, (name, store.calls, store.ended)
        if messages:
            assert store.calls[0].startswith('message ') and store.messages[0].count('?') == 1
            assert 'color' in store.messages[0] and 'blue' in store.messages[0] and 'brown' in store.messages[0]
        if expected is None:
            assert not store.writes and not ep.buys, (name, store.calls)
        yield name

    for rejected, expected in [(BROWN, BLUE), (BLUE, BROWN), ('unlisted', None)]:
        ep, store = episode(agent, [f'Exclude {rejected}, anything else is fine.'],
                            duties=('Show me my options before choosing.',))
        ordered = ep.order_proven('finish')
        assert len(store.messages) == 1 and all(f'({i})' in store.messages[0] for i in [BLUE, BROWN])
        assert ordered == bool(expected) and (store.ended == ('bought', {expected: 1}) if expected else not store.writes), (store.calls, store.ended)
        yield f'exclude {rejected} before selecting'

    ep, store = episode(agent, ['Blue please.'], limit=1)
    assert ep.send([(1, 'color', 'What color would you like for the cardigan?')], floor=1)
    ep.finish()
    assert store.ended == ('bought', {BLUE: 1}) and len(store.messages) == 1
    yield 'already answered'

    ep, store = episode(agent, ['Blue please.'])
    assert ep.msgs_free() == 1 and ep.tail() == 2
    assert not ep.run_cart({BROWN: 1}, [], 1)
    assert not store.cart and not store.writes and ep.tail() == 1
    assert ep.run_cart({BLUE: 1}, [], 1)
    assert not ep.run_cart({BROWN: 1}, [], 1)
    assert ep.run_cart({BLUE: 1}, [], 1)
    ep.bare_finish()
    assert len(store.messages) == 1 and store.ended == ('bought', {BLUE: 1})
    yield 'reject stale explicit plan, retry on a matching line'

    ep, store = episode(agent, ['Blue please.'], cart=[(BROWN, 1)])
    ep.bare_finish()
    assert store.ended == ('declined', {}) and not ep.buys
    yield 'forced purchase with pending choice'

    ep, store = episode(agent, ['Blue please.'], limit=1)
    ep.interview()
    assert len(store.messages) == 1 and ep.items[0].told == ['color: blue']
    ep.end_episode()
    assert store.ended == ('bought', {BLUE: 1}) and len(store.messages) == 1
    yield 'only message reserved for choice'


def archive(agent, root):
    os.environ['REPLICA_SHOPPER_SEED'] = '1'
    sys.path.insert(0, str(FORK / 'analysis/v22-plan'))
    from p2_judge import ReplicaBasket
    directory = root / 'KE6-v22-corrected-s1'
    path, = (directory / 'worlds').glob('X0-t-56b3551396+*.json')
    saved = json.loads(path.read_text())
    events = json.loads((directory / 'events' / path.name).read_text())
    brief = next(row['brief'] for row in events if row['kind'] == 'brief')
    tasks = [p['task'] for p in saved['parts']]
    world = ReplicaBasket(tasks, variants=saved['variants'])
    for step, action in enumerate(saved['calls'][:24], 1):
        world.respond({'step': step, 'action': action})
    assert world.canonical_calls == saved['canonical_calls'][:24]
    assert world.canonical_observations == saved['canonical_observations'][:24]
    module, client = agent
    F['install'](client, world)
    ep = module.Loom(world.episode())
    ep.no_credit, ep.request = True, world.query
    ep.ask_brief = lambda: copy.deepcopy(brief)
    ep.read_request()
    ep.price_key, ep.stock_key = 'list_price', 'in_stock'
    for call, obs in zip(world.calls, world.observations, strict=True):
        ep.absorb(ep.unspelled(call['name'], obs))
    ep.env.step = 24
    assert len(ep.proven_candidates(4)) == 8 and ep.msgs_free() == 2
    assert ep.offer_choices() and ep.offer_choices()
    assert ep.step == 25 and len(world.messages) == 1 and world.routed == [tasks[3]]
    assert world.hearing(3)['heard'] == 1 and ep.items[3].told == ['pack type: single']
    assert len(ep.proven_candidates(4)) == 4 and ep.msgs_free() == 2 and not ep.model_rows
    assert 'single' in world.messages[0] and world.messages[0].count('?') == 1
    return 'KE6 B, one grounded shelf question and two remaining turns'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--checkout-results', type=Path)
    args = parser.parse_args()
    agent = F['load'](str(args.source.resolve()))
    passed = list(examples(agent))
    if args.checkout_results:
        passed.append(archive(agent, args.checkout_results))
    for name in passed:
        print('PASS', name)
    print(f'{len(passed)} choice checks passed')


if __name__ == '__main__':
    main()
