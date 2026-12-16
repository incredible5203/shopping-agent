"""Reconcile complete recorded outcomes and first differences by checkpoint."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tempfile
from types import FunctionType

HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE.parent/'v8-recovery/archived.py'))
CE = runpy.run_path(str(A['CE']))
KL = runpy.run_path(str(A['KL']))


def play(job):
    group, source, pin = job
    if group == 'KL':
        return A['kl_cells'](job)
    return A['ce_cell'](job)


def main():
    directory = Path(sys.argv[1])
    stages = sys.argv[2:]
    assert all(A['digest'](p)==h for p,h in A['INPUTS'].items())
    sources = {k:directory/k/'agent.py' for k in stages}
    pins = {k:A['digest'](p) for k,p in sources.items()}
    keys = [*CE['HASHES'],'KL']
    with ProcessPoolExecutor(max_workers=6) as pool:
        for stage, source in sources.items():
            dest = directory/stage/'records.json'
            if dest.exists():
                assert json.loads(dest.read_bytes())['sha256']==pins[stage]
                continue
            assert len(source.read_bytes()) < 900000
            cells = list(pool.map(play,[(key,source.resolve(),pins[stage]) for key in keys]))
            ce = [r for cell in cells[:-1] for r in cell]
            groups = dict(CE=ce,KL=cells[-1])
            assert len(ce)==104 and len(cells[-1])==22 and A['digest'](source)==pins[stage]
            assert not any('error' in r for g in groups.values() for r in g)
            for name, rows in groups.items():
                print(stage,name,A['summary'](rows),flush=True)
            with dest.open('x') as out:
                json.dump(dict(sha256=pins[stage],groups=groups),out)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    main()
