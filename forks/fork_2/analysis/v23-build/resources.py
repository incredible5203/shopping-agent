"""Reproduce the v22 wording, prior independent checks and resource comparison for v23.

From private/oro, run this script with python3 -I -B and the candidate, its
SHA-256 and the archived v22-cart-evidence final/second-holdout-runner.py.
Redirect standard output to a JSON file. All model responses are local.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import runpy
from statistics import median
import subprocess
import sys
import tempfile

fork = Path('forks/fork_2').resolve()
archive = fork / 'analysis/v22-plan'
checks = fork / 'checks'
source22 = fork / 'agent_v22.py'
base = 'd5d5f377e488e7ac6f6e35faee6253cbdd857dd743772a43fe99af989ba560f9'
previous = '59cc4d26b7713c2cfb1d27efab7fd61841fd1e759c872e85740979f051ee2b5e'
prior_digest = '5d088da1e14e2672f8fe22918714b87cdf1bcbfdbf3aa79a9e2ae4c87e9bdf9f'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def wording(source):
    library = runpy.run_path(str(checks / 'v22_cart_consent_repair.py'))
    record = archive / 'cart-repair-verification-Codex.json'
    assert digest(record) == '760d2f73f2a1057c8557baa03d261ab110603293e495428562a750a7b6e199cc'
    cases = json.loads(record.read_text())['approval_wording']
    assert len(cases) == 8
    for case in cases:
        ep, store = library['setup'](source, [library['EXPLICIT']], left=2, replies=[case['reply']])
        ep.send([(1, '', case['text'])], floor=1)
        ep.bare_finish()
        want = case['outcome'] == 'bought'
        actual = store.ended
        orders = [c for c in store.calls if c.startswith('checkout')]
        ok = (actual == (case['outcome'], {library['BLUE']: 1} if want else {})
              and store.messages == [case['text']] and orders == (['checkout 150'] if want else [])
              and ep.finished and ep.left() == 0 and not ep.model_rows)
        yield dict(**case, actual=actual, calls=store.calls, ok=ok)


def prior(runner, source, pin):
    assert digest(runner) == prior_digest and digest(source) == pin
    raw = runner.read_text()
    assert raw.count(previous) == 1
    with tempfile.TemporaryDirectory(prefix='consent-final-', dir=Path(__file__).parent) as scratch:
        copy = Path(scratch) / 'consent-final-run.py'
        copy.write_text(raw.replace(previous, pin))
        assert copy.read_text().replace(pin, previous) == raw
        run = subprocess.run([sys.executable, '-I', '-B', str(copy), str(source)],
                             text=True, capture_output=True, timeout=100)
        rows = run.stdout.splitlines()
        assert len(rows) == 9, run.stderr
        assert run.returncode in (0, 1)
        for row in rows[:-1]:
            label, detail = row.split(' {', 1)
            outcome, title = label.split(' ', 1)
            yield dict(case=title, ok=outcome == 'PASS', **json.loads('{' + detail))


def resources(source):
    original = archive / 'cart-resources-Codex.py'
    assert digest(original) == 'a98f911042f338baead66482a6b12fa82d0bdb45d322d2f8620153f6c062afd0'
    bench = runpy.run_path(str(original))
    lib = runpy.run_path(str(checks / 'v22_cart_combined_holdout.py'))
    agents = [lib['F']['load'](str(path)) for path in (source22, source)]
    prices = next(p[:3] for f, p in lib['cases'](base, False) if f.__name__ == 'transfer')
    assert prices == (309, 229, 12) and len(bench['CASES']) == 9
    for case in bench['CASES']:
        results, times, peaks = {}, [[], []], [[], []]
        for run in range(-1, bench['TIMED'] + bench['TRACED']):
            trace = run >= bench['TIMED']
            for index in ((1, 0) if run % 2 else (0, 1)):
                row, value = bench['trial'](lib, agents[index], prices, case, trace)
                assert results.setdefault(index, row) == row, (case, index)
                if run >= 0:
                    (peaks if trace else times)[index].append(value)
        reference, candidate = results[0], results[1]
        ok = (reference == candidate and candidate['expected_dispatch'] and len(candidate['messages']) == 1
              and candidate['review_passes'] == (2 if case.startswith('early') else 1))
        for index, row in results.items():
            row.update(median_us=round(median(times[index])/1000), max_us=round(max(times[index])/1000),
                       peak_bytes=max(peaks[index]))
        delta = {key: candidate[key] - reference[key] for key in
                 ('store_calls', 'model_calls', 'prompt_bytes', 'median_us', 'max_us', 'peak_bytes')}
        yield case, dict(v22=reference, v23=candidate, delta=delta,
                         ok=ok and delta['peak_bytes'] < 64*1024*1024)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('pin')
    parser.add_argument('second_holdout', type=Path)
    args = parser.parse_args()
    source = args.source.resolve()
    assert digest(source22) == base and digest(source) == args.pin
    report = dict(v22_sha256=base, v23_sha256=args.pin, prior_runner_sha256=prior_digest,
                  python=platform.python_version(), method=[
                      'Prior holdout changes the SHA-256 pin on a temporary copy only.',
                      'Use the original v22 timeline and transfer seed of 309 and 229 cents with a shift of 12.',
                      'Each arm has one warmup, nine timed trials with alternating order and three separate traced trials.',
                      'Wall times include the scripted replies and exclude setup. Max is the largest of the nine observations.',
                      'Peak is the largest additional traced Python allocation in bytes, excluding process RSS.',
                      'Deltas subtract v22. Prompt bytes sum UTF-8 message contents received by local scripts.'])
    report['wording'] = list(wording(source))
    report['prior'] = list(prior(args.second_holdout, source, args.pin))
    report['cases'] = dict(resources(source))
    report['passed'] = {key: sum(bool(row['ok']) for row in rows)
                        for key, rows in (('wording', report['wording']), ('prior', report['prior']),
                                          ('resources', report['cases'].values()))}
    assert digest(source22) == base and digest(source) == args.pin
    print(json.dumps(report, indent=2))
    return int(report['passed'] != dict(wording=8, prior=8, resources=9))


if __name__ == '__main__':
    raise SystemExit(main())
