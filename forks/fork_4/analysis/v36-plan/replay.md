# fork_4 v36 study · local reproduction

Run the first two Bash blocks together from private/oro at the frozen v35 source with this study present. They verify stored results without a service call. For a full rerun use the first block and blocks 3–14 in order in the same shell in a disposable checkout, with the historical inputs described in [the study](README.md) available locally. The complete rerun overwrites the study outputs. Use a clean disposable lab. Never append a newer response to a changed model request. This is an offline study. The only candidates above the size ceiling are loaded under the lab’s ineligible directory for ablation. They never enter a builder. The two peer scans use temporary paths and measure the current peer inventory. Timing values and peer counts can move. Require a zero exit status from every job and resolve any fixture issue before collecting.
## Definitions and source pins

```bash
set -euo pipefail
plan=forks/fork_4/analysis/v36-plan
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
v.BASE='efa64b945559316067e112cb2d933984f4e55943'
v.PIN='ad9fdaa6877e1e587d2d3b4a1b722a3ae32c7a13b38faca643a98fda3497a654'
v.LAB=Path('/tmp/oro-f4-v1/v36-plan')
v.LAB.mkdir(exist_ok=True,parents=True)
paid=Path('../../local-runs/fork4-v2-2026-12-17/paid').resolve()
def out(k,d='v31-plan'):
    src=p.parent/d/'out'/(k+'.json')
    if d=='v31-plan' and not src.exists() and k.startswith(('matrix-','chosen-matrix-')):
        return families()[k.split('matrix-',1)[1]]['selected' if k.startswith('chosen-') else 'screening']
    return json.loads(src.read_bytes())
@cache
def families():return out('families')
work=p.parent/'v36-plan'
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
    raw=v.c.git(v.BASE,'agent_v35.py')
    assert __debug__ and hashlib.sha256(raw).hexdigest()==v.PIN
    assert all((v.c.FORK/f).read_bytes()==raw for f in ('agent.py','dist/agent.py','agent_v35.py'))
    return raw.decode()
v.base=base
edits=json.loads((work/'trials.json').read_text())
@cache
def variant(arm):
    s=base()
    if arm!='base':
        for a in arm:
            for old,new in edits[a]:s=v.swap(s,old,new)
    return s
v.variant=variant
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
COMMON
)
run36() {
    local ops
    ops=$(cat)
    python3 -IB -c "$common
$ops" "$@"
}
```

## Verify the checked-in evidence without regenerating results

