"""Load agent modules offline (no model, no network): stubbed proxy client, bytecode writing off."""
import sys; sys.dont_write_bytecode = True
import importlib.util, types
S = '/work/_tensor/oro/private/oro/winners/research/consistency-2026-12-09/sources/06b18422-cab0-7988-8000-c61201e76116/agent.py'
F = '/work/_tensor/oro/private/oro/forks/fork_2/agent_v%s.py'
PATHS = {'sasu': S, 'v0': F % 0, 'v8': F % 8, 'v11': F % 11}
_cache = {}
class Reply:
    def __init__(self, data=None, error=None):
        self.data, self.error = data, error
def load(name):
    if name in _cache:
        return _cache[name]
    stub = types.ModuleType('src.agent.proxy_client')
    class ProxyClient:
        handler = None
        def __init__(self, **kwargs): pass
        def post_verbose(self, route, body):
            if route == '/environment/call' and ProxyClient.handler:
                return Reply(ProxyClient.handler(body))
            return Reply(None, {'status': 503, 'body': 'no model offline'})
    stub.ProxyClient = ProxyClient
    for n in ('src', 'src.agent'):
        sys.modules.setdefault(n, types.ModuleType(n))
    sys.modules['src.agent.proxy_client'] = stub
    spec = importlib.util.spec_from_file_location(f'offline_{name}', PATHS[name])
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    m.time.sleep = lambda s: None
    _cache[name] = m
    return m
def episode(m, items, budget=None, query='offline case', tools=None, steps=40):
    ep = m.Loom({'environment': {'policy_view': {'query': query, 'tools': tools or [], 'max_steps': steps}, 'binding': {}}})
    ep.no_credit = True
    ep.items = [m.Item(name, shelf, qty, list(musts)) for name, shelf, qty, musts in items]
    ep.budget = budget
    return ep

def normalize(m, obs):
    """What Loom.act() does to a store observation before absorbing it (v11:2375 unspelled -> _restore/_fold_twins);
    page=False for result lists (the search role), True otherwise. gather_extras (views only) is skipped."""
    many = isinstance(obs, dict) and any(isinstance(v, list) and len(v) >= 2 for v in obs.values())
    try:
        return m._fold_twins(m._restore(obs, page=not many))
    except Exception:
        return obs
