# Physical checks for v93

Use a fresh scratch area at the private repository root. Start the historical environment from [replay](replay.md) before testing. Run groups 2 through 7 before collecting the final summary in group 1. In group 1 only .ok markers issued for this exact input may be reused. The two reconstruction groups reproduce the original factorial comparison and independently verify the v93 candidate. The original actor and history jobs use the pinned controls with the current source path. The listing mutation follows the local binding in each arm. The line check allows only the dispatch aliases and two cart lines.

## 1 · Historical panels on both paths

```bash
set -euo pipefail
export CHECKER91="$(cat <<'MATCac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121'
from pathlib import Path
import sys,hashlib,subprocess,re,json
from statistics import median
root=Path('forks/fork_4')
p=root/'analysis/v91-plan'
label,job=sys.argv[1:]
here=Path('/tmp/oro-f4-v1/v93-build/physical')/label
target=root/('agent.py' if label=='source' else 'dist/agent.py')
def sha(x):return hashlib.sha256(x).hexdigest()
raw=target.read_bytes()
def pin(k):
    t=(p/k).read_bytes()
    assert t==subprocess.check_output(['git','show','0fb9bcd88b3d3577048f364499940a36a65d5af3:'+str(p/k)])
    return t
meta=json.loads(pin('out/verified.json'))
assert not target.is_symlink() and sha(raw)=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d' and meta['candidate']['sha']=='37d3d8473e75de9c72517577c1c17a2424e1170507bae643c29136e3719a73ff' and len(raw)==899917
doc=pin('replay.md')
assert sha(doc)==meta['recipe']
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.M|re.S))
setup=cells['common'].replace("base=(root/'agent.py').read_bytes()","base=(root/'agent_v90.py').read_bytes()").replace("assert base==(root/'dist/agent.py').read_bytes()==subprocess","assert base==subprocess").replace('v91-strict','v93-build/physical/'+label)
setup+="""\nphysical=Path("""+repr(str(target))+""")
from functools import lru_cache
reader=lru_cache(None)(trial)
reads=[]
def trial(tag):
    if tag!='KSP':return reader(tag)
    actual=physical.read_bytes()
    assert sha(actual)=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d'

    reads.append(tag)
    return actual
"""
env={}
exec(setup,env)
# The actor runner verifies the current files. Keep its v90 expected rows and use the v93 loader.
for panel in ('actors','histories'):
    old="(lab/'replay.md')"
    assert env['cases85'][panel].count(old)==1
    env['cases85'][panel]=env['cases85'][panel].replace(old,"(root/'analysis/v93-build/replay.md')")
assert sha(env['reader']('KSP'))==meta['candidate']['sha']
if job in ('search','owners'):
    # Rebuild the original factorial comparison. Check the revised pin and restored trees separately.
    env['trial']=env['reader']
    rec={}
    exec("from pathlib import Path\nimport re,subprocess\nfile92=Path('forks/fork_4/analysis/v92-plan/replay.md')\nassert file92.read_bytes()==subprocess.check_output(['git','show','f8ab808e3575edcef9de09fd10322cbdd6a5fb65:'+str(file92)])\nstages92=dict(re.findall(r\"^### (\\w+)\\n\\n\\x60{3}python\\n(.*?)\\n\\x60{3}\",file92.read_text(),re.M|re.S))\ncode92=stages92['common']\ncode92=code92.replace(\"raw=(root/'agent.py').read_bytes()\",\"raw=(root/'agent_v91.py').read_bytes()\").replace(\"assert raw==(root/'dist/agent.py').read_bytes()==build91\",\"assert raw==build91\").replace(\"assert base==(root/rel).read_bytes()==subprocess\",\"assert base==subprocess\")\nexec(code92.replace('v92-review','v93-build/lab'))\nexec(stages92['construction'])\nassert sha(candidate('KMPJ'))=='025d8cecc7307f33d67e2f698ecc239661b2722b55d177970c61b098292e7ee4'\ninitial92=candidate('KMPJ')\ndef corrected(tag):\n    data=initial92.decode()\n    if tag=='V':return initial92\n    s=data.index('      q=self.request.strip().lower()',data.index('  def basket_effect('))\n    t=data.index('    if self.basket_key()!=od:',s)\n    part=data[s:t]\n    if 'K'in tag:\n        part=part.replace('fields','fs').replace('changed','bad')\n        tag=tag[1:]\n    cond=\" or 'currency'in z and(type(c:=z['currency'])!=str or c.upper()!=str(self.rows[i].get('currency',c)).upper())\"\n    if tag=='C':part=one(part,'_cart_refused(z)', '_cart_refused(z)'+cond)\n    elif tag=='I':part=one(part,'and not self.unclear and not any','and not self.unclear and (not u or u==self.rows[i].get(\\'currency\\')) and not any')\n    elif tag=='W':part=one(part,'and not self.unclear and not any','and not self.unclear and u==self.rows[i].get(\\'currency\\') and not any')\n    else:assert not tag\n    return (data[:s]+part+data[t:]).encode()\nfinal92=corrected('KC')\nassert sha(final92)=='ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121'",rec)
    rec['control93']=rec['final92']
    path93=root/'analysis/v93-plan/replay.md'
    assert path93.read_bytes()==subprocess.check_output(['git','show','2f8a3fa06e8b8b933a06788470d3f803e769b5ad:'+str(path93)])
    exec(path93.read_text().split('### construction\n\n\x60\x60\x60python\n')[1].split('\n\x60\x60\x60')[0],rec)
    assert rec['candidate93']('KSO')==raw
    env['reads'].append('KSO')
body=cells[job].replace('v91-strict','v93-build/physical/'+label)
# The listing mutation targets a local named text in the old control and tx in this build.
if job=='listing':
    original_one=env['one']
    def bind_one(s,a,b):
        if 'self.deferred_offer(text,row,' in a and 'self.deferred_offer(tx,row,' in s:
            a,b=(w.replace('self.deferred_offer(text,row,','self.deferred_offer(tx,row,') for w in (a,b))
        return original_one(s,a,b)
    env['one']=bind_one
if job=='locked':
    env['pinned_setup']=setup
    body=body.replace("body=recipes['common']","body=pinned_setup")

if job=='terminal':
    # Preserve the frozen pre-change trace in this control. Also check the new trace separately after freeze.
    assert "agent=d.h.load(root/'agent_v90.py')" in body
if job=='channels':
    body=body.replace("if tag=='KSP':assert src.encode()==trial(tag)", "if tag=='KSP':assert src.encode()==trial(tag)\n    if tag=='KSP':src=trial(tag).decode()")
exec(body,env)
assert target.read_bytes()==raw and (env['reads'] or job in ('maps','tables','locked','terminal')),job
(here/(job+'.ok')).write_text(json.dumps(len(env['reads'])))
print(label,job,len(env['reads']))
MATCac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121
)"
check_v91_case(){
    local folder=/tmp/oro-f4-v1/v93-build/physical/$1
    mkdir -p "$folder"
    if test -f "$folder/$2.ok";then return 0;fi
    if python3 -IB - "$1" "$2" <<< "$CHECKER91" > "$folder/$2.log" 2>&1;then echo done "$1" "$2";else echo failed "$1" "$2";tail -9 "$folder/$2.log"|cut -c1-180;return 1;fi
}
export -f check_v91_case
printf '%s\n' source distribution | xargs -P 2 -n1 bash -c 'check_v91_case "$0" search && check_v91_case "$0" maps'
for job in extended dialogue flow reporting clashes handover state disputes renewal picker edge approval decision notices observers permutations actors amounts clock finance archive histories revision stores carry scan terms chosen speakers unseen subjects ledger listing novel payment active mixed stale grammar attribution cross ceilings pressure cost endpoints conflicts reported settlement chargepath exits matrix voicepath channels chargecost terminal legacy merchant fees products retail identity refresh owners reread integrity;do for side in source distribution;do echo "$side" "$job";done;done | xargs -P 4 -n2 bash -c 'check_v91_case "$0" "$1"'
for job in meter recovery restoration;do for side in source distribution;do echo "$side" "$job";done;done | xargs -P 4 -n2 bash -c 'check_v91_case "$0" "$1"'
for side in source distribution;do check_v91_case "$side" tables;done
printf '%s\n' source distribution | xargs -P 2 -n1 bash -c 'check_v91_case "$0" locked'
python3 -IB - <<'AGG91'
from pathlib import Path
import json,sys,hashlib
from statistics import median
root=Path('forks/fork_4')
p=root/'analysis/v91-plan/out'
z=root/'analysis/v93-build/out'
scratch=Path('/tmp/oro-f4-v1/v93-build/physical')
def read(p):return json.loads(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
choice=read(p/'verified.json')
import re,subprocess
def one(s,a,b):
    assert s.count(a)==1
    return s.replace(a,b)
def variants(raw):
    cases85=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",(root/'analysis/v85-plan/replay.md').read_text(),re.M|re.S))
    def trial(tag):
        assert tag=='KSP'
        return raw
    local=dict(trial=trial,one=one,cases85=cases85)
    exec("s=cases85['payment'].replace('ACDPF','KSP')\ns=s.replace(\"if 'R'in tag:\",\"if tag!='KSP' and 'R'in tag:\")\ns=one(s,\"elif 'order_id'in data['observation']:self.paid_now=self.step\\\"\", \"elif 'order_id'in data['observation']:self.paid_now=self.step\\\".replace('in data[','in d[' if tag=='AFIR' else 'in data[')\")\nexec(s[s.index('def diagnostic('):s.index('rows={}',s.index('def diagnostic('))])",local)
    payment=local['diagnostic']('AFIR')
    t=cases85['listing']
    if b'self.deferred_offer(tx,row,'in raw:t=t.replace('self.deferred_offer(text,row,','self.deferred_offer(tx,row,')
    exec(t[t.index('old=trial'):t.index('class Sources')],local)
    listing=local['trial']('KSPX')
    channel=one(raw.decode(),'(plain or alt) and self.direct_reply(reply) and self.charge_conflict','(plain or alt) and self.charge_conflict').encode()
    return raw,payment,listing,channel
early=subprocess.check_output(['git','show','e37db4677f5c3626dd306aea73f23a89318615ee:forks/fork_4/agent.py'])
revised=(root/'agent.py').read_bytes()
conversions=list(zip(variants(early),variants(revised)))
assert sha(early)==choice['candidate']['sha']
def rebind(k,blob):
    if k=='carry.json':
        for name in ('pay','rank'):
            report=read(z/(name+'-fresh.json'))
            def stamp(pin):
                report['pins'].update(source=pin,dist=pin)
                return sha(json.dumps(report,sort_keys=True,ensure_ascii=False,default=sorted).encode()).encode()
            a,b=stamp(sha(early)),stamp(sha(revised))
            assert blob.count(a)==1
            blob=blob.replace(a,b)
    if k=='search.json' or not k.endswith('.json'):return blob
    for old,new in conversions:
        blob=blob.replace(sha(old).encode(),sha(new).encode())
        blob=re.sub(rb'("(?:size|bytes)": )'+str(len(old)).encode()+rb'(?=[,\n}])',lambda m:m[1]+str(len(new)).encode(),blob)
    return blob
result={}
for side,path in (('source',root/'agent.py'),('distribution',root/'dist/agent.py')):
    w=scratch/side
    jobs={x.stem:read(x)for x in w.glob('*.ok')}
    assert sorted(jobs)==sorted(choice['jobs'])
    assert {k for k,v in jobs.items()if not v}=={'maps','tables','locked','terminal'}
    assert sha(path.read_bytes())=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d'
    checks={}
    observed={}
    assert {x.name for x in (w/'out').iterdir()}==set(choice['evidence'])
    for k,h in choice['evidence'].items():
        old=p/k
        new=w/'out'/k
        assert sha(old.read_bytes())==h
        if k=='cost.json':
            before=read(old)
            after=read(new)
            assert before.keys()==after.keys()
            for item,a in after.items():
                assert a['flags']==before[item]['flags'] and len(a['ns']['V'])==len(a['ns']['KSP'])==12
                assert a['delta']==median(a['ns']['KSP'])-median(a['ns']['V'])<20000000
            (z/('cpu-'+side+'.json')).write_bytes(new.read_bytes())
        elif k=='chargecost.json':
            before=read(old)
            after=read(new)
            assert len(before)==16 and before.keys()==after.keys()
            for item,a in after.items():
                for tag in ('V','KSP'):
                    assert len(a[tag]['ns'])==12 and a[tag]['verdict']==before[item][tag]['verdict']
                assert a['delta']==median(a['KSP']['ns'])-median(a['V']['ns'])<20000000
            (z/('charges-'+side+'.json')).write_bytes(new.read_bytes())
        elif k=='origin-KSP.json':
            d=read(new)
            assert d['sha256']=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d' and d['static_checks_pass'] and not d['team']['unique_unexplained_matches']
            scan=dict(ok=True,comparisons=d['team']['comparisons'],distinct=d['team']['distinct_peer_hashes'])
        else:
            expect=rebind(k,old.read_bytes())
            if k=='locked.json':
                for group in read(old).values():
                    for name,digest in group.items():
                        name+='.json'
                        assert choice['evidence'][name]==digest
                        expect=expect.replace(digest.encode(),sha((w/'out'/name).read_bytes()).encode())
            assert new.read_bytes()==expect,(side,k)
            checks[k]=h
            observed[k]=sha(expect)
    result[side]=dict(path=str(path),sha=sha(path.read_bytes()),jobs=jobs,checks=checks,observed=observed,scan=scan)
    print(side,len(jobs),len(checks),sum(jobs.values()))
assert result['source']['checks']==result['distribution']['checks']
assert result['source']['observed']==result['distribution']['observed']
(z/'properties.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
AGG91
```

