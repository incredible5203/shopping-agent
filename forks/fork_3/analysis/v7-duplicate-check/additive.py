"""Reproduce v7 B repeated additions and checkout retries in the local scripted store.

From private/oro, run python3 -I -B PATH/additive.py. Only the frozen agent and
the v4 fixture are loaded. The fixture replaces the environment and model with
a scripted proxy. Each case records store quantities independently of the agent.
Exit 0 means these observations reproduced, including a known overpurchase.
"""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile


FORK = Path('forks/fork_3')
ARTIFACT = FORK / 'agent_v7.py'
SHA = '82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a'


def load_fixture():
    assert sha256(ARTIFACT.read_bytes()).hexdigest() == SHA
    fixture = FORK / 'analysis/v4-build/guard_fixtures_v4.py'
    sys.argv = [str(fixture), str(ARTIFACT)]
    return runpy.run_path(str(fixture), run_name='cart_fixture')


def additive(f, mode, expected_edits, expected_bought):
    s = f['basket']()
    if mode == 'requested_two':
        s.items[1].qty = 2
        s.request = 'Buy one red bowl and two blue cups. If unavailable, end without buying.'
    if mode == 'no_categories':
        for row in s.rows.values():
            row.pop('category')
        assert s.category_key() is None
    s.roles['cart'] = 'edit'
    s.tools[0] = f['tool']('edit', sku={'type': 'string'}, qty={'type': 'integer', 'minimum': 1},
                          action={'type': 'string', 'enum': ['add', 'remove']})
    s.schemas['edit'] = s.tools[0]['function']['parameters']
    assert not s.cart_sets('edit')

    actual = {'B100': 1}
    orders, edits = [], []

    def edit(args):
        item, n = args['sku'], args['qty']
        assert item == 'C200'
        delta = n if args['action'] == 'add' else -n
        edits.append(delta)
        if delta < 0 and mode == 'refused_repair':
            return {'error': 'refused'}, False
        actual[item] = actual.get(item, 0) + delta
        assert actual[item] >= 0
        if mode == 'unknown_first' or (mode == 'unknown_second' and len(edits) == 2):
            return {}, False
        return {'lines': [{'sku': k, 'qty': q} for k, q in actual.items()]}, False

    def buy(args):
        orders.append({k: q for k, q in actual.items() if q})
        return {'accepted': True}, True

    router = f['Router'](store={'edit': edit, 'order': buy, 'decline': ({}, True)})
    f['proxy'].ProxyClient.post_verbose = router
    # Send the same proposed +1 twice through the normal model-tool path.
    args = json.dumps({'sku': 'C200', 'qty': 1, 'action': 'add'})
    for num in (1, 2):
        second = s.run_calls([{'id': str(num), 'function': {'name': 'edit', 'arguments': args}}])
    before = {'held': dict(actual), 'record': dict(s.cart_lines),
              'pending': dict(getattr(s, 'cart_pending', {})), 'second_response': second[0][1]}
    assert actual['C200'] == (1 if mode == 'unknown_first' else 2)
    assert bool(before['pending']) == mode.startswith('unknown_')

    s.finish(again=True)
    s.finish()
    expected = [{'B100': 1, 'C200': expected_bought}] if expected_bought else []
    assert edits == expected_edits, (mode, edits)
    assert orders == expected and s.finished, (mode, orders, router.actions)
    assert router.actions.count('order') == len(orders)
    assert router.actions.count('decline') == int(not orders)
    excess = sum(row['C200'] for row in orders) > s.items[1].qty
    assert excess == (mode == 'no_categories')
    print(json.dumps({'case': mode, 'cups_requested': s.items[1].qty, 'before_finish': before,
                      'cup_edits_attempted': edits, 'actions': router.actions,
                      'purchases': orders, 'overpurchase': excess}, sort_keys=True))


def retry(f, refuse_first):
    s = f['basket']()
    actual = {'B100': 1, 'C200': 1}
    s.cart_lines = actual.copy()
    attempts, orders = [], []

    def buy(args):
        if refuse_first and not attempts:
            attempts.append('refused')
            return {'refusal': ['Try again later.']}, False
        attempts.append('accepted')
        orders.append(actual.copy())
        return {'accepted': True}, True

    router = f['Router'](store={'order': buy, 'decline': ({}, True)})
    f['proxy'].ProxyClient.post_verbose = router
    s.finish(again=True)
    assert s.finished == (not refuse_first)
    s.finish()
    assert s.finished
    s.finish()  # A further ending after the accepted response must do nothing.
    assert attempts == (['refused', 'accepted'] if refuse_first else ['accepted'])
    assert router.actions == ['order'] * len(attempts) and orders == [actual]
    print(json.dumps({'case': 'refused_then_accepted' if refuse_first else 'accepted_first',
                      'checkout_attempts': attempts, 'purchases': orders}, sort_keys=True))


def lost_reply(f):
    """Count outgoing attempts. The outcome of the first call is deliberately unknown."""
    s = f['basket']()
    s.cart_lines = {'B100': 1, 'C200': 1}
    calls = []

    def store(client, path, body):
        assert path.startswith('/environment') and body['action']['name'] == 'order'
        calls.append(json.dumps(body, sort_keys=True))
        if len(calls) == 1:
            return f['proxy'].Result(None, {'kind': 'network', 'status': None, 'body': 'timeout'})
        return f['proxy'].Result({'step': body['step'], 'observation': {'accepted': True}, 'finished': True})

    f['proxy'].ProxyClient.post_verbose = store
    s.finish(again=True)
    s.finish()
    assert s.finished and len(calls) == 2 and calls[0] == calls[1]
    print(json.dumps({'case': 'lost_reply', 'attempts': len(calls),
                      'identical_payload': True, 'first_outcome': 'unknown',
                      'steps': [json.loads(c)['step'] for c in calls]}, sort_keys=True))


def main():
    f = load_fixture()
    print('Frozen v7 B', SHA)
    additive(f, 'unknown_first', [1], 0)
    additive(f, 'unknown_second', [1, 1], 0)
    additive(f, 'confirmed', [1, 1, -2, 1], 1)
    additive(f, 'refused_repair', [1, 1, -2], 0)
    additive(f, 'requested_two', [1, 1], 2)
    additive(f, 'no_categories', [1, 1], 2)
    retry(f, False)
    retry(f, True)
    lost_reply(f)
    print('Nine observations reproduced. Known failure in no_categories. A timeout does not reveal the first outcome.')


if __name__ == '__main__':
    if sys.flags.optimize:
        raise SystemExit('Run with assertions enabled.')
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        main()
