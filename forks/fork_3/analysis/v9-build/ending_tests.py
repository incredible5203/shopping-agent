"""Forward checks for shared terminal tools, using the public v4 scripted store.

Run python3 -I -B ending_tests.py CANDIDATE.py SHA256 OUTPUT.json.
The historical probes retain their original definitions and their original verdicts.
"""
import hashlib
import json
from pathlib import Path
import runpy
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / 'v8-recovery-rca/public_modes.py'
CASES = ('different_buy', 'optional', 'two_buys', 'documented_codes', 'inverse_boolean')


def controls():
    mode = dict(type='string', enum=['decline', 'buy'])
    flag = dict(type='boolean')
    code = dict(type='string', enum=['P', 'Q'])
    desc = 'action=P orders the cart. action=Q ends without buying.'
    yes, no = dict(action='P'), dict(action='Q')
    for route in ('act', 'finish'):
        yield 'swapped codes', route, dict(action=code), no, 'decline', dict(doc=desc, blocks=(no, yes))
        yield 'opaque codes', route, dict(action=code), no, 'block', dict(blocks=(yes, no))
        yield 'unrelated field', route, dict(action=code), no, 'block', dict(doc=desc.replace('action=', 'sample='), blocks=(yes, no))
        yield 'contradictory mapping', route, dict(action=code), no, 'block', dict(doc=desc+' action=Q orders the cart.', blocks=(yes, no))
        yield 'optional explicit decline', route, dict(action=mode), dict(action='decline'), 'decline', dict(optional=True)
        yield 'no inference by elimination', route, dict(action=code), no, 'block', dict(doc='action=P orders the cart.', blocks=(yes, no))
        for buying in (True, False):
            a = dict(choice=dict(decline=False, units=2))
            b = dict(choice=dict(decline=True, units=0))
            fields = dict(decline=flag, units=dict(type='integer'))
            nested = dict(type='object', properties=fields, required=list(fields), additionalProperties=False)
            yield 'nested swapped ' + str(buying), route, dict(choice=nested), a if buying else b, 'order' if buying else 'decline', dict(blocks=(b, a))
            yield 'inverse ' + str(buying), route, dict(decline=flag), dict(decline=not buying), 'order' if buying else 'decline', {}
    yield 'missing optional mode', 'act', dict(action=mode), {}, 'block', dict(optional=True)
    yield 'conflicting polarity', 'act', dict(action=mode, purchase=flag), dict(action='decline', purchase=True), 'block', {}
    yield 'missing sibling', 'act', dict(action=mode, units=dict(type='integer')), dict(action='decline'), 'block', {}
    yield 'incorrect type', 'act', dict(decline=flag), dict(decline=1), 'block', {}
    yield 'coercible sibling', 'act', dict(action=mode, units=dict(type='integer')), dict(action='decline', units='3'), 'block', {}
    yield 'undeclared key', 'act', dict(action=mode), dict(action='decline', extra=True), 'block', {}
    yield 'purchase gate', 'act', dict(decline=flag), dict(decline=False), 'veto', {}
    yield 'pending procedure', 'act', dict(decline=flag), dict(decline=False), 'veto', dict(duty=True)
    yield 'two purchases', 'act', dict(action=dict(type='string', enum=['order', 'buy', 'decline'])), dict(action='order'), 'order', {}
    yield 'typed numeric mapping', 'act', dict(action=dict(type='integer', enum=[1, 0])), dict(action=0), 'decline', dict(doc='action=0 ends without buying.')
    yield 'unknown buy alternative', 'finish', dict(action=dict(type='string', enum=['decline', 'continue'])), dict(action='decline'), 'decline', dict(holding=True)
    numeric = dict(type='integer', enum=[0, 1], default=1)
    yield 'ungrounded numeric', 'act', dict(purchase=numeric), dict(purchase=1), 'block', {}
    yield 'no default operation', 'finish', dict(purchase=numeric), {}, 'block', dict(optional=True, holding=True)
    yield 'conflicting flags', 'act', dict(decline=flag, buy=flag), dict(decline=False, buy=False), 'block', {}
    yield 'contradictory boolean mapping', 'act', dict(decline=flag), dict(decline=True), 'block', dict(doc='decline=true orders the cart.')
    yield 'opaque plus flag', 'act', dict(action=code, decline=flag), dict(action='P', decline=True), 'block', {}
    yield 'unrelated reason', 'act', dict(action=code, reason=mode), dict(reason='decline'), 'block', dict(optional=True)
    yield 'untyped ambiguous code', 'act', dict(action=dict(enum=[0, '0'])), dict(action=0), 'block', dict(doc='action=0 ends without buying.')
    for answer, expected in [('YES', 'order'), ('NO', 'decline')]:
        yield 'explicit '+answer, 'act', dict(purchase=dict(type='string', enum=['NO', 'YES'])), dict(purchase=answer), expected, {}


