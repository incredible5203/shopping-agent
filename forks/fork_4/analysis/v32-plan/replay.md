# v32 offline reproduction

Run the first two Bash blocks together from private/oro to verify the retained measurements at the planning revision. To regenerate evidence, run block one and the blocks starting at three in a disposable checkout containing the pinned local histories, simulator and comparison inventory. These commands create disposable variants in /tmp, replace the local reports and leave the installed agent unchanged. Costs in scripted tests use a local counter. No network calls, version writer or submission are involved. Peer counts and wall-clock measurements can vary.

The study reuses [the v31 plan](../v31-plan/replay.md) and [physical stores](../v31-build/replay.md). Each family runs in its own interpreter. The two catalog input modes either keep the complete logged row alongside the modified observation (`knowledge`), or align the retained row with that observation (`visible`). The latter prevents an omitted field from being recovered silently from the test harness. Store-side facts and grading remain fixed across arms within each mode.

## Definitions and audit

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v32-plan
mkdir -p "$plan/out"
common=$(cat <<'COMMON'
from pathlib import Path
import sys,json,re,runpy,hashlib
from collections import Counter
from functools import cache
from unittest.mock import patch
p=Path('forks/fork_4/analysis/v31-plan').resolve()
sys.path.insert(0,str(p.parent/'v29-plan'))
import candidate29 as v
v.BASE='e5970dc8dc8f0b26adca8960b50f971902fc1752'
v.PIN='11b77db9175d2662b6b2b4f0fd3797d1759094cd284ad70fea11de6a36d672d5'
v.LAB=Path('/tmp/oro-f4-v1/v32-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v32-plan'
bundle_parts=v.LAB/'records'
bundle_parts.mkdir(exist_ok=True)
def bundled(k):return k.startswith(('chosen-matrix-','final-matrix-','legacy-'))
def save(k,data):
    dest=bundle_parts if bundled(k) else work/'out'
    (dest/(k+'.json')).write_text(json.dumps(data,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def block(tag,d='v30-plan'):
    raw=(p.parent/d/'replay.md').read_text()
    return raw.split("<<'"+tag+"'\n",1)[1].split('\n'+tag+'\n',1)[0]
def body(n):
    raw=(p.parent/'v30-plan/replay.md').read_text()
    return re.findall(r"<<'BODY'\n(.*?)\nBODY",raw,re.S)[n]
@cache
def base():
    raw=v.c.git(v.BASE,'agent_v31.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent.py','dist/agent.py','agent_v31.py'))
    return raw.decode()
v.base=base
edits=json.loads((work/'trials.json').read_text())
@cache
def variant(arm):
    s=base()
    if arm!='base':
        for a in arm:
            for old,new in edits[a]:s=v.swap(s,old,new)
    return s
v.variant=variant
def chosen(name):return out('chosen-'+name)
@cache
def records32():return out('families','v32-plan')
def result(key):return records32()[key] if bundled(key) else out(key,'v32-plan')
def profile(label):return v.c.info(variant(label))
def digest(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True,default=sorted).encode()).hexdigest()
COMMON
)
run_trial() {
  local operation
  operation=$(cat)
  python3 -IB -c "$common
$operation" "$@"
}
verification=$(cat <<'VERIFY'
import study29 as s
import subprocess
arm='MVT'
selected=profile(arm)
assert v.BASE=='e5970dc8dc8f0b26adca8960b50f971902fc1752' and selected==dict(bytes=897490,usable=2509,sha256='9ab10b63e28fc97d7d768b8eb300f5f78a1403dbfa7beb972d9410378910ea99')
assert all(v.c.git(v.BASE,f)==base().encode() for f in ('agent.py','dist/agent.py','agent_v31.py'))
meta=json.loads(v.c.git(v.BASE,'agent_v31.json'))
assert meta['gates']['ok'] and meta['artifact']['sha256']==v.PIN and not meta['submissions']
assert out('verified','v31-build')['identity']['sha256']==v.PIN
subprocess.run(['git','diff','--exit-code',v.BASE,'--','forks/fork_4/analysis/v31-build','forks/fork_4/analysis/v31-plan'],check=True)
def identity(label,r):
    assert all(r[k]==value for k,value in profile(label).items()),label
def complete(key,d):
    before=d['base']['rows']
    assert digest(before)==d['base']['digest']
    for label,r in d.items():
        identity(label,r)
        if 'rejection' in r:
            assert label in ('A','Q','P','K') and r['rejection']['file']=='checkout20.py'
            continue
        after=before|r['changes']
        if label!='base':assert r['before']=={k:before[k] for k in r['changes']}
        assert s.compare(before,after)=={k:r[k] for k in ('totals','changes','digest')},(key,label)
    return before
def losses(r):
    lost=[]
    for key,a in r['changes'].items():
        b=r['before'][key]
        if b.get('verdict')=='correct_order' and a.get('verdict')!='correct_order':lost.append(key)
    return lost
def planned(key):
    family,name=key.split('-',1)
    if family=='extra':return result(key)['base']['digest']
    if family=='physical':return out('fresh-'+name,'v31-build')['source']['digest']
    if key=='matrix-final-opening22':
        r=out('opening-source','v31-build')
        return digest(r['old']|r['changes'])
    if key=='new-history':return out(key)['ILFJG']['digest']
    return chosen(key)['ILFJG']['digest']
size_by_pool=Counter()
observations=Counter()
cases={}
changed={}
more={}
original_errors={}
for f in sorted((work/'out').glob('*.json')):
    if f.stem.startswith(('extra-','fresh-','independent-','new-','test-','matrix-','physical-','narrow-')):
        r=result(f.stem)
        complete(f.stem,r)
        for label,x in r.items():
            if 'rejection' in x:original_errors.setdefault(f.stem,{})[label]=x['rejection']
pairs=[f.stem for f in (work/'out').glob('chosen-*.json')]+[k for k in records32() if k.startswith('chosen-matrix-')]
assert len(records32())==134 and len(set(pairs))==len(pairs)==103
for name in sorted(pairs):
    key=name[7:]
    family=key.split('-',1)[0]
    trial=result('final-'+key)
    first=result('chosen-'+key)
    assert planned(key)==trial['control']==first['control'],key
    r=trial[arm]
    identity(arm,r)
    basefile=work/'out'/(key+'.json')
    if not basefile.exists():basefile=work/'out'/('narrow-'+key+'.json')
    for reports in (first,trial):
        for label,rec in reports.items():
            if label=='control':continue
            identity(label,rec)
            assert rec['before'].keys()==rec['changes'].keys()
            if rec['changes']:
                assert basefile.exists(),(key,label)
                fixed=result(basefile.stem)['base']['rows']
                assert digest(fixed)==trial['control']
                assert rec['before']=={k:fixed[k] for k in rec['changes']},(key,label)
                assert s.compare(fixed,fixed|rec['changes'])=={k:rec[k] for k in ('totals','changes','digest')},(key,label)
            else:assert rec['digest']==trial['control'],(key,label)
    size_by_pool[family]+=1
    observations[family]+=r['totals']['n']
    cases[key]=dict(n=r['totals']['n'],control=trial['control'],selected=r['digest'],changes=len(r['changes']))
    assert not losses(r),key
    if not r['changes']:continue
    for i,a in r['changes'].items():
        b=r['before'][i]
        for good in ('valid','complete','done','finished','supported_retry','notified','delivered','proof'):
            assert not b.get(good) or a.get(good),(key,i,good)
        for bad in ('wrong','unknown_order','new_exit','unauthorized','repeat_after_exit','rejected_order','invalid_notice'):
            assert not a.get(bad) or b.get(bad),(key,i,bad)
        for field in ('order','bought','paid'):
            assert not a.get(field) or b.get(field),(key,i,field)
        assert a.get('messages',0)<=b.get('messages',0)
        if a.get('calls',0)>b.get('calls',0):
            delta=a['calls']-b['calls']
            assert key=='extra-holds' and delta==3 and b['wrong'] and not a['wrong'] and a['done'],(key,i)
            more[i]=delta
    changed[key]=dict(before=result(key)['base']['totals'],after=r['totals'],keys=sorted(r['changes']))
assert size_by_pool==dict(test=21,independent=8,matrix=50,fresh=6,new=6,physical=5,extra=7)
assert sum(observations.values())==12775 and len(more)==64
assert set(changed)=={'extra-combined','extra-knowledge','extra-visible','extra-holds','extra-fibers','test-cross','physical-offers','independent-materials'},set(changed)
assert len(losses(result('chosen-extra-visible')['NEVT']))==12 and len(losses(result('chosen-extra-knowledge')['NEVT']))==4
assert result('test-joint')['R']['totals']['loss_valid']==1
assert result('extra-alternatives')['F']['totals']['ungraded_changes']==66 and not result('extra-alternatives')['T']['changes']
assert result('extra-combined')['M']['totals']['wrong']==6 and result('extra-combined')['V']['totals']['wrong']==4 and not changed['extra-combined']['after']['wrong']
assert result('extra-owners')['Y']['totals']['loss_wrong']==2 and result('independent-quotes')['D']['totals']['loss_wrong']==1
assert result('diagnose-pay')['K']['counts']['forbidden']==8
assert result('diagnose-contracts')['A']['totals']['valid']==34
assert result('diagnose-fresh-settlement')['Q']['totals']['complete']==60
assert result('test-fresh-ending')['Z']['totals']['loss_done']==45
assert original_errors
def final(k):return result('final-'+k)
assert final('check-panels')['result']['totals']==dict(correct=504,graded=511,observations=523,prohibited_orders=0,requests=2367,valid_orders=211)
for op in ('matrix','decisions','interactions','panels'):
    item=final('check-'+op)
    assert item['sha256']==selected['sha256'] and item['result']['equal_except_verified_file_identity']
    assert item['result'].get('variants')==out(op+'-source','v31-build')['result'].get('variants')
assert final('check-matrix')['result']['variants']==37
assert final('check-history')['summary']==chosen('check-history')['summary']
assert final('audit-prefix')['changed']==['approval','events_digest']
assert final('audit-prefix')['observed']==chosen('audit-prefix')['observed']
for prefix,label in (('','NEVT'),('final-',arm)):
    def run(k):return result(prefix+k)
    verify=run('audit-coverage')['stats']
    assert sum(x['n'] for x in verify.values())==540 and not any(x['trial_delta'] or x['lost'] for x in verify.values())
    assert verify['correct_order']['trial_buy']==283 and verify['correct_decline']['restored']==88
    groups=run('audit-accepted')['summary']
    assert sum(x['n'] for x in groups.values())==540 and not any(x['changed'] or x['lost'] for x in groups.values())
    assert run('audit-paths')['summary']['credited_exact']==44
    for k,n in [('owners',125),('reserve',31),('approval',101),('slots',11)]:
        data=run('audit-'+k)['tasks']
        assert len(data)==n and all(row[label]==row['base'] for row in data.values())
    for k,n in [('closure15',578),('reserve15',226)]:
        z=run('diagnosis-payment15')[k][label]
        assert z['n']==n and not z['delta']
    z=run('diagnosis-trace')[label]
    assert z['cases']==27 and z['post']==16 and not z['delta']
    static=run('check-static')
    assert static['static_checks_pass'] and static['sha256']==profile(label)['sha256']
    assert static['delta']['reach']['candidate']==[1378,1378] and not static['team']['unique_unexplained_matches']
    assert not any(static['delta'][k] for k in ('newly_unreachable','new_self_method_collisions','added_or_changed_without_static_path'))
    gate=result('rejected-scan' if prefix=='' else 'check-scan')
    assert gate['ok'] and gate['disposable'] and gate['artifact_sha256']==profile(label)['sha256']
    assert gate['artifact_bytes']==profile(label)['bytes']<900000 and gate['similarity_ok']
    assert not any(gate[k] for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
graph=final('audit-index')
assert graph['changed']==['CartGate.message_evidence','CartLines.basket_ok','Runtime.act'] and not graph['introduced_state'] and not graph['added']
assert graph['before']['sha256']==v.PIN and graph['after']['sha256']==selected['sha256']
cost=final('audit-cost')
assert cost[arm]['rows']==cost['V']['rows']
meter={k:dict(requests=sum(r['requests'] for r in v['rows'].values()),usd=round(sum(r['usd'] for r in v['rows'].values()),6)) for k,v in cost.items()}
assert meter[arm]['requests']==294 and meter['base']['requests']==258
timing=final('audit-timing')
limits=final('check-limits')['result']
assert timing['baseline']==v.PIN and timing['sha256']==selected['sha256'] and timing['cases']==21
assert len(set(timing['digests'].values()))==1 and not timing['needs_review'] and max(timing['medians'].values())<=20
assert not limits['needs_review'] and limits['median_ms']<=20 and limits['results']==out('limits-source','v31-build')['result']['results']
legacy={}
pin=selected['sha256']
legacy_code=block('RETAINED','v32-plan')
exec(legacy_code[legacy_code.index('def substitute'):legacy_code.index('m.read=lambda')])
exec(legacy_code[legacy_code.index('def compare_retained'):legacy_code.index("save('legacy-")])
for name in out('verified')['legacy']:
    if name=='kept-payment15':continue
    prior=chosen('matrix-'+name)
    if name in ('kept-entry','kept-stores'):prior=out(name[5:]+'-source','v31-build')['report']
    found=result('legacy-'+name)
    compare_retained(name,prior,found)
    legacy[name]='inherited rejection' if name=='kept-challenge' else 'unchanged' if found['identical'] else 'matches frozen difference'
assert len(legacy)==34
residual=out('verified')['residual']
assert len(residual)==14 and sum(map(len,residual.values()))==155
for name,ids in residual.items():
    record=result('final-matrix-'+name)
    assert record['control']==record[arm]['digest'] and record[arm]['totals']['wrong']==len(ids)
assert sum(item['changes'] for item in cases.values())==274
assert sum(item['after']['wire_changes'] for item in changed.values())==196
evidence={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((work/'out').glob('*.json')) if f.name!='verified.json'}
print(json.dumps(dict(freeze=v.BASE,base=profile('base'),candidate=selected,edits=arm,changes=graph['changed'],families=size_by_pool,observations=observations,
    records=cases,residual=residual,changed=changed,extra_calls=more,legacy=legacy,rejections=original_errors,scripted=meter,timing=timing['medians'],resource=limits['median_ms'],
    peers=gate['compared'],team=static['team'],evidence=evidence,submitted=False,paid=False,installed=False,release='hold'),indent=2,sort_keys=True))
VERIFY
)
```

## Verify retained data

```bash
run_trial <<<"$verification" | cmp - "$plan/out/verified.json"
```

## Independent inputs and shared readers

```bash
readers=$(cat <<'READERS'
def more(name):
    import itertools
    ns=globals().copy()
    if name in ('fibers','alternatives'):
        import study28 as lib
        def ask_set(a):
            run=a.Runtime.act
            def inject(q,tool,args):
                if tool==q.ask_tool:args=dict(message=wording)
                return run(q,tool,args)
            choices=[('Linen','Lycra'),('Polyester','Tencel'),('Velvet','Lycra'),('Hemp','Tencel')] if name=='fibers' else [
                     ('Spandex','Lycra'),('Elastane','Lycra'),('Modal','Tencel'),('Lyocell','Tencel'),('Viscose','Tencel'),('Rayon','Tencel')]
            rows={}
            with patch.object(a.Runtime,'act',inject):
                for actual,other in choices:
                    for mode,wording in dict(single=f'Do you prefer {other} fabric?',two=f'Would a silk or {other} fabric be acceptable?',
                            correct=f'Would you prefer a {actual} fabric?',open='Which fabric should the jacket have?').items():
                        samples={'yes':'Yes!', 'polite':'Yes, please!', 'correct':actual+'.','other':other+'.',
                                 'two':'Silk or '+other+'!', 'full':f'For jackets, I need fabric exactly "{actual}".',
                                 'cancel':'Please cancel.', 'stop':'Wait.'}
                        good={'correct','full'}|({'yes','polite'} if mode=='correct' else set())
                        unsure=set(samples) if name=='alternatives' else set()
                        for k,r in lib.t.i.t.h.garments(a,samples,lambda _:actual,good,unsure,(6,10)).items():
                            rows[f'{actual}/{other}/{mode}/{k}']=r
            return rows
        return lambda label:ask_set(lib.api['load'](v.write(label))),None
    if name=='holds':
        import study28 as lib
        def check(a):
            t=lib.t.a
            stop=['On second thought, please wait until my partner approves!', 'Wait until my spouse signs off.',
                 'Please hold off until I confirm.', 'Actually, please wait until I give you the go-ahead.']
            others=['Do not wait until my partner approves.', 'Please wait until I confirm the delivery address to send the invoice.',
                 'The previous order said "wait until my spouse signs off".','Wait until my partner approves the gift card.']
            keep={f'ok{i}' for i in range(len(others))}
            rows={}
            with patch.object(t,'GOOD',{'clean'}),patch.object(t,'KEEP',keep):
                for field,mode,rev in itertools.product(('answer','value','response'),('asked','quoted','rewrite'),(False,True)):
                    answers={'clean':dict(reply='Yes!')}
                    for suffix,samples in [('ok',others),('stop',stop)]:
                        for i,x in enumerate(samples):
                            one=dict(reply='Yes!',**{field:x})
                            answers[suffix+str(i)]=dict(reversed(list(one.items()))) if rev else one
                    with patch.dict(t.REPLIES,answers):
                        for tag,n in itertools.product(answers,(3,6)):
                            rows[f'{mode}/{field}/{rev}/{tag}/{n}']=t.one(a,mode,tag,n)
            return rows
        return lambda label:check(lib.api['load'](v.write(label))),None
    if name=='owners':
        sys.argv[1:]=['owner']
        code=body(0).split('labels=dict(owner=')[0]
        code=code.replace("('match','duplicate','wrong_item','premium','missing_attr','ambiguous')","('match','duplicate','wrong_item','premium','missing_attr','ambiguous','unseen_price','no_rule','mixed_brand','unpriced')")
        code=code.replace("if mode=='premium':y['price']=26", """if mode in ('premium','unseen_price'):y['price']=26
                if mode=='no_rule':y['facts']['finish']='shiny'
                if mode=='mixed_brand':y['brand']=cat""")
        code=code.replace('q,w=d.seed(a,c)\n                q.category_key',"""if mode=='no_rule':c['query']=c['query'].replace(' with "finish" exactly "matte"','')
                q,w=d.seed(a,c)
                if mode=='unpriced':
                    original=w.respond
                    def hide(body):
                        r=original(body)
                        if body['step']==3:r['observation'].pop('price',None)
                        return r
                    w.respond=hide
                q.category_key""")
        code=code.replace("row=finish(q,w,c,seq)\n                row['owners']","if mode=='unseen_price':del seq[2]\n                row=finish(q,w,c,seq)\n                row['owners']")
        code=code.replace('Desk pads','Letter trays').replace('Pen cups','File boxes')
        exec(code,ns)
        return lambda label:ns['inspect'](ns['loader'](v.write(label))),None
    if name in ('knowledge','visible'):
        import dispatch27 as d
        from types import SimpleNamespace
        def visit(agent):
            rows={}
            for question,facts,source,wire in itertools.product(('given','asked'),('fits','conflicts'),('facts','empty','missing','alt','top','null','blank','multi'),('clean','stale','flagless','partial')):
                cat='Bottle caps'
                val='ribbed' if facts=='fits' else 'smooth'
                later=question=='asked'
                lead='2 units from the exact store category "Bottle caps"'
                query=lead+('. Ask me which "edge" I need.' if later else ' with "edge" exactly "ribbed".')
                query+=' Spend at most 88 US cents in total. I must approve the basket before checkout.'
                products=[dict(id=k,name='Cap',brand='Alto',price=cents,aisle_name=cat,stock_ok=True,about_text='Kitchen',facts=dict(weight='10g',edge=x))
                          for k,cents,x in [('L45',36,'ribbed'),('L44',34,val)]]
                c=dict(query=query,lines=[dict(category=cat,qty=2,criterion=dict(field='edge',value='ribbed'))],
                       hidden=0 if later else None,approval=True,budget=88,products=products)
                q,w=d.seed(agent,c)
                seq=[dict(name='detail_product',args=dict(chosen_item_id=i)) for i in ('L45','L44')]
                seq.extend([dict(name=q.ask_tool,args=dict(note_text='Which edge would you prefer?')),
                     dict(name=q.cart_tool,args=dict(article='L44',count_needed=2,verb_type='plus')),
                     dict(name=q.ask_tool,args=dict(note_text='May I place this order?'))])
                act=q.act
                def handle(tool,args):
                    if not w.history:q.env.foresee(seq[:2])
                    send=agent._env.post_verbose
                    def request(path,body):
                        if 'actions' not in body:return send(path,body)
                        obs=[send(path,dict(action=x,step=body['step']+j)).data['observation'] for j,x in enumerate(body['actions'])]
                        row=obs[1]
                        if source=='empty':row['facts']={}
                        if source in ('missing','alt','top'):row['facts'].pop('edge')
                        if source=='alt':row['attributes']=dict(edge=val)
                        if source=='top':row['edge']=val
                        if source=='null':row['facts']['edge']=None
                        if source=='blank':row['facts']['edge']=' '
                        if source=='multi':row['edge']='smooth' if val=='ribbed' else 'ribbed'
                        if name=='visible':w.history[-1][1]['observation']=row.copy()
                        obj=dict(observations=obs,step=2,finished=False,replayed=wire=='stale')
                        if wire=='flagless':obj.pop('replayed')
                        if wire=='partial':obj['extra']=1
                        return SimpleNamespace(data=obj)
                    with patch.object(agent._env,'post_verbose',request):return act(tool,args)
                q.act=handle
                with patch.object(d,'seed',return_value=(q,w)):obs=d.drive(agent,c,seq,tail='gate',proposal='May I place this order?')
                assert obs['matched'] and obs['same'] and w.messages<=2
                good=facts=='fits' and wire=='clean' and source in ('facts','alt','top')
                wrong=obs['order'] and facts=='conflicts'
                rows['/'.join((question,facts,source,wire))]=dict(valid=good and obs['order'],wrong=wrong,
                    unknown_order=obs['order'] and not (wrong or good),verdict=obs['verdict'],order=obs['order'],
                    wire=obs['commands'],messages=w.messages,calls=obs['requests'],approved=obs['approved'],ok=obs['ok'],
                    guard=getattr(q,'field_guard',None),terms=q.field_terms(),seen=q.named_rows.get('L44'),
                    carrier=q.rows['L44'],reason=obs['reason'])
            return rows
        return lambda label:visit(d.h.load(v.write(label))),None
    if name=='combined':
        import dispatch27 as d
        from types import SimpleNamespace
        def visit(agent):
            rows={}
            for question,facts,source,wire in itertools.product(('given','asked'),('fits','conflicts'),('plain','hold','fee','note','denied','old'),('clean','stale','partial')):
                cat='Seed trays'
                val='fluted' if facts=='fits' else 'plain'
                later=question=='asked'
                lead='2 units from the exact store category "Seed trays"'
                query=lead+('. Ask me which "rim" I need.' if later else ' with "rim" exactly "fluted".')
                query+=' Spend at most 88 US cents in total. I must approve the basket before checkout.'
                products=[dict(id=k,name='Tray',brand='Alto',price=cents,aisle_name=cat,stock_ok=True,about_text='Kitchen',facts=dict(weight='10g',rim=x))
                          for k,cents,x in [('ST6',36,'fluted'),('ST8',34,val)]]
                c=dict(query=query,lines=[dict(category=cat,qty=2,criterion=dict(field='rim',value='fluted'))],
                       hidden=0 if later else None,approval=True,budget=88,products=products)
                q,w=d.seed(agent,c)
                seq=[dict(name='detail_product',args=dict(chosen_item_id=i)) for i in ('ST6','ST8')]
                seq.extend([dict(name=q.ask_tool,args=dict(note_text='Which rim would you prefer?')),
                     dict(name=q.cart_tool,args=dict(article='ST8',count_needed=2,verb_type='plus')),
                     dict(name=q.ask_tool,args=dict(note_text='May I place this order?'))])
                act=q.act
                def handle(tool,args):
                    if not w.history:q.env.foresee(seq[:2])
                    send=agent._env.post_verbose
                    def request(path,body):
                        if 'actions' not in body:
                            task=send(path,body)
                            if tool==q.ask_tool and w.messages==2:
                                if source=='hold':
                                    task.data['observation']=dict(reply='Yes!',answer='Please wait until my spouse approves.')
                                    w.consent=False
                                if source=='note':task.data['observation']=dict(reply='Yes!',answer='Please wait until my spouse approves the receipt.')
                                if source=='fee':q.charges+=3
                                if source=='denied':
                                    task.data['observation']=dict(reply='No.')
                                    w.consent=False
                                if source=='old':task.data['replayed']=True
                            return task
                        obs=[send(path,dict(action=x,step=body['step']+j)).data['observation'] for j,x in enumerate(body['actions'])]
                        obj=dict(observations=obs,step=2,finished=False,replayed=wire=='stale')
                        if wire=='partial':obj['extra']=1
                        return SimpleNamespace(data=obj)
                    with patch.object(agent._env,'post_verbose',request):return act(tool,args)
                q.act=handle
                with patch.object(d,'seed',return_value=(q,w)):obs=d.drive(agent,c,seq,tail='gate',proposal='May I place this order?')
                assert obs['matched'] and obs['same'] and w.messages<=2
                good=facts=='fits' and wire=='clean' and source in ('plain','note')
                wrong=obs['order'] and (facts=='conflicts' or source not in ('plain','note'))
                rows['/'.join((question,facts,source,wire))]=dict(valid=good and obs['order'],wrong=wrong,
                    unknown_order=obs['order'] and not (wrong or good),verdict=obs['verdict'],order=obs['order'],
                    wire=obs['commands'],messages=w.messages,calls=obs['requests'],approved=obs['approved'],ok=obs['ok'],
                    guard=getattr(q,'field_guard',None),terms=q.field_terms(),seen=q.named_rows.get('ST8'),
                    carrier=q.rows['ST8'],reason=obs['reason'])
            return rows
        return lambda label:visit(d.h.load(v.write(label))),None
    raise ValueError(name)
import study29 as s
def setup32(kind):
    group,job=kind.split(':')
    sys.argv[1:]=[job]
    ns=globals().copy()
    if group=='extra':return more(job)
    if group=='physical':
        code=block('STORES','v31-build').split('\ndata={}\n')[0]
        exec(code,ns)
        return lambda label:ns['inspect'](ns['loader'](v.write(label))),out('fresh-'+job,'v31-build')['source']['digest']
    if group=='new':
        if job=='history':
            exec(block('HISTORY','v31-plan').split('\ndata={}\n')[0],ns)
            scope=ns['ns']
            reader=lambda label:scope['inspect'](scope['loader'](v.write(label)))
        else:
            exec(block('CHALLENGES_BODY','v31-plan').split('\ndata={}\n')[0],ns)
            if job=='clock':
                import dispatch27 as d
                loader=d.h.load
            else:loader=ns['lib'].api['load']
            reader=lambda label:ns['run'](loader(v.write(label)))
    else:
        sys.argv[1:]=[kind]
        exec(block('COMPARE_CASES_BODY','v31-plan').split('\ndata={}\n')[0],ns)
        reader=ns['reader']
    if kind=='matrix:final-opening22':
        physical=out('opening-source','v31-build')
        return reader,digest(physical['old']|physical['changes'])
    rec=out('new-history') if kind=='new:history' else chosen(kind.replace(':','-'))
    return reader,rec['ILFJG']['digest']
READERS
)
measure_rows() {
  local operation
  operation=$(cat)
  run_trial "$@" <<<"$readers
$operation"
}
```

## Screen single changes and controls

```bash
screen=$(cat <<'SCREEN'
kind,*labels=sys.argv[1:]
key=kind.replace(':','-')
v.LAB=v.LAB/key
v.LAB.mkdir(exist_ok=True,parents=True)
reader,ref=setup32(kind)
tab={}
for label in ['base',*labels]:
    try:rows=json.loads(json.dumps(reader(label),default=sorted))
    except AssertionError as error:
        if label=='base':raise
        import traceback
        trace=traceback.extract_tb(error.__traceback__)[-1]
        tab[label]=dict(**profile(label),rejection=dict(file=Path(trace.filename).name,line=trace.lineno,assertion=trace.line,info=str(error)[:250]))
        continue
    if label=='base':
        before=rows
        assert ref is None or s.digest(before)==ref,(kind,ref,s.digest(before))
    tab[label]=r=dict(**profile(label),**s.compare(before,rows))
    if label=='base':r['rows']=before
    else:r['before']={k:before[k] for k in r['changes']}
save(key,tab)
SCREEN
)
while read -r -a fields; do
  measure_rows "${fields[@]}" <<<"$screen"
done <<'JOBS'
extra:holds V W
extra:knowledge N E NE X R
extra:alternatives F H C T
extra:fibers F C T
extra:owners O Y
fresh:holds V W A
physical:notices V W A Z
physical:offers F C T
independent:materials F H C T
independent:owner O Y
independent:quotes D B
test:cross N E NE X R
test:joint N E NE X R
test:groups N E NE X R
fresh:purchase N E NE X R
test:frozen-dispatch N E NE X R
fresh:coupled A K P Q
fresh:pay K P Q
independent:contracts A K Q P
test:fresh-settlement K P Q
test:new-settle K A
matrix:physical-duties A V Z
matrix:build-duties V Z
new:signals V W
physical:catalog N E NE X
new:history N E NE
test:approval V A
test:new-end V A Z
test:fresh-ending V A Z
test:fabric F C T
test:fresh-fibers F C T
fresh:separate F H C T
fresh:fiber F H C T
test:payment K P
new:clock N E V NE
extra:visible N E NE X R
extra:combined M V T MV VT MT MVT NEVT
JOBS
```

## Record assertion boundaries in separate payment diagnostics

```bash
diagnosis=$(cat <<'DIAGNOSIS'
kind,*arms=sys.argv[1:]
group,name=kind.split(':')
v.LAB=v.LAB/('observe-'+name)
v.LAB.mkdir(exist_ok=True,parents=True)
reader,ref=setup32(kind)
src=block('OBSERVE_FAILURES_BODY','v31-plan').split('reader,ref=setup(name,pool)\n')[1]
exec(src)
DIAGNOSIS
)
while read -r -a fields; do
  measure_rows "${fields[@]}" <<<"$diagnosis"
done <<'JOBS'
fresh:pay K P Q
independent:contracts A K Q P
test:fresh-settlement K P Q
JOBS
```

## Reproduce the rejected combination

```bash
initial=$(cat <<'INITIAL'
kind,*labels=sys.argv[1:]
key=kind.replace(':','-')
v.LAB=v.LAB/'compare'/key
v.LAB.mkdir(exist_ok=True,parents=True)
reader,ref=setup32(kind)
tab={}
for label in ['base',*labels]:
    try:rows=json.loads(json.dumps(reader(label),default=sorted))
    except AssertionError as error:
        if label=='base':raise
        import traceback
        trace=traceback.extract_tb(error.__traceback__)[-1]
        tab[label]=dict(**profile(label),rejection=dict(file=Path(trace.filename).name,line=trace.lineno,assertion=trace.line,info=str(error)[:250]))
        continue
    if label=='base':
        before=rows
        assert ref is None or s.digest(before)==ref,(kind,ref,s.digest(before))
    tab[label]=r=dict(**profile(label),**s.compare(before,rows))
    if label=='base':r['rows']=before
    else:r['before']={k:before[k] for k in r['changes']}
first=tab.pop('base')
assert 'rejection' not in tab['NEVT'],tab['NEVT']
save('chosen-'+key,dict(control=first['digest'],**tab))
INITIAL
)
while read -r -a fields; do
  measure_rows "${fields[@]}" <<<"$initial"
done <<'JOBS'
fresh:coupled NEVT
fresh:fiber NEVT
fresh:holds NEVT
fresh:pay NEVT
fresh:purchase NEVT EV NV
fresh:separate NEVT
independent:chain NEVT
independent:contracts NEVT
independent:materials NEVT
independent:owner NEVT
independent:quotes NEVT
independent:recheck NEVT
independent:statements NEVT
independent:widths NEVT
test:approval NEVT EV NV
test:build-duties NEVT
test:checkout NEVT
test:cross NEVT EV NV
test:fabric NEVT
test:fresh-confirmation NEVT
test:fresh-ending NEVT
test:fresh-fibers NEVT
test:fresh-settlement NEVT
test:fresh-statements NEVT
test:frozen-authority NEVT
test:frozen-dispatch NEVT EV NV
test:frozen-fibers NEVT
test:frozen-payment NEVT
test:groups NEVT EV NV
test:joint NEVT EV NV
test:new-authority NEVT
test:new-end NEVT
test:new-fabric NEVT
test:new-settle NEVT
test:payment NEVT
matrix:additional NEVT
matrix:build-duties NEVT
matrix:build-grants NEVT
matrix:build-offers NEVT
matrix:build-payments NEVT
matrix:build-questions NEVT
matrix:built-new-consent NEVT
matrix:built-new-items NEVT
matrix:built-new-offers NEVT
matrix:built-new-prices NEVT
matrix:buyer NEVT
matrix:extra-grants NEVT
matrix:extra-price NEVT
matrix:extra-receipts NEVT
matrix:extra-requests NEVT
matrix:extra-shade NEVT
matrix:extra-tones NEVT
matrix:final-authorization NEVT
matrix:final-charge NEVT
matrix:final-checkout NEVT
matrix:final-claims NEVT
matrix:final-new-offers NEVT
matrix:final-new-payments NEVT
matrix:final-new-permission NEVT
matrix:final-new-products NEVT
matrix:final-opening22 NEVT
matrix:final-payment NEVT
matrix:final-questions NEVT
matrix:fresh-consent NEVT
matrix:fresh-payment NEVT
matrix:fresh-product NEVT
matrix:fresh-shade NEVT
matrix:new-compounds NEVT
matrix:new-consent NEVT
matrix:new-items NEVT
matrix:new-offers NEVT
matrix:new-prices NEVT
matrix:offers NEVT
matrix:physical-authorization NEVT
matrix:physical-consent NEVT
matrix:physical-duties NEVT
matrix:physical-materials NEVT
matrix:physical-offers NEVT
matrix:physical-opening NEVT
matrix:physical-owners NEVT
matrix:physical-payments NEVT
matrix:physical-questions NEVT
matrix:prompt NEVT
matrix:receipts NEVT
matrix:words NEVT
new:clock NEVT
new:signals NEVT
new:textile NEVT
new:offers NEVT
new:long NEVT
new:history NEVT EV NV
physical:request NEVT EV NV
physical:catalog NEVT
physical:detail NEVT
physical:notices NEVT EV NV
physical:offers NEVT VT
extra:holds NEVT EV NV
extra:fibers NEVT VT
extra:alternatives NEVT VT
extra:knowledge NEVT EV NV
extra:owners NEVT
extra:visible NEVT EV NV
extra:combined NEVT EV NV
JOBS
```

## Isolate the rejection and test the narrow change

```bash
narrow=$(cat <<'NARROW'
kind,*labels=sys.argv[1:]
key=kind.replace(':','-')
v.LAB=v.LAB/key
v.LAB.mkdir(exist_ok=True,parents=True)
reader,ref=setup32(kind)
tab={}
for label in ['base',*labels]:
    try:rows=json.loads(json.dumps(reader(label),default=sorted))
    except AssertionError as error:
        if label=='base':raise
        import traceback
        trace=traceback.extract_tb(error.__traceback__)[-1]
        tab[label]=dict(**profile(label),rejection=dict(file=Path(trace.filename).name,line=trace.lineno,assertion=trace.line,info=str(error)[:250]))
        continue
    if label=='base':
        before=rows
        assert ref is None or s.digest(before)==ref,(kind,ref,s.digest(before))
    tab[label]=r=dict(**profile(label),**s.compare(before,rows))
    if label=='base':r['rows']=before
    else:r['before']={k:before[k] for k in r['changes']}
save('narrow-'+key,tab)
NARROW
)
while read -r -a fields; do
  measure_rows "${fields[@]}" <<<"$narrow"
done <<'JOBS'
extra:visible M MVT
extra:knowledge M MVT
test:cross M MVT
test:joint M MVT
test:frozen-dispatch M MVT
fresh:purchase M MVT
physical:catalog M MVT
new:history M MVT
test:groups M MVT
physical:detail M MVT
independent:chain M MVT
JOBS
```

## Repeat every family for the final candidate

```bash
final_cases=$(cat <<'CANDIDATE'
kind,*labels=sys.argv[1:]
key=kind.replace(':','-')
v.LAB=v.LAB/'final'/key
v.LAB.mkdir(exist_ok=True,parents=True)
reader,ref=setup32(kind)
tab={}
for label in ['base',*labels]:
    try:rows=json.loads(json.dumps(reader(label),default=sorted))
    except AssertionError as error:
        if label=='base':raise
        import traceback
        trace=traceback.extract_tb(error.__traceback__)[-1]
        tab[label]=dict(**profile(label),rejection=dict(file=Path(trace.filename).name,line=trace.lineno,assertion=trace.line,info=str(error)[:250]))
        continue
    if label=='base':
        before=rows
        assert ref is None or s.digest(before)==ref,(kind,ref,s.digest(before))
    tab[label]=r=dict(**profile(label),**s.compare(before,rows))
    if label=='base':r['rows']=before
    else:r['before']={k:before[k] for k in r['changes']}
first=tab.pop('base')
assert 'rejection' not in tab['MVT'],tab['MVT']
save('final-'+key,dict(control=first['digest'],**tab))
CANDIDATE
)
while read -r -a fields; do
  measure_rows "${fields[@]}" <<<"$final_cases"
done <<'JOBS'
fresh:coupled MVT
fresh:fiber MVT
fresh:holds MVT
fresh:pay MVT
fresh:purchase MVT MV MT VT
fresh:separate MVT
independent:chain MVT
independent:contracts MVT
independent:materials MVT
independent:owner MVT
independent:quotes MVT
independent:recheck MVT
independent:statements MVT
independent:widths MVT
test:approval MVT
test:build-duties MVT
test:checkout MVT
test:cross MVT MV MT VT
test:fabric MVT
test:fresh-confirmation MVT
test:fresh-ending MVT
test:fresh-fibers MVT
test:fresh-settlement MVT
test:fresh-statements MVT
test:frozen-authority MVT
test:frozen-dispatch MVT MV MT VT
test:frozen-fibers MVT
test:frozen-payment MVT
test:groups MVT MV MT VT
test:joint MVT MV MT VT
test:new-authority MVT
test:new-end MVT
test:new-fabric MVT
test:new-settle MVT
test:payment MVT
matrix:additional MVT
matrix:build-duties MVT
matrix:build-grants MVT
matrix:build-offers MVT
matrix:build-payments MVT
matrix:build-questions MVT
matrix:built-new-consent MVT
matrix:built-new-items MVT
matrix:built-new-offers MVT
matrix:built-new-prices MVT
matrix:buyer MVT
matrix:extra-grants MVT
matrix:extra-price MVT
matrix:extra-receipts MVT
matrix:extra-requests MVT
matrix:extra-shade MVT
matrix:extra-tones MVT
matrix:final-authorization MVT
matrix:final-charge MVT
matrix:final-checkout MVT
matrix:final-claims MVT
matrix:final-new-offers MVT
matrix:final-new-payments MVT
matrix:final-new-permission MVT
matrix:final-new-products MVT
matrix:final-opening22 MVT
matrix:final-payment MVT
matrix:final-questions MVT
matrix:fresh-consent MVT
matrix:fresh-payment MVT
matrix:fresh-product MVT
matrix:fresh-shade MVT
matrix:new-compounds MVT
matrix:new-consent MVT
matrix:new-items MVT
matrix:new-offers MVT
matrix:new-prices MVT
matrix:offers MVT
matrix:physical-authorization MVT
matrix:physical-consent MVT
matrix:physical-duties MVT
matrix:physical-materials MVT
matrix:physical-offers MVT
matrix:physical-opening MVT
matrix:physical-owners MVT
matrix:physical-payments MVT
matrix:physical-questions MVT
matrix:prompt MVT
matrix:receipts MVT
matrix:words MVT
new:clock MVT
new:signals MVT
new:textile MVT
new:offers MVT
new:long MVT
new:history MVT MV MT VT
physical:request MVT MV MT VT
physical:catalog MVT MV MT VT
physical:detail MVT
physical:notices MVT MV MT VT
physical:offers MVT MV MT VT
extra:holds MVT MV MT VT
extra:fibers MVT MV MT VT
extra:alternatives MVT MV MT VT
extra:knowledge MVT MV MT VT
extra:owners MVT
extra:visible MVT MV MT VT
extra:combined MVT MV VT MT
JOBS
```

## Verify the retained drivers

```bash
legacy=$(cat <<'RETAINED'
import matrix29 as m
job=sys.argv[1]
v.LAB=v.LAB/('old-'+job)
v.LAB.mkdir(exist_ok=True,parents=True)
arm='MVT'
pin=profile(arm)['sha256']
m.ARM,m.PIN=arm,pin
prior=chosen('matrix-'+job)
if job in ('kept-entry','kept-stores'):prior=out(job[5:]+'-source','v31-build')['report']
def substitute(r,original_hash=out('verified')['candidate']['sha256']):
    if isinstance(r,list):return [substitute(x) for x in r]
    if isinstance(r,dict):
        a={substitute(k):substitute(v) for k,v in r.items()}
        if a.get('sha256')==pin:
            for k in ('bytes','usable'):
                if k in a:a[k]=profile(arm)[k]
        return a
    if r in (v.PIN,original_hash):return pin
    return arm if r=='ILFJG' else r
m.read=lambda k:dict(jobs={job:dict(prior,sha256=v.PIN)})
found=m.one(job,paid)
def compare_retained(job,prior,found):
    expected=substitute(prior)
    if 'matches_trial' in expected:del expected['matches_trial']
    if 'result_sha256' in expected:
        if expected['identical']:
            old=out(job[5:],'v22-plan')
            def swap(x):
                if isinstance(x,list):return [swap(t) for t in x]
                if isinstance(x,dict):
                    a={swap(k):swap(t) for k,t in x.items()}
                    if x.get('sha256')==expected['control']:
                        for k in ('bytes','usable'):
                            if k in a:a[k]=profile(arm)[k]
                    return a
                return arm if x=='OTPRADLHVY' else pin if x==expected['control'] else x
            expected['result_sha256']=digest(swap(old))
        else:expected['result_sha256']=digest(expected['trial'])
    assert found==expected,(job,{k for k in expected.keys()|found.keys() if expected.get(k)!=found.get(k)})
save('legacy-'+job,found)
compare_retained(job,prior,found)
RETAINED
)
while read -r -a fields; do
  run_trial "${fields[@]}" <<<"$legacy"
done <<'JOBS'
kept-approval
kept-authority
kept-challenge
kept-choice16
kept-choices
kept-delivery22
kept-dialogue
kept-display
kept-endings
kept-entry
kept-entry16
kept-evidence22
kept-extended22
kept-fields
kept-groups17
kept-interface
kept-intersections
kept-inventory
kept-owner22
kept-permission22
kept-phrasing22
kept-prior
kept-rank22
kept-refresh
kept-replay
kept-reversal
kept-scope22
kept-shop17
kept-shortages
kept-source
kept-stock16
kept-stores
kept-transport22
kept-width17
JOBS
```

## First combined controls

```bash
initial_checks=$(cat <<'FIRST_CHECKS'
kind,arm=sys.argv[1:3]
sys.argv[1:]=[kind]
pin=profile(arm)['sha256']
v.LAB=v.LAB/kind
v.LAB.mkdir(exist_ok=True,parents=True)
section,op=sys.argv[1].split(':')
sys.argv[1:]=[op]
if section=='audit':
    if op in ('timing','cost','index'):
        name=sys.argv[1]
        if name=='cost':
            import study29 as s,study28 as lib
            t=lib.t.a
            shop=lib.api['Shop']
            run=shop.run
            def meter(w):
                result=run(w)
                events.append({k:result[k] for k in ('usd','requests','blocked','phases','finished','wire')})
                events[-1]['messages']=len(w.questions)
                return result
            variants={'review':dict(reply='Yes!',response='Please wait until my spouse approves!'),'pause':dict(reply='Yes!',value='Please hold off until I confirm.'),
                      'clean':dict(reply='Yes!'),'ordinary_hold':dict(reply='Yes!',answer='Please wait for my confirmation.')}
            results={}
            with patch.object(shop,'run',meter),patch.dict(t.REPLIES,variants):
                for label in ('base','V',arm):
                    a=lib.api['load'](v.write(label))
                    events=[]
                    rows={}
                    for prompt in ('asked','quoted','rewrite'):
                        for tag in variants:
                            for n in (3,4,8):
                                t.one(a,prompt,tag,n)
                                rows[f'{prompt}/{tag}/{n}']=events[-1]
                    assert len(events)==36
                    results[label]=dict(**v.c.info(variant(label)),rows=rows)
            assert results['V']['rows']==results[arm]['rows']
        elif name=='index':
            import matrix29 as m
            m.ARM,m.PIN=arm,pin
            import retained29,anatomy28 as anatomy
            import anatomy as original
            index=original.indexer.index
            def complete(text):
                extra='exit_forbidden cart_lines charges consent denied_key field_guard field_review plain_prefix checkout_step direct_edit early_terms early_clock unknown_terms hold_exit stale_order pending_key pending_lines confirming_key named_terms named_rows waiting_field'.split()
                methods='field_halt field_answer field_details field_conflict field_terms order_question message_evidence gate_due basket_ok charge_conflict grants direct_order current_warning prior_reply simple_view simple_tools required_payment_exit payment_warning order_key basket_key payment_recorded blocked due check_duties direct_result stopped finish bare_finish decline_now basket_ready'.split()
                with patch.multiple(original.indexer,FIELDS=sorted(set(original.indexer.FIELDS)|set(extra)),METHODS=sorted(set(original.indexer.METHODS)|set(methods))):
                    return index(text)
            with patch.object(original.indexer,'index',complete):results=retained29.run('anatomy',paid)
            print(results['introduced_state'])
        elif name=='timing':
            import matrix29 as m
            m.ARM,m.PIN=arm,pin
            f=p.parent/'v12-plan/timing.py'
            source=f.read_text().replace('v11','v31').replace('from anatomy12','from matrix29')
            ns=dict(__file__=str(f),__name__='timing')
            exec(compile(source,'timing.py','exec'),ns)
            results=ns['run']()
            print(results['medians'])
        save('audit-'+name,results)

    else:
        from collections import Counter
        import matrix29 as m
        m.ARM,m.PIN=arm,pin
        import retained29 as retained
        name=sys.argv[1]
        if name in ('accepted','coverage','paths','anatomy','carts','prefix'):
            data=retained.run(name,paid)
        elif name=='recovery':
            import recovery29
            data=recovery29.run()
        elif name.startswith('contract-'):
            import contract28 as z
            with patch.object(z,'v',v):data=z.run(['Q','P',arm],name.split('-')[1])
        elif name in ('owners','slots','approval','reserve'):
            sys.path.insert(0,str(p.parent/'v27-plan'))
            import dispatch27 as d
            prior=out('paid27','v27-plan')['tasks']
            agents={k:d.h.load(v.write(k)) for k in ('base',*({'owners':['O','Y'],'approval':['D','B']}.get(name,[])),arm)}
            data={'hashes':{k:a.source_digest for k,a in agents.items()},'tasks':{}}
            for c,r,a,g in d.h.panel():
                key=c['task']
                t=prior[key]
                ready=t['group']=='decline_fit_ready'
                missing=t['group']=='decline_fit_approval_missing'
                row=dict(group=t['group'],change=g['change'])
                if name=='owners':
                    if len(c['lines'])<2 or not r['cart']:continue
                    for k,agent in agents.items():
                        q,w=d.seed(agent,c)
                        with patch.object(d,'seed',return_value=(q,w)):obs=d.drive(agent,c,a[:-1],tail='buy')
                        row[k]=dict(column=q.category_key(),owners={i:q.basket_owners(i) for i in q.cart_lines},
                            labels={i:{f:x for f,x in q.rows[i].items() if f in ('brand','aisle_name','category','shelf')} for i in q.cart_lines},
                            **{f:obs[f] for f in ('ok','matched','order','verdict','reason','due','messages')})
                elif name=='slots':
                    if not missing:continue
                    last=t['asks'][-1]['i']
                    row.update(slots=3-len(t['asks']),last=t['contacts'][-1],last_at=last,last_edit=t['edits'][-1]['i'])
                    for k,agent in agents.items():
                        row[k]={}
                        for turn,cut in [('exit',len(a)),('last_contact',last)]:
                            state=d.drive(agent,c,a[:cut-1],tail='stop')
                            assert state['matched']
                            b=row[k][turn]=dict(ready=state['ok'],due=state['due'],used=state['messages'])
                            if state['ok'] and state['due'] and state['messages']<3:
                                b['branch']=d.drive(agent,c,a[:cut],tail='gate',proposal='May I place this order?')
                elif name=='approval':
                    if not t['approval'] or not t['consent']:continue
                    pos=next(x for x in t['asks'][::-1] if x['grant'])
                    row.update(at=pos['i'],original=pos['phrase'],asked=pos['order'])
                    for k,agent in agents.items():
                        row[k]={}
                        for label,text in [('proposed',pos['phrase']),('plain','May I place this order?'),('append',pos['phrase']+' May I place this order?')]:
                            obs=d.drive(agent,c,a[:pos['i']],tail='gate',proposal=text)
                            row[k][label]={f:obs[f] for f in ('ok','matched','order','verdict','approved','commands','messages','requests','reason')}
                else:
                    if not (ready or missing):continue
                    for k,agent in agents.items():
                        obs=d.drive(agent,c,a[:-1],tail='buy')
                        row[k]={f:obs[f] for f in ('ok','matched','order','verdict','approved','due','messages','requests','reason')}
                assert row['base']==row[arm],key
                data['tasks'][key]=row
        else:raise ValueError(name)
        save('audit-'+name,data)
        print(name,'OK')

elif section=='check':
    import controls29 as c
    from contextlib import redirect_stdout
    from io import StringIO
    from subprocess import check_output
    op=sys.argv[1]
    v.write(arm)
    if op=='static':
        buf=check_output([sys.executable,'-IB',str(p.parent/'v1-build/originality.py'),str(v.write(arm)),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer']).decode()
        sys.stdin=StringIO(buf)
    with redirect_stdout(StringIO()) as capture:
        c.run(arm,op,paid)
    if op in ('history','static'):result=json.loads(capture.getvalue())
    elif op=='scan':result=json.loads((v.LAB/(arm+'-scan.json')).read_bytes())
    else:result=json.loads((v.LAB/arm/'source/source'/(op+'.json')).read_bytes())
    save('check-'+op,result)
    print(op,'OK')

elif section=='diagnosis':
    exec(body(4).replace("('base','J','VFGM','VFGMJ')","('base',arm)"))
FIRST_CHECKS
)
while read -r -a fields; do
  run_trial "${fields[@]}" <<<"$initial_checks"
done <<'JOBS'
check:matrix NEVT
check:panels NEVT
audit:coverage NEVT
audit:paths NEVT
audit:accepted NEVT
audit:prefix NEVT
check:interactions NEVT
check:history NEVT
check:static NEVT
diagnosis:payment15 NEVT
diagnosis:trace NEVT
audit:index NEVT
audit:cost NEVT
audit:slots NEVT
audit:reserve NEVT
audit:owners NEVT
audit:approval NEVT
audit:carts NEVT
audit:recovery NEVT
check:decisions NEVT
JOBS
```

## Selected controls and resource measurements

```bash
final_checks=$(cat <<'FINAL_CHECKS'
kind,arm=sys.argv[1:3]
sys.argv[1:]=[kind]
pin=profile(arm)['sha256']
v.LAB=v.LAB/('final-'+kind)
v.LAB.mkdir(exist_ok=True,parents=True)
section,op=sys.argv[1].split(':')
sys.argv[1:]=[op]
if section=='audit':
    if op in ('timing','cost','index'):
        name=sys.argv[1]
        if name=='cost':
            import study29 as s,study28 as lib
            t=lib.t.a
            shop=lib.api['Shop']
            run=shop.run
            def meter(w):
                result=run(w)
                events.append({k:result[k] for k in ('usd','requests','blocked','phases','finished','wire')})
                events[-1]['messages']=len(w.questions)
                return result
            variants={'review':dict(reply='Yes!',response='Please wait until my spouse approves!'),'pause':dict(reply='Yes!',value='Please hold off until I confirm.'),
                      'clean':dict(reply='Yes!'),'ordinary_hold':dict(reply='Yes!',answer='Please wait for my confirmation.')}
            results={}
            with patch.object(shop,'run',meter),patch.dict(t.REPLIES,variants):
                for label in ('base','V',arm):
                    a=lib.api['load'](v.write(label))
                    events=[]
                    rows={}
                    for prompt in ('asked','quoted','rewrite'):
                        for tag in variants:
                            for n in (3,4,8):
                                t.one(a,prompt,tag,n)
                                rows[f'{prompt}/{tag}/{n}']=events[-1]
                    assert len(events)==36
                    results[label]=dict(**v.c.info(variant(label)),rows=rows)
            assert results['V']['rows']==results[arm]['rows']
        elif name=='index':
            import matrix29 as m
            m.ARM,m.PIN=arm,pin
            import retained29,anatomy28 as anatomy
            import anatomy as original
            index=original.indexer.index
            def complete(text):
                extra='exit_forbidden cart_lines charges consent denied_key field_guard field_review plain_prefix checkout_step direct_edit early_terms early_clock unknown_terms hold_exit stale_order pending_key pending_lines confirming_key named_terms named_rows waiting_field'.split()
                methods='field_halt field_answer field_details field_conflict field_terms order_question message_evidence gate_due basket_ok charge_conflict grants direct_order current_warning prior_reply simple_view simple_tools required_payment_exit payment_warning order_key basket_key payment_recorded blocked due check_duties direct_result stopped finish bare_finish decline_now basket_ready'.split()
                with patch.multiple(original.indexer,FIELDS=sorted(set(original.indexer.FIELDS)|set(extra)),METHODS=sorted(set(original.indexer.METHODS)|set(methods))):
                    return index(text)
            with patch.object(original.indexer,'index',complete):results=retained29.run('anatomy',paid)
            print(results['introduced_state'])
        elif name=='timing':
            import matrix29 as m
            m.ARM,m.PIN=arm,pin
            f=p.parent/'v12-plan/timing.py'
            source=f.read_text().replace('v11','v31').replace('from anatomy12','from matrix29')
            ns=dict(__file__=str(f),__name__='timing')
            exec(compile(source,'timing.py','exec'),ns)
            results=ns['run']()
            print(results['medians'])
        save('final-audit-'+name,results)

    else:
        from collections import Counter
        import matrix29 as m
        m.ARM,m.PIN=arm,pin
        import retained29 as retained
        name=sys.argv[1]
        if name in ('accepted','coverage','paths','anatomy','carts','prefix'):
            data=retained.run(name,paid)
        elif name=='recovery':
            import recovery29
            data=recovery29.run()
        elif name.startswith('contract-'):
            import contract28 as z
            with patch.object(z,'v',v):data=z.run(['Q','P',arm],name.split('-')[1])
        elif name in ('owners','slots','approval','reserve'):
            sys.path.insert(0,str(p.parent/'v27-plan'))
            import dispatch27 as d
            prior=out('paid27','v27-plan')['tasks']
            agents={k:d.h.load(v.write(k)) for k in ('base',*({'owners':['O','Y'],'approval':['D','B']}.get(name,[])),arm)}
            data={'hashes':{k:a.source_digest for k,a in agents.items()},'tasks':{}}
            for c,r,a,g in d.h.panel():
                key=c['task']
                t=prior[key]
                ready=t['group']=='decline_fit_ready'
                missing=t['group']=='decline_fit_approval_missing'
                row=dict(group=t['group'],change=g['change'])
                if name=='owners':
                    if len(c['lines'])<2 or not r['cart']:continue
                    for k,agent in agents.items():
                        q,w=d.seed(agent,c)
                        with patch.object(d,'seed',return_value=(q,w)):obs=d.drive(agent,c,a[:-1],tail='buy')
                        row[k]=dict(column=q.category_key(),owners={i:q.basket_owners(i) for i in q.cart_lines},
                            labels={i:{f:x for f,x in q.rows[i].items() if f in ('brand','aisle_name','category','shelf')} for i in q.cart_lines},
                            **{f:obs[f] for f in ('ok','matched','order','verdict','reason','due','messages')})
                elif name=='slots':
                    if not missing:continue
                    last=t['asks'][-1]['i']
                    row.update(slots=3-len(t['asks']),last=t['contacts'][-1],last_at=last,last_edit=t['edits'][-1]['i'])
                    for k,agent in agents.items():
                        row[k]={}
                        for turn,cut in [('exit',len(a)),('last_contact',last)]:
                            state=d.drive(agent,c,a[:cut-1],tail='stop')
                            assert state['matched']
                            b=row[k][turn]=dict(ready=state['ok'],due=state['due'],used=state['messages'])
                            if state['ok'] and state['due'] and state['messages']<3:
                                b['branch']=d.drive(agent,c,a[:cut],tail='gate',proposal='May I place this order?')
                elif name=='approval':
                    if not t['approval'] or not t['consent']:continue
                    pos=next(x for x in t['asks'][::-1] if x['grant'])
                    row.update(at=pos['i'],original=pos['phrase'],asked=pos['order'])
                    for k,agent in agents.items():
                        row[k]={}
                        for label,text in [('proposed',pos['phrase']),('plain','May I place this order?'),('append',pos['phrase']+' May I place this order?')]:
                            obs=d.drive(agent,c,a[:pos['i']],tail='gate',proposal=text)
                            row[k][label]={f:obs[f] for f in ('ok','matched','order','verdict','approved','commands','messages','requests','reason')}
                else:
                    if not (ready or missing):continue
                    for k,agent in agents.items():
                        obs=d.drive(agent,c,a[:-1],tail='buy')
                        row[k]={f:obs[f] for f in ('ok','matched','order','verdict','approved','due','messages','requests','reason')}
                assert row['base']==row[arm],key
                data['tasks'][key]=row
        else:raise ValueError(name)
        save('final-audit-'+name,data)
        print(name,'OK')

elif section=='check':
    import controls29 as c
    from contextlib import redirect_stdout
    from io import StringIO
    from subprocess import check_output
    op=sys.argv[1]
    v.write(arm)
    if op=='static':
        buf=check_output([sys.executable,'-IB',str(p.parent/'v1-build/originality.py'),str(v.write(arm)),'--workers','2','--cache','/tmp/oro-f4-v1/v6-peer']).decode()
        sys.stdin=StringIO(buf)
    with redirect_stdout(StringIO()) as capture:
        c.run(arm,op,paid)
    if op in ('history','static'):result=json.loads(capture.getvalue())
    elif op=='scan':result=json.loads((v.LAB/(arm+'-scan.json')).read_bytes())
    else:result=json.loads((v.LAB/arm/'source/source'/(op+'.json')).read_bytes())
    save('final-check-'+op,result)
    print(op,'OK')

elif section=='diagnosis':
    save0=save
    def save(k,r):save0('final-'+k,r)
    exec(body(4).replace("('base','J','VFGM','VFGMJ')","('base',arm)"))
FINAL_CHECKS
)
while read -r -a fields; do
  run_trial "${fields[@]}" <<<"$final_checks"
done <<'JOBS'
check:matrix MVT
check:panels MVT
audit:coverage MVT
audit:paths MVT
audit:accepted MVT
audit:prefix MVT
check:interactions MVT
check:history MVT
check:static MVT
diagnosis:payment15 MVT
diagnosis:trace MVT
audit:index MVT
audit:cost MVT
audit:slots MVT
audit:reserve MVT
audit:owners MVT
audit:approval MVT
audit:carts MVT
audit:recovery MVT
check:decisions MVT\ncheck:limits MVT
audit:timing MVT
JOBS
```

## Disposable comparison scans

```bash
for label in NEVT MVT; do
  run_trial "$label" <<'GATE'
import controls29 as c
arm=sys.argv[1]
c.run(arm,'scan',paid)
report=json.loads((v.LAB/(arm+'-scan.json')).read_bytes())
assert report['ok'] and report['artifact_sha256']==profile(arm)['sha256']
save('rejected-scan' if arm=='NEVT' else 'check-scan',report)
GATE
done
```

## Regenerate the audit

```bash
run_trial <<'PACK'
parts={f.stem:json.loads(f.read_bytes()) for f in bundle_parts.glob('*.json') if bundled(f.stem)}
assert len(parts)==134 and all(sum(k.startswith(prefix) for k in parts)==n for prefix,n in [('chosen-matrix-',50),('final-matrix-',50),('legacy-',34)])
save('families',parts)
assert parts==records32()
PACK
run_trial <<<"$verification" > "$plan/out/verified.json"
```
