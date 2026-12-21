# Independent replay of the selection and purchase extractions

Run the Bash block from the private ORO root with assertions enabled. It rebuilds all eight byte-pinned arms in memory. An optional first argument after the stdin dash names a directory holding the physical `case-*.py` arms to compare and use instead. No external service, inference, dependency or live checkout is used.

```bash
python3 -IB - <<'PY'
import ast,__future__,copy,hashlib,itertools,json,re,sys,textwrap
from pathlib import Path
from types import SimpleNamespace as NS
assert __debug__
def sha(b):return hashlib.sha256(b).hexdigest()
def js(x):return json.dumps(x,sort_keys=True,separators=(',',':'))
def digest(x):return sha(js(x).encode())
root=Path('forks/fork_4')
pin=dict(zip('V A B AB C AC BC ABC'.split(),"""
ce11f1bf80b2cb093053a1396a23fe69e51f5607a7483701198a31616c7deafc
0ad94cf84635e6371d3bfd0053bbd9e851fc9183f307b7a5ac17366fe3072e32
f151c4e9427264a6290b33e103554f51de94533f1cc6966ce4e21299cb97f019
7dd027249cf45e55a568684ba85d1a2987dbbdb022372ccfbdd9774fc832fce9
a68060a335ab42b8237e18911329ac6ba1c4af2693df6bfab1c45227eee232fc
17e045407bc22e7d15bea535e1690d0a3ffbc970d3a091a38e689789551397c3
a9c625fb36da9beeb6150ceba88c9b5560fccafe7d1bae28b18bafe0e9d5facb
ec32c7f738fb69d07c953802b07efaa603e17a042dc28cc713817aa8eda834a5
""".split(),strict=True))
folder=Path(sys.argv[1]) if len(sys.argv)>1 else None
base=next(p.read_bytes() for p in (root/'agent_v70.py',root/'agent.py',root/'dist/agent.py',
          folder/'case-V.py' if folder else root/'agent_v70.py') if p.is_file() and sha(p.read_bytes())==pin['V']).decode()
def build(tag):
    src=base
    helpers=''
    if 'A' in tag:
        start=src.index('      best=None\n      for ident in self.named_ids(number):',src.index('  def hv_effort_fill('))
        loop=src[start:src.index('      if best is None:',start)]
        args='self,number,picks,avoid,capped,each'
        helpers+='def _effort_pick('+args+'):\n'+textwrap.indent(textwrap.dedent(loop),'  ')+'  return best\n'
        for off in ('','  '):
            pattern=textwrap.indent(loop,off)
            assert src.count(pattern)==1
            src=src.replace(pattern,off+'      best=_effort_pick('+args+')\n')
    if 'B' in tag:
        start=src.index('    self.buys+=1\n',src.index('  def hv_effort_veto('))
        block=src[start:src.index('    return (',start)]
        assert src.count(block)==5
        helpers+='def _purchase_seen(self,buy,reply):\n'+textwrap.indent(textwrap.dedent(block),'  ')+'  return seen\n'
        src,n=re.subn(re.escape(block)+r"(?=    \S)",lambda _:"    seen=_purchase_seen(self,buy,reply)\n",src)
        assert n==4
    src=src.replace('class HvBestEffort:',helpers+'class HvBestEffort:')
    if 'C' in tag:
        anchor='      data=self.env.call(name,args)\n'
        assert src.count(anchor)==1
        src=src.replace(anchor,anchor+"""      if (name==edit and count==self.step-1==len(self.step_rows)==getattr(self,'paid_at',-1) and data
      and (self.direct_result(data) or self.wire_reply(data)) and self.env.count==data['step']==self.step
      and (o:=data['observation'])==self.cart_view==dict(ok=True,cart=[args],currency=self.money,total=self.payable)
      and o['ok'] is True and args.get('qty')==1 and type(args['qty']) is type(o['cart'][0]['qty']) is int
      and type(o['total']) is type(self.cart_view['total']) in(int,float)):self.paid_at=self.step
""")
    b=src.encode()
    assert sha(b)==pin[tag],(tag,len(b),sha(b))
    if folder:
        physical=(folder/('case-'+tag+'.py')).read_bytes()
        assert physical==b
        return physical
    return b
effort={'HvBestEffort.hv_effort_fill','HxDeclineNote.hx_decline_picks'}
buys={'HvBestEffort.hv_effort_veto','HrVeto.hr_veto','HrNotice.hr_sold_swap','HrNotice.hr_recheckout'}
special={'CartFill.carry_plan','Ending.rescue_checkout','Ending.finish','Loom.swap_checkout',
         'HvRepick.hv_repick','HxDeclineNote.hx_decline_note','HrCore.hr_carry_books'}
helpnames={'_effort_pick','_purchase_seen'}
def funcs(tree):
    return {c.name+'.'+f.name:f for c in tree.body if isinstance(c,ast.ClassDef)
        for f in c.body if isinstance(f,ast.FunctionDef)}
def load(tree):
    selected=effort|buys|{'HvBestEffort.hv_effort_rank','HxDeclineNote.hx_decline_note'}
    rules=funcs(tree)
    nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in
           helpnames|{'_line','_fits_kind','_soft','_soft_crash'}]
    nodes.extend(rules[k] for k in sorted(selected))
    # Preserve the separate early returns in HvRepick, with setup supplied at act.
    f=copy.deepcopy(rules['HvRepick.hv_repick'])
    at=next(i for i,s in enumerate(f.body) if ast.unparse(s).startswith('reply = self.act('))
    g=ast.parse('def repick(self,buy,args,done,said): pass').body[0]
    g.body=f.body[at:]
    nodes.append(g)
    env=dict(_buy_args=lambda obj,buy,faults:obj.buy_args(faults),HX_CART_NOW='\n[Aura] Cart now: ')
    exec(compile(ast.Module(body=nodes,type_ignores=[]),'methods','exec',
                 flags=__future__.annotations.compiler_flag),env)
    return env
def reverse(tree,tag):
    fs=funcs(tree)
    hs={f.name:f for f in tree.body if isinstance(f,ast.FunctionDef) and f.name in helpnames}
    assert set(hs)==({'_effort_pick'} if 'A' in tag else set())|({'_purchase_seen'} if 'B' in tag else set())
    refs=[n.id for n in ast.walk(tree) if isinstance(n,ast.Name) and n.id in helpnames]
    changed=[]
    for key in sorted(effort|buys):
        fn=fs[key]
        for parent in list(ast.walk(fn)):
            seq=getattr(parent,'body',None)
            if not isinstance(seq,list):continue
            for i,node in enumerate(seq):
                if not isinstance(node,ast.Assign) or not isinstance(node.value,ast.Call):continue
                call=node.value
                if not isinstance(call.func,ast.Name) or call.func.id not in hs:continue
                helper=hs[call.func.id]
                assert helper.name==('_effort_pick' if key in effort else '_purchase_seen')
                formal=helper.args
                assert not (helper.decorator_list or formal.defaults or formal.posonlyargs or formal.kwonlyargs or formal.vararg or formal.kwarg or call.keywords)
                assert [x.arg for x in formal.args]==[n.id for n in call.args]
                ret=helper.body[-1]
                assert isinstance(ret,ast.Return) and len(node.targets)==1 and ret.value.id==node.targets[0].id
                assert not any(isinstance(n,ast.Return) and n is not ret for n in ast.walk(helper))
                private={n.id for n in ast.walk(helper) if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store)}-{ret.value.id}
                assert not private & {n.id for n in ast.walk(fn) if isinstance(n,ast.Name)}
                seq[i:i+1]=copy.deepcopy(helper.body[:-1])
                changed.append(key)
                break
    assert len(refs)==len(changed) and sorted(changed)==sorted((effort if 'A' in tag else set())|(buys if 'B' in tag else set()))
    tree.body=[x for x in tree.body if x not in hs.values()]
    return sorted(changed)
class Select:
    def __init__(self,m,rows,qty=(1,),cap=12,each=False,skip=(),stated='',flag=''):
        self.m,self.rows,self.flag,self.stated=m,dict(rows),flag,stated
        self.full=set(self.rows)-{'row'}
        self.trace,self.events,self.cart_lines=[],[],{}
        self.items=[NS(qty=n) for n in qty]
        self.numbered=list(enumerate(self.items,1))
        self.per_item,self.priced_cap,self.budget=each,cap is not None,cap
        self.prior_edits=set(skip)
        self.dropped,self.gone,self.unavailable={'drop'},{'gone'},{'removed'}
        self.bound,self.finished,self.by_measure=flag=='bound',flag=='closed',flag=='measure'
        self.cart_tool=None if flag=='missing-tool' else 'put'
        if flag=='filled':self.cart_lines={'kept':1}
    def cart_ids(self):return list(self.cart_lines)
    def know_prices(self):return self.flag!='unknown-prices'
    def left(self):return 5
    def named_ids(self,n):
        self.events.append(('pool',n))
        return iter(self.rows)
    def price_of(self,i):
        self.events.append(('price',i))
        if self.flag=='error' and i=='fail':raise ValueError('bad price')
        return self.rows[i]
    def buyable(self,i):
        self.events.append(('stock',i))
        if self.flag=='stock-change' and self.events.count(('stock',i))>1:return False
        return i!='sold'
    def field_conflict(self,i,flags):
        self.events.append(('conflict',i,flags))
        return i=='conflict'
    def hr_line_report(self,i,n):
        self.events.append(('report',i,n))
        evidence=[('(item name)',True,'unknown' if i=='bad-name' else 'met'),('finish',True,'met')]
        if i in ('contra','soft','missing','silent','two'):
            evidence.append(('size',i=='missing',i if i in ('contra','soft') else 'unknown'))
        if i=='two':evidence.append(('width',False,'unknown'))
        return evidence
    def hv_effort_rank(self,i,n):return self.m['hv_effort_rank'](self,i,n)
    def stated_fit(self,n,taken):
        self.events.append(('stated',n,sorted(taken)))
        return self.stated if self.stated and self.stated not in taken else None
    def hr_name_verdict(self,i,n):return 'other' if i=='bad-name' else 'met'
    def set_cart(self,picks,keep):
        self.events.append(('set',list(picks.items()),keep))
        if self.flag=='rejected':return False
        self.cart_lines=dict(picks)
        return True
def selections(m,check=True):
    out={}
    def one(case,rows,want,decline=None,**kw):
        for name in ('hv_effort_fill','hx_decline_picks'):
            f=Select(m,rows,**kw)
            try:ret=m[name](f)
            except ValueError as ex:ret=str(ex)
            chosen=(f.cart_lines if ret is True else {}) if name=='hv_effort_fill' else ret
            if check:
                if case=='error':assert ret=='bad price'
                else:
                    expected=(want if name=='hv_effort_fill' or decline is None else decline)
                    assert chosen==expected,(case,name,chosen,expected)
                    if name=='hv_effort_fill':
                        assert ret==bool(expected) and getattr(f,'hv_effort_placed',set())==set(expected)
            out[case+'/'+name]=dict(result=ret,cart=list(f.cart_lines.items()),ranked=sorted(getattr(f,'hv_effort_lines',set())),
                placed=sorted(getattr(f,'hv_effort_placed',set())),events=f.events,trace=f.trace)
    for perm in itertools.permutations([('A',4),('B',4),('silent',1),('bad-name',2)]):
        best=next(i for i,_ in perm if i in ('A','B'))
        one('-'.join(i for i,_ in perm),perm,{best:1})
    ab=[('A',6),('B',5)]
    one('all-skips',[(i,1) for i in 'sold row drop gone removed lock contra soft missing two conflict'.split()]+[('nil',None),('ok',8)],{'ok':1},skip=['lock'])
    one('total-exact',ab,{'B':2},qty=(2,),cap=10)
    one('total-over',ab,{},qty=(3,),cap=10)
    one('per-each',ab,{'B':3},qty=(3,),cap=5,each=True)
    one('each-rejects-best',[('exact',12),('silent',3)],{'silent':1},each=True,cap=4)
    one('uncapped',ab,{'B':8},qty=(8,),cap=None)
    one('bundle',ab,{'B':1,'A':2},qty=(1,2),cap=17)
    one('bundle-over',ab,{},qty=(1,2),cap=16)
    one('bundle-missing',[('A',1)],{},qty=(1,1))
    one('free',[('A',3),('gift',0)],{'gift':1},cap=0)
    one('epsilon',[('A',4+5e-10)],{'A':1},cap=4,each=True)
    one('epsilon-over',[('A',4+2e-9)],{},cap=4,each=True)
    one('stated-priority',ab,{'B':1},{'A':1},stated='A')
    one('stated-name',[('bad-name',1),('A',6)],{'A':1},stated='bad-name')
    one('error',[('fail',3)],{},flag='error',skip=['fail'])
    one('second-stock',ab,{'B':1},{},flag='stock-change')
    for flag in ['bound','measure','closed','missing-tool','filled','rejected','unknown-prices']:
        one(flag,ab,{},{} if flag=='unknown-prices' else {'B':1},flag=flag)
    return out
# Record reads even if the following callback fails or advances the local step.
class Reply(dict):
    def get(self,k,*rest):
        f=self.owner
        f.log('read',k)
        if f.mode=='bad-'+k:raise ValueError(k)
        return super().get(k,*rest)
class Purchase:
    def __init__(self,mode,caller):
        self.mode,self.caller=mode,caller
        self.events,self.trace,self.queued,self.notes=[],[],[],[]
        self.buy_tool,self.cart_tool='buy','cart'
        self.step,self.buys,self.refused_at=11,2,4
        self.finished=self.bound=self.by_measure=self.cheapest=False
        self.limits=NS(gate_steps=2,swap_few=6)
        self.items=[NS(qty=1)]
        self.ordered_steps=[]
        self.prior_edits,self.gone,self.unavailable,self.dropped=set(),set(),set(),set()
        self.cart_lines={'old':1} if caller=='hr_sold_swap' else ({} if caller=='hx_decline_note' else {'A':1})
        self.hv_effort_placed={'A'}
        self.active_lines=['A']
        self.built=[]
        self.before=dict(needs={(1,'old condition')},lines=dict(self.cart_lines),budget=20,notes=0,version=0)
    def log(self,*action):self.events.append([*action,self.buys,self.refused_at,self.step])
    def cart_ids(self):return list(self.cart_lines)
    def left(self):return 1 if self.mode=='last' else 4
    def held_units(self,i):return self.cart_lines.get(i,0)
    def sold_out(self,i):return i=='old'
    def buyable(self,i):return i=='A'
    def hr_owner(self,i):return 1
    def hv_effort_rank(self,i,n):return (0,0)
    def hr_budget_ok(self,picks):return True
    def hr_sound_cart(self):return ['A'],{'A':[('size',True,'met')]}
    def hr_snapshot(self):return dict(needs=set(),lines=dict(self.cart_lines),budget=20,notes=1,version=1,gone=set())
    def total_steps(self,steps):return 0
    def category_key(self):return ''
    def stated_fit(self,n,taken):return 'A'
    def hr_whole_basket(self):return True
    def cart_calls(self,plan,drop):return [dict(plan=plan,drop=drop)]
    def swap_room(self,n):return True
    def hr_cart_call(self,cart,args):
        self.log('edit',args)
        if self.mode=='bad-edit':return False
        self.cart_lines={'A':1}
        return True
    def cart_text(self):return js(self.cart_lines)
    def buy_args(self,faults):
        if self.mode=='schema':faults.append('missing')
        return {'valid':True}
    def gate(self,stage):
        self.log('gate',stage)
        if self.mode=='gate-finish':self.finished=True
        return self.mode!='hold','gate message'
    def act(self,buy,args):
        self.log('act',buy,args)
        if self.mode=='act-error':raise ValueError('act')
        if self.mode=='none':return None
        self.step+=1
        self.finished=self.mode in ('finished','last')
        r=Reply(observation={'value':'signal'},finished=self.finished)
        r.owner=self
        if self.mode=='absent':r.clear()
        if self.mode=='null':r['observation']=None
        if self.mode=='missing-finished':r.pop('finished')
        if self.mode=='false-observation':r['observation']=False
        if self.mode=='empty-error':r['observation']={'error':'unavailable'}
        return r
    def observe(self,buy,seen):
        self.log('observe',buy,copy.deepcopy(seen))
        if self.mode=='observe-error':raise ValueError('observe')
        if self.mode=='advance':self.step+=1
        if self.mode=='mutate':seen['mutated']=True
        return 'reader-return'
    def show(self,seen):
        self.log('show',copy.deepcopy(seen))
        if self.mode=='show-error':raise ValueError('show')
        return js(seen)
    def hx_decline_picks(self):return {'A':1}
    def set_cart(self,picks,keep):
        self.cart_lines=dict(picks)
        return True
    def hx_decline_refused(self,pre,meaning):
        self.log('forward',meaning)
        return ' forwarded '+meaning
def purchases(m,check=True):
    out={}
    for name in sorted(k.split('.')[1] for k in buys)+['hx_decline_note','repick']:
        special_case=name in ('hx_decline_note','repick')
        wrapped=name in ('hr_recheckout','hr_sold_swap','hr_veto')
        modes='finished refused absent null missing-finished false-observation empty-error none act-error bad-observation bad-finished observe-error show-error advance mutate'.split()
        if name!='repick':modes+=['schema','hold','gate-finish']
        if not special_case and name!='hr_sold_swap':modes.append('last')
        if name=='hr_sold_swap':modes.append('bad-edit')
        for mode in modes:
            f=Purchase(mode,name)
            if name=='repick':args=['buy',{},'swapped','ready']
            elif name=='hx_decline_note':args=[f.before,10]
            elif name in ('hr_recheckout','hr_sold_swap'):args=[f.before]
            else:args=[]
            error=''
            try:ret=m[name](f,*args)
            except ValueError as ex:ret=None;error=str(ex)
            events=[e[0] for e in f.events]
            bad=mode in ('act-error','bad-observation','bad-finished','observe-error','show-error')
            sent=mode not in ('hold','gate-finish','schema','bad-edit')
            received=sent and mode not in ('none','act-error')
            before_finish=name=='hx_decline_note' and mode=='show-error'
            observe=received and not before_finish and mode not in ('finished','last','bad-observation','bad-finished')
            if check:
                assert events.count('act')==int(sent),(name,mode,f.events,f.trace)
                assert f.buys==2+int(received) and f.refused_at==(12 if observe else 4),(name,mode,f.events)
                assert events.count('observe')==int(observe)
                if observe:
                    assert next(e for e in f.events if e[0]=='observe')[-3:]==[3,12,12]
                if received:
                    reads=[e for e in f.events if e[0]=='read']
                    assert reads[0][1:] == ['observation',3,4,12]
                    if mode!='bad-observation' and not before_finish:assert reads[1][1:] == ['finished',3,4,12]
                soft=[t for t in f.trace if t['kind']=='soft_crash']
                assert bool(error)==(bad and not wrapped) and bool(soft)==(bad and wrapped),(name,mode,soft,error)
                if soft:assert ret=='' and soft[0]['where']==name and soft[0]['error'].startswith('ValueError:')
                if mode=='none':
                    if name in ('hr_sold_swap','repick'):assert 'checkout call failed' in ret
                    elif name=='hx_decline_note':assert 'Cart now' in ret
                    else:assert ret==''
                if mode=='advance':
                    assert f.step==13 and f.refused_at==12
                if mode=='mutate':
                    if name=='hx_decline_note':
                        assert events.index('show')<events.index('observe')<events.index('forward')
                        assert 'forwarded reader-return' in ret and 'mutated' not in ret
                    else:
                        assert events.index('observe')<events.index('show') and 'mutated' in ret
                if name=='repick' and mode=='refused':assert 'store refused' in ret
            out[name+'/'+mode]=dict(events=f.events,trace=f.trace,returned=ret,error=error,buys=f.buys,
                  refused=f.refused_at,step=f.step,finished=f.finished,cart=f.cart_lines)
    return out
def controls(b):
    def edit(old,new):
        assert b.count(old)==1,old
        return load(ast.parse(b.replace(old,new)))
    rank='(rank,price)<best[0]'
    for label,pat in [('last-tie','(rank,price)<=best[0]'),('cheap-first','(price,rank)<(best[0][1],best[0][0])')]:
        yield label,'selection',selections(edit(rank,pat),False)
    block="    self.refused_at=self.step\n    self.observe(buy,seen)\n  return seen"
    counted="def _purchase_seen(self,buy,reply):\n  self.buys+=1\n  seen=reply.get('observation')"
    yield 'late-count','purchase',purchases(edit(counted,"def _purchase_seen(self,buy,reply):\n  seen=reply.get('observation')\n  self.buys+=1"),False)
    yield 'late-refusal','purchase',purchases(edit(block,"    self.observe(buy,seen)\n    self.refused_at=self.step\n  return seen"),False)
    yield 'observe-finished','purchase',purchases(edit(block,"    self.refused_at=self.step\n  self.observe(buy,seen)\n  return seen"),False)
def dump(tree):return ast.dump(tree,include_attributes=False)
baseline={}
roots={}
report=dict(arms={},negative={},unchanged={})
for tag in pin:
    b=build(tag)
    tree=ast.parse(b)
    m=load(tree)
    fs=funcs(tree)
    counts={k for k,f in fs.items() if any(isinstance(n,ast.AugAssign) and isinstance(n.target,ast.Attribute)
        and n.target.attr=='buys' for n in ast.walk(f))}
    assert counts==special|(buys if 'B' not in tag else set()),(tag,counts)
    other={k:digest(dump(fs[k])) for k in sorted(special|{'HvRepick.hr_recheckout','HxTwin.hr_sold_swap'})}
    if not baseline:report['unchanged']=other
    assert report['unchanged']==other
    changes=reverse(tree,tag)
    family='C' if 'C' in tag else 'V'
    actual=dump(tree)
    if tag==family:roots[tag]=actual
    assert actual==roots[family],tag
    if tag=='C':
        original=ast.parse(base)
        vmethods=funcs(original)
        assert [k for k,f in fs.items() if dump(f)!=dump(vmethods[k])]==['Runtime.act']
        for c in tree.body:
            if isinstance(c,ast.ClassDef) and c.name=='Runtime':
                c.body[c.body.index(fs['Runtime.act'])]=vmethods['Runtime.act']
        assert dump(tree)==roots['V']
    rows=dict(selection=selections(m),purchase=purchases(m))
    if not baseline:baseline=rows
    assert rows==baseline,tag
    report['arms'][tag]=dict(size=len(b),sha=sha(b),family=family,inlined=changes,ast_sha=sha(actual.encode()),
        trials={k:digest(v) for k,v in rows.items()})
    del tree,fs,m,rows,actual
for label,group,test in controls(build('AB').decode()):
    diff=[k for k,v in test.items() if v!=baseline[group][k]]
    assert diff
    first='hr_recheckout/bad-observation' if label=='late-count' else diff[0]
    assert first in diff
    report['negative'][label]=dict(group=group,count=len(diff),rows=diff,first=first,
        expected=baseline[group][first],altered=test[first])
report['counts']={k:len(v) for k,v in baseline.items()}
report['examples']={k:v for k,v in baseline['purchase'].items() if k.endswith(('/advance','/mutate','/observe-error','/none'))}
report['picks']={k:v for k,v in baseline['selection'].items() if k.startswith(('all-skips/','stated-priority/','bundle/'))}
assert report['counts']==dict(selection=94,purchase=109)
assert report['negative']['late-count']['expected']['buys']==3 and report['negative']['late-count']['altered']['buys']==2
print(js(report))
PY
```

