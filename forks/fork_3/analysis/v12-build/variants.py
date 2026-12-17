"""Generate isolated diagnostic combinations once per prefix from the exact parent."""
from pathlib import Path
import argparse
import runpy

ROOT = Path(__file__).resolve().parent
b = runpy.run_path(str(ROOT/'build.py'))
STEPS = b['STEPS']
LABELS = 'A B C T AB AC BC CT ABC ABCT ABCTR ABCTF ABCTRF ABCTRFE'.split()


def variants(parent, root, labels):
    assert __debug__ and b['sha256'](parent).hexdigest()==b['PARENT']
    clean = runpy.run_path(str(ROOT/'space.py'))['patch']
    sources = {'':parent.decode()}
    def stage(key):
        if key in sources:
            return sources[key]
        step = ROOT/(STEPS[key[-1]]+'.py')
        raw = runpy.run_path(str(step))['patch'](stage(key[:-1]))
        source = clean(raw)
        b['measure'](key,source)
        path = root/key/'agent.py'
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():
            assert path.read_text()==source
        else:
            with path.open('xb') as f:
                f.write(source.encode())
        sources[key] = raw
        return raw
    for name in labels:
        assert name and name==''.join(k for k in STEPS if k in name)
        stage(name)


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('parent',type=Path)
    args.add_argument('root',type=Path)
    args.add_argument('stages',nargs='*',default=LABELS)
    a=args.parse_args()
    assert not a.root.resolve().is_relative_to(ROOT.parents[1])
    variants(a.parent.read_bytes(),a.root.resolve(),a.stages)
