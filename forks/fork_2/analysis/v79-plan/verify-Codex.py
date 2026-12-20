"""Reconstruct all trial sources and pair every external change with an observed v78 failure."""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
import sys,json,runpy,lzma
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
N=A/'v78-plan'
H=A/'v78-build'
T,M,B,R=[runpy.run_path(str(J/(name+'-Codex.py')))for name in ('trials','measure','preserved','retained')]
V=runpy.run_path(str(N/'verify-Codex.py'))
read,unpack,digest=map(V.get,('read','unpack','digest'))
selected='nrac'
pin='efa71a6e4a74f024d9eed983ea480ab9bba27464f82102ea9ae2f5d6236cc825'
frozen=read(H/'validation-Codex.json')
base='v78'
primary={k:T['arms']for k in ('camp','cart','bills')}
challenges={k:'v78 nrac nr ac sticky anyterm'.split()for k in ('awards','continuity')}
prior={k:[base,selected]for k in ('book','edits','gift','pottery','slack','wood')}
panels=primary|challenges|prior
# Visits, legitimate purchases, prevented charges, prevented edits.
expected={'camp':(464,64,96,0),'cart':(40,4,8,0),'bills':(336,108,136,12),
          'awards':(448,176,112,8),'continuity':(240,104,52,0),'book':(560,136,16,0),
          'edits':(176,0,0,0),'gift':(656,144,24,0),'pottery':(448,144,24,0),
          'slack':(192,64,64,0),'wood':(688,200,16,0)}
def programs(q=None):
    records={}
    manifest=read(q/'sources.json')['trials']if q else {}
    for arm in T['arms']:
        s=T['build'](arm)
        raw=s.encode()
        assert len(raw)<900000
        d=records[arm]=dict(bytes=len(raw),room=899999-len(raw),sha256=sha256(raw).hexdigest())
        if q:
            assert raw==(q/f'arms/{arm}.py').read_bytes() and manifest[arm]==d,arm
    assert records[base]==frozen['proposal'] and records[selected]['sha256']==pin
    proof=T['proof']()
    assert proof==dict(saved=365,objects=2124,layout=records['layout']['sha256'])
    if q:assert read(q/'layout.json')==proof
    return dict(layout=proof,sources=records)
def collect(q):
    raw={}
    before=B['original']()
    for name,arms in panels.items():
        rows=raw[name]={}
        for arm in arms:
            if name in prior:
                if arm==base:trial=before[name]
                elif name=='book':trial=B['book'](q,arm)
                elif name=='edits':trial=read(q/f'extra/edits-{arm}.json')['control']
                else:trial=read(q/f'{name}-{arm}.json')
            else:trial=read(q/f'{name}-{arm}.json')
            if arm==base:rows[base]=trial
            else:
                assert trial.keys()==rows[base].keys()
                rows[arm]={k:v for k,v in trial.items()if v!=rows[base][k]}
    return raw
def evaluate(raw):
    assert raw.keys()==panels.keys()
    earlier=B['original']()
    holdouts=unpack(H/'holdouts-Codex.json.xz')
    result={}
    for name,arms in panels.items():
        data=raw[name]
        assert data.keys()==set(arms)
        ref=data[base]
        if name in holdouts:assert ref==holdouts[name]['signal']
        if name in prior:assert ref==earlier[name]
        count,valid,payments,edits=expected[name]
        assert len(ref)==count
        summary=result[name]={}
        for arm in arms:
            delta=data[arm]
            if arm!=base:assert all(v!=ref[k]for k,v in delta.items())
            if arm=='layout':assert not delta
            rows=ref|delta
            metric=M['measure'] if arm in ('sticky','anyterm')else M['verify']
            report=summary[arm]=metric(ref,rows)
            assert report['totals']['cost']==report['totals']['calls']==0
            if arm in (base,selected):assert report['totals']['valid']==valid
        a,b=[summary[arm]for arm in (base,selected)]
        for label,n in [('unauthorized payment',payments),('unauthorized edit',edits)]:
            assert a['errors'].get(label,0)-b['errors'].get(label,0)==n
        assert b['public']==sum(b['gains'].values())==payments+edits
    for name,sticky,anyterm in [('bills',96,48),('awards',128,48),('continuity',104,24)]:
        for alt,n in [('sticky',sticky),('anyterm',anyterm)]:
            assert sum(result[name][alt]['losses'].values())==n
    return result
def controls(q):
    data=unpack(N/'outcomes-Codex.json.xz')
    data['edits'][selected]=data['edits']['signal']
    assert read(q/f'alternating-{selected}.json')==[248,76]
    extra=V['extra'](q,data,selected)
    inherited=V['V']['equal_archive'](q,selected)
    assert extra==frozen['extra']and inherited==frozen['inherited']
    budget=unpack(N/'questions-Codex.json.xz')
    for mode in ('control','aqs'):
        assert read(q/f'quest-{selected}-{mode}.json')==budget['control']|budget[mode]
    return dict(inherited=inherited,extra=extra,alternating=[248,76],
                questions=read(N/'budget-Codex.json')['records'])
def details(q=None):
    timing=read(q/'timing.json' if q else J/'timing-Codex.json')
    assert runpy.run_path(str(J/'timing-Codex.py'))['verify'](timing['records'])==timing['report']
    diagnostics=runpy.run_path(str(J/'diagnostics-Codex.py'))['check'](V,q)
    assert diagnostics==read(J/'diagnostics-Codex.json')
    mixed=runpy.run_path(str(J/'mixed-Codex.py'))['verify'](V,q)
    return dict(timing=digest(timing),diagnostics=digest(diagnostics),mixed=mixed)
def audit(q):
    raw=collect(q)
    scores=evaluate(raw)
    packed=lzma.compress(json.dumps(raw,sort_keys=True,separators=(',',':')).encode(),preset=4)
    (q/'outcomes-Codex.json.xz').write_bytes(packed)
    return dict(**programs(q),**controls(q),**details(q),scores=scores,selected=selected,
                records=sha256(packed).hexdigest(),release=False)
def archived():
    record=read(J/'audit-Codex.json')
    assert record['selected']==selected and record['release']is False
    file=J/'outcomes-Codex.json.xz'
    assert sha256(file.read_bytes()).hexdigest()==record['records']
    assert evaluate(unpack(file))==record['scores']
    for k,v in (programs()|details()).items():assert v==record[k]
    assert record['alternating']==[248,76]
    for k in ('extra','inherited'):assert record[k]==frozen[k]
    runpy.run_path(str(N/'budget-Codex.py'))['archived'](N)
    assert record['questions']==read(N/'budget-Codex.json')['records']
    report=record['retained']
    R['validate'](report)
    assert report['source']==record['sources'][selected]
    build=read(J/'comparison-Codex.json')
    assert build['ok']and build['compared']==report['compared']and build['artifact_sha256']==pin
    gates=read(J/'gates-Codex.json')
    assert gates['sha256']==pin and gates['current_passed']==report['current'] and gates['historical']==report['historical']
    team=(J/'team-Codex.txt').read_text().splitlines()
    assert team[0]==report['team']and team[-1]==report['worst']and all(s.endswith(' 0 0')for s in team[1:-1])
    print('Verified v78, all proposed source identities, all dispatch pairs and retained evidence.')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Require assertions')
    if sys.argv[1]=='--archive':archived()
    else:
        q=Path(sys.argv[1])
        result=audit(q)
        if '--panels'not in sys.argv:result['retained']=R['check'](q,selected)
        print(json.dumps(result,sort_keys=True,indent=1))
