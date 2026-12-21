# Offline replay for the Race 60 revision of v68

Run the first block in Bash from the private ORO repository root on the planning tree with v67 still in both physical paths. Use Python 3 with assertions enabled and Git access to the cited commits. This block checks the previous evidence, compiles the chosen variants in memory and runs the six probes in disposable subprocesses on v67 and DOS. It compares all output to [the retained results](out/verified.json). The only fixture modules imported from agent files are our own v67 and its in-memory or temporary variants. The archive is passive JSON data. No provider, external store or paid model call is used.

The first run was recorded with `--write` after the Python stdin dash. Omit it for verification. After implementation, keep this planning checkout unchanged and run it with `--candidate /absolute/path/to/agent.py` after the stdin dash, once per physical source and distribution. That mode verifies all candidate bytes before using the named path as input. It never writes to the candidate. The results omit the size field from the paired scope comparison after asserting the exact deltas on both sources. These are development controls. See [the interpretation and limits](README.md) before using any count.

```bash
python3 -IB - <<'REVIEW'
from pathlib import Path
import hashlib, json, re, subprocess, sys, tempfile
assert __debug__
external=sys.argv[1:2]==['--candidate']
assert (external and len(sys.argv)==3) or sys.argv[1:] in ([],['--write'])
folder=Path('forks/fork_4/analysis/v68-race60')
root=folder.parents[1]
plan=folder.parent/'v68-plan'
old='4f35308a8c656056cf9014b6581226fab644bb85'
freeze='d4e48872baa1f800c86240b3ab1de91f543ed36b'
def git(commit,p):return subprocess.check_output(['git','show',commit+':'+str(p)])
def sha(b):return hashlib.sha256(b).hexdigest()
prior=(plan/'replay.md').read_bytes()
assert prior==git(old,plan/'replay.md')
recipe=prior.decode()
src67=(root/'agent_v67.py').read_text()
for p in ('agent_v67.py','agent.py','dist/agent.py'):
    assert src67.encode()==git(freeze,root/p)==(root/p).read_bytes()
assert sha(src67.encode())=='c659ecd2781e5bf92d52071bbbd588f6c2d80595884d22aae9dec88028bed284'
manifest=plan/'out/verified.json'
assert manifest.read_bytes()==git(old,manifest)
verify=recipe.split("<<'VERIFY68'\n",1)[1].split('\nVERIFY68\n',1)[0]
subprocess.run([sys.executable,'-IB','-'],input=verify.encode(),check=True)
exec('def make68(label):'+recipe.split('def make68(label):',1)[1].split('    head=src.index(',1)[0])
arms=json.loads((plan/'out/variants.json').read_bytes())
built={}
for k in ('v67','D','O','DO','DOS'):
    raw=make68(k).encode()
    compile(raw,k,'exec')
    assert arms[k]==dict(sha256=sha(raw),bytes=len(raw))
    built[k]=arms[k]
assert arms['DOS']['sha256']=='dfc57d24e137bd01c56a70d27d207393261c0e0f55ebd079bae6c21a2e5ae6ce'
parts=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",(folder/'replay.md').read_text(),re.M|re.S))
assert set(parts)=={'field','rank','decline','advice','questions','scope'}
proof={'previous':old,'freeze':freeze,'previous_manifest':sha(manifest.read_bytes()),'builds':built,
       'probes':{},'equal_outputs_after_size_adjustment':[],'decision':'DOS only','release':'hold'}
objects={}
def emit(k,data):
    if not isinstance(data,str):data=json.dumps(data,sort_keys=True,indent=2)
    objects[k]=(data.strip()+'\n').encode()
with tempfile.TemporaryDirectory() as loc:
    lab=Path(loc)
    for k,s in parts.items():(lab/(k+'.py')).write_text(s+'\n')
    for arm in ('v67','DOS'):
        path=lab/(arm+'.py')
        if arm=='DOS' and external:
            path=Path(sys.argv[2]).resolve(strict=True)
            assert path.read_bytes()==make68(arm).encode()
        else:path.write_text(make68(arm))
        for k in parts:
            print(arm,k,flush=True)
            result=subprocess.check_output([sys.executable,'-IB',str(lab/(k+'.py')),str(path),arms[arm]['sha256']])
            data=result.decode() if k in ('decline','advice') else json.loads(result)
            if k=='scope':
                for label,row in data.items():
                    assert row.pop('size')==arms[arm]['bytes']+{'base':0,'seen':41,'qualified':59}[label]
            if arm=='v67':
                proof['probes'][k]={'code':sha(parts[k].encode()),'stdout':{arm:sha(result)}}
                emit(k+('.txt' if isinstance(data,str) else '.json'),data)
                if k=='rank':
                    summary=data['real_counts']
                    assert [summary[t][2][0] for t in ('base','front','second')]==[1,1,1]
                    assert [summary[t][3] for t in ('base3','front3')]==[[2,1,0,6],[4,3,0,6]]
                    assert data['control_counts']['front'][2][1:3]==[2,3]
                    assert data['control_counts']['second'][2][1:3]==[1,3]
                if k=='decline': assert len(data.splitlines())==23
                if k=='advice': assert sum(x.endswith(' 1') for x in data.splitlines())==4
            else:
                proof['probes'][k]['stdout'][arm]=sha(result)
                if isinstance(data,str): assert data.strip()==objects[k+'.txt'].decode().strip()
                else: assert data==json.loads(objects[k+'.json'])
                proof['equal_outputs_after_size_adjustment'].append(k)
proof['evidence']={k:sha(v) for k,v in objects.items()}
proof['size_increments']={'seen':41,'qualified':59}
emit('verified.json',proof)
out=folder/'out'
if sys.argv[1:]==['--write']:
    out.mkdir(exist_ok=True)
    for k,data in objects.items():(out/k).write_bytes(data)
assert set(objects)=={p.name for p in out.iterdir()}
for k,v in objects.items():assert v==(out/k).read_bytes(),k
print('verified',sorted(objects))
REVIEW
```