## 2 · Line map

```bash
python3 -IB - <<'MAP90'
from pathlib import Path
import ast,hashlib,csv,difflib
root=Path('forks/fork_4')
old,new=[p.read_bytes()for p in (root/'agent_v92.py',root/'agent.py')]
assert new==(root/'dist/agent.py').read_bytes()
assert [hashlib.sha256(b).hexdigest()for b in (old,new)]==['ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121','f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d']
def methods(b):
    return {c.name+'.'+m.name:ast.dump(m) for c in ast.parse(b).body if isinstance(c,ast.ClassDef)for m in c.body if isinstance(m,ast.FunctionDef)}
left,right=map(methods,(old,new))
assert left.keys()==right.keys() and len(left)==1242
assert sorted(k for k in left if left[k]!=right[k])==['CartLines.basket_effect','Runtime.act']
a,b=old.splitlines(),new.splitlines()
ops=difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes()
with (root/'analysis/v93-build/out/line-map.csv').open('w',newline='')as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['operation','v92_start','v92_count','v93_start','v93_count'])
    for k,i,j,p,q in ops:
        if k=='equal':assert a[i:j]==b[p:q]
        else:assert (1954<=p+1<=2410 and q<=2410)or(p+1==q and q in (10294,10404))
        w.writerow([k,i+1,j-i,p+1,q-p])
print(len(ops),sum(q-p for k,i,j,p,q in ops if k!='equal'))
MAP90
```

