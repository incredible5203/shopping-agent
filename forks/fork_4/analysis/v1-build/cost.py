"""Offline v1 dispatch, spend and retry checks. Run with a local candidate path."""
import argparse
import json
from pathlib import Path
import sys
import threading
from types import SimpleNamespace as Reply

sys.path.insert(0, str(Path(__file__).resolve().parent))
from offline import load, check, HERE
sys.path.insert(0, str(HERE.parent / 'v0-audit' / 'cost'))
import measure

CAP = 48855
CHAT = [dict(role='user', content='Choose a mug.')]


def good(cost=.0002):
    return Reply(data=dict(usage=dict(cost=cost, prompt_tokens=40, completion_tokens=20),
                           choices=[dict(message=dict(content='{"ok":true}'))]), error=None)


def error(code, text):
    return Reply(data=None, error=dict(status=code, body=text))


def setup(*script, start=0, approval=False):
    world = measure.TestWorld(script=script or [good() for _ in range(10)])
    q = check.setup(a, world, 9, 1, approval)
    world.agent = q
    if not hasattr(q, 'remaining_sends'):
        q.remaining_sends = lambda stage: max(0, int(approval and stage == 'order') - q.gate_msgs)
    if not hasattr(q, 'due'):
        q.due = lambda stage: [p for p in q.process if p['when'] == stage]
    q.cost = start / 1000000
    q.chat = list(CHAT)
    return q, world


def call(q, kind='loop', models=None, **kw):
    return q.think(kind, CHAT, [a.LIGHT] if models is None else models, **kw)


def paid(q):
    return round(q.cost * 1000000)


def boundaries():
    for us in range(CAP+1):
        assert a._micros(us / 1000000) == us
        assert a._micros((us + .001) / 1000000) == us + 1
    for start in [CAP - 1, CAP, CAP + 1, 52000, 72000, 82000]:
        q, w = setup(start=start)
        t = q.clock()
        for kind in a.CALLS:
            assert not call(q, kind, models=list(a.CALLS[kind].models))
        assert not q.start_forbid() and not q.ask_brief()
        q.turns(3, .082)
        assert not (w.inferences or q.model_rows or q.calls or q.waited or q.no_credit or q.pending_us)
        assert q.clock() == t and paid(q) == start
    q, w = setup(good(.0000001), good(.0000002), good(0))
    assert call(q) and call(q) and call(q)
    assert paid(q) == 2 and q.unpriced == 0
    q, w = setup(good(.000123))
    assert call(q) and paid(q) == 123, paid(q)
    q, w = setup()
    for tokens in (0,-3):
        assert not call(q,max_tokens=tokens)
    assert not w.inferences
    q, w = setup(start=CAP - 600)
    assert call(q) and 0 < w.inferences[0][1] < a.CALLS['loop'].tokens
    q, w = setup(start=CAP - 600)
    assert not call(q, tools=[dict(description='x' * 17000)])
    assert not w.inferences
    q, w = setup()
    assert not call(q, models=['unknown/model'])
    assert not w.inferences
    return dict(limit_us=CAP, rounding_checks=2*(CAP+1), rejected_boundaries=6, kinds=len(a.CALLS), indexed_model_only=True)


def billing():
    amounts = {}
    for key, fee in [('tokens_only', 'delete'), ('missing', 'missing'), ('negative', -1),
                     ('null', None), ('boolean', True), ('string', '.0005'),
                     ('nan', float('nan')), ('inf', float('inf'))]:
        r = good(fee)
        if key == 'tokens_only':
            del r.data['usage']['cost']
        if key == 'missing':
            del r.data['usage']
        q, w = setup(r)
        assert call(q) and q.calls == len(w.inferences) == 1
        assert not q.model_paid and paid(q) == q.unpriced > 0 and not q.pending_us
        assert 'usd' not in q.model_rows[0]
        amounts[key] = paid(q)
    for choices in [[], [None], [dict(message='bad')]]:
        q, w = setup(Reply(data=dict(usage=dict(cost=.0001125), choices=choices), error=None))
        assert not call(q) and paid(q) == 113 and not q.unpriced
    q, w = setup(good(.035))
    assert call(q) and q.overrun and paid(q) == 35000
    assert not call(q) and len(w.inferences) == 1 and not q.no_credit
    q, w = setup(Reply(data=dict(choices=[dict(message=dict(content='bad'))],
                                   usage=dict(cost=.0001)), error=None), good())
    assert q.ask('gate', 'read', [a.LIGHT, a.HEAVY]) == {'ok': True}
    assert q.ask('gate', 'read', [a.LIGHT, a.HEAVY]) == {'ok': True}
    assert q.calls == 2 and paid(q) == 300 and q.model_rows[0]['unread']
    return dict(unpriced_us=amounts, malformed_charge_us=113, overrun_stop=True, replay_free=True)


