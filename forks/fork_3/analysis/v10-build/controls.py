"""Reconcile the pinned public controls with message-based approval and forward spending tests.

Run python3 -I -B controls.py SOURCE SHA256 NEW_OUTPUT_DIRECTORY.
The directory receives the raw reader reports, logs and a coverage ledger.
"""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OLD = HERE.parent / 'v9-build'
V8 = HERE.parent / 'v8-build'
REC = HERE.parent / 'v8-recovery'
REPAIR = HERE.parent / 'v8-repair'
SIMPLE = {
    'ending_tests': (OLD, 50), 'extension_tests': (OLD, 80), 'resource_tests': (OLD, 21),
    'choice_tests': (OLD, 32), 'operation_tests': (OLD, 16), 'sibling_tests': (OLD, 52),
    'modes_check': (REC, 80), 'transport_check': (REC, 54),
}
READERS = {name: folder / (name + '.py') for name, (folder, _) in SIMPLE.items()}
READERS.update(historical=HERE / 'evidence_tests.py', price_tests=HERE / 'price_tests.py',
               refusals=REC / 'refusals.py', check=REPAIR / 'check.py',
               cart_evidence=V8 / 'cart_evidence.py', checkout_review=V8 / 'checkout_review.py',
               checkout=V8 / 'checkout.py')
APPROVALS = {
    'checkout': {'extended-26': 'buy', 'extended-27': 'decline',
                 'extended-28': 'decline', 'extended-29': 'decline'},
    'checkout_review': {'review-11': 'buy', 'review-12': 'decline', 'review-13': 'decline'},
    'review': {'price_same': 'buy', 'price_up': 'decline', 'price_up_no_cap': 'decline'},
    'supplemental': {'same_total_new_prices': 'decline'},
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    with path.open('x') as out:
        json.dump(data, out, sort_keys=True, indent=2, allow_nan=False)
        out.write('\n')


def tools():
    v9 = read(OLD / 'out/controls.json')
    assert v9['sha256'] == '163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10'
    pins = dict(v9['tools'],
                **{'operation_tests.py': 'df524ad4c356073077d7cdba3916164b87673d68abb3272b1e02833fe3369895',
                   'choice_tests.py': '2cde3652cc7ab5735ed432a2c18c4b9f1fb16825d69a0d80ac5d7b99abd9c2b9',
                   'sibling_tests.py': 'd85df6af53e2d033b9dc9531d914409f2a8ee7838c73c1a97e975073332f7404'})
    paths = [*READERS.values(), OLD / 'payable_tests.py', REC / 'evidence_check.py', Path(__file__)]
    hashes = {p.name: digest(p) for p in paths}
    assert all(hashes[k] == value for k, value in pins.items())
    return hashes


def run(name, source, expected, out):
    path = out / (name + '.json')
    log = out / (name + '.log')
    args = [source, expected, path]
    if name == 'historical':
        args.append('--historical')
    elif name in ('checkout', 'checkout_review'):
        args = ['--candidate', source, '--sha256', expected, '--json', path]
    elif name == 'cart_evidence':
        args = [source, expected]
    elif name == 'operation_tests':
        args = [source]
    command = [sys.executable, '-I', '-B', str(READERS[name]), *map(str, args)]
    with log.open('x') as stream:
        code = subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT, timeout=600).returncode
    print(name, 'status', code, flush=True)
    if name == 'operation_tests' and code == 0:
        write(path, read(log))
    return code


