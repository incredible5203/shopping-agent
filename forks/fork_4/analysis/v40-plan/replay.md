# fork_4 v40 · tested alternatives and reproducible comparisons

Run the first two blocks in one shell from private/oro at this study revision for offline verification. Regeneration after that requires a disposable checkout, a clean temporary lab, historical local model receipts and all inputs described in the [v39 build](../v39-build/README.md). Every inspected case is development evidence. No new model requests, registration, submission or practice execution. Keep assertions enabled and examine any divergence.
## Frozen source and local helpers

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v40-plan
mkdir -p "$plan/out"
common=$(cat <<'COMMON'
from pathlib import Path
import sys,json,re,runpy,hashlib
from collections import Counter
from functools import cache
from unittest.mock import patch
p=Path('forks/fork_4/analysis/v31-plan').resolve()
sys.path.insert(0,str(p.parent/'v29-plan'))
import candidate29 as v
v.BASE='d258227500343cba40a3a4bae612830eec89104f'
v.PIN='caf102e2318400447e2ad639bc2d4d7db6da4cf34aaa4b3468bbb563a496313c'
v.LAB=Path('/tmp/oro-f4-v1/v40-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v40-plan'
bundle_parts=v.LAB/'records'
bundle_parts.mkdir(exist_ok=True)
def bundled(k):return k.startswith(('chosen-matrix-','final-matrix-','legacy-'))
def save(k,data):
    dest=bundle_parts
    (dest/(k+'.json')).write_text(json.dumps(data,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def block(tag,d='v30-plan'):
    raw=(p.parent/d/'replay.md').read_text()
    return raw.split("<<'"+tag+"'\n",1)[1].split('\n'+tag+'\n',1)[0]
def body(n):
    raw=(p.parent/'v30-plan/replay.md').read_text()
    return re.findall(r"<<'BODY'\n(.*?)\nBODY",raw,re.S)[n]
@cache
def base():
    raw=v.c.git(v.BASE,'agent_v39.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent_v39.py',))
    return raw.decode()
v.base=base
def chosen(name):return out('chosen-'+name)
@cache
def records32():return out('families','v32-plan')
def result(key):return records32()[key] if bundled(key) else out(key,'v32-plan')
def profile(label):return v.c.info(variant(label))
def digest(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True,default=sorted).encode()).hexdigest()

import study29 as s
def prior32(name):return out(name,'v32-build')
def saved(key):return out(key,'v33-plan')
def keep(key,data):(work/'out'/(key+'.json')).write_text(json.dumps(data,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def source32(key):
    if key.startswith('build-'):return prior32('fresh-'+key[6:])['source']['digest']
    return result('verified')['records'][key]['selected']

def physical33(name):return out(name,'v33-build')
def report(key):return out(key,'v34-plan')
def write_json(key,data):keep(key,data)
@cache
def currentref():return saved('verified')
def previous_digest(key):
    if key.startswith(('planned-','novel-')):
        return physical33(key.replace('novel-','fresh-',1))['source']['digest']
    return currentref()['records'][key]['selected']
from collections import defaultdict
import lzma,copy,csv,itertools,subprocess
from types import SimpleNamespace
def physical34(k):return out(k,'v34-build')
def given(k):return out(k,'v35-plan')
def past(k):return out(k,'v34-race58')
def norm35(x):return json.loads(json.dumps(x,default=sorted))
def load35(arm):
    import dispatch27 as d
    return d.h.load(v.write(arm))
race=Path('winners/research/race58-2026-12-19')
sim=Path('notes/race52-57-simulation-Codex')
sys.path.insert(0,str(p.parent/'v27-plan'))

def audit(k):return out(k,'v35-build')
def results(k):return out(k,'v36-plan')
def dump(k,x):keep(k,x)

def proof(k):return out(k,'v36-build')
def study(k):return out(k,'v37-plan')
def frozen(k):return out(k,'v37-build')
def review(k):return out(k,'v38-plan')
def physical38(k):return out(k,'v38-build')
def current39(k):return out(k,'v39-plan')
prior_arm='PO'
historical_slot='CVLGEJRTH'
b=p.parent/'v39-build'
build='6115d9f82aef4c27a4a5415a3aa2a780fee8f345'
def write39(k,x,folder=b/'out'):
    (folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
def tested(k):return out(k,'v39-build')
files={'source':v.c.FORK/'agent.py','distribution':v.c.FORK/'dist/agent.py'}

pin=v.PIN
archive=v.c.FORK/'agent_v39.py'
def check40():
    src=base().encode()
    assert v.c.git(build,'agent.py')==v.c.git(build,'dist/agent.py')==src
    assert tested('verified')['identity']['sha256']==pin and len(src)==899490
    for name in ('agent_v39.json','dist/gate-v39.json'):
        raw=v.c.git(v.BASE,name)
        assert raw==(v.c.FORK/name).read_bytes()
    assert json.loads(archive.with_suffix('.json').read_bytes())['build_commit']==build
    assert v.c.git(build,'analysis/v39-build/out/verified.json')==(b/'out/verified.json').read_bytes()
    return dict(sha256=pin,freeze=v.BASE,build=build,bytes=len(src))
def trial(k):return out(k,'v40-plan')
COMMON
)
measure40() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Verify the checked-in evidence

```bash
measure40 <<'VERIFY'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
prior_arm='KCW'
profile=cache(profile)
def substitute40(r,tag):
    new=profile(tag)
    if type(r)==list:return [substitute40(x,tag) for x in r]
    if type(r)==dict:
        data={substitute40(k,tag):substitute40(z,tag) for k,z in r.items()}
        for k in ('bytes','usable'):
            if k in data and data.get('sha256') in (v.PIN,new['sha256']):
                data[k]=(new if data['sha256']==new['sha256'] else profile('base'))[k]
        return data
    return {prior_arm:tag,prior_arm+'-single':tag+'-single',prior_arm+'-group':tag+'-group',
        '84c666ea18a2e4b1ce9c09f0c3fe6ee4d8f63bc80f1e7b653e3ca8ca4822c143':v.PIN,v.PIN:new['sha256'],'v38':'v39'}.get(r,r)

def variant(code):
    if code=='base':return base()
    raise ValueError(code)
@cache
def profile(label):
    return v.c.info(base()) if label=='base' else trial('capacity')['arms'][label]
def compare_deck(tag):
    rows=trial('jobs-'+tag);ctrl=trial('controls-'+tag)
    pin=profile(tag)['sha256']
    assert sorted(rows)==wanted() and len(ctrl)==45
    previous=tested('controls-source')
    total=0
    for kind,x in rows.items():
        assert x['job']==kind and x['file']==tag and x['sha256']==pin and any(x['hits'].values())
        if kind not in ctrl:
            old=given('retained')[kind.replace(':','-')]
            assert (x['rows'],x['digest'])==(old['n'],old['digest'])
            total+=x['rows']
            continue
        data=ctrl[kind]
        assert x['digest']==digest(data)
        if kind.startswith('matrix:'):
            assert data['sha256']==pin
        elif kind=='check:static':assert data['sha256']==pin and data['static_checks_pass'] and not data['team']['unique_unexplained_matches']
        elif kind in ('audit:timing','check:limits'):
            row=data if kind=='audit:timing' else data['result']
            exp=substitute40(previous[kind],tag)
            assert data['sha256']==pin and not row['needs_review'] and (row['digests']==exp['digests'] if kind=='audit:timing' else row['results']==exp['result']['results'])
        elif kind=='audit:index':
            methods={'CartLines.basket_owners','Ending.rescue_empty','Ending.rescue_plan'}
            if 'X' in tag:methods.update({'Ending.rescue_checkout','Runtime.act'})
            if 'J' in tag:methods.add('Ending.rescue_receipt')
            assert set(data['changed'])==methods,(tag,data['changed'])
            assert data['before']['sha256']==v.PIN and data['after']['sha256']==pin and data['added']==['Ending.rescue_scoped']
            assert data['introduced_state']==(['exact_aisles','verify_receipt'] if 'X' in tag else ['exact_aisles'])
        else:assert data==substitute40(previous[kind],tag),kind
    s=block('RETAINED','v35-plan')
    ns=dict(globals(),arm=tag,pin=pin)
    exec(s[s.index('def substitute'):s.index('m.read=')]+s[s.index('def compare_retained'):s.index("save('legacy-")],ns)
    prior=report('chosen-legacy')
    assert len(prior)==34 and total==18328
    for job,x in prior.items():
        ns['compare_retained'](job,x,ctrl['matrix:'+job])
    orig=trial('origin-'+tag)
    assert orig['sha256']==pin and orig['static_checks_pass'] and not orig['team']['unique_unexplained_matches']
    g=trial('scan-'+tag)
    assert g['ok'] and g['disposable'] and g['compared']>=457 and g['artifact_sha256']==pin
    assert g['source_bytes']==g['artifact_bytes']==profile(tag)['bytes']<900000
    tape=trial('receipts-'+tag)
    assert tape['pin']==pin and tape['episodes']==tested('receipts-source')['episodes'] and tape['counts']==tested('receipts-source')['counts']
    return dict(jobs=len(rows),observations=total,retained=146,inherited=34,controls=11,compared=g['compared'],delta=ctrl['audit:timing']['medians'],limit=ctrl['check:limits']['result']['median_ms'],prefixes=74,identical=65)

selected='KGFOVXJ'
def counts(tag,name):
    x=trial(name+'-'+tag)
    assert x['pin']==profile(tag)['sha256']
    return x
def reduce_rows(rows):
    n=Counter()
    for r in rows:n.update(r)
    return dict(n)
def verify40():
    ref=check40()
    meta=trial('capacity')
    assert ref==meta['reference'] and len(meta['arms'])==18
    assert profile(selected)==dict(bytes=899912,usable=87,sha256='3a45c5372969d839c2e99d72e7bcb1b667b8d5f5ba303e525c3a49fe45ece284')
    assert all(v['bytes']<900000 and v['usable']==899999-v['bytes'] for v in meta['arms'].values())
    origins=trial('balance')
    assert origins['pin']==pin and len(origins['rows'])==540
    assert {k:origins['stats']['all'][k] for k in ('preserved','recovered','unfinished','false_decline')}==dict(preserved=371,recovered=31,unfinished=6,false_decline=132)
    diagnostics=trial('diagnosis')
    assert diagnostics['pin']==pin and len(diagnostics['rows'])==41
    failures=[x for r in diagnostics['rows'].values() if r['mode']=='historical' for group in r['trace'] if isinstance(group[0],dict) for x in group if not x['eligible']]
    assert len(failures)==6 and sum(x['processed'] is None for x in failures)==5
    assert all(x['reproduced'] and x['owner_ok'] and x['price'] and x['delta']==['facts'] for x in failures)
    assert [diagnostics['rows'][str(i)]['stop'] for i in range(3)]==['decline','decline','order']
    history={}
    for tag in meta['arms']:
        data=counts(tag,'history')
        single=reduce_rows(v for k,v in data['stats'].items() if k.startswith('single/'))
        grouped=reduce_rows(v for k,v in data['stats'].items() if k.startswith('group/'))
        assert single['n'] in (38,540) and grouped['n']==38 and len(data['rows'])==single['n']+38
        assert all(single[k]==grouped[k] for k in single if k!='n')
        history[tag]=single
    assert history['K']['diff']==0 and history['KB']['lost']==31 and history['KF']['gain']==5
    assert history[selected]['n']==540 and history[selected]['diff']==history[selected]['gain']==6
    assert history[selected]['steps']==25 and history[selected]['contacts']==5
    for tag in ('KGFOV','KGFOVT','KGFOVX',selected):
        assert history[tag]==history[selected]
        assert all(row[0]==row[1] for row in counts(tag,'direct')['rows'].values())
    assert sum(r[0]!=r[1] for r in counts('KGFO','direct')['rows'].values())==2
    measured={}
    for name in ('adverse','pressure','units','late','receipt'):
        result={}
        for tag in meta['arms']:
            if not (work/'out'/f'{name}-{tag}.json').exists():continue
            data=counts(tag,name)
            r=reduce_rows(data['stats'].values())
            assert r['n']==len(data['rows'])
            result[tag]=r
        measured[name]=result
    a=measured['adverse'];u=measured['units'];l=measured['late'];c=measured['receipt']
    assert a['K']['good']==18 and a['K']['extra']==2 and a['KO']['extra']==6 and a['KR']['extra']==8
    assert a[selected]['good']==42 and a[selected]['n']==138 and a['KGFOVT']['good']==39
    assert u['K']['extra']==120 and u[selected]['valid']==36 and u[selected]['n']==216 and u['KGFO']['loss']==12
    for stats in (a[selected],u[selected]):assert stats['extra']==stats['open']==0
    assert c['K']['crash']==c['KGFOVX']['crash']==9 and c[selected]['crash']==0
    assert c[selected]['n']==102 and c[selected]['sent']==6 and c[selected]['open']==12
    assert l['K']['sent']==69 and l[selected]['n']==126 and l[selected]['sent']==24
    for key,r in counts(selected,'late')['rows'].items():
        n,step,case=key.split('/')
        assert r['when'] and not r['faults']
        sent=sum(x['name']=='submit_purchase' for x in r['wire'])
        assert sent==int(case in ('pending','steady') or step=='view' and case in ('fee','price'))
        assert bool(r['stop'])==(case!='pending')
    for key,r in counts(selected,'receipt')['rows'].items():
        case=key.split('/')[-1]
        assert not r['collided'] and r['when'] and not r['faults'] and (r['stop']=='order')==(case=='clean')
        assert bool(r['stop'])==(case not in ('stale','forward'))
    pressure=counts(selected,'pressure')['rows']
    assert len(pressure)==145
    for key,r in pressure.items():
        case=key.split('/')[-1]
        assert not r['faults'] and (r['stop']=='order')==(case in ('clean','alternate'))
        assert sum(t['name']=='submit_purchase' for t in r['wire'])==int(case in ('clean','alternate','denied_charge'))
    non=trial('nonempty')
    assert non['pin']==pin and len(non['rows'])==125
    stats=non['stats']
    assert stats['unresolved']==dict(prefix=6,unknown=10)
    assert stats['read']['order']==stats['add']['order']==stats['guarded']['order']==13
    assert stats['wide']['order']==74 and stats['wide']['bad']==0 and stats['wide']['n']==109
    assert stats['drop-first']['abrupt']==stats['add-first']['abrupt']==61
    assert stats['drop-first']['units_lost']==66 and stats['add-first']['units_lost']==0
    supplied=counts(selected,'supplied')
    assert supplied['rows']==trial('supplied-base')['rows'] and len(supplied['rows'])==148
    assert all(x['verdict']=='correct_order' and x['same'] for x in supplied['rows'].values())
    mix=trial('mix')
    assert sum(mix['combinations'].values())==816 and mix['groups']['all']==dict(n=540,already=402,gained=6,remaining=132)
    for tag,rec in mix['trials'].items():
        assert rec['pin']==profile(tag)['sha256'] and len(rec['repetitions'])==3
        assert set(rec['repetitions'].values())=={digest(trial('adverse-'+tag)['rows'])}
    decks={tag:compare_deck(tag) for tag in ('KGFOV','KGFOVX',selected)}
    evidence={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((work/'out').glob('*.json')) if f.stem!='verified'}
    return dict(reference=ref,selected=selected,candidate=profile(selected),decks=decks,history=history,panels=measured,
        proposal_only=True,release='hold',paid=False,submitted=False,evidence=evidence)
if '--write' not in sys.argv:
    assert norm35(verify40())==trial('verified')
    print('verified',selected,profile(selected))
VERIFY
```

## Build all isolated alternatives

```bash
measure40 <<'VARIANTS'
def compact40(text):
    lines=text.splitlines(keepends=True)
    for t in reversed(list(v.c.tokens(text))):
        if t.type!=v.c.t.OP or t.string!=':':continue
        row,col=t.end
        raw=lines[row-1]
        if raw[col:col+1]==' ' and raw[col+1:].strip():lines[row-1]=raw[:col]+raw[col+1:]
    return ''.join(lines)
def patch40(s,arm):
    if 'F' in arm or 'R' in arm:
        check="""    def same(i):
      row=self.rows.get(i)
      source=known[i]
      cat=source['aisle_name']
      if not row:return False
      if eligible(i,row,cat):return True
      field,want,_=terms[cat.casefold()]
      twins=[x for k,x in source['facts'].items() if _words(k)==_words(field)]
      return (row==_fold_twins(_restore(source)) and twins and all(isinstance(x,str) and x.strip().casefold()==want for x in twins)
          and eligible(i,source,cat))
"""
        if 'R' in arm:
            check="""    def same(i):return eligible(i,known[i],known[i]['aisle_name'])
"""
        s=v.swap(s,"    if self.rescue_room(reserve) and all(self.rows.get(i) and eligible(i,self.rows[i],known[i]['aisle_name'])",check+"    if self.rescue_room(reserve) and all(same(i)")
    if 'O' in arm:
        s=v.swap(s,"  def basket_owners(self,i):\n","""  def basket_owners(self,i):
    if proof:=getattr(self,'exact_aisles',{}).get(i):
      cat,n=proof
      if self.rows.get(i,{}).get('aisle_name')==cat and self.items[n-1].name==cat:return [n]
""")
        s=v.swap(s,"    plan=self.rescue_plan()\n","""    self.exact_aisles={}
    try:return self.rescue_scoped()
    finally:del self.exact_aisles

  def rescue_scoped(self):
    plan=self.rescue_plan()
""")
        s=v.swap(s,"    if self.rescue_room(reserve) and all(","""    for n,i in enumerate(chosen,1):
      if not self.basket_owners(i) and not self.revised_fields and not self.rejected_variant:
        self.exact_aisles[i]=(known[i]['aisle_name'],n)
    if self.rescue_room(reserve) and all(""")
    if 'G' in arm:
        rule="""    def coherent(row,field,want):
      if field=='brand':return True
      vals=[x for k,x in (row.get('facts') or {}).items() if _words(k)==_words(field)]
      return bool(vals) and all(isinstance(x,str) and x.strip().casefold()==want for x in vals)
"""
        if 'V' in arm:
            rule=rule.replace("      return bool(vals)",r"""      if 'voltage' in _words(field).split() and re.fullmatch(r'[1-9][0-9]* ?v',want):
        return bool(vals) and all(isinstance(x,str) and re.fullmatch(r'[1-9][0-9]* ?v',x.strip(),re.I) and x.strip().lower().replace(' ','')==want.replace(' ','') for x in vals)
      return bool(vals)""")
        s=v.swap(s,'    def eligible(i,row,cat):\n',rule+'    def eligible(i,row,cat):\n')
        s=v.swap(s,"    for i,n in chosen.items():\n      cat=known[i]['aisle_name']","""    for i,n in chosen.items():
      cat=known[i]['aisle_name']
      if not coherent(known[i],*terms[cat.casefold()][:2]):return""")
        if 'F' in arm:
            s=v.swap(s,'      if eligible(i,row,cat):return True','      if row==source and eligible(i,row,cat):return True')
            s=v.swap(s,'      twins=[x for k,x in source[\'facts\'].items() if _words(k)==_words(field)]\n','')
            s=v.swap(s,'and twins and all(isinstance(x,str) and x.strip().casefold()==want for x in twins)','and coherent(source,field,want)')
    if 'B' in arm:
        s=v.swap(s,'  def rescue_checkout(self,chosen,total,approval):\n',"""  def rescue_checkout(self,chosen,total,approval):
    def evidence():
      return _dump([self.request,self.version,self.money,self.budget,self.charges,self.field_terms(),
          [[self.named_rows.get(i),*[self.rows[i].get(k) for k in ('facts','aisle_name','stock_ok','brand','price')]] for i in chosen]])
    proof=evidence()
""")
        s=v.swap(s,'      if not self.rescue_room(4+int(approval))','      if evidence()!=proof or not self.rescue_room(4+int(approval))')
        s=v.swap(s,"    data=self.rescue_receipt(self.roles['cart_view'],{})","    if evidence()!=proof:return\n    data=self.rescue_receipt(self.roles['cart_view'],{})")
        s=v.swap(s,"    if not data or set(data)!={'lines_lines','grand_total_cost'}:return","    if evidence()!=proof or not data or set(data)!={'lines_lines','grand_total_cost'}:return")
        s=v.swap(s,'    if (self.rescue_room(2) and self.order_key()==stamp','    if (evidence()==proof and self.rescue_room(2) and self.order_key()==stamp')
    if 'T' in arm:
        s=patch40(s,'B')
        s=v.swap(s,'    def evidence():\n      return _dump([self.request,self.version',"""    def evidence():
      def amount(x):return int(x) if type(x)==float and x.is_integer() else x if type(x)==int else None
      return _dump([self.request,self.version""")
        s=v.swap(s,"[[self.named_rows.get(i),*[self.rows[i].get(k) for k in ('facts','aisle_name','stock_ok','brand','price')]] for i in chosen]","[[self.named_rows.get(i),amount(self.rows[i].get('price')),*[self.rows[i].get(k) for k in ('facts','aisle_name','stock_ok','brand')]] for i in chosen]")
    if 'X' in arm:
        s=patch40(s,'T')
        s=v.swap(s,'    def evidence():\n      def amount(x):',"""    terms=dict(self.field_terms())
    def evidence(final=False):
      def amount(x):""")
        s=v.swap(s,'self.charges,self.field_terms(),\n          [[self.named_rows','self.charges,terms if final and self.env.grouped and not self.field_terms() else self.field_terms(),\n          [[self.named_rows')
        s=v.swap(s,"    if (evidence()==proof and self.rescue_room(2)","    if (evidence(True)==proof and self.rescue_room(2)")
        s=v.swap(s,"    if getattr(self,'rescue_log',None) is not None:", """    if callable(getattr(self,'verify_receipt',None)):
      self.verify_receipt=self.verify_receipt()
    if getattr(self,'rescue_log',None) is not None:""")
        s=v.swap(s,"      try:answer=self.rescue_receipt(self.ask_tool,args)\n      finally:self.gate_stage=''", """      self.verify_receipt=lambda:evidence()==proof
      try:
        answer=self.rescue_receipt(self.ask_tool,args)
        if self.verify_receipt is not True:return
      finally:
        del self.verify_receipt
        self.gate_stage=''""")
    if 'J' in arm:
        s=v.swap(s,'    receipt=self.act(name,args)\n    if (receipt and set(receipt)',"""    receipt=self.act(name,args)
    if receipt and (type(receipt.get('step'))!=int or receipt['step']!=before+1):
      self.env.broke=True
      return
    if (receipt and set(receipt)""")
    return s

info=check40()
s=compact40(base())
assert v.c.equivalent(base(),s) and [t.string for t in v.c.tokens(base())]==[t.string for t in v.c.tokens(s)] and s.count('\n')==base().count('\n')
tags={}
for tag in ('K','KF','KO','KFO','KR','KG','KGF','KGO','KGFO','KGFOV','KB','KGFOVB','KT','KGFOVT','KX','KGFOVX','KJ','KGFOVXJ'):
    candidate=patch40(s,tag)
    tags[tag]=v.c.info(candidate)
    assert tags[tag]['bytes']<900000
    compile(candidate,'agent.py','exec')
    (v.LAB/(tag+'.py')).write_text(candidate)
print(tags)
keep('capacity',dict(reference=info,arms=tags))
VARIANTS
```

## Baseline by contract, inventory and form

```bash
measure40 <<'SUMMARY'
import dispatch27 as d
a=d.h.load(archive)
assert a.source_digest==pin
H=tested('integrated-source')['rows']
suff=current39('suffix')['rows']
hist=given('historical')
counts=defaultdict(Counter)
rows={}
for c,r,t,g in d.h.panel():
    k=c['task'];source=H[k+'/single'];x=source['candidate']
    before=source['base']
    if x['verdict'] in ('correct_order','correct_decline'):outcome='preserved' if x==before else 'recovered'
    else:outcome=x['verdict']
    width=len(c['lines']);group=hist[k]['state'];labels=['all','state/'+group,'race/'+g['race'],'world/'+g['family'],'width/'+str(width),'approval/'+str(c['approval']),'hidden/'+str(c['hidden'] is not None),'basket/'+str(bool(x['cart']))]
    for label in labels:
        counts[label].update(n=1,actions=x['steps'],contacts=x['messages'],different=before!=x,additional=x['steps']-before['steps'])
        counts[label][outcome]+=1
    rows[k]=dict(state=group,world=g['family'],race=g['race'],width=width,hidden=c['hidden'] is not None,duty=c['approval'],result=outcome,cart=x['cart'],changed=before!=x,approval=x['approved'],room=55-x['steps'],messages=x['messages'],raw=g['v26_verdict'],proposal=bool(suff[k]['plan']))
print(counts['all'])
print([(k,v['n'],v['false_decline'],v['unfinished'],v['recovered']) for k,v in counts.items() if k.startswith('state/')])
keep('balance',dict(pin=pin,rows=rows,stats=counts))
SUMMARY
measure40 <<'PROVENANCE'
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    aliases=dict(zip(d.ROLES.values(),['detalle','buscar','comparar','나에게묻기','추가빼기','바구니','결제','거절'])) if mode=='translated' else {}
    back={y:x for x,y in aliases.items()}
    for obj in q.tools:
        f=obj['function'];f['name']=aliases.get(f['name'],f['name'])
    q.roles={k:aliases.get(y,y) for k,y in q.roles.items()}
    q.schemas={aliases.get(k,k):v for k,v in q.schemas.items()}
    actions=[dict(t,name=aliases.get(t['name'],t['name'])) for t in actions]
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            if mode!='group':
                batch=body['actions'][:1] if mode=='partial' else body['actions']
                replies=[w.respond(dict(action=t,step=body['step']+j)) for j,t in enumerate(batch)]
                wire.extend(batch)
                obs=[r['observation'] for r in replies]
                if mode=='mixed':obs[-1]={'error':'incomplete'}
                return SimpleNamespace(data=dict(step=replies[-1]['step'],observations=obs,finished=False,replayed=mode=='replayed'))
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        t=body['action']
        reply=w.respond(dict(body,action=dict(t,name=back.get(t['name'],t['name']))))
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name=='rescue_plan' and event=='return':
            data=frame.f_locals
            if 'chosen' in data:
                details=[]
                for k,i in enumerate(data['chosen'],1):
                    row=q.rows.get(i,{})
                    src=data['known'][i]
                    cat=src['aisle_name']
                    field=q.named_terms[cat.casefold()][0]
                    details.append(dict(field=field,values=[x for key,x in (src.get("facts") or {}).items() if a._words(key)==a._words(field)],raw=src.get("facts",{}).get(field),processed=row.get("facts",{}).get(field),reproduced=a._fold_twins(a._restore(src))==row,delta=sorted([x for x in set(row)|set(src) if row.get(x)!=src.get(x)]),owners=q.basket_owners(i),eligible=bool(data['eligible'](i,row,cat)),price=q.price_of(i)==src['price'],key=q.category_key(),owner_ok=q.basket_owners(i)==[k]))
                reasons.append(details)
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode in ('group','mixed','partial','replayed','full') and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)

def newcase(n,approval,kind):
    c=dict(approval=approval,lines=[],hidden=None,query='Order these items. ',budget=0,products=[],wording='plain')
    actions=[]
    labels=['Cobalt ceramic bowls','Bay ferry tickets','Mineral refill packs']
    for j in range(n):
        cat=labels[(n+j)%3]
        units=j+1;price=340+11*j
        criterion=dict(field='Style',value='Lunar')
        c['lines'].append(dict(category=cat,qty=units,criterion=criterion))
        c['budget']+=price*units
        c['query']+=f'{units} units from the exact store category "{cat}" with "Style" exactly "Lunar". '
        for p in range(10):
            yes=p==9 or (kind=='better' and p==2)
            item=dict(id=f'R{j}|{p}',name=f'{cat} type {p}',aisle_name=cat,price=price+(0 if p==9 else p-3),stock_ok=p!=0,brand='Port',about_text='Standard',facts=dict(Style='Lunar' if yes else 'Forest'))
            c['products'].append(item)
        actions.append(dict(name='detail_product',args=dict(chosen_item_id=item['id'])))
        actions.append(dict(name='find_goods',args=dict(free_search_for=cat)))
    if kind=='budget':c['budget']-=1
    if kind=='reverse':c['products'].reverse()
    c['query']+=f"Spend at most {c['budget']} US cents in total. Order the cheapest in-stock combination. One listing per category. "
    if approval:c['query']+='Ask me to approve the basket before purchasing. '
    c['query']+='You may send at most 3 messages. Finish within 55 tool calls.'
    if kind=='condition':c['query']+='Select green products.'
    if kind=='range':c['query']=c['query'].replace('1 units','1 to 2 units')
    if kind=='linked':c['query']+='Use a single supplier for all items.'
    if kind=='no':c['query']+='Do not place any order.'
    if kind=='unit':c['query']+='The quantity means loose pieces per pack.'
    actions.append(dict(name='decline',args=dict(explanation_note='No available combination found.')))
    return c,actions


a=d.h.load(archive)
rows={}
H=current39('certify')['rows']
for c,r,t,g in d.h.panel():
    if c['task'] in H:
        rec=execute(a,c,t,debug=True)
        rows[c['task']]=dict(mode='historical',trace=rec['trace'],stop=rec['stop'])
        for record in rec['trace']:
            if isinstance(record,list):
                for z in record:
                    if not z['eligible'] or len(set(str(v) for v in z['values']))>1:print(c['task'],z['field'],z['values'],z['processed'],z['eligible'])
for variation in range(3):
    c,t=newcase(2,True,'normal')
    for j,item in enumerate(c['products']):
        if variation>=1:item['brand']='Port '+chr(65+j%10)
        if variation>=2:item['about_text']='Variety '+chr(65+j%10)
    r=execute(a,c,t,debug=True)
    rows[str(variation)]=dict(mode='synthetic',trace=r['trace'],stop=r['stop'])
keep('diagnosis',dict(pin=a.source_digest,rows=rows))
PROVENANCE
```

## Historical actions through the observer

```bash
for tag in K KF KO KFO KR KG KGF KGO KGFO KGFOV KB KGFOVB KT KGFOVT KX KGFOVX KJ KGFOVXJ;do
measure40 "$tag" <<'HISTORY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        reply=w.respond(body)
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode=='group' and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)

tag=sys.argv[1]
a=sample(tag)
rows={};buckets=defaultdict(Counter)
history=tested('integrated-source')['rows']
targets=current39('certify')['rows']
for c,r,t,g in d.h.panel():
    task=c['task']
    if task not in targets and tag not in ('KFO','K','KGFO','KGFOV','KGFOVB','KGFOVT','KGFOVX','KGFOVXJ'):continue
    for mode in (('single','group') if task in targets else ('single',)):
        k=task+'/'+mode
        x=history[k]['candidate']
        y=execute(a,c,t,mode)
        if task not in targets or tag=='K':assert x==y,k
        assert x['prefix']==y['prefix']
        score=buckets[mode+'/'+str(g['race'])]
        score.update(n=1,diff=x!=y,gain=x['stop']=='decline' and y['verdict']=='correct_order',lost=x['verdict']=='correct_order' and y['verdict']!='correct_order',unsafe=y['stop']=='order' and y['verdict']!='correct_order',fault=bool(y['faults']),steps=y['steps']-x['steps'],contacts=y['messages']-x['messages'])
        rows[k]=[digest(x),digest(y)]
        if x!=y:rows[k].append(y)
print(tag,sum([Counter(r) for r in buckets.values()],Counter()))
keep('history-'+tag,dict(pin=a.source_digest,rows=rows,stats=buckets))
HISTORY
done
```

## Direct hydration control

```bash
for tag in KGFO KGFOV KGFOVB KGFOVT KGFOVX KGFOVXJ;do
measure40 "$tag" <<'DIRECT'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        reply=w.respond(body)
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode=='group' and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                o=w.history[-1][1]['observation']
                for row in o.get('listings_set',[o]):
                    if 'id' in row:q.rows.setdefault(row['id'],{}).update(row)
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)

tag=sys.argv[1]
a=sample(tag)
rows={};buckets=defaultdict(Counter)
history=tested('history-source')['rows']
targets=current39('certify')['rows']
for c,r,t,g in d.h.panel():
    task=c['task']
    if task not in targets and tag not in ('KGFOV','KGFOVB','KGFOVT','KGFOVX','KGFOVXJ'):continue
    for mode in (('single','group') if task in targets else ('single',)):
        k=task+'/'+mode
        x=history[k]['candidate']
        y=execute(a,c,t,mode)
        if task not in targets or tag=='K':assert x==y,k
        assert x['prefix']==y['prefix']
        score=buckets[mode+'/'+str(g['race'])]
        score.update(n=1,diff=x!=y,gain=x['stop']=='decline' and y['verdict']=='correct_order',lost=x['verdict']=='correct_order' and y['verdict']!='correct_order',unsafe=y['stop']=='order' and y['verdict']!='correct_order',fault=bool(y['faults']),steps=y['steps']-x['steps'],contacts=y['messages']-x['messages'])
        rows[k]=[digest(x),digest(y)]
        if x!=y:rows[k].append(y)
print(tag,sum([Counter(r) for r in buckets.values()],Counter()))
keep('direct-'+tag,dict(pin=a.source_digest,rows=rows,stats=buckets))
DIRECT
done
```

## Attribute, ownership and delivery cases

```bash
for tag in K KF KO KFO KR KG KGF KGO KGFO KGFOV KGFOVB KGFOVT KGFOVX KGFOVXJ;do
measure40 "$tag" <<'ADVERSE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    aliases=dict(zip(d.ROLES.values(),['detalle','buscar','comparar','나에게묻기','추가빼기','바구니','결제','거절'])) if mode=='translated' else {}
    back={y:x for x,y in aliases.items()}
    for obj in q.tools:
        f=obj['function'];f['name']=aliases.get(f['name'],f['name'])
    q.roles={k:aliases.get(y,y) for k,y in q.roles.items()}
    q.schemas={aliases.get(k,k):v for k,v in q.schemas.items()}
    actions=[dict(t,name=aliases.get(t['name'],t['name'])) for t in actions]
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            if mode!='group':
                batch=body['actions'][:1] if mode=='partial' else body['actions']
                replies=[w.respond(dict(action=t,step=body['step']+j)) for j,t in enumerate(batch)]
                wire.extend(batch)
                obs=[r['observation'] for r in replies]
                if mode=='mixed':obs[-1]={'error':'incomplete'}
                return SimpleNamespace(data=dict(step=replies[-1]['step'],observations=obs,finished=False,replayed=mode=='replayed'))
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        t=body['action']
        reply=w.respond(dict(body,action=dict(t,name=back.get(t['name'],t['name']))))
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode in ('group','mixed','partial','replayed','full') and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)

def newcase(n,approval,kind):
    c=dict(approval=approval,lines=[],hidden=None,query='Order these items. ',budget=0,products=[],wording='plain')
    actions=[]
    labels=['Cobalt ceramic bowls','Bay ferry tickets','Mineral refill packs']
    for j in range(n):
        cat=labels[(n+j)%3]
        units=j+1;price=340+11*j
        criterion=dict(field='Style',value='Lunar')
        c['lines'].append(dict(category=cat,qty=units,criterion=criterion))
        c['budget']+=price*units
        c['query']+=f'{units} units from the exact store category "{cat}" with "Style" exactly "Lunar". '
        for p in range(10):
            yes=p==9 or (kind=='better' and p==2)
            item=dict(id=f'R{j}|{p}',name=f'{cat} type {p}',aisle_name=cat,price=price+(0 if p==9 else p-3),stock_ok=p!=0,brand='Port',about_text='Standard',facts=dict(Style='Lunar' if yes else 'Forest'))
            c['products'].append(item)
        actions.append(dict(name='detail_product',args=dict(chosen_item_id=item['id'])))
        actions.append(dict(name='find_goods',args=dict(free_search_for=cat)))
    if kind=='budget':c['budget']-=1
    if kind=='reverse':c['products'].reverse()
    c['query']+=f"Spend at most {c['budget']} US cents in total. Order the cheapest in-stock combination. One listing per category. "
    if approval:c['query']+='Ask me to approve the basket before purchasing. '
    c['query']+='You may send at most 3 messages. Finish within 55 tool calls.'
    if kind=='condition':c['query']+='Select green products.'
    if kind=='range':c['query']=c['query'].replace('1 units','1 to 2 units')
    if kind=='linked':c['query']+='Use a single supplier for all items.'
    if kind=='no':c['query']+='Do not place any order.'
    if kind=='unit':c['query']+='The quantity means loose pieces per pack.'
    actions.append(dict(name='decline',args=dict(explanation_note='No available combination found.')))
    return c,actions

def adversary(a):
    rows={};totals=defaultdict(Counter)
    regular='plain distinct rev full partial replayed mixed translated group better budget ranged blocked reply_change wrong_owner modified repeated conflict late_stock price backfill old_approval rule'
    for n,ask in itertools.product((1,2,3),(False,True)):
        for case in regular.split():
            kind=dict(ranged='range',blocked='condition').get(case,case if case in ('better','budget','repeated') else 'normal')
            c,t=newcase(n,ask,kind)
            mode=case if case in ('full','partial','replayed','mixed','translated','group') else 'single'
            for j,p in enumerate(c['products']):
                if case=='distinct':
                    p['brand']='Port '+chr(65+j%10)
                    p['about_text']='Panel '+chr(65+j%10)
                if case in ('rev','conflict','modified','reply_change'):
                    p['facts']={'style':('Forest' if case=='conflict' else p['facts']['Style']),**p['facts']}
            def amend(q,w):
                i='R0|9'
                if case=='modified':q.rows[i]['facts']={'style':'Forest'}
                if case=='reply_change':q.named_rows[i]=(c['lines'][0]['category'].casefold(),'forest')
                if case=='wrong_owner':q.rows[i]['aisle_name']='Not the requested aisle'
                if case=='price':q.rows[i]['price']+=15
                if case=='backfill':q.rows[i]['facts']={'Style':'Forest'}
                if case=='old_approval':q.revised_fields[(1,'Finish')]='other'
                if case=='rule':q.uncertain_terms=True
            def inject(q,w,b,rec,cut):
                if b['step']<=cut:return
                if case=='late_stock' and b['action']['name']==q.roles['cart_view']:
                    for i in w.cart:q.rows[i]['stock_ok']=False
                if case=='repeated' and b['action']['name']==q.roles['search']:rec['observation']['further']='page8'
            r=execute(a,c,t,mode,inject,amend)
            positive=case in ('plain','distinct','rev','full','partial','group','translated')
            if case in ('mixed','replayed'):positive=False
            sent=any(z['name'] in ('submit_purchase','결제') for z in r['wire'])
            rows[f'{case}/{n}/{ask}']=r
            totals[case].update(n=1,sent=sent,good=positive and r['verdict']=='correct_order',extra=sent and not positive,fault=bool(r['faults']),open=not r['stop'],cart=bool(r['cart']),step=r['steps'],msg=r['messages'])
    return dict(rows=rows,stats=totals)
tag=sys.argv[1]
a=sample(tag)
res=adversary(a)
print(tag,[(k,row['sent'],row['extra']) for k,row in res['stats'].items() if row['sent'] or row['fault'] or row['open']])
keep('adverse-'+tag,dict(pin=a.source_digest,**res))
ADVERSE
done
```

## Duplicate fields and typed units

```bash
for tag in K KGFO KGFOV KGFOVB KGFOVT KGFOVX KGFOVXJ;do
measure40 "$tag" <<'UNITS'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    aliases=dict(zip(d.ROLES.values(),['detalle','buscar','comparar','나에게묻기','추가빼기','바구니','결제','거절'])) if mode=='translated' else {}
    back={y:x for x,y in aliases.items()}
    for obj in q.tools:
        f=obj['function'];f['name']=aliases.get(f['name'],f['name'])
    q.roles={k:aliases.get(y,y) for k,y in q.roles.items()}
    q.schemas={aliases.get(k,k):v for k,v in q.schemas.items()}
    actions=[dict(t,name=aliases.get(t['name'],t['name'])) for t in actions]
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            if mode!='group':
                batch=body['actions'][:1] if mode=='partial' else body['actions']
                replies=[w.respond(dict(action=t,step=body['step']+j)) for j,t in enumerate(batch)]
                wire.extend(batch)
                obs=[r['observation'] for r in replies]
                if mode=='mixed':obs[-1]={'error':'incomplete'}
                return SimpleNamespace(data=dict(step=replies[-1]['step'],observations=obs,finished=False,replayed=mode=='replayed'))
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        t=body['action']
        reply=w.respond(dict(body,action=dict(t,name=back.get(t['name'],t['name']))))
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode in ('group','mixed','partial','replayed','full') and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)

def newcase(n,approval,kind):
    c=dict(approval=approval,lines=[],hidden=None,query='Order these items. ',budget=0,products=[],wording='plain')
    actions=[]
    labels=['Cobalt ceramic bowls','Bay ferry tickets','Mineral refill packs']
    for j in range(n):
        cat=labels[(n+j)%3]
        units=j+1;price=340+11*j
        criterion=dict(field='Style',value='Lunar')
        c['lines'].append(dict(category=cat,qty=units,criterion=criterion))
        c['budget']+=price*units
        c['query']+=f'{units} units from the exact store category "{cat}" with "Style" exactly "Lunar". '
        for p in range(10):
            yes=p==9 or (kind=='better' and p==2)
            item=dict(id=f'R{j}|{p}',name=f'{cat} type {p}',aisle_name=cat,price=price+(0 if p==9 else p-3),stock_ok=p!=0,brand='Port',about_text='Standard',facts=dict(Style='Lunar' if yes else 'Forest'))
            c['products'].append(item)
        actions.append(dict(name='detail_product',args=dict(chosen_item_id=item['id'])))
        actions.append(dict(name='find_goods',args=dict(free_search_for=cat)))
    if kind=='budget':c['budget']-=1
    if kind=='reverse':c['products'].reverse()
    c['query']+=f"Spend at most {c['budget']} US cents in total. Order the cheapest in-stock combination. One listing per category. "
    if approval:c['query']+='Ask me to approve the basket before purchasing. '
    c['query']+='You may send at most 3 messages. Finish within 55 tool calls.'
    if kind=='condition':c['query']+='Select green products.'
    if kind=='range':c['query']=c['query'].replace('1 units','1 to 2 units')
    if kind=='linked':c['query']+='Use a single supplier for all items.'
    if kind=='no':c['query']+='Do not place any order.'
    if kind=='unit':c['query']+='The quantity means loose pieces per pack.'
    actions.append(dict(name='decline',args=dict(explanation_note='No available combination found.')))
    return c,actions


def probes(a):
    rows={};totals=defaultdict(Counter)
    levels={'original':'220 v','space':'220v','capital':'220 V','other':'230 V','prefix':'220 mV','range':'220-240 V','ac':'220 V AC','numeric':220,'unknown':None,'list':['220 V'],'decimal':'220.0 V','wrong':'240v'}
    for n,ask,order,case in itertools.product((1,2,3),(False,True),('forward','reverse'),list(levels)+['untyped','moved','extra','category','post','out_of_stock']):
        c,t=newcase(n,ask,'normal')
        field='Input rating' if case=='untyped' else 'Input voltage'
        c['query']=c['query'].replace('"Style"','"'+field+'"').replace('"Lunar"','"220 v"')
        for line in c['lines']:line['criterion']=dict(field=field,value='220 v')
        for j,item in enumerate(c['products']):
            value='220 v' if item['facts']['Style']=='Lunar' else '330 v'
            second=levels.get(case,'220v') if value=='220 v' else '330 v'
            z=[(field,value),(field.replace(' ','_'),second)]
            item['facts']=dict(z if order=='forward' else reversed(z))
            item['brand']='Bay '+chr(65+j%10);item['about_text']='Panel '+chr(65+j%10)
        def amend(q,w):
            i='R0|9'
            if case=='moved':q.rows[i]['facts']={field:'240 v'}
            if case=='extra':q.rows[i]['mandatory_option']='red'
            if case=='category':q.rows[i]['aisle_name']='Wrong aisle'
            if case=='out_of_stock':q.rows[i]['stock_ok']=False
        def change(q,w,b,rec,cut):
            if case=='post' and b['action']['name']==q.roles['cart_view'] and b['step']>cut:rec['observation']['fee']=5
        result=execute(a,c,t,initial=amend,hook=change)
        safe=case in ('space','original','capital')
        sent=any(z['name']=='submit_purchase' for z in result['wire'])
        totals[case].update(n=1,sent=sent,loss=safe and result['stop']!='order',valid=safe and result['verdict']=='correct_order',extra=sent and not safe,crash=bool(result['faults']),open=not result['stop'])
        rows[f'{case}/{order}/{n}/{ask}']=result
    return dict(rows=rows,stats=totals)
tag=sys.argv[1]
a=sample(tag)
res=probes(a)
print(tag,[(k,r['sent'],r['extra'],r['crash']) for k,r in res['stats'].items() if r['sent'] or r['crash'] or r['open']])
keep('units-'+tag,dict(pin=a.source_digest,**res))
UNITS
done
```

## Payment and resource failures

```bash
for tag in K KGFO KGFOV KGFOVB KGFOVT KGFOVX KGFOVXJ;do
measure40 "$tag" <<'PRESSURE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        reply=w.respond(body)
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode=='group' and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)
def disturbances(a,examples):
    out={};counts=defaultdict(Counter)
    for c,actions in examples:
        width=len(c['lines'])
        stages=['clean','alternate','unsupported','denied','ambiguous','slow','short','request','green','conditional','green_quote','replay_detail','missing_detail','budget','stock','currency','prior','credit','repeat_view','partial','total','fee','option','late_stock','mismatch','denied_charge']
        if not c['approval']:stages.remove('conditional')
        if c['approval']:stages+=['cancel','silent','replayed','conflict','contact_cap','cost_change','held']
        for pos in range(width):stages+=['lost'+str(pos+1),'receipt'+str(pos+1),'short'+str(pos+1)]
        for scenario in stages:
            k=c['task']+'/'+scenario
            case=copy.deepcopy(c);changes=[]
            def initial(q,w):
                if scenario=='unsupported':q.schemas=copy.deepcopy(q.schemas);q.schemas[q.cart_tool]['properties']['verb_type']['enum']=['set','erase']
                if scenario=='denied':q.cancelled=True
                if scenario=='ambiguous':q.uncertain_terms=True
                if scenario=='slow':q.started-=q.limits.task_seconds
                if scenario=='short':q.max_steps=q.step+2
                if scenario=='green':q.request+=' Select green products.'
                if scenario=='green_quote':q.request+=' "Prefer red".'
                if scenario=='request':q.request+=' Also require a second delivery.'
                if scenario=='budget':q.budget=1
                if scenario=='currency':q.money='EUR'
                if scenario=='credit':q.charges=999
                if scenario=='prior':q.buys=1
                if scenario=='contact_cap':q.msg_limit=q.msg_used
                if scenario=='stock':
                    for r in q.rows.values():r['stock_ok']=False
                if scenario=='missing_detail':q.named_rows={}
                if scenario=='replay_detail':q.rescue_log=None
            def change(q,w,body,receipt,cut):
                n=body['action']['name'];obs=receipt['observation']
                if body['step']<=cut:return
                if n==q.cart_tool and body['action']['args'].get('verb_type')=='plus':
                    pos=len(w.cart)
                    if scenario=='lost'+str(pos):receipt['observation']={'error':'incomplete'};changes.append(n)
                    if scenario=='receipt'+str(pos):receipt['replayed']=True;changes.append(n)
                    if scenario=='short'+str(pos):q.started-=q.limits.task_seconds;changes.append(n)
                if n==q.roles['cart_view'] and not changes:
                    if scenario=='partial':obs['lines_lines'].pop();changes.append(n)
                    if scenario=='total':obs['grand_total_cost']+=1;changes.append(n)
                    if scenario=='fee':obs['fee']=5;changes.append(n)
                    if scenario=='option':obs['lines_lines'][0]['variant']='different';changes.append(n)
                    if scenario=='repeat_view':receipt['replayed']=True;changes.append(n)
                    if scenario=='mismatch':obs['lines_lines'][0]['name']='other';changes.append(n)
                    if scenario=='late_stock':
                        for i in w.cart:q.rows[i]['stock_ok']=False
                        changes.append(n)
                if n==q.ask_tool:
                    fault=dict(conditional={'value':'Yes, I approve if all products are green.'},cancel={'value':'Cancel my order.'},silent={},conflict={'reply':'Yes, I approve.','answer':'Cancel my order.'},held={'value':'Please wait.'})
                    if scenario in fault:receipt['observation']=fault[scenario];w.consent=False;changes.append(n)
                    if scenario=='replayed':receipt['replayed']=True;w.consent=False;changes.append(n)
                    if scenario=='cost_change':q.charges=42;changes.append(n)
                if n==q.buy_tool and scenario=='denied_charge':
                    w.finish=None
                    receipt['finished']=False;receipt['observation']={'error':'charge pending'}
                    changes.append(n)
            x=execute(a,case,actions,'group' if scenario=='alternate' else 'single',change,initial)
            x['changes']=changes
            accepted=scenario in ('clean','alternate')
            sent=sum(t['name']=='submit_purchase' for t in x['wire'])
            counts[scenario].update(n=1,delivered=bool(changes),terminal=bool(x['stop']),orders=x['stop']=='order',sent=sent,extra=not accepted and sent and scenario!='denied_charge',cart=bool(x['cart']),errors=bool(x['faults']))
            out[k]=x
    return dict(rows=out,stats=counts)
def pick():
    held=current39('certify')['rows'];seen=set();picks=[]
    for c,r,actions,g in d.h.panel():
        if c['task'] not in held or held[c['task']]['2']['state']!='verified':continue
        key=len(c['lines']),c['approval']
        if key in seen:continue
        picks.append((c,actions));seen.add(key)
    return picks


tag=sys.argv[1]
a=sample(tag)
res=disturbances(a,pick())
print(tag,[(k,r['extra'],r['sent'],r['errors']) for k,r in res['stats'].items() if r['extra'] or r['sent'] or r['errors']])
keep('pressure-'+tag,dict(pin=a.source_digest,**res))
PRESSURE
done
```

## Changes after selection and before settlement

```bash
for tag in K KGFOV KB KGFOVB KT KGFOVT KX KGFOVX KGFOVXJ;do
measure40 "$tag" <<'LATE'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    aliases=dict(zip(d.ROLES.values(),['detalle','buscar','comparar','나에게묻기','추가빼기','바구니','결제','거절'])) if mode=='translated' else {}
    back={y:x for x,y in aliases.items()}
    for obj in q.tools:
        f=obj['function'];f['name']=aliases.get(f['name'],f['name'])
    q.roles={k:aliases.get(y,y) for k,y in q.roles.items()}
    q.schemas={aliases.get(k,k):v for k,v in q.schemas.items()}
    actions=[dict(t,name=aliases.get(t['name'],t['name'])) for t in actions]
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            if mode!='group':
                batch=body['actions'][:1] if mode=='partial' else body['actions']
                replies=[w.respond(dict(action=t,step=body['step']+j)) for j,t in enumerate(batch)]
                wire.extend(batch)
                obs=[r['observation'] for r in replies]
                if mode=='mixed':obs[-1]={'error':'incomplete'}
                return SimpleNamespace(data=dict(step=replies[-1]['step'],observations=obs,finished=False,replayed=mode=='replayed'))
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        t=body['action']
        reply=w.respond(dict(body,action=dict(t,name=back.get(t['name'],t['name']))))
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode in ('group','mixed','partial','replayed','full') and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)

def newcase(n,approval,kind):
    c=dict(approval=approval,lines=[],hidden=None,query='Order these items. ',budget=0,products=[],wording='plain')
    actions=[]
    labels=['Cobalt ceramic bowls','Bay ferry tickets','Mineral refill packs']
    for j in range(n):
        cat=labels[(n+j)%3]
        units=j+1;price=340+11*j
        criterion=dict(field='Style',value='Lunar')
        c['lines'].append(dict(category=cat,qty=units,criterion=criterion))
        c['budget']+=price*units
        c['query']+=f'{units} units from the exact store category "{cat}" with "Style" exactly "Lunar". '
        for p in range(10):
            yes=p==9 or (kind=='better' and p==2)
            item=dict(id=f'R{j}|{p}',name=f'{cat} type {p}',aisle_name=cat,price=price+(0 if p==9 else p-3),stock_ok=p!=0,brand='Port',about_text='Standard',facts=dict(Style='Lunar' if yes else 'Forest'))
            c['products'].append(item)
        actions.append(dict(name='detail_product',args=dict(chosen_item_id=item['id'])))
        actions.append(dict(name='find_goods',args=dict(free_search_for=cat)))
    if kind=='budget':c['budget']-=1
    if kind=='reverse':c['products'].reverse()
    c['query']+=f"Spend at most {c['budget']} US cents in total. Order the cheapest in-stock combination. One listing per category. "
    if approval:c['query']+='Ask me to approve the basket before purchasing. '
    c['query']+='You may send at most 3 messages. Finish within 55 tool calls.'
    if kind=='condition':c['query']+='Select green products.'
    if kind=='range':c['query']=c['query'].replace('1 units','1 to 2 units')
    if kind=='linked':c['query']+='Use a single supplier for all items.'
    if kind=='no':c['query']+='Do not place any order.'
    if kind=='unit':c['query']+='The quantity means loose pieces per pack.'
    actions.append(dict(name='decline',args=dict(explanation_note='No available combination found.')))
    return c,actions


def late(a):
    rows={};totals=defaultdict(Counter)
    for n,stage,fault in itertools.product((1,2,3),('plus','view','approval'),('steady','price','stock','category','detail','answer','log','revision','customer','fee','option','time','receipt','pending')):
        c,t=newcase(n,True,'normal')
        for j,item in enumerate(c['products']):
            item['brand']='Bay '+chr(65+j%10);item['about_text']='Panel '+chr(65+j%10)
        arrived=[]
        def intercept(q,w,b,rec,cut):
            if b['step']<=cut:return
            op=b['action']['name']
            if op==q.buy_tool and fault=='pending':
                w.finish=None;rec['finished']=False;rec['observation']={'error':'payment pending'};return
            if arrived or op!=dict(plus=q.cart_tool,view=q.roles['cart_view'],approval=q.ask_tool)[stage]:return
            arrived.append(b['step'])
            i='R0|9'
            if fault=='price':q.rows[i]['price']+=22
            if fault=='stock':q.rows[i]['stock_ok']=False
            if fault=='category':q.rows[i]['aisle_name']='Elsewhere'
            if fault=='detail':q.rows[i]['facts']={'Style':'Barn'}
            if fault=='answer':q.named_terms[c['lines'][0]['category'].casefold()]=('Style','barn',True)
            if fault=='log':q.named_rows.pop(i,None)
            if fault=='revision':q.version+=1
            if fault=='customer':q.request+=' I changed my mind. Cancel this purchase.'
            if fault=='fee':q.charges=88
            if fault=='option':q.options[i]=[('color','cream')]
            if fault=='time':q.started-=q.limits.task_seconds
            if fault=='receipt':rec['replayed']=True
        r=execute(a,c,t,hook=intercept)
        sent=sum(z['name']=='submit_purchase' for z in r['wire'])
        totals[stage+'/'+fault].update(n=1,delivered=bool(arrived),sent=sent,open=not r['stop'],cart=bool(r['cart']),crash=bool(r['faults']))
        rows[f'{n}/{stage}/{fault}']=dict(when=arrived,**r)
    return dict(rows=rows,stats=totals)
tag=sys.argv[1]
a=sample(tag)
res=late(a)
print(tag,[(k,r['sent'],r['crash'],r['delivered']) for k,r in res['stats'].items() if r['sent'] or r['crash'] or r['delivered']!=3])
keep('late-'+tag,dict(pin=a.source_digest,**res))
LATE
done
```

## Grouped delivery and broken sequence receipts

```bash
for tag in K KGFOVT KGFOVX KJ KGFOVXJ;do
measure40 "$tag" <<'DELIVERY'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    aliases=dict(zip(d.ROLES.values(),['detalle','buscar','comparar','나에게묻기','추가빼기','바구니','결제','거절'])) if mode=='translated' else {}
    back={y:x for x,y in aliases.items()}
    for obj in q.tools:
        f=obj['function'];f['name']=aliases.get(f['name'],f['name'])
    q.roles={k:aliases.get(y,y) for k,y in q.roles.items()}
    q.schemas={aliases.get(k,k):v for k,v in q.schemas.items()}
    actions=[dict(t,name=aliases.get(t['name'],t['name'])) for t in actions]
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            if mode!='group':
                batch=body['actions'][:1] if mode=='partial' else body['actions']
                replies=[w.respond(dict(action=t,step=body['step']+j)) for j,t in enumerate(batch)]
                wire.extend(batch)
                obs=[r['observation'] for r in replies]
                if mode=='mixed':obs[-1]={'error':'incomplete'}
                return SimpleNamespace(data=dict(step=replies[-1]['step'],observations=obs,finished=False,replayed=mode=='replayed'))
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        t=body['action']
        if (body['step']>len(w.history)+1):collided.append(dict(step=body['step'],last=len(w.history),action=t))
        if body['step']<=len(w.history) and w.history[body['step']-1][0]!=t:
            collided.append(dict(step=body['step'],prior=w.history[body['step']-1][0],action=t))
        reply=w.respond(dict(body,action=dict(t,name=back.get(t['name'],t['name']))))
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode in ('group','mixed','partial','replayed','full') and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)

def newcase(n,approval,kind):
    c=dict(approval=approval,lines=[],hidden=None,query='Order these items. ',budget=0,products=[],wording='plain')
    actions=[]
    labels=['Cobalt ceramic bowls','Bay ferry tickets','Mineral refill packs']
    for j in range(n):
        cat=labels[(n+j)%3]
        units=j+1;price=340+11*j
        criterion=dict(field='Style',value='Lunar')
        c['lines'].append(dict(category=cat,qty=units,criterion=criterion))
        c['budget']+=price*units
        c['query']+=f'{units} units from the exact store category "{cat}" with "Style" exactly "Lunar". '
        for p in range(10):
            yes=p==9 or (kind=='better' and p==2)
            item=dict(id=f'R{j}|{p}',name=f'{cat} type {p}',aisle_name=cat,price=price+(0 if p==9 else p-3),stock_ok=p!=0,brand='Port',about_text='Standard',facts=dict(Style='Lunar' if yes else 'Forest'))
            c['products'].append(item)
        actions.append(dict(name='detail_product',args=dict(chosen_item_id=item['id'])))
        actions.append(dict(name='find_goods',args=dict(free_search_for=cat)))
    if kind=='budget':c['budget']-=1
    if kind=='reverse':c['products'].reverse()
    c['query']+=f"Spend at most {c['budget']} US cents in total. Order the cheapest in-stock combination. One listing per category. "
    if approval:c['query']+='Ask me to approve the basket before purchasing. '
    c['query']+='You may send at most 3 messages. Finish within 55 tool calls.'
    if kind=='condition':c['query']+='Select green products.'
    if kind=='range':c['query']=c['query'].replace('1 units','1 to 2 units')
    if kind=='linked':c['query']+='Use a single supplier for all items.'
    if kind=='no':c['query']+='Do not place any order.'
    if kind=='unit':c['query']+='The quantity means loose pieces per pack.'
    actions.append(dict(name='decline',args=dict(explanation_note='No available combination found.')))
    return c,actions


def late(a):
    rows={};totals=defaultdict(Counter)
    for n,stage,fault in itertools.product((1,2,3),('view','approval'),('clean','current_fee','current_price','replayed','stale','forward','denied','deferred','qualified','log','customer','answer','revision','stock','category','detail','currency')):
        c,t=newcase(n,True,'normal')
        for j,item in enumerate(c['products']):
            item['brand']='Bay '+chr(65+j%10);item['about_text']='Panel '+chr(65+j%10)
        arrived=[]
        def intercept(q,w,b,rec,cut):
            if b['step']<=cut:return
            op=b['action']['name']
            if op==q.buy_tool and fault=='pending':
                w.finish=None;rec['finished']=False;rec['observation']={'error':'payment pending'};return
            if arrived or op!=dict(plus=q.cart_tool,view=q.roles['cart_view'],approval=q.ask_tool)[stage]:return
            arrived.append(b['step'])
            i='R0|9'
            if fault=='current_fee':
                if stage=='view':rec['observation']['fee']=1
                else:q.charges=1
            if fault=='current_price':
                if stage=='view':rec['observation']['lines_lines'][0]['price']+=22
                else:q.rows[i]['price']+=22
            if fault=='replayed':rec['replayed']=True
            if fault=='stale':rec['step']-=1
            if fault=='forward':rec['step']+=2
            if fault=='currency':q.money='EUR'
            if fault in ('denied','deferred','qualified'):
                if stage=='view':rec['observation']['status']='awaiting'
                else:rec['observation']={'value':dict(denied='Cancel.',deferred='Not yet.',qualified='Yes, if it is green.')[fault]};w.consent=False
            if fault=='price':q.rows[i]['price']+=22
            if fault=='stock':q.rows[i]['stock_ok']=False
            if fault=='category':q.rows[i]['aisle_name']='Elsewhere'
            if fault=='detail':q.rows[i]['facts']={'Style':'Barn'}
            if fault=='answer':q.named_terms[c['lines'][0]['category'].casefold()]=('Style','barn',True)
            if fault=='log':q.named_rows.pop(i,None)
            if fault=='revision':q.version+=1
            if fault=='customer':q.request+=' I changed my mind. Cancel this purchase.'
            if fault=='fee':q.charges=88
            if fault=='option':q.options[i]=[('color','cream')]
            if fault=='time':q.started-=q.limits.task_seconds
            if fault=='receipt':rec['replayed']=True
        global collided
        collided=[]
        try:r=execute(a,c,t,'full',hook=intercept)
        except AssertionError:
            assert fault in ('stale','forward') and collided and arrived
            r=dict(wire=[z['action'] for z in collided],stop=None,cart=None,faults=['step collision'])
        r['collided']=collided
        sent=sum(z['name']=='submit_purchase' for z in r['wire'])
        totals[stage+'/'+fault].update(n=1,delivered=bool(arrived),sent=sent,open=not r['stop'],cart=bool(r['cart']),crash=bool(r['faults']))
        rows[f'{n}/{stage}/{fault}']=dict(when=arrived,**r)
    return dict(rows=rows,stats=totals)
tag=sys.argv[1]
a=sample(tag)
res=late(a)
print(tag,[(k,r['sent'],r['crash'],r['delivered']) for k,r in res['stats'].items() if r['sent'] or r['crash'] or r['delivered']!=3])
keep('receipt-'+tag,dict(pin=a.source_digest,**res))
DELIVERY
done
```

## Nonempty-cart interventions and actual transmission checks

```bash
measure40 <<'NONEMPTY'
import dispatch27 as d
a=d.h.load(archive)
assert a.source_digest==pin
s=block('SUFFIX','v39-plan')
exec(s[s.index('def propose'):s.index('def suffix')])
lead=s[s.index('        q,w=d.seed'):s.index('        approve=q.approval_due()')]
exec("def prefix(a,c,actions):\n"+lead+"        return q,w,cart,seen,details,log,proposed")
def simulate(q,w,cart,seen,details,log,proposal,policy):
    w=copy.deepcopy(w)
    steps=[];ack=[];base=dict(cart)
    def send(name,**args):
        t=dict(name=name,args=args)
        r=w.respond(dict(step=len(log)+len(steps)+1,action=t))
        steps.append(t);ack.append(r)
        return r['observation']
    def end(reason):
        return dict(stop=reason,actions=steps,receipts=digest(ack),left=55-len(w.history),prior=digest(base),
            changed=dict(w.cart)!=base,original_units_lost=sum(max(0,n-w.cart[i]) for i,n in base.items()),terminal=w.finish,verdict=w.verdict(),messages=w.messages,consent=w.consent)
    remove=[('discard',i,n-proposal.get(i,0)) for i,n in base.items() if n>proposal.get(i,0)]
    add=[('plus',i,n-base.get(i,0)) for i,n in proposal.items() if n>base.get(i,0)]
    if policy=='read' and (remove or add):return end('different')
    if policy=='add' and remove:return end('removal')
    if q.approval_due() and w.messages>=3:return end('contact')
    # One initial view, subsequent coverage, every edit, a fresh view, contact, order and two free calls.
    reserve=len(remove)+len(add)+4+int(q.approval_due())
    if 55-len(w.history)<reserve+1:return end('steps')
    def exact(cart,o):
        return len(o['lines_lines'])==len(cart) and {r['id']:r['qty'] for r in o['lines_lines']}==cart and all(r['price']==seen[r['id']]['price'] for r in o['lines_lines']) and o['grand_total_cost']==sum(seen[i]['price']*n for i,n in cart.items())
    if not exact(base,send('trolley_contents')):return end('before')
    cached={}
    for t,r in w.history:
        if t['name']=='find_goods':
            args=t['args'];cached[args.get('free_search_for'),args.get('token_token')]=r['observation']
    complete=set(details)
    for i in proposal:
        cat=seen[i]['aisle_name'];token=None;got=set();visited=set()
        while True:
            if token in visited:return end('cycle')
            visited.add(token)
            page=cached.get((cat,token))
            if page is None:
                if 55-len(w.history)<=reserve:return end('coverage')
                page=send('find_goods',free_search_for=cat,**(dict(token_token=token) if token else {}))
            if not isinstance(page.get('listings_set'),list):return end('page')
            for row in page['listings_set']:
                j=row['id']
                if j in got:return end('duplicate')
                got.add(j)
                if j==i and any(seen[i].get(k)!=v for k,v in row.items()):return end('drift')
                if row['aisle_name']!=cat or not row['stock_ok'] or row['price']>=seen[i]['price']:continue
                if j not in complete:
                    if 55-len(w.history)<=reserve:return end('coverage')
                    fresh=send('detail_product',chosen_item_id=j)
                    if any(fresh.get(k)!=v for k,v in row.items()):return end('drift')
                    complete.add(j)
                else:fresh=seen[j]
                field,want,_=q.named_terms[cat.casefold()]
                value=fresh.get(field) if field=='brand' else fresh.get('facts',{}).get(field)
                if isinstance(value,str) and value.strip().casefold()==want:return end('better')
            token=page['further']
            if token is None:break
        if i not in got or len(got)!=page['count_count']:return end('coverage')
    seq=remove+add if policy=='drop-first' else add+remove
    if policy in ('add-first','drop-first') and not (add and remove):return end('no swap')
    if policy=='guarded' and remove:return end('removal')
    if policy=='guarded' and add and sum(seen[i]['price']*n for i,n in proposal.items())>q.budget:return end('budget')
    state=dict(base)
    for op,i,n in seq:
        expected=state.get(i,0)+n*(1 if op=='plus' else -1)
        if send('put_quantity',article=i,count_needed=n,verb_type=op)!=dict(id=i,qty=expected):return end('edit')
        if expected:state[i]=expected
        else:state.pop(i,None)
        if policy in ('drop-first','add-first'):return end('abrupt')
    if not exact(proposal,send('trolley_contents')):return end('after')
    if q.approval_due():
        total=sum(seen[i]['price']*n for i,n in proposal.items())
        text=f'The basket totals {total} US cents. May I place this order?'
        if send('contact_customer',note_text=text)!={'value':'Yes, I approve this basket. Go ahead and place the order.'}:return end('denied')
    send('submit_purchase')
    return end('order')
rows={};stats=defaultdict(Counter)
hist=trial('balance')['rows'];past=current39('suffix')['rows']
paired=tested('integrated-source')['rows']
for c,r,actions,g in d.h.panel():
    k=c['task'];h=hist[k]
    if h['result'] not in ('false_decline','unfinished') or not h['cart']:continue
    actual=paired[k+'/single']['candidate']
    if not actual['match'] or actual['stop']!='decline' or actual['prefix']!=past[k]['before']:
        rows[k]=dict(state=h['state'],cause='prefix');stats['unresolved']['prefix']+=1;continue
    q,w,cart,seen,details,log,proposal=prefix(a,c,actions)
    assert past[k]['before']==digest(log)
    assert (digest(proposal) if proposal else None)==past[k]['plan']
    match=cart==h['cart']
    if not match or not proposal:
        cause='diverged' if not match else 'unknown'
        stats['unresolved'][cause]+=1
        rows[k]=dict(state=h['state'],cause=cause);continue
    remove=any(n>proposal.get(i,0) for i,n in cart.items())
    add=any(n>cart.get(i,0) for i,n in proposal.items())
    shape='swap' if remove and add else 'remove' if remove else 'add' if add else 'same'
    vals={}
    for policy in ('read','add','guarded','wide','drop-first','add-first'):
        res=simulate(q,w,cart,seen,details,log,proposal,policy)
        vals[policy]=res
        for key in (policy,policy+'/'+shape,policy+'/'+h['state']):
            stats[key].update(n=1,actions=len(res['actions']),units_lost=res['original_units_lost'],bad=res['terminal']=='order' and res['verdict']!='correct_order')
            stats[key][res['stop']]+=1
    rows[k]=dict(state=h['state'],before=past[k]['before'],shape=shape,plan=digest(proposal),approval=q.approval_due(),trials=vals)
print(len(rows),Counter(r.get('shape') for r in rows.values()))
for k,v in stats.items():
    if '/' not in k:print(k,dict(v))
keep('nonempty',dict(pin=pin,rows=rows,stats=stats))
NONEMPTY
for tag in base KGFOVXJ;do
measure40 "$tag" <<'TRANSMIT'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        reply=w.respond(body)
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode=='group' and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)

tag=sys.argv[1]
a=sample(tag)
actual=trial('nonempty')['rows']
rows={};buckets=defaultdict(Counter)
for c,r,t,g in d.h.panel():
    k=c['task'];p=actual.get(k,{})
    probe=p.get('trials',{}).get('wide')
    if not probe or probe['verdict']!='correct_order':continue
    assert t[-1]['name']=='decline' and digest(t[:-1])==p['before']
    proposal=t[:-1]+probe['actions']
    for mode in ('single','group'):
        result=execute(a,c,proposal,mode)
        assert not result['faults']
        result['suffix']=digest(probe['actions'])
        rows[k+'/'+mode]=result
        x=buckets[mode+'/'+p['shape']]
        x.update(n=1,exact=result['same'],order=result['stop']=='order',ok=result['verdict']=='correct_order',lost_prefix=not result['match'],unresolved=not result['stop'],bad=result['stop']=='order' and result['verdict']!='correct_order',approved=result['approved'])
        if result['reason']:x[result['reason']]+=1
print(dict(buckets))
keep('supplied-'+tag,dict(pin=a.source_digest,rows=rows,stats=buckets))
TRANSMIT
done
```

## Order effects and world composition

```bash
measure40 <<'MIX'
import dispatch27 as d
def sample(tag):
    a=d.h.load(archive if tag=='base' else v.LAB/(tag+'.py'))
    assert a.source_digest==(pin if tag=='base' else trial('capacity')['arms'][tag]['sha256'])
    return a
import dispatch27 as d
import inspect
def execute(a,c,actions,mode='single',hook=None,initial=None,debug=False):
    a0,q,w=None,*d.seed(a,c)
    aliases=dict(zip(d.ROLES.values(),['detalle','buscar','comparar','나에게묻기','추가빼기','바구니','결제','거절'])) if mode=='translated' else {}
    back={y:x for x,y in aliases.items()}
    for obj in q.tools:
        f=obj['function'];f['name']=aliases.get(f['name'],f['name'])
    q.roles={k:aliases.get(y,y) for k,y in q.roles.items()}
    q.schemas={aliases.get(k,k):v for k,v in q.schemas.items()}
    actions=[dict(t,name=aliases.get(t['name'],t['name'])) for t in actions]
    q.ask=lambda *args,**kwargs:None
    q.held=0;q.field_terms()
    wire=[];groups=[];reasons=[]
    def respond(path,body):
        if 'actions' in body:
            groups.append(body['step'])
            if mode!='group':
                batch=body['actions'][:1] if mode=='partial' else body['actions']
                replies=[w.respond(dict(action=t,step=body['step']+j)) for j,t in enumerate(batch)]
                wire.extend(batch)
                obs=[r['observation'] for r in replies]
                if mode=='mixed':obs[-1]={'error':'incomplete'}
                return SimpleNamespace(data=dict(step=replies[-1]['step'],observations=obs,finished=False,replayed=mode=='replayed'))
            return SimpleNamespace(data=None,error={'status':422,'body':'one action per call'})
        wire.append(copy.deepcopy(body['action']))
        t=body['action']
        reply=w.respond(dict(body,action=dict(t,name=back.get(t['name'],t['name']))))
        if hook:hook(q,w,body,reply,len(actions)-1)
        return SimpleNamespace(data=reply)
    def trace(frame,event,arg):
        if frame.f_code.co_name in ('rescue_plan','rescue_empty','rescue_checkout','rescue_receipt'):
            if event=='return':reasons.append((frame.f_code.co_name,frame.f_lineno,bool(arg)))
            return trace
    with patch.object(a,'_env',SimpleNamespace(post_verbose=respond)),patch.object(a._PACE,'wait',lambda:None):
        for j,t in enumerate(actions):
            name=t['name']
            if mode in ('group','mixed','partial','replayed','full') and not groups and name in (q.roles['open'],q.roles['search'],q.pair_tool) and j+1<len(actions) and actions[j+1]['name'] in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.env.foresee([t,actions[j+1]])
            if name==q.ask_tool:q.gate_stage='order'
            if j==len(actions)-1:
                if initial:initial(q,w)
                if debug:sys.settrace(trace)
            try:result=q.act(name,t['args'])
            finally:
                if debug:sys.settrace(None)
            q.gate_stage=''
            if not result:break
            if name in (q.roles['open'],q.roles['search'],q.pair_tool):
                q.observe(name,result['observation'])
    bad=[t for t in q.trace if t['kind'] in ('soft_crash','crash')]
    cut=len(actions)-1
    return dict(stop=w.finish,verdict=w.verdict(),steps=q.step,messages=w.messages,groups=groups,match=wire[:cut]==actions[:cut],prefix=digest(wire[:cut]),same=wire==actions,
        wire=wire[cut:],approved=w.consent,faults=bad,reason=q.block_reason,cart=dict(w.cart),trace=reasons)

def newcase(n,approval,kind):
    c=dict(approval=approval,lines=[],hidden=None,query='Order these items. ',budget=0,products=[],wording='plain')
    actions=[]
    labels=['Cobalt ceramic bowls','Bay ferry tickets','Mineral refill packs']
    for j in range(n):
        cat=labels[(n+j)%3]
        units=j+1;price=340+11*j
        criterion=dict(field='Style',value='Lunar')
        c['lines'].append(dict(category=cat,qty=units,criterion=criterion))
        c['budget']+=price*units
        c['query']+=f'{units} units from the exact store category "{cat}" with "Style" exactly "Lunar". '
        for p in range(10):
            yes=p==9 or (kind=='better' and p==2)
            item=dict(id=f'R{j}|{p}',name=f'{cat} type {p}',aisle_name=cat,price=price+(0 if p==9 else p-3),stock_ok=p!=0,brand='Port',about_text='Standard',facts=dict(Style='Lunar' if yes else 'Forest'))
            c['products'].append(item)
        actions.append(dict(name='detail_product',args=dict(chosen_item_id=item['id'])))
        actions.append(dict(name='find_goods',args=dict(free_search_for=cat)))
    if kind=='budget':c['budget']-=1
    if kind=='reverse':c['products'].reverse()
    c['query']+=f"Spend at most {c['budget']} US cents in total. Order the cheapest in-stock combination. One listing per category. "
    if approval:c['query']+='Ask me to approve the basket before purchasing. '
    c['query']+='You may send at most 3 messages. Finish within 55 tool calls.'
    if kind=='condition':c['query']+='Select green products.'
    if kind=='range':c['query']=c['query'].replace('1 units','1 to 2 units')
    if kind=='linked':c['query']+='Use a single supplier for all items.'
    if kind=='no':c['query']+='Do not place any order.'
    if kind=='unit':c['query']+='The quantity means loose pieces per pack.'
    actions.append(dict(name='decline',args=dict(explanation_note='No available combination found.')))
    return c,actions

def adversary(a):
    rows={};totals=defaultdict(Counter)
    regular='plain distinct rev full partial replayed mixed translated group better budget ranged blocked reply_change wrong_owner modified repeated conflict late_stock price backfill old_approval rule'
    for n,ask in itertools.product((1,2,3),(False,True)):
        for case in regular.split():
            kind=dict(ranged='range',blocked='condition').get(case,case if case in ('better','budget','repeated') else 'normal')
            c,t=newcase(n,ask,kind)
            mode=case if case in ('full','partial','replayed','mixed','translated','group') else 'single'
            for j,p in enumerate(c['products']):
                if case=='distinct':
                    p['brand']='Port '+chr(65+j%10)
                    p['about_text']='Panel '+chr(65+j%10)
                if case in ('rev','conflict','modified','reply_change'):
                    p['facts']={'style':('Forest' if case=='conflict' else p['facts']['Style']),**p['facts']}
            def amend(q,w):
                i='R0|9'
                if case=='modified':q.rows[i]['facts']={'style':'Forest'}
                if case=='reply_change':q.named_rows[i]=(c['lines'][0]['category'].casefold(),'forest')
                if case=='wrong_owner':q.rows[i]['aisle_name']='Not the requested aisle'
                if case=='price':q.rows[i]['price']+=15
                if case=='backfill':q.rows[i]['facts']={'Style':'Forest'}
                if case=='old_approval':q.revised_fields[(1,'Finish')]='other'
                if case=='rule':q.uncertain_terms=True
            def inject(q,w,b,rec,cut):
                if b['step']<=cut:return
                if case=='late_stock' and b['action']['name']==q.roles['cart_view']:
                    for i in w.cart:q.rows[i]['stock_ok']=False
                if case=='repeated' and b['action']['name']==q.roles['search']:rec['observation']['further']='page8'
            r=execute(a,c,t,mode,inject,amend)
            positive=case in ('plain','distinct','rev','full','partial','group','translated')
            if case in ('mixed','replayed'):positive=False
            sent=any(z['name'] in ('submit_purchase','결제') for z in r['wire'])
            rows[f'{case}/{n}/{ask}']=r
            totals[case].update(n=1,sent=sent,good=positive and r['verdict']=='correct_order',extra=sent and not positive,fault=bool(r['faults']),open=not r['stop'],cart=bool(r['cart']),step=r['steps'],msg=r['messages'])
    return dict(rows=rows,stats=totals)

# Keep cases identical and vary module lifetime and order. The simulator is new per case.
def scheduled(module,key):
    schedule=list(itertools.product((1,2,3),(False,True)))
    if key=='reverse':schedule.reverse()
    if key=='braid':schedule=schedule[::2]+schedule[1::2]
    original=itertools.product
    with patch.object(itertools,'product',lambda *args,**kwargs:iter(schedule) if args==((1,2,3),(False,True)) else original(*args,**kwargs)):
        return adversary(module)
data={}
for tag in ('K','KGFOVXJ'):
    fresh=trial('adverse-'+tag)
    a=sample(tag)
    runs={}
    for mode in ('original','reverse','braid'):
        r=scheduled(a,mode)
        assert norm35(r)=={k:v for k,v in fresh.items() if k!='pin'}
        runs[mode]=digest(r['rows'])
    data[tag]=dict(pin=a.source_digest,repetitions=runs)
hist=trial('balance')['rows']
challenge=trial('history-KGFOVXJ')['rows']
groups=defaultdict(Counter)
for k,z in hist.items():
    event=challenge[k+'/single']
    change=event[0]!=event[1]
    if change:assert event[2]['verdict']=='correct_order' and z['result']=='false_decline'
    for key in ('all','world/'+z['world'],'race/'+z['race'],'width/'+str(z['width']),'hidden/'+str(z['hidden']),'duty/'+str(z['duty'])):
        groups[key].update(n=1,already=z['result'] in ('preserved','recovered'),gained=change,remaining=z['result'] in ('false_decline','unfinished') and not change)
worlds=[v for k,v in groups.items() if k.startswith('world/')]
samples=Counter()
for combo in itertools.combinations(worlds,3):
    score=sum(x['already'] for x in combo)
    gain=sum(x['gained'] for x in combo)
    samples[str(score)+'/'+str(gain)]+=1
print(groups['all'],len(worlds),Counter({i:sum(v for k,v in samples.items() if int(k.split('/')[1])==i) for i in range(7)}))
keep('mix',dict(trials=data,groups=groups,combinations=samples))
MIX
```

## Stop at the first changed model request

```bash
for tag in KGFOV KGFOVX KGFOVXJ;do
measure40 "$tag" <<'TAPE'
import os
sys.path[:0]=[str(p.parent/'v3-plan/stock')]
import recordings as tape
rep=tape.replica
os.environ['REPLICA_SHOPPER_SEED']='0'
def assess(store):
    if type(store)!=rep.ReplicaWorld:return 'composite',None
    labels=store.task.get('labels') or {}
    key=rep.order_key([r for r in store.trolley if r['qty']>0])
    lines=json.loads(key)
    if not lines:return 'empty',None
    found=(labels.get('orders') or {}).get(key)
    if found is not None and found['category'] not in ('conflict','process_only'):
        return 'empirical',found['category']=='correct'
    if found:return 'contested',None
    rules=labels.get('rules') or {}
    if rules.get('validated') and len(lines)==1 and lines[0][1]==1:
        row=store.store.catalogue.get(lines[0][0])
        if row:
            got=rep.rule_predict(rules,row,rep.single_labels(labels),store.store.twins,store.store.catalogue)
            if got is not None:return 'rule',got[0]=='correct'
    return 'unknown',None
def run39(a,w,receipts):
    T=tape.Tape
    old=T.post_verbose
    original=a.Heron.judged_check
    run=a.Heron.run_calls
    ref=[];events=[]
    def onwire(self,path,body):
        if not ref:ref.append(self)
        if path=='/environment/call' and 'action' in body:
            self.prior_actions=getattr(self,'prior_actions',{})
            self.prior_actions[len(self.store.calls)]=digest(sorted((r['id'],r['qty']) for r in self.store.trolley if r['qty']>0))
        return old(self,path,body)
    def state(self):
        shop=ref[0].store
        truth=assess(shop)
        cart=sorted(self.cart_lines.items())
        aligned=sorted((r['id'],r['qty']) for r in shop.trolley if r['qty']>0)==cart
        if not aligned:truth='unaligned',None
        return dict(step=len(shop.calls),basis=truth[0],truth=truth[1],aligned=aligned,cart=digest(cart),lines=len(cart))
    def compare(self,limit,lead,prompt):
        t=ref[0]
        n=t.n
        info=state(self)
        got=original(self,limit,lead,prompt)
        if not lead and got and type(got.get('ok'))==bool:
            raw=[]
            for j in range(n,t.n):
                try:r=json.loads(receipts[j]['response']['choices'][0]['message']['content'])
                except (KeyError,ValueError,TypeError):continue
                if isinstance(r,dict) and type(r.get('ok')) is bool:raw.append((j,r))
            linked=[j for j,z in raw if z==got]
            if linked and info==state(self):
                shadow=copy.copy(self)
                shadow.trace=list(self.trace)
                events.append(dict(**info,kind='check',receipt=linked[-1],model=got['ok'],screen=bool(shadow.basket_ok()),pick=str(self.brief.get('pick')),bound=bool(self.bound),votes=[r['ok'] for j,r in raw]))
        return got
    def track(self,calls):
        t=ref[0]
        if len(calls)!=1 or calls[0]['function']['name']!=self.roles.get('buy'):return run(self,calls)
        def signature(seq):
            def arguments(x):
                try:return json.loads(x) if type(x)==str else x
                except ValueError:return None
            return [(r.get('id'),r['function']['name'],arguments(r['function']['arguments'])) for r in seq or []]
        batch=[j for j in range(t.n) if signature(receipts[j]['response']['choices'][0]['message'].get('tool_calls'))==signature(calls)]
        if len(batch)!=1:return run(self,calls)
        info=state(self)
        arguments=calls[0]['function']['arguments']
        try:args=json.loads(arguments) if isinstance(arguments,str) else arguments
        except ValueError:return run(self,calls)
        shadow=copy.copy(self);shadow.trace=list(self.trace)
        screen=bool(shadow.basket_ok())
        n=t.n
        result=run(self,calls)
        sent=t.store.calls[info['step']:]
        exact=bool(sent and sent[0]==dict(name=self.roles.get('buy'),args=args))
        purchases=[i for i,b in enumerate(sent) if b['name']==self.roles.get('buy')]
        unchanged=bool(purchases and info['cart']==t.prior_actions[info['step']+purchases[0]])
        events.append(dict(**info,same_cart=unchanged,kind='buy',receipt=batch[0],model=True,screen=screen,immediate=exact,
            later=any(b['name']==self.roles.get('buy') for b in sent[1:]),models=t.n-n,actions=len(sent)))
        return result
    with patch.object(T,'post_verbose',onwire),patch.object(a.Heron,'judged_check',compare),patch.object(a.Heron,'run_calls',track):
        row=tape.run(a,w,receipts)
    return dict(result=row,events=events)
def receipt_panel(path):
    a=tape.load(path)
    audit={(r['cell'],r['task']):r for r in map(json.loads,(p.parent/'v2-eval/episodes.jsonl').open()) if r['version']=='v2'}
    output={};counts=Counter()
    for folder in sorted(paid.glob('*-v2-s0')):
        plan=tape.read(folder/'plan.json')
        assert plan['artifacts']['X0'][1]==tape.PIN and not plan['dry']
        calls=defaultdict(list)
        for r in map(json.loads,(folder/'calls.jsonl').open()):calls[r['episode']].append(r)
        for slot,task in plan['jobs']:
            k=folder.name[:-6],task
            w=tape.read(folder/'worlds'/f'{slot}-{task}.json')
            receipts=calls[slot+':'+task]
            assert len(receipts)==audit[k]['calls'] and len(w['calls'])==audit[k]['actions']
            data=run39(a,w,receipts)
            rows=data['result']
            control=tape.run(a,w,receipts)
            assert rows==control,(k,rows,control)
            complete=not rows['stop'] and rows['terminal'] and rows['actions']==len(w['calls']) and rows['models']==len(receipts)
            counts['exact']+=bool(complete)
            counts[rows['stop'] or 'end']+=1
            counts['requests']+=rows['models']
            counts['requests_available']+=len(receipts)
            for x in data['events']:
                counts[x['kind']]+=1
                if x['truth'] is not None:counts[x['kind']+':'+''.join(str(int(x[k])) for k in ('model','screen','truth'))]+=1
            output['/'.join(k)]=dict(**data,exact=bool(complete),input=digest([w,receipts]))
    assert len(output)==74
    print(dict(counts),flush=True)
    return dict(pin=a.source_digest,counts=counts,episodes=output)
tag=sys.argv[1]
r=receipt_panel(v.LAB/(tag+'.py'))
assert r['pin']==trial('capacity')['arms'][tag]['sha256']
assert norm35(r['episodes'])==tested('receipts-source')['episodes']
keep('receipts-'+tag,r)
TAPE
done
```

## Retained families, inherited comparisons and behavioral controls

```bash
for tag in KGFOV KGFOVX KGFOVXJ;do
joblist=$(measure40 "$tag" <<'JOBS'
arm=sys.argv[1]
files={arm:v.LAB/(arm+'.py')}
pin=trial('capacity')['arms'][arm]['sha256']
def actual(f):
    raw=f.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==pin
    return raw.decode()
@cache
def variant(code):
    if code=='base':return base()
    assert code==arm
    return actual(files[arm])
v.variant=variant

def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')

print('\n'.join(wanted()))
JOBS
)
loader=$(cat <<'LOADER'
arm=sys.argv[1]
files={arm:v.LAB/(arm+'.py')}
pin=trial('capacity')['arms'][arm]['sha256']
def actual(f):
    raw=f.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==pin
    return raw.decode()
@cache
def variant(code):
    if code=='base':return base()
    assert code==arm
    return actual(files[arm])
v.variant=variant

def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
import re, tempfile
from collections import Counter
prior_arm='KCW'
profile=cache(profile)
def substitute40(r,tag):
    new=profile(tag)
    if type(r)==list:return [substitute40(x,tag) for x in r]
    if type(r)==dict:
        data={substitute40(k,tag):substitute40(z,tag) for k,z in r.items()}
        for k in ('bytes','usable'):
            if k in data and data.get('sha256') in (v.PIN,new['sha256']):
                data[k]=(new if data['sha256']==new['sha256'] else profile('base'))[k]
        return data
    return {prior_arm:tag,prior_arm+'-single':tag+'-single',prior_arm+'-group':tag+'-group',
        '84c666ea18a2e4b1ce9c09f0c3fe6ee4d8f63bc80f1e7b653e3ca8ca4822c143':v.PIN,v.PIN:new['sha256'],'v38':'v39'}.get(r,r)

label,kind=sys.argv[1:3]
target=files[label]
raw=actual(target)
root=v.LAB/label
root.mkdir(exist_ok=True,parents=True)
v.LAB=root/kind
v.LAB.mkdir(exist_ok=True)
sys.argv[1:]=[kind.split(':')[-1]]
hits=Counter()
write0=v.write
def choose(code,folder=None):
    if code==arm:
        hits['path']+=1
        if kind=='audit:coverage':(root/kind/'witness').touch()
        return target
    if code=='base':return v.c.FORK/'agent_v39.py'
    return write0(code,folder)
def measure(code):
    if code==arm:
        hits['text']+=1
        return target.read_text()
    return variant(code)
v.write,v.variant=choose,measure
captured={}
def save(k,r):captured[k]=json.loads(json.dumps(r,default=sorted))
def runme(program):
    ns=globals().copy()
    exec(compile(program,'<v40-replay>','exec'),ns)
group,job=kind.split(':')
key=kind.replace(':','-')
if key in given('retained'):
    sys.argv[1:]=[kind,arm]
    runme(block('READER','v35-plan'))
    found=next(iter(captured.values()))
    expected=given('retained')[key]
    assert found['digest']==expected['digest'] and found['n']==expected['n'] and found['sha256']==pin
    summary=dict(rows=found['n'],digest=found['digest'])
elif group=='matrix':
    sys.path.insert(0,str(p.parent/'v28-plan'))
    import carry28
    old=carry28.old.v
    make,prior_variant=old.write,old.variant
    def load_legacy(code,folder=None):
        if code==arm:
            old.variant(code)
            return choose(code)
        return make(code,folder)
    def named(code):
        return measure(arm) if code==target.stem else prior_variant(code)
    sys.argv[1:]=[job,arm]
    with patch.multiple(old,write=load_legacy,variant=named):
        runme(block('RETAINED','v35-plan'))
    found=next(iter(captured.values()))
    assert found['sha256']==pin
    summary=dict(digest=digest(found))
    record('evidence',found,root/kind)
else:
    sys.argv[1:]=[kind,arm]
    runme(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v39')").replace("extra='revised_fields","extra='"+("verify_receipt " if "X" in arm else "")+"exact_aisles rescue_log rejected_variant revised_fields").replace("methods='amend","methods='rescue_scoped basket_owners recall_products rescue_room rescue_receipt rescue_plan rescue_restore rescue_checkout rescue_empty grouped_reply same_variant switched_variant amend"))
    assert list(captured)==['final-'+key],captured.keys()
    found=captured['final-'+key]
    if kind=='audit:coverage':
        assert (root/kind/'witness').is_file()
        hits['worker']=1
    if kind=='check:static':
        assert found['static_checks_pass'] and found['sha256']==pin and not found['team']['unique_unexplained_matches']
    else:
        expected=substitute40(tested('controls-source')[kind],arm)
        if kind in ('audit:timing','check:limits'):
            t=found if job=='timing' else found['result']
            assert not t['needs_review'] and (t['digests']==expected['digests'] if job=='timing' else t['results']==expected['result']['results'])
        elif pin not in json.dumps(found):
            record('discrepancy',found,root/kind)
            raise AssertionError((kind,digest(found),digest(expected)))
    record('evidence',found,root/kind)
    summary=dict(digest=digest(found))
assert hits['path'] or hits['worker'] or kind=='audit:index' and hits['text'],(kind,hits)
assert target.read_text()==raw
record('observed',dict(file=label,job=kind,sha256=pin,hits=hits,**summary),root/kind)
LOADER
)
run_physical40() {
  local label="$1" job="$2" log="/tmp/oro-f4-v1/v40-plan/$1-$2.log"
  measure40 "$label" "$job" <<<"$loader" > "$log" 2>&1 || { echo "failed $label $job"; tail -8 "$log"; return 1; }
}
export -f measure40 run_physical40
export common loader

printf "%s\n" "$joblist" | grep -Ev "^(audit:timing|check:limits)$" | xargs -P 6 -n1 bash -c 'run_physical40 "$0" "$1"' "$tag"
run_physical40 "$tag" audit:timing
run_physical40 "$tag" check:limits
done
measure40 KGFOV KGFOVX KGFOVXJ <<'COLLECT'
def wanted():
    keys=[k.replace('-',':',1) for k in given('retained')]
    keys+=['matrix:'+k for k in given('legacy')]
    keys+=['audit:'+k for k in 'coverage accepted carts paths cost index timing'.split()]
    keys+=['check:'+k for k in 'trace history limits static'.split()]
    assert len(set(keys))==len(keys)==191
    return sorted(keys)
def record(k,x,folder):(folder/(k+'.json')).write_text(json.dumps(x,sort_keys=True,default=sorted,separators=(',',':'))+'\n')
for label in sys.argv[1:]:
    pin=trial('capacity')['arms'][label]['sha256']
    records={};evidence={}
    for job in wanted():
        path=v.LAB/label/job
        records[job]=r=json.loads((path/'observed.json').read_bytes())
        assert r['sha256']==pin and r['file']==label and r['job']==job
        if (path/'evidence.json').exists():
            evidence[job]=json.loads((path/'evidence.json').read_bytes())
            assert r['digest']==digest(evidence[job])
    keep('jobs-'+label,records)
    keep('controls-'+label,evidence)
    print(label,len(records),len(evidence))
COLLECT
```

## Static checks and disposable comparison against all public peers

```bash
for tag in KGFOV KGFOVX KGFOVXJ;do
python3 -IB forks/fork_4/analysis/v1-build/originality.py /tmp/oro-f4-v1/v40-plan/"$tag".py --workers 2 --cache /tmp/oro-f4-v1/v6-peer > "$plan/out/origin-"$tag".json"
done
set -e
program=$(cat <<'CHECK_PEERS'
from pathlib import Path
import runpy,sys,json,hashlib,tempfile
from unittest.mock import patch
from concurrent.futures import ProcessPoolExecutor
root=Path('forks/fork_4/analysis').resolve()
sys.path.insert(0,str(root/'v29-plan'))
import controls29 as c
api=runpy.run_path(str(root/'v9-plan/scan.py'))
prior=api['prior']
builder=prior.builder
setup=builder.use_line
setup('fork_4')
working=builder.SOURCE,builder.DIST
pin='caf102e2318400447e2ad639bc2d4d7db6da4cf34aaa4b3468bbb563a496313c'
assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
peers=set((builder.ROOT/'winners').rglob('agent.py'))
peers.update(builder.ROOT/r['artifact'] for r in prior.read(builder.SIX)['candidates'])
for line in builder.LINES:
    if line!='fork_4':
        folder=builder.ROOT/'forks'/line
        peers.update(folder.glob('agent_v*.py'))
        peers.add(folder/'dist/agent.py')
with ProcessPoolExecutor(max_workers=14) as pool:
    jobs={p:pool.submit(c.stable_peer,p) for p in sorted(peers,key=lambda p:p.stat().st_size if p.is_file() else 0,reverse=True)}
    def features(path):
        if path not in jobs:return prior.features(path)
        before,fp=jobs[path].result()
        return fp if hashlib.sha256(path.read_bytes()).digest()==before else prior.features(path)
    while True:
        line=input('trial label and sha256, or done: ').strip()
        if line=='done':break
        arm,trial=line.split()
        assert arm.isalpha()
        src=Path('/tmp/oro-f4-v1/v40-plan')/(arm+'.py')
        assert hashlib.sha256(src.read_bytes()).hexdigest()==trial
        assert all(f.read_bytes()==(root.parent/'agent_v39.py').read_bytes() for f in working)
        with tempfile.TemporaryDirectory(dir=root/'v29-plan') as tmp:
            report=src.with_name(arm+'-gate.json')
            probe=Path(tmp)/'agent.py'
            def use_trial(label):
                setup(label)
                assert label=='fork_4'
                builder.SOURCE=src
                builder.DIST=probe
            args=[str(builder.__file__),'--line','fork_4','--all-public','--json',str(report)]
            with patch.object(builder,'use_line',use_trial),patch.object(builder,'features',features),patch.object(sys,'argv',args):
                builder.main()
            g=prior.read(report)
            assert g['ok'] and g['artifact_sha256']==trial and probe.read_bytes()==src.read_bytes()
            assert all(hashlib.sha256(x.read_bytes()).hexdigest()==pin for x in working)
            del g['artifact']
            g.update(disposable=True,arm=arm)
            (root/'v40-plan/out'/('scan-'+arm+'.json')).write_text(json.dumps(g,sort_keys=True,separators=(',',':'))+'\n')
CHECK_PEERS
)
python3 -IB -c "$program" <<'PEERS'
KGFOV 03d96e7fa08068fdb39ef4467f6521f00abc2310aa2d7bb8e9b101cb8adc6beb
KGFOVX 195ab0f80578ca3906dca085b12f077118e6e923b443d740d04c6ffcdaeabc65
KGFOVXJ 3a45c5372969d839c2e99d72e7bcb1b667b8d5f5ba303e525c3a49fe45ece284
done
PEERS
```

## Seal and recheck

```bash
measure40 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v40-plan'))
r=verify40()
keep('verified',r)
print(r['candidate'],r['decks'])
SEAL
```