def retries():
    cases = []
    for code, text, count, terminal in [
        (403, 'Key limit exceeded', 1, True), (402, 'Insufficient credits', 1, True),
        (402, 'Requires more credits', 1, True), (403, 'invalid model', 1, False),
        (402, 'in-flight reservation', 4, False), (429, 'busy', 4, False),
        (500, 'service', 4, False), (408, 'slow', 2, False),
        (402, 'requires more credits but can only afford 900 tokens', 2, False),
        (402, 'can only afford 0 tokens', 1, False)]:
        q, w = setup(*[error(code, text)] * 10)
        assert not call(q)
        sent = [n for _, n, _ in w.inferences]
        assert q.calls == len(sent) == count and q.no_credit == terminal, (code, text, sent, q.no_credit)
        if terminal:
            assert not call(q) and not q.start_forbid() and len(w.inferences) == 1
        if 'afford 900' in text:
            assert sent == [6000, 900] and not q.waited
        cases.append(dict(code=code, message=text, requests=sent, terminal=terminal))
    for raw in [error('402', 'can only afford 1,024 tokens'),
                Reply(data={'error': {'code': 402, 'message': 'can only afford 1024'}}, error=None)]:
        q, w = setup(raw, good())
        assert call(q) and [r[1] for r in w.inferences] == [6000, 1024]
    q, w = setup(error(429, 'busy'), good())
    q.calls = q.limits.all_calls - 1
    assert not call(q) and len(w.inferences) == 1 and not q.waited
    q, w = setup(error(500, 'busy'), start=CAP - 3250)
    assert not call(q) and len(w.inferences) == 1 and not q.waited
    q, w = setup(*[error(402, 'can only afford 250 tokens')] * 6)
    assert not q.ask('gate', 'approval', [a.LIGHT, a.HEAVY])
    assert [r[1] for r in w.inferences] == [3500,250] and not q.waited and not q.no_credit
    q, w = setup(error(402, 'can only afford 250 tokens'), good())
    q.read_forbidden(q.start_forbid())
    assert [r[1] for r in w.inferences] == [600,250] and not q.pending_us and paid(q) == 200
    return cases


def startup():
    q, w = setup()
    first = q.start_forbid()
    assert first and q.pending_us > 0 and q.calls == 1
    amount = q.pending_us
    q.cost = (CAP - amount) / 1000000
    assert not call(q)
    q.replies['forbid', first[1][0]['content']] = '{"forbidden":[]}'
    q.read_forbidden(first)
    assert q.pending_us == 0 and paid(q) == CAP - amount + 200
    before = paid(q)
    q.account(*first)
    assert paid(q) == before and len(w.inferences) == len(q.model_rows) == 1
    q, w = setup()
    original = q.ask
    def fail(kind, *args, **kw):
        if kind == 'brief':
            raise RuntimeError('injected')
        return original(kind, *args, **kw)
    q.ask = fail
    try:
        q.ask_brief()
    except RuntimeError as err:
        assert str(err) == 'injected'
    assert not q.pending_us and paid(q) == 200 and q.calls == 1
    q, w = setup()
    started = threading.Event()
    release = threading.Event()
    def overlap(path, body):
        prompt = body['messages'][0]['content']
        if prompt.startswith(a.FORBID):
            started.set()
            assert release.wait(5)
        else:
            assert started.wait(5)
            assert q.pending_us > amount
            release.set()
        return good()
    w.respond = overlap
    first = q.start_forbid()
    assert call(q)
    q.read_forbidden(first)
    assert q.calls == 2 and paid(q) == 400 and not q.pending_us
    for problem, flag in [(error(403, 'key limit exceeded'), 'no_credit'), (good(.003), 'overrun')]:
        q, w = setup(problem)
        first = q.start_forbid()
        assert first[0].done.wait(4)
        assert getattr(q, flag) and not call(q)
        q.read_forbidden(first)
        assert q.calls == len(w.inferences) == 1 and not q.pending_us
    return dict(startup_hold_us=amount, overlapped=True, idempotent=True, early_exit=True,
                blocked_before_owner_drain=True)


