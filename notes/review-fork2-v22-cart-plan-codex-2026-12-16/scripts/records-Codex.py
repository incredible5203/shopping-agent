"""Recount prior successes and classify the first recorded action difference.
Uses the existing private replay logs, without generating any new model requests.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


base = Path('../../local-runs/anthony-2026-12-16')
evidence = rows(Path('forks/fork_2/analysis/v22-plan/preservation-evidence-59cc4d26.jsonl'))
for arm, count, log, archive in [
    ('candidate', 46, 'v22-preservation.QWYhcI/verified/candidate.jsonl', 'v22-correction-paid.xIiUez/checkout'),
    ('prior_130', 130, 'v22-cart-evidence.yVQvHK/final/replay130.out', 'v22-paid-P2'),
]:
    reference = next(row['prior_outcomes_by_status'] for row in evidence
                     if row['kind'] == 'replay' and row['arm'] == arm)
    episodes, statuses, native = {}, {}, {}
    interruptions = Counter()
    for row in rows(base / log):
        kind = row['kind']
        if kind == 'recording':
            directory = base / archive / Path(row['directory']).name
            for name, digest in row['log_sha256'].items():
                assert Path(name).name == name
                assert hashlib.sha256((directory / name).read_bytes()).hexdigest() == digest
            plan = json.loads((directory / 'plan.json').read_text())
            batch = rows(directory / 'episodes.jsonl')
            assert sorted(plan['jobs']) == sorted([[ep['slot'], ep['task']] for ep in batch])
            for ep in batch:
                key = directory.name, ep['task']
                assert key not in episodes and not ep['error'] and not ep['hung']
                assert len(ep['orders']) + len(ep['declines']) == 1
                episodes[key] = ep
        if kind not in ('native_equal', 'native_mismatch', 'comparison'):
            continue
        key = Path(row['directory']).name, row['task']
        if kind.startswith('native_'):
            assert key not in native
            native[key] = kind
            if kind == 'native_equal':
                continue
        else:
            assert native[key] == 'native_equal'
        assert key not in statuses
        statuses[key] = row.get('status', kind)
        if statuses[key] == 'stopped_on_model_request':
            diff = row.get('first_action_difference') or {}
            if diff.get('before') is not None and diff.get('after') is None:
                interruptions['unexecuted suffix'] += 1
            elif diff:
                interruptions['other difference'] += 1
            else:
                interruptions['no action difference'] += 1
    assert episodes.keys() == native.keys() == statuses.keys() and len(episodes) == count
    assert set(statuses.values()) == set(reference)
    for status, n in sorted(Counter(statuses.values()).items()):
        successful = sum(bool(ep['orders'] and ep['verdict']['correct'])
                         for key, ep in episodes.items() if statuses[key] == status)
        assert (n, successful) == (reference[status]['episodes'], reference[status]['complete'])
        print(count, status, 'records', n, 'prior complete', successful)
    print(count, 'stopped requests', dict(sorted(interruptions.items())))
