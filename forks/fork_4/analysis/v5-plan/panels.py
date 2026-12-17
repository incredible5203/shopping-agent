"""Compare every switch on the same recorded observations, scripts and control suites."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
import variants as v


def run(folder, arms):
    paths={name:v.write(folder,name) for name in arms}
    def call(name):
        data=json.loads(subprocess.check_output([sys.executable,'-IB',str(v.e.PREV/'panels.py'),
                                                 str(paths[name]),'--guards']))
        assert data['sha256']==sha256(paths[name].read_bytes()).hexdigest()
        return data
    with ThreadPoolExecutor(max_workers=3) as pool:
        results=dict(zip(arms,pool.map(call,arms),strict=True))
    base=results['v4']
    prior=v.read(v.Z/'out/source.json')['panels']
    assert v.digest(base['panels'])==prior['digest']
    assert v.digest(base['extra'])==prior['extra']
    assert {k:v.digest(g) for k,g in base['suites'].items()}==prior['suites']
    out=dict(build=v.BUILD,source=v.SOURCE,control=v.PIN,freeze=v.e.old.FREEZE,v2=v.e.old.room.PIN,
             v0=v.e.old.V0,reference_extras=base['extra'],reference_suites=base['self_check'],arms={})
    for name,row in results.items():
        raw=paths[name].read_bytes()
        neutral={}
        if name[0] in v.DEPTH:
            before=name[1:] or 'v4'
            original=v.trial(before)
            src,counts=v.e.space.factor(original,v.DEPTH[name[0]],v.skip)
            assert src.encode()==raw and v.e.space.prove(original,src,counts)
            assert all(row[k]==results[before][k] for k in ('panels','extra','suites'))
            neutral=dict(expanded_equal=True,counts=counts,unshared_bytes=len(original.encode()))
        changes=v.e.old.differences(base,row)
        for diff in changes:
            diff['v4']=diff.pop('v2')
        panels={k:dict(rows=len(g),passed=sum(r['ok'] is True for r in g),
                  ungraded=sum(r['ok'] is None for r in g),requests=sum(r['requests'] for r in g),
                  digest=v.digest(g)) for k,g in row['panels'].items()}
        out['arms'][name]=dict(sha256=row['sha256'],bytes=len(raw),size_ok=len(raw)<900000,
            neutral=neutral,panels=panels,changed_rows=changes,
            extras_changed={k:x for k,x in row['extra'].items() if x!=base['extra'][k]},
            suite_hashes={k:v.digest(g) for k,g in row['suites'].items()},
            changed_suites=[k for k,g in row['suites'].items() if g!=base['suites'][k]])
    return out


if __name__=='__main__':
    v.e.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=v.e.TMP) as tmp:
        print(json.dumps(run(tmp,sys.argv[1:] or v.ARMS),sort_keys=True,indent=2))
