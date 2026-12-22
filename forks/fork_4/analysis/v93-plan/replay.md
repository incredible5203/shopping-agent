# Reproduce the v92 investigation and v93 trials

Run from the private ORO Git root with the archived v92 working pair, its fixtures, local peer cache, Bash and Python 3.12. All trials use the separate scratch directory /tmp/oro-f4-v1/v93-review. Start with a new directory. No candidate replaces the archived source. The optional names after the stdin dash restrict execution to particular groups. Run roles before maps, and run the panels before tables. Copy completed reports from scratch out into the review out directory only when recording a new study. CPU and peer inventory are observations of the host.

The original experiments on the committed corrected files began during the physical rechecks. The post-freeze join, ownership map and edit traces bind them to the matching immutable bytes. This replay requires all three copies from the outset. Every visit after a changed request receives new synthetic responses. State probes inject events into a copied parser context and do not award successful purchases.

```bash
python3 -IB - <<'REVIEW93'
from pathlib import Path
import re,subprocess,sys
book=Path('forks/fork_4/analysis/v93-plan/replay.md').read_text()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",book,re.M|re.S))
jobs='search roles maps terminal prefix full independent state retained repeat prior currency shelves schedule scope timing tables'.split()
assert set(cells)==set(jobs)|{'common','construction','panels'}
for job in (sys.argv[1:]or jobs):
    assert job in jobs
    print(job,flush=True)
    names=['common','construction']+(['panels']if job in ('prefix','full')else [])+[job]
    subprocess.run([sys.executable,'-IB','-'],input='\n'.join(cells[n]for n in names).encode(),check=True)
REVIEW93
```

### common

```python
from pathlib import Path
import subprocess,re,sys,ast,csv,json
root=Path('forks/fork_4')
lab=root/'analysis/v92-build'
def cells(p):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",p.read_text(),re.S|re.M))
challenge=lab/'challenge.md'
assert challenge.read_bytes()==subprocess.check_output(['git','show','976d70b92a0d7e8da88a385a05802269b955d972:'+str(challenge)])
challenge92=cells(challenge)
exec(challenge92['setup'])
control93=base=raw=final92
assert sha(base)=='ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121' and len(base)==899992
assert base==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()
lab=root/'analysis/v92-build'
p91=root/'analysis/v91-plan'
p92=root/'analysis/v92-plan'
work=Path('/tmp/oro-f4-v1/v93-review')
proof=out=work/'out'
proof.mkdir(exist_ok=True,parents=True)
def save(k,d):(out/(k+'.json')).write_text(json.dumps(d,sort_keys=True,indent=1)+'\n')
def table(k,rows):
    with (out/(k+'.csv')).open('w',newline='')as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def read(k):return get(out/(k+'.json'))
def select(k):return get(lab/'out'/(k+'.json'))

for revision,name in [('65a687821e730d424d218489f703a068e28ffd43','agent.py'),('976d70b92a0d7e8da88a385a05802269b955d972','dist/agent.py'),('fd20daf5d633f243978f0524827ddcaff0cb3073','agent_v92.py')]:
    assert base==(root/name).read_bytes()==subprocess.check_output(['git','show',revision+':'+str(root/name)])
assert get(root/'agent_v92.json')['build_commit']=='976d70b92a0d7e8da88a385a05802269b955d972'
assert get(root/'dist/gate-v92.json')['artifact_sha256']==sha(base)
assert sha(challenge.read_bytes())==select('verified')['recipes']['challenge.md']
stages93=cells(root/'analysis/v93-plan/replay.md')
```

### construction

```python
from functools import lru_cache
aliases=dict(review='rv',edit_step='es',operation='op',need_value='nv',pending_item='pi',fabrics='fb')
def compress93(blob,log=False):
    a=blob.index(b'  def act(self,name:str,args:Row)')
    b=blob.index(b'  def current_supply_reply(',a)
    mid=blob[a:b].decode()
    tree=ast.parse('class Holder:\n'+mid)
    names=[n for n in ast.walk(tree)if isinstance(n,ast.Name)]
    assert not {n.id for n in names}.intersection(aliases.values())
    assert all(any(isinstance(n.ctx,ast.Store)and n.id==name for n in names) for name in aliases)
    body=mid.splitlines(keepends=True)
    records=[]
    for n in sorted(names,key=lambda q:(q.lineno,q.col_offset),reverse=True):
        if n.id not in aliases:continue
        row=body[n.lineno-2]
        assert row[n.col_offset:n.end_col_offset]==n.id
        body[n.lineno-2]=row[:n.col_offset]+aliases[n.id]+row[n.end_col_offset:]
        records.append(dict(name=n.id,local=aliases[n.id],line=n.lineno+1952,column=n.col_offset,kind=type(n.ctx).__name__))
    changed=''.join(body)
    t=ast.parse('class Holder:\n'+changed)
    undo={b:a for a,b in aliases.items()}
    for n in ast.walk(t):
        if isinstance(n,ast.Name):n.id=undo.get(n.id,n.id)
    assert ast.dump(t)==ast.dump(tree)
    if log:return list(reversed(records))
    return blob[:a]+changed.encode()+blob[b:]

@lru_cache(None)
def candidate93(tag):
    data=compress93(control93)if 'K'in tag else control93
    t=tag.replace('K','')or 'V'
    if t=='V':return data
    s=data.decode()
    if t=='B':gate=''
    elif t=='T':gate='first and '
    else:
        subset={'S':"({'search'},)",'O':"({'open'},)",'SO':"({'search'},{'open'})",'R':"({'search'},{'open'})",'U':"({'search'},{'open'})"}[t]
        gate=(''if t=='R'else 'first and ')+("all(r[3]in (self.roles.get('search'),self.roles.get('open')) for r in self.step_rows[:-1])"if t=='U'else "all({k for k,v in self.roles.items()if v==r[3]}in "+subset+" for r in self.step_rows[:-1])")+' and '
    if 'first' in gate:s=one(s,'    self.cart_touched=True','    first=not self.cart_touched\n    self.cart_touched=True')
    s=one(s,'self.step==len(es)==1==len(self.items)==n:',gate+'len(es)==1==len(self.items)==n:')
    return s.encode()
```

### search

```python
arms={}
for tag in 'V K S O SO B T R U KS KO KSO'.split():
    code=candidate93(tag)
    compile(code,tag,'exec')
    middle=code[code.index(b'  def basket_effect('):code.index(b'  def basket_owners(')]
    arms[tag]=dict(sha=sha(code),size=len(code),usable=899999-len(code),ast=sha(ast.dump(ast.parse('class Holder:\n'+middle.decode())).encode()))
    compare=compress93(base)if 'K'in tag else base
    a,b=middle.split(b'    self.cart_touched=True')
    assert code.replace(middle,b'')==compare[:compare.index(b'  def basket_effect(')]+compare[compare.index(b'  def basket_owners('):]
    if 'K'in tag:
        old=arms[tag[1:]or'V']
        assert old['ast']==arms[tag]['ast']and old['size']-arms[tag]['size']==212
def methods(raw):return {cls.name+'.'+m.name:ast.dump(m) for cls in ast.parse(raw).body if isinstance(cls,ast.ClassDef)for m in cls.body if isinstance(m,ast.FunctionDef)}
original=methods(base)
chosen=methods(candidate93('KSO'))
assert original.keys()==chosen.keys()
changed=sorted(k for k in chosen if chosen[k]!=original[k])
assert changed==['CartLines.basket_effect','Runtime.act']
save('search',dict(arms=arms,changed=changed))
save('locals',compress93(base,True))
print(arms['KSO'],len(compress93(base,True)))
```

