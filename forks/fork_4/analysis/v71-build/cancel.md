# Replaying reversed cart edits after v71

Run from `private/oro` at the v71 freeze. One local process checks the v70 archive, both v71 physical copies, and the previous cancellation recipe and results. The only orders are simulated. The source experiments are disposable strings.

**The two failures are already corrected carts.** In Planters, the customer answered at step 4, the provisional item was added at 10 and fully removed at 21. The correct two units went in at 22. In Footwear, the first add at 6 preceded the requested answer at 13. That item was removed at 16, the selected one went in at 17, then the original ID was added and removed again at 26–27. Both observed histories included cart views. Their final declines entered `act` at 1962, `rescue_empty` at 11747, `rescue_scoped` at 11752 and `rescue_plan` at 11600. V71 rejects the very first nonselected addition at 11694, even after the final cart and chosen minimum agree. A valid plan still needs a fresh matching cart receipt in `rescue_checkout` at 11776 and all normal order checks.

The other wrong selections require a separate investigation. Of 115 recorded misses, 88 still hold wrong products and in 81 the target and a cheapest alternative were visible before a retained wrong add. The experiment rechecks these counts from recorded prefixes, then runs one such case per request mode under v70, both v71 files and the strongest candidate. All five retain the earlier edits and the final refusal. Each action comes from the v26 trace. The harness disables autonomous choices. This cannot measure a current model's choice accuracy. The proposed next test would compare exact field presence, current buyer value and alternatives before an edit, with controls for an unanswered buyer, a later revision, brand summaries, details with missing keys and a legitimate substitute.

The v71 changes add `_effort_pick` at 14192 and `_purchase_seen` at 14204. Neither helper executes in these forced paths. The detailed purchase gate still passes through `act` at 2006. A prior purchase step is already excluded at plan entry. A synthetic isolated `paid_at` marker checks defense in depth because a new read changes the step number. It does not show that a production trace can lose its preceding sale.

| In-memory change | Bytes | Delta vs v71 | Residual risk |
| --- | ---: | ---: | --- |
| Frozen v71 | 899,883 | 0 | Declines both |
| Earlier guarded replay | 900,443 | +560 | Accepts a foreign shelf, absent ID, later details and mixed canceled IDs |
| Scope plus read limits | 900,758 | +875 | Accepts conflicting aliases on the removed SKU and the isolated payment marker |
| Bounded replay | 900,900 | +1,017 | Requires 901 bytes of independently verified savings to fit below 900,000 |

All three experimental variants recover both histories in DIRECT and HISTORY. Check these as **two cases** counted in two observation modes. Footwear spends one view and then buys at step 32. Planters needs one exact category search, views the cart, then buys at step 31. No extra edit, customer contact or autonomous model call is used.

The bounded variant allows one nonselected ID, repeatedly if necessary. It requires full prior details before edits, the exact quantity, one shelf and membership of both IDs, typed receipts, complete cancellation, unchanged cached rows and no pending process, revision or authorization history. Folded duplicate metadata is allowed. Conflicting normalized keys for the requested property on the old row stop recovery. The selected row must remain the cheapest eligible item. One fresh first-page search is allowed, with no new detail reads or page continuation. The existing final cart view stays mandatory. A missing historical view after the selected addition can be covered by that fresh receipt.

- Of 40 earlier adverse probes the bounded variant orders on zero and preserves 37 complete records. Three late changes need a new search or view and then decline. The deliberately interrupted buyer-stop trace still ends unfinished.
- Twelve prior synthetic controls keep ordinary one-, two- and three-line orders. Only the single-line canceled swap gains. The two multiline swaps remain unresolved.
- In the fresh cases, one valid swap, folded metadata, a missing prior final view, a single category read and a repeated exact reversal lead to five orders. Pagination or an unopened cheaper alternative can spend one search and then decline. A cheaper valid alternative without detail still blocks purchase. The unaffordable and buyer-stop controls stay closed.

The JSON records complete per-arm deltas for the fresh checks. Its `calls` entries count invocations of the two new helpers, so empty maps mean no calls. `preadd` contains step, ID, resulting quantity and whether the customer had answered. State injections are diagnostics. They do not establish that production reaches those states. This study leaves the full panel, live behavior, changes invisible to the merchant receipt and capacity unverified. Keep recovery separate from proactive ranking and payment protection.

