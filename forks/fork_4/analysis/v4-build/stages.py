"""Reproduce both v4 builds and verify the shared expressions by expansion."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent / 'v4-plan'
FORK = HERE.parents[1]
ROOT = FORK.parents[1]
sys.path.insert(0, str(PLAN))
import evaluate as plan

PLAN_COMMIT = '20e6404dc9746f325fb86913a35140517145df96'
INITIAL = '5d67a117a4741a394919897a36d752e8d4795a69f5dc8e2e9eb8e1b05b2efe48'
INITIAL_COMMIT = '28247a172c6e3193871b6d8801b5050549ce5f28'
CANDIDATE = '07aa4c4b005ab595a77140bf87c67111281daaf9b40e18fe1d8a16cf13f1c67f'
digest = plan.digest


def read(path):
    return json.loads(path.read_bytes())


def committed(revision, path):
    return subprocess.check_output(['git', 'show', revision + ':' + str(path.relative_to(ROOT))], cwd=ROOT)


def initial():
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    for relative in ('evaluate.py', 'space.py', 'approval/trial.py', 'paired.json'):
        path = PLAN / relative
        assert committed(PLAN_COMMIT, path) == path.read_bytes(), relative
    original = plan.control()
    for path in (FORK/'agent.py', FORK/'dist/agent.py'):
        assert committed(PLAN_COMMIT, path) == original.encode()
    selected = read(PLAN/'paired.json')['arms']
    shared, counts = plan.space.factor(original, 2)
    assert counts == {'cheapest': 19, 'per_item': 15}
    transform = runpy.run_path(str(PLAN/'approval/trial.py'))['paired']
    final = transform(shared)
    summary = {}
    for key, src in [('v3', original), ('D', shared), ('DJ', final)]:
        raw = src.encode()
        compile(raw, key, 'exec')
        assert src == plan.trial(key)
        assert len(raw) == selected[key]['bytes'] < 900000
        assert sha256(raw).hexdigest() == selected[key]['sha256']
        record = dict(sha256=selected[key]['sha256'], bytes=len(raw), usable=899999-len(raw))
        if key != 'v3':
            unshared = original if key == 'D' else transform(original)
            assert plan.space.prove(unshared, src, counts)
            assert selected[key]['neutral']['counts'] == counts
            record.update(expanded_equal=True, counts=counts)
        summary[key] = record
    assert summary['DJ']['sha256'] == INITIAL
    return final.encode(), summary


def reconstruct():
    first, records = initial()
    assert committed(INITIAL_COMMIT, FORK/'agent.py') == first
    assert records == read(HERE/'initial/stages.json')
    correction = runpy.run_path(str(HERE/'correction/trial.py'))
    matrix = read(HERE/'correction/matrix.json')
    original = plan.control()
    shared, counts = plan.space.factor(original, 6)
    paired = runpy.run_path(str(PLAN/'approval/trial.py'))['paired']
    final = correction['purchase'](paired(shared))
    for key, src, baseline in [('broad_neutral', shared, original),
                               ('purchase', final, correction['purchase'](paired(original)))]:
        raw = src.encode()
        compile(raw, key, 'exec')
        assert src == correction['variant'](key)
        assert plan.space.prove(baseline, src, counts)
        assert counts == matrix[key]['counts'] and sum(counts.values()) == 63
        assert sha256(raw).hexdigest() == matrix[key]['sha256']
        assert len(raw) == matrix[key]['bytes'] < 900000
        records[key] = dict(sha256=matrix[key]['sha256'], bytes=len(raw), usable=899999-len(raw),
                            expanded_equal=True, counts=counts)
    assert records['purchase']['sha256'] == CANDIDATE
    return final.encode(), records


if __name__ == '__main__':
    expected, records = reconstruct()
    for filename in sys.argv[1:]:
        assert Path(filename).read_bytes() == expected, filename
    print(json.dumps(records, indent=2, sort_keys=True))