## Method and decision

A moves the common ranking loop into `_effort_pick` at two callers and saves 321 bytes. B moves four receipt updates into `_purchase_seen` and saves 238 bytes. The two together save 559 bytes. C is a separate 530-byte edit in `Runtime.act`. V, A, B and AB reduce to the same module AST after the two extractions are reversed. C, AC, BC and ABC reduce to a second identical module AST. Replacing just C's `Runtime.act` with V's restores the first tree. The check compares the actual trees as serialized without source positions, validates each call's argument order and returned local, and excludes private temporary names still referenced in the caller. AST digests can vary by Python version.

The seven remaining purchase-count sites and the two surrounding retry wrappers have separate unchanged AST checks. B must exclude the additional matching prefix in `HvRepick.hv_repick` because that branch returns a different message immediately on refusal. The decline-note path formats its display before observing a refusal and passes the reader's return value onward. Both distinctions are exercised.

- The 94 selection rows per arm include 24 permutations of four candidates in each caller, exact ties, explicit versus incomplete evidence, hidden records, missing prices, sold and previously edited rows, zero and near-limit prices, per-unit and basket budgets, quantities, multiple items, rejected edits, stock changes, direct-fit precedence and a price exception. The two callers are compared with their own expected behavior. One performs the edit and the other only proposes lines.
- The 109 purchase-side rows per arm comprise 76 across four complete changed methods, 18 through the complete decline-note method and 15 through the repick suffix starting at the dispatched purchase. The harness records return text, soft failures, propagated errors, argument reads, mutable observations, event order and counters. Each event ends with the buy count, last refusal step and current step. For ordinary refusals the count advances from 2 to 3 before reading the observation. The refusal step advances from 4 to 12 before observing it, even when the callback then advances the current step to 13.
- Changing the ranking to price-first changes 50 rows and taking the last equal candidate changes 48. Delaying the buy count changes 55, recording refusal after observation changes 40, and observing finished responses changes seven. These are separate negative controls. The receipt that raises on observation access demonstrates why delaying the count can leave it at 2 rather than 3.

The methods, ranker and soft-failure wrapper come from the pinned inputs. Catalog proof, pricing, availability, dispatch, gates, store calls, edits and callbacks are deterministic fixtures. These tests support the two code extractions on the measured paths. They cannot establish end-to-end payment safety, the impact of C, an earnings change, or universal equivalence under stack inspection. C, AC and BC exceed the byte limit and are diagnostic builds only.
