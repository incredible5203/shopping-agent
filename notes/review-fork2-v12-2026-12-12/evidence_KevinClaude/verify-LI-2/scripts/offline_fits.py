# Offline, no model, no network: load fork_2 agent_v12.py (and v8, v0 for comparison) with a stub ProxyClient that refuses
# every call, then exercise the agent's own heavy_plan_fits / ask_for_plan model choice at given max_steps, steps used,
# spend before the plan and plan prompt size. The plan call itself is intercepted (no model).
import importlib.util, sys, types

class Reply:
    def __init__(self, data=None, error=None):
        self.data, self.error = data, error

def load(path, name):
    stub = types.ModuleType('src.agent.proxy_client')
    class ProxyClient:
        def __init__(self, **kwargs):
            pass
        def post_verbose(self, route, body):
            return Reply(None, {'status': 503, 'body': 'offline'})
    stub.ProxyClient = ProxyClient
    for n in ('src', 'src.agent'):
        sys.modules.setdefault(n, types.ModuleType(n))
    sys.modules['src.agent.proxy_client'] = stub
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.time.sleep = lambda s: None
    return mod

F2 = '/work/_tensor/oro/private/oro/forks/fork_2/'
TOOLS = [{'type': 'function', 'function': {'name': 'message_customer', 'description': 'message customer',
          'parameters': {'type': 'object', 'properties': {'text': {'type': 'string'}}, 'required': ['text']}}}]

def choice(mod, max_steps, used, cost, chars):
    ep = mod.Loom({'environment': {'policy_view': {'query': 'offline case', 'tools': TOOLS, 'max_steps': max_steps}, 'binding': {}}})
    ep.no_credit = True
    ep.env.step = used if hasattr(ep.env, 'step') and not isinstance(type(ep.env).__dict__.get('step'), property) else None
    ep.cost = cost
    prompt = 'x' * chars
    got = ep.heavy_plan_fits(prompt) if hasattr(ep, 'heavy_plan_fits') else True
    tr = [t for t in ep.trace if isinstance(t, dict) and t.get('kind') == 'plan_light']
    return ('HEAVY' if got else 'LIGHT'), (tr[-1] if tr else None), ep.left()

if __name__ == '__main__':
    for tag in ('agent_v12.py', 'agent_v8.py', 'agent_v0.py'):
        mod = load(F2 + tag, tag[:-3])
        print('==', tag, 'SPEND_CEILING', round(mod.SPEND_CEILING, 5))
        for max_steps, used in ((38, 0), (38, 10), (128, 15), (128, 34), (100, 20), (80, 20), (60, 20)):
            row = []
            for chars in (5200, 7000, 9000, 10570, 11395, 12500):
                c, tr, left = choice(mod, max_steps, used, 0.0018, chars)
                row.append(f'{chars}:{c[0]}')
            print(f'   max_steps {max_steps:3d}, steps used {used:2d} (left {left:3d}), spend before 0.0018 ->', ' '.join(row))
