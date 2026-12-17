"""Replay v10 planning cases on each actual path, with the frozen v9 file as control."""
from collections import Counter
import json
from pathlib import Path
import sys
import runpy
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import builder
from builder import CONTROL, FILES, plan, v
sys.path.insert(0, str(v.HERE))
import changes
import probes
import reach
# Older harnesses also import a module named replay.
replay = runpy.run_path(str(v.HERE/'replay.py'))
assert Path(reach.__file__).samefile(v.HERE/'reach.py')


def expected(name):
    return v.c.read(v.HERE/'out'/(name+'.json'))


def run(label, paid):
    path = FILES[label]
    raw = builder.actual(path).encode()
    paths = {'base': CONTROL, plan.ARM: path}
    loads = Counter()
    load = probes.d.f.load
    def track(filename):
        agent = load(filename)
        assert Path(agent.__file__).samefile(filename) and filename in paths.values()
        assert agent.source_digest == (v.PIN if filename == CONTROL else plan.PIN)
        loads['base' if filename == CONTROL else label] += 1
        return agent
    with patch.object(v, 'write', paths.__getitem__), patch.object(probes.d.f, 'load', track):
        delta = changes.compare()
        assert loads == {'base':1, label:1}
        assert delta == expected('changes')
        checked = dict(sha256=plan.PIN, new=replay['new_holds'](), retained=replay['regression']())
        assert json.loads(json.dumps(checked)) == expected('replay')
    observed = reach.audit(path, paid)
    assert observed == expected('reach')
    assert path.read_bytes() == raw and CONTROL.read_bytes() == v.base().encode()
    # Full examples and fixed scripts are already recorded with the plan.
    checked['retained']['schedule'].pop('example')
    return dict(path=str(path.relative_to(v.c.ROOT)), control=v.PIN, changes=delta,
                replay=checked, reach=observed, loads=loads)


if __name__ == '__main__':
    print(json.dumps(run(sys.argv[1], Path(sys.argv[2]).resolve()), sort_keys=True, indent=2))