## Programs loaded by the comparison

### field

```python
import ast, csv, hashlib, json, lzma, re, sys
from pathlib import Path
from collections import Counter
root=Path('winners/research')
table=root/'race60-comparison-2026-12-21_kite.csv'
archive=root/'race60-Codex_train/feedback-Codex_train.jsonl.xz'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(table)=='d156721330e26eac7a1f209cb74d67508a2fded452e685bfcd7dc0c7e4a6bd50'
assert sha(archive)=='d6a57e00275b075d41090d571ed272dbce3f92869054156535fa8f733cf8c4e3'
assert sha(Path(sys.argv[1]))==sys.argv[2]
tree=ast.parse(Path(sys.argv[1]).read_bytes())
[f]=[m for c in tree.body if isinstance(c,ast.ClassDef) and c.name=='CartGate'
     for m in c.body if isinstance(m,ast.FunctionDef) and m.name=='required_payment_exit']
exec(compile(ast.Module([f],[]),'receipt','exec'))
def recognizes(o):
    return bool(required_payment_exit(None,o,*([True] if len(f.args.args)==3 else [])))
assert recognizes({'ok':False,'error':'Payment failed. You must exit.'})
assert recognizes({'ok':False,'error':'Payment failed. Do not retry. You must exit.'})==(len(f.args.args)==3)
rows=list(csv.DictReader(table.open()))
index={r[key]:r for r in rows for key in ('kite_common_episode','kite_other_episode')}
assert len(index)==180 and len({r['task_id'] for r in rows})==90
def group(sub):
    return dict(tasks=len(sub),**{k:sum(int(r[k]) for r in sub) for k in
         ('kite_passes','winner_passes','train_passes','boundary_passes_22')})
target=[r for r in rows if int(r['peers_passes_234'])>=117 and r['kite_passes']=='0']
retain=[r for r in rows if int(r['winner_minus_kite'])<0]
segments={k:group(sub) for k,sub in [('all',rows),('target',target),('retain',retain),
    ('remainder',[r for r in rows if r not in target])]}
for w in 'AB':
    segments[w]=group([r for r in rows if r['world']==w])
    for h in '10':
        for n in '10':
            segments[w+h+n]=group([r for r in rows if (r['world'],r['peers_half'],r['notice_any'])==(w,h,n)])
counts=Counter()
schema=Counter()
terminal={'PassRequest':'decline','passNow':'decline','FinalizeSelection':'purchase','checkout':'purchase'}
gaps=[]
seen=set()
with lzma.open(archive) as fp:
    for line in fp:
        z=json.loads(line)
        eid=z['episode_result_id']
        if eid not in index:continue
        row=index[eid]
        assert eid not in seen and row['task_id']==z['task_id']
        seen.add(eid)
        counts['pass']+=int(z['passed'])
        calls=[c for s in z['interaction'] for c in s['calls']]
        ends=[(i,c) for i,c in enumerate(calls) if c['tool_name'] in terminal]
        counts['with_terminal']+=bool(ends)
        repeated=False
        prior=set()
        for i,c in enumerate(calls):
            o=c['observation']
            if not isinstance(o,dict):continue
            notice=o.get('refusal') or o.get('zuze') or o.get('nujiti') or []
            assert isinstance(notice,list)
            if set(notice)&prior:repeated=True
            prior.update(notice)
        counts['episode_with_notice']+=int(bool(prior))
        counts['episode_with_exact_repeat']+=int(repeated)
        for i,c in ends:
            o=c['observation']
            schema['+'.join(sorted(o))]+=1
            counts['exit_predicate_outer']+=recognizes(o)
            counts['exit_predicate_payload']+=recognizes(o.get('observation',o.get('nozupu',o)))
        if ends and 'refusal' in ends[0][1]['observation']:
            i,c=ends[0]
            key=row['world']+'/'+terminal[c['tool_name']]
            counts[key+'/interrupted']+=1
            counts[key+'/won']+=z['passed']
            nxt=calls[i+1] if i+1<len(calls) else {}
            counts[key+'/same_next']+=nxt.get('tool_name')==c['tool_name'] and nxt.get('args')==c['args']
            if terminal[c['tool_name']]=='decline':
                gaps.append([z['task_id'],eid,i+1,len(calls)-i-1,nxt.get('tool_name'),z['passed']])
assert len(gaps)==7 and counts['A/decline/same_next']==4 and counts['A/decline/won']==0
assert counts['A/purchase/interrupted']==22 and counts['A/purchase/won']==17
assert len(seen)==180 and counts['pass']==53 and len(target)==6 and len(retain)==7
assert segments['target']['boundary_passes_22']==114 and segments['retain']['kite_passes']==11
assert sum(schema.values())==214 and not counts['exit_predicate_outer'] and not counts['exit_predicate_payload']
print(json.dumps(dict(segments=segments,target=sorted(r['task_id'] for r in target),
    protect=sorted(r['task_id'] for r in retain),counts=counts,terminal_shapes=schema,
    interrupted_declines=sorted(gaps)),sort_keys=True))
```

