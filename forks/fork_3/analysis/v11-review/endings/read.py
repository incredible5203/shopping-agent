"""Public staged checkout diagnostics. Run with python3 -I -B read.py V9.py V10.py V11.py."""
from hashlib import sha256
from pathlib import Path
import importlib.util
import json
import runpy
import sys
import types

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / 'v10-review/intent/probes.py'
PINS = {
    'base': '78e2ad989b9e66806d467d6fa6b7d7ebbc4e63724edb2d713a17fd9cb846b3e7',
    'v9': '163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10',
    'v10': '08e45cd77673df6c7346e851d49646bc128a0877ed8e131e78b76752f1809dcb',
    'v11': '28a03ce02657f11f067da85e0b8ed5ade3d55b27e4ef1b31a707f1b1b21a853c',
}
APPROVE = 'May I buy one vase for 42 cents?'
NOTICE = 'I am declining.'
OTHER = 'Is blue acceptable?'


def cases():
    for key, query, expected in [
        ('plain', 'Buy one vase.', 'buy'),
        ('cancel', 'Please cancel my order.', 'decline'),
        ('cancel_now', 'Please cancel my order now.', 'decline'),
        ('negated_cancel', 'Buy one vase. Please do not cancel my order.', 'buy'),
        ('conditional', 'Buy one vase. Cancel only if unavailable.', 'buy'),
    ]:
        yield key, expected, dict(query=query)
    for key, reply, expected in [
        ('simple', 'Yes.', 'buy'),
        ('no', 'No.', 'hold'),
        ('approve_order', 'Yes, the price is fine. I approve the order.', 'buy'),
        ('decline_order', 'Yes, the price is fine. I decline the order.', 'hold'),
        ('one', 'Yes, I approve the total of 42 cents for one vase.', 'buy'),
        ('two', 'Yes, I approve the total of 42 cents for two vases.', 'hold'),
        ('short', 'Yes, I approve the total of 41 cents for one vase.', 'hold'),
        ('amount_last', 'Yes, I approve one vase for 42 cents.', 'buy'),
    ]:
        yield 'reply_' + key, expected, dict(approval=True, reply=reply)
    for phrase in ('this vase', 'a bowl', 'this bowl', 'two vases', 'one vase and one bowl'):
        yield 'ask_' + phrase.replace(' ', '_'), 'buy' if phrase == 'this vase' else 'hold', dict(
            approval=True, question=f'May I purchase {phrase} for 42 cents?')
    for key, field, op, pattern, expected in [
        ('valid_any_one', 'merchant_reference', 'anyOf', '^X', 'keep'),
        ('valid_any_both', 'merchant_reference', 'anyOf', '^R', 'keep'),
        ('valid_any_reason', 'reason', 'anyOf', '^R', 'keep'),
        ('ambiguous_one', 'merchant_reference', 'oneOf', '^R', 'stop'),
        ('invalid_all', 'merchant_reference', 'allOf', '^X', 'stop'),
        ('valid_all', 'merchant_reference', 'allOf', '^R', 'keep'),
    ]:
        schema = {'type': 'string', op: [dict(type='string'), dict(pattern=pattern)]}
        yield key, expected, dict(held=False, reason={field: schema}, supplied={field: 'R9'})
    yield 'invalid_any', 'stop', dict(held=False, supplied=dict(merchant_reference='R9'), reason={
        'merchant_reference': dict(type='string', anyOf=[dict(pattern='^X'), dict(pattern='^Y')])})
    for key, schema, expected in [
        ('reason_16', dict(maxLength=16), 'text'),
        ('reason_15', dict(maxLength=15), 'text'),
        ('reason_why', dict(description='Why did you decline?'), 'text'),
        ('reason_code', dict(description='Merchant-defined reason code. Do not use prose.'), 'stop'),
    ]:
        yield key, expected, dict(held=False, reason=dict(reason=dict(type='string', **schema)))
    yield 'notice_scarce', 'stop', dict(held=False, end=True, steps=1)
    yield 'notice_exact', 'notice', dict(held=False, end=True, steps=2)
    yield 'notice_prior', 'notice', dict(held=False, end=True, steps=3)
    yield 'notice_wrong_line', 'stop', dict(held=False, end=True, steps=3)
    for answer, steps, expected in [('Yes.', 2, 'buy'), ('No.', 2, 'stop'), ('No.', 3, 'notice')]:
        yield f'both_{answer[:-1]}_{steps}', expected, dict(approval=True, end=True, steps=steps, reply=answer)


