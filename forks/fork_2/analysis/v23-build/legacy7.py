"""Run seven unmodified pre-repair v22 suites from Git, including their old fixtures."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

REV = 'dd58245f9'
SUITES = dict(basket=83, checkout=41, checkout_holdout=7, refusal_store=10, refresh_correction=30,
              spending_correction=24, review_correction=26)
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('agent', type=Path)
parser.add_argument('p2', type=Path)
parser.add_argument('out', type=Path)
args = parser.parse_args()
out = args.out.resolve()
out.mkdir(parents=True, exist_ok=True)
source = args.agent.resolve()
p2 = args.p2.resolve()
src_hash = sha256(source.read_bytes()).hexdigest()
assert (p2 / 'p2-false-price-checks.json').is_file()
with tempfile.TemporaryDirectory() as work:
    fork = Path(work) / 'forks/fork_2'
    files = ['analysis/v21-instruments/fixture_store.py', 'checks/finish.py']
    files += [f'checks/v22_{suite}.py' for suite in SUITES]
    for name in files:
        dest = fork / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(subprocess.check_output(['git', 'show', REV + ':forks/fork_2/' + name]))
    def run(suite):
        cmd = [sys.executable, '-I', '-B', str(fork / 'checks' / f'v22_{suite}.py'), str(source)]
        if suite == 'review_correction':
            cmd.append(str(p2))
        if suite == 'spending_correction':
            cmd += ['--paid-evidence', str(p2)]
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        (out / ('old-' + suite)).write_text(result.stdout)
        lines = result.stdout.splitlines()
        passed = sum(s.startswith(('ok ', 'PASS ')) for s in lines)
        failures = [s for s in lines if s.startswith(('BAD ', 'FAIL '))]
        complete = (passed + len(failures) == SUITES[suite] and result.returncode == int(bool(failures)))
        row = dict(name=suite, passed=passed, cases=SUITES[suite], complete=complete,
                   result=result.returncode, failures=failures)
        print(json.dumps(row), flush=True)
        return row
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(run, SUITES))
assert src_hash == sha256(source.read_bytes()).hexdigest()
report = dict(sha256=src_hash, reference=REV, passed=sum(r['passed'] for r in rows),
              cases=sum(SUITES.values()), complete=all(r['complete'] for r in rows), suites=rows)
(out / 'summary.json').write_text(json.dumps(report, indent=2) + '\n')
print(f"{report['passed']}/{report['cases']}, complete={report['complete']} {src_hash}")
raise SystemExit(2 if not report['complete'] else int(report['passed'] != report['cases']))