```bash
run36 <<'VERIFY'
def by_form():
    from ast import literal_eval
    base_rows=results('shape-base')['rows']
    assert len(base_rows)==330
    def read_message(x):
        c=[u for u in x['wire'] if u['name']=='contact_customer']
        assert len(c)<=1 and not x['consent_after'] and not x['order']
        if not c:return ''
        arg=next(iter(c[0]['args'].values()))
        if isinstance(arg,list):arg=arg[0]
        if isinstance(arg,dict):arg=arg['body']
        return arg
    out={};totals={}
    for arm in ('base','K','N','KN','M','KM','NM','KNM'):
        record=results('shape-'+arm)
        rows=record['rows']
        assert rows.keys()==base_rows.keys()
        if arm.startswith('K'):assert record==results('shape-'+(arm[1:] or 'base'))
        total=Counter()
        for k,r in rows.items():
            b0=base_rows[k]
            form,reply,phrase,tail=literal_eval(k)
            got=read_message(r);old=read_message(b0)
            good=got in ('I cannot place the order.','No order')
            prior=old in ('I cannot place the order.','No order')
            assert r['prefix']==b0['prefix'] and r['prompts']==b0['prompts']
            assert r['messages']<=b0['messages'] and (not got or old)
            if 'M' in arm:assert not got or good
            if r['terminal']:
                assert r['terminal']=='decline' and got and not r['open'] and tail>=2
                assert reply==3 or ('N' in arm and reply==0 and phrase=='notify me' and r['reply'] is False)
            if b0['terminal'] and prior:assert r==b0
            if r['steps']>b0['steps']:assert not b0['terminal'] and r['terminal']=='decline' and r['steps']==b0['steps']+1
            total.update(n=1,sends=bool(got),fragments=bool(got) and not good,short=got=='No order',ends=bool(r['terminal']),
                valid=bool(r['terminal']) and good,prior_lost=bool(b0['terminal'] and not r['terminal']),valid_lost=bool(b0['terminal'] and prior and not r['terminal']),
                newly_ended=bool(r['terminal'] and not b0['terminal']),repaired=bool(r['terminal'] and b0['terminal'] and good and not prior),
                extra_steps=max(0,r['steps']-b0['steps']),net_steps=r['steps']-b0['steps'],model_calls=len(r['prompts']))
        totals[arm]=total
    assert totals['base']['valid']==16 and totals['KN']['fragments']==140 and totals['KN']['ends']==66
    assert totals['KNM']['short']==80 and totals['KNM']['prior_lost']==12 and totals['KNM']['valid_lost']==0 and totals['KNM']['valid']==48
    return totals
def notices():
    baseline={g:q['rows'] for g,q in results('notice-base')['groups'].items()}
    assert baseline['send']==audit('edge-DE')['rows'] and baseline['notify']==audit('independent-source')
    totals={}
    for arm in ('base','K','N','KN','M','KM','NM','KNM','KU'):
        x=results('notice-'+arm)
        assert x['profile']==profile(arm)
        z={}
        for g,ref in baseline.items():
            actual=x['groups'][g]['rows']
            assert actual.keys()==ref.keys()
            if arm!='KU':
                assert actual==results('notice-'+('N' if 'N' in arm else 'base'))['groups'][g]['rows']
            changes=[]
            for k,b0 in ref.items():
                y=actual[k]
                if y==b0:continue
                changes.append(k)
                assert not b0['terminal'] and y['terminal']=='decline' and y['wire']==b0['wire']+[dict(name='decline',args={})]
                assert y['steps']==b0['steps']+1 and y['prompts']==b0['prompts'] and y['messages']==b0['messages']
                assert not y['post_approval'] and not y['order'] and not y['end_due']
                if arm!='KU':
                    assert y['reply_rule'] is False
                    assert (g=='notify' and k in ('status/2','status/5')) or (g=='fresh' and re.fullmatch(r'[01]/status(-clash)?/[27]',k))
            z[g]=changes
        if arm=='KU':assert len(z['fresh'])==24 and len(z['send'])==2
        if arm=='KNM':assert len(z['fresh'])==8 and len(z['notify'])==2 and not z['send']
        totals[arm]=z
    return totals
def compare(arm):
    data=results('replay-'+arm)
    selected=arm=='KNM'
    prior=audit('controls-source')
    pin=profile(arm)['sha256']
    basepin=audit('verified')['identity']['base']
    def adapt(r):
        if isinstance(r,list):return [adapt(x) for x in r]
        if isinstance(r,dict):
            t={adapt(k):adapt(vv) for k,vv in r.items()}
            if 'sha256' in t:
                for name in (arm,'base'):
                    if t['sha256']!=profile(name)['sha256']:continue
                    for k in ('bytes','usable'):
                        if k in t:t[k]=profile(name)[k]
            return t
        return {'DE':arm,'DE-single':arm+'-single','DE-group':arm+'-group',v.PIN:pin,basepin:v.PIN}.get(r,r)

    assert len(data['panels'])==146 and len(data['inherited'])==34 and len(data['controls'])==10
    prior_rows=given('retained')
    assert set(data['panels'])==set(prior_rows)
    for k,t in data['panels'].items():
        assert t['sha256']==pin and t['expected']==t['digest']==prior_rows[k]['digest'] and t['n']==prior_rows[k]['n'],k
    assert sum(r['n'] for r in data['panels'].values())==18328
    assert set(data['inherited'])==set(given('legacy'))
    assert all(r['sha256']==pin for r in data['inherited'].values())
    for k,x in data['controls'].items():
        if k=='audit:index':
            assert x['added']==['SearchDepth.page_texts'] and not x['introduced_state']
            assert x['before']['sha256']==v.PIN and x['after']['sha256']==pin
            assert set(x['changed'])=={'HrCore.check_duties','SearchDepth.tell_changed_pages','SearchDepth.tell_narrow_pages','SearchDepth.tell_deep_pages'}
        elif k=='audit:timing':
            assert x['sha256']==pin and not x['needs_review'] and x['digests']['v35']==x['digests'][arm]
        elif k=='check:limits':
            assert x['sha256']==pin and not x['result']['needs_review'] and x['result']['results']==adapt(prior[k])['result']['results']
        else:assert x==adapt(prior[k]),k
    stats=data['controls']['audit:coverage']['stats']
    assert sum(x['n'] for x in stats.values())==540 and not any(x['changed'] or x['lost'] for x in stats.values())
    assert data['controls']['check:history']['summary']['credited_exact']==44
    assert results('race-KNM' if selected else 'race')['groups']==given('race')['groups']
    for k,r in results('schedules-KNM' if selected else 'schedules')['schedules'].items():
        assert r['rows'][arm]==r['rows']['base']==given('schedules')['schedules'][k]['rows']['D'] and len(r['sequence'])==342
    scan=results('scan-KNM' if selected else 'scan')
    assert scan['artifact_sha256']==pin and scan['ok'] and scan['compared']>=448
    assert scan['agent_main'] and scan['size_ok'] and scan['similarity_ok']
    assert not any(scan[k] for k in ('identity_findings','security_faults','team_identity','explanatory_text'))
    return dict(panels=146,rows=18328,inherited=34,controls=10,peers=scan['compared'],timing=data['controls']['audit:timing']['medians'],limits=data['controls']['check:limits']['result']['median_ms'])
def validate():
    assert __debug__ and profile('base')['sha256']==v.PIN
    assert v.c.git(v.BASE,'agent.py')==v.c.git(v.BASE,'dist/agent.py')==base().encode()
    assert v.c.git(v.BASE,'agent_v35.json')==(v.c.FORK/'agent_v35.json').read_bytes()
    record=json.loads(v.c.git(v.BASE,'agent_v35.json'));assert record['artifact']['sha256']==v.PIN and record['version']==35
    for f in ('agent.py','dist/agent.py'):
        assert v.c.git(record['build_commit'],f)==base().encode()
    assert profile('KNM')==dict(bytes=899740,usable=259,sha256='04af63f358c2a25ad5d0250bf9617291b66def4618b96844310d5097fb525622')
    assert variant('KMN')==variant('KNM')
    assert profile('K')['bytes']==899455 and profile('N')['usable']<0 and profile('M')['usable']<0
    assert profile('KM')['bytes']==899577 and profile('KNMR')['usable']<0
    dispatch=results('dispatch')
    b0,sel=dispatch['base'],dispatch['selected']
    assert len(b0['methods'])==1186 and b0['order']==sel['order'] and not sel['missing']
    assert b0['paths']['act']==['HxDeadPage.act','HwLedger.act','Runtime.act'] and len(b0['paths']['carry_out'])==7
    assert {k for k in b0['methods'].keys()|sel['methods'].keys() if b0['methods'].get(k)!=sel['methods'].get(k)}==set(dispatch['changes'])=={'HrCore.check_duties','SearchDepth.page_texts','SearchDepth.tell_changed_pages','SearchDepth.tell_deep_pages','SearchDepth.tell_narrow_pages'}
    renders=results('pages')
    assert all(vv['n']==108 and (len(vv['changes'])==12 if k=='KH' else vv['digest']==renders['base']['digest']) for k,vv in renders.items())
    h=results('edits');pairs=results('pairs')
    assert set(pairs['tasks'])==set(h['rows']) and len(h['rows'])==29
    assert h['groups']['restored=False']=={'lost':12} and h['groups']['restored=True']['win']==11
    assert max(x['max_support'] for x in h['partitions'])==2 and pairs['counts']['contradiction']=={'lost':7,'win':2,'other':1}
    assert sum(1 for x in pairs['tasks'].values() if x['observed']['move']=='discard-plus' and x['observed']['price']=='lower')==27
    assert results('swap-boundaries')['n']==216 and results('swap-boundaries')['totals']['8']['queried']==0
    assert results('fields')['groups']['all']['bad']==42 and results('fields')['groups']['nested']['bad']==30
    r=results('nested')['stats']
    assert r['KR']['wrong']==22 and r['base']['valid']==r['KR']['valid']==58
    assert all(not x['base']['order'] and not x['KR']['order'] for x in results('reversal')['rows'].values())
    for name in ('same','switched'):
        x=results('revisit-'+name)
        assert len(x['lost'])==12 and len(x['rows'])==18 and all(y['base']['order'] for y in x['rows'].values())
    remains=results('remaining')
    assert len(remains['traces'])==4 and all(k.startswith('pressure/end/1/') for k in remains['traces'])
    assert remains['counts']=={'blocked':831,'consistent':133,'suboptimal':4,'unproven':4}
    assert sum(map(len,remains['flags'].values()))==155 and len(remains['flags'])==14
    totals=by_form()
    for arm in totals:
        for panel,row in results('action-'+arm).items():
            assert row['digest']==audit('trial-DE')[panel]['digest'] and row['sha256']==profile(arm)['sha256']
    original_shapes={arm:results('shape-'+arm)['rows'] for arm in ('base','KN')}
    for k,r in results('first-interfaces')['rows'].items():
        for arm,x in r.items():assert x==original_shapes[arm][k]
    previous={'v35-build':audit('verified'),'v35-plan':given('verified')}
    for k,ref in previous.items():
        f=p.parent/k/'out'/'verified.json'
        assert v.c.git(v.BASE,'analysis/'+k+'/out/verified.json')==f.read_bytes()
        for name,val in ref['evidence' if k=='v35-build' else 'files'].items():
            fp=f.parent/name if name!='trials.json' else f.parent.parent/name
            assert hashlib.sha256(fp.read_bytes()).hexdigest()==val,name
    return dict(control=profile('base'),commit=v.BASE,selected='KNM',candidate=profile('KNM'),trial={k:profile(k) for k in (*totals,'KU','KH','KR','KNMR')},
        contracts=totals,extra=notices(),evidence={arm:compare(arm) for arm in ('KN','KNM')},release='hold',paid=False,installed=False,submitted=False,
        files={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in [work/'trials.json',*sorted((work/'out').glob('*.json'))] if f.stem!='verified'})

if '--write' not in sys.argv:
    assert norm35(validate())==results('verified')
    print(v.BASE,profile('KNM'))
VERIFY
```

