"""Audit the archived replay statistics and rerun the two arms on the only improving race.
Run from private/oro. Only the two frozen local candidates execute. The work files are
the builder's local instrument data. All new replay outputs go to a temporary directory.
"""
import collections
from pathlib import Path
import pickle
import subprocess
import sys
import tempfile

root = Path.cwd()
fork = root / 'forks/fork_2'
tools = fork / 'analysis/v21-instruments/replay'
saved = fork / 'analysis/v21-build/out'
work = (root / '../../local-runs/anthony-2026-12-15').resolve()
races = list(map(str, range(49, 55)))


def execute(name, *args, cwd=root):
    return subprocess.check_output([sys.executable, '-I', '-B', tools / name, *args], cwd=cwd, text=True)


def read(path):
    with path.open('rb') as handle:
        return pickle.load(handle)


print(execute('instrument_check.py', work, *races).strip())
for old in ['v19', 'v20']:
    result = execute('judge_v21.py', old, 'v21', work, *races)
    assert result == (saved / f'judge_{old}_v21.out').read_text()
    print('Recomputed', old, 'vs v21', len(result.splitlines()) - 1, 'comparisons, exact match')


def outcome(value, acceptable, passed, term):
    if not isinstance(value, tuple):
        return 'unscored'
    kind, cart = value
    if kind in ('declined', 'held'):
        return 'neutral'
    accepted = bool(cart) and set(cart) <= acceptable
    if passed:
        return 'harm' if term == 'declined' or not accepted else 'neutral'
    return 'rescue' if accepted else 'neutral'


for race in races:
    for suffix in ('', '_task'):
        source = work / f'v21-replay{race}'
        left, right = [read(source / f'finish_replay{race}_{arm}{suffix}.pkl') for arm in ('v20', 'v21')]
        assert left['per_run'].keys() == right['per_run'].keys() and left['acc'] == right['acc']
        counts = collections.Counter()
        for key in sorted(right['per_run']):
            passed, term, a = left['per_run'][key]
            passed2, term2, b = right['per_run'][key]
            assert (passed, term) == (passed2, term2)
            accepted = set(right['acc'].get(key[0], ()))
            for arm, x in [('v20', a[0]), ('v21', b[0])]:
                label = outcome(x, accepted, passed, term)
                counts[arm, label] += 1
                if label == 'rescue' and x[0] == 'filled':
                    counts[arm, 'filled rescue'] += 1
            if a[0] != b[0]:
                counts['changed'] += 1
                if outcome(a[0], accepted, passed, term) != outcome(b[0], accepted, passed, term):
                    print('Changed label', race, suffix or 'cart', key, a[0], b[0], 'accepted IDs', sorted(accepted))
        for arm, run in [('v20', left), ('v21', right)]:
            for label in ('rescue', 'harm'):
                assert counts[arm, label] == run['counts'][0][label]
        print('Race', race, suffix or 'cart', len(right['per_run']), 'changed', counts['changed'],
              'net v20/v21', [counts[arm, 'rescue'] - counts[arm, 'harm'] for arm in ('v20', 'v21')],
              'v21 filled-only rescues', counts['v21', 'filled rescue'], flush=True)

with tempfile.TemporaryDirectory() as folder:
    path = Path(folder)
    for name in ['roles49.json', 'eps49.pkl', 'needs49.pkl', 'parsed49.pkl']:
        (path / name).symlink_to(work / 'v21-replay49' / name)
    for arm in ['v20', 'v21']:
        for mode, suffix in [([], ''), (['--task-items'], '_task')]:
            execute('replay_v21.py', root, '49', 'finish', arm, f'{arm}={fork}/agent_{arm}.py', *mode, cwd=path)
            name = f'finish_replay49_{arm}{suffix}.pkl'
            actual = read(path / name)
            expected = read(work / 'v21-replay49' / name)
            assert actual == expected
            print('Fresh race 49', arm, suffix or 'cart', len(actual['per_run']), 'all saved states reproduced', flush=True)
