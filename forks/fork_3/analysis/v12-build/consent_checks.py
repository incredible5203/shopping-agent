"""Public neighboring controls on an isolated checkout. No inference or external store."""
from hashlib import sha256
from pathlib import Path
import importlib.util
import json
import runpy
import sys
import types

ROOT = Path(__file__).resolve().parent.parent
READER = ROOT / 'v11-review/endings/read.py'


def run(path, pin):
    assert __debug__ and sha256(path.read_bytes()).hexdigest() == pin
    reader = runpy.run_path(str(READER))
    assert sha256(reader['BASE'].read_bytes()).hexdigest() == reader['PINS']['base']
    api = runpy.run_path(str(reader['BASE']))
    sys.modules['src.agent.proxy_client'] = types.SimpleNamespace(ProxyClient=api['Offline'])
    spec = importlib.util.spec_from_file_location('offline_checkout', path)
    sys.modules[spec.name] = m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    checks = {}

    def record(label, wire, expected):
        events = [a['name'] for a in wire]
        checks[label] = dict(expected=expected, sent=wire, passed=events == expected)

    for label, item, yes in [
        ('order', 'this order', True), ('match', 'this blue vase', True),
        ('variant', 'this red vase', False), ('another', 'this bowl', False),
        ('choice', 'one vase or one bowl', False), ('repeated', 'one vase and one vase', False),
        ('added', 'one vase plus a bowl', False), ('diff_count', 'two vases', False),
    ]:
        for side in ('question', 'answer'):
            changes = dict(question=f'May I purchase {item} for 42 cents?') if side == 'question' else dict(
                reply=f'Yes, I approve {item} for 42 cents.')
            c, wire = api['case'](m, approval=True, **changes)
            c.rows['VS-823'].update(properties=dict(color='blue'))
            api['run'](c)
            record(side + '_' + label, wire, ['contact', 'checkout' if yes else 'decline'])

    for label, reply, yes in [
        ('order_now', 'Yes, please submit that order now.', True),
        ('normal', 'Yes, I authorize this purchase.', True),
        ('negated_cancel', 'Yes, please do not cancel the order.', True),
        ('cancellation', 'Please cancel my order now.', False),
        ('unproven', 'Yes, if the vase is glazed. My budget is 43 US cents.', False),
        ('conflict', 'Yes, if the vase is blue or red. My budget is 43 US cents.', False),
        ('price_only', 'Yes, the price is fine. I reject the purchase.', False),
        ('cap_mismatch', 'Yes, I approve one vase for 41 cents. My budget is 43 US cents.', False),
        ('cap_match', 'Yes, I approve one vase for 42 cents. My budget is 43 US cents.', True),
    ]:
        c, wire = api['case'](m, approval=True, reply=reply)
        c.rows['VS-823'].update(properties=dict(color='blue'))
        c.budget = 43
        c.brief.update(budget_unit='US cents', budget_scope='total')
        api['run'](c)
        record(label, wire, ['contact', 'checkout' if yes else 'decline'])

    for change in (False, True):
        c, wire = api['case'](m, approval=True)
        c.rows['VS-823'].update(properties=dict(color='blue'))
        c.gate('order')
        c.rows['VS-823']['properties']['color'] = 'red' if change else 'blue'
        c.act('checkout', {})
        record('same_price_' + ('changed' if change else 'same'), wire, ['contact'] + ([] if change else ['checkout']))

    for flag in ('clipped', 'failed', 'truncated'):
        c, wire = api['case'](m, approval=True)
        store = m._env.post_verbose
        def post(path, payload):
            result = store(path, payload)
            if payload['action']['name'] == 'contact':
                result.data['observation'][flag] = True
            return result
        m._env.post_verbose = post
        api['run'](c)
        record(flag, wire, ['contact', 'decline'])

    for name, note, deliver in [
        ('notice', 'I am declining.', True), ('irrelevant', 'Is the vase blue?', False),
        ('conditional_notice', 'If the vase is red, I am declining.', False),
        ('question_notice', 'Should I decline the request?', False),
    ]:
        c, wire = api['case'](m, held=False, end=True, steps=3)
        c.send([(1, '', note)], 1)
        api['run'](c)
        record(name, wire, ['contact'] + (['decline'] if deliver else []))

    for equiv in (True, False):
        # Both branches accept the original code. Their documented effects must agree.
        choices = [dict(type='string', enum=['D'], description='D means ' + action + '.')
                   for action in ('decline', 'decline' if equiv else 'buy')]
        c, wire = api['case'](m, held=False, reason={'action': dict(type='string', enum=['D'], anyOf=choices)})
        c.act('decline', dict(action='D'))
        record('branch_' + ('same' if equiv else 'conflict'), wire, ['decline'] if equiv else [])
    assert sha256(path.read_bytes()).hexdigest() == pin
    return dict(sha256=pin, checks=checks, failed=[k for k, v in checks.items() if not v['passed']])


if __name__ == '__main__':
    data = run(Path(sys.argv[1]), sys.argv[2])
    print(json.dumps(data, sort_keys=True))
    sys.exit(int(bool(data['failed'])))
