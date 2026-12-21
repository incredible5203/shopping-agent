# Auditing fully reversed cart edits

Run in `private/oro` at the v70 freeze. This offline experiment checks the two physical files against the frozen hash. It imports the pinned harness from `misses.md`, instantiates disposable source variants in memory and prints JSON. It never calls a model or submits an order to a live shop.

At `agent.py:11677–11691`, the current cart already equals the selected minimum. The next audit expects every past edit to be the first addition of a selected ID. Both histories instead contain an earlier addition and a full removal of a different ID. The footwear history repeats that pair after adding the selected item. The plan stops at 11689. The original trace includes real intermediate views, so deleting the pair from the audit while retaining those snapshots would make the history inconsistent.

- **all** drops the edit and view audit. This deliberately harmful control accepts mismatched identifiers, quantities, partial or repeated removals and changed views.
- **pairs** keeps the view audit. Every first addition needs a known detailed listing, an exact positive integer request and a matching typed receipt. Each removal must fully undo an outstanding nonselected ID with the same count and an exact integer zero receipt. The replay must end at the selected cart. The arm is 899,975 bytes. It still buys after version drift or a changed cached price on a discarded row. It also incurs additional reads on some stale approvals, changed requirements and changed current rows.
- **guarded** adds single-line scope, no process or authority history, no revision or rejection flags, current basket validity, Boolean stock and unchanged detail evidence, including the existing folded representation. It costs 900,389 bytes, 389 over the cap. This arm remains a diagnostic. A Boolean type check matters because Python compares integer 1 equal to true.

Both original histories recover in DIRECT and HISTORY with no further edit or message. Footwear adds one cart view then buys. Planters first needs one search, then a cart view and purchase. Among 40 adverse controls, deleting the audit orders on 19, replaying pairs alone orders on five and the guarded trial orders on zero. All 37 controls whose adverse evidence is present before the final proposal keep identical full replay records under guarded. Three late-only probes need extra reads to discover a changed total or shop price and all decline. A guarantee of zero extra actions on those changes is unsupported.

The synthetic one-, two- and three-line controls keep all ordinary purchases. Guarded recovers the single-line swap and leaves both multiline swaps unresolved. Revised buyer replies and damaged earlier views stay blocked. A new stop message in the older history interrupts the forced next edit and remains unfinished. No live success rate follows from these replay counts.

The JSON counts a changed replay by full record equality. Each listed contrast gives the simulator verdict, terminal wire names, prefix match and block reason. The fixture judge checks final basket contents and its own buyer flags. A score of `correct_order` on a damaged history still fails the provenance requirement. The test alters actual request sequences, delivered receipts and buyer replies. The price, stock, version, preference, duty and old-scope controls also include state injection immediately before the final proposal. The price-only world change occurs after the historical prefix. This is a focused sample, with no global regression or size clearance.