Terminal evidence and task groups.

### scope

```python
import hashlib, json, runpy, sys, types, io, contextlib
from pathlib import Path
src=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(src).hexdigest()==sys.argv[2]
with contextlib.redirect_stdout(io.StringIO()):
    T=runpy.run_path(str(Path(__file__).with_name('decline.py')))['T']
proxy=types.ModuleType('src.agent.proxy_client')
proxy.ProxyClient=type('Offline',(),{'__init__':lambda self,**kw:None})
sys.modules[proxy.__name__]=proxy
def load(guard):
    text=src.decode()
    old="      target=str(entry['need']).strip()\n      live=_requested(item)"
    assert text.count(old)==1
    if guard:
        test="target in item.dropped" if guard=='seen' else "':' in target and target in item.dropped"
        text=text.replace(old,old.replace('      live=',f'      if {test}:continue\n      live='))
    m=types.ModuleType('trial')
    exec(compile(text,sys.argv[1],'exec'),vars(m))
    return m,len(text.encode())
lo,hi='height: at least 5 cm','height: at most 12 cm'
new='height: at most 15 cm'
first='You can ignore the twelve centimetre upper limit now.'
again='I no longer need that maximum of twelve centimetres.'
restore='Actually the twelve centimetre ceiling applies again.'
def init(m,seed):
    h=m.Heron(dict(environment=dict(binding={},policy_view=dict(query='Buy a planter',max_steps=24,tools=[]))))
    h.items=[m.Item('planter','planter',1,list(seed))]
    h.brief={}
    h.roles={'refuse':'end','buy':'buy'}
    h.budget=30
    def forbidden(*args,**kwargs):raise SystemExit('unexpected model call')
    h.think=forbidden
    return h
def note(h,said,drop=None,add=None,owner=1):
    proposal=dict(kind='change')
    for k,target in [('drop',drop),('add',add)]:
        if target:proposal[k]=[dict(item=owner,need=target)]
    def read(key,*args,**kwargs):
        assert key=='note',key
        return proposal
    h.ask=read
    h.observe('end',dict(refusal=[said]))
    assert not [r for r in h.trace if r.get('kind')=='soft_crash']
def active(h):
    return [s for n,s in h.needs_now() if n==1]
class Joined(T):
    # Feed the exact live ledger into the previous order fixture.
    # A 3 cm option violates the lower bound. No inference or real order.
    def __init__(self,mode,h,cm):
        super().__init__(mode,'drop',3)
        self.h=h
        self.cm=cm
        self.items=h.items
        self.version=h.version
        self.notes=h.notes
        self.applied=False
    def observe(self,name,obs):
        if not self.applied:
            note(self.h,again,hi)
            self.version=self.h.version
            self.applied=True
        return ''
    def hr_line_report(self,i,n):
        return [('(item name)',True,'met')]+[(s,True,'met' if
          (s==lo and self.cm>=5 or s==hi and self.cm<=12) else 'miss') for _,s in self.needs_now()]
    def named_ids(self,n):return ['item1']
def test(guard):
    m,size=load(guard)
    cases={}
    def one(name,actions,expected,seed=(lo,hi)):
        h=init(m,seed)
        steps=[]
        for a in actions:
            note(h,*a)
            steps.append(active(h))
        cases[name]=dict(states=steps,correct=active(h)==expected,version=h.version)
    a,b,c=(first,hi),(again,hi),(restore,None,hi)
    one('one',[a],[lo])
    one('same',[a,a],[lo])
    one('rephrase',[a,b],[lo])
    one('reversed',[a,b],[lo],(hi,lo))
    one('reassert-rephrase',[a,c,b],[lo])
    one('reassert-same',[a,c,a],[lo])
    one('alias', [a,(again,'height: maximum 12 cm')],[lo])
    one('replace-replay',[('Replace the twelve centimetre upper limit with a fifteen centimetre maximum.',hi,new),b],[lo,new])
    one('other-bound',[a,('The five centimetre minimum can go too.',lo)],[])
    one('single-then-restore',[a,b,c],[hi],(hi,))
    one('generic-after-restore',[('Ignore the height requirement on this item.', 'height'),
            ('Set a maximum height of twelve centimetres.',None,hi),
            ('Any height is now okay for this item.','height')],[],('height',))
    one('restored-alias',[a,(restore,None,'height: maximum 12 cm'),b],[],(hi,))
    one('new-value',[a,('Now please use a fifteen centimetre maximum.',None,new),
        ('Remove only the new fifteen centimetre maximum.',new)],[lo])
    q={}
    for owner in (1,2):
        for phrase in ('Ignore just the maximum height of the planter.',
                       'Ignore all height requirements of the planter.'):
            h=init(m,(lo,hi))
            if owner==2:
                h.items.insert(0,m.Item('box','box',1,[lo,hi]))
            h.he_drop_said=[phrase]
            proposed={'drop':[{'item':owner,'property':'height'}]}
            h.take_heard(h.check_heard([(owner,'Which height limits?',phrase)],phrase,proposed),[])
            assert not [r for r in h.trace if r.get('kind')=='soft_crash']
            assert owner==1 or active(h)==[lo,hi]
            preserved=[s for n,s in h.needs_now() if n==owner]
            q[str(owner)+'/'+phrase]=dict(live=preserved,correct=preserved==([lo] if 'just' in phrase else []))
    joined={}
    for cm in [3,8]:
        for mode in 'MFUS':
            h=init(m,[lo,hi])
            note(h,first,hi)
            assert active(h)==[lo]
            t=Joined(mode,h,cm)
            trace=t.run()
            joined[f'{cm}/{mode}']=dict(trace=trace,live=active(h))
    return dict(size=size,notes=cases,questions=q,joined=joined)
results={arm:test(arm) for arm in ('','seen','qualified')}
results['base']=results.pop('')
expected={'alias','reassert-same'}
for arm,rows in results.items():
    fails={k for k,r in rows['notes'].items() if not r['correct']}
    assert fails==expected|({'rephrase','reversed','replace-replay','single-then-restore'} if arm=='base'
        else {'restored-alias'}|({'generic-after-restore'} if arm=='seen' else set())),(arm,fails)
    assert rows['notes']['rephrase']['states'][0]==[lo]
    assert rows['notes']['reassert-same']['states']==[[lo],[lo,hi],[lo,hi]]
    assert rows['notes']['restored-alias']['states'][1]==['height: maximum 12 cm']
    assert sum(r['correct'] for r in rows['questions'].values())==2
    for mode in 'MFUS':
        assert ('B' in rows['joined']['3/'+mode]['trace'])==(mode!='F' and arm=='base')
    assert rows['joined']['8/M']['trace']==('D+GB' if arm=='base' else 'D')
    assert all(rows['joined']['8/'+mode]['trace']=='+GB' for mode in 'FUS')
print(json.dumps(results,sort_keys=True))
```

