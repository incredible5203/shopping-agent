"""F1's added test (agent.py:12946-12947) matches the need's value against every fact value, whatever the key.
Synthetic probes of the module-level predicate (no Loom): value, facts -> does F1 call the line 'not silent'?"""
import importlib.util, sys
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import basket_replay as br
br.stub_proxy_client()
spec = importlib.util.spec_from_file_location('v14probe', '/work/_tensor/oro/private/oro/forks/fork_2/agent.py')
m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m; spec.loader.exec_module(m)
cases = [
    ('waterproof: yes', {'bluetooth': 'yes', 'color': 'black'}),
    ('hood: no', {'pockets': 'no', 'fit': 'regular'}),
    ('lining material: polyester', {'material': 'cotton', 'pocket lining': 'polyester'}),
    ('heel height: low', {'shaft height': 'low', 'closure': 'zip'}),
    ('light effects: flashing', {'light_features': 'flashing', 'power': 'battery'}),
    ('sleeve length: not short', {'sleeve': 'short', 'fit': 'slim'}),
    ('fastening: slip-on', {'closure': 'slip-on', 'sole': 'non-slip'}),
]
for need, facts in cases:
    value = m._bare_value(need.partition(':')[2]).strip()
    hit = [(k, v) for k, v in facts.items() if m._near_holds(value, str(v))]
    print(f'{need!r:32} facts {facts} -> F1 not silent: {bool(hit)} via {hit}')