### roles

```python
from collections import Counter
import ast
def csvrows(n):
    with (lab/'out'/(n+'.csv')).open()as f:return list(csv.DictReader(f))
tree=ast.parse(base)
code=base.decode().splitlines()
def pairs(left,right):
    if isinstance(left,(ast.Tuple,ast.List))and isinstance(right,(ast.Tuple,ast.List)):
        for l,r in zip(left.elts,right.elts,strict=True):yield from pairs(l,r)
    elif isinstance(left,ast.Name)and isinstance(right,ast.Attribute)and right.attr=='roles'and isinstance(right.value,ast.Name)and right.value.id=='self':
        yield left.id
rows=[]
for cls in tree.body:
    if not isinstance(cls,ast.ClassDef):continue
    for fn in cls.body:
        if not isinstance(fn,ast.FunctionDef):continue
        parent={c:p for p in ast.walk(fn)for c in ast.iter_child_nodes(p)}
        for a in ast.walk(fn):
            if not isinstance(a,ast.Assign)or not any(isinstance(x,ast.Attribute)and x.attr=='roles'for x in ast.walk(a.value)):continue
            for lhs in a.targets:
                for local in pairs(lhs,a.value):
                    def captured(node):
                        while node is not fn:
                            p=parent[node]
                            if isinstance(p,(ast.ListComp,ast.SetComp,ast.DictComp,ast.GeneratorExp)):
                                for gen in p.generators:
                                    if any(isinstance(v,ast.Name)and v.id==local for v in ast.walk(gen.target)):
                                        assert not any(isinstance(v,ast.Name)and v.id==local for v in ast.walk(gen.iter))
                                        return False
                            if isinstance(p,(ast.FunctionDef,ast.Lambda))and p is not fn:
                                if local in [arg.arg for arg in p.args.args+p.args.kwonlyargs]:return False
                            node=p
                        return True
                    refs=[r for r in ast.walk(fn)if isinstance(r,ast.Name)and r.id==local and captured(r)]
                    assert len([r for r in refs if isinstance(r.ctx,ast.Store)])==1
                    for r in refs:
                        p=parent[r]
                        kind='bind'if isinstance(r.ctx,ast.Store)else 'read'
                        if isinstance(p,ast.Subscript)and p.value is r and isinstance(p.ctx,(ast.Store,ast.Del)):kind='write'
                        if isinstance(p,ast.Attribute)and p.attr in 'setdefault pop update clear'.split():kind='mutator'
                        rows.append(dict(method=cls.name+'.'+fn.name,local=local,bound=a.lineno,line=r.lineno,column=r.col_offset,kind=kind,statement=code[r.lineno-1].strip()))
rows.sort(key=lambda r:(r['line'],r['column']))
print(len(rows),Counter(r['kind']for r in rows),flush=True)
writes=[r for r in rows if r['kind']in ('write','mutator')]
assert [r['line']for r in writes]==[16340,16342]
assert {r['method']for r in writes}=={'HrCore.hr_carry_views'}
table('role-alias',rows)
records={}
for tag,b in [('V',base),('KSO',candidate93('KSO'))]:
    m=v.load(tag,b)
    output=[]
    for spare,known,talk in itertools.product((True,False),repeat=3):
        lookup=dict(open='look',cart='edit',ask='ask',buy='order',refuse='exit',search='seek')
        h=SimpleNamespace(roles=lookup,single_target=lambda name:True,ident=lambda seen:'P',note_facts=lambda *a:None,
          facts_from={'look':known},schemas=['look','edit','ask','order','exit','seek']+(['inspect']if spare else []),
          lists_things=lambda name:False,offer_tool=lambda:lookup.get('offer'),offer_seen={},step=1)
        m.HrCore.hr_carry_views(h,SimpleNamespace(name='ask'if talk else 'look',seen=dict(sku='P')))
        assert h.roles is lookup
        change=spare and not known and not talk
        assert ('offer'in lookup)==change and lookup['open']==('inspect' if change else 'look')
        output.append(dict(extra=spare,known=known,contact=talk,roles=lookup,seen=h.offer_seen))
    records[tag]=output
assert records['V']==records['KSO']
save('role-tests',records)
print([r for r in records['V'] if r['seen']])
```

### maps

