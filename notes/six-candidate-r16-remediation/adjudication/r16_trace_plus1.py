"""Scratch: attribute the +1 inference call in test_primary_optional_cart_order_entrypoint_and_required_identity_negative[True]."""
import importlib.util, json, sys, os
sys.path.insert(0, os.path.join(os.getcwd(), 'tests'))
for k in ('INFERENCE_PROVIDER','ORO_MINER_MODEL_PIN','SANDBOX_MODEL'): os.environ.pop(k, None)
import test_mixed_six_remediation as T
from test_mixed_round4_remediation import ScriptedProxy
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
for label, path in (('control', sys.argv[1]), ('current', 'implementations/mixed_adaptive/agent.py')):
    m = load(path, 'x0_' + label)
    world = T.OptionalCartOrderWorld(True)
    m.ProxyClient = lambda **k: ScriptedProxy(world)
    m.agent_main(world.episode())
    print('==', label, 'requests', len(world.requests), 'bought', world.bought)
    for i, r in enumerate(world.requests):
        sysmsg = next((x['content'] for x in r['messages'] if x['role'] == 'system'), '')
        last = r['messages'][-1]['content']
        try: snap = json.loads(last); keys = sorted(snap)[:8]; task = snap.get('task') or snap.get('stage') or snap.get('kind')
        except Exception: keys, task = None, None
        print(i, r['model'][-12:], 'tools' if r.get('tools') else 'json', str(task)[:40], keys, len(last), sysmsg[:70].replace('\n', ' '))
