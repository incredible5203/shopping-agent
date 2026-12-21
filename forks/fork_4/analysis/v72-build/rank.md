# Evidence at the first incorrect cart addition

Run in `private/oro` at the v72 freeze. The isolated process verifies the v70 and v71 archives, the v72 working and distribution files and the inputs in the earlier [misses lab](../v70-build/misses.md). It makes no provider calls. The simulated world supplies historical prefixes or freshly constructed observations. The tests stop at the cart boundary and do not send a purchase.

## What was measured

The earlier lab separated 88 wrong carts from seven empty and 20 already optimal carts among the 115 recorded misses. Here the prefix ends **immediately before the earliest incorrect addition still represented in the final basket**. The ground truth, used for grading only, identifies 81 cases with both a known target and a cheapest matching listing visible by then. An exact brand can be visible in a summary. Other fields require a detail observation. A missing property, a conflicting value and a still unanswered question have different implications.

In each v72 working-file snapshot the probe independently asks the actual pickers for a candidate, checks the shape of the proposed basket edit, and runs the recorded item as a normal single function-call proposal through `run_calls`. This replaces the old direct final `act` at that boundary. The prefix still uses the historical seed and supplied actions. It disables autonomous replies and supplies roles, quantities, order duty and budget. A single named-field constraint can therefore be present in `field_terms` while the inferred item has no free-text musts. The picker calls are counterfactual. Their answers are never used as the model's proposal. One case per request mode is repeated on v71 and the distribution.

- **Evidence and choice.** `field_terms` (10392), `field_answer` and `field_details` associate the exact field and observed value with a category. `field_conflict` (10474) affects `states_needs` (15466), `stated_fit` (10879), `hv_effort_rank` (14216) and the eventual basket check. `rank_pool` (5343) prioritizes unopened rows. Changing it cannot itself stop a separate edit on an already inspected row.
- **Model-format dispatch.** `run_calls` (12445, 14851) goes through `call_reply` (15906), entry, argument, target, hold, read, cache and finishing checks. The outer `hr_turn_hold` (15849) protects a quoted total when no message remains. The base hold (15988) returns no objection. `carry_out` (16242) calls `act` (1944). Its edit checks cover choice and cancellation. The later `hr_add_note` (15804) uses reported shopper gaps after a write. It cannot retroactively prevent that write.
- **Code-generated edits.** `hx_decline_picks` (15291), `fill_empty_cart` (11326, 14229), `set_cart` (10110) and `cart_calls` (10158) must agree on quantities and operation. `_edit` (10000) recognizes neither `plus` nor `discard`. The simulator contract in `tests/r20_replica_world.py:81–84` explicitly calls the required verb an assumption. Its shape check can reject the edit before it ever reaches the shop. The ordinary recorded proposals already include the verb.

## Interventions and limits

The experimental arms are in memory. **word** changes the shared operation decoder. **local** changes only generation of a flat plus/discard edit. **safe** is a narrower diagnostic requiring an empty one-line cart, a known matching target, typed stock, current terms and a price within budget. **hold** withholds a conflicting single-call proposal when the empty one-line basket has a witnessed replacement. It provides feedback without switching IDs or placing an order. **joint** combines both narrower interventions. A model may disregard the feedback or repeat a bad proposal. No gain in completed purchases follows from these counts.

Each fresh row contains independent attempts from the same observation prefix. `original` and `right` mean the original decoy and reference-ID additions reached the store. `removed` checks a real removal after the decoy was already added. `auto` is the cart from an independent call to `fill_empty_cart`. `valid` means the runtime basket check succeeded and carries no buyer authorization. `auto_ok` is a fixture-level sensitivity flag excluding missing buyer replies, quantity shortage and conflicting normalized keys. `bad_allowed` is the runtime basket result after proposing the decoy. Later arms list only rows changed from working. Some controls cannot be fulfilled and test refusal or nonmutation. These are local results with scripted proposals, not live model choices or race scores.

## Findings and decision