## 3 · Step history alias

```bash
python3 -IB - <<'ALIAS90'
from pathlib import Path
import ast,hashlib,csv,json
root=Path('forks/fork_4')
out=root/'analysis/v93-build/out'
b=(root/'agent_v84.py').read_bytes()
assert hashlib.sha256(b).hexdigest()=='3cc8613ccb4ff72199117bb085f788f7fa67f8ad36426312aa3963e88b6d513f'
def act(src):
    start=src.index('  def act(self,name:str,args:Row)')
    end=src.index('  def current_supply_reply(',start)
    return src[start:end]
def audit(path):
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d'
    tree=ast.parse(raw)
    nodes=list(ast.walk(tree))
    assert [n.lineno for n in nodes if isinstance(n,ast.Attribute) and n.attr=='step_rows' and isinstance(n.ctx,ast.Store)]==[1722]
    assert [n.lineno for n in nodes if isinstance(n,ast.Call)and isinstance(n.func,ast.Attribute)and n.func.attr=='start_counts']==[1695]
    fn=next(m for n in tree.body if isinstance(n,ast.ClassDef)and n.name=='Runtime' for m in n.body if isinstance(m,ast.FunctionDef)and m.name=='act')
    parent={v:n for n in ast.walk(fn)for v in ast.iter_child_nodes(n)}
    refs=sorted((n for n in ast.walk(fn)if isinstance(n,ast.Name)and n.id=='steps'),key=lambda n:(n.lineno,n.col_offset))
    assert len(refs)==57 and refs[0].lineno==1955 and isinstance(refs[0].ctx,ast.Store)
    assert ast.unparse(parent[refs[0]])=='steps = self.step_rows'
    pre=act(b.decode()).splitlines()
    post=act(raw.decode()).splitlines()
    for node in reversed(refs[1:]):
        index=node.lineno-1954
        line=post[index].encode()
        assert line[node.col_offset:node.end_col_offset]==b'steps'
        post[index]=(line[:node.col_offset]+b'self.step_rows'+line[node.end_col_offset:]).decode()
    restored=ast.parse('class Holder:\n'+'\n'.join(post[:1]+post[2:]))
    for item in ast.walk(restored):
        if isinstance(item,ast.Name):item.id={'d':'data','ed':'edit','ct':'count','ob':'observation','rp':'reply','av':'answer','rc':'receipt','df':'deferred','pv':'previous','cu':'current','tx':'text','od':'order','rv':'review','es':'edit_step','op':'operation','nv':'need_value','pi':'pending_item','fb':'fabrics'}.get(item.id,item.id)
    assert ast.dump(ast.parse('class Holder:\n'+'\n'.join(pre)))==ast.dump(restored)
    result=[]
    for node in refs[1:]:
        assert isinstance(node.ctx,ast.Load)
        p=parent[node]
        if isinstance(p,ast.Call):
            assert ast.unparse(p.func) in ('len','enumerate')
            kind='size' if ast.unparse(p.func)=='len' else 'enumerate'
        elif isinstance(p,ast.comprehension):
            assert p.iter is node
            kind='iteration'
        elif isinstance(p,ast.Subscript):
            assert isinstance(p.ctx,ast.Load)
            kind='index'
        else:
            assert isinstance(p,ast.Attribute)and p.attr=='append' and isinstance(parent[p],ast.Call) and node.lineno==2270
            kind='append'
        result.append(dict(field='Heron.step_rows',function='Runtime.act',local='steps',bound=1955,before=node.lineno-1,after=node.lineno,column=node.col_offset,kind=kind,expression=ast.unparse(p)))
    assert sum(r['kind']=='append'for r in result)==1
    return result
left=audit(root/'agent.py')
assert left==audit(root/'dist/agent.py')
with (out/'step-alias.csv').open('w',newline='')as f:
    w=csv.DictWriter(f,fieldnames=left[0],lineterminator='\n')
    w.writeheader()
    w.writerows(left)
from collections import Counter
print(Counter(r['kind']for r in left))
ALIAS90
```

