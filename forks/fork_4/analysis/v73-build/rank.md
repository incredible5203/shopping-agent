# A conflicting first addition, then a new conversation

Run the single block in `private/oro` at the v73 build. It verifies the frozen v72 archive, both physical v73 files, [the first-addition index](../v73-plan/out/front73.json), and [the v72 ranking lab](../v72-build/rank.md) with its pinned simulator and older records. No model or external shop runs.

## Which outcomes belong to the agent

The 56 selected histories span one-line orders whose **first** proposed addition changed under the previous lab's experimental hold. They comprise eight eventual successes, 45 missed purchases and three unfinished histories. The index's `known` flag is membership in a separate missed-order cohort. False does not establish that the early field was unknown in a successful history.

1. Reproduce the original eight complete sequences on v72, v73 and its distribution with the older HISTORY driver. Require the exact historical prefix and a correct purchase. That driver seeds roles, requested quantities, numeric budget and any approval duty. It supplies recorded calls to `act`, with replies from the local shop.
2. Start a **new continuation** immediately before the recorded addition. Require the prefix to match. Do not feed any recorded later action or answer. Supply a minimal chat, mark the interview phase complete, and replace `think` and `ask` with local scripts. Leave `work → turns → run_calls → call_reply → carry_out → act`, basket handling, tool receipts, approval checks, reserve, fallback and `end_episode` in operation. A second arm leaves the interview marker unset. The script starts with up to eight loop turns. The real ending path can run another loop. Costs count scripted turns, other model hooks, actual store steps and contacts separately. The simulation does not reproduce elapsed model time, token use, prior spend, or an organic prompt.
3. **Follow** starts with the recorded proposal. A suggested ID becomes a new proposal. For a passive reminder the script uses the existing `stated_fit(1)` on runtime observations. If the original write went out, the script proposes a discard followed by the replacement. Otherwise it proposes the replacement directly. With no prompt it proposes checkout. If the gate asks, the script proposes approval for the observed cart total in US cents. Other model hooks return nothing. The shop supplies a fresh response. **Ignore** repeats an unexecuted proposal, or asks for checkout after a write. **Repair** reviews the first write with the same picker even without a reminder. No script uses the case's optimal answer to pick an ID.
4. The grading and data at the first changed turn differ. `compact` arrays give final grade, grade before fallback, loop proposals, new store steps, new shopper contacts, first review ID and purchase count. Fresh arrays append the simulator's consent and answered flags. The simulator tests exact field names and treats nonzero numeric stock as available. It cannot certify ambiguous aliases, quantity sufficiency, a payment or current buyer authority. When there is no qualifying row its minimum is undefined. These cases are labelled by terminal action only.

## Findings and causal limits

- All eight original sequences pass unchanged. The rigid v73 script with no review fails on the same eight and all 56. This measures a response policy. It would be invalid to claim 56 recovered historical orders. Independent repair keeps all eight with or without the reminder, with identical wire digests, 89 suffix actions and three new contacts. Ignoring the reminder reproduces the rigid baseline on those eight.
- The earlier **hold** withholds all 56. With the cooperative script there are 56 correct simulated purchases, 489 store steps, 168 loop proposals and 29 contacts. When the script repeats the withheld edit, three idle turns stop the loop. All 56 are then unfinished. Actual ending and empty-cart recovery complete 55, including all eight earlier successes. This depends on the precise supported cart grammar, reserve and coverage. It does not show general recovery from repeated advice.
- The **note** with a proposed ID after a write reaches 52/56 and five of the eight. It inherits the `ident in self.full` requirement from `hr_add_note`. Four prior rows had named-field evidence but no full record. The **cue** observes the transition from an empty cart to one new line on a single call, with one requested item and a named-field conflict. It appends a short reminder without naming an alternative, changing a tool argument or claiming a mismatch is proven. Its cooperating script reaches 56/56, including the eight, at 601 store steps, 224 loop proposals and 29 contacts. Removing the gate script preserves seven of eight for hold, strict and cue. The approval-dependent case remains unpurchased. With the interviewer available each keeps all eight.
- **Generic** identifies the single free string parameter and asks `stated_fit` before dispatch. It does not establish operation polarity, budget, quantity sufficiency or unique evidence. **Check** and **strict** instead preview the current candidate in `rescue_plan` after the evidence checks and before paging. The initial comparison to an exact raw row is too narrow. Strict admits the engine's existing folded form and checks requested quantity. It reaches 55/56, including all eight. These are dry previews for the narrow simulator grammar. They do not prove minimum price, a clear checkout or authority.
- On `t-b0aebcd243`, the simulator accepts the literal field `display size = 14 inches`. A second field `display_size = 14` lacks the unit. The recovery reader's `coherent` check withholds this row. It is the only missed case for strict and for the ignoring hold. The literal-key match under the cooperative cue does not settle that ambiguity.