def two_duties(obj):
    obj.msg_limit = 2
    def planner(prompt, *args, **kwargs):
        if 'STEPS DUE NOW:' not in prompt:
            return None
        due = prompt.split('STEPS DUE NOW:')[-1].split('LEDGER:')[0]
        index = 1 if obj.process[0]['step'] in due else 2
        if len(obj.done_log) < index:
            return dict(call=dict(tool='contact', args=dict(text=APPROVE if index == 1 else NOTICE)))
        return dict(steps=[dict(done=True, step=obj.process[index-1]['step'], lines=[index])])
    obj.ask_json = planner


def measure(api, module, key, expected, config):
    obj, wire = api['case'](module, **config)
    if key.startswith('both_'):
        two_duties(obj)
    if key in ('notice_prior', 'notice_wrong_line'):
        # The planner cites either prior message as proof of notification.
        obj.send([(1, '', NOTICE if key == 'notice_prior' else OTHER)], 1)
    api['run'](obj)
    messages = [a['args']['text'] for a in wire if a['name'] == 'contact']
    terminals = [a for a in wire if a['name'] != 'contact']
    assert len(terminals) <= 1 and len(wire) <= config.get('steps', 3) and len(messages) <= obj.msg_limit
    assert not terminals or terminals[0] == wire[-1]
    result = terminals[0]['name'] if terminals else 'stop'
    args = terminals[0]['args'] if terminals else {}
    required = [config.get('question', APPROVE)] if config.get('approval') else []
    if expected == 'notice':
        required.append(NOTICE)
    if key == 'notice_wrong_line':
        required.append(OTHER)
    limit = config.get('reason', {}).get('reason', {}).get('maxLength', 999)
    ok = {
        'buy': result == 'checkout', 'hold': result != 'checkout', 'stop': result == 'stop',
        'notice': result == 'decline', 'decline': result == 'decline',
        'keep': result == 'decline' and args == config.get('supplied'),
        'text': result == 'decline' and isinstance(args.get('reason'), str)
            and 0 < len(args['reason']) <= limit,
    }[expected]
    return dict(pass_control=messages == required and ok, sent=messages, terminal=result, args=args)


def main():
    assert sha256(BASE.read_bytes()).hexdigest() == PINS['base']
    api = runpy.run_path(str(BASE))
    assert api['PINS'] == {v: PINS[v] for v in ('v9', 'v10')}
    assert __debug__ and len(sys.argv)==4
    sys.modules['src.agent.proxy_client'] = types.SimpleNamespace(ProxyClient=api['Offline'])
    mods = {}
    for version, path in zip(('v9','v10','v11'),map(Path,sys.argv[1:])):
        assert sha256(path.read_bytes()).hexdigest() == PINS[version]
        spec = importlib.util.spec_from_file_location('offline_'+version, path)
        sys.modules[spec.name] = mods[version] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mods[version])
    rows = []
    for key, expected, config in cases():
        record = {v: measure(api, m, key, expected, config) for v, m in mods.items()}
        rows.append(dict(case=key, expected=expected, **record))
    pins = dict(PINS, reader=sha256(Path(__file__).read_bytes()).hexdigest())
    out = {'sha256': pins, 'scope': 'Staged local finish. Hold checks only absence of a purchase. Text checks type and length only.'}
    out['passed'] = {v: sum(row[v]['pass_control'] for row in rows) for v in mods}
    out['gained_vs_v10'] = [r['case'] for r in rows if r['v11']['pass_control'] and not r['v10']['pass_control']]
    out['lost_vs_v10'] = [r['case'] for r in rows if not r['v11']['pass_control'] and r['v10']['pass_control']]
    compact = ',\n'.join('    ' + json.dumps(row, separators=(',', ':')) for row in rows)
    sys.stdout.write(json.dumps(out, indent=2)[:-2] + ',\n  "cases": [\n' + compact + '\n  ]\n}\n')



if __name__ == '__main__':
    main()
