"""Rebuild V1 and H in temporary files and compare the offline checks on the same recorded inputs."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[3]
FORK = ROOT / 'forks/fork_2'
DATA = ROOT / 'notes/qualifying-replica/data'
SOURCE = FORK / 'agent_v12.py'
TARGET = FORK / 'agent_v13.py'
GEN = FORK / 'analysis/e2-judge'
EVAL = FORK / 'eval'
CAT = DATA / 'catalogue.jsonl.gz'
PYTHON = [sys.executable, '-B', '-I']


def rebuild(temp):
    v1, both = temp / 'before_h.py', temp / 'combined.py'
    for tool, src, dst in [('make_v1', SOURCE, v1), ('make_h', v1, both)]:
        subprocess.run([*PYTHON, GEN / (tool + '.py'), src, dst], cwd=ROOT, check=True)
    reference = TARGET.read_bytes()
    print('v13', len(reference), sha256(reference).hexdigest())
    assert len(reference) == 790036
    assert sha256(reference).hexdigest() == 'e40decee0d44fadcb00ab5f0950e017828760bdecbab67c815e601f4037a2975'
    for copy in (both, FORK / 'agent.py', FORK / 'dist/agent.py',
                 *(next(EVAL.glob(f'run{n}-*/artifacts/X0-e40decee.py')) for n in (66, 67))):
        assert copy.read_bytes() == reference, copy
    return v1


def arguments(name):
    if name in ('check_overrule', 'choose_told', 'decline_tasks', 'decline_verify',
                'late_buy', 'near_hold_cases', 'reading'):
        return [CAT]
    if name in ('hidden_needs', 'value_match'):
        return [next((ROOT / 'forks/fork_1/eval').glob('run25-*/calls.jsonl')), DATA / 'tasks.json.gz', CAT]
    if name == 'brief_conflicts':
        return [next(EVAL.glob(f'run{n}-*')) for n in range(25, 39)]
    if name == 'cost_replay':
        return [next(EVAL.glob(f'run{n}-*')) for n in (64, 65, 66, 67)]
    return []


def run_pair(job):
    check, agents = job
    results = []
    for path in agents:
        proc = subprocess.run([*PYTHON, check, path, *arguments(check.stem)], text=True,
                              cwd=ROOT, capture_output=True, timeout=1200 if check.stem == 'vocab_binding' else 300)
        clean = re.sub(r"('at': )\d+\.\d+", r"\1<TIME>", proc.stdout)
        error = proc.stderr.strip().splitlines()[-1:] if proc.returncode else []
        results.append((proc.returncode, clean, error))
    labels = [r[2][0] if r[2] else (r[1].strip().splitlines() or ['empty'])[-1] for r in results]
    return (check.stem, [r == results[-1] for r in results[:-1]], labels)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jobs', type=int, default=3)
    args = parser.parse_args()
    checks = sorted(c for c in (FORK / 'checks').glob('*.py') if c.stem not in
                    ('lead_allocation', 'race_shopper', 'held_back_reveals', 'subject_shopper'))
    with tempfile.TemporaryDirectory() as temp, ThreadPoolExecutor(max_workers=args.jobs) as pool:
        v1 = rebuild(Path(temp))
        jobs = [pool.submit(run_pair, (c, (SOURCE, v1, TARGET))) for c in checks]
        results = []
        for job in as_completed(jobs):
            name, same, labels = job.result()
            results.append((name, same))
            print(name, 'same' if same[0] else 'different', 'H unchanged' if same[1] else 'check H',
                  ' | '.join(label[:105] for label in labels), flush=True)
    print('checks', len(results), 'changed v12 to v13', sum(not x[1][0] for x in results),
          'changed by H', sum(not x[1][1] for x in results))


if __name__ == '__main__':
    main()