Requirement edits followed by a purchase proposal.

### decline

```python
"""No imports from agent, network or model.
The local store and normalized observations, ranking inputs and preflight are fixtures.
F = unchanged end_episode (work is idle), M = Hx carry_out, U = blindly forwarding
decline_now to hx_decline_note, S = forward only in a narrow proven window.
D decline, W work opportunity, + set_cart, G order gate, B buy request at act,
! fixture refuses a buy request, x rejected edit. These are branch counts only.
"""
import ast, __future__, hashlib
from types import SimpleNamespace as NS
from pathlib import Path
import sys
p = Path(sys.argv[1])
data = p.read_bytes()
assert hashlib.sha256(data).hexdigest() == sys.argv[2]
keep = {
    'HxDeclineNote': 'carry_out hx_decline_note hx_decline_picks',
    'HrNotice': 'hr_snapshot',
    'Ending': 'is_refuse finish cart_holding whole_cart decline_now',
    'Loom': 'end_episode',
    'HrCore': 'gate',
    'Request': 'needs_now',
    'HvBestEffort': 'hv_effort_rank fill_empty_cart hv_effort_fill',
    'CartFill': 'fill_empty_cart cart_stated_fits',
    'Runtime': 'numbered',
}
tree = ast.parse(data)
nodes = []
for node in tree.body:
    if isinstance(node, ast.FunctionDef) and node.name == '_fits_kind':
        nodes.append(node)
    if isinstance(node, ast.ClassDef) and node.name in keep:
        methods = set(keep[node.name].split())
        node.bases = []
        node.body = [f for f in node.body if isinstance(f, ast.FunctionDef) and f.name in methods]
        assert {f.name for f in node.body} == methods
        nodes.append(node)
def _part(f): return f
def _soft_crash(name, exc): raise exc
def _shape(args, *rest): return args
def _clip(obj, n): return str(obj)[:n]
def _buy_args(*args): return {}
HX_CART_NOW = ''
exec(compile(ast.Module(body=nodes, type_ignores=[]), str(p), 'exec',
             flags=__future__.annotations.compiler_flag))
class Store:
    def carry_out(self, calls, index, name, args, *rest):
        result = self.act(name, args)
        if not self.finished:
            self.observe(name, result['observation'])
        return ''
class T(HxDeclineNote, Ending, Loom, HrNotice, HvBestEffort, CartFill, Runtime, HrCore, Request, Store):
    def __init__(self, mode, case, remaining):
        self.mode, self.case, self.total = mode, case, remaining + 1
        self.limits = NS(swap_few=6, gate_steps=2, fill_cart_keep=3,
                         again_calls=1, spend_hard=1, blind_buy_steps=2)
        self.finished = self.broke = self.cancelled = self.no_credit = False
        self.by_measure = self.per_item = self.bound = self.cheapest = False
        self.cart_touched = False
        self.recent_view = self.priced_cap = self.numeric_cap = True
        self.buy_tool, self.cart_tool = 'buy', 'edit'
        self.roles, self.schemas, self.brief = {'refuse': 'end'}, {}, {}
        self.step = self.buys = self.version = self.loop_calls = 0
        self.trace, self.chat, self.notes = [], [], []
        self.prior_edits, self.dropped, self.gone, self.unavailable = set(), set(), set(), set()
        self.pending, self.stale = case == 'process', case == 'stale'
        self.budget = 9 if case == 'raise' else 30
        self.items = [NS(qty=1, musts=['large'], told=[], dropped=set())
                      for _ in range(2 if case in ('partial','pair') else 1)]
        if case != 'raise': self.items[0].told.append('blue')
        if case == 'silent': self.items[0].musts.append('material')
        if case == 'missing': self.items[0].told.append('material')
        self.cart_lines = {'old': 1} if case in ('partial','filled') else {}
        self.full = {'item1', 'item2'}
        self.log = ''
    def left(self): return self.total - self.step
    def cart_ids(self): return list(self.cart_lines)
    def held_units(self, i): return self.cart_lines.get(i)
    def fixed_conflict(self): return self.case == 'filled'
    def can_refuse(self): return True
    def fill_short_cart(self): return False
    def aside(self): return ''
    def work(self, *_): self.log += 'W'
    def quiet(self, name, args): return args
    def show(self, obs): return str(obs)
    def gate(self, stage):
        if stage == 'order': self.log += 'G'
        return super().gate(stage)
    def stopped(self): return self.cancelled
    def choice_ready(self): return not self.pending
    def gate_due(self, stage): return False
    def basket_ready(self): return self.case != 'filled'
    def act(self, name, args):
        assert self.left() > 0
        if name == 'buy':
            self.log += 'B'
            if self.case in ('process','cancel','filled','stale'):
                self.log += '!'
                return None
            self.finished = True
        else:
            self.log += 'D'
            self.finished = self.case == 'accepted'
        self.step += 1
        return {'finished': self.finished, 'observation': self.case}
    def observe(self, name, obs):
        if self.version or obs == 'unchanged': return ''
        self.notes.append(obs)
        self.version += 1
        if obs == 'raise': self.budget = 15
        elif obs != 'same': self.items[0].dropped.add('blue')
        if obs == 'replace': self.items[0].told.append('red')
        if obs == 'cancel': self.cancelled = True
        if obs == 'over': self.budget = 8
        if obs == 'sold': self.unavailable.add('item1')
        return ''
    def know_prices(self): return True
    def price_of(self, i): return 10
    def buyable(self, i): return i not in self.unavailable
    def named_ids(self, n): return ['item'+str(n)] if self.version else []
    def field_conflict(self, i, flags): return False
    def hr_line_report(self, i, n):
        return [('(item name)', True, 'met')] + [
            (need, need in self.items[n-1].told, 'unknown' if need == 'material' else 'met')
            for owner, need in self.needs_now() if owner == n]
    def hr_name_verdict(self, i, n): return 'met'
    def stated_fit(self, n, skip):
        return next((i for i in self.named_ids(n) if self.buyable(i) and i not in skip
                     and all(v == 'met' for _, _, v in self.hr_line_report(i, n))), None)
    def cart_calls(self, picks, faults): return list(picks)
    def set_cart(self, picks, reserve):
        assert self.left() >= len(picks) + reserve
        self.log += '+' * len(picks)
        self.step += len(picks)
        if self.case == 'edit_fail':
            self.log += 'x'
            return False
        self.cart_lines.update(picks)
        return True
    def cart_text(self): return str(self.cart_lines)
    def decline_now(self, refuse):
        if self.mode == 'F':
            return super().decline_now(refuse)
        snap, step = self.hr_snapshot(), self.step
        result = super().decline_now(refuse)
        if self.finished or not result or snap['lines'] or self.cart_lines:
            return result
        if self.mode == 'S':
            # Fixture flags stand for an independent permission and proof check.
            if (self.stopped() or not self.choice_ready() or self.stale or
                self.left() >= len(self.items) + self.limits.fill_cart_keep or
                self.left() < len(self.items) + self.limits.gate_steps or
                getattr(self,'hx_decline_noted',False)):
                return result
            picks = self.hx_decline_picks()
            if not picks or any(v != 'met' for n, i in enumerate(picks, 1)
                                for _,_,v in self.hr_line_report(i,n)):
                return result
        self.hx_decline_note(snap, step)
        return result
    def run(self):
        if self.mode == 'M':
            self.carry_out([], 0, 'end', {}, None, False, False, False, False, [])
        else:
            self.end_episode()
        return self.log

cases = [('drop', n) for n in (1,2,3,4,7)] + [('pair',4), ('raise',3),
    ('process',2), ('stale',3)] + [(c,3) for c in
    'unchanged same replace missing silent over sold accepted cancel process edit_fail partial filled'.split()]
print('case left M F U S')
for case, remaining in cases:
    m, f, u, s = [T(mode, case, remaining).run() for mode in 'MFUS']
    print(case, remaining, m, f, u, s)
    if (case, remaining) in {('drop',3), ('pair',4), ('raise',3)}:
        assert f == 'DWD' and s.endswith('GB')
    elif case == 'edit_fail':
        assert 'B' not in s and s.count('+') == 1
    else:
        assert s == f
    if (case, remaining) == ('drop',4): assert f == 'DW+GB'
    if (case, remaining) == ('process',2): assert 'B!' in u
    if case == 'silent': assert u == 'D+GB' and s == 'DWD'
```

