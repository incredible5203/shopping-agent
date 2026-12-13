"""Reverse strict cross-replay: v15's smoke recordings (run72, run73) replayed on v15 (native, must reproduce) and on
v14 (cross). Adapted from forks/fork_2/analysis/v15-build/cross_replay_v15.py (copied logic, run from scratch).
Shows, for each episode, whether v14's code would have made the same requests given v15's recorded model output, and
where it would first part. Run with cwd = repo root: python3 -I -B THIS [runs...]. No network: the proxy is stubbed."""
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

def module_for(version):
    br.stub_proxy_client()
    spec = importlib.util.spec_from_file_location('offline_cross_%d' % version, PATHS[version])
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module

MODS = {}
def mod(v):
    # fresh module per episode, as the original does (module state may persist)
    return module_for(v)

def load_run(name):
    directory = FORK / 'eval' / name
    rows = br.replay.load_calls(directory / 'calls.jsonl')
    with (directory / 'episodes.jsonl').open() as source:
        outcomes = sorted(map(json.loads, source), key=lambda row: row['task'])
    return rows, outcomes

def result_of(world, basket):
    if basket:
        b = world.basket_verdict()
        return [p['category'] for p in b['parts']] or ['declined']
    return [rw.judge(world).category]

def run(version, rows, expected):
    task = expected['task']
    basket = '+' in task
    variants = ('subject_shopper',)
    world = (br.ReplicaBasket(task.split('+'), variants=variants) if basket
             else rw.ReplicaWorld(task, variants=variants))
    m = mod(version)
    clock = [1000.0]
    result = {}
    scale = expected['wall_seconds'] / max(1e-9, sum(r['elapsed'] for r in rows))
    class StrictProxy(br.replay.ReplayProxy):
        def _inference(self, body):
            n = self.index
            if n >= len(rows) or body != rows[n]['request']:
                result['first_change'] = n + 1
                if n < len(rows):
                    prev = rows[n]['request']
                    result['changed_fields'] = sorted(k for k in prev.keys() | body.keys() if prev.get(k) != body.get(k))
                    # text diff of first message content
                    def flat(req):
                        out = []
                        for mm in req.get('messages', []):
                            c = mm['content']
                            if isinstance(c, list):
                                c = '\n'.join(x.get('text', json.dumps(x)) for x in c)
                            out.extend(str(c).split('\n'))
                        return out
                    import difflib
                    result['request_diff'] = [l for l in difflib.unified_diff(flat(prev), flat(body), n=0, lineterm='')][:30]
                raise StopReplay
            clock[0] += rows[n]['elapsed'] * scale
            return super()._inference(body)
        def _environment(self, body):
            if isinstance(body, dict) and 'actions' in body and 'action' not in body:
                return None, {'kind': 'upstream', 'status': 422,
                              'body': '{"error": "invalid_request", "detail": "one action per call"}'}
            return super()._environment(body)
    proxy = StrictProxy(world, rows)
    m.ProxyClient = lambda **kwargs: proxy
    m._llm = m._env = proxy
    m._llm_short.clear()
    tick = lambda: clock[0]
    m.time = SimpleNamespace(monotonic=tick, time=tick, perf_counter=tick, sleep=lambda seconds: None)
    ep = m.Loom(world.episode())
    try:
        ep.run()
    except StopReplay as exc:
        tb = exc.__traceback__
        stack = []
        while tb:
            stack.append(tb.tb_frame.f_code.co_name)
            tb = tb.tb_next
        result['at_change'] = stack[1:20]
    calls = [c['name'] for c in world.calls]
    result.update(matched_calls=proxy.index, steps=len(calls))
    result['trace'] = [{k: v for k, v in e.items() if k in ('kind', 'line', 'need', 'best', 'moved', 'stage', 'q')} for e in ep.trace]
    result['messages'] = [x[:140] for x in world.messages]
    result['reserve'] = getattr(ep, 'reserve', None)
    if 'first_change' not in result:
        if basket:
            detail = expected['verdict']['details'][0]
            wanted = [p['category'] for p in detail['parts']] or ['declined']
        else:
            wanted = [expected['verdict']['category']]
        result['verdict'] = result_of(world, basket)
        result['same'] = (proxy.index == len(rows) and calls == expected['world_calls']
                          and world.orders == expected['orders'] and world.declines == expected['declines']
                          and result['verdict'] == wanted)
    return result, world.calls

def main():
    native, cross = int(sys.argv[1]), int(sys.argv[2])
    runs = sys.argv[3:]
    for name in runs:
        rows, outcomes = load_run(name)
        exact, changed, bad = 0, [], []
        for number, expected in enumerate(outcomes, 1):
            recording = rows[expected['task']]
            own, own_calls = run(native, copy.deepcopy(recording), expected)
            if not own.get('same'):
                bad.append(expected['task'])
                print(name, number, expected['task'][:44], 'NATIVE REPLAY FAILED', own.get('first_change'), own.get('at_change', [])[:6], flush=True)
                continue
            cr, cross_calls = run(cross, copy.deepcopy(recording), expected)
            if cr.get('same') and own_calls == cross_calls:
                exact += 1
                continue
            changed.append(expected['task'])
            print(name, number, expected['task'][:44], 'native verdict', own.get('verdict'), 'reserve native', own.get('reserve'),
                  'cross', cr.get('reserve'), '| cross stopped at model call', cr.get('first_change'), 'in',
                  (cr.get('at_change') or [])[:7], flush=True)
            print('    native messages', json.dumps(own.get('messages')))
            print('    cross  messages', json.dumps(cr.get('messages')))
            print('    request diff', json.dumps(cr.get('request_diff'))[:1500])
        print(name, 'episodes', len(outcomes), 'equal under cross', exact, 'diverging', changed, 'native failures', bad, flush=True)

if __name__ == '__main__':
    main()
