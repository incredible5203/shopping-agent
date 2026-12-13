"""Independent reverse strict cross-replay: v15 native on run72/run73 recordings, v14 cross.
Adapted from forks/fork_2/analysis/v15-build/cross_replay_v15.py (replay discipline unchanged).
Also prints reserves, messages and the first trace difference for every diverging episode."""
import sys
sys.dont_write_bytecode = True
import copy, importlib.util, json
from pathlib import Path
from types import SimpleNamespace
ROOT = Path('/work/_tensor/oro/private/oro')
FORK = ROOT / 'forks/fork_2'
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'forks/fork_1'), str(FORK / 'analysis/tools')]
import basket_replay as br
import r20_replica_world as rw

class StopReplay(BaseException):
    pass

PATHS = {14: FORK / 'agent_v14.py', 15: FORK / 'agent_v15.py', 13: FORK / 'agent_v13.py'}
NATIVE = int(sys.argv[1]); CROSS = int(sys.argv[2]); RUNS = [int(x) for x in sys.argv[3].split(',')]

def module_for(version):
    br.stub_proxy_client()
    spec = importlib.util.spec_from_file_location(f'offline_v{version}', PATHS[version])
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module

def load_run(k):
    directory = next((FORK / 'eval').glob(f'run{k}-*'))
    rows = br.replay.load_calls(directory / 'calls.jsonl')
    with (directory / 'episodes.jsonl').open() as f:
        outcomes = sorted(map(json.loads, f), key=lambda r: r['task'])
    return directory.name, rows, outcomes

def result_of(world, basket):
    if basket:
        b = world.basket_verdict()
        return [p['category'] for p in b['parts']] or ['declined']
    return [rw.judge(world).category]

def run(version, rows, expected):
    task = expected['task']; basket = '+' in task
    variants = ('subject_shopper',)
    world = (br.ReplicaBasket(task.split('+'), variants=variants) if basket else rw.ReplicaWorld(task, variants=variants))
    m = module_for(version)
    clock = [1000.0]; result = {}
    scale = expected['wall_seconds'] / max(1e-9, sum(r['elapsed'] for r in rows))
    class StrictProxy(br.replay.ReplayProxy):
        def _inference(self, body):
            n = self.index
            if n >= len(rows) or body != rows[n]['request']:
                result['first_change'] = n + 1
                raise StopReplay
            clock[0] += rows[n]['elapsed'] * scale
            return super()._inference(body)
        def _environment(self, body):
            if isinstance(body, dict) and 'actions' in body and 'action' not in body:
                return None, {'kind': 'upstream', 'status': 422, 'body': '{"error": "invalid_request", "detail": "one action per call"}'}
            return super()._environment(body)
    proxy = StrictProxy(world, rows)
    m.ProxyClient = lambda **kw: proxy
    m._llm = m._env = proxy
    m._llm_short.clear()
    tick = lambda: clock[0]
    m.time = SimpleNamespace(monotonic=tick, time=tick, perf_counter=tick, sleep=lambda s: None)
    ep = m.Loom(world.episode())
    try:
        ep.run()
    except StopReplay as exc:
        tb = exc.__traceback__; st = []
        while tb: st.append(tb.tb_frame.f_code.co_name); tb = tb.tb_next
        result['at_change'] = st[1:12]
    calls = [c['name'] for c in world.calls]
    result['trace'] = [{k: v for k, v in e.items() if k in ('kind','line','need','best','moved','stage','q')} for e in ep.trace]
    result['messages'] = list(world.messages)
    result['reserve'] = getattr(ep, 'reserve', None)
    result['matched'] = proxy.index
    if 'first_change' not in result:
        if basket:
            d = expected['verdict']['details'][0]; wanted = [p['category'] for p in d['parts']] or ['declined']
        else:
            wanted = [expected['verdict']['category']]
        result['verdict'] = result_of(world, basket)
        result['same'] = (proxy.index == len(rows) and calls == expected['world_calls'] and world.orders == expected['orders']
                          and world.declines == expected['declines'] and result['verdict'] == wanted)
    return result, world.calls

def first_diff(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y: return i, x, y
    if len(a) != len(b):
        i = min(len(a), len(b)); return i, (a[i] if i < len(a) else None), (b[i] if i < len(b) else None)
    return None

for k in RUNS:
    name, rows, outcomes = load_run(k)
    eq = 0; div = []; natfail = []
    for expected in outcomes:
        rec = rows[expected['task']]
        own, oc = run(NATIVE, copy.deepcopy(rec), expected)
        if not own.get('same'):
            natfail.append(expected['task']); print('NATIVE FAIL', name, expected['task'], own.get('first_change'), own.get('at_change'), flush=True); continue
        cross, cc = run(CROSS, copy.deepcopy(rec), expected)
        if cross.get('same') and oc == cc:
            eq += 1; continue
        div.append(expected['task'])
        print(name, expected['task'][:60], 'native verdict', own.get('verdict'), 'reserve native', own['reserve'], 'cross', cross['reserve'],
              '| cross stops at model call', cross.get('first_change'), cross.get('at_change'), flush=True)
        print('   first trace diff', json.dumps(first_diff(own['trace'], cross['trace']))[:400])
        print('   native msgs', json.dumps(own['messages'])[:600]); print('   cross  msgs', json.dumps(cross['messages'])[:600], flush=True)
    print(name, 'episodes', len(outcomes), 'native ok', len(outcomes)-len(natfail), 'equal under cross', eq, 'diverging', div, 'native fail', natfail, flush=True)