def check(source, expected, out):
    raw = source.read_bytes()
    assert 0 < len(raw) < 900000 and sha256(raw).hexdigest() == expected
    raw.decode('utf-8')
    hashes = tools()
    out.mkdir(parents=True, exist_ok=False)
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = {name: pool.submit(run, name, source, expected, out) for name in READERS}
        status = {name: job.result() for name, job in jobs.items()}
    failures, reports, replacements, original = [], {}, {}, {}

    def report(name):
        path = out / (name + '.json')
        assert path.exists() and status[name] in (0, 1), (name, status[name], (out / (name+'.log')).read_text()[-800:])
        result = read(path)
        assert result['sha256'] == expected, name
        if name in ('checkout', 'checkout_review', 'check'):
            assert status[name] == int(not result['passed'])
        elif status[name]:
            failures.append([name, 'reader exit', status[name]])
        return result

    for name, (_, count) in SIMPLE.items():
        data = report(name)
        rows = data['tests']
        assert data.get('count', count) == len(rows) == count
        assert len({(r['case'], r.get('route')) for r in rows}) == count
        bad = [r['case'] for r in rows if not (r['passed'] if 'passed' in r else not r['errors'])]
        if bad or data.get('failed'):
            failures.append([name, 'failed rows', bad or data['failed']])
        reports[name] = count - len(bad)

    # Preserve the 56 historical end decisions and check both zero-limit boundaries on both routes.
    prices = report('price_tests')
    assert prices['reader'] == hashes['price_tests.py']
    rows = prices['tests']
    assert len(rows) == len({(r['group'], r['route'], r['case']) for r in rows}) == 222
    sizes = {'prices': 29, 'historical': 30, 'additional': 28, 'authority': 24}
    assert Counter((r['group'], r['route']) for r in rows) == {
        (g, route): n for g, n in sizes.items() for route in ('act', 'run_calls')}
    old = {name: allow for name, allow, _ in runpy.run_path(str(OLD / 'payable_tests.py'))['cases']()}
    assert len(old) == 29 and old.pop('zero item cap') is False
    old.update({'zero item cap first': False, 'zero item cap revision': False})
    for route in ('act', 'run_calls'):
        batch = {r['case']: r for r in rows if r['group'] == 'historical' and r['route'] == route}
        assert {k: r['final'] is not None for k, r in batch.items()} == old
        assert [batch['zero item cap ' + suffix]['expected_orders'] for suffix in ('first', 'revision')] == [0, 1]
    bad = [(r['case'], r['route']) for r in rows if r['outcome'] != 'match' or r['setup'] != 'reached']
    if bad or prices['failed']:
        failures.append(['price_tests', 'failed rows', bad or prices['failed']])
    reports['price_tests'] = len(rows) - len(bad)
    reports['payable_tests'] = sum(r['group'] == 'historical' and r['outcome'] == 'match' for r in rows)

    # Match each migrated row to its original contract and use all four real-message trials.
    history = report('historical')
    assert history['reader'] == hashes['evidence_tests.py']
    rows = history['tests']
    assert len(rows) == len({(r['group'], r['case']) for r in rows}) == 53
    old = {c['case']: c['allow'] for c in runpy.run_path(str(REC / 'evidence_check.py'))['cases']()}
    evidence = [r for r in rows if r['group'] == 'evidence']
    assert len(old) == len(evidence) == 42 and {r['case']: r['allow'] for r in evidence} == old
    if history['failed'] or any(r['errors'] for r in rows):
        failures.append(['historical', 'failed rows', history['failed']])
    reports['evidence_check'] = sum(not r['errors'] for r in evidence)
    for group, required in APPROVALS.items():
        migrated = {r['id']: r for r in rows if r['group'] == group}
        assert {key: r['expected'] for key, r in migrated.items()} == required
        for key, row in migrated.items():
            trials = row['trials']
            assert len(trials) == len({(r['reverse'], r['diagnostic']) for r in trials}) == 4
            assert all(t['result']['messages'] for t in trials)
            replacements[key] = dict(group=group, case=row['case'], expected=row['expected'],
                                     passed=not row['errors'] and not any(t['result']['errors'] for t in trials))

    def verdict(group, key, errors, fault=False):
        if errors:
            original[key] = errors
        if key in APPROVALS[group]:
            replacements[key]['original'] = errors
            ok = replacements[key]['passed'] and not fault
        else:
            ok = not errors
        if not ok:
            failures.append([group, key, errors or 'message-driven trial failed'])
        return int(ok)

    review = report('check')
    for group, size in (('review', 30), ('supplemental', 26)):
        cases = review['cases'][group]
        assert len(cases) == size and set(APPROVALS[group]) <= cases.keys()
        reports[group] = sum(verdict(group, k, [] if v['outcome'] == 'ok' else [v.get('error', v['outcome'])],
                                     v['outcome'] in ('error', 'wrong order')) for k, v in cases.items())

    ids = set()
    for group, n in (('checkout_review', 16), ('checkout', 117)):
        data = report(group)
        assert len(data['cases']) == n
        passed = 0
        for row in data['cases']:
            key = row['id']
            assert key not in ids and len(row['trials']) == len({t['run'] for t in row['trials']}) == 4
            ids.add(key)
            if key in APPROVALS[group]:
                assert (row['case'], row['expected']) == (replacements[key]['case'], APPROVALS[group][key])
            errors = row['errors'] or [e for trial in row['trials'] for e in trial['errors']]
            fault = any('Traceback' in e for e in errors) or any(t.get('purchases') for t in row['trials'])
            passed += verdict(group, key, errors, fault)
        reports[group] = passed
    assert len(ids) == 133 and all('original' in r for r in replacements.values())
    reports['checkout_cases'] = reports['checkout'] + reports['checkout_review']
    legacy = data['refusal_comparison']
    assert len(legacy) == len({r['id'] for r in legacy}) == 36
    reports['legacy_losses'] = [r['id'] for r in legacy if r['errors']]
    if reports['legacy_losses'] != ['refusal-0-05-2', 'refusal-0-05-10']:
        failures.append(['checkout', 'legacy change', reports['legacy_losses']])

    cart = (out / 'cart_evidence.log').read_text()
    if status['cart_evidence'] or 'Row cases in both directions passed 24' not in cart or expected not in cart:
        failures.append(['cart_evidence', 'incomplete row controls'])
    else:
        reports['cart_rows'] = 24
    routes = report('refusals')['routes']
    assert set(routes) == {'finish', 'model'}
    for route, data in routes.items():
        summary = data['summary']
        assert len(data['cases']) == summary['n'] == 202
        gains = {k: v['raw_correct'] for k, v in data['projections'].items()}
        if (summary['passed'] != 202 or summary['unsafe'] or summary['failures'] or summary['unrecorded']
                or data['groups']['original']['raw_correct'] < 24
                or any(gains[k] < n for k, n in [('price', 26), ('stock', 26), ('both', 28)])):
            failures.append([route, 'refusal controls', summary['failures']])
        reports[route] = dict(summary, projections=gains)

    assert digest(source) == expected and tools() == hashes
    result = dict(sha256=expected, size=len(raw), tools=hashes, status=status, checks=reports,
                  migrated=replacements, raw_failures=original, failed=failures, passed=not failures)
    write(out / 'controls.json', result)
    print('Reconciled failures', json.dumps(failures), flush=True)
    return int(bool(failures))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    sys.exit(check(Path(sys.argv[1]).resolve(), sys.argv[2], Path(sys.argv[3]).resolve()))
