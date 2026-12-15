"""v20 judge (plan section 3, offline item 4): strict cross-replay of v19's smoke recordings (run80, run81) on v20's bytes.

v19 is the native build and v20 the cross build. v20 changes the code checkout (A, B), the order gate's handling of an
unproven verdict with no call (C), the cart verdict's producer (D) and the light loop call's estimate (F). The plan
requires every divergence to start at an end-path or gate event. F's `loop_guess` trace entries are left out of the
trace comparison: they record an estimate, not a decision.

Run from the repository root: python3 -B -I forks/fork_2/analysis/v20-build/cross_replay_v20.py [V20_PATH]

(Adapted from the v18 version below, whose replay discipline is unchanged.)
v18 record: strict cross-replay of v17's smoke recordings (run76, run77) on v18's bytes.

v17 is the native build and v18 the cross build. v18 changes the question plan's prompt (C), the cart judge's short
records (B) and the spend gates of light calls (D), so an episode is expected to diverge at the first plan call, cart
check or gated call. This is a record of where each divergence starts, not a gate; v18's judge is the briefing's exit
judge on the matrix.

(Adapted from the v17 version below.)
v17 gate: strict cross-replay of v16's smoke recordings (run74, run75) on v17's bytes.

v16 is the native build and v17 the cross build. Every divergence must start at a decline-path or silent_hold event.

(Adapted from the v16 version below.)
v16 gate (plan section 2, gate 3): strict cross-replay of v15's smoke recordings (run72, run73) on v16's bytes.

v15 is the native build and v16 the cross build. Every divergence must start at a `pick_swap` event of v15.

(Adapted from the v15 version below.)
v15 gate (plan section 1, offline 3): strict cross-replay of v14's smoke recordings on v15's bytes.

The recordings are run68 and run69, without the five episodes the caps confounded, and their reruns run70 and run71.
v14 is the native build and v15 the cross build. Every divergence must start at a choose-gate message, or at an
interview question the reserve no longer holds back.

(The text below describes the v14 version this script was adapted from.)
v14 gate 2: strict cross-replay of v13's smoke recordings (run66, run67) on v14's bytes.

Adapted from Codex's `notes/review-fork2-v13-2026-12-12/scripts/trace_cross.py`. The replay discipline is unchanged:
- **Native replay first.** v13 must reproduce each recorded episode exactly before a cross-replay counts.
- **Stop at the first change.** The replay stops before serving any changed or unrecorded model request.

The comparison:
- **Equal episodes.** An episode counts as equal when the model payloads, tool calls, orders, declines and verdicts
  are all equal.
- **Diverging episodes.** For each one, the first agent trace event that differs between v13 and v14 is reported.
  The plan requires it to be a `silent_hold` decision (`silent_search`).

Run from the repository root: python3 -B -I forks/fork_2/analysis/v14-candidates/cross_replay_v14.py [V14_PATH]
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


PATHS = {19: FORK / 'agent_v19.py', 20: Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else FORK / 'agent.py'}
CONFOUNDED = {}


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
    result['trace'] = [{k: v for k, v in e.items() if k in ('kind', 'line', 'need', 'best', 'moved', 'stage')} for e in ep.trace]
    result['messages'] = [m[:120] for m in world.messages]
    result['reserve'] = getattr(ep, 'reserve', None)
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


def first_trace_difference(a, b):
    a = [e for e in a if e.get('kind') != 'loop_guess']
    b = [e for e in b if e.get('kind') != 'loop_guess']
    for i, (x, y) in enumerate(zip(a, b)):
        if x != y:
            return i, x, y
    if len(a) != len(b):
        i = min(len(a), len(b))
        return i, (a[i] if i < len(a) else None), (b[i] if i < len(b) else None)
    return None


def main():
    for k in (80, 81):
        rows, outcomes = load_run(k)
        exact = 0
        changed = []
        skipped = 0
        for number, expected in enumerate(outcomes, 1):
            if expected['task'] in CONFOUNDED.get(k, ()):
                skipped += 1
                continue
            recording = rows[expected['task']]
            own, own_calls = run(19, copy.deepcopy(recording), expected)
            if not own.get('same'):
                raise AssertionError((k, number, 'native replay failed', own.get('first_change'), own.get('at_change')))
            cross, cross_calls = run(20, copy.deepcopy(recording), expected)
            same = cross.get('same') and own_calls == cross_calls
            if same:
                exact += 1
                continue
            changed.append(number)
            diff = first_trace_difference(own['trace'], cross['trace'])
            gates14 = [e for e in cross['trace'] if e.get('kind') in ('end_counts_fixed', 'end_faults', 'proven_order', 'gate_code_asks', 'code_gate', 'gate', 'forced_buy', 'starved', 'check')]
            print(k, number, expected['task'][:40], 'v19 verdict', own.get('verdict'), '| v20 stopped at model call', cross.get('first_change'),
                  'in', (cross.get('at_change') or [])[:6], '| first trace difference', json.dumps(diff),
                  '| v20 end-path and gate events', json.dumps(gates14), flush=True)
        print(k, 'episodes', len(outcomes), 'skipped', skipped, 'equal under v20', exact, 'diverging', changed, flush=True)


if __name__ == '__main__':
    main()