def check(f, label, route, fields, target, expected, config):
    s = f['basket']()
    step = s.step
    s.max_steps = step + 1
    s.cart_lines = {'B100': 1, 'C200': 1} if expected in ('order', 'veto') or config.get('holding') else {}
    s.roles.update(buy='finish', refuse='finish')
    tool = f['tool']('finish', **fields)
    tool['function']['description'] = config.get('doc', 'Close the session.')
    s.tools = [t for t in s.tools if t['function']['name'] not in ('order', 'decline')] + [tool]
    schema = s.schemas['finish'] = tool['function']['parameters']
    if config.get('optional'):
        schema['required'] = []
    s.brief.update(zip(('buy_args', 'refuse_args'), config.get('blocks', ({}, {}))))
    if config.get('duty'):
        s.process = [dict(when='order', messages=0, step='Read the return policy before buying.')]
    elif expected == 'veto':
        s.budget = 1
    calls, checks, errors = [], [], []
    original = s.buy_faults

    def watch():
        faults = original()
        checks.append(faults)
        return faults

    class Store:
        def __call__(self, path, body):
            assert path == '/environment/call' and body['step'] == step + 1
            calls.append(dict(action=body['action'], checks_before=len(checks)))
            return f['proxy'].Result(dict(step=step+1, observation={'status': 'ended'}, finished=True))

    f['proxy'].ProxyClient.post_verbose = Store()
    s.buy_faults = watch
    if route == 'finish':
        s.finish()
    else:
        s.act('finish', target)
    send = expected in ('order', 'decline')
    desired = [dict(name='finish', args=target)] if send else []
    if json.dumps([c['action'] for c in calls], sort_keys=True) != json.dumps(desired, sort_keys=True):
        errors.append('wrong dispatch')
    if s.finished != send or s.step != step + int(send):
        errors.append('wrong completion or step')
    if expected == 'order' and not (calls and calls[0]['checks_before']):
        errors.append('unchecked order')
    if expected == 'veto' and not checks:
        errors.append('missing checkout validation')
    if expected == 'decline' and checks:
        errors.append('decline routed through checkout')
    return dict(case=label+'/'+route, expected=expected, calls=calls, checks=checks, errors=errors)


def main():
    _, source, sha, output = sys.argv
    path = Path(source).resolve()
    public = runpy.run_path(str(PUBLIC))
    digest = public['digest']
    assert digest(path) == sha
    sys.argv = [sys.argv[0], str(path)]
    f = runpy.run_path(str(public['FIXTURE']), run_name='forward_fixture')
    lines = path.read_text().splitlines()
    rows = []
    for case in CASES:
        for route in ('finish', 'act'):
            row = public['probe'](f, lines, case, route)
            ok = row['outcome'] == 'decline' and row['finished'] and row['steps_used'] == 1 and not row['buy_checks']
            rows.append(dict(row, case=case+'/'+route, errors=[] if ok else ['missing clean decline']))
    rows.extend(check(f, *spec) for spec in controls())
    assert len(rows) == len({row['case'] for row in rows}) and digest(path) == sha
    failed = [x['case'] for x in rows if x['errors']]
    report = dict(sha256=sha, checker=digest(Path(__file__)), public=digest(PUBLIC),
                  fixture=digest(public['FIXTURE']), loader=digest(public['LOADER']),
                  count=len(rows), failed=failed, tests=rows)
    Path(output).write_text(json.dumps(report, indent=2)+'\n')
    print(f'{len(rows)-len(failed)}/{len(rows)} passed', failed)
    return int(bool(failed))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        raise SystemExit(main())
