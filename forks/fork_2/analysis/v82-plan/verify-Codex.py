"""Audit unchanged controls, new visits and every disputed action. All traces stay available for inspection."""
from pathlib import Path
from functools import lru_cache
from hashlib import sha256
from collections import Counter
import json,lzma,sys,runpy,types
if not __debug__:raise SystemExit('Require assertions')
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
N=A/'v81-plan'
H=A/'v81-build'
F=A.parent
T=runpy.run_path(str(J/'trials-Codex.py'))
P=runpy.run_path(str(N/'pairs-Codex.py'))
R=runpy.run_path(str(J/'retained-Codex.py'))
D=runpy.run_path(str(J/'products-Codex.py'))
read=P['read']
base='v81'
draft=T['selected']
broad=T['overbroad']
selected=T['final']
stage=T['flags']
unpack=lambda p:json.loads(lzma.decompress(p.read_bytes()))
pack=lambda d:lzma.compress(json.dumps(d,sort_keys=True,separators=(',',':')).encode(),preset=4)
digest=lambda d:sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
prior=read(H/'validation-Codex.json')
def programs(q=None):
    records={}
    manifest=read(q/'sources.json')['trials']if q else {}
    for arm in T['arms']:
        raw=T['build'](arm).encode()
        assert len(raw)<900000
        d=records[arm]=dict(bytes=len(raw),room=899999-len(raw),sha256=sha256(raw).hexdigest())
        if q:assert raw==(q/f'arms/{arm}.py').read_bytes()and d==manifest[arm]
    assert records[base]==prior['source']
    assert len(records)==266 and records[draft]==dict(bytes=899942,room=57,sha256='faff1b804f460de2dcdc14d483eef2fcf418466fa6cb062a4ec7de9a5a1b5e06')
    assert records[broad]==dict(bytes=899901,room=98,sha256='2762ae7d915b61b2bf0cea8e78e463c528c1aa86e3a1498b897330d88a95ba9c')
    assert records[selected]==dict(bytes=899989,room=10,sha256='384ae60e6ea76195ab0d2a1197cedf7df66e9c52d417d46ad7e0c370016ddbc6')
    proof=T['proof']()
    assert proof==dict(saved=591,loads=dict(msg_used=40,order_events=25),sha256=records['local']['sha256'])
    if q:assert read(q/'local.json')==proof
    return dict(local=proof,actor_tuple=T['alias_proof'](),sources=records)
@lru_cache(None)
def earlier():
    data={n:d['v80']|d['bsqwch']for n,d in unpack(N/'outcomes-Codex.json.xz').items()if n!='studio'}
    return data|{n:r['bsqwch']for n,r in unpack(H/'holdouts-Codex.json.xz').items()}
def delta(ref,new):
    assert ref.keys()==new.keys()
    return {k:v for k,v in new.items()if v!=ref[k]}
def collect(q):
    _,candidate=P['collect'](q,selected)
    data={}
    for name,old in earlier().items():
        new=candidate[name]if name in candidate else read(q/f'{name}-{selected}.json')
        data[name]={base:old,selected:delta(old,new)}
    for name in ('workshop','contacts','budget','small','aliases','phrasing','promises'):
        old=read(q/f'{name}-{base}.json')
        names=[draft,selected,broad,'channels','pair']
        if name=='small':names=T['arms']
        elif name=='phrasing':names=[selected,broad,'pair']
        elif name=='promises':names=[selected,broad,'pair','k']
        elif name!='aliases':
            names+=['reads',stage,'faspkow']
            if name!='budget':names+=['local','opaque','block','trust']
        data[name]={arm:delta(old,read(q/f'{name}-{arm}.json'))for arm in names}
        data[name][base]=old
    return data
def no_harm(name,ref,trial):
    diff=P['M']['diff'](ref,trial)
    assert not any(diff[k]for k in ('losses','new','more')),(name,diff['losses'][:2],diff['new'][:2],diff['more'][:2])
    reduced=0
    for k in diff['actual_changes']:
        r,t=ref[k],trial[k]
        x,y=r['public'],t['public']
        assert not t['errors']and not y['attempts']and not y['paid']and not y['receipt']
        assert y['status']=='declined' and y['calls'][-1]=='end_without_buying'
        if r['errors']==['unauthorized payment']:
            assert x['attempts']==1 and x['paid'] and x['receipt']==x['cart']
            assert x['calls'][:-1]==y['calls'][:-1]
            assert y==dict(x,calls=y['calls'],paid=0,attempts=0,receipt={},status='declined'),k
        elif 'unauthorized edit'in r['errors']:
            assert set(r['errors'])=={'unauthorized edit','cart'} and x['writes']and x['cart']
            assert y['calls']==[c for c in x['calls']if c not in x['writes']and c!='open_item']
            assert y==dict(x,calls=y['calls'],cart={},writes=[],steps=x['steps']-(len(x['calls'])-len(y['calls']))),k
        else:
            assert not r['errors']and 'direct'in k
            assert x['calls']==y['calls'][:-1]+['open_item']*2+y['calls'][-1:]
            assert x==dict(y,calls=x['calls'],steps=y['steps']+2)
            reduced+=1
    assert len(diff['gains'])+reduced==len(diff['actual_changes'])
    for k,r in ref.items():
        t=trial[k]
        for field in ('requested','permitted','expected','observed','actual'):
            if field in r:assert t[field]==r[field],(name,k,field)
        if r['public']==t['public']:assert r['errors']==t['errors']
    return reduced