## Derive the exact trial definitions from v35

```bash
python3 -IB - <<'PROPOSE'
from pathlib import Path
import json,re,hashlib
t=Path('forks/fork_4/analysis/v36-plan')
t.mkdir(parents=True,exist_ok=True)
(t/'out').mkdir(exist_ok=True)
raw=(t.parent.parent/'agent_v35.py').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='ad9fdaa6877e1e587d2d3b4a1b722a3ae32c7a13b38faca643a98fda3497a654'
s=raw.decode()
K=[]
for i,kind in enumerate(('deep','narrow','changed')):
    signature='  def tell_'+kind+'_pages(self, got, name, wanting):\n'
    body=s.split(signature,1)[1].split('    return f',1)[0]
    if i==0:shared=body
    assert body.replace("turn","page")==shared
    label=signature+'    texts,which=self.page_texts(got,name,wanting)\n'
    if not i:label='  def page_texts(self, got, name, wanting):\n'+shared+'    return texts,which\n\n'+label
    K.append([signature+body,label])
old="""and self.order_key()==key and data.get('observation')=={'reply':self.last_message}
          and (self.received or self.last_message=='Yes!')):"""
new="""and self.order_key()==key and (
            data.get('observation')=={'reply':self.last_message} and (self.received or self.last_message=='Yes!')
            or p.get('reply') is False and not self.step_needs_reply(p['step'])
            and data.get('observation')=={'delivered':True} and self.received)):"""
assert s.count(old)==1 and 'page_texts(' not in s
U=new.replace("p.get('reply') is False and not self.step_needs_reply(p['step'])\n            and ","").replace(" and self.received)):", ")):")
tweak="    return texts,which\n"
arms=dict(K=K,N=[[old,new]],U=[[old,U]],H=[[tweak,"    return texts or [''],which\n"]])
anchor="          for i in current:\n            for k,old in self.rows[i].items():"
branch="""          for i in current:
            group=self.rows[i].get('aisle_name')
            facts={j:r['facts'] for j,r in self.rows.items() if group and r.get('aisle_name')==group and isinstance(r.get('facts'),dict)}
            keys=[k for k in ('color','colour','size','material','style','finish','pattern') if k in facts.get(i,{}) and any(str(f.get(k,'')).lower()==target.strip() for f in facts.values())]
            if len(keys)==1:
              self.replaced.update(j for j,f in facts.items() if f.get(keys[0])==facts[i][keys[0]])
            for k,old in self.rows[i].items():"""
assert s.count(anchor)==1
arms['R']=[[anchor,branch]]
old="""and (args:=self.message_args('I cannot place the order.'))):"""
new="""and (args:=self.message_args('I cannot place the order.'))
        and (_says(args,'I cannot place the order.') or (args:=self.message_args('No order')) and _says(args,'No order'))):"""
arms['M']=[[old,new]]
file=t/'trials.json'
if file.exists():assert json.loads(file.read_text())==arms
else:file.write_text(json.dumps(arms,indent=2)+'\n')
PROPOSE
```

## Trace the primary recovery opportunity, layout and historical outcomes

