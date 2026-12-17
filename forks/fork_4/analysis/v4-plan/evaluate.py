"""Materialize disposable v3 variants, prove the refactor and compare every pair of switches."""
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from hashlib import sha256
from pathlib import Path
import json
import runpy
import subprocess
import sys
import tempfile

HERE=Path(__file__).resolve().parent
PREV=HERE.parent/'v3-plan'
sys.path[:0]=[str(HERE),str(PREV)]
import space
import matrix as old

SOURCE='15393cfb24a079e0feb74d87ad98b5c2dd932cc9'
DIST='af4380d505612bc171734d97b5985041b16712d3'
V3='f2819a2558367407e2bc447d9c0bfbda6ea8722ed01ba4304dd1d1b4fb09cbb7'
INITIAL='48d998337da8c9b33ad58376eb9c8a1d12c8ff919fdaf9e1b241e1831f54ce04'
REVISED='aac14272481974d7f509e30f6b61ffe354ef698b529c4aa393f86553531b3178'
OMIT=('held_ids','_obs','_facts')
ARMS=('v3','V','R','A','VR','VA','RA','VRA','H','VH','RH','AH','VRH','VAH','RAH','VRAH',
      'G','T','VG','VT','TG','VTG','TA','RG','VTA','VRG')
FINAL=('v3','M','G','MG','W','U','WU','WG','UG','WUG','V','VU','VG','VUG')
DIRECT=('v3','W','K','G','WK','WG','KG','WKG')
NARROW='85a1ee8162d457d982c66bc06ab37cb3dda76965598555738b10452c297c40d4'
PAIRED=('v3','D','J','DJ','MG','G','DG')
PAIRED_SHA='5d67a117a4741a394919897a36d752e8d4795a69f5dc8e2e9eb8e1b05b2efe48'
DEPTH={'D':2,'M':1,'V':18,'W':19}
RESERVATION='cc73df5963532e3d14d50a02fdcf0400614c4803c684ecfcb7612e07ced2cbeb'
MINIMAL='72e9d226b14fe27a35c49e88b95af826379fc240a32a5f3244bca6cc5f828d5d'
TMP=Path('/tmp/oro-f4-v1')
digest=old.fingerprint


@cache
def control():
    old.check_pins()
    for rev,name in [(SOURCE,'agent.py'),(DIST,'agent.py'),(DIST,'dist/agent.py')]:
        path=old.FORK/name
        raw=subprocess.check_output(['git','show',rev+':'+str(path.relative_to(old.ROOT))],cwd=old.ROOT)
        assert len(raw)==899314 and sha256(raw).hexdigest()==V3
    return raw.decode()


@cache
def trial(arm):
    assert arm in ARMS+FINAL+DIRECT+PAIRED
    src=control()
    for symbol,group in [('R','stock'),('A','approval'),('H','search')]:
        if symbol in arm:
            src=runpy.run_path(str(HERE/group/'trial.py'))['transform'](src)
    if 'T' in arm:
        src=runpy.run_path(str(HERE/'stock/trial.py'))['bounded'](src)
    if 'U' in arm:
        src=runpy.run_path(str(HERE/'stock/trial.py'))['directed'](src)
    if 'K' in arm:
        src=runpy.run_path(str(HERE/'stock/trial.py'))['directive'](src)
    if 'G' in arm:
        src=runpy.run_path(str(HERE/'approval/trial.py'))['single_reply'](src)
    if 'J' in arm:
        src=runpy.run_path(str(HERE/'approval/trial.py'))['paired'](src)
    if arm[0] in DEPTH:
        src=space.factor(src,DEPTH[arm[0]],OMIT)[0]
    if arm=='DJ':
        assert sha256(src.encode()).hexdigest()==PAIRED_SHA
    if arm=='WKG':
        assert sha256(src.encode()).hexdigest()==NARROW
    if arm in ('MG','WUG'):
        assert sha256(src.encode()).hexdigest()==(MINIMAL if arm=='MG' else RESERVATION)
    if arm=='VRA':
        assert sha256(src.encode()).hexdigest()==INITIAL
    if arm=='VTG':
        assert sha256(src.encode()).hexdigest()==REVISED
    return src


def write(folder,arm):
    path=Path(folder)/(arm+'.py')
    path.write_text(trial(arm))
    return path


def run(folder,arms):
    paths={name:write(folder,name) for name in arms}
    def execute(name):
        cmd=[sys.executable,'-IB',str(PREV/'panels.py'),str(paths[name]),'--guards']
        data=json.loads(subprocess.check_output(cmd))
        assert data['sha256']==sha256(paths[name].read_bytes()).hexdigest()
        return data
    with ThreadPoolExecutor(max_workers=4) as pool:
        results=dict(zip(arms,pool.map(execute,arms),strict=True))
    base=results['v3']
    out=dict(source=SOURCE,distribution=DIST,freeze=old.FREEZE,v2=old.room.PIN,v0=old.V0,
             reference_extras=base['extra'],reference_suites=base['self_check'],arms={})
    for name,row in results.items():
        raw=paths[name].read_bytes()
        neutral={}
        if name[0] in DEPTH:
            original=trial(name[1:] or 'v3')
            shared,counts=space.factor(original,DEPTH[name[0]],OMIT)
            assert shared==raw.decode() and space.prove(original,shared,counts)
            assert all(row[k]==results[name[1:] or 'v3'][k] for k in ('panels','extra','suites'))
            neutral=dict(expanded_equal=True,counts=counts,unshared_bytes=len(original.encode()))
        changes=old.differences(base,row)
        for diff in changes:
            diff['v3']=diff.pop('v2')
        panels={k:dict(rows=len(v),passed=sum(x['ok'] is True for x in v),
                       ungraded=sum(x['ok'] is None for x in v),requests=sum(x['requests'] for x in v),
                       digest=digest(v)) for k,v in row['panels'].items()}
        out['arms'][name]=dict(sha256=row['sha256'],bytes=len(raw),size_ok=len(raw)<900000,
            neutral=neutral,panels=panels,changed_rows=changes,
            extras_changed={k:v for k,v in row['extra'].items() if v!=base['extra'][k]},
            suite_hashes={k:digest(v) for k,v in row['suites'].items()},
            changed_suites=[k for k,v in row['suites'].items() if v!=base['suites'][k]])
    return out


if __name__=='__main__':
    TMP.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=TMP) as tmp:
        arms=PAIRED if '--paired' in sys.argv else DIRECT if '--direct' in sys.argv else FINAL if '--final' in sys.argv else ARMS
        print(json.dumps(run(tmp,arms),sort_keys=True,indent=2))