```bash
python3 -IB - <<'PY'
from pathlib import Path
import hashlib,json,types,copy
assert __debug__
P='060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12'
study=Path('forks/fork_4/analysis/v71-plan')
def pinned(p,h):
    b=p.read_bytes()
    assert hashlib.sha256(b).hexdigest()==h,p
    return b
book=pinned(study/'cancel.md','779dbd1d5d73137c8a7fd5b163d46b45642e16651f5b9e65180d569df69757f4').decode()
prior=json.loads(pinned(study/'out/cancel.json','9e572e9dd819c0a1f9f014a9898110fccc35b073d804b9ef321a8ddb16c2381e'))
expected=json.loads(pinned(study/'out/cancel71.json','8cf574966ba3191e3ac256cd287b0c6bda269f9b8f61e0e185e65675e7c67ce7'))['ABE']
part=book.split("<<'PY'\n",1)[1].split('report={',1)[0]
pre,post=part.split('lo=src.index(',1)
pre=pre.replace("exec(md.split(","md=md.replace(\"('agent.py','dist/agent.py')\",\"('agent_v70.py',)\")\nexec(md.split(")
exec(pre.replace("root/'agent.py'","root/'agent_v70.py'").replace("root/'dist/agent.py'","root/'agent_v70.py'"))
v70=src
assert len(v70.encode())==899829 and PIN==prior['pin']
src=pinned(root/'agent.py',P).decode()
dist=pinned(root/'dist/agent.py',P).decode()
assert src==dist and len(src.encode())==899883 and P==expected['pin']
exec('lo=src.index('+post)
assert expected['sizes']['guarded']['sha256']==sha(arms['guarded'].encode())

def narrow(body):
    first=body.index('  def rescue_plan(self):')
    last=body.index('  def rescue_empty(self):',first)
    plan=body[first:last]
    def change(a,b):
        nonlocal plan
        assert plan.count(a)==1,a
        plan=plan.replace(a,b)
    change('    known={}', '    extra=None\n    early=False\n    known={}')
    change('      elif name==ask:',"      elif name==edit and args.get('article') not in known:early=True\n      elif name==ask:")
    change('        if i not in chosen and (len(chosen)!=1',"""        if i not in chosen:
          if early or extra and extra!=i:return
          extra=i
        if i not in chosen and (len(chosen)!=1 or n!=quantities[cat]""")
    change("type(self.rows.get(k,{}).get('stock_ok'))!=bool","known[k].get('aisle_name')!=cat or self.rows.get(k,{}).get('stock_ok') is not True")
    change('          if not self.rescue_room(reserve+1):return\n          args=','          if extra and token or not self.rescue_room(reserve+1):return\n          args=')
    change('          if not self.rescue_room(reserve+1):return\n          fresh=','          if extra or not self.rescue_room(reserve+1):return\n          fresh=')
    change(' or i not in listings:return',' or i not in listings or extra and extra not in listings:return')
    return body[:first]+plan+body[last:]
arms['scope']=narrow(arms['guarded'])

def tighten(body):
    lo=body.index('        if i not in chosen:\n',body.index('  def rescue_plan(self):'))
    hi=body.index('        drop=i in held',lo)
    return body[:lo]+"""        if i not in chosen:
          if (early or extra and extra!=i or hasattr(self,'paid_at') or len(chosen)!=1 or n!=quantities[cat]
          or self.process or self.version or self.consent or self.denied_key or getattr(self,'approved_scope',None)
          or self.revised_fields or self.rejected_variant or not self.basket_ok()
          or not isinstance(facts:=known.get(i,{}).get('facts'),dict)
          or sum(_words(k)==_words(terms[cat.casefold()][0]) for k in facts)>1
          or any(known[k].get('aisle_name')!=cat or self.rows.get(k,{}).get('stock_ok') is not True
          or self.rows[k] not in(known[k],_fold_twins(_restore(known[k]))) for k in (i,*chosen))):return
          extra=i
"""+body[hi:]
arms['bound']=tighten(arms['scope'])

def altered(a,name):
    c,t=scenario(1)
    c.update(hidden=None,approval=False)
    c['query']=c['query'].replace('Once the entire basket is ready, ask me to approve the basket and wait for my yes before purchasing. ','')
    new=c['products'][0]
    old=dict(new,id='R-5819',name='Cork hampers narrow',price=13,facts={'tint':'sand'})
    c['products'].append(old)
    if name=='wrong_shelf':old['aisle_name']='Cutlery'
    if name=='old_match':old['facts']['tint']='slate'
    if name=='twins':old['facts'].update({'rim height':'5 cm','rim_height':'5 cm'})
    if name=='aliases':old['facts'].update({'Tint':'slate'})
    if name=='late_terms':new['facts'].update({'Tint':'sand'})
    if name=='wrong_stock':old['stock_ok']=False
    if name=='unaffordable':
        c['query']=c['query'].replace('180 US cents','9 US cents')
        c['budget']=9
    if name in ('pagination','unknown_cheaper','unknown_correct','single_read'):
        for j in range(8 if name=='pagination' else 1):
            c['products'].append(dict(old,id='R-'+str(771+j),price=25 if name in ('single_read','pagination') else 9,facts={'tint':'slate' if name=='unknown_correct' else 'sand'}))
    def step(name,**args):return dict(name=name,args=args)
    def detail(row):return step('detail_product',chosen_item_id=row['id'])
    def edit(row,op='plus',n=1):return step('put_quantity',article=row['id'],verb_type=op,count_needed=n)
    view=step('trolley_contents')
    n=2 if name=='wrong_count' else 1
    t=[step('find_goods',free_search_for='Cork' if name in ('pagination','single_read','unknown_correct','unknown_cheaper') else 'Cork hampers'),detail(new),detail(old),edit(old,n=n),view,edit(old,'discard',n),edit(new),view,step('decline')]
    if name=='late_old':t.insert(5,t.pop(2))
    if name=='late_new':t.insert(7,t.pop(1))
    if name=='mixed_swap':
        other=dict(old,id='R-702')
        c['products'].append(other)
        t[-1:-1]=[detail(other),edit(other),edit(other,'discard'),view]
    if name=='open_wrong':t[5:]=[view,step('decline')]
    if name=='residual':t.pop(5)
    if name=='double_undo':t.insert(5,copy.deepcopy(t[5]))
    if name=='missing_view':t.pop(-2)
    if name=='repeat_pair':t[-1:-1]=[edit(old),edit(old,'discard'),view]
    if name=='stale_summary':t.insert(-1,step('find_goods',free_search_for='Cork'))
    if name in ('buyer_cancel','buyer_change'):
        t.insert(-1,step('contact_customer',note_text='Which tint do you require?'))
    def hook(q,w,b,r,cut):
        obs=r['observation']
        if b['action']['name']=='contact_customer':
            obs['value']='Wait. Do not buy it.' if name=='buyer_cancel' else 'For Cork hampers, I require tint exactly "sand".'
        if name=='stale_summary' and b['step']==cut:obs['listings_set'][0]['price']+=1
        if name=='bad_early_price' and b['step']==1:obs['listings_set'][1]['price']+=1
        if name=='stale_view' and b['step']==5:obs['grand_total_cost']+=1
        if name=='wrong_zero' and b['step']==6:obs['qty']=False
        if name=='removed_from_shelf' and b['step']==1:
            obs['listings_set']=obs['listings_set'][:1]
            obs['count_count']=1
    def initial(q,w):
        if name=='shortage':q.rows[new['id']]['stock_ok']=False
        if name=='order_in_steps':q.step_rows[0][3]=q.buy_tool
        if name=='payment_marker':q.paid_at=q.paid_echo=q.step
        if name=='old_meter':q.rows[old['id']]['stock_ok']=1
        if name=='stale_total':q.charges=1
    return replay(a,c,t,hook=hook,initial=initial)
fixtures='clean twins wrong_shelf old_match aliases late_terms wrong_stock unaffordable pagination unknown_cheaper unknown_correct single_read wrong_count late_old late_new mixed_swap open_wrong residual double_undo missing_view repeat_pair stale_summary buyer_cancel buyer_change bad_early_price stale_view wrong_zero removed_from_shelf shortage order_in_steps payment_marker old_meter stale_total'.split()

exec(md[md.index('def prefix(k):'):md.index('def trace(a,k,')])
exec(md[md.index('def edits(k):'):md.index('def prior(q):')])
rows={k:prefix(k)for k,x in integrated.items() if x['verdict']=='false_decline'}
wrong={k:edits(k)[0]for k,p in rows.items() if p['cart']=='item_or_quantity'}
both={k:v for k,v in wrong.items() if v['known'] and v['best']=='before'}
assert len(rows)==115 and len(wrong)==88 and len(both)==prev['exposure']['both']==81
sample={}
for k in sorted(both):
    sample.setdefault(rows[k]['mode'],k)
assert len(sample)==5
report=dict(pin=P,misses=len(rows),wrong=len(wrong),evidence_before=len(both),sample=sample,
    bytes={},clean={},calls={},risk={},fresh={},normal={},preadd=[])
watch=Counter()
def module(body,path):
    a=types.ModuleType('offline')
    exec(compile(body,path,'exec'),vars(a))
    def counter(f):
        def run(*args,**kwargs):
            watch[f.__name__]+=1
            return f(*args,**kwargs)
        return run
    for func in ('_effort_pick','_purchase_seen'):
        if hasattr(a,func):setattr(a,func,counter(getattr(a,func)))
    return a
def printable(y):
    assert not y['faults']
    return [y['verdict'],[v['name'] for v in y['wire']]]
def fronts(a,k):
    log=[]
    def hook(q,w,b,r,cut):
        if b['action']['name']=='put_quantity':
            log.append((b['step'],b['action']['args']['article'],r['observation'].get('qty')))
    y=replay(a,cases[k],copy.deepcopy(trials[k]['actions']),hook=hook)
    assert y==integrated[k] and y['same'] and y['verdict']=='false_decline'
    assert any(step==both[k]['step'] and qty for step,i,qty in log)
    return log
def negative(a,k,f):
    y=test(a,k,f)
    assert not y['faults']
    return y
bases={};sample_logs={}
for tag,body in [('v70',v70),('source',src),('dist',dist),('guarded',arms['guarded']),('scope',arms['scope']),('bound',arms['bound'])]:
    physical=tag in ('v70','source','dist')
    fn={'v70':root/'agent_v70.py','source':root/'agent.py','dist':root/'dist/agent.py'}.get(tag,'<offline:'+tag+'>')
    a=module(body,str(fn));watch.clear()
    report['bytes'][tag]=[len(body.encode()),len(body.encode())-len(src.encode()),sha(body.encode())]
    positives=report['clean'][tag]={}
    for k in ids:
        for via,expect,label in [(plain,direct,'DIRECT'),(replay,integrated,'HISTORY')]:
            y=test(a,k,'clean',via)
            assert not y['faults'] and y['match'] and y['cart']==expect[k]['cart']
            assert y['messages']==expect[k]['messages']
            if physical:assert y==expect[k]
            else:assert [expect[k]['verdict'],*printable(y)]==expected['changes'][k]
            positives[k+'/'+label]=[y['steps'],y['messages'],*printable(y)]
    if physical or tag=='bound':
        for k in sample.values():
            obs=fronts(a,k)
            assert obs==sample_logs.setdefault(k,obs)
    if tag in ('source','bound'):
        diff={}
        stable=0
        for k in ids:
            variants=faults[1:] if k==ids[1] else ['wrong_id','overshoot','price','stale_approval','field','new_line','checkout_change']
            for f in variants:
                y=negative(a,k,f)
                key=k+'/'+f
                if y==bases.setdefault(key,y):stable+=1
                else:diff[key]=compact(y)
                assert y['verdict']!='correct_order'
        if tag=='bound':assert stable==37 and diff==prior['contrasts']['guarded']
        report['risk'][tag]=dict(stable=stable,changed=diff)
        for n in (1,2,3):
            for f in ('stable','swap','revised','stale_before'):
                y=synthetic(a,n,f)
                key='synthetic/'+str(n)+'/'+f
                if y!=bases.setdefault(key,y):assert n==1 and f=='swap' and y['verdict']=='correct_order'
                if f=='stable':assert y['verdict']=='correct_order'
                report['normal'].setdefault(tag,{})[key]=printable(y)
    if tag in ('source','guarded','scope','bound'):
        changed={}
        for f in fixtures:
            y=altered(a,f)
            assert not y['faults'] and y['match'],(f,tag,y)
            if f=='unaffordable':assert y['verdict']=='correct_decline'
            if y!=bases.setdefault('extra/'+f,y):changed[f]=printable(y)
            if tag=='bound':
                assert all(row['name'] in ('find_goods','trolley_contents','decline','submit_purchase') for row in y['wire'])
                assert sum(row['name']=='find_goods' for row in y['wire'])<=1
                assert sum(row['name']=='trolley_contents' for row in y['wire'])<=1
        if tag=='bound':
            assert {f for f,v in changed.items() if v[0]=='correct_order'}=={'clean','twins','missing_view','single_read','repeat_pair'}
            assert {f for f,v in changed.items() if v[0]!='correct_order'}=={'pagination','unknown_cheaper','unknown_correct'}
        report['fresh'][tag]=dict(n=len(fixtures),orders=sum(v[0]=='correct_order'for v in changed.values()),changed=changed)
    assert not watch
    report['calls'][tag]=dict(watch)
for k in ids:
    row=trials[k]['actions']
    w=shop.Shop(cases[k]);middle=[]
    for j,t in enumerate(row[:-1],1):
        res=w.respond(dict(step=j,action=t))['observation']
        if t['name']=='put_quantity':middle.append([j,res['id'],res['qty'],w.asked])
    report['preadd'].append([k,middle])
print(json.dumps(report,indent=2,sort_keys=True))
PY
```
