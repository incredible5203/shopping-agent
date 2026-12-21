"""Score v90 alternatives using pinned v89 rows and newly observed independent baselines."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy
J=Path(__file__).parent
H=runpy.run_path(str(J/'ceiling-run-Codex.py'))
R,D,sha,pack,norm=(H[k]for k in ('R','D','sha','pack','norm'))
prior=json.loads((D/'cross-Codex.json').read_bytes())
read=lambda f:json.loads(f.read_bytes())
panels=(*R['names'],'authority','words','speech')
def reference(name,cs):
    if name in R['names']:
        file=D/f'amount-{name}-Codex.json.xz'
        d=R['unpack'](file)
        earlier,checksum=R['earlier'](name,cs)
        assert checksum==d['previous'] and d['specs']==cs
        rows=earlier.get('base',{})|d['base']|earlier.get('patch',{})|d['patch']
        assert sha(pack(rows))==prior['panels'][name]['joint89']['sha256']
        return rows
    if name=='authority':
        file=D/'authority-probe-Codex.json.xz'
        record=read(file.with_suffix(''))
        assert sha(file.read_bytes())==record['sha256'] and record['arms']['joint-patch']['sha256']==H['G']['PIN']
        d=R['unpack'](file)
        assert d['specs']==cs
        return d['base']|d['delta']['joint-patch']
    return {}
def score(name,a,b,cs):
    metrics=R['stats'](name,b,a,cs)
    out=dict(total=metrics['groups']['all'],exceptions=metrics['exceptions'])
    failures=Counter()
    gains=Counter()
    losses=Counter()
    errors=Counter()
    for k,t in b.items():
        ref=a[k]
        part=k.split('/')
        label=part[-1]if name in ('words','speech','novel','controls')else part[1]
        if t['errors']:failures[label]+=1
        if t['errors']and not ref['errors']:losses[label]+=1
        if not t['errors']and ref['errors']:gains[label]+=1
        errors.update(t['errors'])
    out.update(errors=errors,failed=failures,gains=gains,losses=losses)
    if name=='speech':
        results={}
        for k,r in b.items():
            actor=k.split('/')[2]
            m=results.setdefault(actor,Counter())
            m.update(visits=1,correct=int(not r['errors']),lost=int(not a[k]['errors']and bool(r['errors'])),
                     charges=int('unauthorized charge'in r['errors']),missed=int('missed order'in r['errors']))
            if k.endswith('/neutral'):
                head=k.rsplit('/',1)[0]
                payments={b[head+'/'+suffix]['actual']['paid']for suffix in ('neutral','paused','unchanged')}
                m.update(text_sensitive=int(len(payments)>1))
        out['actors']=results
    return out
def process(q,v,mode,name):
    cs=norm(H['specs'](name))
    base=reference(name,cs)
    arms=['base','patch','paired']
    if name=='speech':arms+=['verified','suspended','guarded','release','mandate']
    programs=H['sources'](v,arms)
    src={k:dict(bytes=len(t.encode()),sha256=sha(t.encode()))for k,t in programs.items()}
    f=q/f'ceiling-{name}-Codex.json.xz'
    if mode=='build':
        raw={n:read(q/f'{name}-{n}.json')for n in arms if n!='base'or not base}
        if base:raw['base']=base
        assert all(m.keys()==cs.keys()for m in raw.values())
        data=dict(delta={arm:{k:r for k,r in raw[arm].items()if r!=raw['base'][k]} for arm in arms[1:]})
        if not base:data.update(specs=cs,base=raw['base'])
        f.write_bytes(lzma.compress(pack(data),preset=2))
    data=R['unpack'](f)
    if not base:
        assert data['specs']==cs
        base=data['base']
    report=dict(archive=sha(f.read_bytes()),inputs=sha(pack(cs)),baseline=sha(pack(base)),reverse=len(list(cs)[::-19]),
        programs=src,arms={})
    assert data['delta'].keys()==set(arms[1:])
    for arm in arms:
        sample=base|data['delta'].get(arm,{})
        if mode=='build':assert sample==raw[arm]
        assert sample.keys()==cs.keys()
        s=report['arms'][arm]=score(name,base,sample,cs)
        print(name,arm,{k:z for k,z in s['total'].items()if k in('visits','correct','gains','losses','changed_calls','adverse','higher','increased','prohibited','missed','new')},flush=True)
    file=f.with_suffix('')
    if mode=='build':file.write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
    else:assert mode=='verify' and report==read(file)
if __name__=='__main__':
    q,v=map(Path,sys.argv[1:3])
    for name in sys.argv[4:]or panels:process(q,v,sys.argv[3],name)
