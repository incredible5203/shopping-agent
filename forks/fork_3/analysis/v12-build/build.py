"""Build independent or combined v12 edits from the pinned experimental v11 source."""
from hashlib import sha256
from pathlib import Path
import argparse
import runpy

ROOT = Path(__file__).resolve().parent
PARENT = '28a03ce02657f11f067da85e0b8ed5ade3d55b27e4ef1b31a707f1b1b21a853c'
STEPS = dict(A='bill', B='limits', C='consent', T='terminal', R='recovery', F='schedule', E='entitlement')


def measure(label, source):
    data = source.encode()
    print(label, len(data), sha256(data).hexdigest(), flush=True)
    assert len(data) < 900000
    compile(source,label,'exec')


def build(parent, stage):
    assert __debug__ and sha256(parent).hexdigest() == PARENT
    raw = parent.decode()
    measure('v11',raw)
    clean = runpy.run_path(str(ROOT/'space.py'))['patch']
    source = clean(raw)
    measure('neutral',source)
    keys = '' if stage == 'neutral' else stage
    assert stage and keys == ''.join(k for k in STEPS if k in keys)
    # Keep the annotated template for source matches. Only cleaned stages are emitted.
    for key in keys:
        raw = runpy.run_path(str(ROOT/(STEPS[key]+'.py')))['patch'](raw)
        source = clean(raw)
        measure(STEPS[key],source)
    return source.encode()


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parent',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--stage',default='ABCTRFE')
    args = parser.parse_args()
    target = args.output.resolve()
    assert not target.is_relative_to(ROOT.parents[1])
    data = build(args.parent.read_bytes(),args.stage)
    target.parent.mkdir(exist_ok=True,parents=True)
    with target.open('xb') as f:
        f.write(data)