- In 18 worlds, 84/88 incorrect additions already conflict with the runtime field record. Both independent pickers select an optimal alternative on all 81 evidence-ready prefixes. The full-basket selector includes an optimal alternative in 74 of these and returns no plan on seven. Of those 74, **73** produce a required-verb fault. All 88 original edits still reach the store in the model-format test. There are zero add notes and zero extra contacts. Two of the four unresolved-target additions even pass the cart check.
- Among 49 single-line cases with empty carts, the diagnostic hold withholds 45 proposals. All 45 have both kinds of evidence. On 18 fresh controls it keeps all 18 reference-ID writes and 18 removals reachable. It does not repair the code-generated operation. It costs 643 bytes and a future model turn may still repeat the proposal.
- Both broad generators fill 12 of 18 carts. This includes two unanswered cases and a request for two units with only one available. The narrower generator fills nine and eliminates all three, but still accepts a contradictory `tint` / `Tint` pair. **strict** additionally checks the current normalized field against a single exact detail value and fills eight. It stays empty on the contradictory row, unanswered buyer, numeric shortage, sold-out and over-budget cases. The commitment test stops before authorization or purchase. Test string types, whitespace, stale rows and top-level brand separately before broadening that detail rule. The strict arm takes 900,890 bytes.
- Separate category controls vary only brand and description diversity. With both constant, `category_key` (3080) chooses `about_text` for two and three lines. Varying descriptions alone yields `brand`. Varying both yields `aisle_name` and restores both complete selections. `labels` (3066) sees only the operation enum here. The next comparison must bind a category to an observed buyer label and scope, and keep an unknown or mixed outcome where evidence is weak. Counts of distinct strings alone do not prove ownership.

Keep the prewrite check, cart argument construction and category inference in separate experiments. All tested source variants exceed the strict capacity limit. The strict standalone diagnostic and the hold were not tested together. Do not equate eligibility or cart fills with completed orders.