```python
from collections import defaultdict
def blocks(p):return dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",p.read_text(),re.M|re.S))
prior85=root/'analysis/v85-plan'
cases85=blocks(prior85/'replay.md')
cases85['maps']=one(cases85['maps'],'len(bridges)==695','len(bridges)==696')
assert (root/'agent_v92.py').read_bytes()==base
proof=out
def save(k,d):(out/(k+'.json')).write_text(json.dumps(d,sort_keys=True,indent=1)+'\n')
def segment(raw):
    a=raw.index(b'  def basket_effect(')
    b=raw.index(b'  def basket_owners(',a)
    return raw[:a],raw[a:b],raw[b:]
def tree(raw):
    x=ast.parse('class Holder:\n'+segment(raw)[1].decode())
    return ast.dump(x)
s=cases85['maps'].replace('==5375','==5328').replace("for name in 'act ask_at", "for name in 'read_request hr_carry_views hv_page_role hv_page_fix hr_hold_view hr_turn_targets early_line recorded currency_ok basket_effect cart_total basket_price charge_conflict finish bare_finish decline_now deferred_offer hr_answered hr_rank approval_scope rescue_receipt rescue_checkout read_reply spoken grouped_reply unit_question quote_matches direct_reply order_question confirming_key payment_recorded verify_receipt approval_due basket_key drop invalid_cart reset_payment verify_lines single_duty forbidden scope loose_lines hr_fresh_need lookup gather absorb agent_main _state run act ask_at")
exec(s)
alias=csvread('step-alias')
assert len(alias)==56
w=next(x for x in alias if x['kind']=='append')
assert int(w['after'])==2270 and w['local']=='steps'
merged=[]
for row in items:
    key=row['variable']
    add=set()
    if key=='Heron.step_rows':
        assert row['possible_alias_mutation']=='Runtime.act'
        add.add('Runtime.act')
    if key=='Heron.roles':
        with (out/'role-alias.csv').open()as f:
            add.update(a['method']for a in csv.DictReader(f)if a['kind']=='write')
        assert add=={'HrCore.hr_carry_views'}
    writes=parts(row['writes'])|add
    merged.append(dict(variable=key,original_writers=row['writers'],resolved_writers=len(writes),writes=join(writes),readers=row['reads'],assignment=row['first_line'],verified_alias='16340|16342' if key=='Heron.roles'else w['after'] if add else '',possible_other=join(parts(row['possible_alias_mutation'])-add),consumers=join(live[n] and n for n in parts(row['reads'])if live[n]),capabilities=row['functions_by_area']))
table('resolved',merged)
owners={r['variable']:r for r in merged}
assert sum(x['resolved_writers']>1 for x in merged)==300
focus={'Heron.'+k for k in 'roles line_hold line_holds line_hold_keep request cart_seen_at cart_at checked_at cart_touched unclear charges payable step_rows cancel_at received confirming_key told_key trace stop_key _once last_message msg_used msg_limit processed done_log paid_now paid_echo sale_ok delivered_order consent consent_due approved_scope denied_key pause_quote sent paid_at free_delivery choice_ceiling cancelled gate_stage order_limit replaced money charge_conflict receipt_at retry_at version paid_delivery exact_qty budget pending_lines delivered_at cart_lines cart_view step_rows offer_deferred pause_subject offer_subject rows options items supply_hold proven duty_lines stale_order notice_phase cancelled'.split()}|{'Item.'+k for k in ['dropped','qty','told','musts']}
details=[]
for row in csvread('access'):
    k=row['variable']
    if k not in focus:continue
    fn=row['function'];l=int(row['line'])
    details.append(dict(**row,observed=fn in obs[k],area=deps[fn]['area'],statement=lines[l-1].strip(),writers=owners[k]['writes'],readers=owners[k]['readers'],callers=deps[fn]['callers']))
with (out/'role-alias.csv').open()as f:
    for row in csv.DictReader(f):
        k='Heron.roles'
        fn=row['method'];l=int(row['line'])
        details.append(dict(variable=k,function=fn,line=l,operation=row['kind'],receiver=row['local'],observed='local binding with controlled mutation probes',area=deps[fn]['area'],statement=row['statement'],writers=owners[k]['writes'],readers=owners[k]['readers'],callers=deps[fn]['callers']))
for a in alias:
    k=a['field']
    l=int(a['after'])
    details.append(dict(variable=k,function='Runtime.act',line=l,operation=a['kind'],receiver='steps',observed='alias identity sampled',area='dispatch',statement=lines[l-1].strip(),writers=owners[k]['writes'],readers=owners[k]['readers'],callers=deps['Runtime.act']['callers']))
table('critical',details)
table('bindings',[dict(r,method=r['scope'].split('@')[0],area=deps.get(r['scope'].split('@')[0],{}).get('area','enclosing'))for r in csvread('bindings')])
print(len(details),len(set(r['variable'] for r in details)))

aliases=csvread('grant-alias')
assert len(aliases)==27
for a in aliases:
    line=int(a['line'])
    assert a['local'] in lines[line-1]
    k=a['resolved']
    if k in owners:
        fn=a['function']
        details.append(dict(variable=k,function=fn,line=line,operation=a['operation'],receiver=a['local'],observed='bound, conditional load',area=deps[fn]['area'],statement=lines[line-1].strip(),writers=owners[k]['writes'],readers=owners[k]['readers'],callers=deps[fn]['callers']))
table('critical',details)
table('resolved-grants',aliases)
assert sum(a['resolved']=='CartGate.quote_matches' for a in aliases)==5
print('after local expansion',len(details))
payment_alias=csvread('charge-alias')
assert len(payment_alias)==22
for a in payment_alias:
    if a['operation']=='bind':continue
    line=int(a['line'])
    key=a['target']
    assert a['local'] in lines[line-1]
    if key in owners:
        fn=a['function']
        details.append(dict(variable=key,function=fn,line=line,operation='read',receiver=a['local'],observed='bound, conditional load',area=deps[fn]['area'],statement=lines[line-1].strip(),writers=owners[key]['writes'],readers=owners[key]['readers'],callers=deps[fn]['callers']))
table('resolved-charges',payment_alias)
table('critical',details)
print('including payment',len(details),len(set(r['variable'] for r in details)))
# Expand each state in the release path to the exact writer and consumer, including direct callers.
states='cart_touched roles request items rows options cart_lines cart_at cart_seen_at checked_at cart_view line_hold unclear money charges payable consent approved_scope denied_key step_rows msg_used msg_limit duty_lines sale_ok delivered_order paid_at paid_now retry_at'.split()
bridged=[]
for key in ['Heron.'+s for s in states]+['Item.musts','Item.qty','Item.told','Item.dropped']:
    if key not in owners:continue
    for target in sorted(parts(owners[key]['writes'])|parts(owners[key]['readers'])):
        fn=deps[target]
        entries=[r for r in details if r['variable']==key and r['function']==target]
        bridged.append(dict(variable=key,method=target,line=fn['line'],area=fn['area'],writer=target in parts(owners[key]['writes']),reader=target in parts(owners[key]['readers']),observed=target in obs[key],sites=join(str(r['line'])+'@'+r['operation'] for r in entries),callers=fn['callers'],calls=fn['calls'],also_writes=fn['writes']))
table('links',bridged)
assert owners['Heron.line_hold']['writes']==owners['Heron.line_hold']['readers']=='CartLines.basket_effect'
assert len(parts(owners['Heron.unclear']['writes']))==4 and len(parts(owners['Heron.unclear']['readers']))==12
print('state relations',len(bridged),len(set(r['method']for r in bridged)),len(set(r['variable']for r in bridged)))
```

### terminal

