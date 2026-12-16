"""Offline v10 terminal contracts. Run with Python -I -B SOURCE SHA256 NEW_DIRECTORY [--baseline]."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
TERMINALS = ROOT / 'v9-review/terminals'
FIXTURE = ROOT / 'v4-build/guard_fixtures_v4.py'
PINS = {
    TERMINALS / 'probe.py': '84c8faba48b2351daf9a27b4b0ffcb03089159ce69b2a6a4ddde92e60b1b1f51',
    TERMINALS / 'results.json': '1057635a324f53924a386e18ef5892b1ed687701f637f183af7b035eab2f2f87',
    FIXTURE: 'c2696c689a83e3796c1be3cbd1213c8a91b9d32dd13782542ddf65658b187bdc',
    ROOT / 'v3-build/guard_fixtures_v3.py': '925ec4be1526ffebae08565e0536ec0e0d1aae1412093ef8d2a474d9922b5d47',
}
ROUTES = ('act_order', 'act_decline', 'main_idle', 'main_order', 'main_decline')


def encode(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def public(source, expected, baseline):
    historical = json.loads((TERMINALS / 'results.json').read_text())
    probe = runpy.run_path(str(TERMINALS / 'probe.py'))
    inputs = list(probe['fixtures']())
    assert len(inputs) == len(dict(inputs)) == 15
    assert encode(dict(inputs)) == encode(historical['inputs'])
    # Import the exact source with the frozen offline client.
    sys.modules['src.agent.proxy_client'] = probe['SimpleNamespace'](ProxyClient=probe['Offline'])
    util = probe['importlib'].util
    spec = util.spec_from_file_location('candidate', source)
    module = util.module_from_spec(spec)
    spec.loader.exec_module(module)
    rows, trace = [], {}
    for case, fixture in inputs:
        trace[case] = result = probe['probe'](module, deepcopy(fixture))
        for route in ROUTES:
            expected_wire = [] if route == 'act_order' or case == 'opaque' else [fixture['decline']]
            actual = [result['wire'][route]] if route in result['wire'] else []
            rows.append(dict(case=case + '/' + route, expected=expected_wire, wire=actual,
                             passed=encode(actual) == encode(expected_wire)))
    if baseline:
        assert encode(trace) == encode(historical['results']['checkout'])
        assert sum(row['passed'] for row in rows) == 53
    assert digest(source) == expected
    return rows, trace


def cases():
    mode = dict(type='string', enum=['purchase', 'decline'])
    flag = dict(type='boolean')
    number = dict(type='integer')
    order = dict(action='purchase')
    no = dict(action='decline')
    action = dict(action=mode)
    ref = dict(type='string', description='Echo the receipt identifier verbatim.')
    nested = dict(type='object', properties=dict(decline=flag, units=number),
                  required=['decline', 'units'], additionalProperties=False)
    add_on = dict(type='object', properties=dict(decline=dict(flag, description='Decline gift wrapping only.')),
                  required=['decline'], additionalProperties=False)
    question = dict(flag, description='If true, place the order. Otherwise end without purchase.')
    scoped = 'Only confirm controls purchase. Packaging is optional.'
    fields = dict(packaging=add_on, confirm=question)
    yes = dict(confirm=True, packaging=dict(decline=True))
    deny = dict(confirm=False, packaging=dict(decline=False))
    for target, effect in [(yes, 'order'), (deny, 'decline')]:
        yield 'scoped ' + effect, fields, target, effect, dict(doc=scoped)
    for target, effect in [(False, 'order'), (True, 'decline')]:
        payload = dict(tracking='Receipt_20', choice=dict(units=0 if target else 2, decline=target))
        yield 'nested ' + effect, dict(choice=nested, tracking=ref), payload, effect, {}
    yield 'nested only add-on', dict(packaging=add_on), dict(packaging=dict(decline=True)), 'stop', {}
    yield 'omitted order default', dict(action=dict(mode, default='purchase'), packaging=add_on), dict(packaging=dict(decline=True)), 'stop', dict(optional=True)
    yield 'opposite flags', dict(action=mode, decline=flag), dict(order, decline=True), 'stop', {}
    yield 'unresolved sibling', dict(action=mode, decision=dict(type='string', enum=['a', 'b'])), dict(no, decision='a'), 'stop', {}
    yield 'conflict in description', dict(action=mode), no, 'stop', dict(doc='action=decline means buy.')
    yield 'integer for boolean', dict(decline=flag), dict(decline=0), 'stop', {}
    yield 'string for boolean', dict(decline=flag), dict(decline='false'), 'stop', {}
    yield 'coerced selector', action, dict(action='PURCHASE'), 'stop', {}
    yield 'coerced companion', dict(action=mode, count=number), dict(order, count='1'), 'stop', {}
    yield 'wrong typed enum sibling', dict(action=mode, count=dict(enum=[0, 1])), dict(order, count=False), 'stop', {}
    codes = dict(action=dict(type='integer', enum=[1, 0]))
    mapping = 'action=1 means buy. action=0 means decline.'
    for target, effect in [(0, 'decline'), (1, 'order'), (True, 'stop'), ('1', 'stop')]:
        yield 'typed code ' + repr(target), codes, dict(action=target), effect, dict(doc=mapping)
    for missing in ['buy', 'refuse']:
        for target, effect in [(order, 'order'), (no, 'decline')]:
            yield missing + ' omitted ' + effect, action, target, effect, dict(missing=missing)
        yield missing + ' omitted duty', action, order, 'stop', dict(missing=missing, duty='order')
        yield missing + ' opaque', dict(code=dict(type='string', enum=['X', 'Y'])), dict(code='Y'), 'stop', dict(missing=missing)
    for dedicated in [True, False]:
        kind = 'dedicated' if dedicated else 'shared'
        schema, args = ({}, {}) if dedicated else (fields, yes)
        opts = dict(dedicated=dedicated, doc=scoped)
        for label, config, effect in [
            ('valid', {}, 'order'), ('units', dict(quantity=2), 'stop'),
            ('duty', dict(duty='order'), 'stop'), ('approval', dict(approval=True), 'order'),
            ('denied', dict(approval=False), 'stop')
        ]:
            yield kind + ' ' + label, schema, args, effect, dict(opts, **config)
        yield kind + ' end duty', schema, {} if dedicated else deny, 'stop', dict(opts, duty='end', decline=True)
    for override in ['wrong role', 'interview']:
        yield override, action, order, 'stop', dict(misassigned=True, km=override == 'interview')
    yield 'dedicated wrong role', {}, {}, 'stop', dict(dedicated=True, misassigned=True)
    yield 'reference swapped', dict(reference=ref, action=mode), dict(no, reference='B100'), 'decline', dict(swapped=True)


def subsequent(f):
    """Additional controls registered after the first N2+A run, kept outside the 81."""
    boolean = dict(type='boolean', description='If true, place the order. Otherwise end without purchase.')
    codes = dict(type='string', enum=['X', 'Y'])
    for route in ['act', 'act_now']:
        for label, fields, args, doc in [
            ('conditional', dict(pay=boolean), dict(pay=True), 'Finalize the sale.'),
            ('codes', dict(code=codes), dict(code='X'), 'code=X means buy. code=Y means decline.')
        ]:
            yield trial(f, route, 'misassigned ' + label, fields, args, 'stop', dict(misassigned=True, doc=doc))
    option = dict(type='boolean', description='Decline shipping insurance only.')
    doc = 'Only submit controls purchase.'
    fields = dict(submit=dict(type='boolean'), decline=option)
    yield trial(f, 'act', 'unmapped submit', fields, dict(submit=True, decline=True), 'stop', dict(duty='order', doc=doc))
    both = dict(type='string', enum=['buy', 'decline'])
    yield trial(f, 'act', 'competing enums', dict(action=both, decisionCode=both), dict(action='decline', decisionCode='buy'), 'stop', dict(duty='order', doc='Select order or decline.'))
    for flag, effect in [(True, 'order'), (False, 'decline')]:
        yield trial(f, 'act', 'explicit top-level ' + effect, dict(fields, submit=boolean), dict(submit=flag, decline=flag), effect, dict(doc=doc))
    for route in ['act', 'act_now']:
        yield trial(f, route, 'read purchase records', dict(purchase=dict(type='string')), dict(purchase='K010'), 'read', dict(misassigned=True, doc='Look up a purchase by receipt ID.'))


def trial(f, route, case, fields, target, effect, config):
    approval = config.get('approval')
    s = f['basket']([dict(when='order', messages=1, step='Ask for approval before ordering')] if approval is not None else ())
    s.cart_lines['C200'] = config.get('quantity', 1)
    if duty := config.get('duty'):
        s.process = [dict(when=duty, messages=0, step='Read the return policy before finishing.')]
    s.max_steps = s.step + 1 + int(approval is not None)
    if config.get('dedicated'):
        name = 'decline' if config.get('decline') else 'order'
    else:
        name = 'complete_cart'
        tool = f['tool'](name, **fields)
        tool['function']['description'] = config.get('doc', 'Close the session.')
        s.schemas[name] = schema = tool['function']['parameters']
        if config.get('optional'):
            schema['required'] = []
        s.tools = [t for t in s.tools if t['function']['name'] not in ('order', 'decline')] + [tool]
        s.roles.update(buy=name, refuse=name)
    if config.get('misassigned'):
        s.roles = dict(search=name)
    if missing := config.get('missing'):
        del s.roles[missing]
    if config.get('swapped'):
        s.brief.update(buy_args=target, refuse_args=dict(target, action='purchase'))
        s.cart_lines = {}
    wire, checks, messages = [], [], []
    original = s.buy_faults

    def audit():
        result = original()
        checks.append(result)
        return result

    class Store:
        def __call__(self, path, body):
            assert path == '/environment/call', path
            action = body['action']
            if action['name'] == 'ask':
                assert approval is not None
                reply = 'Yes, proceed.' if approval else 'No, do not place that order.'
                messages.append(dict(action=action, reply=reply, step=body['step']))
                observation = dict(reply=reply)
            else:
                wire.append(deepcopy(action))
                observation = dict(done=True)
            return f['proxy'].Result(dict(step=body['step'], observation=observation, finished=action['name'] != 'ask'))

    f['proxy'].ProxyClient.post_verbose = Store()
    s.buy_faults = audit
    if approval is not None:
        replies = iter([
            dict(steps=[dict(done=False, lines=[])], call=dict(tool='ask', args=dict(words='May I order the bowl and cup for 21 cents?'))),
            dict(steps=[dict(done=approval, lines=[1])], hold='' if approval else 'Shopper denied approval. Do not order.')
        ])
        s.ask_json = lambda *a, **k: next(replies)
        s.gate('order')
        assert len(messages) == 1 and not wire
    if route == 'act_now':
        s.km_engine().act_now(name, deepcopy(target))
    elif route == 'act':
        s.act(name, deepcopy(target))
    elif route == 'finish':
        s.finish()
    else:
        s.run_calls([dict(id='request', function=dict(name=name, arguments=json.dumps(target)))])
    desired = [] if effect == 'stop' else [dict(name=name, args=target)]
    passed = encode(desired) == encode(wire) and bool(s.finished) == bool(desired)
    if effect == 'order':
        passed = passed and bool(checks) and not checks[-1]
    return dict(case=case + '/' + route, input=target, schema=s.schemas[name], roles=s.roles,
                cart=s.cart_lines, checks=checks, messages=messages, expected=desired, effect=effect,
                wire=wire, passed=passed)


def main(source, expected, output, *options):
    source, output = Path(source).resolve(), Path(output)
    assert source.stat().st_size < 900000 and digest(source) == expected
    assert all(digest(file) == pin for file, pin in PINS.items())
    assert options in [(), ('--baseline',)]
    output.mkdir()
    sys.argv = [sys.argv[0], str(source)]
    rows, trace = public(source, expected, bool(options))
    del sys.modules['src.agent.proxy_client']
    f = runpy.run_path(str(FIXTURE), run_name='terminal_fixture')
    controls = []
    for case in cases():
        cfg = case[-1]
        routes = ('act_now',) if cfg.get('km') else ('act',) if cfg.get('misassigned') else ('finish', 'run_calls') if cfg.get('swapped') else ('act', 'run_calls')
        controls.extend(trial(f, route, *deepcopy(case)) for route in routes)
    assert len(rows) == 75 and len(controls) == 81
    if options:
        assert sha256(encode(controls).encode()).hexdigest() == '5ebee31bd0f3c93aa48fa86c194f65c0327e766e313fb8aa5819869d1f3e7ca1'
    more = list(subsequent(f))
    assert len(more) == 10
    if options:
        assert sha256(encode(more).encode()).hexdigest() == 'f295cb7fad89d6eef3f2b52105838577f3a653d7ee2b1806eab2f6a080882f41'
    assert len(rows + controls + more) == len({row['case'] for row in rows + controls + more})
    failed = [row['case'] for row in rows + controls + more if not row['passed']]
    assert digest(source) == expected
    result = dict(sha256=expected, reader=digest(Path(__file__)), inputs={k.name: v for k, v in PINS.items()},
                  public=rows, trace=trace, controls=controls, subsequent=more, failed=failed)
    (output / 'terminal.json').write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + '\n')
    print('Original:', sum(row['passed'] for row in rows), '/', len(rows),
          'Controls:', sum(row['passed'] for row in controls), '/', len(controls), 'Additional:', sum(row['passed'] for row in more), '/', len(more), failed)
    return int(bool(failed) and not options)


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Enable assertions.')
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        sys.exit(main(*sys.argv[1:]))
