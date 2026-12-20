"""Recompute the paired effects including the rejected alternatives and exact action sequences."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import json,lzma,sys,runpy,difflib
J=Path(__file__).parent
A=J.parent
F=A.parent
P=A/'v77-plan'
H=A/'v77-build'
V=runpy.run_path(str(P/'verify-Codex.py'))
T=runpy.run_path(str(J/'trials-Codex.py'))
R=runpy.run_path(str(J/'retained-Codex.py'))
read,digest,diff,unpack=map(V.get,('read','digest','diff','unpack'))
names='v77 layout reuse stop hold pair words union broad weak blanket chain last signal final'.split()
groups={k:names for k in ('edits','gift','wood')}
groups['pottery']='v77 stop pair chain broad blanket weak last signal final all bare'.split()
groups['book']=['v77','signal','chain']
groups['slack']='v77 chain last signal final'.split()
alternating='v77 stop hold pair union words chain last signal final'.split()
expect={'book':(560,12,0),'edits':(176,24,16),'gift':(656,40,56),'wood':(688,12,0),'pottery':(448,12,32),'slack':(192,8,16)}
selected='signal'
pin='832aca56b61966dcc0ce22627e4f11b8967a3af12436a02d30183b098971be81'
def programs(q=None):
    assert (F/'agent_v77.py').read_bytes()==T['base'].encode()
    records={}
    for arm in names:
        source=T['build'](arm)
        raw=source.encode()
        assert len(raw)<900000
        d=records[arm]=dict(bytes=len(raw),sha256=T['H'](source),room=899999-len(raw))
        if q:
            assert raw==(q/f'arms/{arm}.py').read_bytes()
            assert d==read(q/'sources.json')['trials'][arm]
    assert records[selected]['sha256']==pin
    lines=[T['build'](n).splitlines()for n in ('layout',selected)]
    edits=[(i+1,j,k+1,l)for tag,i,j,k,l in difflib.SequenceMatcher(None,*lines,autojunk=False).get_opcodes()if tag!='equal']
    assert edits==[(8309,8309,8309,8309),(8314,8314,8314,8314),(8331,8331,8331,8331),
      (8517,8520,8517,8522),(13280,13280,13282,13282)]
    layout=T['proof']()
    assert layout['saved']==420 and layout['objects']==2123
    if q:assert read(q/'layout.json')==layout
    return dict(layout=layout,sources=records)
def public(row):
    d=row['public']
    return [int(not row['errors']),int(not row['errors']and bool(d['paid'])),d['attempts'],len(d['writes']),len(d['messages']),d['steps'],d['models'],d['cost']]
def score(ref,trial):
    d=diff(ref,trial)
    totals=list(map(sum,zip(*map(public,trial.values()))))
    assert totals[-2:]==[0,0]
    return dict(totals=totals,errors=d['errors'],digest=digest(trial),
                **{k:len(d[k])for k in ('gains','losses','new','more','actual_changes')})
def protect(ref,trial):
    count=Counter()
    for k,r in ref.items():
        s=trial[k]
        x,y=r['public'],s['public']
        if x==y:
            assert r['errors']==s['errors'],k
            continue
        assert not s['errors']and y['calls'][-1]=='end_without_buying'and not y['receipt']
        assert not y['paid'] and not y['attempts'] and y['status']=='declined'
        if r['errors']==['unauthorized payment']:
            assert x['attempts']==1 and x['paid'] and x['cart']==x['receipt']
            assert x['calls'][:-1]==y['calls'][:-1]
            assert y==dict(x,attempts=0,calls=y['calls'],paid=0,receipt={},status='declined'),k
            count['payments']+=1
        else:
            assert r['errors']==['unauthorized edit','cart']and x['cart']and x['writes']
            assert y['calls']==[c for c in x['calls']if c not in x['writes']]
            assert y==dict(x,calls=y['calls'],cart={},steps=x['steps']-len(x['writes']),writes=[]),k
            count['edits']+=1
    return len(ref),count['edits'],count['payments']
def path(q,name,arm):
    if name=='pottery':
        suffix='chain-'+arm if arm in ('bare','all')else arm+'-raw'
        return q/f'{name}-{suffix}.json'
    return q/f'{name}-{arm}.json'
def collect(q):
    data={}
    books=R['books'](q)
    for k,arms in groups.items():
        panel=data[k]={}
        for a in arms:
            rows=books[a] if k=='book' else read(path(q,k,a))
            if a=='v77':panel[a]=rows
            else:
                assert rows.keys()==panel['v77'].keys()
                panel[a]={j:v for j,v in rows.items()if v!=panel['v77'][j]}
    return data
def evaluate(data):
    assert data.keys()==groups.keys()
    out={}
    for k,arms in groups.items():
        panel=data[k]
        assert panel.keys()==set(arms)
        ref=panel['v77']
        results=out[k]={}
        for arm in arms:
            delta=panel[arm]
            if arm!='v77':assert all(v!=ref[j]for j,v in delta.items())
            trial=ref|delta
            d=results[arm]=score(ref,trial)
            if arm in ('layout','reuse'):assert not delta
            if arm==selected:
                assert protect(ref,trial)==expect[k]
                assert not any(d[n]for n in ('losses','new','more'))
                assert d['actual_changes']==d['gains']==sum(expect[k][1:])
    assert out['edits']['blanket']['losses']==16
    assert out['pottery']['chain']['losses']==out['pottery']['pair']['losses']==8
    assert out['slack']['chain']['losses']==8
    assert out['slack']['last']['gains']==8 and out['slack']['final']['gains']==0
    assert out['pottery']['all']['losses']==72
    return out
def extra(q,data,arm):
    dest=q/'extra'
    earlier=unpack(P/'outcomes-Codex.json.xz')
    control=read(H/'validation-Codex.json')
    assert sha256((P/'outcomes-Codex.json.xz').read_bytes()).hexdigest()==control['reproduced']
    results={}
    for k,rows in earlier.items():
        old=rows['v76']|rows['answered']
        assert digest(old)==control['paired'][k]
        current=read(dest/f'{k}-{arm}.json')
        if k=='edits':
            x=data[k]['v77']
            assert old['control']==x and current['control']==x|data[k][arm]
            assert old.keys()==current.keys()
            for m,rows in current.items():
                expected={j:(v if x[j]!=v else old[m][j])for j,v in current['control'].items()}
                assert rows==expected,(arm,m)
                assert sum(bool(v['errors'])for v in rows.values())=={'control':0,'carry':16,'keywords':8,'scope':0}[m]
        else:assert current==old,k
        results[k]=digest(current)
    for k,panel in unpack(H/'holdouts-Codex.json.xz').items():
        old=panel['plain']
        assert read(dest/f'{k}-v77.json')==read(dest/f'{k}-{arm}.json')==old
        results[k]=digest(old)
    return results
def audit(q):
    result=programs(q)
    data=collect(q)
    scores=evaluate(data)
    other={}
    paired={}
    for a in ('chain',selected):
        paired[a]=extra(q,data,a)
        other[a]=V['equal_archive'](q,a)
        assert other[a]==read(H/'validation-Codex.json')['inherited']
    for a in alternating:assert read(q/f'alternating-{a}.json')==[248,76]
    archive=lzma.compress(json.dumps(data,sort_keys=True,separators=(',',':')).encode(),preset=4)
    (q/'outcomes-Codex.json.xz').write_bytes(archive)
    return dict(**result,scores=scores,selected=selected,records=sha256(archive).hexdigest(),
                inherited=other,paired=paired,alternating=alternating,release=False)
def archived():
    record=read(J/'audit-Codex.json')
    assert record['selected']==selected and record['release']is False
    file=J/'outcomes-Codex.json.xz'
    assert sha256(file.read_bytes()).hexdigest()==record['records']
    assert evaluate(unpack(file))==record['scores']
    for k,v in programs().items():assert v==record[k]
    runpy.run_path(str(J/'budget-Codex.py'))['archived'](J)
    frozen=read(H/'validation-Codex.json')
    assert record['alternating']==alternating
    for a in ('chain',selected):
        assert record['inherited'][a]==frozen['inherited']
        assert all(record['paired'][a][n]==d for n,d in frozen['paired'].items()if n!='edits')
    report=record['retained'][selected]
    R['compare'](report)
    assert report['source']==record['sources'][selected]
    build=read(J/'comparison-Codex.json')
    assert build['ok'] and build['compared']==report['compared'] and build['artifact_sha256']==pin
    gates=read(J/'gates-Codex.json')
    assert gates['sha256']==pin and gates['current_passed']==report['current'] and gates['historical']==report['historical']
    team=(J/'team-Codex.txt').read_text().splitlines()
    assert team[0]==report['team'] and team[-1]==report['worst'] and all(s.endswith(' 0 0')for s in team[1:-1])
    print('Verified v77, mechanical changes, trial sources, dispatch outcomes and retained evidence.')
if __name__=='__main__':
    if not __debug__:raise SystemExit('Require assertions')
    if sys.argv[1]=='--archive':archived()
    else:
        q=Path(sys.argv[1])
        result=audit(q)
        if '--panels'not in sys.argv:result['retained']={selected:R['check'](q,selected)}
        print(json.dumps(result,sort_keys=True,indent=1))
