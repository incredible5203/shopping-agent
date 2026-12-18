"""Reproduce the two earlier public studies and compare a nominated temporary combination."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import runpy
import sys

HERE=Path(__file__).resolve().parent
load=lambda path:runpy.run_path(str(path))
A=load(HERE/'entry-Codex.py')
S=load(HERE.parent/'v35-plan/entry-scope-Codex.py')
T=load(HERE.parent/'v35-build/entry-Codex.py')
U=load(HERE.parent/'v34-plan/intake-window-alias-Codex.py')
V=load(HERE.parent/'v35-plan/entry-verify-Codex.py')
TAGS=('candle','carafe','skillet','pressure','teapot','shared')


def prior():
    old,pressure,study=map(V['load'],('store','pressure','scope'))
    prior={}
    for group in TAGS[:4]:
        data=pressure if group=='pressure' else old
        arm=data['arms']['both']
        refs=(arm if group=='pressure' else arm[group])['refs']
        expected={k:data['records'][r] for k,r in refs.items()}
        expected.update({k:study['records'][r] for k,r in study['arms']['pending'][group]['changes_against_both'].items()})
        prior[group]=expected
    teapot=json.loads((HERE.parent/'v35-build/entry-Codex.json').read_bytes())
    prior['teapot']={k:teapot['records'][ref] for k,ref in teapot['arms']['v35'].items()}
    return prior


def run(job):
    key,path=job
    _,trial=S['run'](job)
    agent=T['F']['load'](str(path))
    data=trial['data']
    data['teapot']={k:T['run'](agent,k,c,True) for k,c in T['cases']().items()}
    data['shared']={}
    for name in U['scenarios']():
        for stopped in (False,True):
            row=U['exercise'](agent,name,stopped)
            data['shared'][('stopped' if stopped else 'open')+'/'+name]=dict(public=row)
    return key,trial


def inspect(group,row):
    p=row['public']
    if group=='teapot':
        return p['errors'],[len(p['calls']),len(p['model']),len(p['messages']),sum(x['order']['total'] for x in p['payments'])]
    if group=='shared':
        return [p['fault']] if p['fault'] else [],[len(p['calls']),0,0,0]
    return p['faults'],[len(p['actions']),len(p.get('model',[])),len(p.get('messages',p.get('contacts',[]))),p.get('amount',p.get('charge',0))]


def summarize(group,base,rows,records):
    assert base.keys()==rows.keys()
    details=dict(clean=0,effort=[0]*4,changed={},fixed=[],lost=[],protected=[],added={},residual={})
    for key,row in rows.items():
        before=base[key]
        old,_=inspect(group,before)
        faults,effort=inspect(group,row)
        if before!=row or group=='shared':
            digest=sha256(json.dumps(row,sort_keys=True).encode()).hexdigest()[:20]
            assert records.setdefault(digest,row)==row
            if before!=row:
                details['changed'][key]=digest
            if group=='shared':
                details.setdefault('shared_refs',{})[key]=digest
        if not faults:
            details['clean']+=1
        else:
            details['residual'][key]=faults
        if not old and before['public']!=row['public']:
            details['protected'].append(key)
        if old and not faults:
            details['fixed'].append(key)
        if faults and not old:
            details['lost'].append(key)
        added=set(faults)-set(old)
        if added:
            details['added'][key]=sorted(added)
        details['effort']=[x+y for x,y in zip(details['effort'],effort,strict=True)]
    return details


def compare(paths):
    originals=prior()
    with ProcessPoolExecutor(max_workers=2) as pool:
        result=dict(pool.map(run,paths.items()))
    baseline=result['v35']['data']
    for group,rows in originals.items():
        assert baseline[group]==rows,(group,[k for k in rows if rows[k]!=baseline[group][k]])
    out=dict(arms={},records={})
    for label,trial in result.items():
        arm=out['arms'][label]=dict(bytes=trial['bytes'],sha256=trial['sha256'])
        for group in TAGS:
            arm[group]=summarize(group,baseline[group],trial['data'][group],out['records'])
    return out


def main(control,external=None):
    room=A['control'](control)
    with TemporaryDirectory() as work:
        paths={'v35':control}
        choices={'layout':room,'reader':A['apply'](room)}
        if external and str(external)=='--explore':
            base=A['read'](room)
            gift=A['gift'](base)
            both=A['follow'](gift)
            choices={'syntax':base,'gift':gift,'follow':both,'bind':A['optional'](both)}
            external=None
        for tag,text in choices.items():
            paths[tag]=Path(work)/(tag+'.py')
            paths[tag].write_text(text)
        if external:
            paths['combined']=external
        return compare(paths)


if __name__=='__main__':
    if not __debug__: raise SystemExit('Run with assertions.')
    result=main(*map(Path,sys.argv[1:]))
    print(json.dumps(result,indent=1))
    if '--explore' in sys.argv:sys.exit(0)
    for group in TAGS:
        assert not result['arms']['layout'][group]['changed']
        for arm in result['arms'].values():
            assert not arm[group]['protected'] and not arm[group]['added']
