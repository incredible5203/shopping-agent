"""Public diagnostic ablations. Output the exact identities gained, lost, and unresolved."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys

HERE = Path(__file__).resolve().parent
LABELS = runpy.run_path(str(HERE/'variants.py'))['LABELS']
CHAINS = ('neutral A AB ABC ABCT ABCTR ABCTRF', 'neutral B AB', 'neutral C AC ABC',
          'neutral T CT ABCT', 'A AC', 'B BC ABC', 'C BC', 'C CT', 'ABCT ABCTF ABCTRF',
          'neutral ABCTRF ABCTRFE','neutral ABCTRFE')


def capture(root, name):
    folder = root if name=='neutral' else root/'matrix'
    source = (folder/name/'agent.py').resolve()
    data = source.read_bytes()
    pin = sha256(data).hexdigest()
    assert len(data)<900000
    def read(label, *cmd):
        path = source.parent/(label+'.json')
        if not path.exists():
            raw = subprocess.check_output([sys.executable,'-IB',*cmd])
            assert json.loads(raw)['sha256']==pin
            with path.open('xb') as f:
                f.write(raw)
        out = json.loads(path.read_bytes())
        assert out['sha256']==pin
        return out
    panel = read('paired',HERE/'checks.py',source,pin)
    control = read('external',HERE/'independent/review.py','--detail',source)
    assert source.read_bytes()==data
    panel['results']['review'] = {k:not v['problems'] for k,v in control['traces'].items()}
    assert len(panel['results']['review'])==42
    print(name, {k:sum(v.values()) for k,v in panel['results'].items()},file=sys.stderr,flush=True)
    return name,dict(sha256=pin,bytes=len(data),results=panel['results'],prohibited=control['prohibited'],
                     extra_reads=control['extra_reads'])


def compare(root,jobs):
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        report = dict(pool.map(lambda n:capture(root,n), ['neutral']+LABELS))
    pairs = {}
    for seq in CHAINS:
        stages = seq.split()
        for a,b in zip(stages,stages[1:]):
            row = pairs[f'{a}_to_{b}'] = {}
            for area,prev in report[a]['results'].items():
                current=report[b]['results'][area]
                assert current.keys()==prev.keys()
                if current!=prev:
                    row[area]=dict(gained=[n for n in prev if current[n] and not prev[n]],
                                   lost=[n for n in prev if prev[n] and not current[n]])
    counts = {k:len(v) for k,v in report['neutral']['results'].items()}
    for row in report.values():
        results = row.pop('results')
        row['passed'] = {k:sum(v.values()) for k,v in results.items()}
        row['failed'] = {k:[i for i,ok in v.items() if not ok] for k,v in results.items() if not all(v.values())}
    return dict(counts=counts,versions=report,changes=pairs)


if __name__=='__main__':
    assert __debug__
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('work',type=Path)
    p.add_argument('--jobs',type=int,default=2)
    a=p.parse_args()
    print(json.dumps(compare(a.work,a.jobs),indent=2))