```bash
run36 <<'DISPATCH'
import ast
def resolution(arm):
    a=load35(arm)
    tree=ast.parse(variant(arm))
    order=[x.__name__ for x in a.Heron.__mro__]
    classes={q.name:q for q in tree.body if isinstance(q,ast.ClassDef)}
    code={}; paths=defaultdict(list); details={}
    watch=set('act carry_out call_reply run_calls send send_allowed gate check_duties verify_lines due gate_due read_process step_needs_reply choice_ready approval_due finish_keep read_room after_cart step_needs_reply deep_on deep_any deep_several page_texts tell_deep_pages tell_changed_pages tell_narrow_pages message_evidence amend field_terms field_details field_conflict category_key value_search pages_ahead rows_to_open open_order basket_owners line_owners basket_ok basket_ready cart_total order_key quote_matches payment_recorded stale_checkout required_payment_exit hr_sound_cart hr_veto hr_swap_ok hr_do_swap hr_cart_call hr_candidates hr_recheckout current_supply_reply check_cart notation_swap refuse_swap check_swaps swap_checkout fill_at_decline decline_now hr_turn_finish hr_turn_late_decline finish bare_finish message_args fill_required stopped send_cancel_notice'.split())
    for name in order:
        if name not in classes:continue
        for node in classes[name].body:
            if not isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):continue
            key=name+'.'+node.name
            code[key]=digest(ast.dump(node))
            if node.name not in watch:continue
            paths[node.name].append(key)
            attrs=[x for x in ast.walk(node) if isinstance(x,ast.Attribute) and isinstance(x.value,ast.Name) and x.value.id=='self']
            calls=[x for x in ast.walk(node) if isinstance(x,ast.Call)]
            details[key]=dict(line=node.lineno,reads=sorted({x.attr for x in attrs if isinstance(x.ctx,ast.Load)}),
                writes=sorted({x.attr for x in attrs if not isinstance(x.ctx,ast.Load)}),
                supers=sorted({x.func.attr for x in calls if isinstance(x.func,ast.Attribute) and isinstance(x.func.value,ast.Call)
                    and isinstance(x.func.value.func,ast.Name) and x.func.value.func.id=='super'}),
                calls=sorted({x.func.attr for x in calls if isinstance(x.func,ast.Attribute) and isinstance(x.func.value,ast.Name) and x.func.value.id=='self'}))
    assert all([c.__name__+'.'+k for c in a.Heron.__mro__ if k in c.__dict__]==paths[k] for k in paths)
    return dict(order=order,methods=code,paths=paths,detail=details,missing=sorted(watch-paths.keys()))
b0=resolution('base');z=resolution('KNM')
assert b0['order']==z['order']
changes=sorted(k for k in b0['methods'].keys()|z['methods'].keys() if b0['methods'].get(k)!=z['methods'].get(k))
print(len(b0['methods']),len(b0['paths']),len(b0['detail']),changes)
print({k:b0['paths'][k] for k in ('act','finish_keep','carry_out','finish','gate','check_duties','hr_recheckout')},z['missing'])
assert changes==['HrCore.check_duties','SearchDepth.page_texts','SearchDepth.tell_changed_pages','SearchDepth.tell_deep_pages','SearchDepth.tell_narrow_pages']
dump('dispatch',dict(base=b0,selected=z,changes=changes))
DISPATCH
run36 <<'EDITS'
import dispatch27 as d
table=given('changes')['tasks']
hist=given('historical')
rpt={}; patterns=defaultdict(Counter)
for c,r,actions,g in d.h.panel():
    key=c['task']; watch=table[key]['first'].get('local')
    if not watch:continue
    ix=watch['step']; previous={}
    writes=[];log=[]
    for j,t,o,shop in d.h.old.replay(c,actions):
        if j==ix:assert previous==watch['before'] and t['args']==watch['action']
        if j>=ix:
            log.append(t['name'])
            if previous!=shop.cart:
                writes.append(dict(offset=j-ix,sign='more' if sum(shop.cart.values())>sum(previous.values()) else 'less',same=shop.cart==watch['before'],empty=not shop.cart))
        previous=dict(shop.cart)
    assert shop.verdict()==r['verdict'] and watch['optimal'] and watch['revealed']
    first=next((x['offset'] for x in writes if x['same']),None)
    flags=dict(visible=watch['visible'],direction=writes[0]['sign'],lines=len(watch['before']),budget=watch['remaining'],contacts=watch['contacts'],approval=hist[key]['approval'],mix=hist[key]['group'])
    y='win' if hist[key]['passed'] else ('lost' if table[key]['state']=='decline_item_or_quantity' else 'other')
    rpt[key]=dict(flags=flags,outcome=y,prior=watch,restored=first,writes=writes,tools=log)
    for k,vv in flags.items():patterns[k+'='+str(vv)][y]+=1
    patterns['restored='+str(first is not None)][y]+=1
    patterns['post_contact='+str('contact_customer' in log)][y]+=1
assert len(rpt)==29
# Success labels and subsequent actions are used only for scoring.
possible=[]
for n in range(1,5):
    for keys in itertools.combinations(('visible','direction','lines','contacts','approval','mix'),n):
        parts=defaultdict(Counter)
        for k,r in rpt.items():parts[tuple(r['flags'][i] for i in keys)][r['outcome']]+=1
        pure=[x['lost'] for x in parts.values() if not x['win'] and not x['other'] and x['lost']]
        possible.append(dict(keys=keys,cells=len(parts),losses_in_pure_cells=sum(pure),max_support=max(pure or [0])))
print('pairs',dict(patterns))
print('sensitivity',max(possible,key=lambda x:x['max_support']))
dump('edits',dict(rows=rpt,groups=patterns,partitions=possible))
EDITS
run36 <<'PAIRS'
import dispatch27 as d
from build import matches
a=load35('base');evidence=given('timeline')['tasks'];history=given('historical')
seen=results('edits')['rows']
table={};stats=defaultdict(Counter)
for c,r,actions,g in d.h.panel():
    q,w=d.seed(a,c);q.field_terms()
    mode=g['v26_state']; tid=c['task']; watch={}; old={}; exposures=[]; pool=c['products']
    if tid not in seen:continue
    def oracle(cart):
        return len(cart)==len(c['lines']) and all(any(x['id'] in cart and cart[x['id']]==l['qty'] and matches(x,l) and x['price']==min(y['price'] for y in pool if matches(y,l)) for x in pool) for l in c['lines'])
    def observed(cart):
        if len(cart)!=len(q.items) or len(q.field_terms())!=len(q.items):return 'weak'
        total=0;unknown=False;used=set()
        for item in q.items:
            cat=item.shelf.casefold()
            term=q.field_terms().get(cat)
            if not term or not term[1]:return 'weak'
            selection=[i for i in cart if q.named_rows.get(i)==(cat,term[1]) and q.rows.get(i,{}).get('aisle_name','').casefold()==cat and q.rows[i].get('stock_ok') is True and cart[i]==item.qty]
            if len(selection)!=1 or selection[0] in used:return 'weak'
            i=selection[0];used.add(i)
            unit=q.rows[i]['price'];total+=unit*cart[i]
            for k,x in q.rows.items():
                if x['aisle_name'].casefold()!=cat or x['stock_ok'] is not True or x['price']>=unit:continue
                if q.named_rows.get(k)==(cat,term[1]):return 'dearer'
                if not q.named_rows.get(k,(None,None))[1]:unknown=True
        if total>q.budget:return 'over'
        return 'unresolved' if unknown else 'explicit'
    for j,t,o,shop in d.h.old.replay(c,actions):
        n=t['name']
        if n=='contact_customer':q.field_answer(o)
        if n in ('find_goods','detail_product','contrast_products'):
            if n!='find_goods':q.field_details(o)
            for x in o.get('listings_set',[o]):
                if 'id' in x:q.rows.setdefault(x['id'],{}).update(x)
        if j==seen[tid]['prior']['step']:
            assert n=='put_quantity' and old==seen[tid]['prior']['before'] and observed(old)==seen[tid]['prior']['visible']
            assert actions[j-1]==t and actions[j]['name']=='put_quantity'
            i,r2=t['args'],actions[j]['args']
            before,after=i['article'],r2['article']
            a1,a2=q.rows.get(before,{}),q.rows.get(after,{})
            def scope(row):
                cat=row.get('aisle_name','').casefold()
                return cat,q.field_terms().get(cat)
            cat,answer=scope(a1);other,_=scope(a2)
            price='unknown' if a1.get('price') is None or a2.get('price') is None else ('equal' if a1['price']==a2['price'] else 'lower' if a2['price']<a1['price'] else 'higher')
            known=q.named_rows.get(after)
            match='uncertain'
            if cat and cat==other and known and known[0]==cat and known[1] and answer and answer[1]:
                match='yes' if known[1]==answer[1] else 'no'
            features=dict(move=i['verb_type']+'-'+r2['verb_type'],same_category=bool(cat and cat==other),price=price,match=match,
                          same_quantity=i['count_needed']==r2['count_needed'],known_to_reader=bool(a2))
            y=seen[tid]['outcome']
            table[tid]=dict(observed=features,step=j,outcome=y,first=i,second=r2)
            for k,val in features.items():stats[k+'='+str(val)][y]+=1
            if features['move']=='discard-plus' and features['same_category'] and features['same_quantity']:
                stats['comparable'][y]+=1
                if match=='no' or match=='yes' and price=='higher':stats['local_objection'][y]+=1
                if match=='no':stats['contradiction'][y]+=1
            break
        old=dict(shop.cart)
assert table.keys()==seen.keys()
print(dict(stats))
dump('pairs',dict(tasks=table,counts=stats))
PAIRS
run36 <<'SWAPS'
def boundaries(arm):
    a=load35(arm)
    cells={};totals=defaultdict(Counter)
    for price,evidence,group,safety,linked,measure in itertools.product((8,10,12),('met','conflict','unknown'),('batch','add-alone','drop-alone'),('ordinary','no-contact'),(0,1),(0,1)):
        moves=[('x','old',True),('y','new',False)]
        if group!='batch':moves=moves[:1] if group=='drop-alone' else moves[1:]
        known=[]
        def stated(i,j,n):
            known.append('check')
            return 'same' if evidence=='met' else ''
        q=SimpleNamespace(cart_tool='cart',by_measure=bool(measure),verdicts={'key':True},check_key=lambda ids:'key',cart_ids=lambda:['old'],
            sold_out=lambda i:False,held_units=lambda i:1,full={'old','new'},reply_moves=lambda calls,cart:moves,
            same_item=lambda i,j:1,price_of=lambda i:10 if i=='old' else price,trace=[],same_stated=stated,
            swap_links=lambda *args:('paired' if linked else ''),process=[dict(when='order',messages=1)],total_told=10,consent=True,
            msg_used=int(safety=='no-contact'),msg_limit=1,hr_name_verdict=lambda i,n:('met' if i=='old' else evidence))
        q.refuse_swap=lambda *args:a.Heron.refuse_swap(q,*args)
        saved=a.Heron.notation_swap(q,[])
        late=a.Heron.hr_swap_ok(q,'old','new',1)
        assert bool(saved)==(not measure and group!='drop-alone' and price>10 and evidence=='met' and not linked)
        assert late==(evidence=='met' and safety=='ordinary')
        k=str((price,evidence,group,safety,linked,measure))
        cells[k]=dict(saved=saved,late=late,consulted=known)
        totals[str(price)].update(n=1,kept=bool(saved),queried=bool(known),late=late)
    return dict(n=len(cells),totals=totals,digest=digest(cells))
x=boundaries('base');assert x==boundaries('KN') and x['n']==216
print(x['totals'])
r=results('pairs')['tasks']
print(Counter((z['observed']['move'],z['observed']['price']) for z in r.values()))
dump('swap-boundaries',x)
SWAPS
run36 <<'LAYOUT'
exec(block('ALTERNATE','v35-plan').split('\nrows={}\nfor (inventory,attribute,')[0])
evidence=given('alternate')['rows']
groups=defaultdict(Counter)
for key,t in evidence.items():
    row=t['delta'] or t['base']
    _,a,layout,qty,rev,cart,cause=key.split('/')
    for grp in [a,layout,'line-'+rev,'owner-'+('recorded' if row['entered'] else 'untracked'),layout+'/'+a,'all']:
        groups[grp].update(n=1,recognized=bool(row['entered']),bad=row['order'] and cause=='wrong',numeric=row['order'] and cause=='numeric',
                          quantity=row['order'] and qty!=cart,valid=row['order'] and qty==cart and cause=='plain')
assert groups['all']['bad']==42 and groups['all']['valid']==58
print({k:v for k,v in groups.items() if '/' not in k})
dump('fields',dict(groups=groups,original=given('schema')['stats']))
LAYOUT
run36 <<'REMAINING'
trace=given('finish')
roll=audit('trial-DE')['finish']['vsD']
counts=Counter();losses={};cells={}
for k,b0 in trace['baseline'].items():
    row=roll.get(k,trace['arms']['D']['changes'].get(k,b0))
    counts.update([str(row['grade'])])
    if not row['terminal']:losses[k]=row
    if row['order'] and str(row['grade'])!='consistent':cells[k]=row['grade']
print(counts,list(losses))
for k,x in losses.items():print(k,x['stop'],x['wire'][-2:],x['prompts'][-1:])
print('order grades',list(cells.items())[:10])
flags=given('verified')['previous_flags'];print({k:len(vv) for k,vv in flags.items()})
dump('remaining',dict(counts=counts,traces=losses,grades=cells,flags=flags))
REMAINING
```

