"""Cross-replay four smoke recordings offline. Run from the repository root with python3 -B -I.

Use only the two frozen forks and the local R20 test replica. Stop before serving a changed or
unrecorded model request. The synthetic clock scales model durations to the recorded wall time.
A self-replay must match every model payload, tool name, order, decline and verdict before a
cross-replay can count. Recorded environment call arguments are unavailable in episodes.jsonl.
"""
import copy
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path.cwd()
FORK = ROOT / 'forks/fork_2'
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT / 'forks/fork_1'), str(FORK / 'analysis/tools')]
import basket_replay as br
import r20_replica_world as rw


class StopReplay(BaseException):
    """Stop through the agent's ordinary exception handlers."""


def module_for(version):
    br.stub_proxy_client()
    spec = importlib.util.spec_from_file_location('offline_cross', FORK / f'agent_v{version}.py')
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


def result_of(world, basket):
    if basket:
        b = world.basket_verdict()
        return [p['category'] for p in b['parts']] or ['declined']
    return [rw.judge(world).category]


def status(ep, ident):
    return 'read' if ident in ep.full else 'shown' if ident in ep.rows else 'unseen'


def run(version, rows, expected, target=None):
    task = expected['task']
    basket = '+' in task
    variants = ('subject_shopper',)
    world = (br.ReplicaBasket(task.split('+'), variants=variants) if basket
             else rw.ReplicaWorld(task, variants=variants))
    m = module_for(version)
    clock = [1000.0]
    events = []
    result = dict(holds=events)
    scale = expected['wall_seconds'] / sum(r['elapsed'] for r in rows)

    class StrictProxy(br.replay.ReplayProxy):
        def _inference(self, body):
            n = self.index
            if n >= len(rows) or body != rows[n]['request']:
                result['first_change'] = n + 1
                if n < len(rows):
                    prev = rows[n]['request']
                    result['changed_fields'] = sorted(key for key in prev.keys() | body.keys()
                                                      if prev.get(key) != body.get(key))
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
    if version == 12:
        old_swap = ep.swap_ruled

        def swap(*args, **kwargs):
            before = len(world.calls)
            swapped, stuck, again = old_swap(*args, **kwargs)
            event = dict(step=before, remaining=ep.left(), late_threshold=max(ep.limits.hold_steps, ep.tail()+2),
                         swapped=len(swapped), stuck_items=[n for _, n, _ in stuck], again=len(again))
            if target:
                event['reference_line'] = status(ep, target[0])
            events.append(event)
            return swapped, stuck, again

        ep.swap_ruled = swap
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
    result.update(matched_calls=proxy.index, steps=len(calls), price_key_known=bool(ep.price_key))
    result['reply_sources'] = [entry['kind'] for entry in world.shopper_log]
    if target and target[1] in (1, 2):
        shopper = world.parts[1].shopper if basket else world.shopper
        observed = shopper.qa.get(rw.normalise_question(world.messages[1]), {})
        result['second_message_observations'] = sum(observed.values())
        result['second_message_disclosures'] = sum(
            n for text, n in observed.items() if any(shopper._is_reveal(text, need) for need in shopper.needs))
    if target:
        ident, item = target
        result['reference_line'] = status(ep, ident)
        result['read_candidates_stating_needs'] = sum(ep.states_needs(x, item) for x in ep.ranked_fits(item))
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
    # Separate conditional diagnostic on the already stopped replica, never another model request.
    if target and target[1] == 1 and version == 12 and 'ask_shape' in result.get('at_change', []):
        ep.price_key, ep.stock_key = 'price', 'stock_ok'
        result['fixed_schema_ruled_items'] = [n for _, n, _ in ep.ruled_lines(read=True)]
        result['fixed_schema_ranked_candidates'] = len(ep.ranked_fits(1))
    return result, world.calls


def main():
    for k in (64, 65, 66, 67):
        rows, outcomes = load_run(k)
        _, reference = load_run(64 if k % 2 == 0 else 65)
        assert [x['task'] for x in outcomes] == [x['task'] for x in reference]
        # Reference orders identify the accepted single cola and the jam, for observation only.
        focus = {2: (3, 2), 6: (3, 4)} if k % 2 else {7: (0, 1)}
        native = 12 if k < 66 else 13
        exact = 0
        changed = []
        for number, expected in enumerate(outcomes, 1):
            target = None
            if number in focus:
                index, item = focus[number]
                line = reference[number-1]['orders'][-1]['lines'][index]['id']
                target = (line, item)
            recording = rows[expected['task']]
            own, own_calls = run(native, copy.deepcopy(recording), expected, target)
            if not own.get('same'):
                raise AssertionError((k, number, 'native replay failed', own))
            cross, cross_calls = run(25-native, copy.deepcopy(recording), expected, target)
            same = cross.get('same') and own_calls == cross_calls
            if same:
                exact += 1
            else:
                changed.append(number)
            if not same or number in focus or (k % 2 == 0 and number in (13, 18, 30)):
                print(k, number, 'native', json.dumps(own), 'cross', json.dumps(cross), flush=True)
        print(k, 'native', len(outcomes), 'matching cross-replays', exact, 'other ordinals', changed)


if __name__ == '__main__':
    main()
