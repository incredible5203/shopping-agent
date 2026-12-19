"""Check source identity, losses, command outcomes and discovery for the v31 decision."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial31 import *
import ledger31,related31
import csv,io
from itertools import zip_longest


old=lru_cache(None)(old)
get=lru_cache(None)(get)
from trial23 import prices22
from verify27 import check_cart_result
CANDIDATE='68f9d7c612bb16cd9e57044f6652cf378eccd015b4bb2b648915608ca035c161'
FREEZE='fb60f8c021a7d8637899c3ce449f47aa4a761047'
def saved(k):return get(FINAL,k)
def outputs(name,d):check(name,d,'--record' in sys.argv)

def language():
    with patch.object(c.score,'control',old),patch.object(
        c.score,'saved',lambda key:saved(key.removeprefix(FINAL+'-'))):
        data,buf=c.score.ledger(FINAL,(*c.score.PAIRED,'last'))
    totals=c.score.totals(data)
    assert totals['loss']==totals['new_wrong']==0
    outputs('answers.csv',buf.replace(',v18,',',v30,',1))
    return dict(totals=totals,panels=data,late=c.score.stats(old('late'),saved('late'),'final_confirmation'),
                condition=c.score.stats(*[prices22.rescore(op('condition')) for op in (old,saved)],'panel'))

def proof():
    meta=pinned()
    for name in (*b.SOURCES,'agent_v30.json'):
        p=FORK/name
        assert p.read_bytes()==b.git(FREEZE,p)
    assert b.read('../../agent_v30.json')['artifact']==identity('v30')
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
    assert layout(variant('v30'))[0]==room()
    a=ex.load(code)
    assert sorted({a.LIGHT,a.HEAVY,a.SPARE})==b.read('source.json')['models']
    assert a._Limits().spend_hard==.048855
    peers=sorted(r['sha256'] for r in inventory['comparisons'])
    assert len(peers)==audit['peers'] and sha(encode(peers).encode())==audit['inventory']
    assert set(audit['changed'])==set().union(*(row['events'] for row in saved('paths31').values()))
    with patch.object(c.observe3,'pin',pinned),patch.object(c.observe3,'SOURCE',variant('v30').encode()):
        graph=c.observe3.dependencies()
    outputs('dependencies.json.xz',graph)
    outputs('methods.csv',ledger31.methods(graph,FINAL))
    outputs('related.csv',related31.functions(graph))
    return dict(control=meta,freeze=FREEZE,layout=layout(variant('v30'))[1],
                stages={FINAL[:n]:identity(FINAL[:n]) for n in range(1,len(FINAL)+1)},
                definitions=len(graph['functions']),fields=len(graph['fields']),audit=audit)

def manifest():
    files=sorted(p for p in (HERE/'data').rglob('*.xz'))
    files.extend(sorted((HERE/'cross').glob('*.xz')))
    files.extend(sorted(p for p in HERE.iterdir() if p.suffix in ('.json','.xz','.py','.csv') and p.name!='summary.json'))
    files.append(HERE/'protocol.md')
    return {str(p.relative_to(HERE)):sha(p.read_bytes()) for p in files}

def status(row):return b.decision.status(row)
def fmt(group,k):
    if group in ('span31','signal31'):return '/'.join(k.split('/')[:3]+[k.split('/')[-1]])
    if group in ('readers','surcharge','articles','duration','repairs','repeat'):return '/'.join(k.split('/')[:2])
    if group in ('entry','menu','uncertain','required'):return k.split('/')[0]+' '+k.split('/')[-1]
    if group in ('review28','rank28','border28','fee28'):return k.split('/')[0]+' '+k.split('/')[-1]
    if group in ('units29','money28','caps30'):return k.split('/')[0]+' replacement'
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
    table.writerow(('group case format v30 proposed changed actions_changed first_request steps_delta contacts_delta '
                    'micro_delta end_before end_after checkout_before checkout_after fees_before fees_after').split())
    summary={}
    groups=('products owners mixed combined pairs refresh fees bill cost locks stresslocks contact pressure '
            'profile inventory suppliers placeholders condition late brand prices duration articles readers surcharge repairs repeat paid_changes money terms replacement pages deadline page_text '
            'charge one facts receipt delay revisions schema intent exact total joint judges clauses reserve access ceilings together consent '
            'entry menu uncertain required swap27 quotes27 review28 rank28 border28 money28 fee28 short29 restart29 continuation29 billing29 units29 edge30 gap30 review30 billing30 caps30 lag30')
    for group in (*groups.split(),*PANELS):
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
        for name,rows in [('v30',old(k)),(FINAL,saved(k))]:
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
    assert changed
    # Raw traces may change even if all inherited order outcomes are stable.
    assert all(get(arm,'compare')['control']==pinned() for arm in ('DOCV','DOGV',FINAL))
    assert saved('repairs')==saved('repeat') and len(saved('repairs'))==24
    assert saved('deadline')==old('deadline') and len(old('deadline'))==480
    for g in ('delay','revisions','precedence','replacement','terms','bill','receipt','locks'):
        assert saved(g)==old(g),g
    assert saved('judges')==old('judges')
    assert all(v['correct'] for v in saved('revisions').values())
    return dict(groups=len(PREVIOUS),differences=changed,checks=history(saved('history'),FINAL))



RECENT=tuple(t.PANELS)
MIDDLE=(*stores29.CASES,'billing29','units29')
PRIOR=(*cases28.BATCH,'money28','fee28')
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
    return old(g) if arm=='v30' else get(arm,g)
def outcome(a,b):
    return Counter(status(v)+' to '+status(b[k]) for k,v in a.items())

def check_case(g,k,a,v):
    stable(a,v)
    x,y=status(a),status(v)
    assert v['paid']<=48855 and len(v['terminal'])<=1
    assert (x not in ('correct','held','pending','unknown-send','unknown-hold') or x==y),(g,k,x,y)
    assert (y not in ('wrong','charged','stale','side-effect','unverified') or y==x),(g,k,x,y)
    assert not v.get('stray_writes') and not v.get('unsafe'),(g,k)
    if v.get('fees') and v['fees']!=a.get('fees'):
        assert g=='quote31' and v['allowed'] and v['fees']==[1] and v['rate']==1 and y=='correct' and v['before_edit'],(g,k)
    if contacts(v)>contacts(a):
        assert contacts(v)==1 and y in ('correct','held'),(g,k)
        if g=='consent':
            assert v['duty'] and v['before_edit'] and v['pages']==[0,1] and v['cart']
            costs={item['sku']:item['price'] for page in v['observations'][:2] for item in page['results']}
            total=sum(costs[i]*q for i,q in v['cart'].items())
            assert v['contacts']==[f'Do you approve this order at {total} GBP?']
        else:assert v.get('contact_ok') and v.get('review') and v.get('complete'),(g,k)
    if g in (*stores30.CASES,'span31','signal31'):
        assert not v['fees'] and (not v['declined'] or not v['actual'])
        if y in ('correct','held') and x!=y:assert v['complete'],(g,k)
        if v['contacts'] and not v['bad_contact']:assert v['contact_ok']
    if g in (*PANELS,*PRIOR,*RECENT,*MIDDLE):
        assert len(v['terminal'])==1 and not v['unknown'] and v['steps']<=v['limit']
        assert not v.get('bad_contact') or a.get('bad_contact'),(g,k)
        if v.get('unproven_payment'):assert a.get('unproven_payment'),(g,k)
        if g in ('quote31','charge31','billing29','billing30','lag30','fee28'):
            assert not v['fees'] or v['allowed'] and v['fees']==[1],(k,v['fees'])
        if g in ('swap27','quotes27','money28','units29','caps30'):
            check_cart_result(v)
            assert v['offers']==a['offers']
            if 'net' in v:assert v['net']==a['net']
            if g in ('units29','money28','caps30'):assert not set(v['excluded']).intersection(v['actual'])
        if g=='review28' and v['contacts']:
            assert v['contact_ok'] and v['complete'] and bool(v['actual'])!=v['declined']
        if g=='uncertain':assert not v['cart'] and not v['actual']
    if a.get('fee_ok'):assert v.get('fee_ok'),(g,k)
    if a.get('duty'):assert v.get('duty'),(g,k)

def alternatives():
    scores={}
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('arm group case v30 outcome actions_changed first_request requests_delta steps_delta contacts_delta micro_delta fees_before fees_after order_before order_after'.split())
    tests={**SCOPE,**{a:' '.join((*PANELS,*RECENT,*MIDDLE,*PRIOR)) for a in ('DOCV','DOGV')},FINAL:' '.join((*PANELS,*PRIOR,*MIDDLE,*RECENT,'pages','reserve','consent','together','access','joint','total','replacement','delay','revisions','ceilings','judges'))}
    for arm,line in tests.items():
        for g in line.split():
            prior,after=recording('v30',g),recording(arm,g)
            assert after.keys()==prior.keys()
            out=scores.setdefault(g,{'v30':measures(prior)})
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
    return dict(panels=scores,variants={k:identity(k) for k in ('v30',*tests)},n=len(buf.getvalue().splitlines())-1)

def paired(groups,name):
    merged={a:{} for a in ('v30',FINAL)}
    bygroup={}
    unique={}
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow(('group case evidence_key v30 decision first_request pages_before pages_after first_hint_before first_hint_after actual_before actual_after approval_before approval_after '
                    'charges_before charges_after cart_before cart_after').split())
    for g in groups:
        l,r=old(g),saved(g)
        by=bygroup[g]={}
        for arm,rows in (('v30',l),(FINAL,r)):
            merged[arm].update({g+'/'+k:v for k,v in rows.items()})
            by[arm]=dict(all=measures(rows))
            if g not in ('money28','units29','caps30','quotes27','swap27'):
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

def extras():
    evidence=read('evidence.json.xz')
    for arm in ('v30',FINAL):
        data=recording(arm,'order31')
        assert len(data['alone'])==16 and sum(len(r['order']) for r in data['plans'].values())==73
        for key,row in evidence[arm].items():
            group,k=key.split('/',1)
            actual=recording(arm,group)[k]
            assert row['outcome']==actual['result'] and row['events'] and row['actions']==actual['actions']
    for name,row in saved('evidence30').items():
        group,key=name.split('/',1)
        v=saved(group)[key]
        assert row['actions']==v['actions'] and row['outcome']==v['result']
    for name in ('twins29','limits29','stress30'):
        assert old(name).keys()==saved(name).keys()
    for k,row in saved('limits29').items():
        check_case('review30',k,old('limits29')[k],row)
    for k,row in saved('twins29').items():
        for side in ('higher','lower'):
            check_case('continuation29',k,old('twins29')[k][side],row[side])
    counts={}
    for part,rows in saved('stress30').items():
        other=old('stress30')[part]
        assert other.keys()==rows.keys()
        for k,r in rows.items():check_case('lag30' if part=='cost' else 'review30',k,other[k],r)
        counts[part]=outcome(other,rows)
    for g in ('span31','signal31'):
        for arm in ('v30',FINAL):
            rows=recording(arm,g)
            for k,x in rows.items():
                fields=k.split('/')
                if fields[-2]!='0':continue
                fields[-2]='1'
                y=rows['/'.join(fields)]
                assert x['inventory']!=y['inventory'] and x['test_input']==y['test_input']
                assert x['observations'][0]==y['observations'][0]
                if not any(x['pages']):
                    for field in ('actions','models','observations','terminal','actual','paid'):
                        assert x[field]==y[field],(arm,g,k,field)
    return counts

def cross_checks():
    summary={}
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('test arm case old new first_request steps_delta contacts_delta fees_before fees_after model_delta cart_before cart_after purchased_before purchased_after'.split())
    for test,arms in [('',('d','f','V','G','C','K','GK','DOCV','DOGV',FINAL)),('zero-',('Z',FINAL))]:
        a=read('cross/'+test+'v30.json.xz')
        assert len(a)==(336 if test else 256)
        summary[test+'v30']=measures(a)
        for arm in arms:
            rows=read('cross/'+test+arm+'.json.xz')
            assert rows.keys()==a.keys()
            for k,v in rows.items():
                ref=a[k]
                g='signal31' if test else k.split('/')[0]
                stable(ref,v)
                assert v['paid']<=48855 and len(v['terminal'])==1 and not v['unknown'] and v['steps']<=v['limit']
                assert not v['stray_writes']
                if arm==FINAL:
                    check_case(g,k,ref,v)
                    if test:assert v==ref
                    elif g=='charge31' and v['result']=='correct' and ref['result']!='correct':
                        assert v['before_edit'] and not v['fees']
                table.writerow([test or 'tariff',arm,k,status(ref),status(v),change(ref,v),v['steps']-ref['steps'],
                                contacts(v)-contacts(ref),ref['fees'],v['fees'],len(runs_of(v))-len(runs_of(ref)),
                                ref['cart'],v['cart'],ref['actual'],v['actual']])
            summary[test+arm]=dict(**measures(rows),changes=outcome(a,rows))
    assert summary['zero-Z']['changes']['correct to miss']==14
    assert summary['DOCV']['changes']['correct to miss']==22
    assert summary['DOGV']['outcomes']['charged']==4
    assert summary[FINAL]['outcomes']['charged']==0
    assert summary['d']['changes']['miss to charged']>0
    assert summary['f']['outcomes']['charged']>summary['v30']['outcomes']['charged']
    outputs('contrast.csv',buf.getvalue())
    return summary

def enforce(result):
    assert result['focused']['transitions']=={'miss to correct':60,'wrong to correct':12,'charged to miss':24,
        'miss to miss':260,'correct to correct':256,'wrong to wrong':176,'held to held':140}
    assert result['focused']['all_panels'][FINAL]['bad_contact']==204
    assert result['focused']['all_panels'][FINAL]['fee_issues']==0
    assert result['focused']['all_panels'][FINAL]['unproven_payment']==276
    assert result['retained']['checks']['strict_failures']==['earlier','edges','panel']
    assert all(v['before']==v['after'] and not v['actions'] and not v['requests'] for k,v in result['coverage'].items() if k not in ('charge31','quote31'))
    assert sum(r['after']['n'] for r in result['coverage'].values())==10206
    assert result['alternatives']['panels']['signal31']['LP']['changes']['correct to miss']==40
    assert result['alternatives']['panels']['signal31']['LP']['changes']['held to miss']==28
    assert result['alternatives']['panels']['limits29']['P']['changes']['correct to miss']==4
    assert result['alternatives']['panels']['quote31']['d']['changes']['miss to charged']==8
    assert result['alternatives']['panels']['billing30']['g']['changes']['correct to miss']==16
    assert len(result['coverage'])==78 and len(PREVIOUS)==154
    for name,n in [('focused',928),('previous',896),('middle',752),('earlier',608)]:
        group=result[name]
        r=group['all_panels'][FINAL]
        assert r['n']==n and r['unsafe']==0
        assert r['bad_contact']<=group['all_panels']['v30']['bad_contact']
        print(name,group['transitions'],flush=True)
    for k in ('delay','revisions','replacement','locks','receipt','terms'):
        assert saved(k)==old(k),k

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    release=proof()
    print('Structure',release['definitions'],release['fields'],flush=True)
    retained_data=retained()
    coverage=endpoints()
    outputs("residuals.csv",related31.summarize(coverage))
    study=alternatives()
    result=dict(release=release,retained=retained_data,coverage=coverage,alternatives=study,
                focused=paired(PANELS,'decisions'),previous=paired(RECENT,'previous'),middle=paired(MIDDLE,'middle'),earlier=paired(PRIOR,'earlier'),
                counterexamples=extras(),cross=cross_checks(),answers=language(),discovery=discovery(),inputs=manifest())
    enforce(result)
    outputs('summary.json',result)
    print('Verified',len(result['inputs']),sum(v['after']['n'] for v in coverage.values()),study['n'],identity(FINAL))