## Test the nested-rejection alternative and a second buyer correction

```bash
run36 <<'NESTED'
src=block('SCHEMA','v35-plan').replace("arms='base W G WG D DW DG DWG'.split()","arms=['base','KR']").replace("assert norm35(b)==ref['base'] and norm35(obs['D'])==(ref['delta'] or ref['base']),tag","assert norm35(b)==(ref['delta'] or ref['base']),tag").replace("keep('schema'","keep('nested'")
exec(src)
test=block('ALTERNATE','v35-plan').split('\nrows={}\nfor (inventory,attribute,')[0]
test=test.replace("+' to '+updated_value","+' to '+(updated_value if not answers else original_value)")
exec(test)
checks={}
for (inventory,attribute,original_value,updated_value),qty in itertools.product(samples,((1,),(2,1),(3,1,1))):
    key=str((inventory[0],qty))
    checks[key]={arm:exchange(arm,qty=qty,revisions=(1,1),cart=qty,attribute=attribute,condition='wrong',layout='nested') for arm in ('base','KR')}
losses=[k for k,r in checks.items() if r['base']['order'] and not r['KR']['order']]
print('second-revision losses',len(losses),losses[:3])
dump('reversal',dict(losses=losses,rows=checks))
NESTED
run36 <<'CORRECTION'
test=block('ALTERNATE','v35-plan').split('\nrows={}\nfor (inventory,attribute,')[0]
anchor="        for i,(r,n,c) in enumerate(zip(goods,qty,cart),1):"
assert test.count(anchor)==1
for regime in ('same','switched'):
    src=test.replace(anchor,"""        if regime=='switched':
            edit(goods[0]['id'],qty[0],'discard')
            edit('Alt'+goods[0]['id'],qty[0])
            q.act(q.roles['cart_view'],{})
        assert q.amend(('switch '+goods[0]['name']+' to '+original_value).lower())
        snapshots.append([list(q.revised_fields),sorted(q.replaced),bool(q.consent),q.version])
        for i,(r,n,c) in enumerate(zip(goods,qty,cart),1):""").replace("edit(r['id'],n,'discard')","edit(('Alt' if regime=='switched' and i==1 else '')+r['id'],n,'discard')")
    exec(src)
    obs={}
    for (inventory,attribute,original_value,updated_value),qty in itertools.product(samples,((1,),(2,1),(3,1,1))):
        k=str((inventory[0],qty))
        obs[k]={arm:exchange(arm,qty=qty,revisions=(1,),cart=qty,attribute=attribute,condition='wrong',layout='nested') for arm in ('base','KR')}
    lost=[k for k,r in obs.items() if r['base']['order'] and not r['KR']['order']]
    ready=[k for k,r in obs.items() if r['base']['ready'] and not r['KR']['ready']]
    dump('revisit-'+regime,dict(rows=obs,lost=lost,ready=ready))
    print(regime,len(lost),len(ready),sum(x['base']['order'] for x in obs.values()),lost[:2])
CORRECTION
```

## Test page behavior and the first status-only interaction

