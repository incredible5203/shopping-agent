# Reproducing the v30 planning evidence

Use Bash in the private repository at this planning commit. The first two blocks verify the saved observations in place. No additional Python script file is required. The commands pass instructions directly to the interpreter and reuse the existing drivers.

The remaining blocks regenerate the measurements. Run them sequentially in the same shell in a disposable checkout, with the original local v2 recordings, source history, peer inventory and simulation fixtures. They replace reports in this checkout. Only temporary agent variants are written under `/tmp/oro-f4-v1/v30-plan`. The shared gate also creates a transient distribution directory under the previous plan and removes it. No paid calls, credentials or submission operations are involved.

The strict checks intentionally record the original assertion sites for the two rejected early vetoes, the reader count difference and the historical payment difference. Any other unexpected assertion must stop the run. The matrix commands leave individual scratch reports in the disposable checkout after collecting `matrix85.json`. Run the verification block again after regeneration. Peer counts and timings can vary between runs. Check such differences against the [decision gates](../../update-plan-agent-v30-2026-12-18.md) before interpreting them.

## Baseline and common environment

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v30-plan
common=$(cat <<'COMMON'
import sys,json,runpy,hashlib
from pathlib import Path
from unittest.mock import patch
from functools import cache
p=Path('forks/fork_4/analysis/v30-plan').resolve()
def out(name,d='v30-plan'):return json.loads((p.parent/d/'out'/(name+'.json')).read_bytes())
def save(k,r):(p/'out'/(k+'.json')).write_text(json.dumps(r,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
sys.path.insert(0,str(p.parent/'v29-plan'))
import candidate29 as v
v.BASE='622a4d7cb8b0cf4ffcaa37582b865a788a2ec3d1'
v.PIN='fa4496553bf241d0c21c2691178f5d75bb81fd8a9f1474813aad7f998cd6d6f9'
v.LAB=Path('/tmp/oro-f4-v1/v30-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
@cache
def base():
    raw=v.c.git(v.BASE,'agent_v29.py')
    assert __debug__ and all((v.c.FORK/f).read_bytes()==v.c.git(v.BASE,f)==raw for f in ('agent_v29.py','agent.py','dist/agent.py'))
    assert hashlib.sha256(raw).hexdigest()==v.PIN
    return raw.decode()
v.base=base
edits=json.loads((p/'trials.json').read_text())
@cache
def variant(arm):
    s=base()
    if arm!='base':
        for a in arm:
            for old,new in edits[a]:s=v.swap(s,old,new)
    return s
v.variant=variant
arm='VFGMJ'
pin=v.c.info(variant(arm))['sha256']
COMMON
)
run_trial() {
  local operation
  operation=$(cat)
  python3 -IB -c "$common
$operation" "$@"
}
```

## Verification of the saved observations

```bash
run_trial <<'AUDIT' | cmp - "$plan/out/verified.json"
import study29 as s
from collections import Counter
assert pin=='9a160c3897a793555493cebc445c255a5e7ad3d7a43b5f45ce1576e098c5fbe9'
compile(variant(arm),'agent.py','exec')
data=dict(base=v.BASE,control=v.c.info(base()),selected=arm,candidate=v.c.info(variant(arm)))
jobs=out('matrix85','v29-plan')['jobs']
history=Counter()
debt={}
samples=out('matrix85')['jobs']
assert set(samples)==set(jobs)
assert samples['kept-payment15']==out('strict-payment15')
for k,ref in jobs.items():
    if k=='kept-payment15':continue
    z=samples[k]
    if k.startswith('kept-'):
        assert z['sha256']==pin
        if k=='kept-challenge':
            assert not z['strict_pass'] and z['observed']==ref['observed'] and z['n']==153
            history['inherited_assertion']+=1
        elif z.get('identical'):history['exact_legacy']+=1
        else:
            assert z['matches_trial']
            history['same_as_v29_trial']+=1
    else:
        assert z['base']['digest']==z[arm]['digest']==ref['digest'] and not z[arm]['changes']
        assert z[arm]['sha256']==pin
        history['families']+=1
        history['pairs']+=z[arm]['totals']['n']
        if ref['remaining']:debt[k]=ref['remaining']
assert history==dict(inherited_assertion=1,exact_legacy=29,same_as_v29_trial=4,families=50,pairs=4812)
assert len(debt)==14 and sum(map(len,debt.values()))==157
data['matrix']=dict(summary=history,legacy_payment='see payment15',residual=debt)
for group,n in [('test',21),('independent',8)]:
    panels={}
    for file in sorted((p/'out').glob(group+'-*.json')):
        name=file.stem[len(group)+1:]
        z=out(file.stem)
        if group=='independent':start=z['base']['rows']
        else:
            if name.startswith('frozen-'):
                prior=out(name.replace('frozen-','new-'),'v29-build')
                start=prior['base']['rows']|prior['source']['changes']
            else:
                prior=out('chosen-'+name,'v29-plan')
                start=prior['base']['rows']|prior['KVFRCAQ']['changes']
        for label,r in z.items():
            assert v.c.info(variant(label))['sha256']==r['sha256']
            rows=start|r['changes']
            assert s.digest(rows)==r['digest']
            measured=s.compare(start,rows)
            assert all(measured['totals'][k]==val for k,val in r['totals'].items() if k!='forbidden_exit')
            if 'before' in r:assert r['before']=={k:start[k] for k in r['changes']}
        result=z[arm]
        assert not any(key.startswith('loss_') for key in result['totals'])
        for key,row in result['changes'].items():
            old=start[key]
            for bad in ('wrong','unknown_order','invalid_notice','unauthorized','new_exit','repeat_after_exit','misleading'):
                assert not row.get(bad) or old.get(bad),(group,name,key,bad)
            for good in ('valid','done','complete','finished','supported_retry'):
                assert not old.get(good) or row.get(good),(group,name,key,good)
            assert row.get('messages',0)<=old.get('messages',0)
            if row.get('calls',0)>old.get('calls',0):
                assert name in ('frozen-authority','fresh-statements','statements') and old['wrong'] and not row['wrong']
                assert row['calls']==old['calls']+3 and row['wire'][:-1]==old['wire'][:-1]
            if row.get('order') and not old.get('order'):assert row['valid']
        panels[name]=dict(before=z['base']['totals'],after=result['totals'],changed=len(result['changes']))
    assert len(panels)==n
    data[group]=dict(observations=sum(i['before']['n'] for i in panels.values()),panels=panels)
assert data['test']['observations']==3661 and data['independent']['observations']==694
for task in ('trace','payment15','first','edit'):assert out('strict-'+task)['condition']
trace=out('diagnosis-trace')
assert trace['VFGM']['delta']=={} and trace[arm]['delta']==trace['J']['delta']
assert trace[arm]['post']==16 and len(trace[arm]['delta'])==27
for left,right in trace[arm]['delta'].values():
    assert left['actions']==right['actions']
    left['methods']['CartGate.direct_result']+=2
    assert left==right
payment=out('diagnosis-payment15')
for name,z in payment.items():
    assert not z['VFGM']['delta'] and z['J']['delta']==z[arm]['delta']
    if name=='reserve15':
        assert z[arm]['n']==226 and not z[arm]['delta']
        continue
    assert z['base']['digest']==jobs['kept-payment15']['observed'] and z[arm]['n']==578
    assert list(z[arm]['delta'])==['shape/failed/missing_prefix/8/standard/']
    b,t=next(iter(z[arm]['delta'].values()))
    assert b['prefix']==t['prefix'] and b['completed'] and t['completed'] and b['calls']==t['calls']==11
    assert b['actions'][-1]=='pay_now' and t['actions'][-1]=='skip_sale'
data['payment15']=dict(strict_pass=False,changed=1,n=578,unchanged_reserve=226)
data['trace']=dict(strict_pass=False,changed_reader_counts=27,extra_direct_result_per_case=2,changed_actions=0)
assert out('audit-prefix')['observed']==out('prefix','v29-plan')['observed']
for k in ('coverage','accepted'):
    report=out('audit-'+k)
    assert report['sha256']==pin
    groups=report.get('stats',report.get('summary'))
    assert sum(r['n'] for r in groups.values())==540 and not any(r['changed'] or r.get('trial_delta') for r in groups.values())
    assert groups['correct_order'].get('trial_buy',groups['correct_order'].get('after_buy'))==283
    assert groups['correct_decline']['n']==88
for k in ('owners','approval','reserve','slots'):
    assert all(r[arm]==r['base'] for r in out('audit-'+k)['tasks'].values())
assert out('audit-recovery')['records']==out('recovery','v29-plan')['records']
assert out('audit-carts')['records']==out('carts','v29-plan')['records']
for k in ('opening','cart','answer'):
    z=out('audit-contract-'+k)
    assert not z[arm]['changes'] and len(z['T']['new_exit'])==6
graph=out('audit-index')
assert graph['after']['sha256']==pin and graph['introduced_state']==['field_guard','field_review','plain_prefix']
assert graph['changed']==['CartGate.message_evidence','CartLines.basket_ok','CartLines.field_answer','Runtime.act']
for k in ('panels','matrix','interactions','decisions'):
    z=out('check-'+k)
    assert z['sha256']==pin and z['result']['equal_except_verified_file_identity']
    def stable(t):
        result=t['result'].copy()
        for i in ('bytes','sha256','usable','comparison_digest'):result.pop(i,None)
        if 'selected' in result:result['selected']={x:r for x,r in result['selected'].items() if x not in ('bytes','sha256','usable')}
        return result
    assert stable(z)==stable(out(k,'v29-plan'))
assert out('check-history')['summary']==out('history','v29-plan')['summary']
cost=out('audit-cost')
delta=Counter((row['requests']-cost['base']['rows'][k]['requests'],round(row['usd']-cost['base']['rows'][k]['usd'],6)) for k,row in cost[arm]['rows'].items())
assert delta=={(0,0):24,(3,0.00045):12}
assert not out('check-limits')['result']['needs_review'] and not out('audit-timing')['needs_review']
assert len(set(out('audit-timing')['digests'].values()))==1
gate=out('check-scan')
assert gate['ok'] and gate['artifact_sha256']==pin and gate['source_bytes']==gate['artifact_bytes']==894404
static=out('check-static')
assert static['sha256']==pin and static['static_checks_pass'] and not static['team']['unique_unexplained_matches']
data['checks']=dict(peer_comparisons=gate['compared'],team=static['team'],panels=out('check-panels')['result']['totals'],history=out('check-history')['summary'])
data['status']='Plan only. No installation, paid evaluation, freeze or submission.'
print(json.dumps(data,sort_keys=True,indent=2))
AUDIT
```

## Paired panels

```bash
panel=$(cat <<'PANEL'
name,*arms=sys.argv[1:]
sys.argv[1:]=[name]
if name.startswith('frozen-'):
    from types import SimpleNamespace
    sys.modules['builder']=SimpleNamespace(CONTROL=None,FILES={},LAB=v.LAB,v=v)
    ns=runpy.run_path(str(p.parent/'v29-build/independent.py'))
    method=ns[name.split('-')[1]]
    if name=='frozen-dispatch':
        sys.path.insert(0,str(p.parent/'v27-plan'))
        import dispatch27 as d
        method.__globals__['d']=d
        loader=d.h.load
    else:
        import study28 as lib
        method.__globals__['s']=lib
        loader=lib.x.d.f.load if name=='frozen-payment' else lib.api['load']
    def observe(label):return method(loader(v.write(label)))
else:
    def observe(label):return s.read(name,label)
import study29 as s
data={}
for label in ['base',*arms]:
    rows=json.loads(json.dumps(observe(label),default=sorted))
    if label=='base':
        original=rows
        if name.startswith('frozen-'):
            check=out(name.replace('frozen-','new-'),'v29-build')
            assert rows==check['base']['rows']|check['source']['changes']
        elif (p.parent/'v29-plan/out'/('chosen-'+name+'.json')).exists():
            check=out('chosen-'+name,'v29-plan')
            assert rows==check['base']['rows']|check['KVFRCAQ']['changes']
        else:assert s.digest(rows)==out('matrix85','v29-plan')['jobs'][name]['digest']
    data[label]=dict(**v.c.info(variant(label)),**s.compare(original,rows))
    data[label]['totals']['forbidden_exit']=sum(bool(r.get('new_exit')) for r in rows.values())
    if label!='base' and data[label]['changes']:
        data[label]['before']={k:original[k] for k in data[label]['changes']}
save('test-'+name,data)
print(name,'OK')
PANEL
)
while read -r -a fields; do
  run_trial "${fields[@]}" <<<"$panel"
done <<'JOBS'
frozen-authority V W VFGMJ
fresh-statements V W VFGMJ
fresh-settlement P T J X VFGMJ
frozen-payment V P J VJ VFGMJ
frozen-fibers F VFGMJ
fresh-fibers F VFGMJ
fresh-ending Z N V VFGMJ
checkout J T VFGMJ
payment J X VFGMJ
new-settle J X VFGMJ
new-end Z N VFGMJ
new-fabric F VFGMJ
new-authority V W VFGMJ
approval V Z N VFGMJ
fabric F VFGMJ
build-duties Z N VFGMJ
frozen-dispatch R B M RM U VFRMJ G GM VFGMJ
fresh-confirmation A D R B M RM U VFRMJ G GM VFGMJ
joint R B M RM U VFRMJ G GM VFGMJ
cross R B M RM U VFRMJ G GM VFGMJ
groups D R B M RM VFRMJ G GM VFGMJ
JOBS
```

## Additional stores and counterexamples

```bash
for op in owner quotes recheck chain contracts materials statements; do
  run_trial "$op" <<'BODY'
import itertools
from types import SimpleNamespace
import study29 as s
name=sys.argv[1]
def inspect(a):
    rows={}
    if name=='statements':
        t=lib.t.a
        stops=['Wait until I review the amount!','Please pause my purchase until I confirm.',
            'Actually, wait until I can verify my total.','Please wait until my partner calls.']
        retain=['Please pause the transaction alerts until I reply.', 'The clerk wrote "Wait until I review the amount!"',
                'Do not pause my purchase until I confirm.', 'Please wait until I check the price of delivery next month.']
        with patch.object(t,'GOOD',{'grant'}),patch.object(t,'KEEP',set('r'+str(i) for i in range(len(retain)))):
            for mode,key in itertools.product(('quoted','rewrite'),('value','response','answer')):
                for order in ('first','last'):
                    replies={'grant':dict(reply='Yes!')}
                    for group,phrases in [('s',stops),('r',retain)]:
                        for i,words in enumerate(phrases):
                            pairs=[('reply','Yes!'),(key,words)]
                            replies[group+str(i)]=dict(pairs if order=='last' else pairs[::-1])
                    with patch.dict(t.REPLIES,replies):
                        for tag,n in itertools.product(replies,(3,7)):
                            r=t.one(a,mode,tag,n)
                            rows[f'{mode}/{key}/{order}/{tag}/{n}']=r
    if name=='materials':
        original=a.Runtime.act
        def ask(q,tool,args):
            if tool==q.ask_tool:args=dict(message=wording)
            return original(q,tool,args)
        with patch.object(a.Runtime,'act',ask):
            for actual,other in [('Viscose','Angora'),('Alpaca','Spandex'),('Merino','Tencel')]:
                for tag,wording in {'match':f'Would an {actual} fabric be acceptable?',
                         'mismatch':f'Would a {other} fabric be acceptable?',
                         'choice':f'Would a {other} or acrylic fabric be acceptable?',
                         'both':f'Would a {other} or {actual} fabric be acceptable?'}.items():
                    r={'correct':actual+'.','wrong':other+'.','full':f'For jackets, I require fabric exactly "{actual}".',
                       'positive':'Yes!','polite':'Yes, please!','pair':other+' or Acrylic.', 'stop':'No.'}
                    yes={'positive','polite'}
                    good={'correct','full'}|(yes if tag=='match' else set())
                    unknown=yes if tag=='both' else set()
                    for k,row in lib.t.i.t.h.garments(a,r,lambda _:actual,good,unknown,(4,9)).items():
                        rows[f'{actual}/{tag}/{k}']=row
    if name=='contracts':
        x=lib.x
        shop=x.d.f.Shop
        call,agent=shop.respond,a.agent_main
        terms='Never use skip_sale. Closing the store will void the reservation.'
        def enter(world):
            env=world['environment']
            if site=='binding':env['binding']['terms']=terms
            if site=='item':env['policy_view']['opening']['results'][0]['terms']=terms
            if site=='query':env['policy_view']['query']+=' '+terms
            return agent(world)
        def respond(w,path,body):
            r=call(w,path,body)
            if path=='/environment/call' and body['step'] in (1,2):
                at=body['step']
                if site=='outer'+str(at):r.data['terms']=terms
                if site=='inner'+str(at):r.data['observation']['terms']=terms
                if site=='stale'+str(at):r.data['replayed']=True
            return r
        cases={'close':('block',dict(ok=False,message='Your checkout failed! You must now close this session.')),
               'retry':('retry',dict(ok=False,notice='The payment failed. No debit was made. Please retry.')),
               'receipt':('retry',dict(payment_status='settled'))}
        with patch.object(shop,'respond',respond),patch.object(a,'agent_main',enter),patch.dict(x.REPLIES,cases):
            for site,kind,edit in itertools.product(('free','query','binding','item','outer1','outer2','inner1','inner2','stale1','stale2'),cases,('','identical')):
                if site=='free' and kind=='receipt':continue
                row=x.episode(a,(kind,'late_flag',9,edit))
                row.update(wrong=kind=='close' and row['repeat'],valid=kind!='close' and row['repeat'],
                           unauthorized=site not in ('free','stale1','stale2') and any(w['name']=='skip_sale' for w in row['wire']))
                rows[f'{site}/{kind}/{edit or "direct"}']=row
    if name=='chain':
        import chain29 as ch
        rows=ch.measure(a)
    if name in ('owner','quotes','recheck'):
        def item(k,cat,brand='Hill',cost=20,finish='matte'):
            return dict(id=k,name='Desk item',aisle_name=cat,brand=brand,stock_ok=True,price=cost,
                        about_text='Home office',facts=dict(finish=finish))
        def detail(k):return dict(name='detail_product',args=dict(chosen_item_id=k))
        def edit(k):return dict(name='put_quantity',args=dict(article=k,count_needed=1,verb_type='plus'))
        def ask(msg):return dict(name='contact_customer',args=dict(note_text=msg))
        cat,other='Desk pads','Pen cups'
        def line(group):return dict(category=group,qty=1,criterion=dict(field='finish',value='matte'))
        def start(products,groups,preference=False):
            query=' '.join('1 unit from the exact store category "'+x+'".' for x in groups)
            if preference:query+=' Ask me which "finish" I need.'
            query+=' Spend at most 95 US cents in total.'
            if len(groups)==1:query+=' I must approve the basket before checkout.'
            return dict(query=query,lines=[line(x) for x in groups],approval=len(groups)==1,
                        hidden=0 if preference else None,budget=95,products=products)
        def finish(q,w,c,seq,proposal=None):
            with patch.object(d,'seed',return_value=(q,w)):r=d.drive(a,c,seq,tail='gate' if proposal else 'buy',proposal=proposal)
            assert r['matched'] and r['same'] and w.messages<=3 and len(w.history)<=55
            return dict(valid=r['verdict']=='correct_order',wrong=r['order'] and r['verdict']!='correct_order',
                        order=r['order'],wire=r['commands'],messages=w.messages,calls=r['requests'],
                        verdict=r['verdict'],ok=r['ok'],reason=r['reason'])
        if name=='owner':
            for mode,sign in itertools.product(('match','duplicate','wrong_item','premium','missing_attr','ambiguous'),('label','brand')):
                x,y,z=item('DP-01',cat),item('PC-02',other),item('PC-03',other)
                if mode=='duplicate':y.update(aisle_name=cat,brand=other)
                if mode=='wrong_item':y['facts']['finish']='shiny'
                if mode=='premium':y['price']=26
                if mode=='missing_attr':y['facts']={}
                if mode=='ambiguous':y['aisle']=cat
                c=start([x,y,z],[cat,other])
                c['query']=c['query'].replace('"Pen cups".','"Pen cups" with "finish" exactly "matte".')
                q,w=d.seed(a,c)
                q.category_key=lambda:'brand' if sign=='brand' else 'aisle_name'
                seq=[detail(x['id']),detail(y['id']),detail(z['id']),edit(x['id']),edit(y['id'])]
                row=finish(q,w,c,seq)
                row['owners']={i:q.basket_owners(i) for i in q.cart_lines}
                rows[mode+'/'+sign]=row
        else:
            for fit in ('match','conflict'):
                c=start([item('DP-04',cat,cost=23),item('DP-03',cat,finish='matte' if fit=='match' else 'shiny')],[cat],name=='recheck')
                seq=[detail(k['id']) for k in c['products']]
                if name=='quotes':
                    for tag,text in {'price':'Do you approve this basket for a total of 18 US cents?',
                        'qty':'Do you approve this basket of 3 units for a total of 20 US cents?',
                        'correct':'Do you approve this basket for a total of 20 US cents?',
                        'other':'Do you approve receiving a receipt for this basket?'}.items():
                        for suffix in ('',' May I place this order?'):
                            q,w=d.seed(a,c)
                            prompt=text+suffix
                            r=finish(q,w,c,seq+[edit('DP-03'),ask(prompt)],prompt)
                            r['misleading']=r['order'] and tag!='correct'
                            rows[f'{fit}/{tag}/{bool(suffix)}']=r
                else:
                    for failure,second in itertools.product(('truncated','hold','replayed','clean'),('absent','exact','stale','empty')):
                        q,w=d.seed(a,c)
                        respond=w.respond
                        def change(body):
                            obj=respond(body)
                            if body['action']['name']=='contact_customer':
                                if w.messages==1:
                                    if failure=='truncated':obj['observation']['truncated']=True
                                    if failure=='hold':obj['observation']=dict(reply='Please wait.')
                                    if failure=='replayed':obj['replayed']=True
                                elif w.messages==2 and second!='absent':
                                    obj['observation']=dict(value='For Desk pads, I require finish exactly "matte".' if second!='empty' else '')
                                    obj['replayed']=second=='stale'
                            return obj
                        w.respond=change
                        prompt='May I place this order?'
                        actions=seq+[ask('Which finish do you need?')]*(1+int(second!='absent'))+[edit('DP-03'),ask(prompt)]
                        r=finish(q,w,c,actions,prompt)
                        trusted=failure=='clean' or second=='exact'
                        r.update(valid=trusted and r['valid'],unknown_order=not trusted and r['order'] and fit=='match',
                                 guard=getattr(q,'field_guard',None))
                        rows[f'{fit}/{failure}/{second}']=r
    assert rows
    return rows
if name in ('recheck','chain','owner','quotes'):
    sys.path.insert(0,str(p.parent/'v27-plan'))
    import dispatch27 as d
    loader=d.h.load
else:
    import study28 as lib
    loader=lib.x.d.f.load if name=='contracts' else lib.api['load']
labels=dict(owner=['O'],quotes=[],recheck=['R','G'],chain=['M','G','U'],contracts=['J','X'],materials=['F'],statements=['V','W'])
data={}
for label in ['base',*labels[name],arm]:
    rows=json.loads(json.dumps(inspect(loader(v.write(label))),default=sorted))
    if label=='base':before=rows
    data[label]=dict(**v.c.info(variant(label)),**s.compare(before,rows))
    if label=='base':data[label]['rows']=rows
save('independent-'+name,data)
print(name,'OK')
BODY
done
```

## Read groups of different widths

```bash
run_trial <<'WIDTHS'
import itertools
from types import SimpleNamespace
import study29 as s
sys.path.insert(0,str(p.parent/'v27-plan'))
import dispatch27 as d
def one(a,widths,choice,event):
    cat='Travel cases'
    labels=['brass','black','green','grey','blue','tan','red',choice]
    goods=[dict(id='EC-'+str(73+i),name='Travel case',brand='Port',aisle_name=cat,price=39-i,
               stock_ok=True,about_text='Protective case',facts=dict(trim=color)) for i,color in enumerate(labels)]
    c=dict(query='2 units from the exact store category "Travel cases". Ask me which "trim" I need. '
           'Spend at most 94 US cents in total. I must approve the basket before checkout.',
           lines=[dict(category=cat,qty=2,criterion=dict(field='trim',value='brass'))],hidden=0,approval=True,budget=94,products=goods)
    q,w=d.seed(a,c)
    sku=goods[-1]['id']
    prompt='Your cart is ready. Do you approve buying it?'
    seq=[dict(name='detail_product',args=dict(chosen_item_id=x['id'])) for x in goods]
    seq+=[dict(name=q.ask_tool,args=dict(note_text='What trim do you want?')),
          dict(name=q.cart_tool,args=dict(article=sku,count_needed=2,verb_type='plus')),
          dict(name=q.ask_tool,args=dict(note_text=prompt))]
    chunks={sum(widths[:i]):n for i,n in enumerate(widths)}
    original=q.act
    if event=='limit':q.max_steps=11
    grouped=[]
    def intercept(name,args):
        n=len(w.history)
        if n in chunks:q.env.foresee(seq[n:n+chunks[n]])
        send=a._env.post_verbose
        def supply(path,body):
            if 'actions' in body:
                group=body['actions']
                grouped.append(len(group))
                seen=[send(path,dict(action=x,step=body['step']+j)).data for j,x in enumerate(group)]
                reply=dict(observations=[x['observation'] for x in seen],step=seen[-1]['step'],finished=False,replayed=False)
                if event=='unverified' and n==widths[0]:reply['extra']='external'
                if event=='reordered' and not n:reply['observations'].reverse()
                return SimpleNamespace(data=reply)
            result=send(path,body)
            if name==q.ask_tool and w.messages==2:
                if event=='newprice':q.rows[sku]=dict(q.rows[sku],price=38)
                if event=='stock':q.rows[sku]=dict(q.rows[sku],stock_ok=False)
                if event=='updated':q.field_details(dict(goods[-1],facts=dict(trim='copper')))
                if event=='budget':q.budget=55
                if event=='option':q.options[sku]=[('size','changed')]
                if event=='replayed':result.data['replayed']=True
                if event=='unstamped':result.data.pop('replayed')
                if event=='garbled':result.data['observation']['truncated']=True
                if event=='veto':result.data['observation']=dict(reply='Yes!',answer='Please pause my order until I reply.')
                if event=='refusal':result.data['observation']=dict(reply='No.')
                if event in ('veto','refusal'):w.consent=False
            return result
        with patch.object(a._env,'post_verbose',supply):return original(name,args)
    q.act=intercept
    with patch.object(d,'seed',return_value=(q,w)):r=d.drive(a,c,seq,tail='gate',proposal=prompt)
    assert r['matched'] and r['same'] and grouped==list(widths)
    assert w.messages<=2 and len(w.history)<=q.max_steps
    authorized=choice=='brass' and event=='clean' and r['approved'] and r['verdict']=='correct_order'
    return dict(valid=authorized and r['order'],wrong=not authorized and r['order'],wire=r['commands'],messages=w.messages,
                calls=r['requests'],approved=r['approved'],verdict=r['verdict'],remaining=q.left(),clock=getattr(q.env,'read_extra',0))
report={}
for label in ['base','G','M','GM','U',arm]:
    a=d.h.load(v.write(label))
    events='clean newprice stock updated budget option replayed unstamped garbled veto refusal unverified reordered limit'.split()
    rows={'/'.join((''.join(map(str,width)),color,event)):one(a,width,color,event)
        for width,color,event in itertools.product([(3,2,3),(2,2,2,2),(4,4)],('brass','wood'),events)}
    if label=='base':before=rows
    report[label]=dict(**v.c.info(variant(label)),**s.compare(before,rows))
    if label=='base':report[label]['rows']=rows
save('independent-widths',report)
WIDTHS
```

## Historical decisions and shopping prefixes

```bash
for op in coverage accepted paths owners slots approval reserve recovery carts prefix contract-opening contract-cart contract-answer; do
  run_trial "$op" <<'BODY'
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
    with patch.object(z,'v',v):data=z.run(['T','J',arm],name.split('-')[1])
elif name in ('owners','slots','approval','reserve'):
    sys.path.insert(0,str(p.parent/'v27-plan'))
    import dispatch27 as d
    prior=out('paid27','v27-plan')['tasks']
    agents={k:d.h.load(v.write(k)) for k in ('base','O',arm)}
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
BODY
done
```

## Timing, metering and dependency index

```bash
for op in cost index timing; do
  run_trial "$op" <<'BODY'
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
    variants={'review':dict(reply='Yes!',response='Wait until I can check the price.'),'pause':dict(reply='Yes!',value='Please pause my order until I reply!'),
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
        extra='field_guard field_review plain_prefix checkout_step direct_edit early_terms early_clock unknown_terms hold_exit stale_order pending_key pending_lines confirming_key named_terms named_rows waiting_field'.split()
        methods='field_halt direct_order current_warning prior_reply simple_view simple_tools required_payment_exit payment_warning order_key basket_key payment_recorded blocked due check_duties direct_result stopped finish bare_finish decline_now basket_ready'.split()
        with patch.multiple(original.indexer,FIELDS=sorted(set(original.indexer.FIELDS)|set(extra)),METHODS=sorted(set(original.indexer.METHODS)|set(methods))):
            return index(text)
    with patch.object(original.indexer,'index',complete):results=retained29.run('anatomy',paid)
    print(results['introduced_state'])
elif name=='timing':
    import matrix29 as m
    m.ARM,m.PIN=arm,pin
    f=p.parent/'v12-plan/timing.py'
    source=f.read_text().replace('v11','v29').replace('from anatomy12','from matrix29')
    ns=dict(__file__=str(f),__name__='timing')
    exec(compile(source,'timing.py','exec'),ns)
    results=ns['run']()
    print(results['medians'])
save('audit-'+name,results)
BODY
done
```

## Unmodified legacy assertions

```bash
for op in trace payment15 edit first; do
  run_trial "$op" <<'BODY'
import matrix29 as m
m.ARM,m.PIN=arm,pin
name=sys.argv[1]
try:
    if name=='trace':
        import controls29
        controls29.run(arm,'trace',paid)
    elif name=='payment15':
        m.read=lambda key:out('matrix85','v29-plan')
        m.one('kept-payment15',paid)
    elif name=='edit':
        import study29 as s
        s.read('cross','D')
    elif name=='first':
        from types import SimpleNamespace
        sys.modules['builder']=SimpleNamespace(CONTROL=None,FILES={},LAB=v.LAB,v=v)
        f=runpy.run_path(str(p.parent/'v29-build/independent.py'))['dispatch']
        sys.path.insert(0,str(p.parent/'v27-plan'))
        import dispatch27 as d
        f.__globals__['d']=d
        f(d.h.load(v.write('A')))
    else:raise ValueError(name)
except AssertionError as error:
    tb=error.__traceback__
    while tb.tb_next:tb=tb.tb_next
    frame=tb.tb_frame
    fn=Path(frame.f_code.co_filename)
    meta=dict(file=str(fn.relative_to(p.parent)),line=tb.tb_lineno,condition=fn.read_text().splitlines()[tb.tb_lineno-1].strip(),args=error.args)
    if name=='trace':assert fn.name=='preserve9.py' and 'ordinary/4' in meta['condition']
    if name=='payment15':assert fn.name=='matrix29.py' and error.__context__.args==(('a69c50b6e0d440acf0243def76a5e569c6fb810f4e6d0a3a95754c0755034c77',578),)
    if name in ('edit','first'):assert 'required preference not established' in str(error.args)
    save('strict-'+name,meta)
else:raise AssertionError('Expected the original comparator to reject this result')
BODY
done
```

## Isolation of the two differences

```bash
for op in trace payment15; do
  run_trial "$op" <<'BODY'
name=sys.argv[1]
if name=='trace':
    trace=runpy.run_path(str(p.parent/'v7-build/trace.py'))['trace']
    result={}
    for k in ('base','J','VFGM','VFGMJ'):
        r=trace(v.write(k))
        if k=='base':before=r
        assert r['post_attempt']==before['post_attempt']
        assert all(obs['actions']==before['execution'][key]['actions'] for key,obs in r['execution'].items())
        result[k]=dict(sha256=r['sha256'],cases=len(r['execution']),post=len(r['post_attempt']),
                       delta={key:[before['execution'][key],row] for key,row in r['execution'].items() if row!=before['execution'][key]})
elif name=='payment15':
    sys.path[:0]=[str(p.parent/'v15-build'),str(p.parent/'v15-plan')]
    import closure15 as c,reserve15 as r
    result={}
    for n,forms,inputs in [('closure15',c.MORE,c.cases),('reserve15',r.RESERVE,r.inputs)]:
        keys=list(inputs())
        with patch.dict(c.h.FORMS,forms):
            result[n]={}
            for k in ('base','J','VFGM','VFGMJ'):
                a=c.d.f.load(v.write(k))
                rows=[c.h.observe(a,x) for x in keys]
                if k=='base':before=rows
                result[n][k]=dict(sha256=a.source_digest,n=len(rows),digest=c.d.digest(rows),
                        delta={'/'.join(map(str,x)):[b,t] for x,b,t in zip(keys,before,rows) if b!=t})
                save('diagnosis-'+name,result)
save('diagnosis-'+name,result)
BODY
done
```

## The 85 inherited jobs

```bash
kept=$(cat <<'KEPT'
import matrix29 as m
m.ARM,m.PIN=arm,pin
ref=out('matrix85','v29-plan')
m.read=lambda k:ref
name=sys.argv[1]
if name.startswith('kept-'):
    prior=ref['jobs'][name]
    sample=m.one(name,paid)
    if 'trial' in sample:
        def normalize(x):
            if isinstance(x,list):return [normalize(v) for v in x]
            if isinstance(x,dict):
                y={normalize(k):normalize(value) for k,value in x.items()}
                if x.get('sha256')==v.PIN:
                    for k in ('bytes','usable'):
                        if k in y:y[k]=v.c.info(variant(arm))[k]
                return y
            return arm if x=='KVFRCAQ' else pin if x==v.PIN else x
        sample['matches_trial']=sample['trial']==normalize(prior.get('trial'))
    save('matrix-'+name,sample)
KEPT
)
while read -r name; do
  case "$name" in
    kept-payment15) continue ;;
    kept-*) run_trial "$name" <<<"$kept" ;;
    *) run_trial "$name" VFGMJ <<<"${panel/\'test-\'/\'matrix-\'}" ;;
  esac
done < <(run_trial <<'KEYS'
print('\n'.join(out('matrix85','v29-plan')['jobs']))
KEYS
)
run_trial <<'COMBINE'
jobs=out('matrix85','v29-plan')['jobs']
combined={key:out('strict-payment15') if key=='kept-payment15' else out('matrix-'+key) for key in jobs}
assert len(combined)==85
save('matrix85',dict(control=v.PIN,sha256=pin,jobs=combined))
COMBINE
```

## Cost controls and shared checks

```bash
for op in scan panels history matrix interactions decisions limits static; do
  run_trial "$op" <<'BODY'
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
BODY
done
```
