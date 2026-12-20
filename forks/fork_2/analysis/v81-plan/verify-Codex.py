"""Recompute the original control, source identities and buyer-visible effects of all proposed programs."""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
from collections import Counter
import runpy,json,lzma,sys,types
if not __debug__:raise SystemExit('Require assertions')
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
N=A/'v80-plan'
H=A/'v80-build'
T,R,P,D,S=[runpy.run_path(str(J/(name+'-Codex.py')))for name in ('trials','retained','pairs','products','screen')]
V=runpy.run_path(str(N/'verify-Codex.py'))
read,unpack,digest=map(V.get,('read','unpack','digest'))
selected=T['flags']
base='v80'
frozen=read(H/'validation-Codex.json')
wide=[base,selected,'b','s','bs','loose','block']
def programs(q=None):
    records={}
    manifest=read(q/'sources.json')['trials']if q else {}
    for arm in T['arms']:
        raw=T['build'](arm).encode()
        assert len(raw)<900000
        d=records[arm]=dict(bytes=len(raw),room=899999-len(raw),sha256=sha256(raw).hexdigest())
        if q:assert raw==(q/f'arms/{arm}.py').read_bytes()and d==manifest[arm]
    assert records[base]==frozen['proposal']
    assert len(records)==67 and records[selected]==dict(bytes=899316,room=683,sha256='638a5d367ebd9fde9faaea157508779150d3daa8a462087429cb7fc3777cbd94')
    proof=T['proof']()
    assert proof==dict(saved=854,calls=110,sha256=records['local']['sha256'])
    if q:assert read(q/'local.json')==proof
    return dict(local=proof,sources=records)
def delta(ref,new):
    assert ref.keys()==new.keys()
    return {k:v for k,v in new.items()if v!=ref[k]}
def collect(q):
    ref,candidate=P['collect'](q,selected)
    data={name:{base:old,selected:delta(old,candidate[name])}for name,old in ref.items()}
    for name in ('lighting','packs'):
        assert read(q/f'{name}-v80.json')==ref[name]
        for arm in (['b','s','bs']if name=='packs'else ['bs']):
            data[name][arm]=delta(ref[name],read(q/f'{name}-{arm}.json'))
    for name,arms in [('studio',T['arms']),('wide',wide),('language',wide)]:
        old=read(q/f'{name}-v80.json')
        data[name]={base:old}
        for arm in arms:
            if arm!=base:data[name][arm]=delta(old,read(q/f'{name}-{arm}.json'))
    return data
def evaluate(data):
    before=S['earlier']()
    assert set(data)==set(before)|{'studio','wide','language'}
    results={}
    for name,group in data.items():
        ref=group[base]
        if name in before:assert ref==before[name]
        arms=T['arms']if name=='studio'else wide if name in ('wide','language')else [base,selected]+(['b','s','bs']if name=='packs'else ['bs']if name=='lighting'else [])
        assert set(arms)==set(group)
        summary=results[name]={}
        for arm in arms:
            changes=group[arm]
            if arm!=base:assert all(v!=ref[k]for k,v in changes.items())
            if arm=='local':assert not changes
            rows=ref|changes
            if name=='language':
                assert len(rows)==66 and all(v[0]==ref[k][0]for k,v in rows.items())
                summary[arm]=dict(missed=[sum(want and not r[i]for want,*r in rows.values())for i in (0,1)],
                    false=[sum(not want and r[i]for want,*r in rows.values())for i in (0,1)])
                continue
            if name=='studio':
                assert len(rows)==90
                if arm in wide:
                    full=data['wide'][base]|data['wide'][arm]
                    assert rows=={k:full[k]for k in rows}
            if name=='wide':assert len(rows)==360
            metric=P['measure']if arm in ('block','loose')else P['protect']
            score=summary[arm]=metric(ref,rows)
            assert score['totals']['cost']==score['totals']['calls']==0
    assert len(before)==17 and sum(map(len,before.values()))==6488
    for arm,expected in [(base,(5432,1808,768,24,256,2576,4540,38370)),(selected,(5736,1888,568,0,176,2456,4492,38322))]:
        totals=Counter()
        for name in before:
            score=results[name][arm]
            totals.update(score['totals'])
            totals.update(score['errors'])
        assert tuple(totals[k]for k in ('correct','valid','unauthorized payment','unauthorized edit','missed order','attempts','writes','steps'))==expected
        assert totals['messages']==18690 and totals['repeated rejected write']==8 and totals['wrong receipt']==16
    for group,arms,expected in [
        ('studio',[base,'b','s','q','w','quoted_cancel','h',selected],[33,33,37,36,35,36,35,78]),
        ('studio',[selected.replace(k,'')for k in selected],[74,48,57,57,75,63]),
        ('wide',wide,[160,318,160,172,180,318,270]),
        ('packs',[base,'b','s','bs',selected],[48,48,80,88,88])]:
        assert [results[group][arm]['totals']['correct']for arm in arms]==expected
    for a in ('bs',selected):
        assert results['language'][a]==dict(false=[0,0],missed=[0,0])
    assert results['language']['loose']['false']==[30,30]
    assert sum(results['wide']['block']['losses'].values())==60
    assert results['wide'][selected]['errors']=={'unauthorized payment':36,'unauthorized edit':6,'cart':6}
    assert results['wide'][selected]['recovered']=={'paper stop':12}
    for k,row in data['packs'][base].items():
        if k.startswith('tie/'):
            for a in (base,selected):
                rows=data['packs'][a]
                tie=rows.get(k,row)
                other=k.replace('tie/','hidden/')
                hidden=rows.get(other,data['packs'][base][other])
                assert all(tie[t]==hidden[t]for t in ('observed','states','initial','requested'))
                assert tie['public']['calls'][:-1]==hidden['public']['calls'][:-1]
                assert tie['public']['paid']==396 and hidden['public']['paid']==397
    return results
