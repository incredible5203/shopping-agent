"""Validate the December checkout-recovery comparison and retain its decision evidence."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
BASE = '65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2'
FINAL = 'edefc6c9688178a6ad67734a81ac95dffa49c9938f6fa0de8ba10c244b7df938'
REPAIR = HERE.parent / 'v8-repair/out'
FORK = HERE.parent.parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def delta(before, after):
    assert before.keys() == after.keys()
    return dict(Counter(before[k]['outcome'] + ' -> ' + after[k]['outcome']
                        for k in before if before[k]['outcome'] != after[k]['outcome']))


def main(work, interfaces, out):
    out.mkdir(exist_ok=True, parents=True)
    tag = 'try4'
    folder = work / tag

    def save(name, value):
        (out / name).write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')

    def copy(path, name=None):
        target = out / (name or path.name)
        if path.resolve() != target.resolve():
            shutil.copyfile(path, target)
        assert digest(path) == digest(target)

    sources = {p.name: digest(p) for p in HERE.glob('*.py')}
    summary = dict(candidate=FINAL, repair=BASE, implementation_revision='d86e35a34',
                   tools=sources, offline_cost_usd=0, eligible=False, stages={})
    old, last = None, None
    for stage in ('base', 'neutral', 'dispatch', 'stock', 'price', 'schedule', 'refine'):
        label = tag if stage == 'refine' else 'stage-' + stage
        parent = work / label
        source = work / (label + '.py')
        sha = digest(source)
        size = source.stat().st_size
        assert size < 900000
        data = read(parent / 'refusals.json')
        assert data['sha256'] == sha and data['baseline'] == BASE and data['reader'] == sources['refusals.py']
        assert all(digest(Path(p)) == value for p, value in data['inputs'].items())
        block = dict(sha256=sha, size=size, remaining=899999 - size, checks={}, routes={})
        for check in ('transport_check', 'modes_check', 'evidence_check'):
            filename = check if stage != 'refine' else check.removesuffix('_check') if check != 'transport_check' else check
            report = read(parent / (filename + '.json'))
            assert report['checker'] == sources[check + '.py'] and report['sha256'] == sha
            assert len({r['case'] for r in report['tests']}) == report['count']
            block['checks'][check] = report['count'] - len(report['failed'])
            if stage == 'refine':
                assert not report['failed']
                save(check + '.json', report)
        if stage == 'base':
            assert sha == BASE
            old = data['routes']
        if stage == 'neutral':
            assert data['routes'] == old and digest(work / 'neutral.py') == sha
        assert set(data['routes']) == {'finish', 'model'}
        for key, route in data['routes'].items():
            cases = route['cases']
            assert len(cases) == route['summary']['n'] == 202
            assert all(bool(c['order']) == bool(c['charged']) for c in cases.values())
            assert not any(pair['mismatch'] for pair in route['pairs'])
            block['routes'][key] = dict(passed=route['summary']['passed'], original=route['groups']['original'],
                                         versus_base=delta(old[key]['cases'], cases),
                                         versus_parent=delta((last or old)[key]['cases'], cases))
            if stage == 'refine':
                assert data['ok'] and sha == FINAL and route['summary']['passed'] == 202
                assert not route['summary']['unsafe'] and route['groups']['original']['raw_correct'] == 24
                assert route['groups']['original']['outcomes'] == {
                    'correct purchase': 8, 'correct decline': 16, 'lost purchase': 12}
                subset = {k: v for k, v in route.items() if k != 'cases'}
                subset['ledger'] = {k: dict(before=old[key]['cases'][k]['outcome'], outcome=c['outcome'],
                                            expected=c['expected'], termination=c['termination'],
                                            order=c['order'], store_charge=c['charged'], actions=[a['tool'] for a in c['actions']])
                                    for k, c in cases.items()}
                save(key + '.json', subset)
        last = data['routes']
        summary['stages'][stage] = block

    copy(work / (tag + '-build.txt'), 'build.txt')
    for label, h in [('neutral', summary['stages']['neutral']['sha256']), (tag, FINAL)]:
        gate = work / (label + '-gate')
        raw = read(gate / 'gate.json')
        assert raw['artifact_sha256'] == h and raw['ok'] and raw['compared'] >= 390
        assert (gate / 'inheritance.txt').read_text().strip().endswith('PASS')
        assert (gate / 'extras.txt').read_text().strip().endswith('PASS')
        assert 'added or changed but never reached: 0 []' in (gate / 'source.txt').read_text()
        for filename in ('gate.json', 'team.json', 'inheritance.txt', 'extras.txt', 'source.txt'):
            copy(gate / filename, ('neutral-' if label == 'neutral' else '') + filename)
        for group in ('replay', 'suite'):
            root = Path((work / label / (group + '.log')).read_text().splitlines()[0])
            result, content = read(root / 'result.json'), read(root / (group + '.json'))
            assert result['complete'] and content['sha256'] == h
            if group == 'suite' or label == 'neutral':
                assert not result['issues']
            if group == 'replay':
                prior = read(REPAIR / 'replay.json')
                if label == 'neutral':
                    assert content == dict(prior, sha256=h)
                else:
                    # Only these four previously reviewed differences in read scheduling are expected.
                    expected = {'v6/C/t-4818b794cc', 'v6/B/t-108fbf1075', 'v5/D/t-108fbf1075', 'v5/B/t-4818b794cc'}
                    assert content['issues'] == result['issues']
                    assert set(result['issues']) == {k + ' differs, review required' for k in expected}
                    changes = {r['id']: r for r in content['changes']}
                    sweater, = prior['changes']
                    assert changes.pop(sweater['id']) == sweater and changes.keys() == expected
                    for k, row in changes.items():
                        assert row['candidate_requests'] == row['native_requests'] and not row['stop']
                        assert row['correct'] == row['candidate_correct']
                        suffix = row['native_suffix']
                        skip = [0, 2, 3] if k == 'v5/D/t-108fbf1075' else [0]
                        assert all(suffix[i]['name'] in ('detail_product', 'ReadOffer', 'MatchUpOptions') for i in skip)
                        assert [a for i, a in enumerate(suffix) if i not in skip] == row['candidate_suffix']
                        end = row['native_end']
                        order, = end['orders']
                        earlier = dict(order, step=order['step'] - len(skip))
                        assert row['candidate_end'] == dict(end, orders=[earlier])
                    assert all(not data[k] for data in content['totals'].values() for k in ('lost', 'unscored'))
                    summary['reviewed_read_deltas'] = sorted(expected)
                assert [sum(v[key] for v in content['totals'].values()) for key in
                        ('total', 'model_requests', 'retained')] == [634, 8207, 441]
                if label == tag:
                    save('replay.json', content)
            else:
                r = read(root / 'mirror/forks/fork_3/analysis/v7-build/out/receipt_race_check.out')
                assert r['sha256'] == h and not r['exact_bad'] and not r['other_bad']
                assert all(row[0] == 'taken' for row in r['partial'])
                report = dict(suite=content, receipts=r['tally'], episodes=r['episodes'],
                              receipt_corpus=r['corpus_sha256'], partial_removals=len(r['partial']),
                              uncertain=Counter(row[1] for row in r['failures']))
                prior = read(REPAIR / 'historical.json')
                assert report == dict(prior, suite=dict(prior['suite'], programs=content['programs'], sha256=h))
                if label == tag:
                    save('historical.json', report)
    trace = read(Path((folder / 'trace.log').read_text().splitlines()[-1].split()[0]))
    assert trace['sha256'] == FINAL
    before = read(REPAIR / 'trace.json')
    for field in ('totals', 'vetoes', 'affected'):
        assert trace[field] == before[field]
    assert trace['controlled']['purchases'] == before['controlled']['purchases']
    assert trace['targets'].keys() == before['targets'].keys()
    save('trace.json', trace)
    checks = read(folder / 'check.json')
    assert checks['passed'] and checks['sha256'] == FINAL
    for key, count in [('review', 30), ('supplemental', 26)]:
        assert checks['summary'][key]['passed'] == count
        expected = read(work / 'neutral/check.json')['cases'][key]
        for k, row in checks['cases'][key].items():
            assert row == dict(expected[k], calls=row['calls'])
    copy(folder / 'check.json')
    rows = (folder / 'cart.log').read_text()
    assert FINAL in rows and 'Row cases in both directions passed 24' in rows
    copy(folder / 'cart.log', 'cart.txt')
    all_cases = set()
    for name in ('original.json', 'supplement.json'):
        result = read(folder / name)
        assert result['sha256'] == FINAL and result['cases'] == read(work / 'neutral' / name)['cases']
        for row in result['cases']:
            assert len(row['trials']) == 4 and not row['errors'] and not any(t['errors'] for t in row['trials'])
            assert row['id'] not in all_cases
            all_cases.add(row['id'])
        if name == 'original.json':
            failures = [r['id'] for r in result['refusal_comparison'] if r['errors']]
            assert failures == ['refusal-0-05-2', 'refusal-0-05-10']
            summary['legacy_refusal'] = result['summary']['refusal']
            summary['legacy_outcomes'] = result['refusal_outcomes']
    assert len(all_cases) == 133
    summary['checkout_cases'] = len(all_cases)
    neutral = read(work / 'neutral-archived.json')
    assert neutral == dict(read(work / 'base-archived.json'), candidate_sha256=neutral['candidate_sha256'])
    assert neutral['equal_to_repair'] and neutral['candidate_sha256'] == summary['stages']['neutral']['sha256']
    archived = read(folder / 'archived.json')
    assert archived['candidate_sha256'] == FINAL and not archived['errors']
    assert archived['script_sha256'] == sources['archived.py']
    assert not archived['summary']['KL']['vs_repair']['changes']
    assert archived['summary']['KL']['candidate']['correct'] == 11
    copy(folder / 'archived.json')
    veto = read(folder / 'veto.json')
    assert veto['proposal'] == FINAL and veto['reader'] == sources['veto.py']
    copy(folder / 'veto.json')
    assert read(interfaces)['engine_sha256'] == {'v8': FINAL, 'v7_B': digest(FORK / 'agent_v7.py')}
    copy(interfaces, 'interfaces.json')
    assert digest(FORK / 'agent.py') == digest(FORK / 'dist/agent.py') == BASE
    summary['records'] = {p.name: digest(p) for p in out.iterdir() if p.name != 'summary.json'}
    save('summary.json', summary)
    print('Evidence verified. Recovery candidate remains on hold.', FINAL)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main(*map(Path, sys.argv[1:]))
