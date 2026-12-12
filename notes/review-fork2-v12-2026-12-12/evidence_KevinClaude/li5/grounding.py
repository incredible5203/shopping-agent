# LI-5 verification: how often would v12's grounded_needs (agent_v12.py:8307-8321) drop a need that a real model reading
# of a real race reply produced? Inputs: the 78 real readings in forks/fork_2/analysis/race_hear_probe.out (answer +
# needs from the agent's own hear call). Offline; v12 loaded with a stubbed proxy client; the question text is not in
# that file, so it is left empty (grounding may then only use the answer: a conservative test).
import sys, json, types, importlib.util
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/li5')


class Reply:
    def __init__(self, data=None, error=None):
        self.data, self.error = data, error


def load(path):
    stub = types.ModuleType('src.agent.proxy_client')

    class ProxyClient:
        def __init__(self, **kwargs):
            pass

        def post_verbose(self, route, body):
            return Reply(None, {'status': 503, 'body': 'offline'})
    stub.ProxyClient = ProxyClient
    for name in ('src', 'src.agent'):
        sys.modules.setdefault(name, types.ModuleType(name))
    sys.modules['src.agent.proxy_client'] = stub
    spec = importlib.util.spec_from_file_location('li5_v12g', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


m = load('/work/_tensor/oro/private/oro/forks/fork_2/agent_v12.py')
ep = m.Loom({'environment': {'policy_view': {'query': 'offline', 'tools': [], 'max_steps': 60}, 'binding': {}}})
rows = [json.loads(l) for l in open('/work/_tensor/oro/private/oro/forks/fork_2/analysis/race_hear_probe.out') if l.startswith('{')]
kept = dropped = 0
for r in rows:
    needs = [{'item': 1, 'need': n} for n in r['needs']]
    if not needs:
        continue
    out = ep.grounded_needs([(1, '', r['answer'])], {'needs': needs})
    k = len(out.get('needs') or [])
    kept += k
    dropped += len(needs) - k
    if len(needs) - k:
        print('DROPPED', r['race'], r['frame'], '|', r['answer'][:160], '|', r['needs'])
print('readings', len(rows), 'needs kept', kept, 'dropped', dropped)
