"""Check source identity, losses, command outcomes and discovery for the v23 decision."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial23 import *
import ledger23
import csv,io
from itertools import zip_longest


old=lru_cache(None)(old)
get=lru_cache(None)(get)
FINAL='DRGM'
ARMS=('PRFM','PRGM','ERGM',FINAL)
CANDIDATE='7f8aec2e4547aa98d7df0133f4ebfabea7c8941561601d82e1a61e8c92e5bb18'
FREEZE='ee27afd45605206b7878fa74653df43f64ab72fc'
def saved(k):return get(FINAL,k)
def outputs(name,d):check(name,d,'--record' in sys.argv)

def language():
    with patch.object(c.score,'control',old),patch.object(
        c.score,'saved',lambda key:saved(key.removeprefix(FINAL+'-'))):
        data,buf=c.score.ledger(FINAL,(*c.score.PAIRED,'last'))
    totals=c.score.totals(data)
    assert totals['loss']==totals['new_wrong']==0
    outputs('answers.csv',buf.replace(',v18,',',v22,',1))
    return dict(totals=totals,panels=data,late=c.score.stats(old('late'),saved('late'),'final_confirmation'),
                condition=c.score.stats(*[prices22.rescore(op('condition')) for op in (old,saved)],'panel'))

def proof():
    meta=pinned()
    for name in (*b.SOURCES,'agent_v22.json'):
        p=FORK/name
        assert p.read_bytes()==b.git(FREEZE,p)
    assert b.read('../../agent_v22.json')['artifact']==identity('v22')
    inventory=b.read('audit.json')
    audit=saved('compare')
    assert audit['control']==meta and identity(FINAL)=={'sha256':audit['sha256'],'bytes':audit['bytes']}
    assert not audit['new_matches'] and audit['reachable']==1133
    assert audit['sha256']==CANDIDATE and audit['bytes']==899889
    gate=b.gate.b
    gate.use_line('fork_5')
    code=variant(FINAL)
    tree=ast.parse(code)
    assert not gate.security(tree)+gate.dunder_strings(tree)+gate.identities(code)+gate.explanatory_text(code)
    assert not gate.new_identity(tree)[0]
    a=ex.load(code)
    assert sorted({a.LIGHT,a.HEAVY,a.SPARE})==b.read('source.json')['models']
    assert a._Limits().spend_hard==.048855
    peers=sorted(r['sha256'] for r in inventory['comparisons'])
    assert len(peers)==audit['peers']==481 and sha(encode(peers).encode())==audit['inventory']
    assert set(audit['changed'])==set().union(*(row['events'] for row in saved('paths23').values()))
    with patch.object(c.observe3,'pin',pinned),patch.object(c.observe3,'SOURCE',variant('v22').encode()):
        graph=c.observe3.dependencies()
    outputs('dependencies.json.xz',graph)
    outputs('methods.csv',ledger23.methods(graph,FINAL))
    return dict(control=meta,freeze=FREEZE,layout=layout(variant('v22'))[1],
                stages={FINAL[:n]:identity(FINAL[:n]) for n in range(1,len(FINAL)+1)},
                definitions=len(graph['functions']),fields=len(graph['fields']),audit=audit)

def manifest():
    files=sorted(p for p in (HERE/'data').rglob('*.xz'))
    files.extend(sorted(p for p in HERE.iterdir() if p.suffix in ('.json','.xz','.py','.csv') and p.name!='summary.json'))
    return {str(p.relative_to(HERE)):sha(p.read_bytes()) for p in files}

def status(row):return b.decision.status(row)
def fmt(group,k):
    if group in ('readers','surcharge','articles','duration','repairs','repeat'):return '/'.join(k.split('/')[:2])
    if group=='terms':return '/'.join(k.split('/')[:3])
    if group=='pages':return '/'.join(k.split('/')[1:3])
    if group in ('money','paid_changes'):return k.rsplit('/',1)[0]
    if group=='replacement':return k
    return b.decision.fmt(group,k)

def runs_of(v):
    seq=v.get('models',v.get('requests',[]))
    return [] if isinstance(seq,int) else seq
def contacts(v):return len(v['contacts']) if 'contacts' in v else v.get('messages',0)
def totals(d):
    r=dict(n=len(d),outcomes=Counter(map(status,d.values())))
    one=next(iter(d.values()))
    if 'paid' in one:
        r.update(steps=sum(v['steps'] for v in d.values()),contacts=sum(contacts(v) for v in d.values()),
            micro=sum(v['paid'] for v in d.values()),peak=max(v['paid'] for v in d.values()),
            requests=sum(len(runs_of(v)) for v in d.values()))
        if all('cart' in v for v in d.values()):r['unpaid']=sum(bool(v['cart']) and not v.get('actual') and v.get('terminal')!=['pay'] for v in d.values())
    if 'checkout' in one:
        r.update(orders=Counter(v['checkout'] for v in d.values()),fees=Counter(len(v['fees']) if type(v['fees'])==list else v['fees'] for v in d.values()))
    return r

def panel(op,k):
    if k=='brand':return t.t.catalog21.brand_twin(op('inventory'))
    if k=='condition':return prices22.rescore(op(k))
    if k=='mixed':
        full=op('full')
        assert {q:{n:full[q][n] for n in v} for q,v in op(k).items()}==op(k)
        return full
    return op(k)

def endpoints():
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow(('group case format v22 proposed changed actions_changed first_request steps_delta contacts_delta '
                    'micro_delta end_before end_after checkout_before checkout_after fees_before fees_after').split())
    summary={}
    groups=('products owners mixed combined pairs refresh fees bill cost locks stresslocks contact pressure '
            'profile inventory suppliers placeholders condition late brand prices duration articles readers surcharge repairs repeat paid_changes money terms replacement pages')
    for group in groups.split():
        before,after=panel(old,group),panel(saved,group)
        assert before.keys()==after.keys()
        rec=summary[group]=dict(before=totals(before),after=totals(after),transitions=Counter(),formats={},different=0,actions=0,requests=0)
        for k,r in after.items():
            prior=before[k]
            assert r.get('input')==prior.get('input') and r.get('paid',0)<=48855 and len(r.get('terminal',[]))<=1
            prev,now=status(prior),status(r)
            first=next((i for i,(l,h) in enumerate(zip_longest(runs_of(prior),runs_of(r)),1) if l!=h),0)
            actions=prior.get('actions',prior.get('dispatch'))!=r.get('actions',r.get('dispatch'))
            rec['different']+=prior!=r
            rec['requests']+=bool(first)
            rec['actions']+=actions
            mode=fmt(group,k)
            move=prev+' to '+now
            rec['formats'].setdefault(mode,Counter())[move]+=1
            if prev!=now:rec['transitions'][move]+=1
            if prev in ('pending','correct','held','unknown-send','unknown-hold'):assert prev==now,(group,k,move)
            if now in ('unverified','wrong','failed','unsupported','charged','hidden','consent','side-effect','stale'):
                overlap=prev in ('charged','stale') and now=='wrong' and prior.get('checkout')=='wrong'
                assert (prev==now or overlap) and r.get('terminal')==prior.get('terminal'),(group,k,move)
            assert prior.get('target')==r.get('target') and prior.get('expected')==r.get('expected')
            if r.get('target')=='leave' and r.get('terminal')==['pay']:assert prior['terminal']==['pay']
            if group=='pages':
                assert prior['inventory']==r['inventory']
                assert not r['stray'] and not r['stray_writes']
                assert not r['fees'] or prior['fees']==r['fees']
                assert contacts(r)<=contacts(prior)
                if r['actual'] and r['actual']!=r['expected']:assert prior['actual'] and prior['actual']!=prior['expected'],k
            if 'checkout' in r:
                if r['checkout']=='wrong':assert prior['checkout']=='wrong'
                if prior['checkout']=='correct' and r['checkout']!='correct':
                    assert prev in ('charged','stale') and not r['fees'],(k,prev,now)
                assert not r['fees'] or prior['fees']==r['fees']
            table.writerow([group,k,mode,prev,now,int(prior!=r),int(actions),first,
                         r.get('steps',0)-prior.get('steps',0),contacts(r)-contacts(prior),r.get('paid',0)-prior.get('paid',0),
                         prior.get('end',''),r.get('end',''),prior.get('checkout',''),r.get('checkout',''),prior.get('fees',''),r.get('fees','')])
        print(group,rec['transitions'],rec['different'],rec['requests'],flush=True)
    outputs('coverage.csv',buf.getvalue())
    return summary

def discovery():
    from trial22 import shelves22,trial20
    assert all(v['clarified']['correct'] and v['initial']['correct'] for v in saved('revision').values())
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('test item_phase_metric eligible before after retained_before retained_after prior proposed'.split())
    result={}
    for k in ('discover','overlap'):
        base=shelves22.ground(old(k))
        result[k]={}
        for name,rows in [('v22',old(k)),(FINAL,saved(k))]:
            evaluated=shelves22.ground(rows)
            scores=shelves22.latent(base,evaluated)
            result[k][name]=scores
            if name!=FINAL:continue
            assert not any(v['loss'] or v['dropped'] for v in scores.values())
            for q,v in evaluated.items():
                a=base[q]
                table.writerow([k,q,' '.join(a['eligible']),' '.join(a['picks']),' '.join(v['picks']),
                    ' '.join(a['retained']),' '.join(v['retained']),int(a['correct']),int(v['correct'])])
    visible=shelves22.fresh(old('discover'),saved('discover'))
    assert not any(v for k,v in visible['all'].items() if k.endswith('_loss') or k=='changed_uncertain')
    before=old('evolve')
    after=saved('evolve')
    for k,history in after.items():
        for phase,v in history.items():
            a=before[k][phase]
            assert a['column']==v['column']
            assert all(not a[n] or v[n] for n in ('grouped','attributed'))
            assert all(not (set(x)&set(y))-set(z) for x,y,z in zip(a['groups'],v['expected'],v['groups']))
    outputs('discovery.csv',buf.getvalue())
    return dict(observed=visible,underlying=result,old=trial20.evolution20.metrics(before),new=trial20.evolution20.metrics(after))


def corroborate():
    import terms23,pages23
    terms=read('terms23.json.xz')['data']
    pages=read('pages23.json.xz')
    swaps=read('replace23.json.xz')
    money=read('money23.json.xz')
    ids={k:identity(k) for k in 'PEDRFGM'}
    assert ids['R']==swaps['arms']['selected']
    for k,item in [('M',read('money23.json')['selected']),('P',read('pages23.json')['selected']),
                   ('D',read('pages23.json')['direction']),('E',read('pages23.json')['evidence']),
                   ('F',read('terms23.json')['identity']['proof']),('G',read('terms23.json')['identity']['guarded'])]:
        assert all(item[name]==v for name,v in ids[k].items()),k
    for arm,side,cart,fee in [('v22','v22','original','v22'),('PRFM','selected','selected','proof'),
            ('PRGM','selected','selected','guarded'),('ERGM','selected','selected','guarded'),(FINAL,'selected','selected','guarded')]:
        op=old if arm=='v22' else lambda k:get(arm,k)
        for group,key in [('money','fresh'),('prices','prices'),('condition','condition')]:
            assert panel(op,group)==money[side][key],(arm,key)
        assert op('replacement')==swaps['samples'][cart]['main']
        pg={'ERGM':'evidence',FINAL:'direction'}.get(arm,side)
        assert op('pages')=={k:v for k,v in pages[pg].items() if '/ordinary-' not in k and not k.startswith('text/')},arm
        if arm==FINAL:assert get(arm,'page_text')=={k[5:]:v for k,v in pages[pg].items() if k.startswith('text/')}
        assert get(arm,'deadline')==terms['pressure'][fee],arm
        assert op('terms')==terms[fee]['fresh']
        for k in terms23.PRIOR:assert op(k)==terms[fee][k],(arm,k)
        extra=get(arm,'extended')
        assert extra['stress']==swaps['samples'][cart]['stress']
        assert extra['permissions']==terms['permissions'][fee]
        if arm!='v22':
            assert op('repairs')==swaps['samples']['repairs']
            assert op('repeat')==swaps['samples']['repeat']
            assert get(arm,'limits')==get('M','limits')
            assert len(get(arm,'paths23'))==12
            for key,trace in get(arm,'paths23').items():
                assert trace['record']==get(arm,'sequence23')['alone'][key]
            assert set(op('compare')['changed'])==set().union(*(row['events'] for row in get(arm,'paths23').values()))
        assert len(op('pressure'))==64
        for key,row in op('pressure').items():assert row['steps']<=int(key.split('/')[0])
        for seq,n,total in ((op('sequence'),20,96),(get(arm,'sequence23'),12,57)):
            assert len(seq['alone'])==n and sum(len(r['order']) for r in seq['plans'].values())==total
            for plan in seq['plans'].values():
                assert plan['micro']==sum(seq['alone'][k]['paid'] for k in plan['order'])
                assert plan['steps']==sum(seq['alone'][k]['steps'] for k in plan['order'])
    texts=read('pages23.json')
    assert all(not texts['direction']['holdout'][x] for x in ('new_wrong','loss','new_charge','new_contact'))
    assert len(texts['selected']['holdout']['new_wrong'])==16
    assert len(texts['evidence']['holdout']['new_wrong'])==6
    grid={}
    for arm in ('v22',FINAL):
        data=get(arm,'pages')
        unique=pages23.distinct_grid(data)
        assert len(unique)==190
        grid[arm]=dict(all=pages23.metrics(data),distinct=pages23.metrics(unique))
    return dict(standalone=ids,grid=grid,orders={arm:dict(legacy=(old('sequence') if arm=='v22' else get(arm,'sequence'))['plans'],
                extra=get(arm,'sequence23')['plans']) for arm in ('v22',*ARMS)})

def retained():
    ref=b.read('agent-tests.json')['groups']
    assert ref==b.read('dist-tests.json')['groups'] and set(ref)==set(runs.GROUPS)
    for k in runs.GROUPS:
        assert runs.digest(k,old(k))==ref[k],k
    changed={}
    for arm in ARMS:
        audit=get(arm,'compare')
        assert identity(arm)==dict(sha256=audit['sha256'],bytes=audit['bytes'])
        assert not audit['new_matches'] and audit['peers']==481
        history(get(arm,'history'),arm)
        changed[arm]=[]
        for k in schedule():
            if k in ('history','compare'):continue
            if old(k)==get(arm,k):continue
            if clean(old(k),k)!=clean(get(arm,k),k):changed[arm].append(k)
        print('Changed',arm,changed[arm],flush=True)
        assert set(changed[arm])==set('readers money replacement pages terms condition prices repairs repeat'.split())
    return dict(groups=len(schedule()),differences=changed)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    buf,timing=ledger23.timing(FINAL)
    outputs('deadline.csv',buf)
    print(timing,flush=True)
    checks=proof()
    print('Structure',checks['definitions'],checks['fields'],flush=True)
    rows=endpoints()
    answers=language()
    print(answers['totals'],flush=True)
    kept=retained()
    discovery_rows=discovery()
    independent=corroborate()
    checks['history']=history(saved('history'),FINAL)
    result=dict(release=checks,timing=timing,independent=independent,coverage=rows,answers=answers,retained=kept,
                discovery=discovery_rows,inputs=manifest())
    outputs('summary.json',result)
    print('Verified',len(result['inputs']),checks['definitions'],checks['fields'],identity(FINAL))
