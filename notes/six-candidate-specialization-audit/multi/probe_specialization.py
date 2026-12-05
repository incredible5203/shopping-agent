"""Offline current-artifact controls; scripted inference, ordinary store schemas."""
import copy
import hashlib
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tests'))
import test_independent_family_contracts as f
from test_multi_v2_remediation import execute


def load(slot):
    path = ROOT / 'miners/02_multi_optimizer' / slot
    spec = importlib.util.spec_from_file_location('specialization_' + slot.replace('.', '_'), path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module, path


def scenario(name):
    mutate = None
    if name in ('feasible_with_distinctions', 'lexicographic_with_dominated_distinctions'):
        world = f.World(products=[f.product('a', price=30, attributes={'color': 'red', 'capacity': 12, 'finish': 'matte'}),
                                  f.product('b', price=20, attributes={'color': 'red', 'capacity': 12, 'finish': 'glossy'})],
                        optimize=name.startswith('lexicographic'))
        world.shopper = lambda question: 'No preference.'
    elif name == 'coupled_seller_total':
        world = f.World(products=[f.product('wx', price=10, seller='X'), f.product('wy', price=30, seller='Y'),
                                  f.product('g', kind='gadget', price=40, seller='Y')])
        world.query = 'Buy one red widget and one red gadget from one seller within 100 credits. Choose the cheapest final total. Use at most four questions.'
        world.catalog_by_query = {'widget': ['wx', 'wy'], 'gadget': ['g']}
        mutate = lambda compiled: f.two_item_contract(compiled, 'multi_optimizer', same_seller=True)
    elif name == 'incomplete_inventory_optimum':
        world = f.World(products=[f.product('a', price=30), f.product('b', price=20)], complete=False, optimize=True)
    else:
        raise ValueError(name)
    return world, mutate


rows = []
for slot in ('agent.py', 'agent_v1.py'):
    module, path = load(slot)
    for name in ('feasible_with_distinctions', 'lexicographic_with_dominated_distinctions', 'coupled_seller_total', 'incomplete_inventory_optimum'):
        world, mutate = scenario(name)
        with pytest.MonkeyPatch.context() as monkeypatch:
            proxy, events = execute(monkeypatch, world, mutate, module=module)
        expected = name != 'incomplete_inventory_optimum'
        assert bool(world.purchases) is expected
        if name == 'lexicographic_with_dominated_distinctions':
            assert world.purchases[0]['lines'][0]['id'] == 'b'
        if name == 'coupled_seller_total':
            assert {line['id'] for line in world.purchases[0]['lines']} == {'wy', 'g'}
        rows.append({'slot': slot, 'implementation': module.IMPLEMENTATION_ID, 'artifact_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                     'case': name, 'request': world.query, 'purchased': copy.deepcopy(world.purchases),
                     'action_counts': dict(Counter(action['name'] for action in world.calls)), 'inference_calls': len(proxy.requests),
                     'actions': world.calls, 'events': events})
print(json.dumps({'scope': 'Eight scripted development controls, not race or natural-language extraction measurement', 'rows': rows}, indent=2, default=str))
