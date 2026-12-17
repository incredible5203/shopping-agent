"""Verify previously recorded permits, limits, billing and historical reach on a real build path."""
from collections import Counter
import json
from pathlib import Path
import runpy
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, plan, v
previous = runpy.run_path(str(v.HERE/'legacy.py'))
reach = runpy.run_path(str(v.HERE/'reach.py'))
probes = previous['probes']


def run(label, paid):
    path = FILES[label]
    raw = builder.actual(path).encode()
    choices = {'base': CONTROL, plan.ARM: path}
    loads = Counter()
    load = probes.d.f.load
    def track(filename):
        assert filename in choices.values()
        a = load(filename)
        assert Path(a.__file__).samefile(filename)
        assert a.source_digest == (v.PIN if filename==CONTROL else plan.PIN)
        loads['base' if filename==CONTROL else label] += 1
        return a
    with patch.object(v, 'write', choices.__getitem__), patch.object(probes.d.f,'load',track):
        result = previous['repeat']()
    assert loads[label] and loads['base']
    result = json.loads(json.dumps(result))
    assert result == v.c.read(v.HERE/'out/replay.json')
    observed = reach['audit'](path,paid)
    assert observed == v.c.read(v.HERE/'out/reach.json')
    for s in result['retained']['schedule'].values():
        s.pop('example')
    assert path.read_bytes()==raw and CONTROL.read_bytes()==v.base().encode()
    return dict(path=str(path.relative_to(v.c.ROOT)), control=v.PIN, replay=result,
                reach=observed, loads=loads)


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1],Path(sys.argv[2]).resolve()),sort_keys=True,indent=2))
