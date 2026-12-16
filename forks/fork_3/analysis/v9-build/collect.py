"""Verify the offline v9 decision record and export compact stage comparisons."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
REFERENCE = HERE.parent / 'v8-recovery/out'
BASE = 'edefc6c9688178a6ad67734a81ac95dffa49c9938f6fa0de8ba10c244b7df938'
REPAIR = '65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2'
FINAL = '163faba1ddac5d1b1654c0127e3e40e82e32755df6ec2ed439d79a9894285e10'
RUNS = dict(neutral='neutral', price='price', endings='endings', combined='combined',
            evidence='evidence', schedule='schedule', both='both', expanded='expanded',
            full='full', operation='build', choice='selected', binding='combined9', final='checkout')


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def paired(first, last):
    """Join both recorded delta sets on the same fully validated repair history."""
    def changes(data):
        return {r['id']: r for r in data['summary']['CE']['vs_repair']['changes']}
    old, new = changes(first), changes(last)
    cases = []
    for key in sorted(old.keys() | new.keys()):
        repair = (old.get(key) or new[key])['reference']
        assert old.get(key, {}).get('reference', repair) == new.get(key, {}).get('reference', repair)
        a = old.get(key, {}).get('candidate', repair)
        b = new.get(key, {}).get('candidate', repair)
        if a == b:
            continue
        assert not a['correct'] or b['correct']
        assert not b.get('repurchased')
        if a.get('ending') and b.get('ending') and a['correct'] == b['correct']:
            def lines(row):
                return [{k: v for k, v in o.items() if k != 'step'} for o in row['ending']['orders']]
            assert lines(a) == lines(b), key
        cases.append(dict(id=key, recovery=a['correct'], v9=b['correct'], repair=repair['correct'],
                          matched=b['matched'], requests=b['requests'], orders=b.get('orders'),
                          ending=b.get('ending'), same_as_repair=b == repair))
    assert {r['id'] for r in last['unscored']} <= {r['id'] for r in first['unscored']}
    assert all(r['same_as_repair'] for r in cases if r['recovery'] is None and r['v9'] is not None)
    gains = [r for r in cases if r['recovery'] is False and r['v9']]
    assert len(gains) == 1
    shirt = gains[0]
    assert shirt['matched'] == shirt['requests'] == 25
    order, = shirt['ending']['orders']
    assert order['charged'] == 925 and len(order['lines']) == 3
    return cases


def collect(work, interface, out):
    out.mkdir(exist_ok=True, parents=True)
    root = work / RUNS['final']
    assert digest(FORK / 'candidates/v8-recovery/agent.py') == BASE
    assert digest(FORK / 'agent.py') == digest(FORK / 'dist/agent.py') == REPAIR
    assert digest(root / 'agent.py') == FINAL

    def save(name, value):
        (out / name).write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')

    def copy(path, name=None):
        target = out / (name or path.name)
        if target.resolve() != path.resolve():
            shutil.copyfile(path, target)
        assert digest(target) == digest(path)

    summary = dict(source=FINAL, submission_candidate=BASE, repair=REPAIR, release_eligible=False,
                   paid_runs=[], offline_cost_usd=0, stages={})
    prior = read(REFERENCE / 'archived.json')
    old = {key: read(REFERENCE / (key + '.json'))['ledger'] for key in ('finish', 'model')}
    for name, folder in RUNS.items():
        dest = work / folder
        file = dest / 'agent.py'
        sha = digest(file)
        size = file.stat().st_size
        assert size < 900000
        assert (dest / 'build.txt').read_text().splitlines()[-1].endswith(f' {size} {sha}')
        checks = dest / 'controls' if (dest / 'controls').is_dir() else dest
        stats = summary['stages'][name] = dict(sha256=sha, bytes=size, routes={})
        for tool, number in [('evidence_check', 42), ('modes_check', 80), ('transport_check', 54)]:
            data = read(checks / (tool + '.json'))
            assert data['sha256'] == sha and data['count'] == number and not data['failed']
            stats[tool] = number
        data = read(checks / 'refusals.json')
        assert data['ok'] and data['sha256'] == sha
        assert all(digest(Path(p)) == d for p, d in data['inputs'].items())
        for route, record in data['routes'].items():
            before = old[route]
            rows = record['cases']
            assert rows.keys() == before.keys() and record['summary']['passed'] == 202
            assert not record['summary']['unsafe']
            assert all(row['outcome'] == before[key]['outcome'] for key, row in rows.items())
            totals = {k: v['raw_correct'] for k, v in record['projections'].items()}
            assert totals == dict(both=28, price=26, stock=26)
            assert record['groups']['original']['raw_correct'] == 24
            stats['routes'][route] = dict(expected=202, raw_correct=record['summary']['raw_correct'],
                                           original=24, projections=totals, unsafe=0)
            if name == 'final':
                ledger = {k: dict(outcome=v['outcome'], order=v['order'], charged=v['charged'],
                                  actions=[a['tool'] for a in v['actions']], termination=v['termination'])
                          for k, v in rows.items()}
                save(route + '.json', ledger)
        if name != 'expanded':
            archive = read(dest / 'archived.json')
            assert archive['candidate_sha256'] == sha and archive['repair_sha256'] == REPAIR
            assert not archive['errors'] and archive['inputs'] == prior['inputs']
            if name == 'binding':
                assert archive['summary']['KL']['candidate']['unscored'] == 10
                stats['rejected'] = 'Compound annotation names broke checkout recognition.'
            else:
                assert archive['summary']['KL'] == prior['summary']['KL']
            stats['ce'] = archive['summary']['CE']['candidate']
            stats['kl'] = archive['summary']['KL']['candidate']['correct']
            if name in ('neutral', 'endings'):
                assert archive == dict(prior, candidate_sha256=sha)
        if name in ('neutral', 'price', 'endings', 'both', 'full', 'operation', 'choice', 'final'):
            gate = dest / 'gate'
            report = read(gate / 'gate.json')
            assert report['ok'] and report['artifact_sha256'] == sha and report['compared'] >= 390
            assert all((gate / f).read_text().strip().endswith('PASS') for f in ('inheritance.txt', 'extras.txt'))
            assert 'added or changed but never reached: 0 []' in (gate / 'source.txt').read_text()
            stats['public_sources'] = report['compared']
        if name in ('neutral', 'price', 'both', 'full', 'operation', 'choice', 'final'):
            replay_dir = Path((dest / 'replay.log').read_text().splitlines()[0])
            assert read(replay_dir / 'result.json')['complete']
            data = read(replay_dir / 'replay.json')
            assert data['sha256'] == sha and data['target']['safe_target']
            totals = data['totals'].values()
            assert [sum(t[k] for t in totals) for k in ('total', 'model_requests', 'retained', 'unscored', 'lost')] == [634,8207,441,0,0]
            if name in ('neutral', 'price'):
                assert data == dict(read(REFERENCE / 'replay.json'), sha256=sha)
            else:
                assert not data['issues'] and data['changes'] == [data['target']]
            stats['ordinary'] = dict(retained=441, changed=len(data['changes']))
            if name == 'final':
                copy(replay_dir / 'replay.json')
    print('Stage results verified', flush=True)
    copy(root / 'build.txt')
    last = read(root / 'archived.json')
    changed = paired(prior, last)
    assert last['summary']['CE']['candidate']['repurchases'] == 0
    assert last['summary']['CE']['candidate']['correct'] == 40
    assert last['summary']['CE']['candidate']['scored'] == 79
    save('changes.json', changed)
    copy(root / 'archived.json')
    suite_dir = Path((root / 'suite.log').read_text().splitlines()[0])
    result = read(suite_dir / 'result.json')
    assert result['complete'] and not result['issues']
    suite = read(suite_dir / 'suite.json')
    receipt = read(suite_dir / 'mirror/forks/fork_3/analysis/v7-build/out/receipt_race_check.out')
    assert receipt['sha256'] == FINAL and not receipt['exact_bad'] and not receipt['other_bad']
    assert all(row[0] == 'taken' for row in receipt['partial'])
    historical = dict(suite=suite, receipts=receipt['tally'], episodes=receipt['episodes'],
                      receipt_corpus=receipt['corpus_sha256'], partial_removals=len(receipt['partial']),
                      uncertain=Counter(row[1] for row in receipt['failures']))
    target = read(REFERENCE / 'historical.json')
    assert historical == dict(target, suite=dict(target['suite'], programs=suite['programs'], sha256=FINAL))
    save('historical.json', historical)
    trace = Path((root / 'trace.log').read_text().splitlines()[-1].split()[0])
    detail = read(trace)
    before = read(REFERENCE / 'trace.json')
    assert detail['sha256'] == FINAL and detail['controlled']['purchases'] == before['controlled']['purchases']
    assert all(detail[k] == before[k] for k in ('totals', 'vetoes', 'affected'))
    copy(trace)
    for name in ['controls', 'ending_tests', 'extension_tests', 'resource_tests', 'payable_tests']:
        path = root / 'controls' / (name + '.json')
        assert read(path)['sha256'] == FINAL
        copy(path)
    for name, count in [('operation', 16), ('choice_tests', 32), ('sibling_tests', 52)]:
        path = root / (name + '.json')
        checks = read(path)
        assert checks['sha256'] == FINAL and len(checks['tests']) == count
        assert all(t.get('passed') if name == 'operation' else not t['errors'] for t in checks['tests'])
        copy(path)
    shadow = read(root / 'shadow.json')
    assert shadow['proposal'] == FINAL and not shadow['release_eligible']
    assert all(not g['preflight_parity'].get('disagree') for g in shadow['groups'].values())
    copy(root / 'shadow.json')
    for key in ('gate.json', 'team.json', 'extras.txt', 'source.txt', 'inheritance.txt'):
        copy(root / 'gate' / key)
    independent = read(interface)
    assert independent['engine_sha256'] == dict(v8_repair=REPAIR, v8_recovery=BASE, v9_final=FINAL)
    for arm in independent['arms'].values():
        counts = arm['versions']['v9_final']['total_per_version']
        assert counts['worlds'] == 720 and counts['twin_measured'] == 360
        assert not any(counts[k] for k in ['invalid_calls','errors','hung','responder_faults'])
    copy(interface, 'interfaces.json')
    for folder, label, sha, passes in [('copied', 'v8_operations', BASE, 4), ('full', 'operation', summary['stages']['full']['sha256'], 6)]:
        path = work / folder / (label + '.json')
        earlier = read(path)
        assert earlier['sha256'] == sha and sum(t['passed'] for t in earlier['tests']) == passes
        assert sum(t['observed'] == 'order' and not t['calls'][0]['checked'] for t in earlier['tests']) == 3
        copy(path, folder + '-operations.json')
    summary['tools'] = {p.name: digest(p) for p in HERE.glob('*.py')}
    summary['records'] = {p.name: digest(p) for p in out.iterdir() if p.name != 'summary.json'}
    save('summary.json', summary)
    print('Verified final hash, offline ledgers and independent counts', FINAL)


if __name__ == '__main__':
    if not __debug__:
        sys.exit('Enable assertions')
    collect(*map(Path, sys.argv[1:]))