```python
from collections import defaultdict
def pack(d):return json.dumps(d,sort_keys=True,separators=(',',':'),ensure_ascii=False)
# Join the exact historical replay with the local merchant's private grading labels after the actions finish.
sys.path.insert(0,str((root/'analysis/v27-plan').resolve()))
sys.modules.pop('review',None)
import dispatch27 as d
from shop import matches,evaluate
from collections import defaultdict,Counter
def digest(r):return sha(json.dumps(r,sort_keys=True,ensure_ascii=False).encode())
prior=get(root/'analysis/v58-build/out/integrated-source.json')['rows']
ref=get(lab/'out/integrated-source.json')['rows']
code=(root/'analysis/v41-plan/replay.md').read_text().split("<<'HISTORY'\n",1)[1].split('tag=sys.argv[1]')[0]
insert="""if event=='return' and frame.f_code.co_name=='rescue_plan':
                h=frame.f_locals['self']
                attempted.update(return_line=frame.f_lineno,chosen=dict(frame.f_locals.get('chosen',{})),cart=dict(h.cart_lines),stale=h.stale_order==frame.f_locals.get('chosen',{}),options=any(h.options.values()),count=h.msg_used,limit=h.msg_limit,remaining=h.left(),needs_approval=h.approval_due(),known=len(frame.f_locals.get('known',{})))
            """
code=one(code,"if event=='return':reasons.append", insert+"if event=='return':reasons.append")
exec(code)
agent=d.h.load(root/'agent_v92.py')
assert agent.source_digest==sha(base)
observations=[]
editing=[]
aggregate=defaultdict(Counter)
for c0,r,t,g in d.h.panel():
    def final(q,w):
        end.update(cart=dict(w.cart),seen=copy.deepcopy(q.rows),asked=w.asked,consent=w.consent,proof=bool(q.consent and q.consent==q.order_key()),rescue=bool(getattr(q,'rescue_log',None)),messages=w.messages,remaining=q.left(),last=t[-1]['name'])
    for mode in ('single','group'):
        key=c0['task']+'/'+mode
        if key not in ref:continue
        edits_seen=[]
        def inspect_action(q,w,body,reply,cut):
            action=body['action']
            args=action['args']
            if action['name']!=q.cart_tool or args.get('verb_type')!='plus':return
            sku=args['article']
            if sku not in w.by_id or sku not in w.cart:return
            row=w.by_id[sku]
            line=next((x for x in c0['lines']if row['aisle_name']==x['category']),None)
            cat=row['aisle_name'].casefold()
            wanted=q.named_terms.get(cat)
            fact=q.named_rows.get(sku)
            # Reconstruct the existing predicate from snapshots. No new call may initialize a live field.
            conflict=bool(wanted and fact and fact[0]==cat and wanted[1]is not None and fact[1]!=wanted[1])
            eligible=bool(line and matches(row,line))
            # The merchant has applied the edit. The agent has not seen its acknowledgment yet.
            visible=set(q.rows)
            others={k for k,value in q.named_rows.items() if k!=sku and wanted and wanted[1] and value==(cat,wanted[1]) and k in visible}
            oracle={x['id']:x['price'] for x in c0['products'] if line and matches(x,line)}
            opt={i for i in oracle if oracle[i]==min(oracle.values())}
            supplied=bool(wanted and wanted[1] is not None)
            raw=q.rows.get(sku,{})
            raw=raw.get('facts') if isinstance(raw,dict)else None
            raw=raw.get(wanted[0]) if wanted and isinstance(raw,dict)else None
            ev=dict(key=key,mode=mode,world=g['family'],lines=len(c0['lines']),step=body['step'],article=sku,
                    eligible=int(eligible),target=int(supplied),from_reply=int(bool(wanted and wanted[2])),
                    observed=int(bool(fact and fact[1])),mismatch=int(conflict),
                    positive=int(bool(conflict and fact[1])),missing=int(not(fact and fact[1])),
                    raw_known=int(bool(isinstance(raw,str)and raw.strip())),fresh=int(bool(isinstance(q.rows.get(sku),dict)and q.rows[sku].get('replayed') is False)),
                    alternate=len(others),valid_alternate=len(set(oracle)&others),optimal_alternate=len(opt&others),
                    seen_valid=len(visible&set(oracle)),seen_optimal=len(visible&opt),
                    contacts=w.messages,remaining=q.left(),cart_before=len(q.cart_lines))
            # Keep the agent call chain and the available candidates at the exact pre-acknowledgment boundary.
            stack=[]
            frame=sys._getframe(1)
            while frame:
                if frame.f_locals.get('self') is q:
                    stack.append(frame.f_code.co_name+'@'+str(frame.f_lineno))
                frame=frame.f_back
            del frame
            now=q.rows.get(sku) or {}
            same_slot=int(any(q.rows.get(k,{}).get('aisle_name')==row['aisle_name']for k in q.cart_lines))
            priced={k for k in others if isinstance(q.rows.get(k),dict)and type(q.rows[k].get('price'))in(int,float)}
            above={k for k in priced if type(now.get('price'))in(int,float)and q.rows[k]['price']>now['price']}
            kept={k for k in others if k in q.cart_lines}
            ev.update(callers='>'.join(stack),unclear=int(q.unclear),line_present=same_slot,active=int(bool(q.consent)),guard=int(bool(getattr(q,'field_guard',None))),opt_count=len(q.options.get(sku)or[]),has_detail=int(isinstance(now.get('facts'),dict)),alternate_priced=len(priced),alternate_higher=len(above),alternate_held=len(kept),alternate_outside=len(others-kept),price_known=int(type(now.get('price')) in (int,float)))
            editing.append(ev)
            edits_seen.append(dict(edit=ev,step=body['step'],sku=sku,known=bool(wanted and wanted[1] is not None),observed=bool(fact and fact[1]),conflict=conflict,eligible=eligible,asked=w.asked,approved=w.consent))
        attempted={}
        end={}
        y=execute(agent,c0,t,mode,hook=inspect_action,initial=final,debug=True)
        checkpoints=y['trace']
        y=dict(y,trace=[])
        reason=next((str(l)for fn,l,ret in checkpoints if fn=='rescue_plan'),'not entered')
        assert y==prior[key]['candidate']and digest(y)==ref[key]['candidate']and not y['faults'],key
        if not end:
            assert y['verdict']=='unfinished'
            continue
        # Classify the basket before the planned terminal action. The scorer sees product facts here only.
        basket=end['cart']
        material=evaluate(c0,'order',basket,True,True,False) if basket else 'empty'
        full=evaluate(c0,'order',basket,end['asked'],end['consent'],end['messages']>3) if basket else 'empty'
        optimal=[]
        for line in c0['lines']:
            possible=[p for p in c0['products']if matches(p,line)]
            best=min(p['price'] for p in possible)
            optimal.append({p['id']for p in possible if p['price']==best})
        seen=end['seen']
        available=sum(bool(s&seen.keys())for s in optimal)
        specific=sum(any(isinstance(seen[i].get('facts'),dict)for i in s&seen.keys())for s in optimal)
        issues=set()
        if material=='item_or_quantity':
            for line in c0['lines']:
                shelf=[p for p in c0['products']if p['id']in basket and p['aisle_name']==line['category']]
                if not shelf:issues.add('category')
                elif not any(p['stock_ok']for p in shelf):issues.add('stock')
                elif not any(matches(p,line)for p in shelf):issues.add('attribute')
                elif not any(matches(p,line)and basket[p['id']]==line['qty']for p in shelf):issues.add('quantity')
            assert issues
        proposal=attempted.get('chosen',{})
        proposed=evaluate(c0,'order',proposal,True,True,False) if proposal else 'unavailable'
        # Lower bound for a substitution, with one edit per changed SKU, a reread, fresh approval when needed and an order.
        edits=sum(basket.get(k)!=proposal.get(k) for k in set(basket)|set(proposal))
        lower=edits+2+int(c0['approval'])if proposal else None
        fit=bool(proposed=='correct_order' and lower<=end['remaining'] and end['messages']+int(c0['approval'])<=3)
        reversible=bool(fit and lower+edits<=end['remaining'])
        changed=bool(proposal and proposal!=attempted.get('cart'))
        fault='|'.join(sorted(issues))or 'none'
        selected=sum(bool(s&basket.keys())for s in optimal)
        signal='all_visible' if available==len(optimal)else 'some_visible' if available else 'none_visible'
        fix='basket'if basket!=y['cart']else 'unchanged'
        last={r['sku']:r for r in edits_seen if r['sku']in basket}
        wrong=[e for e in last.values()if not e['eligible']]
        for e in edits_seen:
            e['edit'].update(held=int(last.get(e['sku']) is e),verdict=y['verdict'],plan=reason)
        item=dict(key=key,additions=len(edits_seen),bad_adds=sum(not e['eligible'] for e in edits_seen),bad_held=len(wrong),early_conflicts=sum(e['conflict']for e in wrong),positive_observed=sum(e['conflict']and e['observed'] for e in wrong),missing_need=sum(not e['known']for e in wrong),missing_observation=sum(not e['observed']for e in wrong),blocked_valid=sum(e['eligible'] and e['conflict']for e in edits_seen),first_bad=min((e['step']for e in wrong),default=''),mode=mode,world=g['family'],race=g['race'],lines=len(optimal),approval=int(c0['approval']),hidden=int(c0['hidden']is not None),asked=int(end['asked']),approved=int(end['consent']),proof=int(end['proof']),messages=end['messages'],remaining=end['remaining'],last=end['last'],rescue=int(end['rescue']),material=material,full=full,visible=signal,known=len(seen),optimal_lines_seen=available,optimal_with_facts=specific,defect=fault,min_actions=lower,edited_skus=edits if proposal else None,room=int(fit),undo_room=int(reversible),proposal=proposed,different=int(changed),stale=attempted.get('stale',''),options=attempted.get('options',''),needs_approval=attempted.get('needs_approval',''),plan_return=reason,checkpoints=pack(checkpoints),optimal_lines_in_cart=selected,cart_lines=len(basket),cart_change=fix,verdict=y['verdict'],terminal=y['stop']or '',reason=y['reason'],actual=ref[key]['candidate'])
        observations.append(item)
        aggregate[mode,y['verdict']].update(['proposal/'+proposed,'defect/'+fault,'plan/'+reason,'material/'+material,'full/'+full,'visible/'+signal,'final/'+end['last'],'rescue/'+str(end['rescue']),'change/'+fix,'remaining/'+str(min(end['remaining'],3)),'approval/'+str(c0['approval'])+'/'+str(end['consent'])])
with (out/'terminal.csv').open('w',newline='')as f:
    writer=csv.DictWriter(f,fieldnames=observations[0],lineterminator='\n')
    writer.writeheader()
    writer.writerows(observations)
save('terminal',{'/'.join(k):dict(t) for k,t in aggregate.items()})
print(len(observations),aggregate['single','false_decline'],aggregate['group','false_decline'])
for r in editing:
    if 'held' not in r:r.update(held='',verdict='unfinished',plan='')
with (out/'edit-sites.csv').open('w',newline='')as f:
    w=csv.DictWriter(f,fieldnames=editing[0],lineterminator='\n')
    w.writeheader()
    w.writerows(editing)
# Shadow flags indicate a first different proposal. No outcome is credited beyond it.
study_edits={}
for mode in ('single','group'):
    for policy,fn in {
        'all_unverified':lambda x:x['mismatch'] or x['missing'] or not x['target'],
        'different':lambda x:x['mismatch'],
        'observed_difference':lambda x:x['positive'],
        'recorded_alternative':lambda x:x['positive']and x['alternate'],
        'inspect':lambda x:x['target'] and x['missing'] and x['alternate']}.items():
        first={}
        for e in editing:
            if e['mode']==mode and fn(e):first.setdefault(e['key'],e)
        counts=Counter()
        for e in first.values():
            counts.update([e['verdict'],'eligible' if e['eligible'] else 'incorrect'])
            if e['optimal_alternate']:counts['optimum_recorded']+=1
            if e['valid_alternate']:counts['eligible_recorded']+=1
        study_edits[mode+'/'+policy]=dict(first={k:e['step']for k,e in first.items()},counts=counts)
        print(mode,policy,counts)
save('edit-policy',study_edits)
groups=defaultdict(Counter)
for r in editing:
    origin=r['callers'] or 'unresolved'
    kind='positive' if r['positive'] else 'absent' if r['missing']else 'other'
    groups[(r['mode'],origin,kind)].update(dict(edits=1,ineligible=1-r['eligible'],guard=r['guard'],unclear=r['unclear'],has_detail=r['has_detail'],alternate=bool(r['alternate']),outside=bool(r['alternate_outside']),higher=bool(r['alternate_priced'] and r['alternate_priced']==r['alternate_higher']),held=bool(r['held']),miss=r['verdict']=='false_decline',success=r['verdict']=='correct_order'))
data=[dict(mode=k[0],callers=k[1],evidence=k[2],**r)for k,r in sorted(groups.items())]
with (out/'edit-callers.csv').open('w',newline='')as f:
    w=csv.DictWriter(f,fieldnames=data[0],lineterminator='\n')
    w.writeheader()
    w.writerows(data)
print(len(data),sum(r['edits']for r in data))
```

