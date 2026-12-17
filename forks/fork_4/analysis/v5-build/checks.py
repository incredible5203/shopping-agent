"""Run one actual file against the v4 control, local panels and offline recordings."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stages import FILES, INITIAL, PIN, PLAN, v, digest, read
import history
import integrate


def panels(path):
    data = integrate.invoke(v.e.PREV/'panels.py', path, '--guards')
    expected = read(PLAN/'panels.json')
    prior = read(v.Z/'out/source.json')['panels']
    assert data['sha256'] == PIN
    assert data['extra'] == expected['reference_extras'] and data['self_check'] == expected['reference_suites']
    assert digest(data['extra']) == prior['extra'] and digest(data['panels']) == prior['digest']
    suites = {k:digest(g) for k,g in data['suites'].items()}
    assert len(suites) == 9 and suites == prior['suites'] == expected['arms']['LWGV']['suite_hashes']
    for group, rows in data['panels'].items():
        assert digest(rows) == expected['arms']['LWGV']['panels'][group]['digest']
    all_rows = [r for g in data['panels'].values() for r in g]
    totals = dict(rows=len(all_rows), passed=sum(r['ok'] is True for r in all_rows),
                  ungraded=sum(r['ok'] is None for r in all_rows), requests=sum(r['requests'] for r in all_rows))
    assert totals == dict(rows=523, passed=494, ungraded=12, requests=2376)
    return dict(**totals, digest=digest(data['panels']), extra=digest(data['extra']), suites=suites)


def run(path, recordings):
    assert __debug__ and path in FILES and sha256(path.read_bytes()).hexdigest() == PIN
    expected = read(PLAN/'integrated.json')
    write = v.write

    # Only redirect the planning harness's candidate fixture. Never rewrite a submitted method.
    def fixture(folder, key):
        assert key in ('v4', 'LWGV')
        return path if key == 'LWGV' else write(folder, key)

    v.e.TMP.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=v.e.TMP) as tmp, patch.object(v, 'write', fixture):
        traces = history.run(recordings, tmp, ['LWGV'])['LWGV']
        assert traces == dict(read(PLAN/'history.json')['LWGV'], sha256=PIN)
        helpers = read(PLAN/'panels.json')['arms']['LWGV']['neutral']['counts']
        assert len(helpers) == 18 and all(traces['reach'][k]['hits'] > 0 for k in helpers)
        assert len(traces['reach']) == 24  # Six selectors already existed in v4.
        result = integrate.group(tmp, ['v4', 'LWGV'], recordings, 'LWGV')
        # The one-line correction changes identity and byte count only in these pre-existing probes.
        target = expected['LWGV']
        for info in (target, *(g for g in target.values() if isinstance(g, dict) and 'sha256' in g)):
            assert info['sha256'] == INITIAL
            info['sha256'] = PIN
        assert target['search']['bytes'] == 899966
        target['search']['bytes'] = 899995
        for key, actual in result.items():
            assert actual == expected[key], (key, [k for k in actual if actual[k] != expected[key][k]])
    # The matrix includes disposable stock copies. Also run every stock decision on this exact path.
    exercise = runpy.run_path(str(PLAN/'stock/probe.py'))['exercise']
    groups = exercise(path)
    stock = result['LWGV']['stock']
    assert groups.keys() == stock['groups'].keys()
    for name, rows in groups.items():
        assert sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest() == stock['groups'][name]['digest']
    observed = panels(path)
    assert sha256(path.read_bytes()).hexdigest() == PIN
    return dict(sha256=PIN, bytes=path.stat().st_size, panels=observed, execution=traces,
                integrated=result['LWGV'], control_digest=digest(result['v4']))


if __name__ == '__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()), indent=2, sort_keys=True))
