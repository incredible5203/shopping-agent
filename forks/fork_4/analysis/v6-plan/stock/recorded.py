"""Recheck both candidate hashes on the two recorded stock paths and 82 earlier controls."""
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import experiments as exp
focus=runpy.run_path(str(HERE/'focus.py'))
tape,controls=focus['tape'],focus['controls']

def digest(rows):
    return sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest()

def run(base):
    os.environ['REPLICA_SHOPPER_SEED']='0'
    assert __debug__ and tape.read(base/'manifest.json')['paid']
    final=tape.read(HERE/'final.json')
    ref=tape.read(HERE/'focus.json')['v5']
    out={}
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        for arm in ('v5','FcmDR','FmDR'):
            path=exp.write(tmp,arm)
            a=tape.load(path)
            assert a.source_digest==final['arms'][arm]['sha256']
            report=out[arm]={'sha256':a.source_digest}
            for cell in ('AE','KE6'):
                folder=base/(cell+'-v2-s0')
                plan=tape.read(folder/'plan.json')
                assert not plan['dry'] and plan['artifacts']['X0'][1]==tape.PIN
                slot,task=plan['jobs'][0]
                world=tape.read(folder/'worlds'/(slot+'-'+task+'.json'))
                with (folder/'calls.jsonl').open() as receipts:
                    calls=[r for r in map(json.loads,receipts) if r['episode']==slot+':'+task]
                row=focus['trace'](a,world,calls)
                assert row==ref[cell]
                report[cell]=dict(events=len(row['events']),digest=digest(row),result=row['result'])
            check=tape.load(path)
            check.time=tape.Clock()
            rows=controls.exercise(check)
            if arm=='v5':
                old=rows
            assert len(rows)==82 and rows==old
            report['prior']=dict(cases=len(rows),passed=sum(r['ok'] for r in rows.values()),digest=digest(rows))
    return out

if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1])),indent=2,sort_keys=True))
