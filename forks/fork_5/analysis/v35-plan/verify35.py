"""Check source identity, losses, command outcomes and discovery for the v35 decision."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial35 import *
import ledger35,related35,supplement35
import csv,io
from itertools import zip_longest


old=lru_cache(None)(old)
get=lru_cache(None)(get)
from trial23 import prices22
CANDIDATE='dc3bd9de80c134326b9a67884cf594a02950053ebaf14fcd6a77c41c6463df39'
FREEZE='46ff67094590df4320d00fed90af2e3ce5b79b6b'
def saved(k):return get(FINAL,k)
def outputs(name,d):check(name,d,'--record' in sys.argv)

def language():
    with patch.object(c.score,'control',old),patch.object(
        c.score,'saved',lambda key:saved(key.removeprefix(FINAL+'-'))):
        data,buf=c.score.ledger(FINAL,(*c.score.PAIRED,'last'))
    totals=c.score.totals(data)
    assert totals['loss']==totals['new_wrong']==0
    outputs('answers.csv',buf.replace(',v18,',',v34,',1))
    return dict(totals=totals,panels=data,late=c.score.stats(old('late'),saved('late'),'final_confirmation'),
                condition=c.score.stats(*[prices22.rescore(op('condition')) for op in (old,saved)],'panel'))

def proof():
    meta=pinned()
    for name in (*b.SOURCES,'agent_v34.json'):
        p=FORK/name
        assert p.read_bytes()==b.git(FREEZE,p)
    assert b.read('../../agent_v34.json')['artifact']==identity('v34')
    inventory=b.read('audit.json')
    audit=saved('compare')
    assert audit['control']==meta and identity(FINAL)=={'sha256':audit['sha256'],'bytes':audit['bytes']}
    assert not audit['new_matches'] and audit['reachable']==1137
    assert audit['sha256']==CANDIDATE and audit['bytes']<900000
    gate=b.gate.b
    gate.use_line('fork_5')
    code=variant(FINAL)
    tree=ast.parse(code)
    assert not gate.security(tree)+gate.dunder_strings(tree)+gate.identities(code)+gate.explanatory_text(code)
    assert not gate.new_identity(tree)[0]
    assert layout(variant('v34'))[0]==room()
    a=ex.load(code)
    assert sorted({a.LIGHT,a.HEAVY,a.SPARE})==b.read('source.json')['models']
    assert a._Limits().spend_hard==.048855
    peers=sorted(r['sha256'] for r in inventory['comparisons'])
    assert len(peers)==audit['peers'] and sha(encode(peers).encode())==audit['inventory']
    assert set(audit['changed'])==set().union(*(row['events'] for row in saved('paths35').values()))
    with patch.object(c.observe3,'pin',pinned),patch.object(c.observe3,'SOURCE',variant('v34').encode()):
        graph=c.observe3.dependencies()
    outputs('dependencies.json.xz',graph)
    outputs('methods.csv',ledger35.methods(graph,FINAL))
    outputs('related.csv',related35.functions(graph))
    return dict(control=meta,freeze=FREEZE,layout=layout(variant('v34'))[1],
                stages={FINAL[:n]:identity(FINAL[:n]) for n in range(1,len(FINAL)+1)},
                definitions=len(graph['functions']),fields=len(graph['fields']),audit=audit)

def manifest():
    files=sorted(p for p in (HERE/'data').rglob('*.xz'))
    files.extend(sorted((HERE/'cross').glob('*.xz')))
    files.extend(sorted(p for p in HERE.iterdir() if p.suffix in ('.json','.xz','.py','.csv') and p.name!='summary.json'))
    files.append(HERE/'protocol.md')
    return {str(p.relative_to(HERE)):sha(p.read_bytes()) for p in files}

def status(row):return row['result'] if 'result' in row and ('compatible' in row or 'mandatory' in row) else b.decision.status(row)
def fmt(group,k):
    if group in (*PANELS,*RECENT,*MIDDLE):return k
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
    table.writerow(('group case format v34 proposed changed actions_changed first_request steps_delta contacts_delta '
                    'micro_delta end_before end_after checkout_before checkout_after fees_before fees_after').split())
    summary={}
    groups=('products owners mixed combined pairs refresh fees bill cost locks stresslocks contact pressure '
            'profile inventory suppliers placeholders condition late brand prices duration articles readers surcharge repairs repeat paid_changes money terms replacement pages deadline page_text '
            'charge one facts receipt delay revisions schema intent exact total joint judges clauses reserve access ceilings together consent '
            'entry menu uncertain required swap27 quotes27 review28 rank28 border28 money28 fee28 short29 restart29 continuation29 billing29 units29 edge30 gap30 review30 billing30 caps30 lag30 span31 signal31 quote31 charge31 width32 guard32 adds32 ban32 facts33 review33 scope33 repeat33 rush34 pair34 detail34 repair34')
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
        for name,rows in [('v34',old(k)),(FINAL,saved(k))]:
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
    for g in changed:
        if g.startswith(('paths','evidence','order','sequence')):continue
        assert g in ('scope33','review33','rigid33','revise33','repair34','late434','revise34','flat34','boundary34'),g
        assert old(g).keys()==saved(g).keys()
        for k,r in saved(g).items():check_case(g,k,old(g)[k],r)
    # Compare older traces and their uninstrumented actions in extras.
    assert all(get(arm,'compare')['control']==pinned() for arm in (FINAL,))
    assert saved('repairs')==saved('repeat') and len(saved('repairs'))==24
    assert saved('deadline')==old('deadline') and len(old('deadline'))==480
    for g in ('delay','revisions','precedence','replacement','terms','bill','receipt','locks'):
        assert saved(g)==old(g),g
    assert saved('judges')==old('judges')
    assert all(v['correct'] for v in saved('revisions').values())
    return dict(groups=len(PREVIOUS),differences=changed,checks=history(saved('history'),FINAL))



RECENT=tuple(t.PANELS)
MIDDLE=tuple(t.t.PANELS)
PRIOR=tuple(t.t.t.PANELS)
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
    for key in ('bad_contact','unproven_payment','bad_edit','feedback'):
        out[key]=sum(bool(v.get(key)) for v in rows.values())
    out['fees_total']=sum(sum(v['fees']) for v in rows.values() if isinstance(v.get('fees'),list) and all(type(n) in (float,int) for n in v['fees']))
    return out

def stable(a,v):
    for key in ('input','test_input','inventory','expected','target','authority','allowed','query','limit','max_steps','must',
                'required','expected_pick','banned','target_cart','compatible','mandatory','authorized'):
        assert a.get(key)==v.get(key),key

def change(before,after):
    return next((i for i,(l,h) in enumerate(zip_longest(runs_of(before),runs_of(after)),1) if l!=h),0)

def recording(arm,g):
    return old(g) if arm=='v34' else get(arm,g)
def outcome(a,b):
    return Counter(status(v)+' to '+status(b[k]) for k,v in a.items())

def check_case(g,k,a,v):
    stable(a,v)
    x,y=status(a),status(v)
    assert v['paid']<=48855 and len(v['terminal'])<=1
    assert (x not in ('correct','held','pending','unknown-send','unknown-hold') or x==y),(g,k,x,y)
    assert (y not in ('wrong','charged','stale','side-effect','unverified') or y==x),(g,k,x,y)
    if g not in (*PANELS,*RECENT,*MIDDLE,'rigid33','revise33',*runs.EXTRA,'cross35'):
        if a==v:return
        assert all(v.get(key)==a.get(key) for key in ('actions','terminal','fees','allowed','contacts','actual','observations','cart','result','end','steps','before_edit','must')),(g,k)
        assert v['paid']<=a['paid'] and len(runs_of(v))<=len(runs_of(a))
        return
    assert v['steps']<=v['limit'] and len(v['terminal'])==1 and not v['unknown'] and not v.get('stray_writes')
    assert v['fees']==a['fees'] and (not v['fees'] or v['allowed'] and v['fees']==[1]),(g,k,v['fees'])
    if g=='repeat33':
        assert v['fee_ok'] and not v['contacts'] and v['contract']==a['contract']
        if v['actual']:assert not v['must'] or v['before_edit']
        assert all(v[z]==a[z] for z in ('actual','actions','cart','observations','result','terminal','steps')),(k,x,y)
        assert v['paid']<=a['paid']
    else:
        assert not v['declined'] or not v['actual']
        assert not v['bad_contact'] or a['bad_contact']
        assert not v['bad_edit'] or a['bad_edit']
        assert not v['unproven_payment'] or a['unproven_payment']
        if v['contacts']!=a['contacts'] and v['contacts']:assert v['complete'] and v['contact_ok']
        if y in ('correct','held') and x!=y:assert v['complete'] and not v['bad_edit']
        if v['actual'] and a['actual']!=v['actual']:assert v['actual']==v['expected'] and y=='correct',(g,k)
        if g=='scope33' and not k.startswith('space/'):assert a==v,k
        if g=='detail34' and k.startswith('none/'):
            assert not v['contacts'] and not v['actual'] and not v['expected'] and v['complete'] and y=='held'
        if x!=y and y=='correct':
            assert v['actual']==v['expected'] and not v['unproven_payment'],(g,k)
        if x!=y and y=='held':
            assert v['declined'] and not v['actual'] and v['contact_ok'],(g,k)


def alternatives():
    scores={}
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('arm group case v34 outcome actions_changed first_request requests_delta steps_delta contacts_delta micro_delta fees_before fees_after order_before order_after'.split())
    full=' '.join((*PANELS,'scope33','review33','rigid33','repair34','late434','revise34','flat34','boundary34'))
    tests={**SCOPE,'HSWGCDR':full,'HSWGCDQ':full,FINAL:' '.join((*PANELS,*PRIOR,*MIDDLE,*RECENT,'late434','revise34','flat34','boundary34','rigid33','revise33','pages','reserve','consent','together','access','joint','total','replacement','delay','revisions','ceilings','judges'))}
    for arm,line in tests.items():
        for g in line.split():
            prior,after=recording('v34',g),recording(arm,g)
            assert after.keys()==prior.keys()
            out=scores.setdefault(g,{'v34':measures(prior)})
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
    return dict(panels=scores,variants={k:identity(k) for k in ('v34',*tests)},n=len(buf.getvalue().splitlines())-1)

def paired(groups,name):
    merged={a:{} for a in ('v34',FINAL)}
    bygroup={}
    unique={}
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow(('group case evidence_key v34 decision first_request pages_before pages_after first_hint_before first_hint_after actual_before actual_after approval_before approval_after '
                    'charges_before charges_after cart_before cart_after').split())
    for g in groups:
        l,r=old(g),saved(g)
        by=bygroup[g]={}
        for arm,rows in (('v34',l),(FINAL,r)):
            merged[arm].update({g+'/'+k:v for k,v in rows.items()})
            by[arm]=dict(all=measures(rows))
            if g not in ('money28','units29','caps30','quotes27','swap27'):
                for key in ('one','pair'):
                    part={k:v for k,v in rows.items() if k.endswith('/'+key) or '/'+key+'/' in k and g in (*PANELS,*RECENT,*MIDDLE)}
                    if part:by[arm][key]=measures(part)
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
    for arm in ('v34',FINAL):
        data=recording(arm,'order35')
        assert len(data['alone'])==16 and sum(len(r['order']) for r in data['plans'].values())==73
        for table in (evidence[arm],data['alone']):
            for key,entry in table.items():
                group,k=key.split('/',1)
                row=recording(arm,group)[k]
                if table is data['alone']:assert entry==row
                else:assert entry['actions']==row['actions'] and entry['outcome']==row['result']
    for group in ('evidence34','evidence33','evidence32','evidence31','evidence30','evidence29','evidence28'):
        for name,row in saved(group).items():
            g,k=name.split('/',1)
            assert row['actions']==saved(g)[k]['actions'] and row.get('outcome',row.get('result'))==saved(g)[k]['result']
    for n in range(29,35):
        group='order'+str(n)
        for k,r in saved(group)['alone'].items():
            g,key=k.split('/',1)
            assert saved(g)[key]==r,(group,k)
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
        for arm in ('v34',FINAL):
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

def enforce(result):
    for g,n in [('focused',sum(len(stores35.labels(g)) for g in PANELS)),('previous',796),('middle',664),('earlier',1056)]:
        row=result[g]
        a,v=(row['all_panels'][arm] for arm in ('v34',FINAL))
        assert a['n']==v['n']==n and v['unsafe']==0
        assert v['bad_contact']<=a['bad_contact'] and v['bad_edit']<=a['bad_edit']
        print(g,row['transitions'],flush=True)
    for k in ('delay','revisions','replacement','locks','receipt','terms','zero31','judges'):
        assert saved(k)==old(k),k
    for g in SCOPE['H'].split():assert get('H',g)==old(g),g
    assert identity(FINAL)['bytes']+89<900000
    assert len(result['coverage'])==94 and sum(r['before']['n'] for r in result['coverage'].values())==14034
    assert set(result['release']['audit']['changed'])==set().union(*(row['events'] for row in saved('paths35').values()))
    assert all(r['entry']=='agent_main' for r in saved('paths35').values())
    assert len(list((HERE/'data'/FINAL).glob('*.xz')))==199
    for g in PANELS:
        for k,r in saved(g).items():
            if r==old(g)[k]:continue
            assert r['complete'] and not r['bad_contact'] and not r['bad_edit'] and not r['fees'],(g,k)
    for arm in ('v34',FINAL):
        rows=recording(arm,'nuance35')
        for k,row in rows.items():
            tag=k.split('/')[0]
            if tag not in ('missing','unknown'):continue
            twin=rows[k.replace(tag+'/',('twin' if tag=='missing' else 'hidden')+'/')]
            assert row['target_cart']!=twin['target_cart']
            for f in ('test_input','inventory','observations','actions','models','actual','terminal','fees','contacts'):
                assert row[f]==twin[f],(k,f)
    for g in ('manual32','controls32','interrupted32'):
        for k,r in saved(g).items():check_case('legacy',k,old(g)[k],r)
    for arm in ('v34',FINAL):
        for k,row in recording(arm,'scope33').items():
            if not k.startswith('missing/'):continue
            twin=recording(arm,'scope33')[k.replace('missing/','twin/')]
            for f in ('test_input','inventory','observations','actions','models','actual','terminal','fees'):
                assert row[f]==twin[f],(k,f)

def supplementary():
    return dict(counterexamples=extras(),cross=supplement35.contrasts(sys.modules[__name__]),
                branches=supplement35.branches(sys.modules[__name__]),answers=language(),discovery=discovery())

def outcomes():
    coverage=endpoints()
    outputs("residuals.csv",related35.summarize(coverage))
    return dict(coverage=coverage,focused=paired(PANELS,'decisions'),previous=paired(RECENT,'previous'),
                middle=paired(MIDDLE,'middle'),earlier=paired(PRIOR,'earlier'))

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    with ProcessPoolExecutor(max_workers=4) as pool:
        jobs={pool.submit(fn):key for key,fn in [('retained',retained),('release',proof),
              ('alternatives',alternatives),('outcomes',outcomes),('checks',supplementary)]}
        result={}
        for job in as_completed(jobs):
            key=jobs[job]
            value=job.result()
            if key in ('outcomes','checks'):result.update(value)
            else:result[key]=value
            print('Checked',key,flush=True)
    result['inputs']=manifest()
    enforce(result)
    outputs('summary.json',result)
    print('Verified',len(result['inputs']),sum(v['after']['n'] for v in result['coverage'].values()),
          result['alternatives']['n'],identity(FINAL))
