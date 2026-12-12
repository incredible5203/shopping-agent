# Offline, no model: run v12's own Interview.reorder_lane on stub state and compare the next asked labels with the
# source's reorder_lane logic re-typed from control/agent_v8.py:7494-7507 (read as text; the control is not executed).
import sys, types, importlib.util, random
sys.dont_write_bytecode = True
stub = types.ModuleType('src.agent.proxy_client')
class Reply:
    def __init__(self, data=None, error=None): self.data, self.error = data, error
class ProxyClient:
    def __init__(self, **k): pass
    def post_verbose(self, route, body): return Reply(None, {'status': 503, 'body': 'offline'})
stub.ProxyClient = ProxyClient
for n in ('src', 'src.agent'):
    sys.modules.setdefault(n, types.ModuleType(n))
sys.modules['src.agent.proxy_client'] = stub
spec = importlib.util.spec_from_file_location('v12', '/work/_tensor/oro/private/oro/forks/fork_2/agent_v12.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
_words = m._words

class S:  # minimal state the method touches
    pass

def v12_reorder(lanes, rank, misses, labels, hit, used):
    s = S(); s.lanes = {1: list(lanes)}; s.lane_rank = {1: rank}; s.lane_misses = {1: misses}
    s.listing = True; s.quiet_lists = []; s.trace = []
    s.answered_label = lambda labels_, new_: hit
    m.Interview.reorder_lane(s, ['x'] if hit >= 0 else [], labels, 1, used)
    return s.lanes[1], s.lane_misses[1]

def src_reorder(lanes, misses, labels, hit, used):
    ahead = labels[hit + 1:] if hit >= 0 else labels[:0:-1]
    used.update(_words(l) for l in labels[:max(hit, 0) + 1])
    rest = [l for l in lanes if l not in labels]
    misses = 0 if hit >= 0 else misses + 1
    if misses and misses % 2 == 0:
        ahead = [l for _, _, l in sorted(((abs(i - (len(ahead) - 1) / 2), i, l) for i, l in enumerate(ahead)))]
        return rest + ahead, misses
    return ahead + rest, misses

random.seed(7)
same = diff = 0
diff_by = {}
for trial in range(20000):
    n = random.randint(3, 10)
    plan = [f'prop{i}' for i in range(n)]
    rank = {l: i for i, l in enumerate(plan)}
    la = lb = list(plan); ua = set(); ub = set(); ma = mb = 0
    told = set(random.sample(plan, random.randint(0, 2)))
    for rnd in range(3):
        live_a = [l for l in la if _words(l) not in ua and l not in told]
        live_b = [l for l in lb if _words(l) not in ub and l not in told]
        if live_a != live_b:
            diff += 1
            key = 'after a miss' if any(h < 0 for h in hits) else 'after hits only'
            diff_by[key] = diff_by.get(key, 0) + 1
            break
        if not live_a:
            same += 1
            break
        width = random.choice([2, 3, 4])
        labels = live_a[:width]
        if rnd == 0:
            hits = []
        hit = random.choice([-1] + list(range(len(labels))))
        hits.append(hit)
        la, ma = v12_reorder(la, rank, ma, labels, hit, ua)
        lb, mb = src_reorder(lb, mb, labels, hit, ub)
    else:
        same += 1
print('trials', 20000, 'next-asked order same', same, 'differs', diff, diff_by)

# Hit-only sequences: is v12's re-sort ever different from the source's?
random.seed(11)
bad = 0
for trial in range(20000):
    n = random.randint(3, 10)
    plan = [f'prop{i}' for i in range(n)]
    rank = {l: i for i, l in enumerate(plan)}
    la = lb = list(plan); ua = set(); ub = set(); ma = mb = 0
    for rnd in range(4):
        live = [l for l in la if _words(l) not in ua]
        liveb = [l for l in lb if _words(l) not in ub]
        if live != liveb:
            bad += 1; break
        if not live:
            break
        labels = live[:random.choice([2, 3, 4])]
        hit = random.randrange(len(labels))
        la, ma = v12_reorder(la, rank, ma, labels, hit, ua)
        lb, mb = src_reorder(lb, mb, labels, hit, ub)
print('hit-only sequences where live order differs:', bad)
