"""Check source identity, losses, command outcomes and discovery for the v22 decision."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trial22 import *
from ablate21 import verdict
import csv,io
from itertools import zip_longest

c=t.c
old=lru_cache(None)(old)
get=lru_cache(None)(get)
FINAL='TIFALN'
CANDIDATE='4646ee4ad7c79769d47f16b6d9abc10c41b0964061fde8ba670b6addc76e767d'
FREEZE='d43af18011ac4e83338aa1c5d6d21d427b4d8e3d'
def saved(k):return get(FINAL,k)
def outputs(name,d):check(name,d,'--record' in sys.argv)

def language():
    with patch.object(c.score,'control',old),patch.object(
        c.score,'saved',lambda key:saved(key.removeprefix(FINAL+'-'))):
        data,buf=c.score.ledger(FINAL,(*c.score.PAIRED,'last'))
    totals=c.score.totals(data)
    assert totals['loss']==totals['new_wrong']==0
    outputs('answers.csv',buf.replace(',v18,',',v21,',1))
    return dict(totals=totals,panels=data,late=c.score.stats(old('late'),saved('late'),'final_confirmation'),
                condition=c.score.stats(*[prices22.rescore(op('condition')) for op in (old,saved)],'panel'))

def proof():
    meta=pinned()
    for name in (*b.SOURCES,'agent_v21.json'):
        p=FORK/name
        assert p.read_bytes()==b.git(FREEZE,p)
    assert b.read('../../agent_v21.json')['artifact']==identity('v21')
    inventory=b.read('audit.json')
    audit=saved('compare')
    assert audit['control']==meta and identity(FINAL)=={'sha256':audit['sha256'],'bytes':audit['bytes']}
    assert not audit['new_matches'] and audit['reachable']==1132
    assert audit['sha256']==CANDIDATE and audit['bytes']==898340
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
    assert len(peers)==audit['peers']==479 and sha(encode(peers).encode())==audit['inventory']
    assert set(audit['changed'])==set().union(*(row['events'] for row in saved('witness').values()))
    checks=history(saved('history'),FINAL)
    with patch.object(c.observe3,'pin',pinned),patch.object(c.observe3,'SOURCE',variant('v21').encode()):
        graph=c.observe3.dependencies()
    outputs('dependencies.json.xz',graph)
    return dict(control=meta,freeze=FREEZE,history=checks,signatures=signatures(variant('TIFAL'))[1],layout=layout(variant('v21'))[1],
                stages={FINAL[:n]:identity(FINAL[:n]) for n in range(1,len(FINAL)+1)},
                definitions=len(graph['functions']),fields=len(graph['fields']),audit=audit)

def manifest():
    files=sorted(p for p in (HERE/'data').rglob('*.xz'))
    files.extend(sorted(p for p in HERE.iterdir() if p.suffix in ('.json','.xz','.py','.csv') and p.name!='summary.json'))
    return {str(p.relative_to(HERE)):sha(p.read_bytes()) for p in files}

def status(row):return b.decision.status(row)
def fmt(group,k):
    if group in ('readers','surcharge','articles','duration','repairs','repeat'):return '/'.join(k.split('/')[:2])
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
        r.update(orders=Counter(v['checkout'] for v in d.values()),fees=Counter(v['fees'] for v in d.values()))
    return r

def panel(op,k):
    if k=='brand':return t.catalog21.brand_twin(op('inventory'))
    if k=='condition':return prices22.rescore(op(k))
    if k=='mixed':
        full=op('full')
        assert {q:{n:full[q][n] for n in v} for q,v in op(k).items()}==op(k)
        return full
    return op(k)

def endpoints():
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow(('group case format v21 proposed changed actions_changed first_request steps_delta contacts_delta '
                    'micro_delta end_before end_after checkout_before checkout_after fees_before fees_after').split())
    summary={}
    groups=('products owners mixed combined pairs refresh fees bill cost locks stresslocks contact pressure '
            'profile inventory suppliers placeholders condition late brand prices duration articles readers surcharge repairs repeat')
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
            if now in ('unverified','wrong','failed','unsupported','charged','hidden','consent','side-effect'):
                overlap=prev=='charged' and now=='wrong' and prior.get('checkout')=='wrong'
                assert (prev==now or overlap) and r.get('terminal')==prior.get('terminal'),(group,k,move)
            assert prior.get('target')==r.get('target') and prior.get('expected')==r.get('expected')
            if r.get('target')=='leave' and r.get('terminal')==['pay']:assert prior['terminal']==['pay']
            if 'checkout' in r:
                if r['checkout']=='wrong':assert prior['checkout']=='wrong'
                if prior['checkout']=='correct' and r['checkout']!='correct':
                    assert prev=='charged' and now=='miss' and prior['fees'] and not r['fees']
                assert not r['fees'] or prior['fees']==r['fees']
            table.writerow([group,k,mode,prev,now,int(prior!=r),int(actions),first,
                         r.get('steps',0)-prior.get('steps',0),contacts(r)-contacts(prior),r.get('paid',0)-prior.get('paid',0),
                         prior.get('end',''),r.get('end',''),prior.get('checkout',''),r.get('checkout',''),prior.get('fees',''),r.get('fees','')])
        print(group,rec['transitions'],rec['different'],rec['requests'],flush=True)
    outputs('coverage.csv',buf.getvalue())
    return summary

def discovery():
    standalone=read('shelves22.json.xz')
    summary=read('shelves22.json')['arms']
    assert identity('T')['sha256']==summary['retain']['sha256']
    for k,j in [('discover','fresh'),('overlap','overlap'),('revision','revisions'),('evolve','evolution'),
                ('profile','profile'),('inventory','catalogue')]:
        assert standalone['v21'][j]==old(k) and standalone['retain'][j]==saved(k),k
    assert all(v['clarified']['correct'] and v['initial']['correct'] for v in saved('revision').values())
    assert summary['stale']['revisions']['clarified']==0
    buf=io.StringIO()
    table=csv.writer(buf,lineterminator='\n')
    table.writerow('test item_phase_metric eligible before after retained_before retained_after prior proposed'.split())
    result={}
    for k in ('discover','overlap'):
        base=shelves22.ground(old(k))
        result[k]={}
        for name,rows in [('v21',old(k)),('SIFAR',get('SIFAR',k)),(FINAL,saved(k))]:
            evaluated=shelves22.ground(rows)
            scores=shelves22.latent(base,evaluated)
            result[k][name]=scores
            if name!=FINAL:continue
            assert not any(v['loss'] or v['dropped'] for v in scores.values())
            for q,v in evaluated.items():
                a=base[q]
                table.writerow([k,q,' '.join(a['eligible']),' '.join(a['picks']),' '.join(v['picks']),
                    ' '.join(a['retained']),' '.join(v['retained']),int(a['correct']),int(v['correct'])])
    assert result['overlap']['SIFAR']['hits']['loss']==24
    assert result['overlap']['SIFAR']['rank']['loss']==12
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
    items=read('items22.json.xz')
    assert items['candidate']==identity('I')
    for name,g in [('mixed','mixed'),('products','products'),('owners','owners'),('fresh','articles')]:
        for op,side in [(old,'control'),(saved,'candidate')]:
            assert items['episodes'][name][side]==sha(encode(panel(op,g)).encode()),(name,side)
    trials=read('reader22.json.xz')
    report=read('reader22.json')
    assert report['identity']['waived']['sha256']==identity('F')['sha256']
    for name,group in [('fresh','readers'),('boundary','surcharge'),*((g,g) for g in reader22.PANELS)]:
        assert trials['v21'][name]==old(group) and trials['waived'][name]==saved(group),name
    assert len(report['plain_driver']['previously_charged_lost_orders'])==18
    assert len(report['twins'])==24 and len(report['arms']['wide']['boundary']['new_charges'])==36
    for name,group,selected,letter in [('prices','prices','same','A'),('reserve','duration','simple','L')]:
        data=read(name+'22.json.xz')
        assert data['v21']==old(group) and data[selected]==saved(group),group
        assert identity(letter)['sha256']==read(name+'22.json')[selected]['sha256']
    assert len(read('reserve22.json')['impatient']['fresh']['loss'])==12
    assert len(read('prices22.json')['digits']['fresh']['loss'])==4
    assert len(read('items22.json.xz')['arms']['literal']['dropped'])==16
    assert read('prices22.json.xz')['condition-same']==saved('condition')
    assert read('notice.json')[FINAL]==read('notice.json')['TIFAL']==read('notice.json')['v21']
    assert get('TIFAL','history')['independent']==dict(file='lab3.py',fn='load',line=17,reason='',unmatched=True)
    for k in (*schedule(),'repeat','repairs','surcharge','overlap','witness','full'):
        if k not in ('compare','history'):assert get('TIFAL',k)==saved(k),k
    assert len(saved('history')['independent'])==34
    assert old('repeat')==saved('repeat') and len(old('repeat'))==24
    for key,v in get('two','repeat').items():
        assert old('repeat')[key]['result']=='correct' and v['result']==('miss' if key.endswith('/3') else 'correct')
    for arm in ('TIFAR','SIFAR'):
        assert get(arm,'history')['tail']['reason']=="('fresh', ['end/one-step'])"
    for op in (old,saved):
        assert len(op('pressure'))==64
        for key,row in op('pressure').items():assert row['steps']<=int(key.split('/')[0])
        d=op('sequence')
        assert len(d['alone'])==20 and sum(len(r['order']) for r in d['plans'].values())==96
        for plan in d['plans'].values():
            assert plan['micro']==sum(d['alone'][k]['paid'] for k in plan['order'])
            assert plan['steps']==sum(d['alone'][k]['steps'] for k in plan['order'])
    schedule_after=saved('sequence')['alone']
    for k,v in old('sequence')['alone'].items():
        after=schedule_after[k]
        assert v['terminal']==after['terminal'] and v['end']==after['end']
    return dict(standalone={key:identity(key) for key in FINAL[:-1]},
                orders={name:fn('sequence')['plans'] for name,fn in [('v21',old),(FINAL,saved)]})

def retained():
    changed=[]
    ref=b.read('agent-tests.json')['groups']
    assert ref==b.read('dist-tests.json')['groups'] and set(ref)==set(runs.GROUPS)
    for k in runs.GROUPS:
        assert runs.digest(k,old('formerprices' if k=='prices' else k))==ref[k],k
    for k in schedule():
        if k in ('history','compare'):continue
        if clean(old(k),k)!=clean(saved(k),k):changed.append(k)
    print('Changed',changed,flush=True)
    expected='readers locks contact fees discover cost duration articles sequence bill evolve owners products prices events revision mixed'
    assert set(changed)==set(expected.split()),set(changed)^set(expected.split())
    return dict(groups=len(schedule()),differences=changed)

if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT and sys.argv[1:] in ([],['--record'])
    rows=endpoints()
    answers=language()
    print(answers['totals'],flush=True)
    kept=retained()
    discovery_rows=discovery()
    independent=corroborate()
    checks=proof()
    result=dict(release=checks,independent=independent,coverage=rows,answers=answers,retained=kept,
                discovery=discovery_rows,inputs=manifest())
    outputs('summary.json',result)
    print('Verified',len(result['inputs']),checks['definitions'],checks['fields'],identity(FINAL))