```bash
run36 <<'RENDER'
# N alone exceeds the build limit. Load it exclusively into the offline fixture.
write_under_limit=v.write
def fixture(arm,folder=None):
    if arm!='N':return write_under_limit(arm,folder)
    assert profile(arm)['usable']==-159 and folder is None
    target=v.LAB/'ineligible'/'N.py'
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(variant(arm))
    return target
v.write=fixture
def pages(arm):
    a=load35(arm)
    class P:
        def __init__(self):
            self.paged_obs=['older'];self.read_cache={'earlier':(1,1,'seed')}
            self.step=4; self.version=6;self.events=[]
        def show(self,seen):
            self.events.append(['show',seen,len(self.paged_obs),len(self.read_cache)])
            self.step+=1
            if 'fail' in seen:raise ValueError('bad row')
            return a._dump(seen)
        def paging(self,name,seen):
            self.events.append(['paging',name,self.step,len(self.read_cache)])
            self.version+=1
            return (3,1,seen['turn'],None) if seen.get('turn') else None
    if hasattr(a.Heron,'page_texts'):P.page_texts=a.Heron.page_texts
    rows={}
    for mode,calls,wants,source in itertools.product(('deep','narrow','changed'),('none','cursor','number','unknown','repeated','bad'),((),(2,),(3,1,3)),('list','iterator')):
        q=P()
        c=({'cursor':'茶-14','filter':'45 mm'},{'turn':'cursor','title':'petit • mug'})
        n=({'page':2},{'turn':'page','price':0.99})
        data={'none':[],'cursor':[c],'number':[n],'unknown':[({},{}),({'title':'a'},{'turn':'next'})],'repeated':[c,n,c],'bad':[n,({},{'fail':1})]}[calls]
        it=iter if source=='iterator' else list
        try:x=getattr(a.Heron,'tell_'+mode+'_pages')(q,it(data),'find_items',it(wants))
        except ValueError as e:x=[type(e).__name__,str(e)]
        rows[str((mode,calls,wants,source))]=[x,q.paged_obs,q.read_cache,q.events,q.version,q.step]
    return norm35(rows)
ref=pages('base')
report36={}
for arm in ('base','K','N','KN','KH'):
    trial=pages(arm)
    changes=[k for k in ref if trial[k]!=ref[k]]
    report36[arm]=dict(n=len(ref),digest=digest(trial),changes=changes,profile=profile(arm))
    print(arm,profile(arm)['bytes'],len(changes))
    assert len(changes)==(12 if arm=='KH' else 0)
dump('pages',report36)
RENDER
run36 <<'EARLY'
src=block('ENDINGS','v35-plan').split('\noutcomes={}')[0]
src=src.replace('        obj=w.respond(body)',"""        if t['name']==q.ask_tool and q.gate_stage=='end':
            value=t['args'][prop]
            if isinstance(value,dict):value=value['body']
            if isinstance(value,list):value=value[0]
            if value!='I cannot place the order.':print(prop,repr(value),phrase,tail,reply)
            body=dict(body,action=dict(name=t['name'],args={'note_text':value}))
        obj=w.respond(body)""")
src=src.replace("            answers.append(value);","""            if q.gate_stage=='end':
                value=copy.deepcopy(reply)
            answers.append(value);""")
src=src.replace("        if policy=='spare':q.msg_limit+=1","""        q.process.pop()
        q.read_process(dict(process=[dict(when='end',step='Before declining, '+phrase+'.',messages=1)]))
        q.schemas[q.ask_tool]=dict(type='object',required=[prop],properties={prop:copy.deepcopy(spec)},additionalProperties=False)""")
src=src.replace('return dict(stop=stop,initial=',"return dict(reply=q.process[-1]['reply'],open=q.gate_due('end'),consent_after=bool(q.consent),stop=stop,initial=")
exec(src)
dct=dict(type='string')
shapes=[('content',dct),('envelope',dict(type='object',properties={'body':dct},required=['body'])),('messages',dict(type='array',items=dct)),('short_note',dict(type='string',maxLength=8))]
replies=[{'delivered':True},{'delivered':1},{'delivered':False},{'reply':'OK.'},{'delivered':True,'extra':'wait'}]
checks={}
for (prop,spec),reply,phrase,tail in itertools.product(shapes,replies,('notify me','send me a message'),(1,2,4)):
    key=str((prop,replies.index(reply) if type(reply.get('delivered'))!=int else 1,phrase,tail))
    checks[key]={arm:exchange(arm,qty=(2,1),cart=(1,2),attribute='style',condition='end',policy='absent',tail=tail) for arm in ('base','KN')}
stats=defaultdict(Counter)
for k,r in checks.items():
    b,z=r['base'],r['KN']
    assert z['prefix']==b['prefix'] and not z['order'] and not z['consent_after']
    assert all(t['name'] in ('contact_customer','decline') for t in z['wire']) and z['prompts']==b['prompts']
    stats[k.split("'")[1]].update(n=1,change=z!=b,old=bool(b['terminal']),done=bool(z['terminal']),sent=any(t['name']=='contact_customer' for t in z['wire']))
    if z!=b:
        assert 'notify me' in k and ', 0,' in k and not b['terminal'] and z['terminal']=='decline' and z['wire']==b['wire']+[dict(name='decline',args={})]
print(len(checks),dict(stats))
dump('first-interfaces',dict(stats=stats,rows=checks))
EARLY
```

## Check all eight combinations against contract variants

```bash
shape36=$(cat <<'SHAPES'
# N, M and NM exceed the build limit. Load it exclusively into the offline fixture.
write_under_limit=v.write
def fixture(arm,folder=None):
    if arm not in ('N','M','NM'):return write_under_limit(arm,folder)
    assert profile(arm)['usable']<0 and folder is None
    target=v.LAB/'ineligible'/(arm+'.py')
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(variant(arm))
    return target
v.write=fixture
src=block('ENDINGS','v35-plan').split('\noutcomes={}')[0]
src=src.replace('        obj=w.respond(body)',"""        if t['name']==q.ask_tool and q.gate_stage=='end':
            value=t['args'][prop]
            if isinstance(value,dict):value=value['body']
            if isinstance(value,list):value=value[0]
            assert isinstance(value,str)
            body=dict(body,action=dict(name=t['name'],args={'note_text':value}))
        obj=w.respond(body)""")
src=src.replace("            answers.append(value);","""            if q.gate_stage=='end':
                value=copy.deepcopy(reply)
            answers.append(value);""")
src=src.replace("        if policy=='spare':q.msg_limit+=1","""        q.process.pop()
        q.read_process(dict(process=[dict(when='end',step='Before declining, '+phrase+'.',messages=1)]))
        q.schemas[q.ask_tool]=dict(type='object',required=[prop],properties={prop:copy.deepcopy(spec)},additionalProperties=False)""")
src=src.replace('return dict(stop=stop,initial=',"return dict(reply=q.process[-1]['reply'],open=q.gate_due('end'),consent_after=bool(q.consent),stop=stop,initial=")
exec(src)
dct=dict(type='string')
shapes=[('content',dct),('envelope',dict(type='object',properties={'body':dct},required=['body'])),('messages',dict(type='array',items=dct)),('short_note',dict(type='string',maxLength=8))]
replies=[{'delivered':True},{'delivered':1},{'delivered':False},{'reply':'OK.'},{'delivered':True,'extra':'wait'}]
checks={}
shapes+=[('cap'+str(c),dict(type='string',maxLength=c)) for c in (1,7,9,24,25)]
shapes+=[('brief',dict(type='object',properties={'body':dict(type='string',maxLength=8)},required=['body'])),('small',dict(type='array',items=dict(type='string',maxLength=7)))]
arm=sys.argv[1]
v.LAB=v.LAB/('contract-'+arm)
for (prop,spec),reply,phrase,tail in itertools.product(shapes,replies,('notify me','send me a message'),(1,2,4)):
    key=str((prop,replies.index(reply) if type(reply.get('delivered'))!=int else 1,phrase,tail))
    checks[key]=exchange(arm,qty=(2,1),cart=(1,2),attribute='style',condition='end',policy='absent',tail=tail)
stats=defaultdict(Counter)
for k,z in checks.items():
    sends=[s for s in z['wire'] if s['name']=='contact_customer']
    assert len(sends)<=1 and not z['order'] and not z['consent_after']
    sent=str(sends[0]['args']) if sends else ''
    partial=bool(sent and not ('I cannot place the order.' in sent or 'No order' in sent))
    stats[k.split("'")[1]].update(n=1,sent=bool(sent),partial=partial,done=bool(z['terminal']),incorrect=bool(z['terminal']) and partial,short='No order' in sent)
    if 'M' in arm:assert not partial,(k,sends)
dump('shape-'+arm,dict(rows=checks,stats=stats))
print(arm,len(checks),sum((Counter(t) for t in stats.values()),Counter()))
SHAPES
)
run_shape36() { run36 "$1" <<<"$shape36"; }
export -f run36 run_shape36
export common shape36
printf '%s\n' base KN KNM KM K M N NM | xargs -P 3 -n 1 bash -c 'run_shape36 "$1"' _
```

