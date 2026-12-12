# Offline toy: v12's reorder_lane after misses (no model call). The source's lines (control/agent_v8.py:7494-7506)
# are re-implemented below from their text for comparison; the source itself is not executed.
import sys, types, importlib.util
REPO = '/work/_tensor/oro/private/oro/forks/fork_2'
stub = types.ModuleType('src.agent.proxy_client')
class ProxyClient:
    def __init__(self, **kw): pass
    def post_verbose(self, route, body): raise RuntimeError('offline')
stub.ProxyClient = ProxyClient
for name in ('src', 'src.agent'):
    sys.modules.setdefault(name, types.ModuleType(name))
sys.modules['src.agent.proxy_client'] = stub
spec = importlib.util.spec_from_file_location('v12', REPO + '/agent_v12.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
def v12_run(lane, questions):
    ep = m.Loom({'environment': {'policy_view': {'query': 'x', 'tools': [], 'max_steps': 38}, 'binding': {}}})
    ep.set_lanes({1: list(lane)})
    used = set()
    out = []
    for width in questions:
        left = [l for l in ep.lanes[1] if m._words(l) not in used]
        asked = left[:width]
        ep.reorder_lane([], asked, 1, used)
        out.append(asked)
    return out
def src_run(lane, questions):
    lanes, used, misses = list(lane), set(), 0
    out = []
    for width in questions:
        left = [l for l in lanes if l.lower() not in used]
        labels = left[:width]
        hit = -1
        ahead = labels[hit + 1:] if hit >= 0 else labels[:0:-1]
        used.update(l.lower() for l in labels[:max(hit, 0) + 1])
        rest = [l for l in lanes if l not in labels]
        misses = 0 if hit >= 0 else misses + 1
        if misses and misses % 2 == 0:
            ahead = [l for _, _, l in sorted(((abs(i - (len(ahead) - 1) / 2), i, l) for i, l in enumerate(ahead)))]
            lanes = rest + ahead
        else:
            lanes = ahead + rest
        out.append(labels)
    return out
lane = ['a', 'b', 'c', 'd', 'e', 'f', 'g']
for qs in ([2, 2, 3], [3, 3], [2, 3], [2, 2]):
    print('widths', qs, '| v12 asks', v12_run(lane, qs), '| source asks', src_run(lane, qs))
