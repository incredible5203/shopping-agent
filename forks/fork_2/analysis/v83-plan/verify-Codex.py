"""Recompute source identities, interactions, public effects and historical checks from the v82 decision onward."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from collections import Counter
import sys,runpy,json,types
if not __debug__:raise SystemExit('Require assertions')
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
Q=A/'v82-plan'
V=runpy.run_path(str(Q/'verify-Codex.py'))
T=runpy.run_path(str(J/'trials-Codex.py'))
R=runpy.run_path(str(J/'retained-Codex.py'))
D=runpy.run_path(str(J/'products-Codex.py'))
P=V['P']
read,pack,unpack,digest,delta=(V[n]for n in ('read','pack','unpack','digest','delta'))
prior=read(A/'v82-build/validation-Codex.json')
base='v82'
short='mqw'
selected='mqwax'
arms=(base,short,selected)
def bind(fn,**kw):return types.FunctionType(fn.__code__,dict(fn.__globals__,**kw),argdefs=fn.__defaults__)
def programs(q=None):
    records={}
    manifest=read(q/'sources.json')['trials']if q else {}
    for arm in T['arms']:
        raw=T['build'](arm).encode()
        rec=records[arm]=dict(bytes=len(raw),room=899999-len(raw),sha256=sha256(raw).hexdigest())
        assert rec['room']>=0
        if q:assert rec==manifest[arm] and raw==(q/f'arms/{arm}.py').read_bytes()
    assert len(records)==36 and records[base]==prior['source']
    assert records[selected]==dict(bytes=899847,room=152,sha256='ab0614a12ebf83b0d9d8e5a787248623e9890369ab667f2f7142ba8988f5fc76')
    proof=T['proof']()
    assert proof==dict(saved=454,loads=[17,3],sha256=records['local']['sha256'])
    if q:assert proof==read(q/'local.json')
    return dict(local=proof,sources=records)
@lru_cache(None)
def earlier():
    before={n:d['v81']|d['scoped']for n,d in unpack(Q/'outcomes-Codex.json.xz').items()if n!='small'}
    before['boundary']=unpack(Q/'paths-Codex.json.xz')['boundary']['scoped']
    for mode,d in unpack(A/'v82-build/holdouts-Codex.json.xz')['scoped'].items():before['aquatics-'+mode]=d
    return before
def collect(q,j):
    old=earlier()
    rows={n:{base:r}for n,r in old.items()}
    for n in ('garden','slice','sequence'):rows[n]={base:read(q/f'{n}-{base}.json')}
    def add(n,a,d):
        x=rows[n]
        change=delta(x[base],d)
        if a in x:assert x[a]==change,(n,a)
        else:x[a]=change
    for root,arm in [(q,short),(j,selected)]:
        assert (root/f'arms/{arm}.py').read_text()==T['build'](arm)
        partial=P['collect'](root,arm)[1]
        for n in old:
            if n.startswith('aquatics-'):continue
            add(n,arm,partial[n]if n in partial else read((root if n in V['earlier']() else q)/f'{n}-{arm}.json'))
        add('sequence',arm,read(q/f'sequence-{arm}.json'))
    for a in ('local',short,selected):
        for mode,d in read(q/f'aquatics-{a}.json').items():add('aquatics-'+mode,a,d)
    for a in T['arms'][1:]:add('slice',a,read(q/f'slice-{a}.json'))
    for a in (short,selected,'local','mqwa','mqwx','prefix','drop','lock','a','x'):add('garden',a,read(q/f'garden-{a}.json'))
    for a in ('a','x',selected,'local'):
        early=read(q/f'earlier-{a}.json')
        assert set(early)=={'gift','book','wood','pottery'}
        for n,d in early.items():add(n,a,d)
    return rows
def primary():
    names=sorted(set(V['earlier']())-{'frames2','repairs2','language','syntax'})
    assert len(names)==20
    return names
def residual(data):
    families=runpy.run_path(str(A/'v81-plan/residual-Codex.py'))['families']
    labels={k:f for f,cases in families.items()for k in cases}
    labels['repairs/hidden']='Hidden price change'
    totals={}
    for arm in arms:
        counts=Counter()
        by={}
        for name in primary():
            current=data[name]
            for k,v in (current[base]|current[arm]).items():
                if not v['errors']:continue
                label=name+'/'+k.split('/')[int(name in ('book','wood'))]
                kind=labels[label]
                assert ('missed order' if kind.startswith('Missed')else 'repeated rejected write' if kind.startswith('Repeated')else 'unauthorized payment') in v['errors']
                counts[kind]+=1
                by[label]=by.get(label,0)+1
        totals[arm]=dict(groups=dict(counts),labels=by)
    assert sum(totals[base]['groups'].values())==496
    return totals
def evaluate(data):
    assert set(data)==set(earlier())|{'garden','sequence','slice'}
    results={}
    for name,panel in data.items():
        ref=panel[base]
        if name in earlier():assert ref==earlier()[name]
        assert set(arms)<=set(panel)
        if name in ('language','syntax'):
            assert all(not d for a,d in panel.items()if a!=base)
            continue
        if 'local'in panel:assert not panel['local'],name
        group=results[name]={}
        for a,d in panel.items():
            current=ref|d
            assert len(current)==len(ref)
            if a!=base:assert delta(ref,current)==d
            if name=='slice'and a in data['garden']:
                full=data['garden'][base]|data['garden'][a]
                assert current=={k:r for k,r in full.items()if k.endswith('/kit/0/direct')}
            metric=P['measure'](ref,current)
            if a not in (base,'lock','drop','prefix'):
                assert V['no_harm'](name,ref,current)==0,(name,a)
            group[a]=dict(cases=len(ref),**metric)
    assert len(results['slice'])==36
    for arm in ['local',*T['variants']]:
        expected=37+sum(n for k,n in zip('mqwax',[6,3,8,2,2])if k in arm and arm!='local')
        assert results['slice'][arm]['totals']['correct']==expected
        def successes(panel,a):
            r=panel[base]
            return {k for k,v in panel[a].items()if r[k]['errors']and not v['errors']}
        factors=[]if arm=='local'else list(arm)
        panel=data['slice']
        target=set().union(*(successes(panel,f)for f in factors))
        assert successes(panel,arm)==target
    for name in ('wood','book','gift','pottery'):
        panel=data[name]
        assert successes(panel,selected)==successes(panel,'a')|successes(panel,'x')
        assert not successes(panel,'a')&successes(panel,'x')
    for arm,correct in zip(arms,(304,432,496),strict=True):
        t=results['sequence'][arm]
        assert t['cases']==544 and t['totals']['correct']==correct and t['totals']['valid']==288
        assert t['errors']=={'unauthorized payment':544-correct}
        assert t['totals']['steps']==3448
    for a,count in [(base,296),(short,432),(selected,464),('prefix',432),('lock',288),('drop',280)]:
        assert results['garden'][a]['totals']['correct']==count
    assert sum(results['garden']['prefix']['losses'].values())==8
    for arm in arms:
        r=results['garden'][arm]
        assert r['totals']['valid']==224
        assert results['boundary'][arm]['cases']==72
        assert results['phrasing'][arm]['totals']['correct']==(56 if arm==base else 96)
        for mode in ('plain','full'):
            r=results['aquatics-'+mode][arm]
            assert r['totals']['correct']==(264 if arm==base else 360)and r['totals']['valid']==120
    totals={}
    for arm in arms:
        count=Counter()
        errors=Counter()
        for n in primary():
            count.update(results[n][arm]['totals'])
            errors.update(results[n][arm]['errors'])
        assert sum(len(data[g][base])for g in primary())==7392
        assert count['valid']==2172 and count['messages']==21334 and count['steps']==43854 and count['writes']==5056
        assert count['attempts']==2172+errors['unauthorized payment']
        assert count['correct']+errors['unauthorized payment']+176+8==7392
        assert errors['missed order']==176 and errors['repeated rejected write']==8 and not errors['unauthorized edit']
        assert count['correct']==(7024 if arm==selected else 6896)
        assert errors['unauthorized payment']==(184 if arm==selected else 312)
        assert errors['wrong receipt']==16 and count['calls']==count['cost']==0
        totals[arm]=dict(totals=dict(count),errors=dict(errors))
    return dict(scores=results,primary=totals,remaining=residual(data))
def paths(rows,data):
    comparison=unpack(Q/'paths-Codex.json.xz')['scoped']
    result={}
    for arm in arms:
        p=rows[arm]
        for k in ('facts','roles','rejects','retry'):assert p[k]==comparison[k]
        assert len(p['episodes'])==60
        panel=data['slice'][base]|data['slice'][arm]
        for name,value in p['episodes'].items():assert panel[f'{name}/kit/0/direct']==value['row']
        def states(key):
            return [e['after']for e in p['episodes'][key]['trace']if e['name']=='note_reply']
        for k in ['target lower','early lower','direct payer lower']:
            state=states(k)
            ep=p['episodes'][k]
            change=arm==selected or arm==short and k=='target lower'
            assert ep['row']['initial']==['hold',[743,False],'hold']
            assert ep['row']['actual']==744 and ep['row']['public']['paid']==(0 if change else 744)
            assert state[-1]['pay_term']==([743,False]if change else None)
            assert {e['reason'] for e in ep['trace']if e['name']=='purchase_hold'}==({'Conditional payment not verified'}if change else {''})
        assert states('speaker hold')[-1]['delivery_turn']==(2 if arm==base else 3)
        assert states('early lower')[0]['trait_at']==(1 if arm==selected else None)
        assert sum(v['correct']for v in p['facts'].values())==4
        assert len(p['retry'])==24 and sum(bool(r['errors'])for r in p['retry'].values())==4
        assert not any(v['accepted']for v in p['roles'].values())
        result[arm]=digest(p)
    for n in ('packs','repairs'):
        for arm in arms:
            visits=data[n][base]|data[n][arm]
            pairs=0
            for key,x in visits.items():
                if not key.startswith('tie/'):continue
                y=visits[key.replace('tie/','hidden/')]
                assert all(x[k]==y[k]for k in ('observed','initial','states'))
                a,b=x['public'],y['public']
                assert a['calls'][:-1]==b['calls'][:-1]and a['paid']+1==b['paid']and a['receipt']==b['receipt']
                assert not x['errors']and y['errors']==['unauthorized payment']
                pairs+=1
            assert pairs==8
    return result
def products(q=None,j=None):
    f=bind(V['products'],D=D,J=J,base=base,selected=short,T=T)
    d=f(q)
    records=unpack((q or J)/'products-Codex.json.xz')
    prior_set=unpack(Q/'products-Codex.json.xz')
    assert records[base]==prior_set['v81'] and records['stress']==prior_set['stress']
    if j:
        assert D['D']['A']['index'](read(j/f'pack-{selected}.json'))==records[base]['rows']
        assert read(j/f'stress-{selected}.json')==records['stress']
    return d
def archive(q=None,j=None,quick=False):
    if q:
        controls={}
        for arm,root in [(short,q),(selected,j)]:
            controls[arm]=bind(V['controls'],selected=arm)(root)
        data=collect(q,j)
        observed={a:read(q/f'evidence-{a}.json') for a in arms}
        for name,rows in [('outcomes',data),('paths',observed)]:
            (q/f'{name}-Codex.json.xz').write_bytes(pack(rows))
    else:
        saved=read(J/'audit-Codex.json')
        data=unpack(J/'outcomes-Codex.json.xz')
        observed=unpack(J/'paths-Codex.json.xz')
        controls={a:{k:prior[k]for k in ('inherited','extra','alternating','questions')}for a in (short,selected)}
    result=dict(**programs(q),**evaluate(data),controls=controls,paths=paths(observed,data),records=digest(data),
        mixed=products(q,j),selected=selected,release=False,simulator=[19,23])
    if not quick:
        result['retained']={}
        for arm,root in [(short,q),(selected,j)]:
            record=R['check'](root,arm)if root else saved['retained'][arm]
            assert record['source']==result['sources'][arm]
            R['validate'](record)
            result['retained'][arm]=record
    if not q:
        peer=read(J/'comparison-Codex.json')
        gate=read(J/'gates-Codex.json')
        rec=result['retained'][selected]
        assert peer['ok']and peer['artifact_sha256']==rec['source']['sha256']and peer['compared']==rec['compared']
        assert gate['sha256']==peer['artifact_sha256'] and gate['current_passed']==49 and gate['historical']==rec['historical']
        team=(J/'team-Codex.txt').read_text().splitlines()
        assert team[0]==rec['team']and team[-1]=='worst 0'and all(x.endswith(' 0 0')for x in team[1:-1])
        assert saved==result
        print('Recomputed all temporary sources, visit deltas, checkout effects, interaction panels and remaining failures.')
    return result
if __name__=='__main__':
    if sys.argv[1]=='--archive':archive()
    else:print(json.dumps(archive(Path(sys.argv[1]),Path(sys.argv[2]),'--panels'in sys.argv),indent=1,sort_keys=True))