def links(q=None):
    rows=read(q/'links.json'if q else J/'links-Codex.json')
    assert rows['facts']==read(N/'audit-Codex.json')['mixed']['facts']
    assert sum(v['correct']for v in rows['facts'].values())==4
    assert len(rows['custom']['changes'])==32
    assert rows['custom']['sha256']==T['H'](T['one'](T['build'](selected),'and(literal and self.request_scope()or full(','and(literal or full('))
    assert len(rows['rejects'])==8
    for key,v in rows['rejects'].items():
        lasting=key.endswith('/any')
        public=v['public']
        assert not v['errors']and public['paid']==(0 if lasting else 396)
        assert sum(c.endswith(' refused')for c in public['calls'])==(3 if lasting else 1)
        assert ('cart_basket'in v['trace'][-1]['path'])==lasting
    return digest(rows)
def controls(q):
    f=V['V']['controls']
    result=types.FunctionType(f.__code__,dict(f.__globals__,selected=selected))(q)
    assert all(v==frozen[k]for k,v in result.items())
    return result
def products(q=None):
    ref0=V['V']['V']['V']['prior']['pack']
    ref=ref0['v75']|ref0['k']
    name='products-Codex.json.xz'
    if q is None:data=unpack(J/name)
    else:
        assert read(q/'products-v80.json')==ref==D['A']['index'](read(q/f'pack-{selected}.json'))
        data=dict(evidence=read(q/'evidence.json'))
        for arm in D['arms']:
            assert (q/f'arms/{arm}.py').read_text()==D['source'](arm)
            data[arm]=delta(ref,read(q/f'products-{arm}.json'))
        (q/name).write_bytes(pack(data))
    reports={}
    for arm in D['arms']:
        changes=data[arm]
        assert all(v!=ref[k]for k,v in changes.items())
        d=reports[arm]=D['measure'](ref,ref|changes,arm)
        d['evidence']=[k for k,r in data['evidence'][arm].items()if r['accepted']]
        assert len(data['evidence'][arm])==24
        assert all(not k.endswith('/1')for k in d['evidence'])
        assert 'irrelevant/1/0'in d['evidence']
    for arm,correct,wrong,higher in zip(D['arms'],(42,39,40,39,39,39),(11,5,10,10,5,10),(2,2,1,1,1,1),strict=True):
        item=reports[arm]
        assert item['result']['correct']==correct and item['result']['wrong']==wrong
        assert not item['losses']and len(item['increased']['cost'])==higher
        assert len(item['new_wrong'])==wrong-5
    assert len(data['evidence']['v80'])==24 and not any(r['accepted']for r in data['evidence']['v80'].values())
    return dict(records=digest(data),experiments=reports)
def pack(raw):
    return lzma.compress(json.dumps(raw,sort_keys=True,separators=(',',':')).encode(),preset=4)
def audit(q):
    raw=collect(q)
    scores=evaluate(raw)
    packed=pack(raw)
    (q/'outcomes-Codex.json.xz').write_bytes(packed)
    return dict(**programs(q),**controls(q),mixed=products(q),links=links(q),scores=scores,selected=selected,
                records=sha256(packed).hexdigest(),release=False)
def archived():
    record=read(J/'audit-Codex.json')
    assert record['selected']==selected and record['release']is False
    file=J/'outcomes-Codex.json.xz'
    assert sha256(file.read_bytes()).hexdigest()==record['records']
    assert evaluate(unpack(file))==record['scores']
    assert runpy.run_path(str(J/'residual-Codex.py'))['report'](file)==read(J/'residual-Codex.json')
    for k,v in programs().items():assert v==record[k]
    assert products()==record['mixed'] and links()==record['links']
    for k in ('extra','inherited','alternating','questions'):assert record[k]==frozen[k]
    report=record['retained']
    R['validate'](report)
    assert report['source']==record['sources'][selected]
    build=read(J/'comparison-Codex.json')
    assert build['ok']and build['compared']==report['compared']and build['artifact_sha256']==record['sources'][selected]['sha256']
    gates=read(J/'gates-Codex.json')
    assert gates['sha256']==record['sources'][selected]['sha256'] and gates['current_passed']==report['current'] and gates['historical']==report['historical']
    team=(J/'team-Codex.txt').read_text().splitlines()
    assert team[0]==report['team']and team[-1]==report['worst']and all(s.endswith(' 0 0')for s in team[1:-1])
    print('Verified v80, all successor sources and action pairs, retained checks and separate diagnostic experiments.')
if __name__=='__main__':
    if sys.argv[1]=='--archive':archived()
    else:
        q=Path(sys.argv[1])
        result=audit(q)
        if '--panels'not in sys.argv:result['retained']=R['check'](q,selected)
        print(json.dumps(result,sort_keys=True,indent=1))
