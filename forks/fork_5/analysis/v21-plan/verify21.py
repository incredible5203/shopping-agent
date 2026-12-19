"""Reconcile trial observations with the frozen source, independent trials and case ledgers."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial21 import *
import csv, io
from collections import Counter
from itertools import zip_longest

FINAL='MTFAO'
def get(k):
    return read('data/'+FINAL+'/'+k+'.json.xz')

def outputs(name,d):
    if name.endswith('.csv'):
        if '--record' in sys.argv:(HERE/name).write_text(d)
        assert (HERE/name).read_text()==d
    else:
        if '--record' in sys.argv:save(name,d)
        assert read(name)==normalize(d)

def language():
    with patch.object(c.score,'control',old),patch.object(
        c.score,'saved',lambda key:get(key.removeprefix(FINAL+'-'))):
        data,buf=c.score.ledger(FINAL,(*c.score.PAIRED,'last'))
    totals=c.score.totals(data)
    assert totals['loss']==totals['new_wrong']==0
    outputs('answers.csv',buf.replace(',v18,',',v20,',1).replace(',MTFAO,',',trial,',1))
    return dict(totals=totals,panels=data,late=c.score.stats(old('late'),get('late'),'final_confirmation'),
                condition=c.score.stats(old('condition'),get('condition'),'panel'))

def proof():
    meta=pinned()
    inventory=b.read('audit.json')
    audit=get('compare')
    assert audit['control']==meta and identity(FINAL)=={'sha256':audit['sha256'],'bytes':audit['bytes']}
    assert not audit['new_matches'] and audit['reachable']==1132
    assert audit['sha256']=='cce563984e24474ffb70432008d2a7559874547ede425a1512b1a1cd03d14a16'
    b.gate.b.use_line('fork_5')
    code=variant(FINAL)
    tree=ast.parse(code)
    gate=b.gate.b
    assert not gate.security(tree)+gate.dunder_strings(tree)+gate.identities(code)+gate.explanatory_text(code)
    assert not gate.new_identity(tree)[0]
    a=ex.load(code)
    assert sorted({a.LIGHT,a.HEAVY,a.SPARE})==b.read('source.json')['models']
    assert a._Limits().spend_hard==.048855
    peers=sorted(r['sha256'] for r in inventory['comparisons'])
    assert len(peers)==audit['peers']==479 and sha(encode(peers).encode())==audit['inventory']
    assert set(audit['changed'])==set().union(*(row['events'] for row in get('events').values()))
    assert check_history(get('history'),FINAL)==c.tests.saved('history')['checks']
    with patch.object(c.observe3,'pin',pinned),patch.object(c.observe3,'SOURCE',variant('v20').encode()):
        graph=c.observe3.dependencies()
    outputs('dependencies.json.xz',graph)
    return dict(control=meta,layout=layout(variant('v20'))[1],stages={FINAL[:n]:identity(FINAL[:n]) for n in range(1,len(FINAL)+1)},
                definitions=len(graph['functions']),fields=len(graph['fields']),audit=audit)

def manifest():
    files=sorted(p for p in (HERE/'data').rglob('*.xz'))
    files.extend(sorted(p for p in HERE.iterdir() if p.suffix in ('.json','.xz','.py','.csv') and p.name!='summary.json'))
    return {str(p.relative_to(HERE)):sha(p.read_bytes()) for p in files}

def status(row):
    if 'dispatch' in row and 'correct' in row:
        allowed=row['dispatch']=='dispatch'
        if row['correct'] is None:return 'unknown-send' if allowed else 'unknown-hold'
        if row['correct']:return 'correct' if allowed else 'held'
        return 'wrong' if allowed else 'miss'
    if 'correct' in row:return verdict(row)
    return row['result']

def fmt(group,k):
    parts=k.split('/')
    if group in ('products','owners','mixed','combined','profile','inventory','suppliers'):return '/'.join(parts[:2])
    if group in ('refresh','locks','stresslocks','cost','bill','fees','pressure'):return '/'.join(parts[:2])
    return parts[0]

def endpoints():
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('group case format v20 proposed changed actions_changed first_request steps_delta contacts_delta micro_delta end_before end_after'.split())
    summary={}
    for group in ('products','owners','mixed','combined','pairs','refresh','fees','bill','cost','locks','stresslocks','contact','pressure',
                  'profile','inventory','suppliers','placeholders','condition','late','brand'):
        if group=='brand':before,after=(catalog21.brand_twin(f('inventory')) for f in (old,get))
        else:before,after=old(group),get(group)
        assert before.keys()==after.keys()
        if group=='mixed':
            extra=read('mixed21.json')['episodes']['prior']
            for side,d in enumerate((before,after)):
                for key,v in d.items():
                    more=extra['results'][key][side]
                    assert v['result']==more['result'] and [a['name'] for a in v['actions']]==more['actions']
                    v.update({k:more[k] for k in ('end','steps','paid','terminal','requests')})
        def totals(d):
            counts=Counter(map(status,d.values()))
            r=dict(n=len(d),outcomes=counts)
            if 'paid' in next(iter(d.values())):
                r.update(steps=sum(v['steps'] for v in d.values()),contacts=sum(contacts(v) for v in d.values()),
                    micro=sum(v['paid'] for v in d.values()),peak=max(v['paid'] for v in d.values()),
                    requests=sum(v['requests'] if group=='mixed' else len(requests(v)) for v in d.values()))
            return r
        def contacts(v):return len(v['contacts']) if 'contacts' in v else v.get('messages',0)
        def requests(v):return v['models'] if 'models' in v else v.get('requests',[])
        record=summary[group]=dict(before=totals(before),after=totals(after),transitions=Counter(),formats={},different=0,actions=0,requests=0)
        for k,r in after.items():
            prior=before[k]
            assert r.get('input')==prior.get('input') and r.get('paid',0)<=48855 and len(r.get('terminal',[]))<=1
            prev,now=status(prior),status(r)
            first=extra['after']['first_request'].get(k,0) if group=='mixed' else next((i for i,(l,h) in enumerate(zip_longest(requests(prior),requests(r)),1) if l!=h),0)
            actions=prior.get('actions',prior.get('dispatch'))!=r.get('actions',r.get('dispatch'))
            record['different']+=prior!=r
            record['requests']+=bool(first)
            record['actions']+=actions
            mode=fmt(group,k)
            move=prev+' to '+now
            record['formats'].setdefault(mode,Counter())[move]+=1
            if prev!=now:record['transitions'][move]+=1
            if prev in ('pending','correct','held','unknown-send','unknown-hold'):assert prev==now,(group,k,move)
            if now in ('unverified','wrong','failed','unsupported','charged','hidden','consent','side-effect'):
                overlap=group=='contact' and (prev,now)==('charged','wrong') and prior['target']=='leave'
                assert (prev==now or overlap) and r.get('terminal')==prior.get('terminal'),(group,k,move)
            if group=='contact':
                assert prior['target']==r['target']
                if k.startswith('price/'):assert prior['attempts'] and not r['attempts']
                if r['target']=='leave' and r['terminal']==['pay']:assert prior['terminal']==['pay']
            table.writerow([group,k,mode,prev,now,int(prior!=r),int(actions),first,
                         r.get('steps',0)-prior.get('steps',0),contacts(r)-contacts(prior),r.get('paid',0)-prior.get('paid',0),
                         prior.get('end',''),r.get('end','')])
        print(group,record['transitions'],record['different'],record['requests'],flush=True)
    outputs('coverage.csv',buf.getvalue())
    return summary

def corroborate():
    frozen='5fbee2708b3537244be664f4f4a4a0e0ad49ff10'
    for name in (*b.SOURCES,'agent_v20.json'):
        p=FORK/name
        assert p.read_bytes()==b.git(frozen,p)
    assert b.read('../../agent_v20.json')['artifact']==identity('v20')
    fmt=read('catalog21.json')
    for k,j in [('inventory','catalogue'),('profile','profile'),('suppliers','supplier'),('placeholders','placeholders')]:
        for op,arm in [(old,'v20'),(get,'known')]:
            assert fmt['arms'][arm][j]['sha256']==catalog21.digest(op(k)),(k,j)
    assert fmt['arms']['strict']['brand_twin']['losses']==24 and fmt['arms']['contained']['placeholders']['uncertain_changes']
    assert fmt['arms']['known']['sha256']==identity('T')['sha256']
    m=read('mixed21.json')
    assert m['candidate']==identity('M')
    for k,j in [('products','products'),('owners','fresh')]:
        for op,field in [(old,'controlDigest'),(get,'candidateDigest')]:
            assert sha(encode(op(k)).encode())==m['episodes'][j][field],k
    for name,group,selected,letter in [('fee','cost','all','F'),('condition','condition','narrow','A')]:
        d=read(name+'21.json.xz')
        assert d['v20']==old(group) and d[selected]==get(group)
        assert identity(letter)['sha256']==read(name+'21.json')[selected]['sha256']
    assert len(read('fee21.json')['wide']['fresh']['loss'])==12
    assert len(read('condition21.json')['broad']['fresh']['loss'])==4
    locks=read('locks21.json')
    obs=locks['arms']['observed']
    assert identity('O')['sha256']==obs['code']['sha256']
    assert locks21.digest(get('locks'))==obs['main']['digest']
    assert locks21.digest(get('stresslocks'))==obs['stress']['digest']
    assert len(locks['strict_losses'])==27 and len(obs['all']['gain'])==162
    for op in (old,get):
        assert len(op('pressure'))==64
        for key,row in op('pressure').items():assert row['steps']<=int(key.split('/')[0])
        d=op('sequence')
        assert len(d['alone'])==20 and sum(len(r['order']) for r in d['plans'].values())==96
        for plan in d['plans'].values():
            assert plan['micro']==sum(d['alone'][k]['paid'] for k in plan['order'])
            assert plan['steps']==sum(d['alone'][k]['steps'] for k in plan['order'])
    return dict(freeze=frozen,standalone={key:identity(key) for key in FINAL},
                orders={name:fn('sequence')['plans'] for name,fn in [('v20',old),(FINAL,get)]})

def retained():
    changed=[]
    for k in schedule():
        if k in ('history','compare'):continue
        if strip(old(k),k)!=strip(get(k),k):changed.append(k)
    assert set(changed)==set('locks combined refresh fees cost products owners late profile mixed condition inventory stresslocks'.split())
    assert len(schedule())==len(set(schedule()))==62
    print('Changed',changed,flush=True)
    return dict(groups=len(schedule()),differences=changed)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    rows=endpoints()
    answers=language()
    print(answers['totals'],flush=True)
    kept=retained()
    checks=proof()
    independent=corroborate()
    result=dict(release=checks,independent=independent,coverage=rows,answers=answers,retained=kept,inputs=manifest())
    outputs('summary.json',result)
    print('Verified',len(result['inputs']),checks['definitions'],checks['fields'],identity(FINAL))
