"""Run public tests and independently record the historical reader's two exceptions."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
V8 = HERE.parent / 'v8-build'
REC = HERE.parent / 'v8-recovery'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def check(source, expected, out):
    assert digest(source) == expected
    out.mkdir(parents=True, exist_ok=False)
    reports = {}
    tools = {}

    def run(script, *args, status=0):
        log = out / (script.stem + '.log')
        cmd = [sys.executable, '-I', '-B', str(script), *map(str, args)]
        tools[script.name] = digest(script)
        with log.open('x') as stream:
            proc = subprocess.run(cmd, stdout=stream, stderr=subprocess.STDOUT, timeout=600)
        print(script.name, 'status', proc.returncode, flush=True)
        assert proc.returncode == status, log.read_text()[-800:]
        return log.read_text()

    for script, count in [(HERE / 'payable_tests.py', 58), (HERE / 'ending_tests.py', 50),
                          (HERE / 'extension_tests.py', 80), (HERE / 'resource_tests.py', 21),
                          (REC / 'evidence_check.py', 42), (REC / 'modes_check.py', 80),
                          (REC / 'transport_check.py', 54)]:
        path = out / (script.stem + '.json')
        run(script, source, expected, path)
        report = read(path)
        assert report['sha256'] == expected and not report.get('failed')
        n = report['count'] if 'count' in report else len(report['tests'])
        assert n == count, (script, n)
        reports[script.stem] = n

    run(REC / 'refusals.py', source, expected, out / 'refusals.json')
    for route, data in read(out / 'refusals.json')['routes'].items():
        assert data['summary']['passed'] == 202 and not data['summary']['unsafe']
        reports[route] = data['summary']
    run(HERE.parent / 'v8-repair/check.py', source, expected, out / 'check.json')
    review = read(out / 'check.json')
    assert review['passed'] and review['sha256'] == expected
    for where, n in [('review', 30), ('supplemental', 26)]:
        assert review['summary'][where]['passed'] == n
        reports[where] = n
    cart = run(V8 / 'cart_evidence.py', source, expected)
    assert 'Row cases in both directions passed 24' in cart and expected in cart
    reports['cart_rows'] = 24
    ids = set()
    for reader, code in [('checkout_review', 0), ('checkout', 1)]:
        dest = out / (reader + '.json')
        run(V8 / (reader + '.py'), '--candidate', source, '--sha256', expected, '--json', dest, status=code)
        data = read(dest)
        assert data['sha256'] == expected
        for row in data['cases']:
            assert len(row['trials']) == 4 and not row['errors'] and not any(t['errors'] for t in row['trials'])
            assert row['id'] not in ids
            ids.add(row['id'])
        if reader == 'checkout':
            lost = [r['id'] for r in data['refusal_comparison'] if r['errors']]
            assert lost == ['refusal-0-05-2', 'refusal-0-05-10']
            reports['legacy_losses'] = lost
    reports['checkout_cases'] = len(ids)
    assert len(ids) == 133 and digest(source) == expected
    summary = dict(sha256=expected, tools=tools, checks=reports)
    (out / 'controls.json').write_text(json.dumps(summary, indent=2, sort_keys=True) + '\n')


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Assertions required')
    check(Path(sys.argv[1]).resolve(), sys.argv[2], Path(sys.argv[3]))
