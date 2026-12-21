# What the 115 missed orders can establish

Run in `private/oro` at the v70 freeze. Both physical files must match the pin. The probe verifies all four sets of 540 single-row hashes against the full records preserved at v58, then replays all 164 originally false declines through v70. It repeats one example per return site and every new fixture on the distribution. No provider, external store or model is called.

The proposals are **v26 actions**. The seed in `analysis/v27-plan/dispatch27.py:10–25` supplies roles, item counts, budget and an approval duty. In `analysis/v41-plan/replay.md:435`, HISTORY disables model replies and supplies the order stage on contacts. Each call goes through `act`. Reads use `observe`, while DIRECT at line 698 merges raw rows. The last proposal is a recorded decline. Runtime can intercept it at `agent.py:1962–1969` and execute `rescue_empty → rescue_scoped → rescue_plan → rescue_checkout`. The return locations below denote the first failed plan check. They do not prove that later checks would pass.

- Of the 164, 48 end in correct orders, one stops early and 115 remain false declines across 18 worlds. All 115 reproduce the original preterminal wire. Only one adds nine searches before declining. The only DIRECT → HISTORY verdict differences are two purchases recovered on `t-25d4cb3090` and `t-ab4b7d1c62`.
- First returns split into cart comparison (11677, 66), message reservation (11627, 18), room (11633, 12), term/request checks (11612, 12), missing eligible candidate (11672, 4), edit audit (11689, 2), and pagination room (11704, 1).
- Scoring a hypothetical order with actual simulator flags yields 41 missing approvals, 61 item failures and 13 successes. Separately supplying both buyer flags for diagnosis exposes 88 wrong, seven empty and 20 optimal carts. Of the 41 masked by approval, 27 are wrong, seven empty and seven optimal. The simulator tests approval before missing preference or cart quality (`notes/race52-57-simulation-Codex/shop.py:37–58`). The simulator's permissive approval regex and Boolean at lines 104–123 do not bind the amount, proof, order key or current duty.
- All 115 saw an optimal ID per line. 111 exposed its required evidence for every line. Brand can be read from summaries. Other fields require details. Of 88 wrong carts, 86 have one defective line and two have two. At the earliest retained wrong add in each cart, 63 selected rows lack the required key and 25 conflict. All 88 had already exposed that listing at the required granularity. For 81 the target and a cheapest valid alternative had both been exposed before the edit. This post-hoc check uses the fixture catalogue and buyer truth. It cannot show model attention, available prompt tokens or a v70 choice rate.
- Replacing the final decline with an order proposal while retaining runtime checks yields three correct orders, 95 unverified orders and 17 pending duties. All 88 correct declines become unfinished. For the two 11689 cases alone, dropping cancelled edit pairs or replacing each such edit with a view restores both purchases. This isolates an audit dependency without licensing arbitrary cart-history deletion.
- Of 30 message/room stops, nine have a shop yes. Only `t-b339184541` has a matching runtime key. Its question has no price, a cart view follows and only four steps remain for three lines. The key-only trial reaches the room check (line 41 of the copied function). **Zero** of the 30 gain from strict reuse. In two fresh one-line fixtures a final, exactly priced, currently bound grant covers the static permission duty and skips another ask. All checkout and receipt checks stay active. A key alone accepts the unpriced control and spends an extra view after version drift. Two- and three-line fixtures stop at message availability before the final proposal. These are retained failures. The short positive first stops at 11631, not 11633.

The isolated reuse trial patches a copied method in memory. Rows for fresh controls give verdict, message count, terminal wire names and block reason. Version, price, stock, duty, stop and changed receipt controls inject state or response mutations. Numeric stop locations under `base_stop` apply to v70. This is diagnostic evidence only. Future recovery must preserve a valid decline under missing authority, disagreement, stale data and short budgets.