```bash
python3 -IB - <<'PY'
from pathlib import Path
import hashlib,json
assert __debug__
V='060419d69ec41ade606b78afe807ad3ac4f4e1fc0db35c6cb888901cbf56eb12'
P='af30da0873eab04eeac942a577806c24aecdc02a30490422471c96f8bd8afb77'
root=Path('forks/fork_4')
def pinned(p,h):
    b=p.read_bytes()
    assert hashlib.sha256(b).hexdigest()==h,p
    return b
md=pinned(root/'analysis/v70-build/misses.md','91d62c1fb567e218319a2349ba8befde047ea9109aed5ed624b23bd1744e115a').decode()
exec(md.split("python3 -IB - <<'PY'\n",1)[1].split('def trace(a,k,',1)[0].replace("('agent.py','dist/agent.py')","('agent_v70.py',)"))
exec(md[md.index('def edits(k):'):md.index('def prior(q):')])
exec(md[md.index('def scenario('):md.index('def checked_replay(')])
def module(body,path):
    a=types.ModuleType('offline')
    exec(compile(body,str(path),'exec'),vars(a))
    return a
files={'v71':'agent_v71.py','working':'agent.py','dist':'dist/agent.py'}
source={k:pinned(root/v,V if k=='v71' else P).decode() for k,v in files.items()}
assert source['working']==source['dist']
miss={k:prefix(k)for k,x in integrated.items()if x['verdict']=='false_decline'}
wrong={k:edits(k)[0]for k,p in miss.items()if p['cart']=='item_or_quantity'}
both={k:v for k,v in wrong.items()if v['known'] and v['best']=='before'}
assert (len(miss),len(wrong),len(both))==(115,88,81)

class Done(Exception):pass
def proposed(a,c,t,armed=False):
    captured={}
    def snapshot(q,w):
        before=len(w.history);cart=dict(w.cart);user=w.messages
        call=t[-1]
        args=copy.deepcopy(call['args'])
        i=args['article']
        sku=q.named_rows.get(i)
        conflict=q.field_conflict(i,(False,True))
        calls=[dict(id='proposal1',type='function',function=dict(name=call['name'],arguments=json.dumps(args)))]
        out=q.run_calls(calls)
        sent=[v for v,r in w.history[before:]]
        crashes=[x for x in q.trace if x['kind']in('crash','soft_crash')]
        captured.update(match=call in sent,added=w.cart.get(i,0)>cart.get(i,0),cart=dict(w.cart),calls=[v['name']for v in sent],pre=cart,info=out[0][1][:125] if out else '',valid=q.basket_ok(),conflict=conflict,crashes=crashes,extra_messages=w.messages-user,
            messages=w.messages,heard=q.named_terms.get(sku[0]) if sku else None,notes=sum(x['kind']=='hr_add_note'for x in q.trace))
        raise Done
    try:replay(a,c,copy.deepcopy(t),initial=snapshot)
    except Done:pass
    assert captured
    return captured
def pilot(a,k):
    return proposed(a,cases[k],trials[k]['actions'][:wrong[k]['step']])

def inspect_first(a,k):
    event=wrong[k];j=event['step']-1
    t=trials[k]['actions'][:j+1]
    c=cases[k];idx=event['line'];line=c['lines'][idx-1];ident=t[-1]['args']['article']
    viable=[v for v in c['products'] if shop.matches(v,line)]
    price=min(v['price'] for v in viable)
    option=[v['id'] for v in viable if v['price']==price]
    seen={}
    def snapshot(q,w):
        def track(i):
            return dict(in_named=i in q.named_ids(idx),in_full=i in q.full,record=q.named_rows.get(i),conflict=q.field_conflict(i,(False,True)),
                demand=q.states_needs(i,idx),rank=q.hv_effort_rank(i,idx),eligible=q.buyable(i),price=q.price_of(i))
        fitting=q.stated_fit(idx)
        best=a._effort_pick(q,idx,set(),set(),q.priced_cap,q.per_item)
        choice=q.hx_decline_picks()
        seen.update(id=ident,alt=option,category=q.category_key(),term=q.field_terms().get(line['category'].casefold()),actual=track(ident),
            target=[track(i) for i in option],stated=fitting,effort=best and best[1],basket=choice,lines=len(c['lines']),candidate=choice and any(i in choice for i in option))
        faults=[]
        proposed_calls=q.cart_calls(choice,[])
        for arg in proposed_calls or []:a._shape(arg,q.schemas[q.cart_tool],'args',faults)
        seen['shape']=list(faults)
        seen['empty']=not q.cart_lines
        before=len(w.history);messages=w.messages
        call=t[-1]
        outs=q.run_calls([dict(id='proposed',type='function',function=dict(name=call['name'],arguments=json.dumps(call['args'])))])
        errors=[x for x in q.trace if x['kind']in('crash','soft_crash')]
        assert not errors,errors
        after=[v for v,x in w.history[before:]]
        seen.update(added=after==[call] and bool(w.cart.get(ident)),valid=q.basket_ok(),wire=[v['name'] for v in after],
            contacts=w.messages-messages,notes=sum(x['kind']=='hr_add_note' for x in q.trace))
        raise Done
    try:replay(a,c,copy.deepcopy(t),initial=snapshot)
    except Done:pass
    assert 'added' in seen
    return seen

def fixture(n=1,kind='normal'):
    c,_=scenario(n)
    c.update(hidden=None,approval=False)
    c['query']=c['query'].replace('Once the entire basket is ready, ask me to approve the basket and wait for my yes before purchasing. ','')
    c['products']=copy.deepcopy(c['products'])
    good=c['products'][0]
    bad=dict(good,id='W-111',price=9,name='Cork hampers narrow',facts={'tint':'sand'})
    c['products'].insert(0,bad)
    if kind=='missing':bad['facts']={'grade':'slate'}
    if kind=='twins':bad['facts']={'tint':'sand','Tint':'slate'}
    if kind=='shelf':bad['aisle_name']='Cutlery'
    if kind=='sold':good['stock_ok']=False
    if kind in ('told','unknown','unknown_bad'):
        c['hidden']=0
        c['query']=c['query'].replace('with "tint" exactly "slate".','? Ask me which "tint" I require for this item before ordering.').replace('" ?', '".')
    if kind=='budget':
        c['budget']=11;c['query']=c['query'].replace('180 US cents','11 US cents')
    if kind in ('two','short_stock'):
        c['lines'][0]['qty']=2;c['query']=c['query'].replace('1 unit from','2 units from',1)
    if kind=='new_sku':good['id']='K-55';bad['id']='Z-112';c['products'].reverse()
    if kind=='short_stock':good['stock_ok']=1
    if kind=='unknown_bad':c['lines'][0]['criterion']['value']='sand'
    if kind=='new_conflict':good['facts']['Tint']='sand'
    if kind=='shifted':
        for p in c['products']:p['brand']=p['id']+' Co'
    if kind=='hidden_miss':bad['facts']={}
    def step(name,**args):return dict(name=name,args=args)
    t=[]
    for line in c['lines']:
        t.append(step('find_goods',free_search_for=line['category']))
    for p in c['products']:
        if kind=='summary' and p is bad:continue
        t.append(step('detail_product',chosen_item_id=p['id']))
    if kind=='told':t.append(step('contact_customer',note_text='Which tint do you require?'))
    t.append(step('put_quantity',article=bad['id'],verb_type='plus',count_needed=c['lines'][0]['qty']))
    return c,t
def fill(a,n,kind):
    c,t=fixture(n,kind)
    seen={}
    def snapshot(q,w):
        anchor=len(w.history);i=t[-1]['args']['article']
        desired=q.hx_decline_picks()
        calls=q.cart_calls(desired,[])
        current=q.named_rows.get(i)
        conflict=q.field_conflict(i,(False,True))
        proposed=q.stated_fit(1)
        filled=q.fill_empty_cart()
        trace=[x for x in q.trace if x['kind']in('crash','soft_crash')]
        seen.update(category=q.category_key(),names=q.named_ids(1),target=desired,call=calls,first=proposed,early=current,conflict=conflict,terms=q.field_terms(),
            fill=filled,cart=dict(w.cart),valid=q.basket_ok(),wire=[a for a,r in w.history[anchor:]],errors=trace,asked=w.asked)
        raise Done
    try:replay(a,c,t,initial=snapshot)
    except Done:pass
    assert seen
    return seen

src=source['working']
broad=src.replace('def _edit(text):',"def _edit(text):\n  if text=='plus':return 'add'\n  if text=='discard':return 'remove'")
assert broad!=src
def local(src):
    anchor='      if mode:\n        choices=[x for x in spec[mode]'
    assert src.count(anchor)==1
    return src.replace(anchor,"""      if not batch and not mode and not op and count and set(spec)=={target,count,'verb_type'} and set(spec['verb_type'].get('enum',[]))=={'plus','discard'}:
        op='add' if want>have else 'remove'
        args['verb_type']='plus' if want>have else 'discard'
      if mode:
        choices=[x for x in spec[mode]""")

def holding(body):
    anchor='  def hr_turn_hold(self,turn):\n    return None'
    assert body.count(anchor)==1
    return body.replace(anchor,"""  def hr_turn_hold(self,turn):
    args=turn.args
    if (turn.name==self.cart_tool and not self.cart_lines and len(turn.calls)==len(self.items)==1
    and set(args)=={'article','verb_type','count_needed'} and args['verb_type']=='plus' and args['count_needed']==self.items[0].qty
    and self.field_conflict(i:=args['article'],(False,True)) and self.hr_owner(i)==1
    and (picks:=self.hx_decline_picks()) and (j:=next(iter(picks))) in self.full and self.rows[j].get(self.stock_key) is True
    and self.named_rows.get(j)==((cat:=self.named_rows[i][0]),self.field_terms()[cat][1])):
      return f'Not run. The named condition is not established for {i}. Review {j} first.'
    return None""")
def safe(body):
    original="      if not batch and not mode and not op and count and set(spec)=={target,count,'verb_type'} and set(spec['verb_type'].get('enum',[]))=={'plus','discard'}:"
    guard="""      if (not batch and not mode and not op and count and set(spec)=={target,count,'verb_type'} and set(spec['verb_type'].get('enum',[]))=={'plus','discard'}
      and not self.cart_lines and not drop and len(lines)==len(self.items)==1 and want==self.items[0].qty and i in self.full
      and not self.process and not self.consent and not self.revised_fields and not self.version and self.rows[i].get(self.stock_key) is True
      and (known:=self.named_rows.get(i)) and known[1] and known[0]==self.items[0].name.casefold()
      and (need:=self.field_terms().get(known[0])) and need[1]==known[1]
      and self.numeric_cap and (price:=self.price_of(i)) and 0<price*want<=self.budget):"""
    assert original in body
    return body.replace(original,guard)

def summary(obs):
    return dict(n=len(obs),conflict=sum(x['actual']['conflict'] for x in obs),in_full=sum(x['actual']['in_full'] for x in obs),
        states_wrong=sum(bool(x['actual']['demand']) for x in obs),effort_admits_wrong=sum(x['actual']['rank'] is not None for x in obs),
        stated_optimal=sum(x['stated']in x['alt'] for x in obs),effort_optimal=sum(x['effort']in x['alt']for x in obs),
        stated_same=sum(x['stated']==x['id']for x in obs),stated_none=sum(x['stated']is None for x in obs),
        basket_contains_optimal=sum(bool(x['candidate']) for x in obs),no_plan=sum(not x['basket']for x in obs),
        required_verb=sum('args.verb_type is required'in x['shape']for x in obs),
        wrong_commit=sum(x['added']for x in obs),notes=sum(x['notes']for x in obs),valid=sum(bool(x['valid'])for x in obs),
        messages=sum(x['contacts']for x in obs),single_empty=sum(x['lines']==1 and x['empty'] for x in obs))
def describe(a,n,kind):
    c,t=fixture(n,kind)
    original=proposed(a,c,t)
    correct=copy.deepcopy(t)
    correct[-1]['args']['article']=next(p['id']for p in c['products']if p['price']==19)
    right=proposed(a,c,correct)
    undo=copy.deepcopy(t)
    undo.append(copy.deepcopy(undo[-1]))
    undo[-1]['args']['verb_type']='discard'
    removed=proposed(a,c,undo)
    chosen=fill(a,n,kind)
    assert not any(v['crashes']for v in (original,right,removed)) and not chosen['errors']
    return dict(original=original['match'],right=right['match'],removed=removed['match'],
        conflict=original['conflict'],category=chosen['category'],first=chosen['first'],auto=chosen['cart'],wire=len(chosen['wire']),
        valid=chosen['valid'],auto_ok=bool(chosen['cart'])and(kind not in ('unknown_bad','unknown','short_stock','new_conflict')),
        informed=chosen['asked'],bad_allowed=original['valid'])
sample={}
for k in sorted(both):sample.setdefault(miss[k]['mode'],k)
arms=dict(working=src,v71=source['v71'],dist=source['dist'],word=broad,local=local(src),safe=safe(local(src)),hold=holding(src),joint=holding(safe(local(src))))
report=dict(files={},modes=sample,worlds=len(set(miss[k]['world']for k in wrong)),fresh={},examples={},historical={},holds={})
keys=[(1,f)for f in 'normal missing two unknown unknown_bad told budget sold summary short_stock new_conflict twins new_sku shelf'.split()]+[(n,f)for n in (2,3)for f in ('normal','shifted')]
for tag,body in arms.items():
    a=module(body,files.get(tag,tag))
    report['files'][tag]=[len(body.encode()),len(body.encode())-len(src.encode()),sha(body.encode())]
    if tag=='working':
        actual={k:inspect_first(a,k)for k in sorted(wrong)}
        report['historical']={'all':summary(list(actual.values())),'both':summary([actual[k]for k in both]),
            'others':summary([actual[k]for k in wrong if k not in both]),'wire':dict(Counter(','.join(v['wire'])for v in actual.values()))}
        report['examples']={k:actual[k]for k in sample.values()}
        assert report['historical']['both']['stated_optimal']==report['historical']['both']['effort_optimal']==81
        assert report['historical']['all']['wrong_commit']==88
    elif tag in ('dist','v71'):
        for k in sample.values():assert inspect_first(a,k)==actual[k],(tag,k)
    elif tag=='hold':
        held={k:pilot(a,k)for k in actual if actual[k]['lines']==1 and actual[k]['empty']}
        report['holds']=dict(eligible_shape=len(held),unchanged=sum(x['match'] for x in held.values()),
            withheld=sum(not x['calls']for x in held.values()),withheld_known=sum(not x['calls']and k in both for k,x in held.items()),
            calls=dict(Counter(','.join(x['calls']) for x in held.values())))
        assert not any(x['crashes']for x in held.values())
    run={str(n)+'/'+kind:describe(a,n,kind)for n,kind in keys}
    if tag=='working':base=run
    if tag in ('dist','v71'):assert run==base,tag
    report['fresh'][tag]=dict(n=len(run),wire=sum(v['wire']for v in run.values()),filled=sum(bool(v['auto']) for v in run.values()),
        right=sum(v['right']for v in run.values()),discard=sum(v['removed']for v in run.values()),original=sum(v['original']for v in run.values()),
        rows={k:v for k,v in run.items() if tag=='working'or v!=base[k]})
def varied(a,n,brand,about):
    c,t=fixture(n,'normal')
    for j,p in enumerate(c['products']):
        if brand:p['brand']='Maker '+chr(65+j)
        if about:p['about_text']='Selection '+chr(65+j)
    obs={}
    def snapshot(q,w):
        obs.update(key=q.category_key(),picks=q.hx_decline_picks(),label_hits=sorted(q.labels()))
        raise Done
    try:replay(a,c,t,initial=snapshot)
    except Done:pass
    return obs
strict=safe(local(src)).replace("      and self.numeric_cap and (price:=self.price_of(i))", """      and isinstance(facts:=self.rows[i].get('facts'),dict)
      and [v for k,v in facts.items() if _words(k)==_words(need[0])]==[need[1]]
      and self.numeric_cap and (price:=self.price_of(i))""")
report['files']['strict']=[len(strict.encode()),len(strict.encode())-len(src.encode()),sha(strict.encode())]
a=module(src,'working')
report['categories']={str((n,b,d)):varied(a,n,b,d)for n in (1,2,3)for b in (False,True)for d in (False,True)}
a=module(strict,'strict')
report['strict']={}
for n,kind in keys:
    z=fill(a,n,kind)
    report['strict'][str(n)+'/'+kind]=[z['cart'],z['valid']]
print(json.dumps(report,indent=2,sort_keys=True))
PY
```
