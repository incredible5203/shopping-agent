# Additional merchant visits and decision replays

Run from the private ORO Git root, after installation on both physical paths. Use a fresh scratch directory and isolated Python 3.12. Keep the [decision record](../v78-plan/README.md) intact. A successful job writes a digest. The launcher can resume missing jobs with the same source and inputs.

The loader reads each physical file separately and verifies it against the recorded trial. It resolves the old working paths using the v77 archive with the original digest. It compares all selected rows to the pinned study, including malformed inputs, cart actions, exact instructions, repeated messages, receipts and price syntax. The fresh panel runs in both orders with different titles, prices, buyer tools and merchant contracts. It evaluates quote delivery and the purchase decision only. A blocked misleading proposal earns credit only if it never reaches the buyer and no order follows. A supported offer needs both contact and purchase. No real model or payment is used.

```bash
set -eo pipefail
merchant=$(cat <<'CHECKMERCHANT'
from pathlib import Path
import json,re,hashlib,sys,subprocess
root=Path('forks/fork_4')
p=root/'analysis/v78-plan'
here=root/'analysis/v78-build'
file,job=sys.argv[1:]
work=Path('/tmp/oro-f4-v1/v78-build/merchant')/file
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
assert not path.is_symlink() and gen('UFC')==b and sha(b)==rec['candidate']['sha']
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
if job in cases:
    src=chunks[job].replace("V F FC UFC DFC","V UFC").replace("V F C FC U UF UC UPC UFC DFC","V UFC")
    exec(src,env)
    name=cases[job]
    result=json.loads((work/'out'/(name+'.json')).read_bytes())
    ref=prior(name)
    if job=='fraction':
        for d in ref.values():d['arms']={k:d['arms'][k] for k in ('V','UFC')}
    if job=='transfer':ref['arms']={k:ref['arms'][k] for k in ('V','UFC')}
    assert result==ref,job
    digest=sha(json.dumps(result,sort_keys=True).encode())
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
    raw=(json.dumps(obj,sort_keys=True,ensure_ascii=False,indent=1)+'\n').encode()
    (here/'out'/('merchants-'+file+'.json')).write_bytes(raw)
    digest=sha(raw)
assert path.read_bytes()==b
(work/(job+'.ok')).write_text(digest)
print(file,job,digest)
CHECKMERCHANT
)
run_merchant78(){
    local folder=/tmp/oro-f4-v1/v78-build/merchant/$1
    mkdir -p "$folder"
    if test -f "$folder/$2.ok";then return 0;fi
    if python3 -IB - "$1" "$2" <<< "$merchant" > "$folder/$2.log" 2>&1;then echo done "$1" "$2";else echo failed "$1" "$2";tail -9 "$folder/$2.log"|cut -c1-150;return 1;fi
}
export merchant
export -f run_merchant78
for part in fraction challenge transfer syntax verbatim baskets nested replies subtotal split;do for file in source distribution;do echo "$file" "$part";done;done | xargs -P 2 -n2 bash -c 'run_merchant78 "$0" "$1"'
```

```bash
python3 -IB - <<'MERCHANTS78'
from pathlib import Path
import json
folder=Path('/tmp/oro-f4-v1/v78-build/merchant')
out=Path('forks/fork_4/analysis/v78-build/out')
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
