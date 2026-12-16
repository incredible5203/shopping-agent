"""Verify and summarize the exact v8 build, replay and checkout evidence before inference."""
from collections import Counter
import json
from pathlib import Path
import subprocess as sp
import sys
import argparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paid import B, F, HERE, OUT, PY, SHA, SOURCE, digest, read

PARITY = '6b1c4ef70266c50674ea813b8d8aaef850bdb82e6ff1afc272001a3103ab5e19'


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def verified(folder, name, sha):
    result = read(folder / 'result.json')
    assert result['complete'] and not result['issues'] and result['sha256'] == sha
    # The runner inventories every regression*.py, including independent trace tools.
    # Require the runner, shared inputs and every program used by this invocation.
    required = ['regression.py', 'regression_inputs.py']
    required += ['regression_replay.py'] if name == 'replay.json' else ['regression_suite.py', 'regression_receipts.py']
    for program in required:
        assert digest(HERE / program) == result['runner'][program], program
    report = read(folder / name)
    assert report['sha256'] == sha
    return report


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('work', type=Path)
    p.add_argument('parity')
    p.add_argument('replay')
    p.add_argument('suite')
    p.add_argument('--preflight', action='store_true', help='Without originality, do not issue offline.json')
    args = p.parse_args()
    w = args.work
    checks = {}
    src = SOURCE.read_bytes()
    assert len(src) == 899217 and src.decode('utf-8').encode() == src
    assert digest(SOURCE) == digest(F / 'dist/agent.py') == SHA and digest(F / 'agent_v7.py') == B
    sp.run([*PY, HERE / 'make_v8.py', w / 'rebuilt.py'], check=True)
    assert digest(w / 'rebuilt.py') == SHA
    checks['build'] = True
    reports = w / 'regression'
    parity = verified(reports / PARITY / args.parity, 'replay.json', PARITY)
    assert parity['parity'] and not parity['changes'] and not parity['issues']
    replay = verified(reports / SHA / args.replay, 'replay.json', SHA)
    assert not replay['parity'] and not replay['issues']
    for spec in (parity, replay):
        totals = spec['totals'].values()
        assert sum(t['total'] for t in totals) == 634
        assert sum(t['model_requests'] for t in totals) == 8207
        assert sum(t['retained'] for t in totals) == 441
        assert all(t['unscored'] == t['lost'] == t['gained'] == 0 for t in totals)
    target, = replay['changes']
    assert target['cell'] == 'KL3' and target['common_store_calls'] == 92
    assert target['candidate_end']['declines'] and not target['candidate_end']['orders']
    checks.update(parity=True, replay=True)
    save('parity.json', parity)
    save('replay.json', replay)
    folder = reports / SHA / args.suite
    suite = verified(folder, 'suite.json', SHA)
    assert not suite['fixtures_only'] and suite['checks'] and all(suite['checks'].values())
    receipts = read(folder / 'mirror/forks/fork_3/analysis/v7-build/out/receipt_race_check.out')
    assert receipts['sha256'] == SHA and receipts['episodes'] == 18720
    assert len(receipts['partial']) == 32 and all(r[0] == 'taken' for r in receipts['partial'])
    assert len(receipts['failures']) == 40 and not receipts['exact_bad'] and not receipts['other_bad']
    assert receipts['tally']['v6 taken (store-taken additions)'] == 40805
    assert receipts['tally']['   repeated: v6 taken'] == 1307
    assert receipts['tally']['   exact: v6 taken with the exact map'] == 12345
    save('historical.json', dict(suite=suite, receipts=receipts['tally'], episodes=receipts['episodes'],
                                 receipt_corpus=receipts['corpus_sha256'], partial_removals=len(receipts['partial']),
                                 uncertain=Counter(row[1] for row in receipts['failures'])))
    checks.update(historical=True, receipts=True)
    runs, files = [], {}
    for name in ('checkout', 'review'):
        source_file = w / (name + '.json')
        base_file = w / ('baseline_' + ('checkout' if name == 'checkout' else 'checkout_review') + '.json')
        actual, base = read(source_file), read(base_file)
        assert actual['sha256'] == SHA and actual['passed'] and base['sha256'] == B
        assert base['inputs'] == actual['inputs']
        for filename, known in actual['inputs'].items():
            assert digest(Path(filename)) == known, filename
        files.update({p.name: digest(p) for p in (source_file, base_file)})
        if name == 'checkout':
            assert all(actual['summary'][key]['passed'] == n == actual['summary'][key]['total']
                       for key, n in dict(checkout=21, additive=9, extended=71, variants=16, refusal=36).items())
            refusal = actual['refusal_outcomes']
            assert refusal['baseline'] == refusal['candidate']
            assert len(actual['refusal_comparison']) == 36 and not any(r['errors'] for r in actual['refusal_comparison'])
        for row, old in zip(actual['cases'], base['cases'], strict=True):
            assert row['id'] == old['id'] and row['expected'] == old['expected']
            assert not row['errors'] and len(row['trials']) == 4 and all(not t['errors'] for t in row['trials'])
            trial = row['trials'][0]
            runs.append(dict(id=row['id'], case=row['case'], expected=row['expected'], baseline_pass=not old['errors'],
                             trials=4, terminal=trial['terminal'], purchases=trial['purchases']))
        checks[name] = True
    assert len({r['id'] for r in runs}) == len(runs) == 133
    trace = sp.check_output([*PY, HERE/'cart_evidence.py', SOURCE, SHA], text=True)
    assert 'Row cases in both directions passed 24' in trace
    (OUT / 'cart.txt').write_text(trace)
    checks['rows'] = True
    save('cases.json', dict(sha256=SHA, results=runs, refusals=refusal, files=files))
    print('Functional evidence verified', len(runs), 'cases,', len(runs)*4, 'trials')
    if args.preflight:
        return
    gate = read(OUT / 'gate.json')
    assert gate['ok'] and gate['artifact_sha256'] == SHA and gate['artifact_bytes'] == len(src)
    for name in ('extras', 'inheritance'):
        assert (OUT / (name+'.txt')).read_text().strip().endswith('PASS')
    team = read(OUT / 'team.json')
    assert team['rows'] and all('error' not in row for row in team['rows'])
    comparison = (OUT / 'source.txt').read_text()
    assert SHA[:12] in comparison and 'added or changed but never reached: 0 []' in comparison
    checks['public_and_team'] = True
    paths = [OUT / f for f in ('gate.json', 'inheritance.txt', 'extras.txt', 'team.json', 'source.txt',
                               'cases.json', 'cart.txt', 'replay.json', 'parity.json', 'historical.json',
                               'trace.json', 'interfaces.json')]
    save('offline.json', dict(sha256=SHA, bytes=len(src), checks=checks, complete=True, raw_team_ok=team['ok'],
                              inherited_overlap='Reviewed separately in inheritance.txt and extras.txt',
                              evidence={p.name: digest(p) for p in paths},
                              commands={p.name: digest(p) for p in HERE.glob('*.py')}))
    print('Offline evidence verified. This is not release clearance.')


if __name__ == '__main__':
    main()