def waits():
    for cancel in ('finished', 'broke', 'no_credit', 'timeout', 'cancelled'):
        q, w = setup()
        previous = a._PACE.wait
        def block():
            if cancel == 'timeout':
                a.time.sleep(300)
            else:
                setattr(q if cancel in ('no_credit', 'cancelled') else q.env, cancel, True)
        a._PACE.wait = block
        try:
            assert not call(q)
        finally:
            a._PACE.wait = previous
        assert not (q.calls or q.pending_us or paid(q) or q.model_rows or w.inferences), cancel
    q, w = setup()
    def failure(*args):
        raise TimeoutError('ambiguous')
    w.respond = failure
    assert not call(q)
    assert not q.pending_us and q.unpriced == paid(q) > 0
    q, w = setup(error(429,'busy'),good())
    a.time.now = q.started + q.limits.task_seconds - q.limits.time_margin - q.limits.call_floor - 1
    assert not call(q) and q.calls == 1 and not q.waited
    q, w = setup()
    q.models.free = threading.Semaphore(0)
    first = q.start_forbid()
    a.time.sleep(300)
    q.models.free.release()
    q.read_forbidden(first)
    assert not w.inferences and not q.pending_us and not q.calls and not paid(q)
    q, w = setup(approval=True)
    a.time.now = q.started + q.limits.task_seconds - q.limits.time_margin - 24
    seen = []
    previous = a._llm_within
    def capture(seconds):
        seen.append(seconds)
        return previous(seconds)
    a._llm_within = capture
    try:
        assert call(q)
    finally:
        a._llm_within = previous
    assert len(seen) == 1 and 6 <= seen[0] <= 12.000001, seen
    return dict(unsent_released=6, ambiguous_charged=True, gap_checked_before_retry=True,
                transport_s_with_24_left=round(seen[0],3))


def reserves():
    q, w = setup(approval=True)
    q.calls = q.limits.all_calls - 2
    assert not call(q) and not w.inferences
    w.script.clear()
    q.finish()
    assert w.actions == ['ask', 'checkout'] and len(w.inferences) in (1, 2), (w.actions, q.trace)
    q, w = setup(approval=True, start=CAP-5300)
    w.script.clear()
    assert not call(q), w.inferences
    q.finish()
    assert w.actions == ['ask', 'checkout'], (w.actions, q.trace)
    q, w = setup(approval=False, start=CAP-5300)
    assert call(q)
    q, w = setup()
    assert call(q, 'plan', [a.HEAVY, a.LIGHT])
    assert w.inferences[0][2] == a.HEAVY and 1500 <= w.inferences[0][1] < 4886
    q, w = setup(start=40000)
    assert call(q, 'plan', [a.HEAVY, a.LIGHT])
    assert w.inferences[0][2] == a.LIGHT
    return dict(gate_at_two_calls=True, gate_at_5300=True, free_when_absent=True,
                reduced_heavy=True, affordable_fallback=True)


def balances():
    rows = []
    summary = {}
    for route in ('loop', 'recovery_loop', 'approval'):
        samples = []
        for start in measure.POINTS:
            q, w = setup(start=start,approval=True)
            q.chat = [dict(role='user', content='Buy a mug.')]
            w.script.clear()
            if route == 'approval':
                q.finish()
                if not start:
                    assert w.actions == ['ask','checkout']
                elif hasattr(a.Heron,'due'):
                    assert 'checkout' not in w.actions and 'ask' not in w.actions
            else:
                hard = q.limits.spend_hard
                if route == 'recovery_loop':
                    hard += getattr(q.limits,'again_spend',0)
                q.turns(1,hard)
                assert not w.actions
            before = [v[0] for v in w.inferences]
            assert not any('crash' in r['kind'] for r in q.trace)
            assert not q.pending_us and not q.overrun and not q.no_credit
            assert len(before) == len(q.model_rows) == q.calls
            assert paid(q) == start + measure.FEE * len(before)
            assert before == [start + i * measure.FEE for i in range(len(before))]
            assert all(v + measure.FEE <= CAP for v in before)
            assert (not before) == (start != 0)
            samples.append(dict(route=route, start_us=start, left_us=CAP-start, pre_call_us=before,
                                final_us=paid(q), actions=w.actions))
        summary[route] = dict(cases=len(samples), admitted=sum(bool(r['pre_call_us']) for r in samples),
                              at_or_above=sum(r['start_us'] >= CAP for r in samples),
                              calls_at_or_above=sum(b >= CAP for r in samples for b in r['pre_call_us']))
        rows.extend(samples)
    assert len(rows) == 60
    return dict(cap_us=CAP,cases=len(rows),summary=summary,rows=rows)


