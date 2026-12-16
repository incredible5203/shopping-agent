"""Count opportunities in v21 stage F's existing recordings, without loading an agent.

Run from private/oro with python3 -I -B forks/fork_2/analysis/v22-plan/pacing_baseline.py
Optionally pass the v21-p2 directory as the first argument.
"""
import json
import sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else '../../local-runs/anthony-2026-12-15/v21-p2')
BUILD = '8fbdef1efa866fc6304ad83e3406a103b9460279'
SHA = 'a69689fddf4eb8a1a321c28375a2eae487652ef78dffded5bd8de5d5bb305b5b'


def counts(folder):
    summary = json.loads((folder / 'summary.json').read_text())
    assert summary['build'] == BUILD and summary['artifacts']['X0'][1] == SHA
    assert not summary['dry'] and not summary['refused_by_limit']
    tasks = set()
    paced = remaining = switched = 0
    for path in sorted((folder / 'worlds').glob('*.json')):
        w = json.loads(path.read_text())
        assert w['task'] not in tasks and not w['harness_errors']
        tasks.add(w['task'])
        if any(m['message_index'] == 0 and m['kind'] == 'pacing' for m in w['shopper_log']):
            paced += 1
            targets = w['routed']
            if len(targets) >= 3 and targets[0] and targets[2]:
                remaining += 1
                switched += targets[0] != targets[2]
    assert len(tasks) == summary['slots']['X0']['episodes'] == 4
    return tasks, (len(tasks), paced, remaining, switched)


if __name__ == '__main__':
    print('v21 stage F', SHA)
    print('cell seed baskets paced_first routed_first_and_third_after_pace third_target_changed')
    reference = None
    for cell in ('K6', 'KP6', 'KL6'):
        rows = []
        for seed in range(4):
            tasks, row = counts(ROOT / f'{cell}-v21-s{seed}')
            if reference is None:
                reference = tasks
            assert reference == tasks
            print(cell, seed, *row)
            rows.append(row)
        print(cell, 'all', *map(sum, zip(*rows)))
