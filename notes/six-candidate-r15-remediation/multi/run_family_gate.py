"""R15 MULTI source-mode family gate: file-disjoint shards, exact node identities.

Usage: run_family_gate.py LABEL FILE_LIST [SHARDS]. Writes only a new directory
LABEL beside this script (refuses to overwrite). Records the command, the exact
collected node list, per-shard JUnit/raw logs and SHA-256 of every executable
input before and after the run. Source mode is required.
"""
from __future__ import annotations

from collections import Counter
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
import xml.etree.ElementTree as ET

from _pytest.junitxml import bin_xml_escape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def inputs():
    paths = sorted((ROOT / 'implementations').glob('*/*.py')) + sorted((ROOT / 'tests').glob('*.py'))
    paths += [ROOT / 'prepare_miners.py', ROOT / 'prepare_six_miners.py']
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


def main():
    label, listing = sys.argv[1], Path(sys.argv[2])
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    assert os.environ.get('ORO_PARITY_ARTIFACTS') == '0' and label.replace('-', '').isalnum()
    out = HERE / label
    out.mkdir(exist_ok=False)
    files = [line.strip() for line in listing.read_text().splitlines() if line.strip()]
    (out / 'files.txt').write_text('\n'.join(files) + '\n')
    scratch = Path(tempfile.mkdtemp(prefix='r15-multi-gate-'))
    record = {'label': label, 'cwd': str(ROOT), 'python': sys.version, 'files': files,
              'head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
              'environment': {k: os.environ.get(k) for k in ('ORO_PARITY_ARTIFACTS', 'PYTHONPATH', 'PYTHONDONTWRITEBYTECODE')},
              'before': inputs(), 'started_utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}

    def collect(paths, name):
        command = [sys.executable, '-m', 'pytest', '--collect-only', '-q', '-p', 'no:cacheprovider', *paths]
        with (out / (name + '-collection.log')).open('xb') as handle:
            run = subprocess.run(command, cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT)
        nodes = [l for l in (out / (name + '-collection.log')).read_text().splitlines() if l.startswith('tests/') and '::' in l]
        assert run.returncode == 0 and nodes and len(nodes) == len(set(nodes)), name
        return nodes

    nodes = collect(files, 'all')
    groups = Counter(node.split('::', 1)[0] for node in nodes)
    shards = [{'paths': [], 'nodes': []} for _ in range(count)]
    for path, size in sorted(groups.items(), key=lambda row: (-row[1], row[0])):
        shard = min(shards, key=lambda row: len(row['nodes']))
        shard['paths'].append(path)
        shard['nodes'].extend(n for n in nodes if n.split('::', 1)[0] == path)

    def execute(index):
        shard = shards[index]
        name = 'shard-' + str(index)
        collected = collect(shard['paths'], name)
        assert sorted(collected) == sorted(shard['nodes']), name
        xml = out / (name + '.xml')
        command = [sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '--basetemp=' + str(scratch / name),
                   '--junitxml=' + str(xml), *shard['paths']]
        started = time.monotonic()
        with (out / (name + '.log')).open('xb') as handle:
            run = subprocess.run(command, cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT)
        cases = ET.parse(xml).getroot().findall('.//testcase')
        expected = []
        for node in collected:
            prefix, bracket, parameters = node.partition('[')
            parts = prefix.split('::')
            classname = parts[0][:-3].replace('/', '.') + ('.' + '.'.join(parts[1:-1]) if len(parts) > 2 else '')
            expected.append((bin_xml_escape(classname), bin_xml_escape(parts[-1] + bracket + parameters)))
        actual = [(case.get('classname'), case.get('name')) for case in cases]
        failed = [case.get('classname') + '::' + case.get('name') for case in cases if case.find('failure') is not None or case.find('error') is not None]
        return {'index': index, 'command': command, 'returncode': run.returncode, 'elapsed_seconds': time.monotonic() - started,
                'paths': shard['paths'], 'collected': len(collected), 'executed': len(cases),
                'exact_identities': Counter(actual) == Counter(expected),
                'failures': sum(c.find('failure') is not None for c in cases), 'errors': sum(c.find('error') is not None for c in cases),
                'skipped': sum(c.find('skipped') is not None for c in cases), 'failed_nodes': failed}

    with ThreadPoolExecutor(max_workers=count) as pool:
        rows = list(pool.map(execute, range(count)))
    record.update(shards=rows, collected=len(nodes), after=inputs(),
                  finished_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    record['inputs_stable'] = record['before'] == record['after']
    # Other families' agents edit their own sources concurrently; MULTI
    # stability covers the multi sources and every test/helper module.
    scoped = [k for k in record['before'] if k.startswith('implementations/multi_optimizer/') or k in files or k == 'tests/r15_multi_worlds.py']
    record['multi_and_tests_stable'] = all(record['before'][k] == record['after'].get(k) for k in scoped)
    record['changed_during_run'] = sorted(k for k in record['before'] if record['before'][k] != record['after'].get(k))
    record['counts'] = {key: sum(row[key] for row in rows) for key in ('executed', 'failures', 'errors', 'skipped')}
    record['exact_identities'] = all(row['exact_identities'] for row in rows)
    record['failed_nodes'] = sorted(node for row in rows for node in row['failed_nodes'])
    with (out / 'gate.json').open('x') as handle:
        json.dump(record, handle, indent=2)
        handle.write('\n')
    print(json.dumps({'label': label, 'collected': record['collected'], 'counts': record['counts'],
                      'exact_identities': record['exact_identities'], 'inputs_stable': record['inputs_stable'],
                      'multi_and_tests_stable': record['multi_and_tests_stable'], 'changed_during_run': record['changed_during_run'],
                      'failed_nodes': record['failed_nodes']}, indent=1))


if __name__ == '__main__':
    main()
