"""Verify the offline evidence for the post-review v8 candidate. Run from private/oro."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
OUT = HERE / 'out'
OLD = HERE.parent / 'v8-build'
sys.path.insert(0, str(OLD))
from collect import verified
from paid import B, SHA as PAID, SOURCE, F, PY, digest, read

CANDIDATE = '65c01170c590a3d70f2c04b8f8af3c7b9e4cb08eeee2930ab81e2cb586e937c2'
NEUTRAL = 'f5cf5afae3120e382ab0368ac7d4bb7c5ce2d263b040c01275a2c7d8830bf90d'


def save(name, value):
    (OUT / name).write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')


def cases(work):
    base = read(work / 'baseline.json')
    result = read(work / 'check.json')
    assert result['inputs'] == base['inputs'] and result['modes'] == base['modes']
    assert base['check_sha256'] == result['check_sha256'] == digest(HERE / 'check.py')
    assert result['passed'] and result['sha256'] == CANDIDATE and base['sha256'] == PAID
    for name, known in result['inputs'].items():
        assert digest(Path(name)) == known, name
    for group, n, before in [('review', 30, 8), ('supplemental', 26, 12)]:
        assert base['summary'][group]['passed'] == before
        assert base['cases'][group].keys() == result['cases'][group].keys()
        assert len(result['cases'][group]) == result['summary'][group]['passed'] == n
        assert len(result['modes']) == 4 and not result['summary'][group]['failed']
        assert all(r['outcome'] == 'ok' for r in result['cases'][group].values())
    calls = Counter()
    for group in result['cases'].values():
        for row in group.values():
            calls.update({key.split('@')[0]: count for key, count in row['calls'].items()})
    assert all(calls[k] > 0 for k in ('_cart_modes', 'combined_units', 'split_allowed', 'cart_prices'))
    for name in ['baseline.json', 'check.json']:
        (OUT / name).write_bytes((work / name).read_bytes())
    # Compare every original target and observed terminal against the paid build.
    prior = read(OLD / 'out/final/cases.json')
    runs, revisions = [], set()
    for name in ['original', 'supplement']:
        data = read(work / (name + '.json'))
        assert data['passed'] and data['sha256'] == CANDIDATE
        revisions.add(data['revision'])
        for path, sha in data['inputs'].items():
            assert digest(Path(path)) == sha, path
        if name == 'original':
            refusals = data['refusal_outcomes']
            assert refusals == prior['refusals'] and refusals['baseline'] == refusals['candidate']
            assert len(data['refusal_comparison']) == 36 and not any(r['errors'] for r in data['refusal_comparison'])
        for row in data['cases']:
            assert len(row['trials']) == 4 and not row['errors'] and not any(t['errors'] for t in row['trials'])
            trial = row['trials'][0]
            runs.append(dict(id=row['id'], case=row['case'], expected=row['expected'], trials=4,
                             terminal=trial['terminal'], purchases=trial['purchases']))
    assert len({r['id'] for r in runs}) == len(runs) == 133
    changes = []
    for a, b in zip(prior['results'], runs, strict=True):
        assert all(a[k] == b[k] for k in ('id', 'case', 'expected', 'trials'))
        if (a['terminal'], a['purchases']) != (b['terminal'], b['purchases']):
            changes.append(b)
    rows = subprocess.check_output([*PY, OLD / 'cart_evidence.py', SOURCE, CANDIDATE], text=True)
    assert 'Row cases in both directions passed 24' in rows
    (OUT / 'cart.txt').write_text(rows)
    save('controls.json', dict(sha256=CANDIDATE, prior=prior['sha256'], cases=len(runs), trials_per_case=4,
                              source_revisions=sorted(revisions), review_and_supplement_calls=calls,
                              changed_outcomes=changes, refusal_comparisons=36, refusal_outcomes=refusals,
                              prior_cases_sha256=digest(OLD / 'out/final/cases.json')))


def history(work, neutral):
    def folder(log):
        return Path(log.read_text().splitlines()[0])

    prior = read(OLD / 'out/final/replay.json')
    for log, sha in [(neutral, NEUTRAL), (work / 'replay.log', CANDIDATE)]:
        replay = verified(folder(log), 'replay.json', sha)
        assert replay == dict(prior, sha256=sha)
        assert sum(t['retained'] for t in replay['totals'].values()) == 441
        assert sum(t['model_requests'] for t in replay['totals'].values()) == 8207
        assert sum(t['total'] for t in replay['totals'].values()) == 634
        changed, = replay['changes']
        assert changed['cell'] == 'KL3' and changed['common_store_calls'] == 92
        assert changed['candidate_end']['declines'] and not changed['candidate_end']['orders']
    save('replay.json', replay)
    root = folder(work / 'suite.log')
    suite = verified(root, 'suite.json', CANDIDATE)
    assert not suite['fixtures_only'] and suite['checks'] and all(suite['checks'].values())
    r = read(root / 'mirror/forks/fork_3/analysis/v7-build/out/receipt_race_check.out')
    assert r['sha256'] == CANDIDATE and not r['exact_bad'] and not r['other_bad']
    assert all(row[0] == 'taken' for row in r['partial'])
    report = dict(suite=suite, receipts=r['tally'], episodes=r['episodes'], receipt_corpus=r['corpus_sha256'],
                  partial_removals=len(r['partial']), uncertain=Counter(row[1] for row in r['failures']))
    old = read(OLD / 'out/final/historical.json')
    assert report == dict(old, suite=dict(old['suite'], programs=suite['programs'], sha256=CANDIDATE))
    save('historical.json', report)
    trace = read(Path((work / 'trace.log').read_text().splitlines()[-1].split()[0]))
    assert trace['sha256'] == CANDIDATE and trace['script_sha256'] == digest(OLD / 'regression_trace.py')
    prior = read(OLD / 'out/final/trace.json')
    for k in ('totals', 'vetoes', 'affected'):
        assert trace[k] == prior[k]
    assert trace['targets'].keys() == prior['targets'].keys()
    for key, target in trace['targets'].items():
        expected = prior['targets'][key]
        assert target.keys() == expected.keys()
        # The call stacks embed source line numbers. Verify all recorded outcomes.
        assert all(target[k] == expected[k] for k in target.keys() - {'live', 'snapshot'})
    assert trace['controlled']['purchases'] == prior['controlled']['purchases']
    save('trace.json', trace)
    kl = read(work / 'kl_replay.json')
    assert kl['script_sha256'] == digest(HERE / 'replay_kl.py')
    assert kl['candidate_sha256'] == CANDIDATE and kl['paid_sha256'] == PAID
    assert kl['diagnostic_only'] and not kl['phase_pass_eligible'] and kl['candidate'] == kl['reference']
    assert kl['candidate']['identical'] == 22 and kl['candidate']['correct'] == 11
    save('kl_replay.json', kl)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('neutral_log', type=Path)
    parser.add_argument('--functional-only', action='store_true')
    args = parser.parse_args()
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / 'rebuilt.py'
        subprocess.run([*PY, HERE / 'build.py', f], check=True)
        assert digest(f) == digest(SOURCE) == CANDIDATE and digest(F / 'agent_v7.py') == B
        assert f.stat().st_size == 898028 and NEUTRAL in (OUT / 'build.txt').read_text()
    cases(args.work)
    history(args.work, args.neutral_log)
    print('Functional checks complete. The KL hold remains.')
    if args.functional_only:
        return
    gate = read(OUT / 'gate.json')
    assert gate['ok'] and gate['artifact_sha256'] == digest(F / 'dist/agent.py') == CANDIDATE
    assert gate['artifact_bytes'] == SOURCE.stat().st_size and gate['compared'] >= 390
    for name in ['inheritance.txt', 'extras.txt']:
        assert (OUT / name).read_text().strip().endswith('PASS')
    team = read(OUT / 'team.json')
    assert team['rows'] and all('error' not in row for row in team['rows'])
    comparison = (OUT / 'source.txt').read_text()
    assert CANDIDATE[:12] in comparison and 'added or changed but never reached: 0 []' in comparison
    save('summary.json', dict(sha256=CANDIDATE, bytes=SOURCE.stat().st_size, paid_source=PAID,
                              neutral_sha256=NEUTRAL, raw_team_ok=team['ok'], release='HOLD',
                              evidence={p.name: digest(p) for p in sorted(OUT.iterdir()) if p.name != 'summary.json'},
                              scripts={p.name: digest(p) for p in sorted(HERE.glob('*')) if p.suffix in ('.py', '.sh')}))
    print('Verified artifact and comparison reports.')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
