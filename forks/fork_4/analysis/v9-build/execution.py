"""Exercise checkout, late responses, holds and outstanding bills on a real v9 build."""
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from controls import LAB, FILES, CONTROL, builder, plan, v
import discriminate as d
import holds
import late
import economy

REJECT = 'TPWCGH'


def expected(name):
    return v.c.read(v.HERE/'out'/(name + '.json'))


def run(label):
    path = FILES[label]
    raw = builder.actual(path).encode()
    assert CONTROL.read_bytes() == v.base().encode()
    LAB.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=LAB) as work:
        paths = {'base': CONTROL, plan.ARM: path, REJECT: v.write(REJECT, Path(work))}
        load = d.f.load
        loaded = []
        def check_file(filename):
            mod = load(filename)
            assert Path(mod.__file__).samefile(filename)
            assert filename in paths.values()
            loaded.append(filename)
            return mod
        with patch.object(v, 'write', paths.__getitem__), patch.object(d.f, 'load', check_file):
            matrix = d.run([plan.ARM])
            for key, result in matrix.items():
                assert result == expected('corrected')[key]
            shifted = late.run(['base', REJECT, plan.ARM])
            for key, result in shifted.items():
                assert result == expected('late')[key]
            bills = holds.run()
            assert bills == expected('holds')
        assert loaded == [CONTROL, path, CONTROL, paths[REJECT], path, path]
    schedule = economy.exercise({'base': CONTROL, label: path})
    prior = v.c.read(v.HERE.parent/'v8-build/out/execution.json')['scheduling']['source']
    for key, row in schedule.items():
        assert row['digest'] == prior['digest'] and row['pending'] == prior['pending']
        assert row['episodes'] == 96 and not row['totals']['after_hold']
        assert row['sha256'] == (v.PIN if key == 'base' else plan.PIN)
    assert path.read_bytes() == raw and CONTROL.read_bytes() == v.base().encode()
    # Full examples are already retained with the planning controls.
    for row in matrix.values():
        row.pop('examples')
    for row in shifted.values():
        row.pop('example')
    return dict(path=str(path.relative_to(v.c.ROOT)), sha256=plan.PIN, matrix=matrix, late=shifted,
                holds=bills, schedule=schedule[label])


if __name__ == '__main__':
    print(json.dumps(run(sys.argv[1]), sort_keys=True, indent=2))