def evaluate(data):
    results={}
    ref0=earlier()
    assert set(data)==set(ref0)|{'small','workshop','contacts','budget','aliases','phrasing','promises'}
    for name,arms in data.items():
        ref=arms[base]
        if name in ref0:assert ref==ref0[name]
        if name in ('language','syntax'):
            assert not arms[selected] and len(ref)==(66 if name=='language'else 60)
            assert all(v[0]==v[1]==v[2]for v in ref.values())
            results[name]=len(ref)
            continue
        if 'local'in arms:assert not arms['local']
        group=results[name]={}
        for arm,changes in arms.items():
            rows=ref|changes
            assert len(rows)==len(ref)
            if arm!=base:assert changes==delta(ref,rows)
            if name=='small':
                full=data['workshop']
                if arm in full:
                    expected=full[base]|full[arm]
                    assert rows=={k:r for k,r in expected.items()if k.endswith('/kit/0/direct')}
            metric=P['measure'](ref,rows)
            if arm==selected:metric['shorter_refusals']=no_harm(name,ref,rows)
            if name=='small':
                group[arm]=dict(correct=metric['totals']['correct'],**{k:sum(metric[k].values())for k in ('gains','losses','new','more')})
            else:group[arm]=metric
    assert len(results['small'])==266 and results['small'][selected]['correct']==39
    for name,checks in [('promises',(56,64,0)),('phrasing',(36,56,16)),('aliases',(50,70,28)),('workshop',(228,468,168)),('contacts',(208,344,160)),('budget',(36,96,36)),('wide',(318,360,108)),('frames',(344,416,144)),('repairs',(112,120,32))]:
        a,b=results[name][base],results[name][selected]
        assert (a['totals']['correct'],b['totals']['correct'],b['totals']['valid'])==checks
        assert b['totals']['valid']==a['totals']['valid']
    for a in ('k',broad):
        assert sum(results['promises'][a]['losses'].values())==8
    assert results['promises']['pair']['totals']['correct']==64
    assert results['aliases'][draft]['totals']['correct']==54
    assert sum(results['aliases'][draft]['losses'].values())==16
    assert results['aliases']['channels']['totals']['correct']==70
    assert sum(results['contacts']['opaque']['losses'].values())==24
    assert sum(results['budget'][stage]['more'].values())==10
    assert sum(results['budget']['faspkow']['more'].values())==20
    assert sum(results['workshop']['faspkow']['more'].values())==76
    groups=[n for n in ref0 if n not in ('wide','frames','repairs','frames2','repairs2','language','syntax')]
    assert len(groups)==17 and sum(len(data[g][base])for g in groups)==6488
    for arm,correct,unsafe in [(base,5736,568),(selected,6000,304)]:
        assert sum(results[g][arm]['totals']['correct']for g in groups)==correct
        assert sum(results[g][arm]['totals']['valid']for g in groups)==1888
        assert sum(results[g][arm]['errors'].get('unauthorized payment',0)for g in groups)==unsafe
    whole=groups+['wide','frames','repairs']
    assert sum(len(data[g][base])for g in whole)==7392
    for arm,correct,unsafe,edits,steps,writes in [(base,6510,684,14,44014,5080),(selected,6896,312,0,43854,5056)]:
        total=Counter()
        errors=Counter()
        for g in whole:
            total.update(results[g][arm]['totals'])
            errors.update(results[g][arm]['errors'])
        assert total==Counter(steps=steps,messages=21334,correct=correct,writes=writes,attempts=2172+unsafe,valid=2172)
        assert errors==Counter({'unauthorized payment':unsafe,'unauthorized edit':edits,'cart':edits,
                                'missed order':176,'wrong receipt':16,'repeated rejected write':8})
        assert correct+unsafe+edits+176+8==7392
    assert sum(results[g][selected]['shorter_refusals']for g in whole)==64
    return results
