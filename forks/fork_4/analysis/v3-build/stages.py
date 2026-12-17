"""Reconstruct the approved change sequence from the pinned private v2 copy."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent
PLAN = HERE.parent / 'v3-plan'
FORK = HERE.parents[1]
sys.path.insert(0, str(PLAN))
import matrix
import views

PLAN_COMMIT = 'a9b9d1621cdefe87eb0f88e5ebc6ccefb0cbc417'
CANDIDATE = 'f2819a2558367407e2bc447d9c0bfbda6ea8722ed01ba4304dd1d1b4fb09cbb7'


def read(path):
    return json.loads(path.read_bytes())


def reconstruct():
    if not __debug__:
        raise SystemExit('Run with assertions enabled')
    matrix.check_pins()
    selected = read(PLAN / 'selected.json')
    cart = runpy.run_path(str(PLAN / 'cart/trial.py'))
    choice = runpy.run_path(str(PLAN / 'choice/trial.py'))
    control = matrix.room.V2.read_text()
    stage = control
    checks = {}
    for key, transform in (
        ('v2', lambda s: s),
        ('V', lambda s: views.factor(s, 1)[0]),
        ('VE', cart['transform']),
        ('VEP', cart['protect_dedicated']),
        ('VEPC', choice['transform']),
    ):
        stage = transform(stage)
        data = stage.encode('utf-8')
        compile(data, key, 'exec')
        report = selected['arms'][key]
        digest = sha256(data).hexdigest()
        assert digest == report['sha256']
        assert len(data) == report['bytes'] < 900000
        assert stage == matrix.trial(key, 1)
        if key != 'v2':
            counts = report['neutral']['counts']
            assert sum(counts.values()) == 54
            assert views.prove(matrix.trial(key[1:] or 'v2', 1), stage, counts)
        checks[key] = dict(sha256=digest, bytes=len(data), usable=899999-len(data))
    assert checks['VEPC']['sha256'] == CANDIDATE
    return data, checks


if __name__ == '__main__':
    expected, result = reconstruct()
    for path in sys.argv[1:]:
        assert Path(path).read_bytes() == expected, path
    print(json.dumps(result, indent=2))