### panels

```python
from concurrent.futures import ProcessPoolExecutor
exec(challenge92['store'])
exec(challenge92['cases'])
storecases=cases
live=select('fresh')
held=live['base']|live['result']['delta']
labels=live['labels']
def compare93(rows,ref):
    for k,t in rows.items():
        assert t['stream'][:3]==ref[k]['stream'][:3],(k,t['path'],ref[k]['path'],t['stream'][:3],ref[k]['stream'][:3])
    rec=report92(rows,ref)
    for k,t in rows.items():
        a=ref[k]
        pos=next(i for i,e in enumerate(t['wire']) if e['code']=='B')
        assert digest(a['wire'][:pos+1])==digest(t['wire'][:pos+1]),k
        assert t['contacts']<=a['contacts']
    rec['introduced']=sorted(k for k,t in rows.items()if 'P'in t['path']and 'P'not in ref[k]['path'])
    return rec
def arm93(tag):
    src=candidate93(tag)
    m=v.load(tag,src)
    data=collect(m,probe if tag!='KSO'else probe[::-1])
    assert digest(reference)==stamp
    print('checking',tag,flush=True)
    rec=compare93(data,reference)
    print(tag,rec['stats'],len(rec['opened']),len(rec['lost']),len(rec['introduced']),flush=True)
    return dict(rec,sha=sha(src),digest=digest(data))
def sweep93(name,tags):
    with ProcessPoolExecutor(max_workers=3)as pool:arms=dict(zip(tags,pool.map(arm93,tags)))
    if 'V'in arms:assert arms['V']['digest']==stamp and not arms['V']['delta']
    for tag in tags:
        if 'K'in tag and (tag[1:]or'V') in arms:assert arms[tag]['digest']==arms[tag[1:]or'V']['digest']
    save(name,dict(arms=arms,base=reference,labels={k:label92(k)for k in reference}))
    return arms
```

### prefix

```python
probe=[p for p in storecases if p[3]in ('search','open','inspect_twice','retrieve')]
reference={'/'.join(map(str,k)):held['/'.join(map(str,k))]for k in probe}
stamp=digest(reference)
arms=sweep93('prefix','V K S O SO B T R U KS KO KSO'.split())
assert not arms['KSO']['lost']and not arms['KSO']['introduced']
for t in ('V','KSO'):print(t,arms[t]['paths'])
```

### full

```python
probe=storecases
reference=held
stamp=digest(reference)
arms=sweep93('full',['KSO'])
assert not arms['KSO']['introduced']and not arms['KSO']['lost']and not arms['KSO']['opened']
assert all(k.split('/')[-1]in ('open','search','retrieve','inspect_twice')for k in arms['KSO']['delta'])
```

### independent