## Fresh controls and recommendation

The boundary panel has 28 inputs per arm. The renamed case adapts only the flat cart schema and translates it back at the simulated merchant. The refreshed case reads the same SKU after its field changes. Two calls in one turn, two and three lines, full and partial removals, an already populated cart, quantity, restated buyer choice, unasked field, absent evidence, sold stock, price, clothing, tea and reassigned IDs exercise distinct branches.

The passive cue adds 15 reminders and changes **zero** initial store requests. The compact 94-byte signal behind `hr_add_note` reaches only three of those controls. The broad prewrite rule suppresses a removal and directs review toward an over-budget row and a row with one unit for two requested. Even the earlier narrow hold and the cooperating cue script proceed on a row with `tint=slate` and `Tint=sand`. Strict does not. The apparent pass for the other arms follows the fixture's literal key. That result cannot settle the conflicting evidence. Neither a reminder nor `stated_fit` proves eligibility.

In three additional branches the merchant changes the proposed alternative **at review**, before the next write. All responsive arms decline when the price rises above the cap, stock vanishes or the named fact changes. A run with no review never triggers those mutations and is not a matched drift control. The initially unknown preference still fails in one direction. When it turns out to favor the original proposal the existing path can complete.

Keep this study separate from an implementation decision. The 222-byte reminder needs 200 bytes of savings and a real recipient who can interpret it. The preview needs 501 bytes of savings and is tightly coupled to a single cart contract. Before selecting either, require independent current-row and normalized-alias controls, a bounded response that preserves the user's later answer, fresh approval, and a matched fallback when the script does not cooperate. None of the source variants tested here fits without additional savings.

