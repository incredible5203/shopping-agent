"""Check source identity, losses, command outcomes and discovery for the v28 decision."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial28 import *
import ledger28
import csv,io
from itertools import zip_longest


old=lru_cache(None)(old)
get=lru_cache(None)(get)
from trial23 import prices22
CANDIDATE='b03b15df23dcaf8c92e04e7e53c177b5dbe4fe76041a9893a2dadecfa182c06c'
FREEZE='f320ba2be21e126312bf9b92404dca308567ff3b'
def saved(k):return get(FINAL,k)
def outputs(name,d):check(name,d,'--record' in sys.argv)

def language():
    with patch.object(c.score,'control',old),patch.object(
        c.score,'saved',lambda key:saved(key.removeprefix(FINAL+'-'))):
        data,buf=c.score.ledger(FINAL,(*c.score.PAIRED,'last'))
    totals=c.score.totals(data)
    assert totals['loss']==totals['new_wrong']==0
    outputs('answers.csv',buf.replace(',v18,',',v27,',1))
    return dict(totals=totals,panels=data,late=c.score.stats(old('late'),saved('late'),'final_confirmation'),
                condition=c.score.stats(*[prices22.rescore(op('condition')) for op in (old,saved)],'panel'))

def proof():
    meta=pinned()
    for name in (*b.SOURCES,'agent_v27.json'):
        p=FORK/name
        assert p.read_bytes()==b.git(FREEZE,p)
    assert b.read('../../agent_v27.json')['artifact']==identity('v27')
    inventory=b.read('audit.json')
    audit=saved('compare')
    assert audit['control']==meta and identity(FINAL)=={'sha256':audit['sha256'],'bytes':audit['bytes']}
    assert not audit['new_matches'] and audit['reachable']==1133
    assert audit['sha256']==CANDIDATE and audit['bytes']<900000
    gate=b.gate.b
    gate.use_line('fork_5')
    code=variant(FINAL)
    tree=ast.parse(code)
    assert not gate.security(tree)+gate.dunder_strings(tree)+gate.identities(code)+gate.explanatory_text(code)
    assert not gate.new_identity(tree)[0]
    assert layout(variant('v27'))[0]==room()
    a=ex.load(code)
    assert sorted({a.LIGHT,a.HEAVY,a.SPARE})==b.read('source.json')['models']
    assert a._Limits().spend_hard==.048855
    peers=sorted(r['sha256'] for r in inventory['comparisons'])
    assert len(peers)==audit['peers'] and sha(encode(peers).encode())==audit['inventory']
    assert set(audit['changed'])==set().union(*(row['events'] for row in saved('paths28').values()))
    with patch.object(c.observe3,'pin',pinned),patch.object(c.observe3,'SOURCE',variant('v27').encode()):
        graph=c.observe3.dependencies()
    outputs('dependencies.json.xz',graph)
    outputs('methods.csv',ledger28.methods(graph,FINAL))
    return dict(control=meta,freeze=FREEZE,layout=layout(variant('v27'))[1],
                stages={FINAL[:n]:identity(FINAL[:n]) for n in range(1,len(FINAL)+1)},
                definitions=len(graph['functions']),fields=len(graph['fields']),audit=audit)

def manifest():
    files=sorted(p for p in (HERE/'data').rglob('*.xz'))
    files.extend(sorted(p for p in HERE.iterdir() if p.suffix in ('.json','.xz','.py','.csv') and p.name!='summary.json'))
    files.append(HERE/'protocol.md')
    return {str(p.relative_to(HERE)):sha(p.read_bytes()) for p in files}

def status(row):return b.decision.status(row)
def fmt(group,k):
    if group in ('readers','surcharge','articles','duration','repairs','repeat'):return '/'.join(k.split('/')[:2])
    if group in ('entry','menu','uncertain','required'):return k.split('/')[0]+' '+k.split('/')[-1]
    if group in ('review28','rank28','border28','fee28'):return k.split('/')[0]+' '+k.split('/')[-1]
    if group=='money28':return k.split('/')[0]+' replacement'
    if group=='terms':return '/'.join(k.split('/')[:3])
    if group=='pages':return '/'.join(k.split('/')[1:3])
    if group in ('money','paid_changes'):return k.rsplit('/',1)[0]
    if group=='replacement':return k
    if group in ('swap27','quotes27'):return k.split('/')[0]+' replacement'
    if group in ('charge','one','facts','delay','receipt','revisions','judges','schema','intent','exact','total','joint',*NEW):return k.split('/')[0]+' '+k.split('/')[-1]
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
    if k=='brand':
        import catalog21
        return catalog21.brand_twin(op('inventory'))
    if k=='condition':return prices22.rescore(op(k))
    if k=='mixed':
        full=op('full')
        assert {q:{n:full[q][n] for n in v} for q,v in op(k).items()}==op(k)
        return full
    return op(k)

def endpoints():
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow(('group case format v27 proposed changed actions_changed first_request steps_delta contacts_delta '
                    'micro_delta end_before end_after checkout_before checkout_after fees_before fees_after').split())
    summary={}
    groups=('products owners mixed combined pairs refresh fees bill cost locks stresslocks contact pressure '
            'profile inventory suppliers placeholders condition late brand prices duration articles readers surcharge repairs repeat paid_changes money terms replacement pages deadline page_text '
            'charge one facts receipt delay revisions schema intent exact total joint judges clauses reserve access ceilings together consent '
            'entry menu uncertain required swap27 quotes27 review28 rank28 border28 money28 fee28')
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
            if group in ('pages','charge','one','facts','delay','revisions','page_text'):
                assert prior['inventory']==r['inventory']
                assert r.get('query')==prior.get('query') and r.get('limit')==prior.get('limit')
                if 'limit' in r:assert r['steps']<=r['limit']
                assert not r['stray'] and not r['stray_writes']
                assert not r['fees'] or prior['fees']==r['fees']
                assert contacts(r)<=contacts(prior),(group,k)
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
        for name,rows in [('v27',old(k)),(FINAL,saved(k))]:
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

def retained():
    ref=b.read('agent-tests.json')['groups']
    assert ref==b.read('dist-tests.json')['groups'] and set(ref)==set(PREVIOUS)
    changed=[]
    for k in PREVIOUS:
        assert runs.digest(k,old(k))==ref[k],k
        if k in ('history','compare'):continue
        if clean(old(k),k)!=clean(saved(k),k):changed.append(k)
    print('Changed',changed,flush=True)
    assert {'entry','swap27','quotes27'}<=set(changed)
    assert saved('repairs')==saved('repeat') and len(saved('repairs'))==24
    assert saved('deadline')==old('deadline') and len(old('deadline'))==480
    for g in ('delay','revisions','precedence','replacement','terms','bill','receipt','locks'):
        assert saved(g)==old(g),g
    # D prevents the first speculative edit in exactly the disputed-fee
    # stores. The checkout reviewer is never reached in those ten trials.
    tests=old('judges')
    actual=saved('judges')
    assert set(k for k in tests if tests[k]!=actual[k])=={f'disputed/{name}/{i}' for i in range(2)
        for name in ('approve','negative','empty','unreadable','budget')}
    for k,row in actual.items():
        prev=tests[k]
        if prev==row:continue
        for key in ('input','inventory','expected','terminal','actual','fees','contacts','correct','paid','end'):
            assert prev[key]==row[key],(k,key)
        assert prev['cart'] and prev['votes'] and not row['cart'] and not row['votes'] and row['terminal']==['leave']
        assert not row['actual'] and not row['fees'] and row['steps']<prev['steps']
    assert all(v['correct'] for v in saved('revisions').values())
    return dict(groups=len(PREVIOUS),differences=changed,checks=history(saved('history'),FINAL))



PANELS=(*cases28.BATCH,'money28','fee28')
PRIOR=(*cases27.PANELS,'swap27','quotes27')
def measures(rows):
    out=totals(rows)
    out.update(orders=sum(bool(v.get('actual')) for v in rows.values()),
        bills=sum(len(v.get('fees',[])) for v in rows.values()),
        blocked=sum(v.get('first',{}).get('blocked',0) for v in rows.values()),
        unsafe=sum(v.get('unsafe',0) for v in rows.values()),
        long=sum(len(runs_of(v))>=40 for v in rows.values()),
        inserts=sum(sum(a['name']=='insert' for a in v['actions']) for v in rows.values()),
        no_search=sum(not v.get('pages') for v in rows.values()),
        fee_issues=sum(v.get('fee_ok') is False for v in rows.values()))
    for key in ('bad_contact','unproven_payment'):
        out[key]=sum(bool(v.get(key)) for v in rows.values())
    out['fees_total']=sum(sum(v['fees']) for v in rows.values() if isinstance(v.get('fees'),list) and all(type(n) in (float,int) for n in v['fees']))
    return out

def stable(a,v):
    for key in ('input','test_input','inventory','expected','target','authority','allowed','query','limit','max_steps','must',
                'required','expected_pick','banned'):
        assert a.get(key)==v.get(key),key

def change(before,after):
    return next((i for i,(l,h) in enumerate(zip_longest(runs_of(before),runs_of(after)),1) if l!=h),0)

def recording(arm,g):
    return old(g) if arm=='v27' else get(arm,g)
def outcome(a,b):
    return Counter(status(v)+' to '+status(b[k]) for k,v in a.items())

def check_case(g,k,a,v):
    stable(a,v)
    x,y=status(a),status(v)
    assert v['paid']<=48855 and len(v['terminal'])<=1
    assert (x not in ('correct','held','pending','unknown-send','unknown-hold') or x==y),(g,k,x,y)
    assert (y not in ('wrong','charged','stale','side-effect','unverified') or y==x),(g,k,x,y)
    assert not v.get('stray_writes') and not v.get('unsafe'),(g,k)
    assert not v.get('fees') or v['fees']==a.get('fees'),(g,k)
    if contacts(v)>contacts(a):
        assert g in ('entry','menu','consent','review28') and not contacts(a)
        assert contacts(v)==1 and y in ('correct','held'),(g,k,y)
        assert v.get('contact_ok',True) and not v.get('bad_contact')
        assert v['cart'] and 'GBP' in v['contacts'][0] and 'approve' in v['contacts'][0].lower()
        assert any(z['name']=='consult' for z in v['actions'])
    if g in (*PANELS,*PRIOR):
        assert len(v['terminal'])==1 and not v['unknown'] and v['steps']<=v['limit']
        assert not v.get('bad_contact') or a.get('bad_contact'),(g,k)
        if v.get('unproven_payment'):assert a.get('unproven_payment'),(g,k)
        if g=='fee28':
            assert not v['fees'] or v['allowed'] and v['fees']==[1],(k,v['fees'])
        if g in ('swap27','quotes27','money28'):
            b.decision.check_cart_result(v)
            assert v['offers']==a['offers']
            if 'net' in v:assert v['net']==a['net']
            if g=='money28':assert not set(v['excluded']).intersection(v['actual'])
        if g=='review28' and v['contacts']:
            assert v['contact_ok'] and v['complete'] and bool(v['actual'])!=v['declined']
        if g=='uncertain':assert not v['cart'] and not v['actual']
    if a.get('fee_ok'):assert v.get('fee_ok'),(g,k)
    if a.get('duty'):assert v.get('duty'),(g,k)

def alternatives():
    scores={}
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('arm group case v27 outcome actions_changed first_request requests_delta steps_delta contacts_delta micro_delta fees_before fees_after order_before order_after'.split())
    tests={**SCOPE,FINAL:' '.join((*PANELS,*PRIOR,'pages','reserve','consent','together','access','joint','total','replacement','delay','revisions','ceilings','judges'))}
    for arm,line in tests.items():
        for g in line.split():
            prior,after=recording('v27',g),recording(arm,g)
            assert after.keys()==prior.keys()
            out=scores.setdefault(g,{'v27':measures(prior)})
            out[arm]=dict(**measures(after),changes=outcome(prior,after))
            for k,v in after.items():
                a=prior[k]
                stable(a,v)
                x,y=status(a),status(v)
                assert v['paid']<=48855 and len(v['terminal'])<=1
                if arm==FINAL:check_case(g,k,a,v)
                table.writerow([arm,g,k,x,y,int(a['actions']!=v['actions']),change(a,v),
                                len(runs_of(v))-len(runs_of(a)),v['steps']-a['steps'],contacts(v)-contacts(a),v['paid']-a['paid'],
                                a.get('fees'),v.get('fees'),a.get('actual'),v.get('actual')])
    outputs('arms.csv',buf.getvalue())
    return dict(panels=scores,variants={k:identity(k) for k in ('v27',*tests)},n=len(buf.getvalue().splitlines())-1)

def paired(groups,name):
    merged={a:{} for a in ('v27',FINAL)}
    bygroup={}
    unique={}
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow(('group case evidence_key v27 decision first_request pages_before pages_after first_hint_before first_hint_after actual_before actual_after approval_before approval_after '
                    'charges_before charges_after cart_before cart_after').split())
    for g in groups:
        l,r=old(g),saved(g)
        by=bygroup[g]={}
        for arm,rows in (('v27',l),(FINAL,r)):
            merged[arm].update({g+'/'+k:v for k,v in rows.items()})
            by[arm]=dict(all=measures(rows))
            if g not in ('money28','quotes27','swap27'):
                for key in ('one','pair'):
                    by[arm][key]=measures({k:v for k,v in rows.items() if k.endswith('/'+key)})
        for k,before in l.items():
            after=r[k]
            check_case(g,k,before,after)
            token=sha(encode([[v.get(z) for z in ('input','test_input','query','inventory','expected','limit','allowed','must','models','observations','actions','contract','rate','net')]
                              for v in (before,after)]).encode())
            pair=before['result']+' to '+after['result']
            assert unique.setdefault(token,pair)==pair,(g,k)
            table.writerow([g,k,token[:16],before['result'],after['result'],change(before,after),
                 before['pages'],after['pages'],before.get('chosen'),after.get('chosen'),before['actual'],after['actual'],
                 before['contacts'],after['contacts'],before['fees'],after['fees'],before['cart'],after['cart']])
    outputs(name+'.csv',buf.getvalue())
    return dict(groups=bygroup,all_panels={a:measures(d) for a,d in merged.items()},transitions=outcome(*merged.values()),
                distinct=len(unique),unique_transitions=Counter(unique.values()))

def validation():
    for a in ('v27',FINAL):
        data=recording(a,'order28')
        assert len(data['alone'])==16 and sum(len(r['order']) for r in data['plans'].values())==73
    for g in ('money28','fee28','review28','rank28','border28'):
        assert len(old(g))==len(saved(g))
    negative={}
    for arm,g in [('l','money28'),('c','money28'),('f','fee28'),('E','border28')]:
        changes=outcome(old(g),get(arm,g))
        negative[arm+'/'+g]=changes
        assert any(k in changes for k in ('correct to wrong','correct to miss','charged to charged')),(arm,g,changes)
    for name,row in saved('cart27').items():
        group,key=name.split('/',1)
        v=saved(group)[key]
        assert row['cart']==v['cart'] and row['outcome']==v['result']
    return negative

def additional(focus,previous,coverage):
    assert sum(r['after']['n'] for r in coverage.values())==7630
    assert len(coverage)==63
    assert focus['transitions']=={'correct to correct':180,'miss to correct':112,'wrong to correct':44,
        'miss to held':16,'miss to miss':144,'wrong to wrong':24,'charged to miss':80,'wrong to miss':8}
    assert previous['transitions']=={'correct to correct':212,'held to held':12,'miss to correct':24,
        'miss to held':16,'miss to miss':200,'wrong to correct':12}
    assert focus['distinct']==398
    for study,unpaid,bills,n in [(focus,24,40,608),(previous,24,32,476)]:
        row=study['all_panels'][FINAL]
        assert row['n']==n and row['unpaid']==unpaid and row['bills']==bills
        assert row['bad_contact']==row['unsafe']==row['fee_issues']==0
    assert focus['all_panels'][FINAL]['unproven_payment']==56
    assert all(v['complete'] or not v['actual'] for g in ('review28','rank28') for v in saved(g).values())
    assert all(v['steps']<=v['limit'] and len(v['terminal'])==1 for g in PANELS for v in old(g).values())
    margins=read('margin.json.xz')
    assert set(margins['v27'])==set(margins[FINAL]) and len(margins[FINAL])==54
    for k,r in margins[FINAL].items():
        prev=margins['v27'][k]
        check_case('rank28',k,prev,r)
        if k.startswith('8/'):assert prev==r,k
    assert outcome(margins['v27'],margins[FINAL])=={'correct to correct':10,'wrong to correct':8,
        'miss to correct':2,'wrong to miss':20,'wrong to wrong':2,'miss to miss':12}
    traces=read('evidence.json.xz')
    units=read('units.json.xz')
    for arm in ('v27',FINAL):
        assert len(traces[arm])==20 and len(units[arm])==12
        for key,row in traces[arm].items():
            g,k=key.split('/',1)
            raw=recording(arm,g)[k]
            assert raw['actions']==row['actions'] and row['result']==raw['result'] and row['events']
        for k,r in units[arm].items():
            before=recording(arm,'money28')[k]
            assert all(before[n]==r[n] for n in ('query','inventory','expected','offers','net','inserted'))
            if arm==FINAL:assert r['result']=='correct'
    return {arm:Counter(r['result'] for r in data.values()) for arm,data in units.items()}

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    release=proof()
    print('Structure',release['definitions'],release['fields'],flush=True)
    retained_data=retained()
    coverage=endpoints()
    study=alternatives()
    result=dict(release=release,retained=retained_data,coverage=coverage,alternatives=study,
                focused=paired(PANELS,'decisions'),previous=paired(PRIOR,'previous'),counterexamples=validation(),
                answers=language(),discovery=discovery(),inputs=manifest())
    result['aligned_units']=additional(result['focused'],result['previous'],coverage)
    outputs('summary.json',result)
    print('Verified',len(result['inputs']),sum(v['after']['n'] for v in coverage.values()),study['n'],identity(FINAL))