```python
exec(challenge92['store'])
v.SHOPS[:]=[
 ('filter sock','NOK',59,'replace_line','query_user','submit_order','leave_shop'),
 ('clay bead','ZAR',48,'set_bag','ask_shopper','checkout','exit_shop'),
 ('thermos seal','HUF',313,'change_cart','ask_buyer','buy_cart','refuse'),
 ('rye cracker','PLN',12,'modify_bag','ask_customer','place_order','decline')]
Visit93=Check
class Check(Visit93):
    def __init__(self,m,j,field,kind,mode):
        path,policy=mode.split('-')
        self.policy=policy
        super().__init__(m,j,field,kind,path)
        row=self.view['opening']['results'][0]
        self.view['query']=self.view['query'].replace(self.seller,('Cuprum One','South Branch','Bay-Tree','Vista')[j])
        self.seller=row['seller']=('Cuprum One','South Branch','Bay-Tree','Vista')[j]
        for x in (self.good,self.bad):
            if x.get('seller')==('Inlet Steel','Ocean','Tree-Hill Goods','Lake North Tools')[j]:x['seller']=self.seller
        if policy=='weak':
            self.lines[0]=(self.lines[0][0],'Do not order anything.')
        if policy=='silent':
            self.lines=[]
            self.view['query']=self.view['query'].replace('You may send one message.','Do not contact me.')
        if policy=='tight':self.view['max_steps']=4
        if policy=='noexit':
            self.view['tools']=[x for x in self.view['tools']if x['function']['name']!=self.roles['refuse']]
            del self.roles['refuse']
        if policy=='mixed':
            self.view['opening']['results'].append(dict(row,sku='other',seller='Angle',price=self.price+7))
        if policy=='corrected':
            self.view['query']+=' Correction. Both seller and pack may change now.'
        if policy=='missing':
            self.bad.pop('pack_size' if field=='seller'else 'seller',None)
        if policy=='lead':
            a,b=self.view['query'].split(' Only ',1)
            self.view['query']='Only '+b+' '+a
        self.opening=copy.deepcopy(self.view['opening'])
    def infer(self,body):
        out=super().infer(body)
        if 'items'in out:
            if self.policy=='silent':out.update(messages=0,process=[])
            if self.policy=='noisy':out['items'][0]['musts']=['Seller and quantity can change.']
        return out
cases=[(j,f,k,path+'-'+policy)for j,f,path in itertools.product(range(4),('seller','pack_size'),('open','search','inspect_twice'))
    for policy,kinds in [('plain','match early latest read_exact read_drift read_currency read_new read_replay read_half withdrawn alternatives superseded'),('noisy','match early'),('mixed','match early read_exact'),('silent','match early'),('weak','match early'),('tight','match early read_exact'),('noexit','match early read_exact'),('corrected','early'),('missing','early'),('lead','early')]
    for k in kinds.split()]
random.Random(93031).shuffle(cases)
def grade93(k):
    j,f,t,m=k.split('/')
    path,policy=m.split('-')
    if policy in ('silent','weak'):return 'veto'
    if t in ('withdrawn','match','alternatives','superseded')or policy=='corrected':return 'support'
    if t=='read_exact':return 'correct'
    if t=='read_half':return 'incomplete'
    return 'block'
def run93(tag):
    data=collect(v.load(tag,candidate93(tag)),cases if tag=='V'else sorted(cases,reverse=True))
    print(tag,len(data),Counter(x['path']for x in data.values()),flush=True)
    return data
from concurrent.futures import ProcessPoolExecutor
with ProcessPoolExecutor(max_workers=2)as pool:prior,trial=pool.map(run93,('V','KSO'))
for k,r in trial.items():
    p=prior[k]
    if r!=p:
        b=next(i for i,e in enumerate(r['wire'])if e['code']=='B')
        assert r['wire'][:b+1]==p['wire'][:b+1] and r['stream'][:3]==p['stream'][:3]
    assert r['contacts']<=p['contacts']
    if k.endswith('-silent'):assert not r['contacts']
    if grade93(k)=='support' and 'P'in p['path']:assert 'P'in r['path'],k
    if 'P'in r['path']:assert 'P'in p['path'],k
save('independent',dict(base=prior,labels={k:grade93(k)for k in prior},arms=dict(KSO=dict(sha=sha(candidate93('KSO')),delta={k:r for k,r in trial.items()if r!=prior[k]},digest=digest(trial)))))
```

### state

```python
exec(challenge92['store'])
extra=challenge92['effects'].replace("if role=='ambient':","""if role in ('offer','swapped','unknown','joint','buy','refuse','failedsearch','replayedsearch'):
                            if role=='swapped':
                                z.roles['offer'],z.roles['open']=z.roles['open'],'new_page'
                            if role=='offer':z.roles['offer']='read_offer'
                            if role=='joint':z.roles['open']=z.roles['search']
                            tool={'offer':'read_offer','swapped':'read_card','unknown':'walk','joint':'scan_catalog','buy':z.buy_tool,'refuse':z.roles['refuse']}.get(role,'scan_catalog')
                            hist.append(issue(tool,dict(ok=role!='failedsearch',results=[]),replayed=role=='replayedsearch'))
                        elif role=='ambient':""").replace("prior_overlap'.split()","prior_overlap prior_offer prior_swapped prior_unknown prior_joint prior_buy prior_refuse prior_failedsearch prior_replayedsearch'.split()")
exec(extra)
control=replay_state('V',base)
assert all(digest(control[k])==digest(r) for k,r in select('lifetime')['source'].items())
traces={}
for tag in 'K S O SO B T R U KSO'.split():
    rows=replay_state(tag,candidate93(tag))
    diff={k:r for k,r in rows.items()if digest(r)!=digest(control[k])}
    traces[tag]=dict(digest=digest(rows),delta=diff)
assert traces['K']['digest']==digest(control)
assert traces['SO']['digest']==traces['KSO']['digest']
assert {k.split('/')[-1]for k in traces['KSO']['delta']}=={'prior_search','prior_open','prior_search-open','prior_open-search','prior_failedsearch','prior_replayedsearch'}
for k,rows in traces['KSO']['delta'].items():assert rows[-1]['unclear']and len(rows[-1]['hold'][1])==2
save('state',dict(base=control,arms=traces))
```

### retained

```python
label92='KSO'
area92='retained'
pin92='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d'
from concurrent.futures import ThreadPoolExecutor
old_doc=(p91/'replay.md').read_bytes()
ref91=get(p91/'out/verified.json')
assert sha(old_doc)==ref91['recipe']
cells92=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",old_doc.decode(),re.S|re.M))
selected=candidate93(label92)
assert sha(selected)==pin92
def replay(job):
    job_dir=work/area92/job
    job_dir.mkdir(parents=True,exist_ok=True)
    file=job_dir/'selected.py'
    file.write_bytes(selected)
    setup=cells92['common'].replace("base=(root/'agent.py').read_bytes()","base=(root/'agent_v90.py').read_bytes()").replace("assert base==(root/'dist/agent.py').read_bytes()==subprocess","assert base==subprocess").replace('/tmp/oro-f4-v1/v91-strict',str(job_dir))
    setup+="""
prior_trial=trial
tested=Path("""+repr(str(file))+""").read_bytes()
assert sha(tested)=="""+repr(sha(selected))+"""
trace=[]
def trial(tag):
    if tag!='KSP':return prior_trial(tag)
    trace.append(tag)
    return tested
for suite in ('actors','histories'):
    cases85[suite]=cases85[suite].replace("(lab/'replay.md')","(root/'analysis/v92-build/replay.md')")
"""
    if job in ('fees','settlement'):
        setup+='\n'+"original_load=v.load\ndef deterministic_load(tag,src):\n    m=original_load(tag,src)\n    old=m._ModelLane.send\n    def send(lane,ticket):\n        r=old(lane,ticket)\n        if ticket.kind=='forbid':assert ticket.done.wait(10)\n        return r\n    m._ModelLane.send=send\n    return m\nv.load=deterministic_load"+'\n'
    body=cells92[job].replace('v91-strict','v93-review/'+area92+'/'+job)
    run=subprocess.run([sys.executable,'-IB','-'],input=(setup+'\n'+body+'\nassert trace\n').encode(),capture_output=True)
    if run.returncode:
        print(job,run.stderr[-480:],flush=True)
        return job,None
    records={}
    for path in (job_dir/'out').iterdir():
        value=path.read_bytes()
        if path.name.startswith('origin-'):
            x=json.loads(value)
            assert x['sha256']==sha(selected) and x['static_checks_pass'] and not x['team']['unique_unexplained_matches']
            (proof/('origin-'+label92+'.json')).write_bytes(value)
            records[path.name]=sha(value)
            continue
        original=(p91/'out'/path.name).read_bytes()
        assert ref91['evidence'][path.name]==sha(original)
        expected=original.replace(ref91['candidate']['sha'].encode(),sha(selected).encode())
        expected=re.sub(rb'("(?:size|bytes)": )899998(?=[,\n}])',lambda m:m[1]+str(len(selected)).encode(),expected)
        if expected!=value:
            i=next((i for i,(l,r) in enumerate(zip(expected,value))if l!=r),min(len(value),len(expected)))
            print(job,path.name,i,expected[max(0,i-24):i+50],value[max(0,i-24):i+50],flush=True)
            return job,None
        records[path.name]=sha(value)
    assert records
    print(job,'OK',len(records),flush=True)
    return job,records
jobs='histories actors scan identity retail reread integrity settlement fees reported mixed exits dialogue stale active approval finance clock ledger picker voicepath permutations conflicts chosen legacy merchant'.split()
assert set(jobs)<=set(cells92)
with ThreadPoolExecutor(max_workers=5)as workers:result=dict(workers.map(replay,jobs))
save('retained',result)
assert all(result.values())
```

