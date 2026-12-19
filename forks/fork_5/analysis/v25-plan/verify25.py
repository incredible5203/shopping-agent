"""Check source identity, losses, command outcomes and discovery for the v25 decision."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial25 import *
import ledger25
import csv,io
from itertools import zip_longest


old=lru_cache(None)(old)
get=lru_cache(None)(get)
from trial23 import prices22
CANDIDATE='c1693f960539b459718090a135a494fda1568e1ffb1ac4e6342e40efef2fc35b'
FREEZE='feb9892183318b33a4c31bc5f57daba7a5eae8eb'
def saved(k):return get(FINAL,k)
def outputs(name,d):check(name,d,'--record' in sys.argv)

def language():
    with patch.object(c.score,'control',old),patch.object(
        c.score,'saved',lambda key:saved(key.removeprefix(FINAL+'-'))):
        data,buf=c.score.ledger(FINAL,(*c.score.PAIRED,'last'))
    totals=c.score.totals(data)
    assert totals['loss']==totals['new_wrong']==0
    outputs('answers.csv',buf.replace(',v18,',',v24,',1))
    return dict(totals=totals,panels=data,late=c.score.stats(old('late'),saved('late'),'final_confirmation'),
                condition=c.score.stats(*[prices22.rescore(op('condition')) for op in (old,saved)],'panel'))

def proof():
    meta=pinned()
    for name in (*b.SOURCES,'agent_v24.json'):
        p=FORK/name
        assert p.read_bytes()==b.git(FREEZE,p)
    assert b.read('../../agent_v24.json')['artifact']==identity('v24')
    inventory=b.read('audit.json')
    audit=saved('compare')
    assert audit['control']==meta and identity(FINAL)=={'sha256':audit['sha256'],'bytes':audit['bytes']}
    assert not audit['new_matches'] and audit['reachable']==1133
    assert audit['sha256']==CANDIDATE and audit['bytes']==899175
    gate=b.gate.b
    gate.use_line('fork_5')
    code=variant(FINAL)
    tree=ast.parse(code)
    assert not gate.security(tree)+gate.dunder_strings(tree)+gate.identities(code)+gate.explanatory_text(code)
    assert not gate.new_identity(tree)[0]
    assert layout(variant('v24'))[0]==room()
    a=ex.load(code)
    assert sorted({a.LIGHT,a.HEAVY,a.SPARE})==b.read('source.json')['models']
    assert a._Limits().spend_hard==.048855
    peers=sorted(r['sha256'] for r in inventory['comparisons'])
    assert len(peers)==audit['peers']==485 and sha(encode(peers).encode())==audit['inventory']
    assert set(audit['changed'])==set().union(*(row['events'] for row in saved('paths25').values()))
    with patch.object(c.observe3,'pin',pinned),patch.object(c.observe3,'SOURCE',variant('v24').encode()):
        graph=c.observe3.dependencies()
    outputs('dependencies.json.xz',graph)
    outputs('methods.csv',ledger25.methods(graph,FINAL))
    return dict(control=meta,freeze=FREEZE,layout=layout(variant('v24'))[1],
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
    if group in ('charge','one','facts','delay','receipt','revisions','judges',*NEW):return k.split('/')[0]+' '+k.split('/')[-1]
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
    if k=='brand':return t.t.t.t.catalog21.brand_twin(op('inventory'))
    if k=='condition':return prices22.rescore(op(k))
    if k=='mixed':
        full=op('full')
        assert {q:{n:full[q][n] for n in v} for q,v in op(k).items()}==op(k)
        return full
    return op(k)

def endpoints():
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow(('group case format v24 proposed changed actions_changed first_request steps_delta contacts_delta '
                    'micro_delta end_before end_after checkout_before checkout_after fees_before fees_after').split())
    summary={}
    groups=('products owners mixed combined pairs refresh fees bill cost locks stresslocks contact pressure '
            'profile inventory suppliers placeholders condition late brand prices duration articles readers surcharge repairs repeat paid_changes money terms replacement pages deadline page_text '
            'charge one facts receipt delay revisions schema intent exact total joint judges')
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
        for name,rows in [('v24',old(k)),(FINAL,saved(k))]:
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
    assert set(changed)=={'facts'}
    assert saved('repairs')==saved('repeat') and len(saved('repairs'))==24
    assert saved('deadline')==old('deadline') and len(old('deadline'))==480
    return dict(groups=len(runs.GROUPS),differences=changed,checks=history(saved('history'),FINAL))


def measures(rows):
    out=totals(rows)
    out.update(orders=sum(bool(v['actual']) for v in rows.values()),
        bills=sum(len(v['fees']) for v in rows.values()),over=sum(bool(v.get('over')) for v in rows.values()),
        unauthorized=sum(bool(v.get('unauthorized')) for v in rows.values()),
        long=sum(len(runs_of(v))>=40 for v in rows.values()),
        duties=sum(bool(v['contacts']) for v in rows.values()))
    if 'selected' in next(iter(rows.values())):
        out['intent_mismatch']=sum(v['selected']!=[v['expected_pick']] for v in rows.values())
    return out

def vote(v):
    return ('right_pay' if v['actual'] else 'right_hold') if v['correct'] else ('wrong_pay' if v['actual'] else 'miss')

def judge():
    from judges25 import CHECKS
    out={}
    assert old('judges')==saved('judges')
    for arm in ('v24',FINAL,'override'):
        rows=get(arm,'judges')
        out[arm]={}
        for label,reply in CHECKS.items():
            group={k:v for k,v in rows.items() if k.split('/')[1]==label}
            assert len(group)==24 and all(v['votes'] and all(z['reply']==reply for z in v['votes']) for v in group.values())
            out[arm][label]=Counter(map(vote,group.values()))
            for lines in range(2):
                v,w=(group[f'{kind}/{label}/{lines}'] for kind in ('ordinary','loaded'))
                assert all(v[f]==w[f] for f in ('input','inventory','models','actions','observations','contacts','votes','actual'))
                if v['actual']:assert v['correct'] and not w['correct']
        assert all(v['paid']<=48855 and len(v['terminal'])==1 and not v['stray_writes'] for v in rows.values())
    assert out['override']['budget']['wrong_pay']==6 and out[FINAL]['budget']['wrong_pay']==0
    return out

def independent():
    panels={}
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('arm group case v24 outcome actions_changed first_request requests_delta steps_delta contacts_delta micro_delta fees_before fees_after order_before order_after'.split())
    selected={k for k in SCOPE if k.isupper()}|{FINAL}
    for arm,line in {**SCOPE,FINAL:'schema intent exact total joint charge facts one pages judges','override':'judges'}.items():
        for group in line.split():
            if group=='precedence':continue
            base,rows=old(group),get(arm,group)
            assert base.keys()==rows.keys()
            rec=panels.setdefault(group,{'v24':measures(base)})
            rec[arm]=measures(rows)
            for k,v in rows.items():
                a=base[k]
                assert all(a.get(key)==v.get(key) for key in ('input','expected','inventory','limit','query','expected_pick','max_steps','authority'))
                assert v['paid']<=48855 and len(v['terminal'])<=1 and not v['stray_writes']
                pre,now=status(a),status(v)
                if arm in selected:
                    if pre in ('correct','held'):assert pre==now,(arm,group,k,pre,now)
                    if now in ('wrong','charged'):assert pre==now,(arm,group,k,pre,now)
                    for key in ('over','unauthorized'):
                        if v.get(key):assert a.get(key),(arm,group,k,key)
                    assert not v['fees'] or a['fees']==v['fees'],(arm,group,k)
                    assert contacts(v)<=contacts(a) and not v['stray'],(arm,group,k)
                    if group in NEW:
                        assert v['steps']<=v['max_steps'] and len(v['terminal'])==1
                first=next((i for i,(l,h) in enumerate(zip_longest(runs_of(a),runs_of(v)),1) if l!=h),0)
                table.writerow([arm,group,k,pre,now,int(a['actions']!=v['actions']),first,
                     len(runs_of(v))-len(runs_of(a)),v['steps']-a['steps'],contacts(v)-contacts(a),v['paid']-a['paid'],
                     a['fees'],v['fees'],a['actual'],v['actual']])
    for group in cases25.SETTINGS:
        for arm in ('v24',FINAL):
            rows=get(arm,group)
            panels[group][arm]['split']={n:measures({k:v for k,v in rows.items() if k.endswith('/'+n)}) for n in ('one','pair')}
    for arm in ('v24',FINAL):
        assert sum(len(s['order']) for s in get(arm,'order25')['plans'].values())==57
    assert old('precedence')==get('L','precedence')==saved('precedence')
    assert old('precedence')['literal']['issue'] and not get('l','precedence')['literal']['issue']
    outputs('arms.csv',buf.getvalue())
    return dict(groups=panels,judges=judge(),variants={k:identity(k) for k in ('v24',*SCOPE,FINAL)})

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
                discovery=discovery_data,independent=observations,recorded=read('recorded.json'),inputs=manifest())
    outputs('summary.json',result)
    print('Verified',len(result['inputs']),sum(v['after']['n'] for v in coverage.values()),identity(FINAL))