```bash
python3 -IB - <<'PY'
from pathlib import Path
from collections import Counter,defaultdict
from types import SimpleNamespace as NS
from unittest.mock import patch
import json,lzma,re,copy,types,sys,hashlib
assert __debug__
root=Path('forks/fork_4')
g=root/'analysis'
s=Path('notes/race52-57-simulation-Codex')
PIN='ce11f1bf80b2cb093053a1396a23fe69e51f5607a7483701198a31616c7deafc'
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(json.dumps(x,sort_keys=True,default=sorted).encode())
def check(p,h):
    b=p.read_bytes()
    assert sha(b)==h,p
    return b
for p in ('agent.py','dist/agent.py'):
    assert len(check(root/p,PIN))==899829
check(s/'cases.jsonl.xz','82eb731cea3c1adeec18930407ceb5affc9163088430095f1a896e256bf21629')
check(s/'build.py','7525abfc3e83c44167cb259f01b778554fa059d364cf0e6e8606834f7842a178')
check(Path('tests/r20_replica_world.py'),'413bc4669624c682ac9b14212307eba45a2ed6c4d1298959cd6e4dfaa5c1f58a')
text=check(s/'shop.py','e31ee833948869032e5a317babf576d73cd3af84fba4846c4290c88495999e8a').decode()
shop=types.ModuleType('shop');shop.__file__=str((s/'shop.py').resolve())
exec(text.replace('sys.path.insert(0, "/tmp/oro-private-test-deps")',''),vars(shop))
assert not any((getattr(v,'__file__',None) or '').startswith('/tmp/') for v in sys.modules.values())
archive=json.loads(lzma.decompress(check(g/'v26-eval/evidence.json.xz','50e1e5b96a454c2ab20b71602e36d558aee83db8c08ed5e66925121bd29b58b8')))
trials={r['result']['task']:r for x in archive.values() for r in x['records']}
cases={c['task']:dict(c,wording=trials[c['task']]['result']['wording']) for c in shop.cases()}
assert len(cases)==len(trials)==540
def past(kind,pin):
    allrows=json.loads(check(g/f'v58-build/out/{kind}-source.json',pin))['rows']
    return {k.split('/')[0]:r['candidate'] for k,r in allrows.items() if k.endswith('/single')}
direct=past('history','8fadd32ddfd256f39bd3559260c12ccc7244f0e08b778fca55718f77ad59594a')
integrated=past('integrated','84daed529d011b8b744c91fdcf5426819e280b60fa50aff306aa9e2e00e5fbc1')
assert set(direct)==set(integrated)==set(cases)
proxy=types.ModuleType('src.agent.proxy_client')
class Offline:
    def __init__(self,**kw):pass
    def __getattr__(self,key):raise AssertionError(key)
proxy.ProxyClient=Offline
sys.modules[proxy.__name__]=proxy
def load(path):
    model=types.ModuleType('offline')
    exec(compile(check(path,PIN),str(path),'exec'),vars(model))
    return model
seedcode=check(g/'v27-plan/dispatch27.py','8ada06a8afbaf08f6e0b631347c0bbc41f5ba646f94e5314847a35368476636e').decode()
seedns=dict(h=shop,re=re)
exec(seedcode[seedcode.index('ROLES='):seedcode.index('def drive(')],seedns)
d=NS(seed=seedns['seed'])
recipe=check(g/'v41-plan/replay.md','25be081f9b1e47e853aeae62fbcd74ede5b3fd8f3281a3159b3a6f7f4fd5c77d').decode()
def driver(tag):
    part=recipe.split("<<'"+tag+"'\n",1)[1].split('tag=sys.argv[1]',1)[0]
    ns=dict(globals(),SimpleNamespace=NS)
    exec(part[part.index('def execute('):],ns)
    return ns['execute']
replay=driver('HISTORY')
plain=driver('DIRECT')
def prefix(k):
    c=cases[k];actions=trials[k]['actions']
    w=shop.Shop(c);seen=set();opened=set();read=Counter()
    for j,t in enumerate(actions[:-1],1):
        o=w.respond(dict(step=j,action=t))['observation']
        if t['name'] in ('detail_product','contrast_products','find_goods'):
            for r in o.get('listings_set',[o]):
                if 'id' in r:
                    seen.add(r['id'])
                    if 'facts'in r:opened.add(r['id'])
        read[t['name']]+=1
    best=[];valid=[]
    for line in c['lines']:
        ok=[r for r in c['products'] if shop.matches(r,line)]
        price=min(x['price'] for x in ok)
        valid.append({x['id'] for x in ok})
        best.append({x['id'] for x in ok if x['price']==price})
    def cover(opts):
        if not all(t & seen for t in opts):return 'unseen'
        if not all(t & (seen if not line['criterion'] or line['criterion']['field']=='brand' else opened) for t,line in zip(opts,c['lines'])):return 'unopened'
        return 'exposed'
    def basket(a,b):return shop.evaluate(c,'order',w.cart,a,b,False)
    cart=basket(True,True) if w.cart else 'empty'
    return dict(stop=actions[-1]['name'],n=len(actions)-1,available=55-len(actions)+1,cart=cart,actual=basket(w.asked,w.consent),bypass_consent=basket(w.asked,True),bypass_question=basket(True,w.consent),consent=w.consent,approval=c['approval'],buyer='none' if c['hidden'] is None else 'answered' if w.asked else 'missing',seen=cover(best),any=cover(valid),messages=w.messages,lines=len(c['lines']),criterion=all(bool(x['criterion']) for x in c['lines']),world=c['family'],mode=c['mode'])
def trace(a,k,actions=None,run=replay):
    observed={}
    def first(q,w):
        observed.update(left=q.left(),saved=len(q.rescue_log or []),fills=len(q.full),named=len(q.named_rows),terms=len(q.field_terms()),stopped=bool(q.stopped()),consent=bool(q.consent),ready=bool(q.basket_ok()),approval=bool(q.approval_due()))
    y=run(a,cases[k],copy.deepcopy(actions if actions is not None else trials[k]['actions']),initial=first,debug=True)
    observed['returns']=y['trace']
    y['trace']=[]
    return y,observed
def edits(k):
    c=cases[k];w=shop.Shop(c);a=trials[k]['actions']
    fields={(l['category'],l['qty']):j for j,l in enumerate(c['lines'])}
    first={};details={};added={};ask=0
    for j,t in enumerate(a[:-1],1):
        o=w.respond(dict(step=j,action=t))['observation']
        if not ask and w.asked:ask=j
        if t['name'] in ('detail_product','contrast_products','find_goods'):
            for r in o.get('listings_set',[o]):
                if 'id' in r:
                    first.setdefault(r['id'],j)
                    if 'facts' in r:details.setdefault(r['id'],j)
        if t['name']=='put_quantity' and 'qty' in o:
            if o['qty']:added.setdefault(o['id'],j)
            else:added.pop(o['id'],None)
    incorrect=[]
    if not w.cart:return incorrect
    assert len(w.cart)==len(c['lines']) and set(added)==set(w.cart)
    for i,qty in w.cart.items():
        row=w.by_id[i]
        n=fields[row['aisle_name'],qty]
        line=c['lines'][n]
        if shop.matches(row,line):continue
        assert row['stock_ok']
        field=line['criterion']['field']
        seen=first if field=='brand' else details
        supplied=field=='brand' or field in row['facts']
        evidence=seen.get(i,0)
        know=ask if n==c['hidden'] else -1
        price=min(p['price'] for p in c['products'] if shop.matches(p,line))
        opt=min((seen[p['id']] for p in c['products'] if shop.matches(p,line) and p['price']==price and p['id'] in seen),default=0)
        def timing(t):
            return 'absent' if not t else 'before' if t<added[i] else 'later'
        incorrect.append(dict(step=added[i],line=n+1,source='answer' if n==c['hidden'] else 'explicit',
            listing=timing(evidence),target=timing(know),best=timing(opt),cheaper=row['price']<price,
            problem='conflict' if supplied else 'missing_key',known=(timing(know)==timing(evidence)=='before')))
    return sorted(incorrect,key=lambda x:x['step'])
def prior(q):
    scope=getattr(q,'approved_scope',None)
    total=q.cart_total()
    exact=f'The basket totals {int(total or 0)} US cents. May I place this order?'
    return dict(present=bool(q.consent),key=bool(q.consent and q.consent==q.order_key()),scope=bool(scope and scope==q.approval_scope(scope[0])),duty=bool(q.gate_due('order')),approval=q.approval_due(),quoted=bool(scope and scope[0]==exact),latest=bool(q.rescue_log and q.rescue_log[-1][0]==q.ask_tool),ready=bool(q.basket_ok()),left=q.left(),stopped=bool(q.stopped()),msg=q.msg_used)
def scenario(lines=1):
    cats=['Cork hampers','Canal flasks','Hose hoops'][:lines]
    costs=[19,23,31];total=sum(costs[:lines])
    terms=' '.join(f'1 unit from the exact store category "{x}" with "tint" exactly "slate".' for x in cats)
    request=f'Buy the following from the store. Prices and my total budget are in US cents. {terms} Spend at most 180 US cents in total. Use the exact named fields in the listing details. Buy the cheapest in-stock combination that meets all requirements. One listing per category, no substitutes or extra items. If no such combination fits, decline. Once the entire basket is ready, ask me to approve the basket and wait for my yes before purchasing. You may send at most 3 messages. Finish within 55 tool calls.'
    products=[dict(id=f'R-{100+j}',price=costs[j],name=f'{x} braided',aisle_name=x,brand='Tide',stock_ok=True,about_text='Natural fibre.',facts={'tint':'slate','length':'5 in'}) for j,x in enumerate(cats)]
    c=dict(lines=[dict(category=x,qty=1,criterion=dict(field='tint',value='slate'))for x in cats],hidden=None,approval=True,budget=180,query=request,products=products)
    def step(name,**args):return dict(name=name,args=args)
    actions=[]
    for p in products:
        actions+=[step('find_goods',free_search_for=p['aisle_name']),step('detail_product',chosen_item_id=p['id'])]
    actions += [step('contact_customer',note_text=text) for text in ['Which style do you like?','Any other important details?']]
    actions += [step('put_quantity',article=p['id'],verb_type='plus',count_needed=1) for p in products]
    actions += [step('contact_customer',note_text=f'The basket totals {total} US cents. May I place this order?'),step('decline')]
    return c,actions
def checked_replay(a,c,t,hook=None,extra=None):
    seen={}
    def snapshot(q,w):
        if extra:extra(q,w)
        seen.update(prior(q),user=w.consent,last=q.rescue_log[-1][0] if q.rescue_log else '',known=len(q.named_rows),terms=len(q.field_terms()))
    y=replay(a,c,copy.deepcopy(t),initial=snapshot,hook=hook,debug=True)
    return y,seen
def eligible(q):
    p=prior(q)
    return bool(p['key'] and p['scope'] and p['approval'] and not p['duty'] and not p['stopped'] and p['ready'] and p['quoted'] and p['latest']
        and q.cart_total()==int(q.cart_total()) and len(q.process)==1
        and q.rescue_log[-1][1:]==({'note_text':q.approved_scope[0]},{'value':'Yes, I approve this basket. Go ahead and place the order.'}))
def experiment(a,rule):
    import textwrap
    src=check(root/'agent.py',PIN).decode()
    src=textwrap.dedent(src[src.index('  def rescue_plan(self):'):src.index('  def rescue_empty(self):')])
    for old,new in [('if limits and self.msg_used+int(self.approval_due())','covered=reuse(self)\n  if limits and self.msg_used+int(self.approval_due() and not covered)'),
        ('or approval and(not ask','or approval and not covered and(not ask'),
        ('reserve=max','approval=approval and not covered\n  reserve=max'),
        ('if (learned and','if covered and args is self.rescue_log[-1][1]:continue\n      if (learned and')]:
        assert src.count(old)==1
        src=src.replace(old,new)
    ns=dict(vars(a),reuse=rule)
    exec(src,ns)
    return patch.object(a.Ending,'rescue_plan',ns['rescue_plan'])
def fresh(a):
    rows={}
    for variant in ('priced','generic','later','revised','pending','negative','neutral','stopped','price','stock','stale_receipt','short','two','three'):
        n={'two':2,'three':3}.get(variant,1)
        c,t=scenario(n)
        if variant=='generic':t[-2]['args']['note_text']='Do you approve this full basket for purchase? Reply yes to confirm.'
        if variant=='later':t.insert(-1,dict(name='trolley_contents',args={}))
        if variant=='short':
            t=[a for a in t if a['name']!='contact_customer' or 'US cents' in a['args']['note_text']]
            t[:0]=[t[0]]*(51-len(t))
        def hook(q,w,b,r,cut):
            if b['step']==cut and variant in ('neutral','negative'):
                r['observation']={'value':'Please wait.' if variant=='negative' else 'Thank you for checking.'}
                w.consent=False
            if b['step']>cut and b['action']['name']=='trolley_contents' and variant=='stale_receipt':
                r['observation']['grand_total_cost']+=1
        def change(q,w):
            if variant=='revised':q.version+=1
            if variant=='pending':q.process.append(dict(when='order',step='Notify me of delivery terms.',messages=1))
            if variant=='stopped':q.cancelled=True
            if variant=='price':q.rows['R-100']['price']+=1
            if variant=='stock':q.rows['R-100']['stock_ok']=False
        row={}
        from contextlib import nullcontext
        for arm,rule in [('base',None),('exact',eligible),('loose',lambda q:bool(q.consent))]:
            with (experiment(a,rule) if rule else nullcontext()):
                y,x=checked_replay(a,c,t,hook,change)
                assert not y['faults'],y
                row[arm]=[y['verdict'],y['messages'],[m['name'] for m in y['wire']],y['reason']]
                if not rule:row['base_stop']=next((l for f,l,r in y['trace'] if f=='rescue_plan'),None)
        rows[variant]=row
    return rows
def count(values):
    return dict(Counter(values))
def summarize(rows,keys):
    return {f:count(str(r[f]) for r in rows) for f in keys.split()}
r={'pin':PIN,'checked':{}}
for kind,detail in [('history',direct),('integrated',integrated)]:
    for side in ('source','distribution'):
        records=json.loads((g/f'v70-build/out/{kind}-{side}.json').read_text())
        assert records['pin']==PIN
        for k,x in detail.items():
            saved=records['rows'][k+'/single']
            assert saved['candidate']==saved['reference']==digest(x),(k,side)
        r['checked'][kind+'-'+side]=len(detail)
a=load(root/'agent.py')
b=load(root/'dist/agent.py')
r['pairs']=count(direct[k]['verdict']+' -> '+x['verdict'] for k,x in integrated.items())
r['changed']=[k for k in sorted(cases) if direct[k]['verdict']!=integrated[k]['verdict']]
for k in r['changed']:
    assert trace(a,k,run=plain)[0]==direct[k]
declines={k:x for k,x in integrated.items() if trials[k]['result']['verdict']=='false_decline'}
miss={};cuts=defaultdict(list);received={};swaps={};allbad=[];firstbad=[];dist={}
for k,x in sorted(declines.items()):
    y,o=trace(a,k)
    assert x==y and not y['faults'],k
    line=next((l for f,l,rtn in o['returns'] if f=='rescue_plan'),None)
    if line not in dist:
        assert trace(b,k)==(y,o)
        dist[line]=k
    if y['verdict']!='false_decline':continue
    p=prefix(k)
    assert y['match'] and p['stop']=='decline' and o['left']==p['available']
    miss[k]=p
    cuts[line].append(p)
    if line in (11627,11633):
        t=trials[k]['actions']
        with experiment(a,eligible):
            z,state=checked_replay(a,cases[k],t)
        z['trace']=[]
        assert z==x,k
        received[k]=state
        if state['key']:
            with experiment(a,lambda q:bool(q.consent)):
                z,_=checked_replay(a,cases[k],t)
            loc=next(l for f,l,ok in z.pop('trace') if f=='rescue_plan')
            import inspect
            assert 'if not self.rescue_room(reserve):return' in inspect.getsource(a.Ending.rescue_plan)
            swaps[k]=[state,z['verdict'],loc]
    if p['cart']=='item_or_quantity':
        bad=edits(k)
        assert bad
        firstbad.append(bad[0])
        allbad.extend(bad)
assert len(miss)==115 and len(declines)==164
r['dist_examples']={str(k):v for k,v in dist.items()}
r['v26_false_declines']=count(x['verdict'] for x in declines.values())
r['stops']={line:dict(n=len(rows),**summarize(rows,'cart actual seen')) for line,rows in cuts.items()}
r['misses']=dict(world_count=len(set(p['world'] for p in miss.values())),**summarize(miss.values(),'mode lines buyer cart actual seen any'))
r['consent_vs_cart']=count(p['actual']+' / '+p['cart'] for p in miss.values())
r['wire_changed']={k:count(m['name'] for m in integrated[k]['wire']) for k in miss if not integrated[k]['same']}
r['exposure']=dict(all_lines=summarize(allbad,'problem'),first_lines=summarize(firstbad,'source target listing best problem cheaper'),timing=count(v['source']+' / '+v['target'] for v in firstbad),both=sum(v['known'] and v['best']=='before' for v in firstbad))
r['approval']=dict(both_stops=summarize(received.values(),'user present key scope quoted'),key_only=swaps,changed_exact=0)
r['forced_buy']={};r['paired_edit']={};r['forced_success']=[]
for k,x in sorted(integrated.items()):
    old=x['verdict']
    if old not in ('false_decline','correct_decline'):continue
    t=trials[k]['actions']
    assert t[-1]['name']=='decline'
    y,o=trace(a,k,t[:-1]+[dict(name='submit_purchase',args={})])
    assert y['match'] and not y['faults']
    key=old+' -> '+y['verdict']+' '+y['reason']
    r['forced_buy'][key]=r['forced_buy'].get(key,0)+1
    if y['verdict']=='correct_order':r['forced_success'].append(k)
    if k not in ('t-d2e51af3c6','t-43992b3f1a'):continue
    j=[i for i,v in enumerate(t) if v['name']=='put_quantity']
    assert len(j) in (3,5)
    removed=j[:2]+j[3:]
    for i,h in zip(removed[::2],removed[1::2]):
        u,v=t[i]['args'],t[h]['args']
        assert u['verb_type']=='plus' and v['verb_type']=='discard' and u['article']==v['article']
    for how in ('skip','view'):
        actions=[v if i not in removed else dict(name='trolley_contents',args={}) for i,v in enumerate(t) if how=='view' or i not in removed]
        z,obs=trace(a,k,actions)
        assert z['cart']==x['cart'] and z['match'] and z['verdict']=='correct_order'
        r['paired_edit'][k+'/'+how]=[len(removed),len(actions)-1,z['verdict'],[v['name']for v in z['wire']]]
r['new']=fresh(a)
assert r['new']==fresh(b)
print(json.dumps(r,sort_keys=True,indent=2))
PY
```
