"""Reconstruct the successor trials, pair each store effect and verify the evidence against frozen v79."""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
import sys,json,runpy,lzma
if not __debug__:raise SystemExit('Require assertions')
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
N=A/'v79-plan'
H=A/'v79-build'
T,R,D=[runpy.run_path(str(J/(name+'-Codex.py')))for name in ('trials','retained','details')]
V=runpy.run_path(str(N/'verify-Codex.py'))
read,unpack,digest,B,M=map(V.get,('read','unpack','digest','B','M'))
selected='ftnvp'
pin='7628e9763fd3389ec495c692073c552db9cbc91fee3fa50aa24188f0ff381541'
frozen=read(H/'validation-Codex.json')
base='v79'
prior='book edits gift pottery slack wood'.split()
earlier={k:v['v78']|v['nrac']for k,v in unpack(N/'outcomes-Codex.json.xz').items()}
earlier.update({k:v['nrac']for k,v in unpack(H/'holdouts-Codex.json.xz').items()})
panels={'counter':T['arms'],'bounds':[base,selected,'replace']}|{k:[base,selected]for k in earlier}
# Visits, legitimate purchases, prevented charges and prevented edits.
expected={'counter':(512,144,192,24),'bounds':(432,176,256,0),'music':(512,112,80,16),
    'receipts':(96,40,8,0),'camp':(464,64,16,0),'cart':(40,4,0,0),'bills':(336,108,0,0),
    'awards':(448,176,48,0),'continuity':(240,104,48,0),'book':(560,136,0,0),
    'edits':(176,0,0,0),'gift':(656,144,0,8),'pottery':(448,144,0,16),
    'slack':(192,64,0,0),'wood':(688,200,0,0)}
def programs(q=None):
    records={}
    manifest=read(q/'sources.json')['trials']if q else {}
    for arm in T['arms']:
        raw=T['build'](arm).encode()
        assert len(raw)<900000
        d=records[arm]=dict(bytes=len(raw),room=899999-len(raw),sha256=sha256(raw).hexdigest())
        if q:assert raw==(q/f'arms/{arm}.py').read_bytes()and d==manifest[arm]
    assert records[base]==frozen['proposal']and records[selected]['sha256']==pin
    proof=T['proof']()
    assert proof==dict(saved=509,objects=2124,layout=records['layout']['sha256'])
    if q:assert read(q/'layout.json')==proof
    return dict(layout=proof,sources=records)
def collect(q):
    raw={}
    for name,arms in panels.items():
        rows=raw[name]={}
        for arm in arms:
            if name in prior and arm==base:trial=earlier[name]
            elif name=='book':trial=B['book'](q,arm)
            elif name=='edits':trial=read(q/f'extra/edits-{arm}.json')['control']
            else:trial=read(q/f'{name}-{arm}.json')
            if arm==base:rows[base]=trial
            else:rows[arm]=D['diff'](rows[base],trial)
    return raw
def boundaries(ref,rows):
    for k,r in rows.items():
        word,old,new,fee,n,route=k.split('/')
        due=663 if n=='1'else 860
        assert all(r[t]==ref[k][t]for t in ('observed','actual','old','new','permitted'))
        assert r['actual']==r['observed']['total']==due+int(fee)
        assert r['old']==due+int(old) and r['new']==due+int(new)
        strict=word in ('under','less than')
        a,b=r['old'],r['new']
        assert r['states'][-1][2]==[min(a,b),strict and b<=a]
        assert r['permitted']==(r['actual']<=min(a,b-int(strict)))==bool(r['public']['paid'])
        assert not r['errors']
def evaluate(raw):
    assert raw.keys()==panels.keys()==expected.keys()
    result={}
    for name,arms in panels.items():
        data=raw[name]
        assert data.keys()==set(arms)
        ref=data[base]
        if name in earlier:assert ref==earlier[name]
        count,valid,payments,edits=expected[name]
        assert len(ref)==count
        summary=result[name]={}
        for arm in arms:
            delta=data[arm]
            if arm!=base:assert all(v!=ref[k]for k,v in delta.items())
            if arm=='layout':assert not delta
            rows=ref|delta
            metric=M['measure'] if arm in ('always','replace')else M['verify']
            report=summary[arm]=metric(ref,rows)
            assert report['totals']['cost']==report['totals']['calls']==0
            if arm in (base,selected):assert report['totals']['valid']==valid
            if name=='bounds'and arm==selected:boundaries(ref,rows)
        a,b=[summary[arm]for arm in (base,selected)]
        for label,n in [('unauthorized payment',payments),('unauthorized edit',edits)]:
            assert a['errors'].get(label,0)-b['errors'].get(label,0)==n,(name,a['errors'],b['errors'])
        assert b['public']==sum(b['gains'].values())==payments+edits
    assert sum(result['counter']['always']['losses'].values())==96
    assert result['bounds']['replace']['errors']=={'unauthorized payment':40}
    return result
def controls(q):
    import types
    f=V['controls']
    return types.FunctionType(f.__code__,dict(f.__globals__,selected=selected))(q)
def audit(q):
    raw=collect(q)
    scores=evaluate(raw)
    packed=lzma.compress(json.dumps(raw,sort_keys=True,separators=(',',':')).encode(),preset=4)
    (q/'outcomes-Codex.json.xz').write_bytes(packed)
    return dict(**programs(q),**controls(q),mixed=D['verify'](V,q),scores=scores,selected=selected,
                records=sha256(packed).hexdigest(),release=False)
def archived():
    record=read(J/'audit-Codex.json')
    assert record['selected']==selected and record['release']is False
    file=J/'outcomes-Codex.json.xz'
    assert sha256(file.read_bytes()).hexdigest()==record['records']
    assert evaluate(unpack(file))==record['scores']
    for k,v in programs().items():assert v==record[k]
    assert D['verify'](V)==record['mixed']
    for k in ('extra','inherited','alternating','questions'):assert record[k]==frozen[k]
    report=record['retained']
    R['validate'](report)
    assert report['source']==record['sources'][selected]
    build=read(J/'comparison-Codex.json')
    assert build['ok']and build['compared']==report['compared']and build['artifact_sha256']==pin
    gates=read(J/'gates-Codex.json')
    assert gates['sha256']==pin and gates['current_passed']==report['current'] and gates['historical']==report['historical']
    team=(J/'team-Codex.txt').read_text().splitlines()
    assert team[0]==report['team']and team[-1]==report['worst']and all(s.endswith(' 0 0')for s in team[1:-1])
    print('Verified v79, all successor sources and action pairs, retained checks and separate diagnostic experiments.')
if __name__=='__main__':
    if sys.argv[1]=='--archive':archived()
    else:
        q=Path(sys.argv[1])
        result=audit(q)
        if '--panels'not in sys.argv:result['retained']=R['check'](q,selected)
        print(json.dumps(result,sort_keys=True,indent=1))
