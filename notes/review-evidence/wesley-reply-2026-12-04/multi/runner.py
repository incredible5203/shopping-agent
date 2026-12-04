"""Replay the eleven committed round-four multi probes without editing them.

Run from private/oro:
  env PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1 python3 notes/review-evidence/wesley-reply-2026-12-04/multi/runner.py

Workers deny network access, subprocess creation, archive execution and writes
outside this evidence directory. Harness/summarize are not standalone targets.
Only JSON elapsed_seconds numbers and addresses in object reprs are normalized.
"""
from __future__ import annotations

import ast
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PRIVATE = HERE.parents[3]
PROBES = PRIVATE / "notes/review-evidence/wesley-probes/round4-1211214/multi"
SOURCE = PRIVATE / "implementations/multi_optimizer/agent.py"
ARTIFACT = PRIVATE / "miners/02_multi_optimizer/agent.py"
REVIEWED_SHA = "787bf830b87d9d5567b54cfbe87a00073b32c0a3a75e71ff6f3f44299210dcdf"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalized(text):
    text = re.sub(r'("elapsed_seconds"\s*:\s*)-?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?', r'\1<TIMING>', text)
    return re.sub(r'(?<= at )0x[0-9a-fA-F]+(?=>)', '<ADDRESS>', text)


def blocks(text):
    """Retain structured scenario summaries and separately label plain blocks."""
    result = []
    decoder = json.JSONDecoder()
    for section in re.split(r'^={100}\n', text, flags=re.MULTILINE)[1:]:
        title, _, body = section.partition('\n')
        try:
            value, _ = decoder.raw_decode(body)
            result.append({"title": title, "kind": "json", "summary": value})
        except json.JSONDecodeError:
            result.append({"title": title, "kind": "text", "body": body.strip()})
    return result


def guard(event, args):
    if event.startswith(('socket.connect', 'socket.getaddrinfo', 'socket.gethostby', 'socket.sendto')):
        raise RuntimeError('offline replay denies network access')
    if event in {'subprocess.Popen', 'os.system', 'os.posix_spawn', 'os.fork', 'os.exec'}:
        raise RuntimeError('offline worker denies subprocess creation')
    if event == 'exec' and args:
        filename = getattr(args[0], 'co_filename', '')
        if filename and str(PRIVATE / 'winners') + os.sep in str(Path(filename).resolve()):
            raise RuntimeError('offline replay denies archived winner execution')
    if event == 'open':
        path, mode, flags = args
        writing = isinstance(mode, str) and any(value in mode for value in 'wax+')
        writing = writing or isinstance(flags, int) and bool(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND))
        if writing:
            if not isinstance(path, (str, bytes, os.PathLike)) or not Path(path).resolve().is_relative_to(HERE):
                raise RuntimeError('offline worker denies writes outside new replay evidence')


def worker(path):
    path = Path(path).resolve()
    assert path.parent == PROBES and re.fullmatch(r'p\d\d[a-z]?_[a-z0-9_]+\.py', path.name)
    assert sha(SOURCE) == REVIEWED_SHA and SOURCE.read_bytes() == ARTIFACT.read_bytes()
    sys.path.insert(0, str(PROBES))
    sys.argv = [str(path)]
    sys.addaudithook(guard)
    runpy.run_path(str(path), run_name='__main__')


