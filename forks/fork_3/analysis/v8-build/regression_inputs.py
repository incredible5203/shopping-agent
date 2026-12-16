"""Inputs to the v8 offline regression checks."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
FORK = HERE.parents[1]
ROOT = FORK.parents[1]
RUNS = ROOT.parents[1] / 'local-runs'
TODAY = RUNS / 'anthony-2026-12-16'
YESTERDAY = RUNS / 'anthony-2026-12-15'
OUTPUT = TODAY / 'f3v8/regression'
BASE = '99f901c7723dcd7f43a7be5c23a94f64cfd9dcce'
HISTORY = {
    4: (YESTERDAY / 'f3v4', '6e4c3b73854dc7fa641fed9135e8d77c592dd7ed', 'cc58443e38c2aeb04ab8c16e40a24b23357275cd1d69e8f9c52a15b2d78debed', 1965, 108),
    5: (YESTERDAY / 'f3v5', '841ffd633c2d3bdb179ceeae763afb23a530636b', 'e035879610416604dfb0538a5ee4e5998e8ce0aef539ddbe36a5284433f501f5', 1998, 107),
    6: (YESTERDAY / 'f3v6-j5', 'fda55bff785ea5a71c79fffb8bdf6fcd611c7d49', 'a08512e5ed012e94ac81fba9d846eee48474a2b50d54966916d2698686380913', 2032, 108),
    7: (TODAY / 'f3v7b/f3v7-j5', BASE, '82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a', 2212, 118)
}
CELLS = dict(A=30, B=30, C=30, D=30, K2=13, K3=9, K4=6, K5=5, KL2=13, KL3=9)
SPECIAL = 'v7/KL3/t-a38af7fbd2+t-a9bf915ffc+t-cfa0144fb0'
PLAY = FORK / 'analysis/v7-build/playback/playback_v7.py'


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(path.read_text())


def save(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, sort_keys=True, indent=2) + '\n')
    tmp.replace(path)


def cell_dir(version, cell):
    return HISTORY[version][0] / f'{cell}-f3v{version}-s0'


def cell_hash(folder):
    files = [folder / p for p in ['summary.json', 'episodes.jsonl', 'calls.jsonl']]
    files.extend(sorted((folder / 'worlds').glob('*.json')))
    files.extend(sorted((folder / 'events').glob('*.json')))
    return hashlib.sha256(json.dumps([(p.relative_to(folder).as_posix(), digest(p)) for p in files]).encode()).hexdigest()


def version_cells():
    return [(v, cell) for v in HISTORY for cell in CELLS if v == 7 or not cell.startswith('KL')]