def episodes():
    if not hasattr(a.Heron, 'due'):
        return {'isolated_dispatch_stage': True}
    class World(measure.TestWorld):
        def respond(self, path, body):
            if path == '/inference/chat/completions':
                prompt = body['messages'][0]['content']
                if isinstance(prompt, list):
                    prompt = ''.join(v['text'] for v in prompt)
                if self.mode == 'error' and 'STEPS DUE NOW:' in prompt:
                    self.inferences.append((None, body['max_tokens'], body['model']))
                    return error(400, 'rejected')
            return super().respond(path, body)
    tools = [check.tool("ask", message="string"), check.tool("checkout"), check.tool("decline"),
             check.tool("set_quantity", sku="string", qty="integer")]
    mug = dict(sku=check.SKU, title="Mug", category="mugs", price=9, stock=1)
    results = []
    for steps in (3, 10):
        for mode, fee in [(m, f) for m in ['yes', 'no', 'error'] for f in (500, 'tokens', 'absent')] + [('yes',6500)]:
            check.OfflineProxy.case = world = World(mode, fee)
            view = dict(query="Buy one mug. " + check.DUTY + " You may send one message.",
                        max_steps=steps, tools=tools, opening=dict(results=[mug]))
            trace = a.agent_main(dict(environment=dict(binding={},policy_view=view)))
            end, = [r for r in trace if r['kind']=='end']
            rows, = [r['model'] for r in trace if r['kind']=='calls']
            assert len(world.inferences) == len(rows) == end['calls']
            assert all('crash' not in r['kind'] for r in trace)
            reported = sum(round(r.get('usd',0)*1000000) for r in rows)
            guard = round(end['cost']*1000000)
            assert guard == reported + end['unpriced_us'] <= CAP
            if fee == 6500:
                assert end['overrun'] and 1 <= end['calls'] <= 2 and 'checkout' not in world.actions
            else:
                assert end['finished'] and not end['overrun'], (end,world.actions)
                assert {r['call'] for r in rows[:2]} == {'brief','forbid'}
                last = 'checkout' if mode=='yes' else 'decline'
                assert world.actions == ['set_quantity'] + (['ask'] if mode!='error' else []) + [last]
                if mode == 'error':
                    assert any(r.get('status') == 400 for r in rows)
                assert (end['unpriced_us'] == 0) == (fee == 500)
            results.append(dict(steps=steps, reply=mode, fee_us=fee, reported_us=reported,
                                guard_us=guard, calls=end['calls'], actions=world.actions,
                                overrun=end['overrun'], finished=end['finished']))
    return results


def rates(folder):
    """Check applicable estimates against existing local receipts without replaying prompts."""
    from collections import Counter, defaultdict
    stats = defaultdict(Counter)
    files = sorted(Path(folder).glob('*/calls.jsonl'))
    assert files
    for path in files:
        with path.open() as stream:
            for line in stream:
                raw = json.loads(line)
                usage = (raw.get('response') or {}).get('usage')
                if not usage:
                    continue
                request = raw['request']
                model = request['model']
                assert model in {a.LIGHT,a.HEAVY,a.SPARE}
                scale = 20 if model == a.HEAVY else 1
                prompt, out = usage['prompt_tokens'], usage['completion_tokens']
                details = usage.get('prompt_tokens_details') or {}
                cached = details.get('cached_tokens') or 0
                write = details.get('cache_write_tokens') or 0
                amount = usage['cost']*1000000
                tokens = request['max_tokens']
                size = len(a._dump(request).encode()) + 1024
                hold = ((size + 4*tokens)*scale + 7)//8
                st = stats[model]
                st['receipts'] += 1
                st['cache_writes'] += write>0
                st['bill_mismatch'] += abs((prompt - .9*cached + .25*write + 5*out)*scale/10 - amount)>1e-6
                st['actual_above_estimate'] += amount>hold
                st['completion_above_max'] += out>tokens
                st['full_request_above_fresh_cap'] += hold>CAP
                st['recorded_output_above_fresh_cap'] += (size + 4*out)*scale > CAP*8
                st['max_write_premium_us'] = max(st['max_write_premium_us'], write*scale/40)
    return dict(files=len(files), aggregates=stats)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('receipts', type=Path, nargs='?', help='Optional local log directory containing */calls.jsonl')
    args = parser.parse_args()
    a = measure.A = load(args.candidate)
    a.time = measure.Clock()
    a._PACE.at = 0
    result = {test.__name__: test() for test in (boundaries, billing, retries, startup, waits, reserves, balances, episodes)}
    if args.receipts:
        result['historical_rates'] = rates(args.receipts)
    print(json.dumps(dict(sha256=a.source_digest, offline=True, cases=result), indent=2))
