"""Audit the emergency checkout omitted from the v22 I18 plan.

Run under private/oro with python3 -I -B. The local v21 fixture owns the basket.
Inject exceptions to reach recovery. Leave agent_main, bare_finish, purchase
actions and the store untouched. No inference and no history-dependent input.
"""
import ast
from hashlib import sha256
from pathlib import Path
import runpy
from unittest.mock import patch

fork = Path('forks/fork_2')
agent = fork / 'agent_v21.py'
assert sha256(agent.read_bytes()).hexdigest() == '68b816451ce4161d27cac5efa0591e669c15eb4d371e5bea4b997fc4ad45dd08'
fs = runpy.run_path(str(fork / 'analysis/v21-instruments/fixture_store.py'))
blue = fs['BLUE']
items = [('cardigan', 'Cardigans', 1, ['color: blue'])]
tree = ast.parse(agent.read_bytes())
for n in sorted((n for n in ast.walk(tree) if isinstance(n, ast.Call)), key=lambda n: n.lineno):
    if isinstance(n.func, ast.Attribute) and (n.func.attr == 'bare_finish' or ast.unparse(n.func) == 'self.env.call'):
        print('call site', n.lineno, ast.unparse(n))


def fault():
    raise RuntimeError('injected for emergency checkout test')


def case(limit, stage, empty=False):
    m, client = fs['load'](agent)
    store = fs['Store'](fs['LIB']['CARDS'], events=[('budget', limit)] if not empty else [],
                        refusal_shape='race', budget_holds=False)
    ep = fs['episode'](m, client, store, items, budget=2000, cart=[] if empty else [(blue, 1)])
    ep.request = 'Buy one blue cardigan for at most 2000 in total.'
    if not empty:
        refusal = ep.act('checkout', {})
        assert not refusal['finished']
        ep.observe('checkout', refusal.get('observation'))
        ep.checkout_refused(refusal)
        if limit < 1500:
            assert ep.stated_limit == limit
    if stage == 'normal':
        ep.finish()
    elif stage == 'direct':
        ep.bare_finish()
    else:
        # Exercise the actual exception handlers in agent_main on this prepared episode.
        with patch.object(m, 'Loom', return_value=ep), patch.object(ep, 'run', side_effect=fault):
            if stage == 'double':
                with patch.object(ep, 'finish', side_effect=fault):
                    m.agent_main({})
            else:
                m.agent_main({})
    kinds = [t['kind'] for t in ep.trace if t['kind'] in (
        'crash', 'stated_limit_holds', 'forced_buy', 'bare_buy', 'bare_refuse')]
    print(stage, 'held' if not empty else 'empty', 'store limit', limit, 'read', getattr(ep, 'stated_limit', None),
          'trace', kinds, 'store', store.calls, 'outcome', store.ended)
    return store.ended[0], kinds


for stage, limit, ending in [
    ('normal', 1200, 'declined'), ('single', 1200, 'declined'), ('direct', 1200, 'bought'),
    ('double', 1200, 'bought'), ('double', 1600, 'bought'), ('double', None, 'declined'),
]:
    result, trace = case(limit, stage, empty=limit is None)
    assert result == ending
    if stage == 'double' and limit == 1200:
        assert trace == ['crash', 'crash', 'bare_buy']

# Seed the final cart and call the two checkout methods directly. These probes
# isolate handling of a refusal, without exercising prior selection or editing.
for route in ['carry_plan', 'swap_checkout']:
    m, client = fs['load'](agent)
    store = fs['Store'](fs['LIB']['CARDS'], events=[('budget', 1200)], refusal_shape='race', budget_holds=False)
    ep = fs['episode'](m, client, store, items, budget=2000, cart=[(blue, 1)])
    ep.request = 'Buy one blue cardigan for at most 2000 in total.'
    if route == 'carry_plan':
        ep.carry_plan({blue: 1}, [], 'cart_set', 'checkout', [])
    else:
        ep.swap_checkout('checkout', fs['CHEAP'], blue, [], [])
    print(route, 'after method', list(store.calls), 'read', getattr(ep, 'stated_limit', None))
    if not store.ended:
        ep.finish()
    print(route, 'terminal', store.calls, 'outcome', store.ended)
    assert store.ended == ('bought', {blue: 1}) and getattr(ep, 'stated_limit', None) is None