## 4 · Approval aliases

```bash
python3 -IB - <<'GRANT90'
import ast,hashlib,csv,json
from collections import Counter
from pathlib import Path
root=Path('forks/fork_4')
out=root/'analysis/v93-build/out'
plan=root/'analysis/v88-plan/out'
meta=json.loads((plan/'aliases.json').read_bytes())['ABUOKZY']
meta['hash']='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d'
def index(path):
    b=path.read_bytes()
    assert hashlib.sha256(b).hexdigest()==meta['hash']
    m=next(m for c in ast.parse(b).body if isinstance(c,ast.ClassDef)and c.name=='CartGate'for m in c.body if isinstance(m,ast.FunctionDef)and m.name=='grants')
    bind=m.body[0]
    assert bind.lineno==9680
    aliases={k.id:ast.unparse(v)for k,v in zip(bind.targets[0].elts,bind.value.elts,strict=True)}
    assert aliases==meta['targets']
    parents={x:n for n in ast.walk(m)for x in ast.iter_child_nodes(n)}
    rows=[]
    for n in sorted((n for n in ast.walk(m)if isinstance(n,ast.Name)and n.id in aliases),key=lambda n:(n.lineno,n.col_offset)):
        if n.lineno==bind.lineno:
            assert isinstance(n.ctx,ast.Store)
            continue
        assert isinstance(n.ctx,ast.Load)
        p=parents[n]
        op='read'
        if n.id in ('quote','rx','sr','sub'):
            assert isinstance(p,ast.Call)and p.func==n
            op='call'
        elif isinstance(p,ast.Subscript):
            assert isinstance(p.ctx,ast.Load)
            op='index'
        elif isinstance(p,ast.Attribute):
            assert p.attr=='items'
            op='iterate pairs'
        elif isinstance(p,ast.comprehension):op='iterate'
        else:assert isinstance(p,ast.Call) and ast.unparse(p.func)=='len'
        rows.append(dict(function='CartGate.grants',bound=bind.lineno,local=n.id,target=aliases[n.id],resolved={'quote':'CartGate.quote_matches','items':'Heron.items','cart':'Heron.cart_lines'}.get(n.id,aliases[n.id]),line=n.lineno,column=n.col_offset,operation=op,expression=ast.unparse(p)))
    assert Counter(r['local']for r in rows)==meta['counts']
    return rows
a=index(root/'agent.py')
assert a==index(root/'dist/agent.py')
with (out/'grant-alias.csv').open('w',newline='')as f:
    w=csv.DictWriter(f,fieldnames=a[0],lineterminator='\n')
    w.writeheader()
    w.writerows(a)
print(len(a))
GRANT90
```

