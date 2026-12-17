"""Reproduce the isolated v13 stages, starting with the recorded v12 source."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parent
PARENT = '9d25be4e87055de8fbfaeebe67ef9d781946498ba7d52d0b981d1a44b7b93bb3'
STEPS = dict(A='options',B='facts',C='endings',D='baskets',E='retry')


def measure(label,src):
    data = src.encode()
    print(label,len(data),sha256(data).hexdigest(),flush=True)
    assert len(data)<900000
    compile(src,label,'exec')
    return data


NEUTRAL = '1875f927ae3c2b9a84ea36d1d33dc07c071b6b62bd52917b1bdb8abaf78ecd59'


def build(path,stage,checkpoint=None):
    raw = path.read_bytes()
    assert __debug__ and sha256(raw).hexdigest()==PARENT
    s = raw.decode()
    measure('v12',s)
    space = runpy.run_path(str(ROOT/'space.py'))
    s = checkpoint.read_text() if checkpoint else space['labels'](space['final'](s))
    assert sha256(s.encode()).hexdigest()==NEUTRAL
    data = measure('neutral',s)
    keys = '' if stage=='neutral' else stage
    assert stage and keys==''.join(k for k in STEPS if k in keys)
    if 'D' in keys and 'B' not in keys:
        raise ValueError('Basket recovery requires the property helpers from B. Use paired.py for controlled omissions.')
    for k in keys:
        s = runpy.run_path(str(ROOT/(STEPS[k]+'.py')))['apply'](s)
        data = measure(STEPS[k],s)
    return data


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('parent',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--stage',default='ABCDE')
    p.add_argument('--checkpoint',type=Path)
    a = p.parse_args()
    assert not a.output.resolve().is_relative_to(ROOT.parents[1])
    data=build(a.parent,a.stage,a.checkpoint)
    a.output.parent.mkdir(exist_ok=True,parents=True)
    with a.output.open('xb') as f:
        f.write(data)
