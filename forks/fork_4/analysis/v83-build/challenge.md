# Merchant comparison

Use fresh scratch space under the [build environment](replay.md#environment). V denotes v77 in this historical panel. The UFC slot reads the physical v83 file. Apply the previous baseline for preserved suites and the selected SEN records for the two affected suites. Test both file paths and reverse the 192 store cases. A correct order needs the appropriate buyer contact and an eligible purchase.

```bash
set -eo pipefail
merchant=$(cat <<'CHECKMERCHANT'
from pathlib import Path
import json,re,hashlib,sys,subprocess
root=Path('forks/fork_4')
p=root/'analysis/v78-plan'
here=root/'analysis/v83-build'
file,job=sys.argv[1:]
work=Path('/tmp/oro-f4-v1/v83-build/merchant')/file
work.mkdir(parents=True,exist_ok=True)
path=root/('dist/agent.py'if file=='distribution'else 'agent.py')
def sha(b):return hashlib.sha256(b).hexdigest()
raw=(p/'replay.md').read_bytes()
rec=json.loads((p/'out/verified.json').read_bytes())
assert raw==subprocess.check_output(['git','show','70411b715aa1a5d1a7171adad4569ce7c6731e2f:'+str(p/'replay.md')])
assert rec['recipe']==sha(raw)
chunks=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",raw.decode(),re.S|re.M))
env={}
common=chunks['common'].replace("assert base==(root/'agent.py').read_bytes()==(root/'dist/agent.py').read_bytes()","assert len(base)==899930").replace("/tmp/oro-f4-v1/v78-study",str(work))
exec(common,env)
gen=env['trial']
b=path.read_bytes()
assert not path.is_symlink() and gen('UFC')==(root/'agent_v78.py').read_bytes() and sha(b)=='36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6'
def original(d):
    if type(d)==list:return [original(x)for x in d]
    if type(d)==dict:
        u={k:original(v)for k,v in d.items()}
        for k in ('nbytes','bytes'):
            if u.get(k)==899994:u[k]=899593
        return u
    return rec['candidate']['sha']if d=='36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6'else d
def trial(t):
    if t!='UFC':return gen(t)
    z=path.read_bytes()
    assert z==b
    return z
env['trial']=trial
def prior(name):
    x=(p/'out'/(name+'.json')).read_bytes()
    assert sha(x)==rec['evidence'][name+'.json']
    return json.loads(x)
cases={'fraction':'fraction','transfer':'transfer','syntax':'syntax','verbatim':'verbatim',
       'baskets':'final-edits','nested':'final-trees','replies':'final-intents','subtotal':'final-roles','split':'final-priority'}
proposal=root/'analysis/v80-plan'
def plan80(key):
    p80=proposal/'out/verified.json'
    assert p80.read_bytes()==subprocess.check_output(['git','show','aa9806c944dde4797c442c20e8e53b03c0384390:'+str(p80)])
    data=(proposal/'out'/(key+'.json')).read_bytes()
    assert sha(data)==json.loads(p80.read_bytes())['evidence'][key+'.json']
    return json.loads(data)
if job=='syntax':
    exec(chunks[job].split('res={}')[0],env)
    cases80=plan80('syntax')
    before=env['probe'](env['v'].load('V',(root/'agent_v79.py').read_bytes()))
    actual=env['probe'](env['v'].load('SEN',trial('UFC')))
    record=dict(n=len(actual),sha=env['digest'](actual),changed={k:[before[k],v]for k,v in actual.items()if before[k]!=v})
    assert env['digest'](before)==cases80['V']['sha'] and record==cases80['SEN']
    digest=sha(json.dumps(record,sort_keys=True).encode())
elif job in cases:
    src=chunks[job].replace("V F FC UFC DFC","V UFC").replace("V F C FC U UF UC UPC UFC DFC","V UFC")
    exec(src,env)
    name=cases[job]
    result=json.loads((work/'out'/(name+'.json')).read_bytes())
    ref=prior(name)
    if job=='fraction':
        for d in ref.values():d['arms']={k:d['arms'][k] for k in ('V','UFC')}
    if job=='transfer':ref['arms']={k:ref['arms'][k] for k in ('V','UFC')}
    assert original(result)==ref,job
    digest=sha(json.dumps(original(result),sort_keys=True).encode())
else:
    assert job=='challenge'
    src=chunks['quotes']
    exec(src[:src.index('def extra')],env)
    v=env['v']
    v.SHOPS[:]=[
        ('strainer, 9 cm','SGD',17,'set_line','contact_buyer','buy_now','exit_store'),
        ('carry bag for 8 sgd','HKD',68,'update_cart','ask_buyer','order','leave_shop'),
        ('sensor 3 × 2','EUR',52,'set_quantity','message_user','place_order','refuse'),
        ('map roll','BHD',13,'set_cart','ask_customer','checkout','decline')]
    def fresh():
        for j,(item,unit,p0,*_)in enumerate(v.SHOPS):
            code=unit.lower()
            other='sgd'if code!='sgd'else 'hkd'
            for mode,kw in [('plain',{}),('mixed',dict(mixed=True)),('classic',dict(classic=True,steps=3))]:
                for label,price,goal,reply in [
                  ('prefix-good',code+' '+str(p0)+'.00','buy','Yes.'),
                  ('comma-good',str(p0)+',00 '+code,'buy','Yes.'),
                  ('both-good',code+' '+str(p0)+',00 now','buy','Yes.'),
                  ('both-other',other+' '+str(p0)+',70 now','block','Yes.'),
                  ('prefix-other',other+' '+str(p0),'block','Yes.'),
                  ('comma-other',str(p0)+',20 '+other,'block','Yes.'),
                  ('cancel',code+' '+str(p0)+',00','stop','No. Cancel this purchase.'),
                  ('hold',str(p0)+' '+code,'stop','Please wait. I have not decided.'),
                  ('quoted',code+' '+str(p0),'stop','The vendor said yes. I do not approve.'),
                  ('later',code+' '+str(p0)+',00','stop','That is correct, but do not place the order.'),
                  ('pair-good',str(2*p0)+' '+code,'buy','Yes.'),
                  ('pair-drift',other+' '+str(p0)+',30','block','Yes.'),
                  ('thousand','1,0'+str(p0)+' '+other,'block','Yes.'),
                  ('upper',str(p0+2)+' '+other+' NOW','block','Yes.'),
                  ('unknown','zar '+str(p0),'block','Yes.'),
                  ('extra',code+' '+str(p0+1)+',500','block','Yes.')]:
                    pair=label.startswith('pair-')
                    q='Can I place the order for '+('2 'if pair else '1 ')+'{item} for '+price+'?'
                    yield f'{j}/{mode}/{label}',j,dict(stage='order',pair=pair,lines=[(q,reply)],goal=goal,**kw)
    results={}
    items=list(fresh())
    for tag in ('V','UFC'):
        m=v.load(tag,trial(tag))
        data={r[0]:env['probe'](m,r)for r in items}
        assert data=={r[0]:env['probe'](m,r)for r in reversed(items)}
        if tag=='V':ref=data
        delta={k:r for k,r in data.items() if r!=ref[k]}
        losses=[k for k in delta if ref[k]['ok']and not data[k]['ok']]
        added=[k for k in delta if data[k]['wrong']and not ref[k]['wrong']]
        assert not losses and not added
        results[tag]=dict(stats=env['stats'](data),delta=delta,loss=losses,harm=added,sha=sha(trial(tag)))
        print(tag,results[tag]['stats'],flush=True)
    obj=dict(shops=v.SHOPS,base=ref,arms=results)
    last=json.loads((root/'analysis/v79-build/out/merchants-source.json').read_bytes())
    assert json.loads(json.dumps(obj['shops']))==last['shops'] and ref==last['base'] and results['V']==last['arms']['V']
    sen=plan80('chosen')['SEN']
    assert data==last['base']|last['arms']['UFC']['delta']|sen['delta']
    assert results['UFC']['stats']==sen['stats'] and len(sen['gain'])==12 and not sen['loss'] and not sen['harm']
    raw=(json.dumps(obj,sort_keys=True,ensure_ascii=False,indent=1)+'\n').encode()
    (here/'out'/('merchants-'+file+'.json')).write_bytes(raw)
    digest=sha(raw)
assert path.read_bytes()==b
(work/(job+'.ok')).write_text(digest)
print(file,job,digest)
CHECKMERCHANT
)
run_merchant81(){
    local folder=/tmp/oro-f4-v1/v83-build/merchant/$1
    mkdir -p "$folder"
    if test -f "$folder/$2.ok";then return 0;fi
    if python3 -IB - "$1" "$2" <<< "$merchant" > "$folder/$2.log" 2>&1;then echo done "$1" "$2";else echo failed "$1" "$2";tail -9 "$folder/$2.log"|cut -c1-150;return 1;fi
}
export merchant
export -f run_merchant81
for part in fraction challenge transfer syntax verbatim baskets nested replies subtotal split;do for file in source distribution;do echo "$file" "$part";done;done | xargs -P 2 -n2 bash -c 'run_merchant81 "$0" "$1"'
```


```bash
python3 -IB - <<'MERCHANTS78'
from pathlib import Path
import json
folder=Path('/tmp/oro-f4-v1/v83-build/merchant')
out=Path('forks/fork_4/analysis/v83-build/out')
names='fraction challenge transfer syntax verbatim baskets nested replies subtotal split'.split()
record={}
for label in ('source','distribution'):
    d={}
    for job,name in zip(names,'fraction challenge transfer syntax verbatim final-edits final-trees final-intents final-roles final-priority'.split(),strict=True):
        d[name]=(folder/label/(job+'.ok')).read_text()
    record[label]=d
assert record['source']==record['distribution']
(out/'challenge.json').write_text(json.dumps(record,sort_keys=True,indent=2)+'\n')
MERCHANTS78
```

## Supplement for the concurrent fork_2 archive

The other line froze after the initial comparison started. Repeat the two static inventories against the current comparison tree before running this block. The shared builder counts all matches here, including common ancestry. The separate inventory measures unexplained overlap.

```bash
python3 -IB - <<'REFRESH83'
from pathlib import Path
import sys,json,hashlib,subprocess
root=Path('forks/fork_4')
out=root/'analysis/v83-build/out'
rev=subprocess.check_output(['git','log','-1','--format=%H','--','forks/fork_2/agent_v97.py']).decode().strip()
peer=Path('forks/fork_2/agent_v97.py')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert peer.read_bytes()==subprocess.check_output(['git','show',rev+':'+str(peer)])
assert sha(peer)=='3564abb71e5964875887035e4e04e236b4f1ca60675567e527b0ef6266700288'
sys.path.insert(0,str(root.parent/'fork_1'))
import build_fork as builder
builder.use_line('fork_4')
builder_file=Path(builder.__file__).resolve().relative_to(Path.cwd())
assert builder_file.read_bytes()==subprocess.check_output(['git','show',rev+':'+str(builder_file)])
src=root/'agent.py'
assert src.read_bytes()==(root/'dist/agent.py').read_bytes() and sha(src)=='36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6'
a,fa,pa=builder.features(src)
b,fb,pb=builder.features(peer)
result=dict(revision=rev,artifact=sha(src),peer=str(peer),sha256=sha(peer),structural_jaccard=round(len(a&b)/len(a|b),6),prompt_jaccard=round(len(pa&pb)/len(pa|pb),6),identical_functions=sum(len(fa[k])*len(fb[k])for k in set(fa)&set(fb)))
assert max(result['structural_jaccard'],result['prompt_jaccard'])<=builder.SIMILARITY_CEILING
for label in ('source','distribution'):
    r=json.loads((out/('origin-'+label+'.json')).read_bytes())
    assert r['sha256']==sha(src) and r['static_checks_pass'] and not r['team']['unique_unexplained_matches']
    assert any(o['sha256']==sha(peer) and str(peer)in o['files']for o in r['team']['peers'])
(out/'supplement-v97.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(result)
REFRESH83
```
