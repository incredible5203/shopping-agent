"""Use the shared builder on bytes measured concurrently, refreshing any changed peer."""
from concurrent.futures import ProcessPoolExecutor
from unittest.mock import patch
from pathlib import Path
import sys,json,hashlib
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/'forks/fork_1'))
import build_fork as b
b.use_line('fork_5')
features=b.features
def sha(data):return hashlib.sha256(data).hexdigest()

class Snapshot:
    def __init__(self,data):self.data=data
    def read_bytes(self):return self.data

def measure(raw):return features(Snapshot(raw))

def inputs():
    files={b.CONTROL,b.DIST}
    if b.ANCESTOR is not None:files.add(b.ANCESTOR)
    for line in b.LINES:
        if line==b.LINE:continue
        parent=ROOT/'forks'/line
        files.update(parent.glob('agent_v*.py'))
        if (parent/'dist'/'agent.py').is_file():files.add(parent/'dist'/'agent.py')
    files.update(ROOT/row['artifact'] for row in json.loads(b.SIX.read_text())['candidates'])
    return files

def build():
    assert Path.cwd()==ROOT and b.SOURCE.read_bytes()==b.DIST.read_bytes()
    with ProcessPoolExecutor(max_workers=5) as pool:
        jobs={}
        def schedule(path):
            data=path.read_bytes()
            h=sha(data)
            if h not in jobs:jobs[h]=pool.submit(measure,data)
            return h
        for attempt in range(5):
            files=inputs()
            for path in sorted(files,key=lambda p:-p.stat().st_size):schedule(path)
            used={}
            def fetch(path):
                key=schedule(path)
                values=jobs[key].result()
                used[path]=key
                print('Compared',len(used),len(files),path.name,file=sys.stderr,flush=True)
                return values
            sys.argv=[str(b.__file__),'--line','fork_5','--json',str((HERE/'gates.json').relative_to(ROOT))]
            with patch.object(b,'features',fetch):b.main()
            if inputs()==files==used.keys() and all(sha(p.read_bytes())==h for p,h in used.items()):
                record={str(p.relative_to(ROOT)):h for p,h in used.items()}
                (HERE/'gate-inputs.json').write_text(json.dumps(record,sort_keys=True,indent=1)+'\n')
                assert json.loads((HERE/'gates.json').read_bytes())['ok']
                return
        raise RuntimeError('Peer inputs kept changing')

if __name__=='__main__':
    assert __debug__
    build()