```bash
python3 -IB - <<'PY'
from pathlib import Path
import hashlib,json
assert __debug__
lab=Path('forks/fork_4/analysis/v70-build')
def verified(path,pin):
    b=path.read_bytes()
    assert hashlib.sha256(b).hexdigest()==pin
    return b
md=verified(lab/'misses.md','91d62c1fb567e218319a2349ba8befde047ea9109aed5ed624b23bd1744e115a').decode()
prev=json.loads(verified(lab/'out/misses-fresh.json','272c0194210f3d313420dad3eb65d152020e562bab01156044587a38c8b2caca'))
exec(md.split("python3 -IB - <<'PY'\n",1)[1].split('def prefix(k):',1)[0])
assert prev['pin']==PIN
src=check(root/'agent.py',PIN).decode()
assert src==check(root/'dist/agent.py',PIN).decode()
ids=sorted(set(k.split('/')[0] for k in prev['paired_edit']))
lo=src.index('      held={}\n',src.index('  def rescue_plan(self):'))
hi=src.index('    for i,n in chosen.items():',lo)
start=src.index('        if (type(n)!=int or i not in chosen',lo,hi)
end=src.index('      if held!=chosen:',start,hi)
pairs="""        drop=i in held
        if (type(n)!=int or n<=0 or not cost(known.get(i,{})) or drop and(i in chosen or held[i]!=n)
        or args!={'article':i,'count_needed':n,'verb_type':'discard' if drop else 'plus'}
        or obs!={'id':i,'qty':0 if drop else n} or type(obs['qty'])!=int):return
        if drop:del held[i]
        else:held[i]=n
"""
guard="""        if i not in chosen and (len(chosen)!=1 or self.process or self.version or self.consent or self.denied_key
        or getattr(self,'approved_scope',None) or self.revised_fields or self.rejected_variant or not self.basket_ok()
        or any(k not in known or type(self.rows.get(k,{}).get('stock_ok'))!=bool or self.rows.get(k) not in (known[k],_fold_twins(_restore(known[k]))) for k in (i,*chosen))):return
"""
arms={'base':src,'all':src[:lo]+src[hi:],'pairs':src[:start]+pairs+src[end:],'guarded':src[:start]+guard+pairs+src[end:]}
def build(text):
    a=types.ModuleType('offline')
    exec(compile(text,'<trial>','exec'),vars(a))
    return a
def test(a,k,fault,driver=replay):
    c=copy.deepcopy(cases[k])
    t=copy.deepcopy(trials[k]['actions'])
    edits=[j for j,x in enumerate(t) if x['name']=='put_quantity']
    views=[j for j,x in enumerate(t) if x['name']=='trolley_contents']
    old=t[edits[0]]['args']['article']
    new=t[edits[2]]['args']['article']
    n=t[edits[0]]['args']['count_needed']
    assert old!=new
    if fault=='split':
        assert n==2
        t[edits[1]]['args']['count_needed']=1
        t.insert(edits[1],copy.deepcopy(t[edits[1]]))
    if fault=='overshoot':t[edits[1]]['args']['count_needed']=n+1
    if fault=='remaining':t[edits[1]]['args']['count_needed']=1
    if fault=='repeat':t.insert(edits[1],copy.deepcopy(t[edits[1]]))
    if fault=='held_again':
        second=copy.deepcopy(t[edits[2]])
        second['args']['verb_type']='discard'
        t[-1:-1]=[second,copy.deepcopy(t[edits[2]])]
    if fault=='underfunded':
        c['budget']=1
        c['query']=re.sub('at most [0-9]+ US cents', 'at most 1 US cents', c['query'])
    if fault=='short':t[-1:-1]=[t[0]]*(52-len(t))
    def hook(q,w,b,r,cut):
        j=b['step']-1
        item=r['observation']
        if j==edits[0] and fault=='plus_quantity':item['qty']=n+1
        if j==edits[1]:
            if fault=='wrong_id':item['id']=new
            if fault=='extra_key':item['partial']=True
            if fault=='nonzero':item['qty']=1
            if fault=='false_zero':item['qty']=False
            if fault=='float_zero':item['qty']=0.0
            if fault=='replayed':r['replayed']=True
        if j==views[0] and fault=='wrong_total':item['grand_total_cost']+=1
        if j==views[0] and fault=='old_line':item['lines_lines'][0]['price']+=1
        if j==views[-1] and fault=='new_line':item['lines_lines'][0]['price']+=1
        if j>=cut and b['action']['name']=='trolley_contents' and fault=='checkout_change':item['grand_total_cost']+=1
        if fault=='new_reply' and b['action']['name']=='contact_customer' and w.asked and w.messages==2:
            item['value']='Actually, wait. Do not buy these planters.'
    def initial(q,w):
        if fault=='price':q.rows[new]['price']+=1
        if fault=='old_price':q.rows[old]['price']+=1
        if fault=='stock':q.rows[new]['stock_ok']=False
        if fault=='typed_stock':q.rows[new]['stock_ok']=1
        if fault=='old_stock':q.rows[old]['stock_ok']=False
        if fault=='old_typed':q.rows[old]['stock_ok']=1
        if fault=='approved_before':q.approved_scope=q.approval_scope('May I place this order?')
        if fault=='field':q.revised_fields[1,c['lines'][0]['criterion']['field']]='revised'
        if fault=='version':q.version+=1
        if fault=='denied':q.denied_key=q.order_key()
        if fault=='stale_approval':
            q.approved_scope=q.approval_scope('May I place this order?')
            q.consent=q.order_key()
            q.version+=1
        if fault=='pending':q.process.append(dict(when='order',step='Get my approval before placing the order.',messages=1))
        if fault=='price_changed_late':w.by_id[new]['price']+=1
        if fault=='cancelled':q.cancelled=True
    y=driver(a,c,t,initial=initial,hook=hook)
    assert not y['faults'],(k,fault,y)
    return y
exec(md[md.index('def scenario('):md.index('def checked_replay(')])
def synthetic(a,n,kind):
    c,t=scenario(n)
    c.update(hidden=None,approval=False)
    c['query']=c['query'].replace('Once the entire basket is ready, ask me to approve the basket and wait for my yes before purchasing. ','')
    t=[v for v in t if v['name']!='contact_customer']
    old=dict(c['products'][0],id='R-5819',name='Cork hampers narrow',price=13,facts={'tint':'sand'})
    c['products'].append(old)
    def step(name,**args):return dict(name=name,args=args)
    test=[step('detail_product',chosen_item_id=old['id'])]
    if kind!='stable':
        test += [step('put_quantity',article=old['id'],verb_type='plus',count_needed=1),step('trolley_contents'),
            step('put_quantity',article=old['id'],verb_type='discard',count_needed=1)]
    if kind=='revised':
        test += [step('contact_customer',note_text='Which tint do you require?')]
    t[2*n:2*n]=test
    def hook(q,w,b,r,cut):
        if b['action']['name']=='contact_customer':
            r['observation']={'value':'For Cork hampers, I require tint exactly "sand".'}
        if kind=='stale_before' and b['action']['name']=='trolley_contents' and b['step']<=cut:
            r['observation']['grand_total_cost']+=1
    return replay(a,c,t,hook=hook)
faults='clean split overshoot remaining repeat held_again underfunded short plus_quantity wrong_id extra_key nonzero false_zero float_zero replayed wrong_total old_line new_line checkout_change new_reply price old_price stock typed_stock old_stock old_typed field version denied stale_approval approved_before pending price_changed_late cancelled'.split()
def compact(y):
    assert not y['faults']
    return [y['verdict'],[m['name'] for m in y['wire']],y['match'],y['reason']]
report={'pin':PIN,'sizes':{},'positives':{},'contrasts':{},'synthetic':{},'adverse':{}}
baseline={}
def bytecount(z):return len(z.encode())
for name,body in arms.items():
    a=build(body)
    report['sizes'][name]=dict(bytes=bytecount(body),delta=bytecount(body)-bytecount(src),sha256=sha(body.encode()))
    pos=report['positives'][name]={}
    flips=report['contrasts'][name]={}
    tested=sent=0
    for k in ids:
        for via,reference,route in [(plain,direct,'DIRECT'),(replay,integrated,'HISTORY')]:
            y=test(a,k,'clean',via)
            if name=='base':assert y==reference[k]
            assert y['match'] and not y['faults'] and y['cart']==reference[k]['cart']
            assert y['messages']==reference[k]['messages']
            assert y['verdict']==('false_decline' if name=='base' else 'correct_order')
            pos[k+'/'+route]=[y['verdict'],y['steps'],y['messages'],[m['name'] for m in y['wire']]]
        variants=faults[1:] if k==ids[1] else ['wrong_id','overshoot','price','stale_approval','field','new_line','checkout_change']
        for f in variants:
            y=test(a,k,f)
            key=k+'/'+f
            if name=='base':baseline[key]=y
            before=baseline[key]
            tested+=1
            if y!=before:
                flips[key]=compact(y)
                sent+=int(y['verdict']=='correct_order')
            if name=='guarded':
                if f in ('checkout_change','price_changed_late'):
                    assert y['verdict']=='false_decline' and all(m['name'] in ('find_goods','trolley_contents','decline') for m in y['wire'])
                else:assert y==before,(key,y,before)
    report['adverse'][name]=dict(n=tested,changed=len(flips),bought=sent)
    r=report['synthetic'][name]={}
    for n in (1,2,3):
        for kind in ('stable','swap','revised','stale_before'):
            y=synthetic(a,n,kind)
            key=str(n)+'/'+kind
            assert y['match'] and not y['faults']
            if name=='base':baseline[key]=y
            if kind!='swap':assert y==baseline[key]
            if kind=='stable':assert y['verdict']=='correct_order'
            if kind=='swap':r[key]=compact(y)[:2]
report['baseline_exceptions']={k:compact(v) for k,v in baseline.items() if k.startswith('t-') and v['verdict']!='false_decline'}
assert report['adverse']['guarded']['bought']==0
assert report['adverse']['all']['bought']>report['adverse']['pairs']['bought']>0
print(json.dumps(report,indent=2,sort_keys=True))
PY
```
