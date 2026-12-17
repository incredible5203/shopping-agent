"""Find the first changed recorded checkout operation on newly unmatched histories only."""
import json
from hashlib import sha256
from pathlib import Path
import runpy
import sys
from types import FunctionType
from concurrent.futures import ProcessPoolExecutor

ROOT = Path(__file__).resolve().parent
archive = runpy.run_path(str(ROOT.parent/'v8-recovery/archived.py'))
assert __debug__ and archive['digest'](archive['CE'])==archive['INPUTS'][archive['CE']]


def run(job):
    path, fields = job
    pin = sha256(path.read_bytes()).hexdigest()
    assert path.stat().st_size<900000
    def observe(p,key,task,*a):
        if key+'/'+task in fields:
            return archive['observe'](p,key,task,*a)
    fn=archive['ce_cell']
    play=FunctionType(fn.__code__,dict(fn.__globals__,observe=observe))
    rows = [r for key in {v.rsplit('/',1)[0] for v in fields} for r in play((key,path,pin)) if r]
    assert len(rows)==len(fields) and sha256(path.read_bytes()).hexdigest()==pin
    return dict(sha256=pin,episodes={r['id']:{k:r.get(k) for k in ('matched','correct','stop','orders','trace')}
                                  for r in sorted(rows,key=lambda x:x['id'])})


def check(core, names):
    prior = json.loads((ROOT.parent/'v10-build/out/archived.json').read_bytes())
    original = json.loads((core/'archived.json').read_bytes())
    ids = {x['id'] for x in original['unscored']} - {x['id'] for x in prior['unscored']}
    assert ids
    with ProcessPoolExecutor(max_workers=3) as pool:
        for folder, report in zip(names,pool.map(run,[(d/'agent.py',ids) for d in names])):
            print(json.dumps({folder.name:report},sort_keys=True),flush=True)


if __name__=='__main__':
    check(Path(sys.argv[1]),[Path(p).resolve() for p in sys.argv[2:]])
