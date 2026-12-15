"""Independent A' checkout probes. Run in private/oro with python3 -I -B.

Both frozen agents use the local v21 fixture and its real turns / end_episode
path. The store owns the actual basket. The two-slot variant is synthetic.
"""
from hashlib import sha256
import json
from pathlib import Path
import runpy

fork = Path('forks/fork_2')
fs = runpy.run_path(str(fork / 'analysis/v21-instruments/fixture_store.py'))
base = fs['LIB']
BLUE, CHEAP, HOOD = fs['BLUE'], fs['CHEAP'], fs['HOOD']
rows = base['CARDS'] + [
    base['listing'](CHEAP, 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'}),
    base['listing'](HOOD, 'Hoodies', 900, {'color': 'black', 'material': 'cotton'}),
]


class Store(fs['Store']):
    slots = None
    response = 'error'

    def refused_write(self, item, qty):
        if self.armed and self.slots and qty > 0 and not self.cart.get(item, 0):
            return sum(q > 0 for q in self.cart.values()) >= self.slots
        return super().refused_write(item, qty)

    def respond(self, body):
        result = super().respond(body)
        if body['action']['name'] == 'cart_set' and self.calls[-1].endswith('refused'):
            # Only change the observation of a no-op. Use the actual post-call cart.
            result['observation'] = {
                'error': result['observation'],
                'lines': self.cart_state(),
                'error + lines': {**self.cart_state(), 'error': 'quantity unavailable'},
                'issue': {'issue_text': 'E77'},
                'empty': {},
                'refusal': {'refusal': ['Quantity unavailable.']},
            }[self.response]
        return result


def probe(m, client, mode, response='error', enforce=False, left=3, cap=None, direct=False):
    cap = cap or (3500 if mode == 'count' else 2000)
    blocked = {'add': [(CHEAP, 'add')], 'drop': [(BLUE, 'any')], 'count': [(BLUE, 'add')]}
    store = Store(rows, ceiling=cap if enforce else None, refuse_writes=blocked.get(mode, []))
    store.response = response
    store.slots = 2 if mode == 'slots' else None
    items, cart = base['TWO'], [(BLUE, 1), (HOOD, 1)]
    request = 'Buy one blue cardigan and one black hoodie for at most 2000 in total.'
    if mode == 'count':
        items, cart = [('cardigan', 'Cardigans', 2, ['color: blue'])], [(BLUE, 1)]
        request = 'Buy two blue cardigans for at most 3500 in total.'
    if mode == 'pair':
        items = [(name, shelf, 2, needs) for name, shelf, _, needs in base['TWO']]
        request = f'Buy two blue cardigans and two black hoodies for at most {cap} in total.'
    ep = fs['episode'](m, client, store, items, budget=cap, cart=cart, steps=len(cart) + left)
    assert ep.cart_lines == store.cart == dict(cart)
    if direct:
        # Same spend stop as force_end, then the candidate's proven order first.
        ep.request = request
        ep.no_credit = False
        ep.in_rate[m.LIGHT] = 1e-3
        ep.cost = ep.limits.spend_hard - 0.006
        ep.chat = [{'role': 'system', 'content': 'guide'}, {'role': 'user', 'content': request}]
        ep.turns(ep.limits.loop_calls, ep.limits.spend_hard)
        assert ep.starved
        ep.order_proven('finish')
    else:
        fs['force_end'](ep, m, request)
    result = fs['outcome'](ep, store)
    result.pop('events')
    result['local'] = ep.cart_lines
    result['trace'] = [e['kind'] for e in ep.trace if e['kind'] in (
        'end_counts_fixed', 'end_count_skipped', 'count_fix_refused', 'cart_refused', 'proven_order_refused',
        'end_cart_changed', 'forced_buy', 'forced_refuse')]
    return result


cases = [
    ('successful swap', ('swap',)),
    ('A3 as registered', ('add', 'error', True)),
    ('A3 permissive', ('add',)),
    ('add / unchanged lines', ('add', 'lines', True)),
    ('add / error plus lines', ('add', 'error + lines', True)),
    ('add / issue code', ('add', 'issue', True)),
    ('add / empty', ('add', 'empty', True)),
    ('drop / error', ('drop',)),
    ('drop / unchanged lines', ('drop', 'lines')),
    ('drop / error plus lines', ('drop', 'error + lines')),
    ('A7 as registered', ('count', 'error', False, 35)),
    ('A7 / unchanged lines', ('count', 'lines', False, 35)),
    ('A7 / refusal list', ('count', 'refusal', False, 35)),
    ('two slots / permissive', ('slots', 'error', False, 5)),
    ('two slots / enforcing', ('slots', 'error', True, 5)),
    ('two counts / 4 actions / 4000', ('pair', 'error', False, 4, 4000)),
    ('two counts / 4 actions / 4000 / direct proven control', ('pair', 'error', False, 4, 4000, True)),
    ('two counts / 5 actions / 4000', ('pair', 'error', False, 5, 4000)),
    ('two counts / 4 actions / 3500', ('pair', 'error', False, 4, 3500)),
]
for version in (20, 21):
    path = fork / f'agent_v{version}.py'
    digest = sha256(path.read_bytes()).hexdigest()
    assert digest == json.loads(path.with_suffix('.json').read_text())['artifact']['sha256']
    m, client = fs['load'](path)
    print(path, digest)
    for label, args in cases:
        got = probe(m, client, *args)
        if label == 'successful swap':
            assert got['bought'] == {CHEAP: 1, HOOD: 1}
        if label in ('A3 as registered', 'A7 as registered'):
            original = fs['codex_case'](m, client, **fs['CODEX_CASES'][2 if label.startswith('A3') else 6][1])
            assert all(original[k] == got[k] for k in ('outcome', 'calls', 'bought', 'messages'))
        print(label, json.dumps(got, sort_keys=True))