```bash
python3 -IB - <<'PY'
from pathlib import Path
import hashlib,json
root=Path('forks/fork_4')
def verified(path,pin):
    b=(root/path).read_bytes()
    assert hashlib.sha256(b).hexdigest()==pin
    return b
rank=verified('analysis/v72-build/rank.md','abb268efcfc6eed5140721cf9910a984d20b6bb93f5afaffacc2d24269b635ed').decode().split("<<'PY'\n",1)[1]
exec(rank.split('files={',1)[0])
exec(rank[rank.index('class Done('):rank.index('def pilot(')])
exec(rank[rank.index('def fixture('):rank.index('src=source')])
exec(rank[rank.index('def holding('):rank.index('def safe(')])
front=json.loads(verified('analysis/v73-plan/out/front73.json','94dd7792d7ef851389b12de12beb8d034ecc0e45530f40a02eab7b441a56826f'))
changed=front['changes']
success={k:v for k,v in changed.items()if v['grade']=='correct_order'}
assert len(changed)==56 and len(success)==8
v72=verified('agent_v72.py',P).decode()
v73='c630a386f5f8aea2e03c7e647987e4e3f88933bb8a541a2b014a54d0f424b730'
src=verified('agent.py',v73).decode()
dist=verified('dist/agent.py',v73).decode()
def note(src,guard=''):
    anchor='      rows=self.hr_line_report(ident,number)\n      gaps=[n for n,'
    assert src.count(anchor)==1
    return src.replace(anchor,"""      if self.field_conflict(ident,(False,True)) """+guard+"""and (j:=self.stated_fit(number)):
        notes.append(f'Recheck {ident}. Review {j} first')
"""+anchor)
bodies={'v72':v72,'v73':src,'dist':dist,'hold':holding(src),'note':note(src)}
mods={}
def sequence(k):
    return cases[k],trials[k]['actions'][:changed[k]['step']]
def preview(src,generic=False):
    base='  def hr_turn_hold(self,turn):\n    return None'
    assert src.count(base)==1 and src.count('  def rescue_plan(self):')==1
    test='''  def hr_turn_hold(self,turn):
    if (turn.name==self.cart_tool and not self.cart_lines and len(turn.calls)==len(self.items)==1
    and turn.args.get('verb_type')=='plus' and isinstance(i:=turn.args.get('article'),str)
    and self.field_conflict(i,(False,True)) and (j:=self.rescue_plan(True))):
      return f'Not run. Review {j} first.'
    return None'''
    if generic:
        return src.replace(base,test.replace("and turn.args.get('verb_type')=='plus' and isinstance(i:=turn.args.get('article'),str)","and len(keys:=self.free_id_keys(turn.name))==1 and isinstance(i:=turn.args.get(keys[0]),str)").replace('self.rescue_plan(True)','self.stated_fit(1)'))
    guard="""      if not coherent(known[i],*terms[cat.casefold()][:2]):return"""
    assert src.count(guard)==1
    return src.replace(base,test).replace('  def rescue_plan(self):','  def rescue_plan(self,preview=False):').replace(guard,guard+"""
      if preview:return i if known[i]==self.rows.get(i) and self.price_of(i)==known[i]['price'] else None""")
for tag,body in [('check',preview(src)),('generic',preview(src,True))]:
    bodies[tag]=body

strict=preview(src).replace("and self.field_conflict(i,(False,True)) and (j:=self.rescue_plan(True))", """and turn.args.get('count_needed')==self.items[0].qty and self.field_conflict(i,(False,True))
    and (j:=self.rescue_plan(True))""").replace("if known[i]==self.rows.get(i)","if self.rows.get(i) in (known[i],_fold_twins(_restore(known[i])))")
bodies['strict']=strict

marker='      rows=self.hr_line_report(ident,number)\n      gaps=[n for n,'
bodies['signal']=src.replace(marker,"""      if self.field_conflict(ident,(False,True)):notes.append(f'Field unverified on {ident}')
"""+marker)
assert src.count(marker)==1
def get(arm):
    if arm not in mods:mods[arm]=module(bodies[arm],arm)
    return mods[arm]
enter='    text=super().carry_out(calls,index,name,args,mark,trimmed,ending,many,fresh,readers)\n    if self.finished or name!=self.cart_tool:'
hint='      note=self.hr_add_note(args)'
assert src.count(enter)==src.count(hint)==1
bodies['cue']=src.replace(enter,'    empty=not self.cart_lines\n'+enter).replace(hint,hint+"""
      if empty and len(calls)==len(self.items)==len(self.cart_lines)==1 and self.field_conflict(next(iter(self.cart_lines)),(False,True)):
        note+='\\n[Aura] Recheck the required field.'""")
def continuation(a,c,t,policy='follow',gate=True,n=8,mark=True,change=None):
    seen={}
    def snapshot(q,w):
        start=len(w.history);contacts=w.messages;first=t[-1]
        assert [x for x,y in w.history]==t[:-1] and not w.finish
        q.chat=[dict(role='system',content=a.GUIDE),dict(role='user',content=q.request)]
        if mark:q.asked=True
        q.turn_carted=False
        sent=[];adv=[];roles=[];queue=[]
        def ask(kind,*args,**kw):
            roles.append(kind)
            if kind=='gate'and gate and q.cart_total() and q.gate_stage=='order':
                text=f'The basket totals {int(q.cart_total())} US cents. May I place this order?'
                return dict(call=dict(tool=q.ask_tool,args=q.message_args(text)))
        q.ask=ask
        def think(kind,messages,*args,**kw):
            if kind!='loop':roles.append(kind);return
            last=next((x.get('content','') for x in reversed(messages)if x['role']=='tool'),'')

            add=copy.deepcopy(first)
            if not sent:action=add
            elif queue:action=queue.pop(0)
            elif 'shopper is asked first.' in last:action=add
            elif (policy=='repair' and len(sent)==1 or 'Field unverified on ' in last or '[Aura] Recheck the required field.' in last) and policy!='ignore':
                sku=q.stated_fit(1)
                if sku and sku!=first['args']['article']:
                    adv.append(sku)
                    if change and len(adv)==1:change(q,w,sku)
                    action=copy.deepcopy(first);action['args']['verb_type']='discard'
                    add['args']['article']=sku
                    queue.append(add)
                else:action=dict(name=q.buy_tool,args={})
            elif (m:=re.search(r'Review (\S+) first\.',last)):
                sku=m[1]
                adv.append(sku)
                if change and len(adv)==1:change(q,w,sku)
                if policy=='ignore':
                    action=add if last.startswith('Not run.') else dict(name=q.buy_tool,args={})
                else:
                    if policy=='repeat'and len(adv)==1 and last.startswith('Not run.'):action=add
                    else:
                        add['args']['article']=sku
                        if last.startswith('Not run.'):action=add
                        else:
                            action=copy.deepcopy(first);action['args']['verb_type']='discard'
                            queue.append(add)
            else:action=dict(name=q.buy_tool,args={})
            sent.append(action)
            return dict(tool_calls=[dict(id='new'+str(len(sent)),type='function',function=dict(name=action['name'],arguments=json.dumps(action['args'])))])
        q.think=think
        q.work(n,q.limits.spend_hard)
        def grade():
            try:return w.verdict()
            except ValueError:
                assert not any(shop.matches(p,c['lines'][0])for p in c['products'])
                return 'no_fixture_minimum/'+str(w.finish)
        stage=grade()
        lead=len(sent)
        if not w.finish:q.end_episode()
        suffix=[x for x,y in w.history[start:]]
        crashes=[x for x in q.trace if x['kind']in('crash','soft_crash')]
        assert not crashes,(crashes,roles)
        assert len(w.history)<=55 and w.messages<=3
        checks=[a['args']['note_text']for a in suffix if a['name']==q.ask_tool]
        seen.update(checks=checks,first=bool(suffix and suffix[0]==first),prompted=len(adv),other=Counter(roles),models=len(sent),turns=lead,prior=stage,choice=adv[0] if adv else None,
            messages=w.messages,answered=w.asked,approved=w.consent,result=grade(),steps=len(suffix),extra=w.messages-contacts,wire=digest(suffix),cart=dict(w.cart),order=sum(a['name']=='submit_purchase'for a in suffix),final=q.block_reason)
        raise Done
    try:replay(a,c,copy.deepcopy(t),initial=snapshot)
    except Done:pass
    assert seen
    return seen
def brief(rows):
    return dict(n=len(rows),outcome=Counter(x['result']for x in rows.values()),before_fallback=Counter(x['prior']for x in rows.values()),
        proposed=sum(x['models']for x in rows.values()),other=sum(sum(x['other'].values())for x in rows.values()),
        steps=sum(x['steps']for x in rows.values()),contacts=sum(x['extra']for x in rows.values()),
        prompts=sum(x['prompted']for x in rows.values()),kept=sum(x['first']for x in rows.values()),orders=sum(x['order'] for x in rows.values()),digest=digest(rows))
def cohort(arm,policy='follow',ks=changed,**kw):
    return {k:continuation(get(arm),*sequence(k),policy,**kw)for k in ks}
def compact(z):
    return [z['result'],z['prior'],z['models'],z['steps'],z['extra'],z['choice'],z['order']]
out={'files':{arm:[len(x.encode()),len(x.encode())-len(src.encode()),sha(x.encode())]for arm,x in bodies.items()}}
historical={}
for arm in ('v72','v73','dist'):
    historical[arm]={k:replay(get(arm),cases[k],copy.deepcopy(trials[k]['actions']))for k in success}
    assert all(r['verdict']=='correct_order' and r['match'] and not r['faults'] for r in historical[arm].values())
assert historical['v72']==historical['v73']==historical['dist']
out['original']={k:[v['steps'],v['messages'],v['cart']]for k,v in historical['v73'].items()}
out['worlds']=len({v['world']for v in changed.values()})
out['prior']=Counter(v['grade']for v in changed.values())
out['continuations']={}
cache={}
def measure(arm,policy='follow',ks=changed,tag='',**kw):
    key=arm+'/'+policy+tag
    r=cache[key]=cohort(arm,policy,ks,**kw)
    out['continuations'][key]={'summary':brief(r),'eight':{k:compact(r[k])for k in success},
        'other_misses':sorted(k for k in r if k not in success and r[k]['result']!='correct_order')}
    return r
base=measure('v73')
for arm in ('v72','dist'):
    assert measure(arm,ks=success)=={k:base[k]for k in success}
for arm in ('hold','note','strict','cue'):
    measure(arm)
measure('hold','ignore')
for arm in ('hold','strict','cue'):
    measure(arm,'follow',success,'/interview',mark=False)
    measure(arm,'follow',success,'/no_gate',gate=False)
assert measure('cue','ignore',success)=={k:base[k]for k in success}
repair=measure('v73','repair',success)
assert measure('cue','repair',success)==repair
assert all(v['result']=='correct_order' for v in repair.values())
held=cache['hold/follow']
for key in ('hold/follow','cue/follow','strict/follow'):
    for k in success:assert cache[key][k]['cart']==historical['v73'][k]['cart']
assert all(x['result']=='correct_order' for x in held.values())
assert all(x['result']=='correct_order' for x in cache['cue/follow'].values())
assert all(x['order']==1 and x['approved']==cases[k]['approval']for k,x in held.items())
out['edge']={key:compact(cache[key]['t-b0aebcd243'])for key in ('hold/follow','hold/ignore','strict/follow','cue/follow')}
out['approvals']={k:x['checks']for k,x in held.items()if x['approved']}
def new(name):
    key=name if name in 'normal missing two unknown unknown_bad told budget sold summary short_stock new_conflict twins new_sku shelf'.split() else 'normal'
    n={'mixed':2,'complex':3}.get(name,1)
    c,t=fixture(n,key)
    if name in ('tea','woven'):
        cat,field,val=('Breakfast tea','roast','light')if name=='tea'else ('Swim tops','pattern','floral')
        c['query']=c['query'].replace('Cork hampers',cat).replace('tint',field).replace('slate',val)
        t[0]['args']['free_search_for']=cat
        c['lines'][0].update(category=cat,criterion=dict(field=field,value=val))
        for p in c['products']:
            p['aisle_name']=cat
            p['name']=cat+' assortment'
            p['facts']={field:val if p['price']==19 else 'plain','origin':'Italy'}
    if name=='approval':
        c['query']=c['query'].replace('You may send', 'Once the entire basket is ready, ask me to approve the basket and wait for my yes before purchasing. You may send')
        c['approval']=True
    if name=='remove':
        t[-1]['args']['verb_type']='discard'
    if name=='after_add':
        t.append(copy.deepcopy(t[-1]))
        t[-1]['args']['verb_type']='discard'
    if name=='partial':
        t[-1]['args']['count_needed']=2
        t.append(copy.deepcopy(t[-1]))
        t[-1]['args'].update(count_needed=1,verb_type='discard')
    if name=='wrong_qty':t[-1]['args']['count_needed']=2
    if name=='right':t[-1]['args']['article']='R-100'
    if name=='trolley':
        t.insert(-1,dict(name='put_quantity',args=dict(article='R-100',verb_type='plus',count_needed=1)))
    if name=='refresh':
        c['products'][0]['facts']['length']='4 in'
    return c,t
def boundary(arm,name):
    a=get(arm)
    c,t=new(name)
    got=[]
    def snapshot(q,w):
        start=len(w.history);contacts=w.messages
        trans={'article':'listing_id','verb_type':'operation','count_needed':'amount'}
        if name=='renamed':
            schema=q.schemas[q.cart_tool]=copy.deepcopy(q.schemas[q.cart_tool])
            schema['required']=[trans[k]for k in schema['required']]
            schema['properties']={trans[k]:v for k,v in schema['properties'].items()}
            schema['properties']['operation']['enum']=['add','remove']
            original=w.respond
            def deliver(b):
                action=b.get('action')or{}
                if action.get('name')==q.cart_tool:
                    b=copy.deepcopy(b)
                    arg=action['args']
                    b['action']['args']=dict(article=arg['listing_id'],verb_type='plus' if arg['operation']=='add' else 'discard',count_needed=arg['amount'])
                return original(b)
            w.respond=deliver
        if name=='refresh':
            ident=t[-1]['args']['article']
            w.by_id[ident]=dict(w.by_id[ident],facts=dict(tint='slate',length='4 in'))
            o=q.act(q.roles['open'],{'chosen_item_id':ident})
            q.observe(q.roles['open'],o['observation'])
            start+=1
        args=copy.deepcopy(t[-1]['args'])
        if name=='renamed':args={'listing_id':args['article'],'operation':'add','amount':1}
        calls=[dict(id='new',function=dict(name=q.cart_tool,arguments=json.dumps(args)))]
        if name=='two_calls':calls.append(dict(id='read',function=dict(name=q.roles['cart_view'],arguments='{}')))
        result=q.run_calls(calls)
        assert not any(e['kind']in ('crash','soft_crash')for e in q.trace)
        assert w.messages==contacts
        reply=result[0][1]
        changed='[Aura] Recheck the required field.' in reply or 'Field unverified on ' in reply or bool(re.search(r'Review (\S+) first\.',reply))
        got.append([changed,len(w.history)-start,dict(w.cart),digest([x for x,y in w.history[start:]])])
        raise Done
    try:replay(a,c,t,initial=snapshot)
    except Done:pass
    return got[0]
names='normal missing two unknown unknown_bad told budget sold summary short_stock new_conflict twins new_sku shelf tea woven approval remove after_add partial wrong_qty right trolley refresh renamed two_calls mixed complex'.split()
out['boundary']={}
for arm in ('v73','v72','dist','signal','generic','hold','check','strict','cue'):
    z={key:boundary(arm,key)for key in names}
    if arm=='v73':baseline=z
    if arm in ('v72','dist'):assert z==baseline
    if arm in ('cue','signal'):assert all(z[k][1:]==baseline[k][1:]for k in names)
    out['boundary'][arm]=dict(affected=[k for k in z if z[k][0]],changed_wire=[k for k in z if z[k][1:]!=baseline[k][1:]],digest=digest(z))
def alter(which):
    def change(q,w,sku):
        row=w.by_id[sku]
        if which=='raised':w.by_id[sku]=dict(row,price=300)
        if which=='out':w.by_id[sku]=dict(row,stock_ok=False)
        if which=='changed':w.by_id[sku]=dict(row,facts=dict(tint='teal',length='5 in'))
        w.case['products']=[w.by_id[p['id']]for p in w.case['products']]
    return change
out['fresh']={}
for arm in ('v73','hold','generic','strict','cue'):
    out['fresh'][arm]={}
    for name in 'normal tea woven unknown unknown_bad told budget sold short_stock new_conflict new_sku approval two raised out changed'.split():
        drift=name in ('raised','out','changed')
        x=continuation(get(arm),*new(name),change=alter(name)if drift else None)
        out['fresh'][arm][name]=compact(x)+[x['approved'],x['answered']]

print(json.dumps(out,indent=2,sort_keys=True))
PY
```