def main():
    assert sha(SOURCE) == REVIEWED_SHA and SOURCE.read_bytes() == ARTIFACT.read_bytes()
    targets = sorted(PROBES.glob('p*.py'))
    assert len(targets) == 11
    raw = HERE / 'raw'
    raw.mkdir(parents=True, exist_ok=True)
    dependencies = [SOURCE, ARTIFACT, PROBES / 'harness.py', PRIVATE / 'notes/wesley-round4-reply.md', PRIVATE / 'notes/review-evidence/wesley-probes/README.md']
    dependencies.extend(targets)
    dependencies.extend(PROBES / (target.stem.split('_', 1)[0] + '.out') for target in targets)
    before = {str(path.relative_to(PRIVATE)): sha(path) for path in dependencies}
    environment = dict(os.environ)
    environment.update(PYTHONDONTWRITEBYTECODE='1', ORO_PRIVATE_ROOT=str(PRIVATE), ORO_PUBLIC_ROOT=str(PRIVATE.parents[1] / 'public/oro'))
    environment.pop('PYTHONUNBUFFERED', None)
    for key in ('INFERENCE_PROVIDER', 'SANDBOX_MODEL', 'ORO_MINER_MODEL_PIN'):
        environment.pop(key, None)
    results = []
    for target in targets:
        # Parse all actual targets before executing; no original is rewritten.
        ast.parse(target.read_text())
        expected = PROBES / (target.stem.split('_', 1)[0] + '.out')
        completed = subprocess.run([sys.executable, str(Path(__file__).resolve()), '--worker', str(target)], cwd=PRIVATE, env=environment,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=45, check=False)
        output = completed.stdout.decode('utf-8', errors='strict')
        destination = raw / (target.stem + '.stdout')
        destination.write_bytes(completed.stdout)
        expected_text = expected.read_text()
        equal_raw = output == expected_text
        equal_normalized = normalized(output) == normalized(expected_text)
        delta = ''.join(difflib.unified_diff(normalized(expected_text).splitlines(keepends=True), normalized(output).splitlines(keepends=True),
                                             fromfile=str(expected.relative_to(PRIVATE)), tofile=str(destination.relative_to(PRIVATE))))
        raw_delta = ''.join(difflib.unified_diff(expected_text.splitlines(keepends=True), output.splitlines(keepends=True),
                                                 fromfile=str(expected.relative_to(PRIVATE)), tofile=str(destination.relative_to(PRIVATE))))
        raw_diff_path = raw / (target.stem + '.raw.diff')
        if raw_delta:
            raw_diff_path.write_text(raw_delta)
        diff_path = raw / (target.stem + '.normalized.diff')
        if delta:
            diff_path.write_text(delta)
        cases = blocks(output)
        results.append({"script": str(target.relative_to(PRIVATE)), "saved_output": str(expected.relative_to(PRIVATE)),
                        "script_sha256": sha(target), "saved_output_sha256": sha(expected), "raw_replay": str(destination.relative_to(PRIVATE)),
                        "raw_replay_sha256": sha(destination), "exit_code": completed.returncode, "raw_equal": equal_raw,
                        "raw_diff": str(raw_diff_path.relative_to(PRIVATE)) if raw_delta else None,
                        "normalized_equal": equal_normalized, "normalized_diff": str(diff_path.relative_to(PRIVATE)) if delta else None,
                        "case_blocks": len(cases), "json_case_blocks": sum(case['kind'] == 'json' for case in cases), "cases": cases})
    after = {str(path.relative_to(PRIVATE)): sha(path) for path in dependencies}
    assert before == after, 'an original/runtime input changed during replay'
    all_cases = [case for result in results for case in result['cases']]
    unique_cases = {case['title']: case for case in all_cases}
    data = {"scope": "All eleven committed multi p*.py scripts; harness is only an imported dependency, and summarize is not executed.",
            "reviewed_runtime_sha256": REVIEWED_SHA, "runtime_source_artifact_equal": True,
            "normalization": [{"field": "JSON elapsed_seconds numeric value", "replacement": "<TIMING>"},
                              {"field": "object repr address immediately after ' at ' and before '>'", "replacement": "<ADDRESS>"}],
            "capture": "stdout and stderr share one pipe to retain original combined .out behavior and order; raw .stdout files are unnormalized",
            "network": "Denied in workers by Python audit hook; all store and inference replies are scripted original fixtures.",
            "original_inputs_unchanged": True, "input_sha256": before,
            "counts": {"scripts": len(results), "exit_zero": sum(row['exit_code'] == 0 for row in results),
                       "raw_matches": sum(row['raw_equal'] for row in results), "normalized_matches": sum(row['normalized_equal'] for row in results),
                       "normalized_mismatches": sum(not row['normalized_equal'] for row in results),
                       "case_blocks_including_import_side_effects": sum(row['case_blocks'] for row in results),
                       "json_case_blocks_including_import_side_effects": sum(row['json_case_blocks'] for row in results),
                       "unique_case_titles": len(unique_cases), "unique_json_episode_cases": sum(case['kind'] == 'json' for case in unique_cases.values()),
                       "unique_text_table_cases": sum(case['kind'] == 'text' for case in unique_cases.values()),
                       "duplicate_import_case_blocks": len(all_cases) - len(unique_cases)}, "results": results}
    (HERE / 'results.json').write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(data['counts'], indent=2))
    for row in results:
        print(Path(row['script']).name, 'exit=' + str(row['exit_code']), 'raw=' + str(row['raw_equal']), 'normalized=' + str(row['normalized_equal']))


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--worker':
        worker(sys.argv[2])
    else:
        main()
