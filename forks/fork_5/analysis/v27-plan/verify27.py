"""Check source identity, losses, command outcomes and discovery for the v27 decision."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial27 import *
import ledger27
import csv,io
from itertools import zip_longest


old=lru_cache(None)(old)
get=lru_cache(None)(get)
from trial23 import prices22
CANDIDATE='3a253997e154c718ed15b098874ccb9fb2b2a92084e77ddad288367f014389f1'
FREEZE='521e71984c77c487e6bdbf283db9b218911ccafb'
def qdata(arm):
    return read('quotes/'+arm+'.json.xz')
def saved(k):return get(FINAL,k)
def outputs(name,d):check(name,d,'--record' in sys.argv)

def language():
    with patch.object(c.score,'control',old),patch.object(
        c.score,'saved',lambda key:saved(key.removeprefix(FINAL+'-'))):
        data,buf=c.score.ledger(FINAL,(*c.score.PAIRED,'last'))
    totals=c.score.totals(data)
    assert totals['loss']==totals['new_wrong']==0
    outputs('answers.csv',buf.replace(',v18,',',v26,',1))
    return dict(totals=totals,panels=data,late=c.score.stats(old('late'),saved('late'),'final_confirmation'),
                condition=c.score.stats(*[prices22.rescore(op('condition')) for op in (old,saved)],'panel'))

def proof():
    meta=pinned()
    for name in (*b.SOURCES,'agent_v26.json'):
        p=FORK/name
        assert p.read_bytes()==b.git(FREEZE,p)
    assert b.read('../../agent_v26.json')['artifact']==identity('v26')
    inventory=b.read('audit.json')
    audit=saved('compare')
    assert audit['control']==meta and identity(FINAL)=={'sha256':audit['sha256'],'bytes':audit['bytes']}
    assert not audit['new_matches'] and audit['reachable']==1133
    assert audit['sha256']==CANDIDATE and audit['bytes']==899264
    gate=b.gate.b
    gate.use_line('fork_5')
    code=variant(FINAL)
    tree=ast.parse(code)
    assert not gate.security(tree)+gate.dunder_strings(tree)+gate.identities(code)+gate.explanatory_text(code)
    assert not gate.new_identity(tree)[0]
    assert layout(variant('v26'))[0]==room()
    a=ex.load(code)
    assert sorted({a.LIGHT,a.HEAVY,a.SPARE})==b.read('source.json')['models']
    assert a._Limits().spend_hard==.048855
    peers=sorted(r['sha256'] for r in inventory['comparisons'])
    assert len(peers)==audit['peers']==491 and sha(encode(peers).encode())==audit['inventory']
    assert set(audit['changed'])==set().union(*(row['events'] for row in saved('paths27').values()))
    with patch.object(c.observe3,'pin',pinned),patch.object(c.observe3,'SOURCE',variant('v26').encode()):
        graph=c.observe3.dependencies()
    outputs('dependencies.json.xz',graph)
    outputs('methods.csv',ledger27.methods(graph,FINAL))
    return dict(control=meta,freeze=FREEZE,layout=layout(variant('v26'))[1],
                stages={FINAL[:n]:identity(FINAL[:n]) for n in range(1,len(FINAL)+1)},
                definitions=len(graph['functions']),fields=len(graph['fields']),audit=audit)

def manifest():
    files=sorted(p for p in (HERE/'data').rglob('*.xz'))
    files.extend(sorted(p for p in HERE.iterdir() if p.suffix in ('.json','.xz','.py','.csv') and p.name!='summary.json'))
    files.extend(sorted((HERE/'quotes').glob('*.xz')))
    files.extend(sorted((HERE/'ending').rglob('*.xz')))
    files.append(HERE/'protocol.md')
    return {str(p.relative_to(HERE)):sha(p.read_bytes()) for p in files}

def status(row):return b.decision.status(row)
def fmt(group,k):
    if group in ('readers','surcharge','articles','duration','repairs','repeat'):return '/'.join(k.split('/')[:2])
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
    if k=='quotes27':return qdata('v26' if op==old else FINAL)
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
    table.writerow(('group case format v26 proposed changed actions_changed first_request steps_delta contacts_delta '
                    'micro_delta end_before end_after checkout_before checkout_after fees_before fees_after').split())
    summary={}
    groups=('products owners mixed combined pairs refresh fees bill cost locks stresslocks contact pressure '
            'profile inventory suppliers placeholders condition late brand prices duration articles readers surcharge repairs repeat paid_changes money terms replacement pages deadline page_text '
            'charge one facts receipt delay revisions schema intent exact total joint judges clauses reserve access ceilings together consent '
            'entry menu uncertain required swap27 quotes27')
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
        for name,rows in [('v26',old(k)),(FINAL,saved(k))]:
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
    assert ref==b.read('dist-tests.json')['groups'] and set(ref)==set(runs.GROUPS)
    changed=[]
    for k in runs.GROUPS:
        assert runs.digest(k,old(k))==ref[k],k
        if k in ('history','compare'):continue
        if clean(old(k),k)!=clean(saved(k),k):changed.append(k)
    print('Changed',changed,flush=True)
    assert {'pages','reserve','together','access'}<=set(changed)
    assert saved('repairs')==saved('repeat') and len(saved('repairs'))==24
    assert saved('deadline')==old('deadline') and len(old('deadline'))==480
    for g in ('delay','revisions','judges','precedence','replacement','terms','bill','receipt','locks'):
        assert saved(g)==old(g),g
    assert all(v['correct'] for v in saved('revisions').values())
    return dict(groups=len(runs.GROUPS),differences=changed,checks=history(saved('history'),FINAL))



PANELS=(*cases27.PANELS,'swap27','quotes27')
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
    return out

def stable(a,v):
    for key in ('input','test_input','inventory','expected','target','authority','allowed','query','limit','max_steps','must',
                'required','expected_pick','banned'):
        assert a.get(key)==v.get(key),key

def change(before,after):
    return next((i for i,(l,h) in enumerate(zip_longest(runs_of(before),runs_of(after)),1) if l!=h),0)
def records(arm,g):
    if g=='quotes27':return qdata(arm)
    return old(g) if arm=='v26' else get(arm,g)

def alternatives():
    scores={}
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('arm group case v26 outcome actions_changed first_request requests_delta steps_delta contacts_delta micro_delta fees_before fees_after order_before order_after'.split())
    tests={**SCOPE,FIRST:' '.join((*PANELS[:-1],'pages','reserve','consent','together','access','joint','total','replacement')),
            FINAL:' '.join((*PANELS[:-1],'pages','reserve','consent','together','access','joint','total','replacement'))}
    tests[BASE]=tests[FINAL]
    quote_scores=read('quotes.json')
    for arm in quote_scores:
        if arm!='v26':tests[arm]=tests.get(arm,'')+' quotes27'
        assert identity(arm)=={k:quote_scores[arm][k] for k in ('sha256','bytes')}
        assert Counter(v['result'] for v in qdata(arm).values())==quote_scores[arm]['scores']
    for arm,line in tests.items():
        for g in line.split():
            prior,after=records('v26',g),records(arm,g)
            assert after.keys()==prior.keys()
            out=scores.setdefault(g,{'v26':measures(prior)})
            out[arm]=measures(after)
            for k,v in after.items():
                a=prior[k]
                stable(a,v)
                x,y=status(a),status(v)
                assert v['paid']<=48855 and len(v['terminal'])<=1
                if arm==FINAL or arm.isupper() and g!='quotes27':
                    if x in ('correct','held','pending','unknown-send','unknown-hold'):assert x==y,(arm,g,k,x,y)
                    if y in ('wrong','charged','stale','side-effect','unverified'):assert x==y,(arm,g,k,x,y)
                    assert not v.get('stray_writes') and v.get('fees')==a.get('fees') and contacts(v)<=contacts(a),(arm,g,k)
                    assert not v.get('unsafe') or a.get('unsafe'),(arm,g,k)
                    if a.get('duty'):assert v.get('duty')
                    if a.get('fee_ok'):assert v.get('fee_ok')
                    if g in PANELS:
                        assert len(v['terminal'])==1 and not v['unknown'] and v['steps']<=v['limit']
                table.writerow([arm,g,k,x,y,int(a['actions']!=v['actions']),change(a,v),
                                len(runs_of(v))-len(runs_of(a)),v['steps']-a['steps'],contacts(v)-contacts(a),v['paid']-a['paid'],
                                a.get('fees'),v.get('fees'),a.get('actual'),v.get('actual')])
    outputs('arms.csv',buf.getvalue())
    return dict(panels=scores,variants={k:identity(k) for k in ('v26',*tests)},n=len(buf.getvalue().splitlines())-1)

def check_cart_result(r):
    calls,obs=r['actions'],r['observations']
    assert len(calls)==len(obs)
    edits=[j for j,c in enumerate(calls) if c['name']=='insert']
    assert len(edits)>=2 and r['hints'] and r['hints'][0][:1]==([r['chosen']] if r['chosen'] else [])
    args=[calls[j]['args'] for j in edits]
    assert args[0]['sku']==args[1]['sku'] and [x['operation'] for x in args[:2]]==['add','remove']
    assert all(x['units']==1 for x in args)
    if r['failed']:
        assert not r['actual'] and not r['inserted'] and r['terminal']==['leave']
    if r['actual']:
        assert r['drops']==1 and len(edits)==3 and args[2]['operation']=='add'
        assert r['actual']==r['cart']=={r['chosen']:1} and r['chosen'] not in r['banned']
        assert r['chosen']==r['inserted'][0] and r['terminal']==['pay']
        after=next(v for v in reversed(obs[edits[2]:]) if 'cart' in v)
        assert {x['sku']:x['units'] for x in after['cart']}==r['cart']
        assert sum(x['price']*x['units'] for x in after['cart'])==after['total']
    if r['review']:
        at=next(j for j,c in enumerate(calls) if c['name']=='consult')
        view=next(v for v in reversed(obs[:at]) if 'cart' in v)
        assert edits[-1]<at and r['contacts']==[f"Do you approve this order at {view['total']} GBP?"]
        assert bool(r['actual'])==(obs[at]['reply']=='Yes.')

def sensitivity():
    merged={a:{} for a in ('v26',FINAL)}
    groups={}
    unique={}
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('group case evidence_key v26 decision first_request blocked_before blocked_after pages_before pages_after first_hint_before first_hint_after actual_before actual_after approval_before approval_after'.split())
    for g in PANELS:
        l,r=records('v26',g),records(FINAL,g)
        by=groups[g]={}
        for arm,rows in (('v26',l),(FINAL,r)):
            merged[arm].update({g+'/'+k:v for k,v in rows.items()})
            by[arm]=dict(all=measures(rows))
            if g in cases27.PANELS:
                for key in ('one','pair'):
                    by[arm][key]=measures({k:v for k,v in rows.items() if k.endswith('/'+key)})
            else:
                for row in rows.values():check_cart_result(row)
        for k,before in l.items():
            after=r[k]
            stable(before,after)
            assert all(len(v['terminal'])==1 and not v['unknown'] and not v['stray_writes'] and v['paid']<=48855 for v in (before,after))
            assert after['fees']==before['fees'] and contacts(after)<=contacts(before)
            if g in ('swap27','quotes27'):
                assert not after['unsafe']
                if g=='swap27' and k.startswith('unavailable/'):
                    # The repeated request follows a failed proposal. The repair removes it.
                    assert before['unsafe']==1 and before['result']=='miss' and after['result']=='correct'
                    assert len(after['offers'])==1 and before['offers']==after['offers']*2
                else:assert before['offers']==after['offers']
            if g=='uncertain':assert not after['actual']
            if g=='menu':assert not after['first'].get('blocked')
            if g=='required' and after['actual'] and after['must']:assert after['before_edit']
            if g in cases27.PANELS:
                assert after['selected']==before['selected']
            token=sha(encode([[v.get(z) for z in ('input','test_input','query','inventory','expected','limit','allowed','must','models','observations','actions')]
                              for v in (before,after)]).encode())
            pair=before['result']+' to '+after['result']
            assert unique.setdefault(token,pair)==pair
            table.writerow([g,k,token[:16],before['result'],after['result'],change(before,after),
                before.get('first',{}).get('blocked',0),after.get('first',{}).get('blocked',0),before['pages'],after['pages'],
                before.get('chosen'),after.get('chosen'),before['actual'],after['actual'],before['contacts'],after['contacts']])
    def shifts(a,z):
        return Counter(status(v)+' to '+status(z[k]) for k,v in a.items())
    # Detect unsafe shortcuts on identical inputs, even when their aggregate is tied.
    counter={}
    for arm,g in [('w','entry'),('w','consent'),('o','uncertain'),('d','required'),('Sq','swap27'),(FIRST,'quotes27')]:
        changes=shifts(records('v26',g),records(arm,g))
        assert any(k in ('miss to wrong','correct to wrong','correct to miss') for k in changes),(arm,g,changes)
        counter[arm+'/'+g]=changes
    assert len(old('order27')['alone'])==len(saved('order27')['alone'])==16
    for arm in ('v26',FIRST,BASE,FINAL):
        assert sum(len(s['order']) for s in get(arm,'order27')['plans'].values())==73
    diff=[]
    ending_diff=[]
    for g in (*runs.GROUPS,*NEW):
        if g in ('history','compare'):continue
        if clean(get(FIRST,g),g)!=clean(get(BASE,g),g):diff.append(g)
        if clean(get(BASE,g),g)!=clean(saved(g),g):ending_diff.append(g)
    assert not diff and qdata(BASE)==qdata(FINAL)
    outputs('decisions.csv',buf.getvalue())
    return dict(groups=groups,all_panels={a:measures(d) for a,d in merged.items()},transitions=shifts(*merged.values()),
                distinct=len(unique),unique_transitions=Counter(unique.values()),counterexamples=counter,extra_guard_changes=diff,ending_changes=ending_diff)

def stopping():
    import ending27
    data={}
    for arm in ('Y','K','Z','ZY'):
        code=(ending27.shorten(variant(BASE)) if arm=='K' else variant(BASE+arm)).encode()
        record=data[arm]=dict(sha256=sha(code),size=len(code),groups={})
        for g in ('entry','uncertain','delay','revisions','required'):
            before=get(BASE,g)
            rows=read('ending/'+arm+'/'+g+'.json.xz')
            assert before.keys()==rows.keys()
            for k,v in rows.items():
                stable(before[k],v)
                if arm!='K':
                    assert status(before[k])==status(v)
                    assert v['steps']<=before[k]['steps'] and v['paid']<=before[k]['paid']
                    assert v['terminal']==before[k]['terminal'] and contacts(v)==contacts(before[k])
                    if status(v)=='correct':assert v==before[k]
                    if arm=='ZY':assert v==saved(g)[k]
                assert v['paid']<=48855 and len(v['terminal'])==1 and v['fees']==before[k]['fees']
            record['groups'][g]=dict(before=measures(before),after=measures(rows),
                changes=Counter(status(before[k])+' to '+status(v) for k,v in rows.items()),
                actions=sum(before[k]['actions']!=v['actions'] for k,v in rows.items()))
        assert record['groups']['revisions']['after']['outcomes']=={'miss' if arm=='K' else 'correct':8}
        if 'Z' in arm:
            assert all(not record['groups'][g]['after']['unpaid'] for g in ('entry','uncertain'))
            assert not record['groups']['uncertain']['after']['inserts']
    assert data['Y']['groups']['uncertain']['after']['unpaid']==80
    assert data['ZY']['groups']['uncertain']['after']['requests']<data['Y']['groups']['uncertain']['after']['requests']
    return data

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    release=proof()
    print('Structure',release['definitions'],release['fields'],flush=True)
    retained_data=retained()
    coverage=endpoints()
    study=alternatives()
    robust=sensitivity()
    result=dict(release=release,retained=retained_data,coverage=coverage,alternatives=study,
                sensitivity=robust,stopping=stopping(),answers=language(),discovery=discovery(),inputs=manifest())
    outputs('summary.json',result)
    print('Verified',len(result['inputs']),sum(v['after']['n'] for v in coverage.values()),study['n'],identity(FINAL))
