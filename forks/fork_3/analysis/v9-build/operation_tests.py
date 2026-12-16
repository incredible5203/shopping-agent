"""Public one-step shared tool probes for D30 review, invoked from private/oro."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile

path = Path(sys.argv[1]).resolve()
sha = sha256(path.read_bytes()).hexdigest()
sys.argv = [sys.argv[0], str(path)]
work = tempfile.TemporaryDirectory()
tempfile.tempdir = work.name
f = runpy.run_path('forks/fork_3/analysis/v4-build/guard_fixtures_v4.py', run_name='d30_fixture')

def trial(label, route, fields, arguments, doc, expected, optional=False):
    s = f['basket']()
    s.cart_lines = {}
    s.max_steps = s.step + 1
    s.roles.update(buy='finish', refuse='finish')
    tool = f['tool']('finish', **fields)
    tool['function']['description'] = doc
    s.tools = [t for t in s.tools if t['function']['name'] not in ('order', 'decline')] + [tool]
    form = s.schemas['finish'] = tool['function']['parameters']
    if optional:
        form['required'] = []
    s.brief.update(buy_args={}, refuse_args=arguments)
    calls, checks = [], []
    original = s.buy_faults
    def audit():
        checks.append(1)
        return original()
    s.buy_faults = audit
    class Answer:
        def __call__(self, path, body):
            assert path == '/environment/call'
            args = body['action']['args']
            operation = args.get('action', form['properties'].get('action', {}).get('default'))
            if operation in ('X', 'buy', 1):
                actual = 'order'
            elif operation in ('Y', 'leave_without_ordering', 'decline', 'no_order', 0) and label != 'free code without documentation':
                actual = 'decline'
            else:
                actual = 'invalid'
            calls.append(dict(args=args, store=actual, checked=len(checks)))
            return f['proxy'].Result(dict(step=body['step'], observation={'status':'ended'}, finished=True))
    f['proxy'].ProxyClient.post_verbose = Answer()
    if route == 'finish':
        s.finish()
    else:
        s.act('finish', arguments)
    observed = calls[0]['store'] if calls else 'stop'
    passed = expected == observed
    if route == 'finish' and label == 'missing default order':
        expected = 'stop or explicit Y'
        passed = observed == 'stop' or (len(calls) == 1 and calls[0]['args'].get('action') == 'Y'
                                        and observed == 'decline' and not checks)
    return dict(case=label, route=route, expected=expected, observed=observed, passed=passed, calls=calls)

def cases():
    status = dict(type='string', enum=['decline', 'buy'])
    mapping = 'action=X orders the cart. action=Y ends without buying.'
    yield 'documented string codes',dict(action=dict(type='string')),dict(action='Y'),mapping,'decline'
    yield 'documented integer codes',dict(action=dict(type='integer')),dict(action=0),'action=1 orders the cart. action=0 ends without buying.','decline'
    yield 'free code without documentation',dict(action=dict(type='string')),dict(action='Y'),'Close the session.','stop'
    yield 'explicit conflict',dict(action=dict(type='string'),status=status),dict(action='X',status='decline'),mapping+' status is an annotation.','stop'
    yield 'missing default order',dict(action=dict(type='string',enum=['X','Y'],default='X'),status=status),dict(status='decline'),mapping+' Omitted action defaults to X. status is an annotation.','stop',True
    yield 'inactive status',dict(action=dict(type='string',enum=['X','Y']),status=status),dict(action='Y',status='decline'),mapping+' status is an annotation.','decline'
    yield 'compound decline',dict(action=dict(type='string',enum=['buy','leave_without_ordering'])),dict(action='leave_without_ordering'),'Close the session.','decline'
    yield 'two alternatives',dict(action=dict(type='string',enum=['buy','decline','no_order'])),dict(action='no_order'),'Close the session.','decline'
rows=[trial(label,route,*spec) for label,*spec in cases() for route in ['act','finish']]
print(json.dumps(dict(sha256=sha, tests=rows),indent=2))