Comparison of forced and model declines.

### advice

```python
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
with redirect_stdout(StringIO()):
    src = run_path(str(Path(__file__).with_name('decline.py')))
T = src['T']
def advise(t, before, step):
    if (t.finished or t.step == step or t.stopped() or not t.choice_ready() or t.stale
        or before['lines'] or t.cart_lines or t.bound or t.by_measure or not t.buy_tool
        or not 1 < t.left() <= t.limits.swap_few
        or t.left() >= len(t.items) + t.limits.fill_cart_keep):
        return ''
    after = t.hr_snapshot()
    if (after['version'] == before['version'] or after['needs'] - before['needs']
        or after['budget'] < before['budget']
        or not (before['needs'] - after['needs'] or after['budget'] > before['budget'])):
        return ''
    picks = t.hx_decline_picks()
    if not picks or len(picks) != len(t.items): return ''
    calls = t.cart_calls(picks, [])
    if not calls or t.left() < len(calls) + t.limits.gate_steps: return ''
    if any(v != 'met' for n,i in enumerate(picks,1) for _,_,v in t.hr_line_report(i,n)): return ''
    return ' Recheck opened candidates ' + ', '.join(picks) + ' against the revised constraints before deciding.'
class Advice(T):
    def decline_now(self, refuse):
        before, step = self.hr_snapshot(), self.step
        result = super().decline_now(refuse)
        return result + advise(self,before,step) if result else result
print('case left trace shown')
for case, remaining in src['cases']:
    base, trial = T('F',case,remaining), Advice('F',case,remaining)
    assert base.run() == trial.run()
    shown = [i['content'] for i in trial.chat if 'Recheck opened candidates' in i['content']]
    assert len(shown) == int((case,remaining) in {('drop',3),('pair',4),('raise',3),('edit_fail',3)})
    assert {k:v for k,v in vars(base).items() if k != 'chat'} == {k:v for k,v in vars(trial).items() if k != 'chat'}
    print(case, remaining, trial.log, len(shown))
```

