"""Offline harness for reviewing X1 (miners/03_mixed_adaptive/agent_v1.py). No network, no inference."""
import copy, importlib.util, json, sys, types
from pathlib import Path
from types import SimpleNamespace

AGENT = Path('/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent_v1.py')
PUBLIC_EP = Path('/work/_tensor/oro/public/oro/trajectory-viewer/tests/fixtures/oro-episodes')

# stub the proxy client module so the agent imports without `requests`
for name in ('src', 'src.agent'):
    sys.modules.setdefault(name, types.ModuleType(name))
pc = types.ModuleType('src.agent.proxy_client')
class _Dummy:
    def __init__(self, **kw): raise RuntimeError('real proxy must not be used')
pc.ProxyClient = _Dummy
sys.modules['src.agent.proxy_client'] = pc

_n = [0]
def load():
    _n[0] += 1
    spec = importlib.util.spec_from_file_location('x1_review_%d' % _n[0], str(AGENT))
    m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m; spec.loader.exec_module(m)
    captured = []
    orig = m.TransactionWorkflow.__init__
    def init(self, policy):
        orig(self, policy); captured.append(self)
    m.TransactionWorkflow.__init__ = init
    m._captured = captured
    return m

def tf_policy(name):
    return json.loads((PUBLIC_EP / name).read_text())['episode']['bootstrap']['policy_view']

class Proxy:
    """Routes /environment/call to world.respond and inference to model.propose(snapshot)."""
    def __init__(self, world, model):
        self.world, self.model, self.timeout, self.max_retries = world, model, 40, 1
        self.inference_requests = []
    def post_verbose(self, path, json_data=None):
        if path == '/environment/call':
            return SimpleNamespace(data=self.world.respond(json_data), error=None)
        self.inference_requests.append(copy.deepcopy(json_data))
        snapshot = json.loads(json_data['messages'][-1]['content'])
        out = self.model.propose(snapshot, json_data)
        if isinstance(out, SimpleNamespace):
            return out
        body = {'choices': [{'message': {'content': out if isinstance(out, str) else json.dumps(out)}, 'finish_reason': 'stop'}],
                'model': json_data['model'], 'usage': {'cost': 0.0001}}
        return SimpleNamespace(data=body, error=None)

def run(module, world, model):
    proxy = Proxy(world, model)
    module.ProxyClient = lambda **kw: proxy
    events = []
    history = module.run_episode(world.episode(), telemetry=events)
    return history, events, proxy