## 5 · Charge aliases and malformed values

```bash
python3 -IB - <<'BIND90'
from pathlib import Path
import ast,copy,sys,csv,hashlib,subprocess,re,json
from collections import Counter
from unittest.mock import patch
root=Path('forks/fork_4')
out=root/'analysis/v93-build/out'
plan=root/'analysis/v91-plan'
src=(plan/'replay.md').read_bytes()
assert src==subprocess.check_output(['git','show','0fb9bcd88b3d3577048f364499940a36a65d5af3:'+str(plan/'replay.md')])
frozen_cells89=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",src.decode(),re.M|re.S))
exec(frozen_cells89['common'].replace("base=(root/'agent.py').read_bytes()","base=(root/'agent_v90.py').read_bytes()").replace("assert base==(root/'dist/agent.py').read_bytes()==subprocess","assert base==subprocess").replace('v91-strict','v93-build/bindings'))
out=root/'analysis/v93-build/out'
exec(frozen_cells89['settlement'].split('positive=')[0])
def audit(path):
    raw=path.read_bytes()
    assert sha(trial('KSP'))=='37d3d8473e75de9c72517577c1c17a2424e1170507bae643c29136e3719a73ff' and sha(raw)=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d'
    m=v.load('bindings',raw)
    tree=ast.parse(raw)
    f=next(n for c in tree.body if isinstance(c,ast.ClassDef)and c.name=='CartGate'for n in c.body if isinstance(n,ast.FunctionDef)and n.name=='charge_conflict')
    refs={'at':'Heron.cart_seen_at','cv':'Heron.cart_view','pay':'Heron.money','name':'Item.name','u':'Heron.rows'}
    links={child:n for n in ast.walk(f)for child in ast.iter_child_nodes(n)}
    rows=[]
    for n in sorted((n for n in ast.walk(f) if isinstance(n,ast.Name) and n.id in refs),key=lambda n:(n.lineno,n.col_offset)):
        parent=links[n]
        op='bind' if isinstance(n.ctx,ast.Store) else 'read'
        rows.append(dict(function='CartGate.charge_conflict',local=n.id,target=refs[n.id],line=n.lineno,column=n.col_offset,operation=op,expression=ast.unparse(parent)))
    assert Counter(r['local']for r in rows if r['operation']=='bind')==Counter(refs.keys())
    fn=m.CartGate.charge_conflict
    tests=Counter()
    def invariant(self,text,direct):
        fields=['step','cart_seen_at','money','payable','cart_view','cart_lines','rows','charges','consent','denied_key','step_rows','delivered_at']
        def before():return digest([getattr(self,k,None)for k in fields])
        i=next(iter(self.cart_lines))
        snapshot=before()
        def guard(frame,event,result):
            if frame.f_code!=fn.__code__:return
            if event=='return':
                slots=frame.f_locals
                for local in refs:
                    if local not in slots:continue
                    current=slots[local]
                    if local=='name':
                        assert isinstance(self.items[0].name,str)and self.items[0].name.lower()==current
                    elif local=='u':assert current is self.rows[i].get('currency')
                    else:assert current is getattr(self,refs[local].split('.')[1],None)
                    tests[local]+=1
            return guard
        old=sys.gettrace()
        try:
            sys.settrace(guard)
            verdict=fn(self,text,direct)
        finally:sys.settrace(old)
        assert before()==snapshot
        tests['checked']+=1
        # Shadow variants cannot transmit actions or require the live cart to change.
        for change,value in [('cart_view',None),('cart_seen_at',True),('money',7),('cart_lines',{}),('cart_lines',{i:2}),('cart_lines',{i:1,'second':1}),('items',self.items*2),('msg_used',0),('payable',None),('step_rows',[])]:
            clone=copy.copy(self)
            setattr(clone,change,value)
            assert fn(clone,text,direct) is False,(change,value)
            tests['invalid']+=1
        assert before()==snapshot
        return verdict
    with patch.object(m.CartGate,'charge_conflict',invariant):
        for j,k in itertools.product(range(4),['actual','display','unpriced','card','lower_cart','same_unit','old','alternate_key']):
            b=Billing(m,j,k,'mixed')
            r=b.run()
            assert r['contacts']==1 and r['finished']
    assert min(tests[a]for a in refs)>0 and tests['invalid']==10*tests['checked']
    return rows,dict(tests)
rows,seen=audit(root/'agent.py')
assert (rows,seen)==audit(root/'dist/agent.py')
with (out/'charge-alias.csv').open('w',newline='')as f:
    w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
save('charge-alias',seen)
print(len(rows),seen)
BIND90
```

