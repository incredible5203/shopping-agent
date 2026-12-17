"""Run the retained comparisons on each real build path using the v9 planning harness."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import builder
from builder import HERE, plan, v
import preserve9

LAB = v.LAB.parent / 'v9-build'
FILES = {'source': v.c.FORK/'agent.py', 'distribution': v.c.FORK/'dist/agent.py'}
CONTROL = v.c.FORK/'agent_v8.py'


def run(label, op, paid):
    path = FILES[label]
    raw = builder.actual(path).encode()
    assert CONTROL.read_bytes() == v.base().encode()
    targets = {plan.ARM: path, 'base': CONTROL}
    calls = []
    def choose(arm):
        calls.append(arm)
        return targets[arm]
    # The planning harness uses one internal label. Isolate that namespace per real file.
    capture = StringIO()
    with patch.object(v, 'write', choose), patch.object(v, 'LAB', LAB/label), redirect_stdout(capture):
        preserve9.run(plan.ARM, op, paid)
    assert calls == ([plan.ARM, 'base'] if op == 'trace' else [plan.ARM])
    assert path.read_bytes() == raw and CONTROL.read_bytes() == v.base().encode()
    if op in preserve9.b.p.TESTS:
        return
    record = json.loads(capture.getvalue())
    assert record['sha256'] == plan.PIN
    if op == 'history':
        assert record == v.c.read(v.HERE/'out'/('history-' + plan.ARM + '.json'))
    elif op == 'collect':
        expected = v.c.read(v.HERE/'out'/(plan.ARM + '.json'))
        times = record['checks']['limits']
        assert times['median_ms'] <= 20 and not times['needs_review']
        assert times['results'] == expected['checks']['limits']['results']
        expected['checks']['limits'] = times
        assert record == expected
        record['label'] = label
    else:
        assert op == 'static' and record['static_checks_pass']
    print(json.dumps(record, sort_keys=True, indent=2))


if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2], Path(sys.argv[3]).resolve() if len(sys.argv)>3 else None)
