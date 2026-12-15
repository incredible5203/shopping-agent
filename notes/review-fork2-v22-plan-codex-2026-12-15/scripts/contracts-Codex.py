"""Audit v22 fixture compatibility, refusal denominators and the cost scope.
Run from private/oro. Only the local frozen candidate and its offline store run.
"""
from pathlib import Path
import subprocess
from collections import Counter
import json
import sys

fork = Path('forks/fork_2')
checks = fork/'checks/v21_cases.py'
assert 'Only order if I say yes.' in checks.read_text()
cmd = [sys.executable, '-I', '-B', 'checks/v21_cases.py', 'agent_v21.py']
part = subprocess.run(cmd + ['--only', 'C'], cwd=fork, text=True, capture_output=True)
print('isolated C exit', part.returncode, part.stdout.strip().replace(str(fork.resolve()), 'forks/fork_2'))
result = subprocess.check_output(cmd, cwd=fork, text=True)
for line in result.splitlines():
    if any(line.startswith('ok  '+k+' ') for k in ['C1','C2','C5','C6','C10','C11','C12']) or line.startswith('passed'):
        print(line)
assert 'passed 42 of 42' in result
out = fork/'analysis/v21-instruments/out'
approval = Counter()
for row in (out/'r2_replies.txt').read_text().splitlines():
    race, count, veto, affirm, text = row.split('\t', 4)
    approval[veto, affirm] += int(count)
print('R2 by veto and affirmative reading', dict(sorted(approval.items())))
assert sum(approval.values()) == 185
for race in [51,52,53,54]:
    labels = Counter()
    freq = Counter()
    for row in (out/f'r3_messages{race}.txt').read_text().splitlines():
        ground, count, msg = row.split('\t', 2)
        labels[ground] += int(count)
        freq[ground] += 1
    print('R3', race, 'messages', sum(labels.values()), 'counted rows', sum(freq.values()),
          'budget down', labels['budget down'], 'budget down rows', freq['budget down'])

history = Path('../../local-runs/anthony-2026-12-15')
# Which artifact generated the P2 records? Read saved plans, not the folder labels.
for name, paths in [('ordinary smoke', (fork/'eval').glob('run8[45]-*')),
                    ('ordinary baskets', (history/'v21-p2').glob('K*-v21-s?')),
                    ('event F', (history/'v21-events').glob('*-v21-s?')),
                    ('event G', (history/'v21-events-g').glob('*-v21-s?'))]:
    episodes, statuses = Counter(), Counter()
    for path in sorted(paths):
        plan = json.loads((path/'plan.json').read_text())
        version = plan['artifacts']['X0'][1][:8]
        assert version in ('a69689fd', '68b81645')
        episodes[version] += len((path/'episodes.jsonl').read_text().splitlines())
        with (path/'calls.jsonl').open() as stream:
            statuses.update(str(json.loads(line).get('status')) for line in stream)
    print(name, dict(episodes), 'call status', dict(statuses))
    assert episodes
