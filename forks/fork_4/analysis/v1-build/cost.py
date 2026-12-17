"""Offline v1 dispatch, spend and retry checks. Run with a local candidate path."""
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
    q.cost = start / 1000000
    q.chat = list(CHAT)
    return q, world


def call(q, kind='loop', models=None, **kw):
    return q.think(kind, CHAT, [a.LIGHT] if models is None else models, **kw)


def paid(q):
    return round(q.cost * 1000000)


def boundaries():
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
    q, w = setup(start=CAP - 600)
    assert call(q) and 0 < w.inferences[0][1] < a.CALLS['loop'].tokens
    q, w = setup(start=CAP - 600)
    assert not call(q, tools=[dict(description='x' * 17000)])
    assert not w.inferences
    q, w = setup()
    assert not call(q, models=['unknown/model'])
    assert not w.inferences
    return dict(limit_us=CAP, rejected_boundaries=6, kinds=len(a.CALLS), indexed_model_only=True)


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
    q, w = setup(error(500, 'busy'), start=CAP - 3500)
    assert not call(q) and len(w.inferences) == 1 and not q.waited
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
    return dict(startup_hold_us=amount, overlapped=True, idempotent=True, early_exit=True)


def waits():
    for cancel in ('finished', 'broke', 'no_credit', 'timeout'):
        q, w = setup()
        previous = a._PACE.wait
        def block():
            if cancel == 'timeout':
                a.time.sleep(300)
            else:
                setattr(q if cancel == 'no_credit' else q.env, cancel, True)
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
    return dict(unsent_released=4, ambiguous_charged=True)


def reserves():
    q, w = setup(approval=True)
    q.calls = q.limits.all_calls - 2
    assert not call(q) and not w.inferences
    w.script.clear()
    q.finish()
    assert w.actions == ['ask', 'checkout'] and len(w.inferences) == 2, (w.actions, q.trace)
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


if __name__ == '__main__':
    a = measure.A = load(sys.argv[1])
    a.time = measure.Clock()
    a._PACE.at = 0
    result = {test.__name__: test() for test in (boundaries, billing, retries, startup, waits, reserves)}
    print(json.dumps(dict(sha256=a.source_digest, offline=True, cases=result), indent=2))