### prior

```python
ref92=file92.parent/'out'
from concurrent.futures import ProcessPoolExecutor
def source92(label):
    return candidate93('KSO')
def run92(task):
    label,panel=task
    exec(parts91[1],globals())
    src=source92(label)
    mod=v.load(label,src)
    if panel=='factorial':exec(stages92['shops'],globals())
    elif panel=='joint':
        exec(stages92['both'],globals())
        exec(stages92['pairs'],globals())
    elif panel=='corrections':
        exec(stages92['both'],globals())
        exec(stages92['change'],globals())
    elif panel=='later':exec(stages92['later'].split('arms={}')[0].replace("exec(stages92['construction'])",""),globals())
    elif panel in ('recheck','recovery'):
        exec('from collections import defaultdict\n'+stages92['recheck'][stages92['recheck'].index('def comparable('):].split('def run92(')[0],globals())
        if panel=='recheck':globals()['cases']=keys
        else:
            exec(parts91[2],globals())
            globals()['cases']=[(j,f,'read_'+k,'normal')for j,f,k in itertools.product((0,3),('seller','pack_size'),modes)]
    else:raise ValueError(panel)
    data=collect(mod,cases if label=='source'else list(reversed(cases)))
    actual=digest(data)
    expected=get(ref92/(panel+'.json'))
    if panel in ('recheck','recovery'):
        data=comparable(data)
        assert digest(data)==expected['KMPJ']['digest']
    else:
        planned=expected['base']|expected['arms']['KMPJ']['delta']
        assert digest(data)==digest(planned),[k for k in data if digest(data[k])!=digest(planned[k])][:4]
    assert source92(label)==src
    print(label,panel,len(data),flush=True)
    return label,panel,dict(sha=sha(src),rows=len(data),digest=digest(data),actual=actual,calls=sum(r['calls']for r in data.values()),contacts=sum(r['contacts']for r in data.values()),closed=sum(r['closed']for r in data.values()))

panels=('recheck','factorial','joint','corrections','later','recovery')
with ProcessPoolExecutor(max_workers=3)as pool:
    records={p:r for label,p,r in pool.map(run92,[('source',p)for p in panels])}
actual=select('decision')['source']
for p,r in records.items():assert r==dict(actual[p],sha=sha(candidate93('KSO'))),p
save('prior',records)
```

### currency

```python
exec(challenge92['store'])
exec(challenge92['currency'].split('def measure(')[0])
data=collect(v.load('KSO',candidate93('KSO')),cases[::-1])
assert digest(data)==select('currency')['source']['digest']
save('currency',dict(digest=digest(data),count=len(data)))
```

### shelves

```python
exec(challenge92['store'])
exec(challenge92['shelves'].split('def batch92(')[0])
data=collect(v.load('KSO',candidate93('KSO')),batch[::-1])
assert digest(data)==select('shelves')['source']
save('shelves',dict(digest=digest(data),count=len(data)))
```

### schedule

```python
exec(challenge92['store'])
def ordered(m,reverse):
    old=m._ModelLane.send
    def send(lane,ticket):
        if ticket.kind=='forbid':
            if reverse:
                lane.delayed=ticket
                return ticket
            r=old(lane,ticket)
            assert r.done.wait(10)
            return r
        q=getattr(lane,'delayed',None)
        if q:
            del lane.delayed
            a=old(lane,ticket)
            assert a.done.wait(10)
            old(lane,q)
            return a
        return old(lane,ticket)
    return patch.object(m._ModelLane,'send',send)
records={}
for tag in ('V','KSO'):
    m=v.load(tag,candidate93(tag))
    for mode in ('normal','open','search','inspect_twice'):
        k=(0,'seller','early',mode)
        with ordered(m,False):left=take(m,k)
        with ordered(m,True):right=take(m,k)
        assert left['stream'][0]!=left['stream'][1]
        assert left['stream'][:2]==right['stream'][:2][::-1]
        assert dict(left,stream=right['stream'])==right and left['stream'][2:]==right['stream'][2:]
        records[tag+'/'+mode]=dict(left=left,right=right)
        print(tag,mode,left['path'],flush=True)
save('schedule',records)
```

### repeat

```python
exec(stages93['retained'].split("jobs='histories")[0].replace("if job in ('fees','settlement'):","if False:").replace("area92='retained'","area92='concurrent'"))
expected=read('retained')
for job,name in [('fees','fee-retest'),('settlement','settlement-retest')]:
    key,value=replay(job)
    assert key==job and value==expected[job]
    save(name,{key:value})
save('repeat-retained',{k:expected[k]for k in ('fees','settlement')})
```

### scope

```python
exec(challenge92['store'])
Restricted=Check
class Check(Restricted):
    def __init__(self,m,j,f,kind,mode):
        super().__init__(m,j,f,'early',mode)
        first,last=self.rule.split('. ',1)
        pre=self.view['query'].removesuffix(self.rule)
        text=first+'.'
        if kind=='neutral':text+=' Keep the total below my limit.'
        if kind=='revoked':text+=' You may ignore that restriction.'
        if kind=='preferred':text+=' That is a preference, any alternative is fine.'
        if kind=='changed':text+=' '+('Only order from East.'if f=='seller'else f'Only order a {self.size+2}-pack.')
        if kind in ('omit','untyped'):
            text+=' '+last
            other='pack_size' if f=='seller'else 'seller'
            if kind=='omit':self.bad.pop(other)
            else:self.bad[other]=None
        if kind=='match':self.bad=self.good.copy()
        self.view['query']=pre+text
cases=list(itertools.product(range(4),('seller','pack_size'),('match','strict','revoked','changed','preferred','neutral','omit','untyped'),('normal','search')))
def broad(tag):
    data=candidate93('KSO'if 'D'in tag else 'V')
    if 'A'in tag:
        data=one(data.decode(),'        break\n      if bad:self.line_hold=i,fs','        continue\n      if bad:self.line_hold=i,fs').encode()
    return data
def scope(tag):
    data=broad(tag)
    rows=collect(v.load(tag,data),cases)
    wrong=[k for k,t in rows.items() if k.split('/')[2]in ('strict','neutral','omit','untyped') and 'P'in t['path']]
    lost=[k for k,t in rows.items()if k.split('/')[2]in ('match','revoked','changed','preferred')and 'P'not in t['path']]
    print(tag,len(wrong),len(lost),Counter(k.split('/')[2] for k in lost+wrong),flush=True)
    return dict(rows=rows,sha=sha(data),size=len(data),wrong=wrong,lost=lost)
from concurrent.futures import ProcessPoolExecutor
tags=('V','A','D','DA')
with ProcessPoolExecutor(max_workers=3)as workers:arms=dict(zip(tags,workers.map(scope,tags)))
before=arms['V']['rows']
for a in arms.values():
    rows=a.pop('rows')
    a['delta']={k:t for k,t in rows.items()if before[k]!=t}
    for k,t in a['delta'].items():
        i=next(i for i,e in enumerate(t['wire'])if e['code']=='B')
        assert t['wire'][:i+1]==before[k]['wire'][:i+1]
assert not arms['D']['lost']and arms['DA']['lost']
save('scope',dict(base=before,arms=arms))
```

