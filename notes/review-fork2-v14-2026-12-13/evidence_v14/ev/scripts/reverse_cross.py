"""Reverse strict cross-replay: v14's own smoke recordings (run68-71) replayed natively on v14, then on v13.

Same discipline as forks/fork_2/analysis/v14-candidates/cross_replay_v14.py (copied logic), plus capped rows: a row the
runner refused (`capped`) is answered as the runner answered it (network error, no response), and has no `elapsed`.
An episode where v13 diverges shows where v13's code would have left v14's recorded path; the first trace difference
tells whether F1 (silent_hold) is the first departure.
Run from the repository root (read-only): python3 -B -I reverse_cross.py RUN [RUN ...]
"""
import copy, importlib.util, json, sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path('/work/_tensor/oro/private/oro')
FORK = ROOT / 'forks/fork_2'
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'forks/fork_1'), str(FORK / 'analysis/tools')]
import basket_replay as br  # noqa: E402
import r20_replica_world as rw  # noqa: E402


class StopReplay(BaseException):
    pass


PATHS = {13: FORK / 'agent_v13.py', 14: FORK / 'agent.py'}


def module_for(version):
    br.stub_proxy_client()
    spec = importlib.util.spec_from_file_location('offline_cross', PATHS[version])
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def load_run(k):
    directory = next((FORK / 'eval').glob(f'run{k}-*'))
    rows = br.replay.load_calls(directory / 'calls.jsonl')
    with (directory / 'episodes.jsonl').open() as source:
        outcomes = sorted(map(json.loads, source), key=lambda row: row['task'])
    return rows, outcomes


def run(version, rows, expected):
    task = expected['task']
    basket = '+' in task
    variants = ('subject_shopper',)
    world = (br.ReplicaBasket(task.split('+'), variants=variants) if basket else rw.ReplicaWorld(task, variants=variants))
    m = module_for(version)
    clock = [1000.0]
    result = {}
    total = sum(r.get('elapsed') or 0.0 for r in rows) or 1.0
    scale = expected['wall_seconds'] / total

    class StrictProxy(br.replay.ReplayProxy):
        def _inference(self, body):
            n = self.index
            if n >= len(rows) or body != rows[n]['request']:
                result['first_change'] = n + 1
                raise StopReplay
            clock[0] += (rows[n].get('elapsed') or 0.0) * scale
            if rows[n].get('capped'):
                self.requests.append(copy.deepcopy(body))
                self.index += 1
                return None, {'kind': 'network', 'status': None, 'body': 'no response (network error or timeout)'}
            return super()._inference(body)

        def _environment(self, body):
            if isinstance(body, dict) and 'actions' in body and 'action' not in body:
                return None, {'kind': 'upstream', 'status': 422, 'body': '{"error": "invalid_request", "detail": "one action per call"}'}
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
    result['trace'] = [{k: v for k, v in e.items() if k in ('kind', 'line', 'need', 'best', 'moved')} for e in ep.trace]
    if 'first_change' not in result:
        if basket:
            detail = expected['verdict']['details'][0]
            wanted = [p['category'] for p in detail['parts']] or ['declined']
            b = world.basket_verdict()
            result['verdict'] = [p['category'] for p in b['parts']] or ['declined']
        else:
            wanted = [expected['verdict']['category']]
            result['verdict'] = [rw.judge(world).category]
        result['same'] = (proxy.index == len(rows) and calls == expected['world_calls'] and world.orders == expected['orders']
                          and world.declines == expected['declines'] and result['verdict'] == wanted)
    return result, world.calls


def first_diff(a, b):
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i, x, y
    if len(a) != len(b):
        i = min(len(a), len(b))
        return i, (a[i] if i < len(a) else None), (b[i] if i < len(b) else None)
    return None


def main():
    for k in [int(x) for x in sys.argv[1:]]:
        rows, outcomes = load_run(k)
        exact, changed, native_fail = 0, [], []
        for number, expected in enumerate(outcomes, 1):
            rec = rows[expected['task']]
            own, own_calls = run(14, copy.deepcopy(rec), expected)
            if not own.get('same'):
                native_fail.append(number)
                print(k, number, expected['task'][:50], 'NATIVE v14 REPLAY FAILED', own.get('first_change'), own.get('at_change', [])[:6], flush=True)
                continue
            cross, cross_calls = run(13, copy.deepcopy(rec), expected)
            if cross.get('same') and own_calls == cross_calls:
                exact += 1
                continue
            changed.append(number)
            d = first_diff(own['trace'], cross['trace'])
            ctx = own['trace'][max(0, d[0] - 2):d[0]] if d else []
            print(k, number, expected['task'][:50], 'v14 verdict', own.get('verdict'), '| v13 stopped at model call', cross.get('first_change'),
                  'in', (cross.get('at_change') or [])[:6], '| first trace difference (index, v14, v13)', json.dumps(d),
                  '| preceding', json.dumps(ctx),
                  '| silent_search v14', json.dumps([e for e in own['trace'] if e.get('kind') == 'silent_search']),
                  'v13', json.dumps([e for e in cross['trace'] if e.get('kind') == 'silent_search']), flush=True)
        print(k, 'episodes', len(outcomes), 'native failures', native_fail, 'equal under v13', exact, 'diverging', changed, flush=True)


if __name__ == '__main__':
    main()