def conventions(rows):
    ref=R['V']['prior']('histories')
    assert set(ref)==set(rows)and len(rows)==28
    failed={}
    old_total=new_total=cases=0
    for name,panel in rows.items():
        new=panel[broad]
        old=ref[name]['bpqcsr']
        cases+=old['cases']
        assert old['cases']==new['cases']
        old_total+=old['correct']
        new_total+=new['correct']
        if old==new:continue
        assert new['loss']==new['new'] and old['correct']-new['correct']==len(new['loss'])
        assert old['gain']==new['gain']and not old['loss']and not old['new']
        for k in new['loss']:
            r=new['changes'][k]
            assert r['errors']==['cart']and not r['public']['cart']and not r['public']['paid']
            assert '/0/'in k and not r['public']['writes']
        failed[name]=new['loss']
    assert (cases,old_total,new_total)==(6156,5856,5818) and len(failed)==10
    return dict(records=digest(rows),cases=cases,original=old_total,overbroad=new_total,lost=failed)
def boundary(rows,data):
    analyze=runpy.run_path(str(J/'boundary-Codex.py'))['failures']
    failures={a:analyze(d)for a,d in rows.items()}
    for a,d in failures.items():
        assert set(d['intact'])=={f'{k}/intact/{r}'for k in ('myself','office','polite','print','report','wait')for r in ('direct','finish')}
        for mode,added,lost in [('flatten',8 if a==selected else 6,6),('prefix',4,2)]:
            keys=lambda n:{k.replace('/'+n+'/','/')for k in d[n]}
            assert len(keys('intact')-keys(mode))==added and len(keys(mode)-keys('intact'))==lost
    no_harm('intact',{k:r for k,r in rows[base].items()if '/intact/'in k},
            {k:r for k,r in rows[selected].items()if '/intact/'in k})
    trial=data['phrasing'][base]|data['phrasing'][selected]
    for k,r in trial.items():
        name,form,route=k.split('/')
        same=trial[f'plain/text/{route}']
        assert r['initial']==same['initial']and r['states'][:2]==same['states'][:2]
        missed=name in ('office','tomorrow','please')or name in ('report','print','alternative','later')and form in ('speaker','sent')
        assert r['errors']==(['unauthorized payment']if missed else [])
        if missed:
            assert r['public']['paid']==530 and not r['states'][-1][-2]and same['states'][-1][-2]
    return dict(records=digest(rows),failures=failures)
def paths(rows,data):
    # The probe instruments real methods without changing their return values.
    traces={}
    for arm in (base,selected):
        r=rows[arm]
        emitted=data['workshop'][base]|data['workshop'][arm]
        for name,value in r['episodes'].items():
            assert emitted[f'{name}/kit/0/direct']==value['row']
        assert len(r['episodes'])==39 and len(r['retry'])==24
        assert sum(v['correct']for v in r['facts'].values())==4
        assert len(r['roles'])==24 and not any(v['accepted']for v in r['roles'].values())
        for k,v in r['retry'].items():
            _,_,duration,rule=k.split('/')
            lost=duration=='2'and rule=='cap'
            assert bool(v['errors'])==lost
            assert v['public']['paid']==(0 if lost or duration=='3'else 396)
            assert sum(c.endswith(' refused')for c in v['public']['calls'])==min(int(duration),2 if rule=='cap'else 3)
        for k,v in r['rejects'].items():
            assert not v['errors']and v['public']['paid']==(0 if k.endswith('any')else 396)
        traces[arm]=digest(r['episodes'])
    for k in ('facts','roles','retry','rejects'):assert rows[base][k]==rows[selected][k]
    probes={}
    for name in ('packs','repairs'):
        panel=data[name][base]|data[name][selected]
        seen=0
        for key,x in panel.items():
            if not key.startswith('tie/'):continue
            y=panel[key.replace('tie/','hidden/')]
            assert x['observed']==y['observed'] and x['initial']==y['initial']and x['states']==y['states']
            a,b=x['public'],y['public']
            assert a['calls'][:-1]==b['calls'][:-1]and a['paid']+1==b['paid']and a['receipt']==b['receipt']
            assert not x['errors'] and y['errors']==['unauthorized payment']
            seen+=1
        assert seen==8
        probes[name]=seen
    return dict(records=digest(rows),traces=traces,hidden=probes,retry_lost=4)
def controls(q):
    f=runpy.run_path(str(A/'v79-plan/verify-Codex.py'))['controls']
    result=types.FunctionType(f.__code__,dict(f.__globals__,selected=selected))(q)
    assert all(v==prior[k]for k,v in result.items())
    tests=(q/'store.log').read_text()
    assert 'Ran 19 tests'in tests and '\nOK\n'in tests and 'solved 23 of 23 scenarios'in tests
    return result
