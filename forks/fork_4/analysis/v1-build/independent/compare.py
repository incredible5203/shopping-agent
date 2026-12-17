"""Reproduce the independent comparison with fresh Python processes for every input."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[2] / 'agent_v0.py'


def result(path, script):
    payload = subprocess.check_output([sys.executable, '-IB', str(HERE / (script + '.py')), str(path), '--diagnose'])
    result = json.loads(payload)
    assert result['sha256'] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert result['cases'] == len(result['rows'])
    return result


def compare(baseline, candidate, name):
    old, new = baseline['rows'], candidate['rows']
    assert len(old) == len(new)
    changes = Counter()
    pairs = []
    for left, right in zip(old, new):
        fields = ['name'] if name == 'review' else ['case', 'limit']
        assert all(left[k] == right[k] for k in fields)
        state = ('kept' if right['ok'] else 'lost') if left['ok'] else ('gained' if right['ok'] else 'unresolved')
        changes[state] += 1
        pairs.append(dict(condition={k: left[k] for k in fields}, change=state, before=left, after=right))
    return dict(cases=len(pairs), baseline_passed=baseline['passed'], candidate_passed=candidate['passed'],
                transitions={k:changes[k] for k in ('kept', 'lost', 'gained', 'unresolved')}, rows=pairs)


if __name__ == '__main__':
    candidate = Path(sys.argv[1]).resolve(strict=True)
    digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
    assert digest == sys.argv[2] and candidate != BASE
    output = dict(baseline_sha256=hashlib.sha256(BASE.read_bytes()).hexdigest(), candidate_sha256=digest)
    for suite in ['review', 'episodes']:
        before, after = result(BASE, suite), result(candidate, suite)
        assert before['sha256'] == output['baseline_sha256'] and after['sha256'] == digest
        output[suite] = compare(before, after, suite)
    print(json.dumps(output, indent=2))
    assert all(output[k]['cases'] == output[k]['candidate_passed'] for k in ('review','episodes'))