## 6 · Source and distribution graphs

```bash
set -eo pipefail
pair_program=$(cat <<'PAIR77'
from pathlib import Path
import hashlib,sys,subprocess,re,json,os
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
lab=root/'analysis/v77-state'
study=root/'analysis/v77-plan'
build=root/'analysis/v93-build'
revision='6eafe194752f39a3b0a95d72842ca233a6c0f288'
def digest77(raw):return hashlib.sha256(raw).hexdigest()
def get77(p):return json.loads(p.read_bytes())
state77=get77(lab/'out/verified.json')
old77=get77(study/'out/verified.json')
assert state77['selected']=='PRAJ+XS' and state77['candidate']['sha256']=='cafb05246e5b9b30448a80a2163e2ba2ec635977584ef1ecb781a05a06c41bda'
doc77=(lab/'replay.md').read_bytes()
assert digest77(doc77)==state77['recipe']
parts77=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc77.decode(),re.S|re.M))
files77={'source':root/'agent.py','distribution':root/'dist/agent.py'}
label77,key77=sys.argv[1:3]
path77=files77[label77]
scratch77='v93-build/pairs/'+label77
temp77=Path('/tmp/oro-f4-v1')/scratch77
out77=temp77/'out'
out77.mkdir(exist_ok=True,parents=True)
raw77=path77.read_bytes()
assert not path77.is_symlink() and digest77(raw77)=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d'
def make77():
    # Resolve both mutable v76 inputs from the archived file. Keep their pinned Git checks.
    common=parts77['common'].replace('/tmp/oro-f4-v1/v77-state',str(temp77))
    common=common.replace('assert b==path.read_bytes(),path',"assert b==(root/'agent_v76.py' if path in files77.values() else path).read_bytes(),path")
    common=common.replace('g={}',"""prior['common']=prior['common'].replace('b=p.read_bytes()', "b=(f/'agent_v76.py' if p in (f/'agent.py',f/'dist/agent.py') else p).read_bytes()").replace("(f/'dist/agent.py').read_bytes()==base","(f/'agent_v76.py').read_bytes()==base")
g={}""")
    exec(common,globals())
make77()
assert body('PRAJ+XS')==(root/'agent_v77.py').read_bytes()
expected77=raw77
assert raw77==expected77
gen77=body
def body(k):
    if k=='PRAJ+XS':
        x=path77.read_bytes()
        assert x==expected77
        return x
    return gen77(k)
def do77(s):exec(s,globals())
base=raw77
do77(parts77['graph'].replace('agent_v76.py','agent_v92.py'))
assert get77(out77/'inventory.json')['source']==digest77(raw77)
tracecode=re.sub(r'^for tag,b in .*:$',"for tag,b in [('V',base)]:",parts77['trace'],flags=re.M)
do77(parts77['shops']+'\n'+tracecode)
assert trace['V']['n']==72
PAIR77
)
for side in source distribution;do python3 -IB -c "$pair_program" "$side" graph;done
python3 -IB - <<'COLLECT77'
from pathlib import Path
import hashlib,json,csv,shutil,sys
def h(b):return hashlib.sha256(b).hexdigest()
def get(f):return json.loads(f.read_bytes())
def pack(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
root=Path('forks/fork_4')
lab=root/'analysis/v93-build'
z=lab/'out'
tmp=Path('/tmp/oro-f4-v1/v93-build')
inventory='inventory.json bindings.csv functions.csv fields.csv dependencies.csv access.csv dispatch.csv receivers.csv observed.csv observed_calls.csv timeline.json'.split()
def csvrows(path):
    with path.open()as f:return list(csv.DictReader(f))
result={}
for label,p in [('source','agent.py'),('distribution','dist/agent.py')]:
    path=root/p
    pin=h(path.read_bytes())
    assert pin=='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d'
    folder=tmp/'pairs'/label
    checks={}
    index={}
    for k in inventory:
        data=(folder/'out'/k).read_bytes()
        dest=z/k
        if label=='source':dest.write_bytes(data)
        assert dest.read_bytes()==data,k
        index[k]=h(data)
    result[label]=dict(path=str(path),sha256=pin,checks=checks,index=index)
assert result['source']['checks']==result['distribution']['checks']
for item in ['fields','dependencies']:
    a,b=({r['variable' if item=='fields'else 'function']:r for r in csvrows(f/(item+'.csv'))}for f in (root/'analysis/v92-build/out',z))
    for one in (a,b):
        for row in one.values():row.pop('line',None);row.pop('first_line',None)
    result[item]=dict(added=sorted(b.keys()-a.keys()),removed=sorted(a.keys()-b.keys()),changed=sorted(k for k in a.keys()&b.keys()if a[k]!=b[k]))
    print(item,result[item])
(z/'paired.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
COLLECT77
```