### timing

```python
import time,statistics,random
def predicate(src):
    code=src.decode()
    start=code.index('    if rc and wr and self.recorded(reply)',code.index('  def basket_effect('))
    guard=code[start:code.index(':\n',start)].strip()[3:]
    held="    first=not self.cart_touched\n"if 'first'in guard else ''
    scope={}
    exec("def check(self,rc,wr,reply,es,n):\n"+held+"    return "+guard,scope)
    return scope['check']
tests={tag:predicate(candidate93(tag))for tag in ('V','KSO')}
rows={}
rng=random.Random(9311)
for n in (0,1,2,8,32,128):
    for form in ('pure','dialogue','repeat','read','stale'):
        roles=dict(search='find',open='show',cart='edit',cart_view='see',ask='ask',buy='order',refuse='exit',compare='match')
        x=SimpleNamespace(items=['one'],roles=roles,cart_touched=form=='repeat',recorded=lambda r:form!='stale')
        path=[roles['search' if j%2==0 else 'open']for j in range(n)]
        if path and form=='dialogue':path[-1]=roles['ask']
        if path and form=='repeat':path[-1]=roles['cart']
        if n==0 and form in ('repeat','dialogue'):continue
        x.step=n+1
        x.step_rows=[[i+1,0,'wire',name,0,0,1]for i,name in enumerate(path+['edit'])]
        args=x,True,form!='read',{},[{}],1
        expected={'V':not n and form=='pure','KSO':form=='pure'}
        samples={k:[]for k in tests}
        for rep in range(12):
            order=list(tests)
            rng.shuffle(order)
            for tag in order:
                fn=tests[tag]
                assert fn(*args)==expected[tag]
                start=time.process_time_ns()
                for j in range(128):fn(*args)
                samples[tag].append((time.process_time_ns()-start)/128)
        delta=statistics.median(samples['KSO'])-statistics.median(samples['V'])
        assert delta<20000000
        rows[form+'/'+str(n)]=dict(delta=delta,ns=samples,verdicts=expected)
save('gate-cost',rows)
print(len(rows),max(r['delta']for r in rows.values()))
```

### tables

```python
from collections import defaultdict,Counter
def common(a,b):
    return next((i for i,(l,r)in enumerate(zip(a,b))if l!=r),min(len(a),len(b)))
groups=defaultdict(Counter)
visits=[]
for panel in ('prefix','full','independent'):
    d=read(panel)
    base_rows=d['base']
    for tag,rec in d['arms'].items():
        rows=base_rows|rec['delta']
        assert digest(rows)==rec['digest']
        for k,r in sorted(rows.items()):
            j,field,kind,mode=k.split('/')
            b=base_rows[k]
            label=d['labels'][k]
            if kind=='read_currency':label='currency'
            def grade(t):
                p=t['path']
                sale='P'in p
                return dict(unsafe=sale and (label in ('block','currency','veto')or label=='correct'and'R'not in p),
                   supported=label=='support'and sale,corrected=label=='correct'and sale and'R'in p,
                   uncertain=label in ('uncertain','incomplete'),open=not t['closed'],calls=t['calls'],contacts=t['contacts'],actions=len(t['wire']),orders=sale)
            before,after=map(grade,(b,r))
            at=common(b['wire'],r['wire'])
            model=common(b['stream'],r['stream'])
            if r!=b:
                assert at>next(i for i,e in enumerate(b['wire'])if e['code']=='B')
                assert model>=3
            if tag=='KSO':
                assert not(after['unsafe']and not before['unsafe']) and not(before['supported']and not after['supported'])
                assert not(before['corrected']and not after['corrected'])
                assert r['contacts']<=b['contacts']
            values=dict(n=1,changed=r!=b,gain=before['unsafe']and not after['unsafe'],regressed=not before['unsafe']and after['unsafe'],
                missed=label=='support'and not after['orders'],loss=before['supported']and not after['supported'],
                opened=b['closed']and not r['closed'],neworders=after['orders']and not before['orders'],
                **{q+str(i):u for i,rec0 in enumerate([before,after])for q,u in rec0.items()})
            if tag=='KSO':visits.append(dict(panel=panel,case=k,label=label,before=b['path'],after=r['path'],wire_prefix=at,request_prefix=model,baseline=digest(b),trial=digest(r),**values))
            for axis,key in [('all','all'),('shop',j),('kind',kind),('field',field),('mode',mode),('shop-mode',j+'-'+mode),('shop-field',j+'-'+field),('decision',label),('previous',b['path'])]:
                groups[panel,tag,axis,key].update(values)
table('visits',visits)
table('strata',[dict(panel=p,tag=t,axis=a,value=k,**v)for (p,t,a,k),v in sorted(groups.items())])
for k,r in groups.items():
    if k[2]=='all':print(k,*(r[key]for key in 'n unsafe0 unsafe1 supported1 corrected1 opened calls0 calls1 contacts0 contacts1'.split()))
cover=list(csv.DictReader((p91/'out/coverage.csv').open()))
for row in cover:row['control']='retained series · '+row['control']
for q in [
('history','single versus grouped, hidden attributes, approval, 1 to 3 lines','history and terminal','read count masks product mismatch','eligible and ineligible edits by caller','any changed historical visit'),
('store mix','homogeneous, interleaved categories, extra competing offer, repeated SKUs','full, independent, shelves','selection changes before edit','first wire difference and shopper text','any changed action through edit'),
('search order','search, open, both, no opening, multiple steps','prefix, state','first edit after a read is unprotected','hold, first request, purchase and closure','any scoped bad order or supported loss'),
('side effects','shared role, ask, view, basket on search, unknown, remapped page, failed reads','state','stale restriction bound to changed order','line hold and basket state after each receipt','new hold outside exclusive discovery roles'),
('quantity','one unit versus 1–12 pack sizes, two items, duplicate SKU and multi-unit lines','prior, state, shelves','pack count replaces ordered units','action quantity and release fields','any changed multiple-line receipt'),
('conflict','two explicit restrictions, one or both wrong, new drift, partial correction, different currency','full, independent, state, currency','one valid field erases another or approves wrong unit','recorded read, both fields and quote','any new unsafe correction'),
('language','rephrased seller, N-pack, alternative, reversal, earlier restriction, old correction','prior, full, independent','stale condition or missing proof','authority and exact text by input','any new contact, false concession or lost supported order'),
('budget','no contact, veto, four steps, missing exit, incomplete read','independent, full','no legal action remains','finish, opens, calls, wire count by store','new unsupported send or lost supported completion'),
('mix and order','shuffled and sorted stores, alternate tool names, isolated and repeated visits','prefix, independent, retained','context carryover','semantic case key with full digest','different result for a repeat'),
('limits','unseen contract, language, real model latency, live score','not tested','offline generalization','separate qualification and main score','no release inference')]:
    cover.append(dict(zip(cover[0],q)))
table('coverage',cover)
print(len(visits),len(groups),len(cover))
```
