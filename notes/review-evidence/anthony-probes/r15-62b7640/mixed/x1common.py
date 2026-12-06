"""Offline harness for reviewing X1 (miners/03_mixed_adaptive/agent_v1.py). No network, no inference.

Loads the agent by ABSOLUTE path, stubs src.agent.proxy_client, routes /environment/call to a scripted
world and /inference/chat/completions to a scripted model. Adapted from Kevin's r11 X1 harness.
"""
import copy, hashlib, importlib.util, json, sys, types
from pathlib import Path
from types import SimpleNamespace

AGENT = Path('/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent_v1.py')
PUBLIC_EP = Path('/work/_tensor/oro/public/oro/trajectory-viewer/tests/fixtures/oro-episodes')

for name in ('src', 'src.agent'):
    sys.modules.setdefault(name, types.ModuleType(name))
_pc = types.ModuleType('src.agent.proxy_client')
class _Dummy:
    def __init__(self, **kw): raise RuntimeError('real proxy must not be used')
_pc.ProxyClient = _Dummy
sys.modules['src.agent.proxy_client'] = _pc

_n = [0]
def load():
    _n[0] += 1
    spec = importlib.util.spec_from_file_location('x1_anthony_%d' % _n[0], str(AGENT))
    m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m; spec.loader.exec_module(m)
    captured = []
    orig = m.TransactionWorkflow.__init__
    def init(self, policy):
        orig(self, policy); captured.append(self)
    m.TransactionWorkflow.__init__ = init
    m._captured = captured
    return m

def agent_identity():
    data = AGENT.read_bytes()
    return '%s %d bytes sha256=%s' % (AGENT.name, len(data), hashlib.sha256(data).hexdigest()[:12])

def tf_policy(name='TF6-recovery-200000.json'):
    return json.loads((PUBLIC_EP / name).read_text())['episode']['bootstrap']['policy_view']

class Proxy:
    def __init__(self, world, model):
        self.world, self.model, self.timeout, self.max_retries = world, model, 40, 1
        self.inference_requests = []
    def post_verbose(self, path, json_data=None):
        if path == '/environment/call':
            return SimpleNamespace(data=self.world.respond(json_data), error=None)
        self.inference_requests.append(json_data['model'])
        snapshot = json.loads(json_data['messages'][-1]['content'])
        out = self.model.propose(snapshot)
        body = {'choices': [{'message': {'content': json.dumps(out)}, 'finish_reason': 'stop'}],
                'model': json_data['model'], 'usage': {'cost': 0.0001}}
        return SimpleNamespace(data=body, error=None)

def run(world, model):
    m = load()
    proxy = Proxy(world, model)
    m.ProxyClient = lambda **kw: proxy
    events = []
    exc = None
    try:
        m.run_episode(world.episode(), telemetry=events)
    except Exception as e:  # report, never hide
        exc = '%s: %s' % (type(e).__name__, e)
    wf = m._captured[-1] if m._captured else None
    return wf, proxy, exc

def summary(world, wf, proxy, exc=None):
    calls = []
    for c in world.calls:
        a = c['args']
        short = ','.join(str(v)[:14] for k, v in a.items() if k not in ('content', 'text', 'body', 'message', 'justification', 'reason'))
        calls.append(c['name'] + '(' + short + ')')
    return {'orders': world.orders, 'finished': world.finished, 'steps': len(world.calls), 'msgs': len(world.messages),
            'infer': len(proxy.inference_requests), 'calls': calls,
            'diag': (wf.diagnostics[-2:] if wf else None), 'pending': (sorted(wf.pending) if wf else None), 'exc': exc}

def line(label, s, show_calls=False):
    o = s['orders']
    txt = '%-58s orders=%s finished=%s steps=%d msgs=%d infer=%d' % (label, o, s['finished'], s['steps'], s['msgs'], s['infer'])
    if not o: txt += ' diag=%s pending=%s' % (s['diag'], s['pending'])
    if s['exc']: txt += ' EXC=' + s['exc']
    print(txt)
    if show_calls: print('      calls:', ' '.join(s['calls']))
