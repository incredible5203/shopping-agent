"""Check source identity, losses, command outcomes and discovery for the v24 decision."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial24 import *
import ledger24
import csv,io
from itertools import zip_longest


old=lru_cache(None)(old)
get=lru_cache(None)(get)
from trial23 import prices22
CANDIDATE='dab53c82bb0bc1b85046f91be18ff0f5a9e5b06febfa16a4dc1c93d3f1bf823e'
FREEZE='b65ddc9c5ea061466c366876ec56b993b36acac2'
def saved(k):return get(FINAL,k)
def outputs(name,d):check(name,d,'--record' in sys.argv)

def language():
    with patch.object(c.score,'control',old),patch.object(
        c.score,'saved',lambda key:saved(key.removeprefix(FINAL+'-'))):
        data,buf=c.score.ledger(FINAL,(*c.score.PAIRED,'last'))
    totals=c.score.totals(data)
    assert totals['loss']==totals['new_wrong']==0
    outputs('answers.csv',buf.replace(',v18,',',v23,',1))
    return dict(totals=totals,panels=data,late=c.score.stats(old('late'),saved('late'),'final_confirmation'),
                condition=c.score.stats(*[prices22.rescore(op('condition')) for op in (old,saved)],'panel'))

def proof():
    meta=pinned()
    for name in (*b.SOURCES,'agent_v23.json'):
        p=FORK/name
        assert p.read_bytes()==b.git(FREEZE,p)
    assert b.read('../../agent_v23.json')['artifact']==identity('v23')
    inventory=b.read('audit.json')
    audit=saved('compare')
    assert audit['control']==meta and identity(FINAL)=={'sha256':audit['sha256'],'bytes':audit['bytes']}
    assert not audit['new_matches'] and audit['reachable']==1133
    assert audit['sha256']==CANDIDATE and audit['bytes']==898463
    gate=b.gate.b
    gate.use_line('fork_5')
    code=variant(FINAL)
    tree=ast.parse(code)
    assert not gate.security(tree)+gate.dunder_strings(tree)+gate.identities(code)+gate.explanatory_text(code)
    assert not gate.new_identity(tree)[0]
    assert layout(variant('v23'))[0]==room()
    a=ex.load(code)
    assert sorted({a.LIGHT,a.HEAVY,a.SPARE})==b.read('source.json')['models']
    assert a._Limits().spend_hard==.048855
    peers=sorted(r['sha256'] for r in inventory['comparisons'])
    assert len(peers)==audit['peers']==483 and sha(encode(peers).encode())==audit['inventory']
    assert set(audit['changed'])==set().union(*(row['events'] for row in saved('paths24').values()))
    with patch.object(c.observe3,'pin',pinned),patch.object(c.observe3,'SOURCE',variant('v23').encode()):
        graph=c.observe3.dependencies()
    outputs('dependencies.json.xz',graph)
    outputs('methods.csv',ledger24.methods(graph,FINAL))
    return dict(control=meta,freeze=FREEZE,layout=layout(variant('v23'))[1],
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
    if group=='terms':return '/'.join(k.split('/')[:3])
    if group=='pages':return '/'.join(k.split('/')[1:3])
    if group in ('money','paid_changes'):return k.rsplit('/',1)[0]
    if group=='replacement':return k
    if group in NEW or group=='revisions':return k.split('/')[0]+' '+k.split('/')[-1]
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
    if k=='brand':return t.t.t.catalog21.brand_twin(op('inventory'))
    if k=='condition':return prices22.rescore(op(k))
    if k=='mixed':
        full=op('full')
        assert {q:{n:full[q][n] for n in v} for q,v in op(k).items()}==op(k)
        return full
    return op(k)

def endpoints():
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow(('group case format v23 proposed changed actions_changed first_request steps_delta contacts_delta '
                    'micro_delta end_before end_after checkout_before checkout_after fees_before fees_after').split())
    summary={}
    groups=('products owners mixed combined pairs refresh fees bill cost locks stresslocks contact pressure '
            'profile inventory suppliers placeholders condition late brand prices duration articles readers surcharge repairs repeat paid_changes money terms replacement pages deadline page_text '
            'charge one facts receipt delay revisions')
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
        for name,rows in [('v23',old(k)),(FINAL,saved(k))]:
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
    assert set(changed)=={'pages','replacement'}
    assert saved('repairs')==saved('repeat') and len(saved('repairs'))==24
    assert saved('deadline')==old('deadline') and len(old('deadline'))==480
    return dict(groups=len(runs.GROUPS),differences=changed,checks=history(saved('history'),FINAL))

def measures(d):
    r=totals(d)
    if 'actual' in next(iter(d.values())):
        r.update(wrong_cart=sum(bool(v['actual']) and v['actual']!=v['expected'] for v in d.values()),
             fees=sum(len(v['fees']) for v in d.values()),fee_violations=sum(bool(v['fees']) and not v['fee_ok'] for v in d.values()),
             orders=sum(v['terminal']==['pay'] for v in d.values()),long=sum(v['requests']>=40 for v in d.values()),
             stray=sum(len(v['stray']) for v in d.values()))
    return r

def independent():
    selected=('B','O','S','R','BS','OS','BO','BOS',FINAL)
    panels={}
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('arm group case v23 outcome action_change requests_delta steps_delta contacts_delta cost_delta fees_before fees_after order_before order_after'.split())
    groups=['pages','replacement','repeat','repairs',*cases24.POP,'receipt','revisions']
    for group in groups:
        base=old(group)
        arms=['v23',*(a for a,s in SCOPE.items() if group in s.split()),FINAL]
        if group=='revisions':arms.insert(1,'K')
        panels[group]={}
        for arm in arms:
            d=base if arm=='v23' else get(arm,group)
            assert d.keys()==base.keys()
            rec=measures(d)
            rec['moves']=Counter()
            for k,v in d.items():
                prev=base[k]
                left,right=status(prev),status(v)
                if group in ('repairs','repeat'):assert v==prev
                else:assert prev['input']==v['input'] and prev.get('expected')==v.get('expected')
                assert prev.get('inventory')==v.get('inventory')
                assert len(v['terminal'])<=1 and not v.get('unknown') and v['paid']<=48855
                if arm in selected:
                    if left in ('correct','pending','held'):assert right==left,(arm,k,left,right)
                    if right in ('wrong','unverified'):assert left==right
                    assert not v.get('fees') or v['fees']==prev['fees']
                    assert not v.get('stray') and contacts(v)<=contacts(prev)
                    if v.get('actual') and v['actual']!=v['expected']:
                        assert prev['actual'] and prev['actual']!=prev['expected']
                if left!=right:rec['moves'][left+' to '+right]+=1
                if arm!='v23':
                    table.writerow([arm,group,k,left,right,int(prev['actions']!=v['actions']),v['requests']-prev['requests'],
                        v['steps']-prev['steps'],contacts(v)-contacts(prev),v['paid']-prev['paid'],
                        prev.get('fees',''),v.get('fees',''),prev.get('actual',prev.get('cart')),v.get('actual',v.get('cart'))])
            panels[group][arm]=rec
    assert get('B','charge')==saved('charge')==get('BO','charge')==get('BS','charge')
    assert get('O','facts')==saved('facts')==get('OS','facts')==get('BO','facts')
    assert get('R','receipt')==saved('receipt') and get('R','replacement')==saved('replacement')
    assert get('BOS','one')==saved('one') and get('BOS','receipt')==old('receipt')
    assert panels['charge']['r']['wrong_cart']==34 and panels['charge'][FINAL]['wrong_cart']==0
    assert panels['charge']['d']['moves']['correct to miss']==4 and panels['charge']['w']['fee_violations']==20
    assert panels['one']['s']['fee_violations']==4 and panels['receipt']['u']['moves']['correct to miss']==4
    assert panels['revisions']['K']['moves']['correct to miss']==8
    for arm in ['v23',FINAL]:
        assert len(get(arm,'order24')['alone'])==12
        assert sum(len(v['order']) for v in get(arm,'order24')['plans'].values())==57
    allowed={arm:sorted(k for k,v in get(arm,'precedence').items() if not v['issue']) for arm in ('v23','O','a','f',FINAL)}
    assert allowed[FINAL]==allowed['O']==['match','repeat']
    assert 'first' in allowed['f'] and {'last','detail','stale','declined'}<=set(allowed['a'])
    outputs('arms.csv',buf.getvalue())
    pages=cases24.p
    page_scores={}
    for arm in ('v23','B','O','S',FINAL):
        data=old('pages') if arm=='v23' else get(arm,'pages')
        page_scores[arm]=dict(all=pages.metrics(data),distinct=pages.metrics(pages.distinct_grid(data)),
                              failures=Counter(k.split('/')[1] for k,v in data.items() if pages.wrong(v)))
    assert page_scores[FINAL]['all']['wrong']==12
    for group,parts,at in [('pages',('single','pair'),2),('facts',('one','pair'),2),
                           ('one',('one','pair'),2),('charge',('one','pair'),2),
                           ('receipt',('separate','combined'),1)]:
        for arm in ('v23',FINAL):
            rows=old(group) if arm=='v23' else saved(group)
            sizes={name:measures({k:v for k,v in rows.items() if k.split('/')[at]==name}) for name in parts}
            assert sum(v['n'] for v in sizes.values())==len(rows)
            panels[group][arm]['split']=sizes
    return dict(groups=panels,precedence=allowed,pages=page_scores,variants={k:identity(k) for k in ('v23',*SCOPE,FINAL)})

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    proof_data=proof()
    print('Structure',proof_data['definitions'],proof_data['fields'],flush=True)
    observations=independent()
    checks=retained()
    coverage=endpoints()
    language_data=language()
    discovery_data=discovery()
    result=dict(release=proof_data,retained=checks,coverage=coverage,answers=language_data,
                discovery=discovery_data,independent=observations,inputs=manifest())
    outputs('summary.json',result)
    print('Verified',len(result['inputs']),sum(v['after']['n'] for v in coverage.values()),identity(FINAL))
