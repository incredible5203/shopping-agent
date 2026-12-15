"""Summarise the unchanged race 54 replays. Use only locally rebuilt outputs.

Run in the replay directory after race54-replays-Codex.sh. This compares
the same outcomes as analysis/v20-build/judge_replays.py. It additionally
counts all changed end results and reports any missing run keys.
"""
import pickle
from pathlib import Path

for pattern in ('decline_replay54_{}', 'finish_replay54_{}', 'finish_replay54_{}_task'):
    paths = [Path(pattern.format(version) + '.pkl') for version in ('v19', 'v20')]
    assert all(p.is_file() for p in paths)
    a, b = [pickle.loads(p.read_bytes()) for p in paths]
    print(pattern.format('v19-v20'), 'run count', *(sum(p['counts'][0].values()) for p in (a, b)))
    for j in (0, 1):
        print('  ', ('first setting', '20 steps')[j])
        for version, data in zip(('v19', 'v20'), (a, b)):
            c = data['counts'][j]
            print('   ', version, 'harms', c['harm'], 'rescues', c['rescue'], 'net', c['rescue'] - c['harm'],
                  'not replayed', c['not replayed'])
        if 'per_run' in a:
            x, y = [{run: row[2][j] for run, row in data['per_run'].items()} for data in (a, b)]
            print('    differing keys', len(x.keys() ^ y.keys()),
                  'order to decline', sum(isinstance(x[r], tuple) and x[r][0] in ('bought', 'filled') and y[r] == ('declined', []) for r in x.keys() & y.keys()),
                  'changed results', sum(x[r] != y[r] for r in x.keys() & y.keys()),
                  'declined', *(sum(out[0] == 'declined' for out in p.values()) for p in (x, y)))
