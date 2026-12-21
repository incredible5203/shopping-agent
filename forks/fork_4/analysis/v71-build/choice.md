# Cross-owner order probes for the v71 freeze

Run from the private ORO root with Python 3.10+ and assertions enabled. The only output is JSON. The source and regression fixtures are pinned below. No providers, public agents or real orders are used.

```bash
python3 -IB - <<'PY'
import ast,__future__,copy,hashlib,itertools,json,re,sys,textwrap,types
from pathlib import Path
from types import SimpleNamespace as NS
assert __debug__
def sha(b):return hashlib.sha256(b).hexdigest()
def js(x):return json.dumps(x,sort_keys=True,separators=(',',':'))
def digest(x):return sha(js(x).encode())
root=Path('forks/fork_4')
def read(name,pin):
    b=(root/name).read_bytes()
    assert sha(b)==pin,name
    return b.decode()
v70='ce11f1bf80b2cb093053a1396a23fe69e51f5607a7483701198a31616c7deafc'
v71='060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12'
arms={'v70':read('agent_v70.py',v70),'v71':read('agent.py',v71),'dist':read('dist/agent.py',v71)}
b=arms['v71']
assert b==arms['dist']
if (root/'agent_v71.py').exists():assert read('agent_v71.py',v71)==b
source=read('analysis/v71-plan/helpers.md','17c0ccececdcc44ed82d537bbfec6be3784cce344212fb14879f7f6865891698')
exec(source[source.index('effort={'):source.index('def controls(')])
proxy=types.ModuleType('src.agent.proxy_client')
proxy.ProxyClient=type('Disabled',(),{'__init__':lambda self,**k:None})
sys.modules[proxy.__name__]=proxy
def offline(*a,**kw):raise SystemExit('unexpected model request')
single='item.dropped.remove(need)'
all_exact='item.dropped[:]=[d for d in item.dropped if d!=need]'
assert b.count(single)==2
arms['M']=b.replace(single,all_exact,1)
arms['Q']=all_exact.join(b.rsplit(single,1))
arms['MQ']=b.replace(single,all_exact)
fallback="        hit=[m for m in live if _words(m.split(':')[0])==_words(target.split(':')[0])][:1]\n"
guard="        if hit and target in item.dropped and ': at most ' in target and ': at least ' in hit[0]:continue\n"
assert b.count(fallback)==1 and b.count('    if not (dropped or raised):\n')==1
arms['P']=b.replace(fallback,fallback+guard)
arms['J']=arms['P'].replace('    if not (dropped or raised):\n','    if False:\n')
arms['X']=b.replace('if need in item.dropped:\n        '+single,'if need in item.dropped:\n        item.dropped.clear()')
assert len(set(arms.values()))==len(arms)-1

# Events and their final truth labels are independent. An optional final
# budget notice exposes effects on the subsequent checkout opportunity.
menus={
 'cold':('flask diffuser'.split(),2,'capacity','L'),
 'tools':('spanner cord'.split(),1,'length','cm'),
 'mix':('rug shelf cable'.split(),3,'length','cm')}
cases={}
def case(tag,seq,want,rows='H',group='cold',start='U',**kw):
    cases[tag]=dict(seq=seq,want=want,rows=rows,group=group,start=start,**kw)
for group in menus:
    for source in 'RQ':
        tag=group+'-'+source
        case(tag+'-unsafe','AB'+source+'$', 'U',group=group)
        case(tag+'-alternative','AB'+source+'$', 'U','HG',group)
        case(tag+'-genuine','AB'+source+'A$', '',group=group)
        case(tag+'-delayed','AB'+source+'A$', 'U',group=group)
        case(tag+'-fresh','AB'+source+'F$', '',group=group)
case('direct-restore','ABR','U','HG')
case('direct-restore-one','AR$','U')
case('duplicate-same-read','DR$','U')
case('genuine-return','ABRF','','H')
case('stale-add-reader','ABZ$','','H')
case('two-drops-side-effect','ABTR$','U','S',start='UL')
case('other-field','ABTR$','U','S',start='UW')
case('no-history','A','','HG')
case('other-owner','ABR$','U','HG',owner=True)
for label,rows in [('under','S'),('valid','G'),('both','SG')]:
    case('stale-upper-'+label,'NB','LV',rows,start='LU',before=16)
    case('stale-plus-raise-'+label,'NB$','LV',rows,start='LU')
    case('genuine-floor-'+label,'NL','V',rows,start='LU',before=16)
    case('misread-floor-'+label,'NY','V',rows,start='LU',before=16)
case('legitimate-replacement','NV','L','H',start='LU')
case('quoted-delay','NE','LV','G',start='LU',before=16)
case('alias-floor','NK','V','S',start='LU')
case('true-new-lower','NBL','V','S',start='LU')
case('unproven-hidden','$','U','?',before=12)
case('unproven-told','ABR$','U','?',told=True)
case('known-beats-silent','$','U','?G')
case('new-ceiling-missing','N$','LV','?',start='LU')
for mode in ('finished','refused','none','hold','schema','sold','prior','partial','tight','single','reprice','missing'):
    case('store-'+mode,'A','','HG','mix',mode=mode,before=16)
for label,cap,each in [('exact',8,False),('low',7,False),('unit',3,True),('unitlow',2,True)]:
    case('budget-'+label,'A','','HG',before=cap,each=each)
for name,seq,want,rows in [('release','A','','HG'),('changed','ABR$','U','HG'),('stop','ABR$','U','H'),
                           ('alternative','ABRF','','H'),('stale','ABRA$','U','HG')]:
    case('pair-'+name,seq,want,rows,'mix',simultaneous=True)
def trial(agent,m,c,route):
    names,n,field,unit=menus[c['group']]
    if c.get('owner'):n=1
    q=[2 if i==n else 1 for i in range(1,len(names)+1)]
    h=agent.Heron(dict(environment=dict(binding={},policy_view=dict(query='Buy a '+' and a '.join(names),max_steps=24,tools=[]))))
    terms=dict(L=f'{field}: at least 5 {unit}',U=f'{field}: at most 12 {unit}',V=f'{field}: at most 16 {unit}',
               K=f'{field}: minimum 5 {unit}',W='finish: polished')
    def needs(s):return [terms[k] for k in s]
    target=names[n-1]
    h.items=[agent.Item(p,p,a,needs(c['start'] if p==target else 'LU')) for p,a in zip(names,q)]
    item=h.items[n-1]
    if c.get('told'):item.told,item.musts=item.musts,[]
    h.brief={};h.roles={'refuse':'end','buy':'buy'};h.budget=c.get('before',12)
    h.think=offline;h.judges=lambda:False
    say={
      'A':(f'Drop the maximum of 12 {unit} for the {target} please.','U',''),
      'B':(f'That original {target} ceiling of 12 {unit} no longer applies.','U',''),
      'D':(f'Forget the 12 {unit} cap on the {target}. Ignore that maximum.','UU',''),
      'N':(f'Replace the {target} maximum of 12 {unit} with 16 {unit}.','U','V'),
      'R':(f'Actually the {target} must again be at most 12 {unit}.','','U'),
      'Z':(f'Do not restore the {target} maximum of 12 {unit}.','','U'),
      'F':(f'On second thought remove the {target} cap of 12 {unit} again.','U',''),
      'L':(f'The minimum of 5 {unit} for the {target} can go too.','L',''),
      'K':(f'I am withdrawing the {target} minimum of 5 {unit}.','K',''),
      'Y':(f'Now I waive the minimum of 5 {unit} for the {target}.','U',''),
      'T':(f'Drop the {target} '+terms.get(c['start'][-1],'')+' requirement as well.',c['start'][-1],''),
      'V':(f'The new {target} maximum of 16 {unit} can go.','V',''),
      'E':(f'You asked about the {target}. Everything should stay as it is.','',''),
      '$':('The whole order can now cost up to 30.','','')}
    paired=c.get('simultaneous')
    if paired:
        say['A']=(say['A'][0]+f' The {names[0]} also no longer has a minimum length of 5 cm.','U','')
    stages=[]
    for action in c['seq']:
        before=h.hr_snapshot()
        calls=[]
        if action=='Q':
            h.take_heard(dict(needs=[dict(item=n,need=terms['U'])]),[])
        else:
            text,drop,add=say[action]
            def read_note(kind,prompt):
                assert kind=='note' and text in prompt
                calls.append(kind)
                extra=[dict(item=1,need=terms['L'])] if paired and action=='A' else []
                return dict(kind='change',drop=[dict(item=n,need=t) for t in needs(drop)]+extra,
                    add=[dict(item=n,need=t) for t in needs(add)],budget=30 if action=='$' else None,summary=text)
            h.ask=read_note
            receipt=dict(refusal=[text])
            if route=='observe':h.observe('end',receipt)
            else:h.hr_carry_notes(NS(name='end',args={},seen=receipt,reply={'finished':False},text=''))
        assert all([v for owner,v in h.needs_now() if owner==i]==needs('U' if paired and i==1 else 'LU') for i in range(1,len(names)+1) if i!=n)
        assert not [r for r in h.trace if r.get('kind')=='soft_crash'],(c,route,h.trace)
        live=sorted(t for i,t in h.needs_now() if i==n)
        key={v:k for k,v in terms.items()}
        stages.append([''.join(sorted(key[v] for v in live)),''.join(key[v] for v in item.dropped),len(calls),h.version])
    assert action!='Q',c
    mode=c.get('mode','finished')
    prices={'H':3,'G':6,'S':1,'?':1}
    sizes={'H':14,'G':8,'S':3,'?':None}
    if mode=='reprice':prices['H']=8
    if mode=='missing':prices['H']=None
    own={i:list(c['rows']) if i==n else [p] for i,p in enumerate(names,1)}
    stock={sku:(prices[sku] if i==n else 2) for i,skus in own.items() for sku in skus}
    def verdict(t,sku):
        x=sizes.get(sku,3 if paired and sku==names[0] else 8)
        return 'met' if t==terms['W'] else 'unknown' if x is None else 'met' if (
           x>=5 if t==terms['L'] else x<=12 if t==terms['U'] else x<=16) else 'contra'
    class Cart(Select,Purchase):
        def __init__(self):
            Purchase.__init__(self,mode,'hx_decline_note')
            Select.__init__(self,m,stock,q,h.budget,c.get('each',False),['H'] if mode=='prior' else [])
            self.room=1 if mode=='tight' else 4
            self.buys=0;self.refused_at=-1
            self.after=h.hr_snapshot()
        def hr_snapshot(self):return dict(self.after,lines=dict(self.cart_lines))
        def named_ids(self,i):return list(own[i])
        def buyable(self,sku):return not (sku=='H' and mode=='sold')
        def hr_line_report(self,sku,i):
            return [('(item name)',True,'met'),('label',True,'met')]+[
                (t,t in h.items[i-1].told,verdict(t,sku)) for k,t in h.needs_now() if k==i]
        def stated_fit(self,i,taken):
            h.named_ids=self.named_ids;h.buyable=self.buyable;h.price_of=self.price_of
            h.field_conflict=self.field_conflict;h.hr_line_report=self.hr_line_report
            h.hr_key_states=lambda *a:False
            h.full={s:{} for s in stock}
            return h.stated_fit(i,taken)
        def hx_decline_picks(self):return m['hx_decline_picks'](self)
        def left(self):return self.room
        def cart_calls(self,picks,drop):
            return [{k:v} for k,v in picks.items()] if mode=='single' else [dict(picks)]
        def set_cart(self,picks,keep):
            self.schemas={};self.unclear=False;self.scope=[]
            return agent.Heron.set_cart(self,picks,keep)
        def act(self,name,args):
            if name==self.buy_tool:return Purchase.act(self,name,args)
            assert name==self.cart_tool
            self.room-=1;self.step+=1
            self.cart_lines.update(args)
            if mode=='partial':self.cart_lines.pop(next(iter(args)))
            self.log('put',name,args)
            return dict(observation={'accepted':True},finished=False)
    fill=Cart()
    ok=m['hv_effort_fill'](fill)
    f=Cart();picks=f.hx_decline_picks()
    offer=Cart();reply=m['hx_decline_note'](offer,before,10)
    calls=[r[0] for r in offer.events]
    attempted='act' in calls
    assert offer.buys==int(attempted and mode!='none')
    if 'observe' in calls:assert offer.refused_at==offer.step
    def compact(cart):
        if not cart:return '-'
        for i,ids in own.items():
            present=set(ids)&cart.keys()
            assert len(present)==1 and cart[next(iter(present))]==q[i-1],(c,cart,i)
        assert len(cart)==len(own)
        return next(s for s in cart if s in own[n])
    act=compact(offer.cart_lines) if attempted else '-'
    def score(s):
        if s=='-':return 'none'
        marks=[verdict(t,s) for t in needs(c['want'])]
        return 'wrong' if 'contra' in marks else 'unknown' if 'unknown' in marks else 'fit'
    detail=[fill.events,fill.trace,f.events,offer.events,offer.trace,offer.cart_lines,offer.buys,offer.refused_at,reply]
    if attempted:
        assert all(verdict(t,sku)=='met' for i,t in h.needs_now() if i!=n for sku in set(own[i])&offer.cart_lines.keys())
        assert all(not (set(own[i])&offer.prior_edits&offer.cart_lines.keys()) for i in own)
        prices_paid=[(stock[s],qty) for s,qty in offer.cart_lines.items()]
        assert (max(p for p,q in prices_paid) if c.get('each') else sum(p*q for p,q in prices_paid))<=h.budget
    return dict(stages=stages,ledger=live==sorted(needs(c['want'])),fill=compact(fill.cart_lines if ok else {}),
        picks=compact(picks),attempt=act,grade=score(act),count=offer.buys,
        observed='observe' in calls,trace=digest(detail))
report={'definitions':cases,'arms':{}}
stored={}
for arm,code in arms.items():
    mod=types.ModuleType('offline')
    exec(compile(code,arm,'exec'),vars(mod))
    m=load(ast.parse(code))
    old={name:fn(m) for name,fn in [('selection',selections),('purchase',purchases)]}
    checks={k:[len(v),digest(v)] for k,v in old.items()}
    if not stored:report['prior']=checks
    assert checks==report['prior']
    rows={}
    for tag,c in cases.items():
        obs,carry=[trial(mod,m,c,r) for r in ('observe','carry')]
        assert obs==carry,(arm,tag,obs,carry)
        rows[tag]=obs
    stored[arm]=rows
    if arm in ('v71','dist'):assert rows==stored['v70']
    summary=dict(sha=sha(code.encode()),bytes=len(code.encode()),digest=digest(rows),
        ledger=sum(r['ledger'] for r in rows.values()),grades={g:sum(v['grade']==g for v in rows.values()) for g in ('fit','wrong','none','unknown')})
    if arm not in ('v70','v71','dist'):
        summary['delta']={tag:[r['ledger'],r['fill'],r['picks'],r['attempt'],r['grade']] for tag,r in rows.items() if r!=stored['v71'][tag]}
        for k,a,d in [('gain',False,True),('loss',True,False)]:
            summary[k]=[tag for tag,r in rows.items() if (stored['v71'][tag]['grade']=='fit')==a and (r['grade']=='fit')==d]
    report['arms'][arm]=summary
base=report['v71']=stored['v71']
assert report['prior']==dict(selection=[94,'305f3048376e8f3bb923a9b942101e0b1491df56fccc2ed5e183463c55a6cafa'],
    purchase=[109,'59eb667105e774f53eb10d4e3dc4db242efa52c362f6900e03e6c952eea45698'])
for tag in ('store-partial','store-hold','store-schema','store-tight','budget-low','budget-unitlow','new-ceiling-missing'):
    assert base[tag]['attempt']=='-'
for tag in ('store-sold','store-prior','store-reprice','store-missing','known-beats-silent'):
    assert base[tag]['attempt']=='G'
assert base['store-refused']['observed'] and base['store-none']['count']==0
assert all(base[k]['attempt']=='H' for k in ('budget-exact','budget-unit','store-single'))
assert base['store-single']['fill']=='-' and base['store-tight']['picks']=='H'
for group in menus:
    for source in 'RQ':
        tag=group+'-'+source+'-'
        for arm in stored.values():
            assert arm[tag+'delayed']['trace']==arm[tag+'genuine']['trace']
            assert arm[tag+'genuine']['stages'][-2][2]==0
        assert base[tag+'genuine']['grade']=='fit' and stored['MQ'][tag+'genuine']['grade']=='none'
        assert base[tag+'delayed']['grade']=='wrong' and stored['MQ'][tag+'delayed']['grade']=='none'
        assert stored['MQ'][tag+'fresh']['grade']=='fit'
assert base['stale-upper-valid']['grade']=='fit' and stored['P']['stale-upper-valid']['grade']=='none'
assert stored['P']['stale-plus-raise-both']['attempt']=='G' and base['stale-plus-raise-both']['grade']=='wrong'
assert stored['J']['direct-restore']['grade']=='wrong' and base['direct-restore']['grade']=='none'
assert not stored['X']['other-field']['ledger'] and stored['M']['other-field']['ledger']
assert len(cases)==80
print(js(report))
PY
```

