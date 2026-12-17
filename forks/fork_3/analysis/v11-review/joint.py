"""Public interaction check for approval conditions and an unchanged monetary cap."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import types
from importlib.util import module_from_spec, spec_from_file_location

HERE = Path(__file__).resolve().parent
assert __debug__
reader = runpy.run_path(str(HERE/'endings/read.py'))
assert sha256(reader['BASE'].read_bytes()).hexdigest() == reader['PINS']['base']
api = runpy.run_path(str(reader['BASE']))
sys.modules['src.agent.proxy_client'] = types.SimpleNamespace(ProxyClient=api['Offline'])


def trial(m, first, cap, eligible):
    answer = first + (f' My budget is {cap} US cents.' if cap is not None else '')
    c, wire = api['case'](m, query='Buy one blue vase. My budget is 43 US cents.', approval=True, reply=answer)
    c.budget = 43
    c.brief.update(budget_unit='US cents', budget_scope='total')
    c.rows['VS-823'].update(properties=dict(color='blue'))
    c.full = c.rows.copy()
    api['run'](c)
    assert wire[0] == dict(name='contact', args=dict(text=reader['APPROVE']))
    assert len(wire) <= 2 and c.left() >= 0 and c.msg_used == 1
    terminal = wire[-1]['name'] if len(wire) == 2 else 'stop'
    return dict(answer=answer, expected_purchase=eligible, terminal=terminal, budget=c.budget,
                matches=(terminal=='checkout')==eligible)


def main(paths):
    assert len(paths) == 2
    out = {}
    for version, path in zip(('v10','v11'),paths):
        pin = sha256(path.read_bytes()).hexdigest()
        assert pin == reader['PINS'][version]
        spec = spec_from_file_location('paired_'+version, path)
        sys.modules[spec.name] = m = module_from_spec(spec)
        spec.loader.exec_module(m)
        tests = [trial(m, answer, cap, allowed and cap!=41)
                 for answer, allowed in [('Yes.',True),('Yes, if the vase is blue.',True),
                                         ('Yes, if the vase is red.',False)]
                 for cap in (None, 43, 41)]
        out[version] = dict(sha256=pin, tests=tests)
    print(json.dumps(out, indent=2, sort_keys=True))


if __name__ == '__main__':
    main(list(map(Path,sys.argv[1:])))