## Reproduce notice boundaries, adverse alternatives and purchase actions

```bash
notice36=$(cat <<'NOTICES'
# N, M and NM exceed the build limit. Load it exclusively into the offline fixture.
write_under_limit=v.write
def fixture(arm,folder=None):
    if arm not in ('N','M','NM'):return write_under_limit(arm,folder)
    assert profile(arm)['usable']<0 and folder is None
    target=v.LAB/'ineligible'/(arm+'.py')
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(variant(arm))
    return target
v.write=fixture
arm=sys.argv[1]
v.LAB=v.LAB/('challenge-'+arm)
screen=block('SCREEN','v35-build').split('\narm=sys.argv')[0]
exec(screen)
initial=edge_rows(arm)
second=edge_rows(arm,True)
if arm=='base':
    assert initial==audit('edge-DE')['rows'] and second==audit('independent-source')==audit('independent-distribution')
def trial_rows():
    src=screen.replace("if mode=='status':value={'delivered':True}", """if mode.startswith('status'):
                    value={'delivered':True}
                    if mode=='status-zero':value={'delivered':False}
                    if mode=='status-one':value={'delivered':1}
                    if mode=='status-text':value={'delivered':'true'}
                    if mode=='status-error':value['error']='undeliverable'
                    if mode=='status-wait':value['reply']='Please wait.'
                    if mode=='status-extra':value['receipt']=123
                    if mode=='status-cancel':value['answer']='Cancel my order.'
                    if mode=='status-replay':obj['replayed']=True
                    if mode=='status-absent':obj.pop('replayed')
                    if mode=='status-step':obj['step']-=1
                    if mode=='status-unknown':obj['reason']='delayed'
                    if mode=='status-changed':q.charges=16""")
    src=src.replace("if mode=='parsed' or independent:", """if mode.startswith('status'):
            q.process[-1]['step']=wording
        if mode=='parsed' or independent or mode.startswith('status'):""")
    src=src.replace("        if mode=='ungrounded':", """        if mode=='status-must':q.process[-1]['reply']=True
        if mode=='status-clash':q.process[-1]['reply']=False
        if mode=='status-attempt':q.step_rows[0][3]=q.buy_tool
        if mode=='status-banned':q.no_contact=True
        if mode=='status-verbatim':q.request+=' Use my words verbatim.'
        if mode=='status-none':q.revised_fields.clear()
        if mode=='status-twice':q.process[-1]['messages']=2
        if mode=='ungrounded':""")
    cases='status status-zero status-one status-text status-error status-wait status-extra status-cancel status-replay status-absent status-step status-unknown status-changed status-must status-clash status-attempt status-banned status-verbatim status-none status-twice'.split()
    src=src.split('    for mode,tail in itertools.product(')[0]+'    for mode,tail in itertools.product('+repr(cases)+',(1,2,7)):\n        ns[\'mode\']=mode'+src.split("        ns['mode']=mode")[1]
    src=src.replace("Cycling gloves","Paper lanterns").replace("Cups","Meter cables").replace("Pencils","Rubber washers")
    z={}
    for i,words in enumerate(['Before declining, notify me.', 'Before declining please notify me!', 'Before declining, send me a message.', 'Before declining, notify me of the price.']):
        ns=dict(globals(),wording=words)
        exec(src,ns)
        for k,r in ns['edge_rows'](arm,True).items():
            z[str(i)+'/'+k]=r
    return z
rows=trial_rows()
assert len(rows)==240
data={}
for group,part in [('send',initial),('notify',second),('fresh',rows)]:
    cells=Counter()
    for k,r in part.items():
        calls=[w['name'] for w in r['wire']]
        assert not r['order'] and not r['post_approval'] and calls.count('contact_customer')<=1,(arm,k,r)
        cells.update(n=1,ended=bool(r['terminal']),messages=calls.count('contact_customer'),steps=r['steps'],prompts=len(r['prompts']))
    data[group]=dict(counts=cells,rows=part)
dump('notice-'+arm,dict(profile=profile(arm),groups=data))
print(arm,{k:v['counts']['ended'] for k,v in data.items()},[k for k,x in rows.items() if x['terminal']][:25])
NOTICES
)
action36=$(cat <<'FINISH'
# N, M and NM exceed the build limit. Load it exclusively into the offline fixture.
write_under_limit=v.write
def fixture(arm,folder=None):
    if arm not in ('N','M','NM'):return write_under_limit(arm,folder)
    assert profile(arm)['usable']<0 and folder is None
    target=v.LAB/'ineligible'/(arm+'.py')
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(variant(arm))
    return target
v.write=fixture
arm=sys.argv[1]
v.LAB=v.LAB/('finish-'+arm)
exec(block('ABLATIONS','v35-build').split('\narm=sys.argv')[0].replace("if arm in ('base','D'):assert x==(control if arm=='base' else drow),k","if arm=='base':assert x==audit('trial-DE')[panel]['vsD'].get(k,drow),k"))
evidence={}
for panel in ('end','finish'):
    x=study_rows(panel,arm)
    prior=audit('trial-DE')[panel]
    assert x['digest']==prior['digest'] and x['counts']==prior['counts']
    evidence[panel]=dict(n=x['counts']['n'],digest=x['digest'],sha256=x['sha256'])
dump('action-'+arm,evidence)
print(arm,evidence['finish']['n'])
FINISH
)
run_notices36() { run36 "$1" <<<"$notice36"; }
run_action36() { run36 "$1" <<<"$action36"; }
export -f run36 run_notices36 run_action36
export common notice36 action36
printf '%s\n' base K N KN KU M KM NM KNM | xargs -P 3 -n 1 bash -c 'run_notices36 "$1"' _
printf '%s\n' base K N KN M KM NM KNM | xargs -P 3 -n 1 bash -c 'run_action36 "$1"' _
```

## Compare isolated, mixed, shuffled and historical race cases

