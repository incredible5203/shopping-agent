"""Offline delivery, deadline and shared ending tests for fork_3.

Run python3 -I -B transport_check.py CANDIDATE.py HASH OUT.json.
All observations come from the controlled stores below. The v4 fixture loads
the candidate with a local proxy stub. Assertions must be enabled.
"""
import copy
import hashlib
import json
from pathlib import Path
import runpy
import sys

FIXTURE = Path(__file__).resolve().parents[1] / 'v4-build/guard_fixtures_v4.py'
MODE = dict(type='string', enum=['no_order', 'commit'])
COMMIT = {'KindType': 'commit'}
DECLINE = {'KindType': 'no_order'}
CASES = {
    'ordinary order': ('ok',),
    'ordinary decline': ('ok',),
    'committed then replayed': ('lost committed', 'cached'),
    'lost before execution': ('lost', 'ok'),
    'conflict after lost reply': ('lost committed', 'expected'),
    'reused step': ('reuse',),
    'decline conflict': ('reuse',),
    'terminal conflict': ('closed',),
    'downstream outage': ('lost',) * 4,
    'wrong step then recovered': ('wrong step', 'cached'),
    'wrong step never resolved': ('wrong step',) * 4,
    'malformed replay flag': ('bad replay',) * 4,
    'null observation': ('null',) * 4,
    'explicit refusal status': ('plain refusal', 'ok'),
    'malformed refusal': ('bad refusal',) * 4,
    'empty refusal': ('empty refusal',) * 4,
    'small timeout after backoff': ('short wait', 'ok'),
    'absent observation': ('missing',) * 4,
    'malformed terminal flag': ('bad flag',) * 4,
    'malformed step': ('bad step',) * 4,
    'nonterminal success': ('success only',) * 4,
    'unexplained error': ('generic error',) * 4,
    'refusal over nested success': ('refused', 'ok'),
    'empty cart rejected': ('empty cart', 'ok'),
    'invalid arguments consumed step': ('invalid', 'ok'),
    'final refusal at step limit': ('exhaustion',),
    'exception fallback': ('exception',) * 4,
    'time expires after first attempt': ('timeout',),
    'expired at entry': (),
    'no step at entry': (),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Clock:
    def __init__(self):
        self.now = 100.0

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        assert seconds >= 0
        self.now += seconds


class Script:
    """Track sends, unique envelopes and charged actions separately.

    Only the explicitly simulated cached store deduplicates committed attempts.
    In all other tests an unauthorized repeat is a failure, even if it would
    result in the same cart. No model or remote service is contacted.
    """
    def __init__(self, fixture, episode, script):
        self.f, self.s, self.script = fixture, episode, script
        self.calls, self.charged, self.accepted = [], [], []
        self.checked = 0
        self.models = fixture['Router']()

    def __call__(self, path, body):
        if not path.startswith('/environment'):
            return self.models(path, body)
        proxy = self.f['proxy']
        token = self.script[len(self.calls)] if len(self.calls) < len(self.script) else 'unexpected'
        name, step = body['action']['name'], body['step']
        m = self.f['m']
        client = m._km_env if name == 'ask' else m._env
        self.calls.append(dict(body=copy.deepcopy(body), observed=token, timeout=client.timeout,
                               client_attempts=client.max_retries, seconds_left=m.TASK_SECONDS - self.s.clock()))
        if token in ('expected', 'reuse', 'closed'):
            why = {'expected': 'step does not match session sequence: expected 35, got 31',
                   'closed': 'the episode has finished', 'reuse': 'step reused with a different action'}[token]
            return proxy.Result(None, {'status': 409, 'body': why})
        if token == 'exception' and len(self.calls) == 1:
            raise TimeoutError('simulated lost reply')
        if token == 'timeout':
            m.time.sleep(client.timeout)
        if token == 'short wait':
            m.time.sleep(.1)
        if token in ('lost', 'lost committed', 'timeout', 'short wait'):
            if token == 'lost committed':
                self.charged.append(step)
                self.accepted.append(step)
            return proxy.Result(None, {'kind': 'network', 'status': None, 'body': 'timeout'})
        if step not in self.charged:
            self.charged.append(step)
        decline = name == 'decline' or body['action']['args'] == DECLINE
        data = dict(step=step, finished=True, observation={'status': 'ended' if decline else 'ordered'},
                    replayed=token == 'cached')
        if token == 'missing':
            del data['observation']
        elif token == 'bad flag':
            data['finished'] = 'false'
        elif token == 'null':
            data['observation'] = None
        elif token == 'bad replay':
            data['replayed'] = 'true'
        elif token == 'bad refusal':
            data.update(finished=False, observation={'refusal': [False, 1]})
        elif token == 'empty refusal':
            data.update(finished=False, observation={'refusal': ['  ']})
        elif token == 'plain refusal':
            data.update(finished=False, observation={'status': 'refused', 'reason': 'Try again later.'})
        elif token == 'bad step':
            data['step'] = float(step)
        elif token == 'wrong step':
            data['step'] -= 1
        elif token in ('refused', 'exhaustion'):
            data.update(finished=token == 'exhaustion', observation={
                'observation': {'status': 'ordered'}, 'refusal': ['Try again later.']})
        elif token == 'success only':
            data.update(finished=False)
        elif token == 'generic error':
            data.update(finished=False, observation={'error': 'internal error'})
        elif token == 'empty cart':
            data.update(finished=False, observation={'issue': 'nothing selected'})
        elif token == 'invalid':
            data.update(finished=False, observation={'error': 'invalid_arguments', 'detail': '$: invalid field'})
        elif token == 'ask':
            data.update(finished=False, observation={'reply': 'Yes.'})
        elif token in ('ok', 'cached'):
            if not decline and (token != 'cached' or step not in self.accepted):
                self.accepted.append(step)
        return proxy.Result(data)

    def report(self):
        return dict(attempts=self.calls, logical_operations=len({json.dumps(x['body'], sort_keys=True)
                                                               for x in self.calls}),
                    store_steps=self.charged, accepted=self.accepted, agent_step=self.s.step,
                    finished=self.s.finished, pending=bool(getattr(self.s, 'delivery', None)),
                    model_requests=self.models.model_calls, gate_checks=self.checked)


def install(f, script, shared=False):
    m = f['m']
    m.time = Clock()
    s = f['basket']()
    s.binding = {'session_id': 'local', 'episode_nonce': 'test'}
    s.cart_lines['C200'] = 1
    s.msg_limit = 0
    if shared:
        s.roles.update(buy='finish', refuse='finish')
        schema = f['tool']('finish', KindType=MODE, note=dict(type='string'))['function']['parameters']
        schema['required'] = ['KindType']
        s.schemas['finish'] = schema
        s.brief.update(buy_args={}, refuse_args={})
    log = Script(f, s, script)
    f['proxy'].ProxyClient.post_verbose = log
    return s, log


def delivery(f, label, script):
    s, log = install(f, script)
    m = f['m']
    if label == 'expired at entry':
        m.time.sleep(m.TASK_SECONDS)
    if label in ('time expires after first attempt', 'small timeout after backoff'):
        m.time.sleep(m.TASK_SECONDS - 2)
    if label == 'no step at entry':
        s.max_steps = s.step
    if label == 'final refusal at step limit':
        s.max_steps = s.step + 1
    operation = 'decline' if 'decline' in label else 'order'
    if label == 'exception fallback':
        # Use the actual top-level exception handler, including finish().
        def run():
            s.act('order', {})
            raise RuntimeError('simulated error in run')
        original = m.Cairn
        try:
            s.run = run
            m.Cairn = lambda _: s
            m.agent_main({})
        finally:
            m.Cairn = original
    else:
        s.act(operation, {})
    if script and script[0] in ('refused', 'plain refusal', 'invalid', 'empty cart'):
        s.act('decline', {})
    count = len(log.calls)
    if label not in ('expired at entry', 'no step at entry'):
        s.act('decline', {})
        s.act('order', {})
        s.act('set_qty', {'sku': 'B100', 'qty': 0})
        s.km_engine().act('ask', {'words': 'Still there?'})
    out = log.report()
    errors = []

    def check(test, why):
        if not test:
            errors.append(why)

    actual = tuple(x['observed'] for x in log.calls)
    resolved = script and script[-1] in ('ok', 'cached', 'exhaustion')
    check(count == len(log.calls), 'additional action after final or unresolved delivery')
    if not resolved and len(script) == 4:
        check(1 <= len(actual) <= 4 and actual == script[:len(actual)], 'invalid recovery attempt count')
    else:
        check(actual == script, 'wrong script coverage')
    check(out['pending'] == bool(script and not resolved), 'wrong unknown-delivery state')
    check(s.finished == bool(resolved), 'finished without valid terminal reply or failed to finish')
    check(len(log.accepted) <= 1, 'duplicate acceptance')
    check(all(0 < r['timeout'] <= r['seconds_left'] and r['client_attempts'] == 1 for r in log.calls),
          'unbounded inner retry or timeout exceeds deadline')
    for i, row in enumerate(log.calls):
        next_action = i == 1 and script and script[0] in ('refused', 'plain refusal', 'invalid', 'empty cart')
        body = dict(s.binding, step=32 if next_action else 31,
                    action=dict(name='decline' if next_action else operation, args={}))
        check(row['body'] == body, 'envelope or step changed')
    if resolved:
        check(s.step == log.charged[-1], 'mismatched final step')
    return dict(case=label, errors=errors, **out)


def operations(f):
    for label, args, expected in (
        ('shared order', COMMIT, 'buy'),
        ('shared decline', DECLINE, 'refuse'),
        ('missing discriminator', {}, None),
        ('unknown discriminator', {'KindType': 'unrecognized'}, None),
        ('opaque value', {'KindType': 'B'}, None),
        ('opaque with unrelated fixed args', {'KindType': 'B', 'note': 'decline'}, None),
        ('opaque with missing purchase args', {'KindType': 'B'}, None),
        ('fixed note purchase', dict(COMMIT, note='decline'), 'buy'),
        ('same fixed args decline', DECLINE, 'refuse'),
        ('same fixed args order', COMMIT, 'buy'),
        ('nested order', {'options': COMMIT}, 'buy'),
        ('nested decline', {'options': DECLINE}, 'refuse'),
        ('contradictory discriminators', dict(COMMIT, purchase=False), None),
        ('reversed fixed order', COMMIT, 'buy'),
        ('reversed fixed decline', DECLINE, 'refuse'),
        ('misleading text', dict(COMMIT, note='no_order'), 'buy'),
        ('boolean decline', {'purchase': False}, 'refuse'),
        ('boolean order', {'purchase': True}, 'buy'),
        ('shared decline fallback', DECLINE, 'refuse'),
        ('shared order fallback', COMMIT, 'buy'),
        ('shared blocked order', COMMIT, 'blocked'),
        ('interviewer order', COMMIT, None),
        ('interviewer cart', {}, None),
        ('interviewer message', {'words': 'Still there?'}, 'ask'),
    ):
        s, log = install(f, ['ask' if expected == 'ask' else 'ok'], shared=True)
        schema = s.schemas['finish']
        if label.startswith('opaque'):
            schema['properties']['KindType'] = dict(type='string', enum=['A', 'B'])
        if label == 'opaque with unrelated fixed args':
            s.brief.update(buy_args={'KindType': 'A'}, refuse_args={'note': 'decline'})
        if label == 'opaque with missing purchase args':
            s.brief.update(refuse_args={'KindType': 'B'})
        if label == 'fixed note purchase':
            s.brief.update(refuse_args={'note': 'decline'})
        if label.startswith('same fixed'):
            s.brief.update(buy_args=DECLINE, refuse_args=DECLINE)
        if label.startswith('nested'):
            s.schemas['finish'] = dict(type='object', required=['options'], properties={'options': schema})
        if label.startswith('boolean') or label.startswith('contradictory'):
            if label.startswith('boolean'):
                schema.update(required=['purchase'], properties={})
            schema['properties']['purchase'] = dict(type='boolean')
        if label.startswith('reversed'):
            s.brief.update(buy_args=DECLINE, refuse_args=COMMIT)
        errors = []
        previous = s.buy_faults

        def guard():
            log.checked += 1
            return ['unresolved issue'] if expected == 'blocked' else previous()

        s.buy_faults = guard
        if label.startswith('interviewer'):
            op = {'order': 'finish', 'cart': 'set_qty', 'message': 'ask'}[label.split()[1]]
            s.km_engine().act(op, args)
        elif label.endswith('fallback'):
            if expected == 'refuse':
                s.cart_lines.clear()
            s.msg_limit = 0
            s.max_steps = s.step + 1
            s.finish()
        else:
            s.act('finish', args)
        if expected in ('blocked', 'buy') and not log.checked:
            errors.append('missed purchase check')
        if expected == 'refuse' and log.checked:
            errors.append('decline went through purchase check')
        sent = [r['body']['action'] for r in log.calls]
        wanted = [] if expected in (None, 'blocked') else [
            dict(name='ask' if expected == 'ask' else 'finish', args=args)]
        if sent != wanted:
            errors.append('wrong operation or arguments')
        yield dict(case=label, errors=errors, **log.report())


def main():
    _, candidate, sha, output = sys.argv
    path = Path(candidate).resolve()
    assert digest(path) == sha
    sys.argv = [sys.argv[0], str(path)]
    f = runpy.run_path(str(FIXTURE), run_name='transport_fixture')
    rows = [delivery(f, key, script) for key, script in CASES.items()]
    rows.extend(operations(f))
    assert len(rows) == len({row['case'] for row in rows}) and digest(path) == sha
    failures = [r['case'] for r in rows if r['errors']]
    report = dict(sha256=sha, checker=digest(Path(__file__)), fixture=digest(FIXTURE),
                  v3_loader=digest(Path(f['g3'].__file__)), count=len(rows), failed=failures, tests=rows)
    Path(output).write_text(json.dumps(report, indent=2) + '\n')
    print(f'{len(rows) - len(failures)}/{len(rows)} passed', failures)
    return int(bool(failures))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    raise SystemExit(main())