## Interpretation

The test uses the local agent's real notice readers after substituting their structured model output. Each row is run on both `observe` and `hr_carry_notes`. The two results must agree on every recorded field. The routes are paired evidence. The 80 rows include deliberate opposite labels for six pairs of identical observable histories, so the counts do not estimate match performance. Earlier selection and accounting checks come from the pinned helper fixture.

- U, V and L mean upper 12, upper 16 and lower 5 in the product's unit. A and B withdraw U in different words. R restores U by notice. Q restores it by passing a structured reply to `take_heard` with the optional value judge disabled. F is fresh wording and $ is a later budget increase. N replaces U with V. Y and Z deliberately misread buyer intent. The second A in a history reuses byte-identical text. Each stage reports live codes, dropped codes, notice-reader calls and version. Ledger accuracy concerns the final state. In the five pair cases A also waives the rug's lower limit while preserving the shelf's range.
- The listing fixture supplies ownership, prices, stock, evidence, tool responses and a gate. G, H and S have sizes 8, 14 and 3. A question mark means no proof of size. The real stated-fit method uses the scripted line evidence with its fast key path disabled. The two selectors and the final notice's `hx_decline_note` run on separate fresh copies. The real `set_cart` receives simulated edits. The buyer's grade checks the scripted size against the independent final intent. A fit records a compatible attempted request, including refusals and absent replies. It says nothing about actual checkout, authorization or completion. No later recovery or live deployment is simulated.
- M and Q remove every exact withdrawn occurrence at notice restoration and survey restoration respectively. MQ combines them. P blocks a stale upper target from falling through to an active lower bound. J also removes the requirement that a change loosen the task. X erases unrelated withdrawn terms. Delta fields give final ledger correctness, fill choice, decline choice, attempted choice and grade. Gains and losses compare compatible attempts per label against v71. Trace hashes include ordered calls, carts, counts and returned text. A proposal with a correct size can still violate another condition, as J shows for an unchanged task.

MQ recovers a genuine fresh withdrawal after restoration. The unchanged historical text filter still hides a genuine second A, indistinguishable here from a delayed duplicate. P protects the lower bound but can suppress a valid 8-unit request when the real gate sees no relaxation. J triggers an invalid 14-unit request at restoration. X can reinstate an unrelated restriction. Keep these probes as counterexamples. A new intervention needs independent evidence of a current buyer event, explicit binding to the active owner and restriction, and preservation of both checkout eligibility and verified alternatives.
