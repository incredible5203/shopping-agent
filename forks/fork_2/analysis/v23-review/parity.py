"""Compare the reduced trials with unchanged v23. Run from private/oro."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys


folder = Path(__file__).resolve().parent
fork = Path('forks/fork_2')
checks = fork / 'checks'
source = fork / 'agent.py'
pin = '3eb3572b7d6ec76730a0ffa916c86b396a4196a082ca17a59668622ec105dda9'
agents = {'base': source, **{name: Path(sys.argv[1])/(name+'.py') for name in ('D','R','DR','L','DRL')}}
hashes = {k: sha256(p.read_bytes()).hexdigest() for k, p in agents.items()}
assert hashes['base'] == pin
specs = {k: [checks/(k+'.py')] for k in (
    'v23_choice v23_consent v23_review v23_routes v23_holdout v22_cart_amount_repair '
    'v22_cart_consent_repair v22_cart_count_views v22_cart_dispatch_repair v22_basket v22_checkout '
    'v22_mutation_quotes v22_refusal_store v22_refresh_correction v22_checkout_holdout v21_cases '
    'interview process_steps finish_rule purchase_validation review_v10_cases silent_search '
    'caps budgets approval_proof').split()}
specs['v23_holdout'] += ['--seed', pin]
specs['focused'] = [fork/'analysis/v22-plan/followup-probes-Codex.py', '--v23-judge', '--check']
specs['counterexamples'] = [folder/'impact.py']


def compare(item):
    key, (script, *args) = item
    runs = {}
    outputs = {}
    for tag, path in agents.items():
        cmd = [sys.executable, '-IB', script, path, *args]
        run = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=360)
        txt = run.stdout.decode()
        metrics = []
        if key == 'v22_basket':
            for line in txt.splitlines():
                if '"seconds":' in line:
                    details = json.loads(line.split(' | ', 1)[1])
                    metrics.append([details['peak_bytes'], details['seconds']])
            txt = re.sub(r'"seconds": [\d.e+-]+', '"seconds": <time>', txt)
        if key == 'v23_holdout':
            first, rest = txt.split('\n', 1)
            head = json.loads(first)
            assert head['seed'] == pin and head['source'] == hashes[tag]
            txt = rest
        txt = txt.replace(hashes[tag], '<source>').replace(str(path.resolve()), '<path>').replace(str(path), '<path>')
        outputs[tag] = txt
        assert 'Traceback (most recent call last)' not in txt, (key, tag, txt[-600:])
        info = dict(exit=run.returncode, lines=len(txt.splitlines()), digest=sha256(txt.encode()).hexdigest())
        if metrics:
            info['peak_bytes_and_seconds'] = metrics
        if tag == 'base' or outputs['base'] != txt:
            info['summary'] = txt.splitlines()[-1][:150]
        runs[tag] = info
    differences = [tag for tag in agents if (runs[tag]['exit'], outputs[tag]) != (runs['base']['exit'], outputs['base'])]
    return dict(check=key, differences=differences, runs=runs)


with ThreadPoolExecutor(5) as pool:
    records = list(pool.map(compare, specs.items()))
assert all(sha256(path.read_bytes()).hexdigest() == hashes[tag] for tag, path in agents.items())
print(json.dumps(dict(hashes=hashes, records=records), indent=1))
if any(row['differences'] for row in records):
    raise SystemExit(1)
