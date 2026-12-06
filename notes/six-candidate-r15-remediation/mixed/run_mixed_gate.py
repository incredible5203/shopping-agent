"""Run the R15 MIXED source-mode gate in file-disjoint shards with recorded inputs.

Usage: python3 run_mixed_gate.py <file-list> <new-output-dir> [shards]

Every listed test file runs exactly once (file-disjoint shards). Raw per-shard
pytest output is retained. Input hashes of both MIXED sources, the frozen R15
fixtures and every listed test file are recorded before and after the run.
Refuses to write into an existing directory. Development gate only; the
coordinator's authenticated source/artifact suites remain authoritative.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[3]


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def main():
    files = [line.strip() for line in Path(sys.argv[1]).read_text().splitlines() if line.strip()]
    output = Path(sys.argv[2]).resolve()
    shards = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    output.mkdir(parents=True, exist_ok=False)
    inputs = sorted(set(files) | {'implementations/mixed_adaptive/agent.py', 'implementations/mixed_adaptive/alternate.py',
                                  'tests/r15_mixed_worlds.py', 'tests/test_six_candidate_r15_mixed_acceptance.py'})
    environment = {'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONPATH': '/tmp/oro-private-test-deps', 'ORO_PARITY_ARTIFACTS': '0'}
    before = {path: digest(path) for path in inputs}
    sizes = {path: (ROOT / path).stat().st_size for path in files}
    groups = [[] for _ in range(shards)]
    load = [0] * shards
    for path in sorted(files, key=lambda item: (-sizes[item], item)):
        index = load.index(min(load))
        groups[index].append(path)
        load[index] += sizes[path]
    scratch = Path(tempfile.mkdtemp(prefix='r15-mixed-gate-'))
    started = datetime.datetime.now(datetime.timezone.utc).isoformat()

    def run(index):
        command = [sys.executable, '-m', 'pytest', '-q', '-rfE', '-o', 'cache_dir=' + str(scratch / ('cache-' + str(index))),
                   '--basetemp=' + str(scratch / ('temp-' + str(index))), *groups[index]]
        begin = time.monotonic()
        with (output / ('shard-' + str(index) + '.log')).open('x') as handle:
            result = subprocess.run(command, cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT, env={**os.environ, **environment})
        tail = (output / ('shard-' + str(index) + '.log')).read_text().strip().splitlines()[-1]
        return {'index': index, 'files': groups[index], 'returncode': result.returncode,
                'elapsed_seconds': time.monotonic() - begin, 'summary': tail}

    with ThreadPoolExecutor(shards) as executor:
        rows = list(executor.map(run, range(shards)))
    after = {path: digest(path) for path in inputs}
    record = {'started_utc': started, 'finished_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
              'python': sys.version, 'environment': environment, 'files': files, 'shards': rows,
              'inputs_before': before, 'inputs_after': after, 'inputs_stable': before == after}
    (output / 'gate.json').write_text(json.dumps(record, indent=2) + '\n')
    for row in rows:
        print(row['index'], row['returncode'], round(row['elapsed_seconds']), row['summary'], flush=True)
    print(json.dumps({'inputs_stable': before == after, 'output': str(output)}))


if __name__ == '__main__':
    main()