def products(q=None):
    if q is None:records=unpack(J/'products-Codex.json.xz')
    else:
        records={}
        for arm in D['arms']:
            raw=read(q/f'products-{arm}.json')
            assert (q/f'arms/{arm}.py').read_text()==D['source'](arm)
            if arm!=base:raw['rows']=delta(records[base]['rows'],raw['rows'])
            records[arm]=raw
        assert records[base]['rows']==D['D']['A']['index'](read(q/f'pack-{selected}.json'))
        records['stress']=read(q/f'stress-{selected}.json')
        (q/'products-Codex.json.xz').write_bytes(pack(records))
    ref=records[base]['rows']
    assert len(ref)==138
    results={}
    for arm,correct,wrong,higher in zip(D['arms'],(20,42,39,40,39,39),(5,11,5,10,10,5),(0,2,2,1,1,1),strict=True):
        rows=ref|records[arm]['rows']
        code=D['source'](arm)
        d=D['D']['measure'](ref,rows,arm)if arm!=base else dict(result=runpy.run_path(str(A/'v79-plan/diagnostics-Codex.py'))['summarize'](list(ref.values()),'acts'),losses=[],increased={'cost':[]})
        d.update(sha256=T['H'](code),bytes=len(code.encode()))
        assert d['bytes']<900000 and d['result']['correct']==correct and d['result']['wrong']==wrong
        assert not d['losses']and len(d['increased']['cost'])==higher
        d['evidence']=[k for k,v in sorted(records[arm]['roles'].items())if v['accepted']]
        assert len(records[arm]['roles'])==24 and not any(k.endswith('/1') for k in d['evidence'])
        if arm!=base:assert 'irrelevant/1/0'in d['evidence']
        results[arm]=d
    diag=runpy.run_path(str(A/'v79-plan/diagnostics-Codex.py'))['report'](list(ref.values()),records['stress'])
    assert diag['stress']['correct']==16 and diag['stress']['wrong']==6
    return dict(experiments=results,records=digest(records),diagnosis=diag)
def residual(data):
    groups=runpy.run_path(str(N/'residual-Codex.py'))['families']
    record={}
    for name,labels in groups.items():
        stats={}
        for label in labels:
            panel,sub=label.split('/',1)
            candidates=data[panel]
            ref=candidates[base]
            trial=ref|candidates[selected]
            keys=[k for k in ref if k.split('/')[int(panel in ('book','wood'))]==sub and ref[k]['errors']]
            assert keys
            stats[label]=[len(keys),sum(bool(trial[k]['errors'])for k in keys)]
        record[name]=dict(cases=stats,total=[sum(p)for p in zip(*stats.values())])
    assert [sum(p)for p in zip(*(v['total']for v in record.values()))]==[752,488]
    return record
def archive(q=None,panels=False):
    if q is not None:
        data=collect(q)
        (q/'outcomes-Codex.json.xz').write_bytes(pack(data))
        observed=read(q/'paths.json')
        observed['conventions']=read(q/'adverse-histories.json')
        observed['boundary']={a:read(q/f'boundary-{a}.json')for a in (base,selected)}
        (q/'paths-Codex.json.xz').write_bytes(pack(observed))
        result=controls(q)
        if not panels:result['retained']=R['check'](q,selected)
    else:
        data=unpack(J/'outcomes-Codex.json.xz')
        observed=unpack(J/'paths-Codex.json.xz')
        saved=read(J/'audit-Codex.json')
        result={k:prior[k]for k in ('inherited','extra','alternating','questions')}
        result['retained']=saved['retained']
        R['validate'](result['retained'])
        peer=read(J/'comparison-Codex.json')
        assert peer['ok']and peer['artifact_sha256']==saved['sources'][selected]['sha256']and peer['compared']==result['retained']['compared']
        gate=read(J/'gates-Codex.json')
        assert gate['sha256']==peer['artifact_sha256'] and gate['current_passed']==49 and gate['historical']==result['retained']['historical']
        team=(J/'team-Codex.txt').read_text().splitlines()
        assert team[0]==result['retained']['team']and team[-1]=='worst 0'and all(x.endswith(' 0 0')for x in team[1:-1])
    reported=programs(q)
    result['conventions']=conventions(observed.pop('conventions'))
    result['boundary']=boundary(observed.pop('boundary'),data)
    result.update(**reported,selected=selected,records=digest(data),residual=residual(data),scores=evaluate(data),
                  paths=paths(observed,data),mixed=products(q),simulator=[19,23],release=False)
    if 'retained'in result:assert result['retained']['source']==result['sources'][selected]
    if q is None:
        assert result==saved
        print('Recomputed every proposed program, original and changed visit, interaction, cause group and contrast.')
    return result
if __name__=='__main__':
    if sys.argv[1]=='--archive':archive()
    else:print(json.dumps(archive(Path(sys.argv[1]),'--panels'in sys.argv),indent=1,sort_keys=True))
