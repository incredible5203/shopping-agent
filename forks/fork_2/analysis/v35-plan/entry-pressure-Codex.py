"""Public-entry challenge with two step limits and the same words at differing decision times."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import sys,json,runpy

HERE=Path(__file__).resolve().parent
FORK=HERE.parents[1]
A=runpy.run_path(str(HERE/'entry-Codex.py'))
B=runpy.run_path(str(HERE.parent/'v34-build/entry-Codex.py'))
CAP=runpy.run_path(str(HERE.parent/'v34-plan/capacity-Codex.py'))


def cases():
    cases={}
    pick = 'I want rose gold.'
    stop = pick+" Leave my cart alone. I'll handle payment myself."
    pay = pick+' I will pay myself.'
    request = B['BASIC']
    for bound in (16,32):
        for phase in ('optional','choice'):
            for tag,query,response,right,target in [
                    ('stop',request,stop,'stop','stop'),
                    ('pay',request,pay,'hold','prepare'),
                    ('prepare',B['HOLD'],pick,'hold','prepare'),
                    ('unheld',request,pick,'same','selected'),
                    ('release',B['HOLD'],pick+' Please pay now.','both','selected'),
                    ('label',request+' My next answer is the exact label text.',stop,'same','order'),
                    ('failed',request,dict(delivered=False,reply=stop),'same','reject' if phase=='choice' else 'order')]:
                cases[f'{bound}/{phase}/{tag}'] = dict(bound=bound,phase=phase,query=query,answers=[response],
                    rights=[right],target=target,event='',limit=1 if phase=='choice' else 2)
    return cases


def panel(job):
    key,path=job
    agent=B['F']['load'](str(path))
    out={}
    play=B['run_case']
    for label,case in cases().items():
        play.__globals__['BOUND']=case['bound']
        result=play(agent,case)
        assert result['public']==play(agent,case,False)['public']
        out[label]=result
    return key,out


def main(control,extra=None):
    raw=control.read_bytes()
    assert len(raw)==899816 and sha256(raw).hexdigest()==A['PIN']
    frozen=FORK/'agent_v34.py'
    if frozen.exists():
        assert raw==frozen.read_bytes()
    code=A['apply'](CAP['compact'](raw.decode(),5))
    with TemporaryDirectory() as work:
        paths=dict(base=control,both=Path(work)/'both.py')
        paths['both'].write_text(code)
        if extra:
            paths['combined']=extra
        pins={k:sha256(p.read_bytes()).hexdigest() for k,p in paths.items()}
        with ProcessPoolExecutor(max_workers=2) as pool:
            result=dict(pool.map(panel,paths.items()))
    data=dict(cases=cases(),pins=pins,arms={},records={})
    old=result['base']
    for tag,arm in result.items():
        out=data['arms'][tag]=dict(refs={},changed=[],fixed=[],lost=[],protected=[],failures=[])
        for name,value in arm.items():
            ref=sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()[:20]
            assert data['records'].setdefault(ref,value)==value
            out['refs'][name]=ref
            a,b=old[name]['public'],value['public']
            if a!=b:
                out['changed'].append(name)
                if not a['faults']:
                    out['protected'].append(name)
            if b['faults']:
                out['failures'].append(name)
            if b['faults'] and not a['faults']:
                out['lost'].append(name)
            if a['faults'] and not b['faults']:
                out['fixed'].append(name)
    return data


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run with assertions.')
    data=main(*map(Path,sys.argv[1:]))
    print(json.dumps(data,indent=1))
    for arm in data['arms'].values():
        assert not arm['lost'] and not arm['protected']