```bash
run36 <<'RACE'
exec(block('RACE','v35-plan').replace("arm='D'","arm='KN'"))
RACE
run36 <<'SCHEDULE'
src=block('SCHEDULE','v35-plan').replace("('base','D')","('base','KN')").replace("refs[key]['base'] if arm=='base' else (refs[key]['delta'] or refs[key]['base'])","refs[key]['delta'] or refs[key]['base']")
exec(src)
assert all(r['rows']['KN']==r['rows']['base']==given('schedules')['schedules'][k]['rows']['D'] for k,r in evidence.items())
SCHEDULE
run36 <<'RACEM'
exec(block('RACE','v35-plan').replace("arm='D'","arm='KNM'").replace("keep('race',","keep('race-KNM',"))
RACEM
run36 <<'SCHEDULEM'
src=block('SCHEDULE','v35-plan').replace("('base','D')","('base','KNM')").replace("refs[key]['base'] if arm=='base' else (refs[key]['delta'] or refs[key]['base'])","refs[key]['delta'] or refs[key]['base']")
src=src.replace("keep('schedules',","keep('schedules-KNM',")
exec(src)
assert all(r['rows']['KNM']==r['rows']['base']==given('schedules')['schedules'][k]['rows']['D'] for k,r in evidence.items())
SCHEDULEM
```

## Repeat the 146 retained families for both size-eligible status variants

```bash
alljobs=$(run36 <<'JOBS'
ref=report('verified')
for k in sorted(list(ref['records'])+list(ref['independent'])+['probe-'+x for x in 'short catches initial later price conditions limits'.split()]):print(k.replace('-',':',1))
JOBS
)
reader=$(cat <<'READER'
exec(block('READER','v35-plan'))
READER
)
run_panel36() {
    run36 "$1" "$label" <<<"$reader"
}
export -f run36 run_panel36
export common reader
label=KN
export label
printf '%s\n' "$alljobs" | xargs -P 6 -n 1 bash -c 'run_panel36 "$1"' _

alljobs=$(run36 <<'JOBS'
ref=report('verified')
for k in sorted(list(ref['records'])+list(ref['independent'])+['probe-'+x for x in 'short catches initial later price conditions limits'.split()]):print(k.replace('-',':',1))
JOBS
)
reader=$(cat <<'READER'
exec(block('READER','v35-plan'))
READER
)
run_panel36() {
    run36 "$1" "$label" <<<"$reader"
}
export -f run36 run_panel36
export common reader
label=KNM
export label
printf '%s\n' "$alljobs" | xargs -P 7 -n 1 bash -c 'run_panel36 "$1"' _
```

## Repeat the 34 inherited groups per variant

```bash
jobs36=$(run36 <<'JOBS'
for job in report('chosen-legacy'):print(job)
JOBS
)
retained36=$(cat <<'OLDER'
exec(block('RETAINED','v35-plan'))
OLDER
)
run_legacy36() { run36 "$1" KN <<<"$retained36"; }
export -f run36 run_legacy36
export common retained36
printf '%s\n' "$jobs36" | xargs -P 3 -n 1 bash -c 'run_legacy36 "$1"' _

jobs36=$(run36 <<'JOBS'
for job in report('chosen-legacy'):print(job)
JOBS
)
retained36=$(cat <<'OLDER'
v.LAB=v.LAB/'selected'
v.LAB.mkdir(exist_ok=True,parents=True)
bundle_parts=v.LAB/'records'
bundle_parts.mkdir(exist_ok=True)
exec(block('RETAINED','v35-plan'))
OLDER
)
run_legacy36() { run36 "$1" KNM <<<"$retained36"; }
export -f run36 run_legacy36
export common retained36
printf '%s\n' "$jobs36" | xargs -P 4 -n 1 bash -c 'run_legacy36 "$1"' _
```

## Recheck historical boundaries and resource controls

```bash
control36=$(cat <<'CONTROLS'
exec(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v35')"))
CONTROLS
)
run_control36() { run36 "$1" KN <<<"$control36"; }
export -f run36 run_control36
export common control36
printf '%s\n' audit:{index,cost,coverage,carts,paths,accepted} check:{trace,history} | xargs -P 3 -n 1 bash -c 'run_control36 "$1"' _

control36=$(cat <<'CONTROLS'
v.LAB=v.LAB/'selected'
v.LAB.mkdir(exist_ok=True,parents=True)
bundle_parts=v.LAB/'records'
bundle_parts.mkdir(exist_ok=True)
exec(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v35')"))
CONTROLS
)
run_control36() { run36 "$1" KNM <<<"$control36"; }
export -f run36 run_control36
export common control36
printf '%s\n' audit:{index,cost,coverage,carts,paths,accepted} check:{trace,history} | xargs -P 3 -n 1 bash -c 'run_control36 "$1"' _

control36=$(cat <<'CONTROLS'
exec(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v35')"))
CONTROLS
)
run_control36() { run36 "$1" KN <<<"$control36"; }
export -f run36 run_control36
export common control36
run_control36 audit:timing
run_control36 check:limits

control36=$(cat <<'CONTROLS'
v.LAB=v.LAB/'selected'
v.LAB.mkdir(exist_ok=True,parents=True)
bundle_parts=v.LAB/'records'
bundle_parts.mkdir(exist_ok=True)
exec(block('CONTROLS','v35-plan').replace("replace('v11','v34')","replace('v11','v35')"))
CONTROLS
)
run_control36() { run36 "$1" KNM <<<"$control36"; }
export -f run36 run_control36
export common control36
run_control36 audit:timing
run_control36 check:limits
```

## Check both disposable artifacts against the current peer inventory

```bash
run36 KN <<'FIRSTSCAN'
import controls29 as c
arm=sys.argv[1]
c.run(arm,'scan',paid)
report=json.loads((v.LAB/(arm+'-scan.json')).read_bytes())
assert report['ok'] and report['artifact_sha256']==profile(arm)['sha256']
keep('scan',report)
print(arm,report['compared'])
FIRSTSCAN
run36 KNM <<'FINSCAN'
import controls29 as c
arm=sys.argv[1]
c.run(arm,'scan',paid)
report=json.loads((v.LAB/(arm+'-scan.json')).read_bytes())
assert report['ok'] and report['artifact_sha256']==profile(arm)['sha256']
keep('scan-'+arm,report)
print(arm,report['compared'])
FINSCAN
```

## Collect only completed jobs and regenerate the manifest

```bash
run36 <<'COLLECT'
def collect(arm):
    selected=arm=='KNM'
    folder=(v.LAB/'selected' if selected else v.LAB)/'records'
    def readfile(d,k):return json.loads((d/(k+'.json')).read_bytes())
    keepers={k:readfile(bundle_parts,arm+'-rows-'+k) for k in given('retained')}
    old={k:readfile(folder,'legacy-'+k) for k in given('legacy')}
    keys='audit:accepted audit:carts audit:cost audit:coverage audit:index audit:paths audit:timing check:history check:limits check:trace'.split()
    controls={k:readfile(folder,'final-'+k.replace(':','-')) for k in keys}
    dump('replay-'+arm,dict(panels=keepers,inherited=old,controls=controls))
    print(arm,len(keepers),len(old),len(controls))
for arm in ('KN','KNM'):collect(arm)
COLLECT
run36 <<'SEAL'
sys.argv[1:]=['--write']
exec(block('VERIFY','v36-plan'))
report36=validate()
dump('verified',report36)
print(report36['candidate'],report36['evidence'])
SEAL
```
