# Verify frozen v76 and the v77 experiments

Run in Bash from the private ORO Git root with v76 on both working paths and this lab present. This checks archived measurements, regenerates the source variants in memory and verifies the actual decision. To create a fresh manifest in a disposable copy after [running the panels](replay.md), add `--write` after the lone dash and repeat the original command. The default check only reads files.

```bash
python3 -IB - <<'VERIFY77'
from pathlib import Path
import ast,sys,re,hashlib,subprocess,json
from statistics import median
assert __debug__
root=Path('forks/fork_4')
lab=root/'analysis/v77-plan'
z=lab/'out'
def read(p):return json.loads(p.read_bytes())
def get(k):return read(z/(k+'.json'))
def digest(b):return hashlib.sha256(b).hexdigest()
def at(rev,path):
    b=subprocess.check_output(['git','show',rev+':'+str(path)])
    assert b==path.read_bytes(),path
    return b
freeze='57417933ec67a48361fb8c5667eedfe7a0bec6e7'
src='6d0c43519d196b457087db8c05cacd02b56d98f4'
dist='5cc69d82c98a74685e6fe1d4b8421740610e8bec'
raw=at(freeze,root/'agent_v76.py')
assert raw==at(src,root/'agent.py')==at(dist,root/'dist/agent.py')
record=json.loads(at(freeze,root/'agent_v76.json'))
assert record['build_commit']==dist and record['version']==76
assert record['artifact']==dict(bytes=len(raw),sha256=digest(raw))
assert not record['paid_evaluations'] and not record['submissions']
b=root/'analysis/v76-build/out'
manifest=at(dist,b/'verified.json')
old=json.loads(manifest)
assert old['identity']==record['artifact'] and old['source']==src and old['release']=='hold'
assert len(old['evidence'])==262 and all(digest((b/k).read_bytes())==h for k,h in old['evidence'].items())
for p in (b/'gate.json',root/'dist/gate-v76.json'):
    g=json.loads(at(freeze,p))
    assert g['ok'] and g['compared']>=521 and g['artifact_sha256']==digest(raw)
recipe=(lab/'replay.md').read_bytes()
parts={name:(kind,body)for name,kind,body in re.findall(r"^### (\w+)\n\n\x60{3}(python|bash)\n(.*?)\n\x60{3}",recipe.decode(),re.S|re.M)}
assert len(parts)==27
for n,(kind,body) in parts.items():
    if kind=='python':compile(body,n,'exec')
    else:subprocess.run(['bash','-n'],input=body.encode(),check=True)
m={}
exec(parts['common'][1].replace('out.mkdir(parents=True,exist_ok=True)',''),m)
ids=get('variants')
assert len(ids)==32 and ids['V']==record['artifact']
for k,stamp in ids.items():
    data=m['trial'](k)
    assert stamp==dict(bytes=len(data),sha256=digest(data))
    compile(data,k,'exec')
selected='PRAJ'
trial=m['trial'](selected)
assert ids[selected]==dict(bytes=899997,sha256='fc068883ca3d759135f68de80a096397c27b57004988bf854b2e9f78e240911a')
assert len(trial)<900000 and {k for k,x in ids.items()if x['bytes']>=900000}==set('D E H J K L N PRAH PRE PRN T U W'.split())
assert m['v'].method_changes(raw,trial)==['CartGate.payment_warning','CartGate.quote_matches','CartGate.required_payment_exit','CartGate.send_allowed','HrCore.deferred_offer']
for k in ('PRAE','PRAJ'):
    o,g=get('origin-'+k),get('scan-'+k)
    assert o['static_checks_pass'] and o['team']['comparisons']>=210 and not o['team']['unique_unexplained_matches']
    assert g['ok'] and g['disposable'] and g['arm']==k and g['compared']>=521
    assert g['artifact_sha256']==o['sha256']==ids[k]['sha256'] and o['bytes']==ids[k]['bytes']
from collections import Counter
def values(row,keys):return tuple(row[k]for k in keys.split())
def same(d):return len({json.dumps(x,sort_keys=True) for x in d.values()})==1
def pair(key):
    a=get(key)['arms']
    assert a['V']==a[selected],key
    return a['V']
def prior(name):
    return json.loads(at(m['plan'],m['p']/'out'/(name+'.json')))
assert old['jobs_per_file']==191 and len(old['physical'])==17
challenge=read(b/'challenge.json')
assert challenge['pin']==digest(raw)
c=challenge['results']
assert c['source']==c['distribution'] and not c['source']['loss']
assert len(c['source']['changed'])==27
assert values(c['source']['stats'],'n second unsupported ack retry exit closed')==(390,273,153,90,30,30,318)
assert values(c['old']['stats'],'n second unsupported ack retry exit closed')==(390,300,180,90,30,30,345)
res=challenge['base']|c['source']['delta']
counter=Counter(k.split('/')[-1]for k,r in res.items()if r['unsupported'])
assert counter==dict.fromkeys('cached mix old_time prior property status tag with_note zero'.split(),15)|dict(change=9,missing=9),counter
for k,n in dict(P=899900,R=899941,A=899967,PR=899850,PRA=899826,PRAE=899976,PRAJ=899997).items():assert ids[k]['bytes']==n
ab=get('ablation')
assert len(ab)==8 and same(ab) and values(ab['V'],'exit_cases money_cases recognized bounds')==(1344,260,396,80)
facts=get('boundaries')
assert facts['V']==facts['PRA'] and len({r['defaults']for r in facts.values()})==1
assert all(r['n']==6912 for r in facts.values()) and facts[selected]['changed']=={'plain':256,' now':256}
assert len(facts['PRAH']['changed'])==4 and ids['PRAH']['bytes']==900005
for name,n,ok,new,valid,calls,contacts in [('quotes',123,54,78,42,870,99),('names',195,113,154,91,1271,176)]:
    panel=get(name)
    ref=panel['base']
    data=panel['arms']
    assert data['V']['right']==ok and data[selected]['right']==new and not data[selected]['loss']
    assert len(ref)==n and len(data[selected]['delta'])==len(data[selected]['gain'])==new-ok
    assert all(not ref[k]['pass_check'] and ref[k]['flow']=='BQP' and r['flow']=='BX' and r['pass_check']
               and r['calls']==ref[k]['calls']+5 for k,r in data[selected]['delta'].items())
    for arm,a in data.items():
        rows=ref|a['delta']
        assert len(rows)==n and sum(r['pass_check']for r in rows.values())==a['right']
        assert sorted(a['gain'])==sorted(k for k,r in rows.items()if r['pass_check'] and not ref[k]['pass_check'])
        assert sorted(a['loss'])==sorted(k for k,r in rows.items()if not r['pass_check'] and ref[k]['pass_check'])
        if arm in ('V',selected):
            g=a['right']-ok
            assert sum(r['calls']for r in rows.values())==calls+5*g
            assert sum(r['flow'].count('Q')for r in rows.values())==contacts-g
            assert sum(r['flow'].endswith('P')and r['pass_check']for r in rows.values())==valid
    if name=='quotes':
        assert all(not data[k]['delta'] for k in ('P','R','A','PR','PRA'))
        assert [len(data[k]['loss'])for k in ('G','F','PRK','PRD','PRAE')]==[6,12,0,0,0]
    else:
        assert [len(data[k]['loss'])for k in ('G','F','PRK','PRD','PRAE')]==[21,30,12,9,0]
        assert data['PRAE']['right']==149 and data[selected]['closed']==195
a=get('reserved')
assert a['passes']==3 and len(a['tasks'])==len(a['control'])==240
for arm,ok,bad,calls,contacts in [('V',114,126,1454,234),('PRAE',168,72,1724,180),(selected,180,60,1784,168)]:
    r=a['arms'][arm]
    rows=a['control']|r['delta']
    assert not r['loss'] and len(r['gain'])==ok-114
    assert all(not v['paid'] and v['ok'] and v['calls']==a['control'][k]['calls']+5 for k,v in r['delta'].items())
    assert values(r['stats']['all'],'n ok correct_order unauthorized contacts closed calls')==(240,ok,60,bad,contacts,240,calls)
    assert sum(v['ok']for v in rows.values())==ok and sum(v['paid']and v['ok'] for v in rows.values())==60
    assert all(r['stats'][str(i)]['correct_order']==15 for i in range(4))
assert Counter(k.split('/')[-1]for k,v in rows.items()if not v['ok'])==dict.fromkeys('third named thousands unit_first upper_now'.split(),12)
for key,tag,repair,repeat in [('adaptive',selected,492,492),('reopen','PRAJZ',492,492),('cache','PRAJZM',384,708),('once','PRAJZMOnce',384,519)]:
    panel=get(key)['arms']
    assert panel['V']['n']==126 and not panel[tag]['loss'] and not panel[tag]['harm']
    for mode,calls in [('repeat',repeat),('repair',repair)]:
        assert values(panel['V']['stats'][mode],'n permitted unsupported calls')==(63,36,27,357)
        assert values(panel[tag]['stats'][mode],'n permitted unsupported calls closed')==(63,63 if calls==384 else 36,0,calls,63)
        assert panel[selected]['stats'][mode]['calls']==492
paths=get('paths')
for k in ('V',selected,'PRAJZ'):
    x=paths[k]['repair/less']
    assert len(x['proposed'])==sum(r[1]=='GATE' for r in x['calls'])==1
    assert (x['path'],len(x['calls']))==(('BQP',6) if k=='V' else ('BX',11))
    assert next(t for t in x['events']if t['method']=='quote_matches')['result']==(k=='V')
v=get('visitsY')
assert v['V']==prior('visitsY')['SIXY']
for k,g in v[selected].items():
    assert not g['loss'] and g['gain']==['pay_unit_case'] and g['repeats']==v['V'][k]['repeats']
    assert len(g['repeats'])==12 and values(g,'n correct kept post open contacts calls')==(73,45,23,21,7,73,644)
assert values(pair('clock')['stats'],'n bad_step unsupported ack retry')==(96,24,72,12,6)
assert [len(get('clock')['arms'][k]['loss']) for k in ('PRT','PRW','PRAN')]==[12,3,0]
assert values(pair('aftermath'),'n fulfilled unjustified closed')==(180,90,90,180)
assert len(get('aftermath')['arms']['PRAN']['loss'])==6
assert values(pair('proofY'),'n fulfilled unjustified closed')==(180,84,72,156)
assert values(pair('narrowY')['summary'],'n fulfilled unsupported closures')==(432,117,291,408)
assert values(pair('termsY'),'n ok models contacts')==(111,48,1059,138)
cart=get('cart_modes')
assert cart['V']['rows']==cart[selected]['rows']
for k,n,g,l in [('V',43,0,0),('local',50,7,0),('global',44,11,10)]:
    assert len(cart[k]['rows'])==98 and cart[k]['summary']['ok']==n and (len(cart[k]['gain']),len(cart[k]['loss']))==(g,l)
assert cart['global']['summary']['unasked']==13 and cart['local']['summary']['wrong']==12
modes=pair('ownership')
assert [values(modes[k],'n pending stale glossy') for k in ('base','restore','separate')]==[(72,3,0,7),(72,32,30,7),(72,61,0,8)]
for k,n in dict(recheck75=103,payProbe75=72,charge75=63,speech75=84,live75=60).items():
    panel=get('preserveY')[k]['checked']
    assert same(panel) and panel[selected]['n']==n
for k,grade in dict(hold75=(87,60,807),transfer75=(72,36,738),renew75=(96,76,252)).items():
    panel=get('choices')[k]
    assert len({x['digest']for x in panel.values()})==1 and values(panel[selected]['stats'],'n right calls')==grade
groups=prior('finance')['groups']
assert len(groups)==16 and sum(r['n']for r in groups.values())==2232
grammar=get('fin-exact-grammar')
assert grammar['n']==6912 and grammar['facts']['V']==prior('finance')['grammar']['facts']['V']
for arm in ('V','PRAE',selected):
    assert grammar['facts'][arm]==grammar['facts']['V'] and grammar['sha256'][arm]==ids[arm]['sha256']
    for name,prop in groups.items():
        r=get('fin-'+name+'-'+arm)
        assert not r['changed'] and r['digest']==prop['common_digest'] and r['n']==prop['n'] and r['sha256']==ids[arm]['sha256']
assert len(list(z.glob('fin-*.json')))==49
history=get('final-history')
assert history['pin']==ids[selected]['sha256'] and history['unchanged']==prior('final-history')['unchanged']
assert values(history['unchanged']['history']['verdicts'],'correct_order correct_decline false_decline unfinished')==(331,88,115,6)
multi=pair('multiY')
assert get('multiY')['passes']==3 and len(multi)==42 and [sum(x[q]for x in multi.values()) for q in ('calls','messages','finished')]==[351,48,36]
chain=get('chainsY')
assert len(chain['samples_ns'])==12
for k in ('V',selected):
    a=chain['arms'][k]
    assert a['pin']==ids[k] and a['n']==31 and a['digest']==chain['arms']['V']['digest']
for k in ('cpu','wall'):
    change=median((r[selected][k]-r['V'][k])/6000000 for r in chain['samples_ns'])
    assert change==chain['delta_ms'][k] and change<20
evidence={p.name:digest(p.read_bytes())for p in sorted(z.glob('*.json'))if p.name!='verified.json'}
assert len(evidence)==77,len(evidence)
result=dict(revision=freeze,source=src,build=dist,manifest=digest(manifest),recipe=digest(recipe),checker=digest((lab/'verify.md').read_bytes()),selected=selected,
    candidate=ids[selected],frozen=ids['V'],usable=899999-len(trial),variants=ids,financial={k:x['n']for k,x in groups.items()},
    evidence=evidence,release='hold',submitted=False,paid=False)
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
assert get('verified')==result
print(len(evidence),result['candidate'],result['release'])
VERIFY77
```