Read-only alternative in the idle work fixture.

### rank

```python
import hashlib, json, lzma, re, runpy, sys, types
from pathlib import Path
from unittest.mock import patch

source = Path(sys.argv[1])
archive = Path("winners/research/race60-Codex_train/feedback-Codex_train.jsonl.xz")
assert hashlib.sha256(source.read_bytes()).hexdigest()==sys.argv[2]
assert hashlib.sha256(archive.read_bytes()).hexdigest()=="d6a57e00275b075d41090d571ed272dbce3f92869054156535fa8f733cf8c4e3"
class Offline:
    def __init__(self, **kw): pass
    def __getattr__(self, attr): raise AssertionError(attr)
proxy = types.ModuleType("src.agent.proxy_client")
proxy.ProxyClient = Offline
with patch.dict(sys.modules, {"src.agent.proxy_client":proxy}):
    src = runpy.run_path(str(source))
assert "self.rank_opens=2" in source.read_text()

class Trial(src['SearchRank'],src['SearchDepth'],src['CatalogRows']):
    # Customer intent, available steps, eligibility and zero model evidence are controlled.
    # Run actual rank_pool / rank_ids / open_unfit_rows up to the detail dispatch boundary.
    def __init__(self, rows, term, budget, variant, multi=False, judged=None, cap=None, busy=False):
        self.rows=rows
        self.term=term
        self.steps=budget+2
        self.busy=busy
        self.variant=variant.rstrip('3')
        self.full={}
        self.trace=[]
        self.priced_cap=cap is not None
        self.budget=cap
        self.finished=False
        self.limits=types.SimpleNamespace(rank_opens=3 if variant.endswith('3') else 2, item_reserve=1)
        self.numbers=[1,2] if multi else [1]
        self.read=[]
        self.judged=judged or {}
    def named_ids(self,n):return [k for k,r in self.rows.items() if r['owner']==n]
    def cart_ids(self):return []
    def buyable(self,k):return self.rows[k]['stock']
    def price_of(self,k):return self.rows[k]['price']
    def text_fit(self,k,n):return self.rows[k].get('fit')
    def unheld_items(self):return self.numbers
    def finish_keep(self):return 2
    def left(self):return self.steps
    def rushed(self):return self.busy
    def judge_rows(self,*args):pass
    def row_verdict(self,i,n):return self.judged.get(i)
    def fill_facts(self,ids,keep):
        assert len(ids)<=self.steps-keep and keep==2
        self.read.extend(ids)
        return list(ids)
    def open_order(self,ids,number,judge=True):
        base=super().open_order(ids,number,judge)
        if number!=1 or self.variant=='base':return base
        def hit(i):
            return bool(re.search(r'(?<!\w)'+re.escape(self.term)+r'(?!\w)',self.rows[i]['title'],re.I))
        if self.variant=='front':return sorted(base,key=lambda k:not hit(k))
        if len(base)<=2 or any(hit(i) for i in base[:2]) or any(self.row_verdict(i,number) or self.text_fit(i,number) is not None for i in base):
            return base
        i=next((k for k in base[2:] if hit(k)),None)
        return [base[0],i]+[k for k in base[1:] if k!=i] if i else base

def evaluate(rows,term,witness,**kw):
    d={}
    for variant in ('base','front','second','base3','front3'):
        trials=[]
        for room in (0,1,2,3,4):
            t=Trial(rows,term,room,variant,**kw)
            rank=t.rank_pool(1)
            t.open_unfit_rows(t.numbers)
            assert room or not t.read
            assert len(t.read)<=room and len(t.read)==len(set(t.read))
            trials.append(t.read)
        d[variant]=dict(rank=rank.index(witness)+1 if witness in rank else None,
                        selected=trials[-1],slots=''.join(str(len(a)) for a in trials),coverage=''.join(str(int(witness in a)) for a in trials))
    return d

# KITE prefixes only. Witness ID is for scoring, never supplied to Trial.
# Prefix stops as soon as the relevant answer and the first witness summary are both present.
cases={
 'd223ae04':(14,'p-94a941bc5b1e','IP Security Cameras','1080p'),
 '7ace7376':(21,'p-94a941bc5b1e','IP Security Cameras','1080p'),
 '1da5a43f':(15,'p-fbad0bb0c46a','Bras, Camisoles & Slips','floral'),
 'c8c7ae74':(15,'p-fbad0bb0c46a','Bras, Camisoles & Slips','floral'),
 '86b0fae4':(11,'p-37d236953b17','Pasta Sauce','bottle'),
 '4e102308':(11,'p-37d236953b17','Pasta Sauce','bottle'),
}
real={}
with lzma.open(archive) as file:
    for line in file:
        z=json.loads(line)
        eid=z['episode_result_id'][:8]
        if eid not in cases:continue
        assert eid not in real
        cut,target,category,term=cases[eid]
        rows={}; full=set(); answers=[]
        for s in z['interaction'][:cut]:
            if s['shopper_message']:answers.append(s['shopper_message'].lower())
            c=s['calls'][0];o=c['observation'];n=c['tool_name']
            if not isinstance(o,dict):continue
            o=o.get('nozupu',o.get('fefobu',o))
            if not isinstance(o,dict):continue
            for r in o.get('search_matches',o.get('found_items_list',[o])):
                sku=r.get('id',r.get('pid_ref'))
                if n in ('LineUpListings','describe','InspectPage'):
                    full.add(sku)
                elif n in ('SearchListings','browseDepartment','locateItems') and r.get('aisle',r.get('aisle_path'))==category:
                    rows[sku]=dict(owner=1,title=r['title'],stock=r['in_stock'],price=r.get('unit_list_price',r.get('list_price_amount')),other={k:v for k,v in r.items() if k not in ('id','pid_ref')})
        assert any(term in a for a in answers), (eid,answers)
        rows={i:r for i,r in rows.items() if i not in full and r['stock']}
        assert target in rows
        real[eid]=dict(task=z['task_id'],step=cut,term=term,pool=len(rows),
                       same_title=sum(a['title']==rows[target]['title'] for a in rows.values()),
                       identical_except_id=sum(a['other']==rows[target]['other'] for a in rows.values()),
                       title_hits=sum(bool(re.search(r'(?<!\w)'+re.escape(term)+r'(?!\w)',a['title'],re.I)) for a in rows.values()),
                       observed=evaluate(rows,term,target))
        if term=='floral':
            real[eid]['category_phrase_only']=evaluate(rows,'sports bra',target)
            real[eid]['reversed_category_phrase']=evaluate(dict(reversed(list(rows.items()))),'sports bra',target)
assert set(real)==set(cases)
def row(title,price,owner=1,stock=True,fit=None):
    return dict(title=title,price=price,owner=owner,stock=stock,fit=fit)
def synthetic(label, witness, title='1080p Indoor', stock=True, fit=None, **kw):
    # The hidden assessment says which of b or c has a compatible selectable variant.
    offers={'a':row('Home',1),'b':row('Office',2),'c':row(title,3,stock=stock,fit=fit),'d':row('Desk',4,owner=2)}
    return dict(case=label,witness=witness,observed=evaluate(offers,'1080p',witness,**kw))
controls=[
 synthetic('direct', 'c'),synthetic('hidden option in cheaper row','b'),
 synthetic('unsupported in title','b','Not 1080p'),synthetic('comparison mentions another variant','b','Adapter for 1080p monitor'),
 synthetic('excluded by hard fact','b',fit=False),synthetic('over budget','b',cap=2),
 synthetic('stockout','b',stock=False),synthetic('substring','b','1080plus'),
 synthetic('model supports cheaper row','b',judged={'b':(1,False)}),
 synthetic('last step protected','b',busy=True),synthetic('mixed basket','c',multi=True),
 synthetic('mixed hidden fit','b',multi=True)]
def summary(data):
    out={}
    for v in ('base','front','second','base3','front3'):
        metrics=[]
        for room in range(5):
            n=gained=lost=extra=0
            for x in data:
                m=x['observed']
                b=int(m['base']['coverage'][room])
                p=int(m[v]['coverage'][room])
                n+=p
                gained+=int(p>b)
                lost+=int(p<b)
                extra+=int(m[v]['slots'][room])-int(m['base']['slots'][room])
            metrics.append([n,gained,lost,extra])
        out[v]=metrics
    return out
report=dict(prefixes=real,controls=controls,real_counts=summary(real.values()),control_counts=summary(controls))
print(json.dumps(report,sort_keys=True,separators=(',',':')))
```