## 7 · Retained purchase, statement and ranking controls

```bash
python3 -IB - <<'REGRESSION75'
from pathlib import Path
import subprocess,sys,json
folder=Path('forks/fork_4/analysis/v93-build')
for name in ('pay','voice','rank'):
    file=folder.parent/'v74-build'/(name+'.md')
    data=file.read_bytes()
    assert data==subprocess.check_output(['git','show','00ac445894d4746786df6d192f2fa6f17cac9e06:'+str(file)])
    s=data.decode().split("<<'PY'\n",1)[1].split('\nPY\n',1)[0]
    assert s.count('7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9')==1
    s=s.replace('7d3909a1793d7e48ec32938e725959c7502c0b420b09184957fee1528d3d8ac9','f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d')
    raw=subprocess.check_output([sys.executable,'-IB','-'],input=s.encode())
    report=json.loads(raw)
    ref=folder.parent/'v92-build/out'/(name+'-fresh.json')
    assert ref.read_bytes()==subprocess.check_output(['git','show','fd20daf5d633f243978f0524827ddcaff0cb3073:'+str(ref)])
    expected=json.loads(ref.read_bytes())
    assert expected['pins']['source']==expected['pins']['dist']=='ac24e62d5dbad791b46355ef63ec3d67417e04b3a8c847505e4918453cb25121'
    expected['pins'].update(source='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d',dist='f22271fb0fb68272654683fdd16e8950432cd906e612759d592f4d2da64ee04d')
    if name=='voice':
        trial=json.loads((folder.parent/'v91-plan/out/chosen.json').read_bytes())
        assert trial['base']==expected['arms']['source']['rows']
        selected=trial['arms']['KSP']
        assert not selected['loss'] and len(selected['gain'])==len(selected['delta'])==0
        for key in ('source','dist'):
            arm=expected['arms'][key]
            arm['rows'].update(selected['delta'])
            arm.update(right=75,wrong=12)
    assert report==expected,name
    (folder/'out'/(name+'-fresh.json')).write_bytes(raw)
    print(name,len(raw),flush=True)
REGRESSION75
```
