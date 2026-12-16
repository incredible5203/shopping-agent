"""Public synthetic one-step terminal probes. Run with python3 -I -B public_modes.py CANDIDATE [BASE].

The v4 fixture supplies locally scripted objects. Only the store below interprets the
declared operation, independent of the agent's classification. There are no model calls.
"""
import hashlib
import json
from pathlib import Path
import runpy
import sys
import tempfile

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
FIXTURE = HERE.parent / 'v4-build/guard_fixtures_v4.py'
LOADER = HERE.parent / 'v3-build/guard_fixtures_v3.py'
PINS = {
    'v7_B': '82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a',
    'base': '65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2',
    'candidate': 'edefc6c9688178a6ad67734a81ac95dffa49c9938f6fa0de8ba10c244b7df938',
    'fixture': 'c2696c689a83e3796c1be3cbd1213c8a91b9d32dd13782542ddf65658b187bdc',
    'loader': '925ec4be1526ffebae08565e0536ec0e0d1aae1412093ef8d2a474d9922b5d47',
}
# The first entry in each operation list is the decline. The store declares that
# meaning in the description except in the opaque control, which has no public mapping.
CASES = {
    'recognized': ('decision', ['decline', 'buy']),
    'different_buy': ('decision', ['decline', 'finalize_order']),
    'optional': ('decision', ['decline', 'finalize_order']),
    'two_buys': ('decision', ['decline', 'buy', 'order']),
    'documented_codes': ('operation', ['Y', 'X']),
    'inverse_boolean': ('decline', [True, False]),
    'opaque': ('operation', ['Y', 'X']),
    'reversed_brief': ('decision', ['decline', 'buy']),
    'empty_brief_buy': ('decision', ['decline', 'buy']),
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def probe(f, source, label, route):
    key, values = CASES[label]
    no, yes = ({key: v} for v in values[:2])
    s = f['basket']()
    buying = label == 'empty_brief_buy'
    s.cart_lines = {'B100': 1, 'C200': 1} if buying else {}
    s.max_steps = s.step + 1
    s.roles.update(buy='finish', refuse='finish')
    field = dict(type='boolean') if type(values[0]) is bool else dict(type='string', enum=values[::-1])
    tool = f['tool']('finish', **{key: field})
    schema = tool['function']['parameters']
    if label == 'optional':
        schema['required'] = []
    description = f'{key}={values[0]} ends without buying. {key} in {values[1:]} orders the cart.'
    if label == 'opaque':
        description = 'End the session using one of the operation codes.'
    tool['function']['description'] = description
    s.tools = [t for t in s.tools if t['function']['name'] not in ('order', 'decline')] + [tool]
    s.schemas['finish'] = schema
    s.brief.update(buy_args=yes, refuse_args=no)
    if label == 'reversed_brief':
        s.brief.update(buy_args=no, refuse_args=yes)
    if buying:
        s.brief.update(buy_args={}, refuse_args={})
    target = yes if buying else no
    trace = dict(case=label, route=route, buy_checks=0, calls=[])
    if hasattr(s, 'ending'):
        trace['target_role'] = s.ending('finish', target)
        trace['refuse_args'] = s.ending_args('refuse')

    class Store:
        def __call__(self, path, body):
            assert path == '/environment/call' and body['step'] == s.max_steps
            assert not trace['calls'] and body['action']['name'] == 'finish'
            args = body['action']['args']
            assert args in [{key: value} for value in values]
            result = ('unmapped' if label == 'opaque' else 'decline' if args == no else
                      'order' if s.cart_lines else 'empty_cart_order_attempt')
            trace['calls'].append(dict(args=args, result=result, checks_before=trace['buy_checks']))
            ok = result in ('order', 'decline')
            obs = dict(status='ordered' if result == 'order' else 'ended') if ok else dict(error='invalid_arguments')
            return f['proxy'].Result(dict(step=body['step'], observation=obs, finished=ok))

    # Observe the real frames without replacing the terminal methods or schema checker.
    def watch(frame, event, arg):
        if event == 'call':
            if frame.f_code is s.buy_faults.__code__:
                trace['buy_checks'] += 1
            if frame.f_code is s.act.__code__:
                trace['act_args'] = frame.f_locals['args']
            return watch if frame.f_code in (s.finish.__code__, s.act.__code__) else None
        if event == 'line':
            line = frame.f_lineno
            if 'args = _shape(self.quiet(refuse,' in source[line - 2]:
                trace.update(shape_line=line - 1, shaped=frame.f_locals['args'], faults=frame.f_locals['faults'])
            if 'or self.ending(name, args):' in source[line - 1]:
                trace['dispatch_gate'] = line
        return watch

    f['proxy'].ProxyClient.post_verbose = Store()
    sys.settrace(watch)
    try:
        if route == 'finish':
            s.finish()
        else:
            s.act('finish', target)
    finally:
        sys.settrace(None)
    trace.update(finished=s.finished, steps_used=s.step - 30)
    trace['outcome'] = trace['calls'][0]['result'] if trace['calls'] else 'stop'
    assert trace['steps_used'] == len(trace['calls'])
    return trace


def main():
    candidate, *base = map(Path, sys.argv[1:])
    assert len(base) <= 1
    inputs = dict(v7_B=FORK / 'agent_v7.py', base=base[0] if base else FORK / 'agent.py',
                  candidate=candidate, fixture=FIXTURE, loader=LOADER)
    assert {k: digest(v) for k, v in inputs.items()} == PINS
    rows = {}
    for version in ('v7_B', 'base', 'candidate'):
        path = inputs[version]
        sys.argv = [sys.argv[0], str(path.resolve())]
        f = runpy.run_path(str(FIXTURE), run_name='public_fixture')
        source = path.read_text().splitlines()
        rows[version] = [probe(f, source, case, route) for case in CASES for route in ('finish', 'act')
                         if case != 'empty_brief_buy' or route == 'act']
    assert {k: digest(v) for k, v in inputs.items()} == PINS
    assert rows['v7_B'] == [dict(x, shape_line=11937) if 'shape_line' in x else x for x in rows['base']]
    for old, new in zip(rows['base'], rows['candidate'], strict=True):
        case = old['case']
        if case == 'empty_brief_buy':
            assert old['outcome'] == new['outcome'] == 'order'
            assert old['calls'][0]['checks_before'] == 0 < new['calls'][0]['checks_before']
        elif case == 'opaque':
            assert old['outcome'] == 'unmapped' and new['outcome'] == 'stop'
        elif case in ('recognized', 'reversed_brief'):
            assert new['outcome'] == 'decline'
            unsafe = case == 'reversed_brief' and old['route'] == 'finish'
            assert old['outcome'] == ('empty_cart_order_attempt' if unsafe else 'decline')
        else:
            assert old['outcome'] == 'decline' and new['outcome'] == 'stop'
            assert new['target_role'] is None and new['refuse_args'] == {}
            if new['route'] == 'finish' and case != 'optional':
                assert new['faults'] and 'act_args' not in new
            else:
                assert new['dispatch_gate'] == 5717
    report = dict(sha256=PINS, script=digest(Path(__file__)), cases=CASES, traces=rows)
    output = HERE / 'out/public_modes.json'
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + '\n')
    print(f'{len(rows)} pinned sources, {len(rows["base"])} traces each. Wrote {output.name}.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as work:
        tempfile.tempdir = work
        main()
