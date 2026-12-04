"""Read-only bounded replay of inspected round-eight MULTI probes."""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
PROBES = ROOT / 'notes/review-evidence/wesley-probes/round8-e139b4b/multi'
SOURCES = ['implementations/multi_optimizer/agent.py', 'implementations/multi_optimizer/alternate.py']
ARTIFACTS = ['miners/02_multi_optimizer/agent.py', 'miners/02_multi_optimizer/agent_v1.py']


def signature(path):
    raw = path.read_bytes()
    return {'path': str(path.relative_to(ROOT)), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def run(job):
    mode, script = job
    name = script.stem
    args = ['400', '0'] if name == 'q08_oracle' else ['0', '3'] if name == 'q09_cpu_slice' else []
    command = [sys.executable, str(script), *args]
    env = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'PROBE_AGENT': ','.join(SOURCES if mode == 'source' else ARTIFACTS)}
    if name == 'q09_cpu_slice':
        env['Q08_BIG'] = '1'
    try:
        result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, timeout=180 if name == 'q08_oracle' else 60)
        stdout, stderr, status = result.stdout, result.stderr, result.returncode
    except subprocess.TimeoutExpired as exc:
        stdout, stderr, status = exc.stdout or b'', exc.stderr or b'', 'timeout'
    output = OUT / (mode + '-' + name + '.out')
    error = OUT / (mode + '-' + name + '.err')
    output.write_bytes(stdout)
    error.write_bytes(stderr)
    return {'mode': mode, 'probe': signature(script), 'arguments': args, 'returncode': status,
            'stdout': signature(output), 'stderr': signature(error)}


if __name__ == '__main__':
    originals = [signature(p) for p in sorted(PROBES.rglob('*')) if p.is_file()]
    targets = [signature(ROOT / p) for p in SOURCES + ARTIFACTS]
    scripts = [p for p in sorted(PROBES.glob('*.py')) if p.name != 'h7.py']
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        records = list(pool.map(run, [(mode, script) for script in scripts for mode in ('source', 'artifact')]))
    current = [signature(ROOT / p['path']) for p in originals]
    record = {'review_commit': '893637e914600cf1c35787242631e1c14b738951',
              'source_input_commit': 'd017022438be9dd40bcf8b6ae7ce965fa1774b50',
              'delivery_commit': 'e139b4b', 'targets': targets, 'published_inputs': originals,
              'published_inputs_unchanged': current == originals,
              'records': records, 'archived_sources_executed': False, 'live_calls': False}
    (OUT / 'replay.json').write_text(json.dumps(record, indent=2) + '\n')
    print(json.dumps({'processes': len(records), 'published_inputs_unchanged': current == originals,
                      'nonzero': [r for r in records if r['returncode'] != 0]}, indent=2))