Detail scheduling with a fixed inspection budget.

### questions

```python
import hashlib, json, sys, types, re
proxy = types.ModuleType("src.agent.proxy_client")
proxy.ProxyClient = type("Offline", (), {"__init__": lambda self, **kw: None})
sys.modules[proxy.__name__] = proxy
from pathlib import Path
path = Path(sys.argv[1])
src = path.read_bytes()
assert hashlib.sha256(src).hexdigest() == sys.argv[2]
def load(mode):
    s = src.decode()
    if 'A' in mode:
        key = '      if first is not None:\n        self.follow_up.insert(0,(number,[first],False))'
        assert s.count(key)==1
        s = s.replace(key, key.replace("is not None:", "is not None and not (self.msgs_free()==1 and any(n!=number and not self.lane_spent.get(n) and ls for n,ls in self.lanes.items())):"))
    if 'B' in mode:
        key = '    if not crowded and len(labels)<=self.limits.list_short:\n      used.update(_words(label) for label in labels)'
        assert s.count(key)==1
        s = s.replace(key, key.replace("list_short:", "list_short and (len(self.items)==1 or new or self.field_hit):"))
    mod = types.ModuleType('f4_'+mode)
    exec(compile(s,str(path),"exec"),vars(mod))
    return mod
def run(m,first,target='',budget=2,count=2,reserve=0,choose=False,floor=False):
    schema=dict(type='object',properties={'MessageText':{'type':'string'}},required=['MessageText'])
    names=['scarf','camera'][:count]
    view=dict(query='Buy '+' and '.join(names), max_steps=30,tools=[dict(function=dict(name='SayBuyer',parameters=schema))])
    h=m.Heron(dict(environment=dict(binding={},policy_view=view)))
    h.items=[m.Item(n,n,1,[]) for n in names]
    h.roles={'ask':'SayBuyer'}
    h.brief={}
    h.process=[dict(when='order',step='Ask for my approval before ordering.',messages=1,reply=True)] if reserve else []
    h.msg_limit=budget+reserve
    h.msg_used=h.held=0
    h.ask_mode='lists'
    h.plan_order=list(range(1,count+1))
    h.set_lanes({1:['color','material','length','pattern','width','style'],2:['resolution','case style']} if count==2 else {1:['color','material','length']})
    h.follow_up=[]
    if floor: h.env.step=h.max_steps-max(6,h.limits.question_keep)
    assert h.reserved()==reserve
    questions=[]
    def act(tool,args):
        assert tool=='SayBuyer'
        text=args['MessageText']
        questions.append(text)
        h.env.step+=1
        h.msg_used+=1
        answer='Hard to say.'
        if len(questions)==1:
            if first=='crowded': answer='One at a time please.'
            if first=='free': answer='Any color or material is fine.'
        elif target and re.search(r'\b'+target+r'\b',text) and ('camera' if target=='resolution' else 'scarf') in text:
            answer='My preference is '+target+': '+dict(color='blue',material='wool',resolution='4K',width='12 inches')[target]
        h.last_message=answer
        return {'observation':{'value':answer}}
    def hear(batch,*args):
        n,q,answer=batch[0]
        if answer.startswith('One at'): return {'crowded':[1]}
        if answer.startswith('Any color'): return {'free':[dict(item=n,property=x) for x in ('color','material')]}
        if answer.startswith('My preference'): return {'needs':[dict(item=n,need=answer.removeprefix('My preference is '))]}
        return {}
    # Synthetic values are pre-normalized. Reject any attempt to invoke inference.
    def forbidden(*args,**kwargs):
        raise SystemExit("Unexpected model call")
    h.think=forbidden
    h.hr_clean_need=lambda number,need,replies: need
    h.act=act
    h.hear=hear
    told=[]
    while h.msgs_free()>0 and not h.finished and h.left()>h.limits.question_keep and h.clock()<h.limits.question_by:
        if not h.ask_next(told): break
        if choose and len(questions)==1:
            h.process.append(dict(when='choose',step='Ask me about resolution for the camera separately.',messages=1,reply=True))
    assert h.msgs_free()>=0 and h.reserved()==reserve and h.msg_used==len(questions)
    assert not [r for r in h.trace if r.get('kind')=='soft_crash']
    return questions,[it.told for it in h.items],sorted((n,sorted(field)) for n,field in h.field_done)
cases={
 'crowd-camera':dict(first='crowded',target='resolution'),
 'crowd-scarf':dict(first='crowded',target='color'),
 'unknown-material':dict(first='unknown',target='material',budget=3),
 'unknown-width':dict(first='unknown',target='width',budget=3),
 'explicit-free':dict(first='free',budget=3),
 'single-item':dict(first='crowded',target='color',count=1),
 'due-choice':dict(first='crowded',target='resolution',choose=True),
 'reserved-approval':dict(first='crowded',reserve=1,budget=1),
 'step-floor':dict(first='crowded',floor=True),
}
results={}
for mode in ('base','A','B','AB'):
    m=load(mode)
    results[mode]={k:run(m,**kwargs) for k,kwargs in cases.items()}
base=results['base']
expected={'base':'0101','A':'1001','B':'0110','AB':'1010'}
for mode,rows in results.items():
    bits=''.join('1' if any(rows[k][1]) else '0' for k in list(cases)[:4])
    assert bits==expected[mode]
    for k in list(cases)[4:]:
        assert rows[k]==base[k]
    assert len(rows['reserved-approval'][0])==1 and not rows['step-floor'][0]
    assert rows['due-choice'][1]==[[],['resolution: 4K']]
    assert rows['single-item'][1]==[['color: blue']]
    assert len(rows['explicit-free'][2])==2 and all('color' not in q and 'material' not in q for q in rows['explicit-free'][0][1:])
    for left,right in [('crowd-camera','crowd-scarf'),('unknown-material','unknown-width')]:
        assert rows[left][0]==rows[right][0]
print(json.dumps(results,indent=2))
```

Allocation of discretionary contacts.
