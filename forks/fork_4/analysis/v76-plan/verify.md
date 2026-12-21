# Check the archived measurements

Run from the private ORO Git root with the v75 checkout and this lab present. This block reads the archives and rebuilds source bytes in memory. It verifies all saved digests and the per-panel decisions. It does not launch a shop or the peer comparison. See [the full experiments](replay.md) for regeneration. Only when creating a **new** evidence set in a disposable checkout, add `--write` after the lone dash, then repeat unmodified.

```bash
python3 -IB - <<'VERIFY76'
from pathlib import Path
import ast,sys,re,hashlib,subprocess,json
from statistics import median
assert __debug__
root=Path('forks/fork_4')
lab=root/'analysis/v76-plan'
z=lab/'out'
def read(p):return json.loads(p.read_bytes())
def get(k):return read(z/(k+'.json'))
def digest(b):return hashlib.sha256(b).hexdigest()
def at(rev,path):
    b=subprocess.check_output(['git','show',rev+':'+str(path)])
    assert b==path.read_bytes(),path
    return b
freeze='5d93f852e9d85c157a883da0fcf3e5a49dc4dc1e'
src='04fb41f756f1d018e78774f778d8f0fe1c7e5d4f'
dist='131788965eeb331268cbea5f030a786642490039'
raw=at(freeze,root/'agent_v75.py')
assert raw==at(src,root/'agent.py')==at(dist,root/'dist/agent.py')
record=json.loads(at(freeze,root/'agent_v75.json'))
assert record['build_commit']=='2385114d81fe199f3cafe5f0b29d610158a91d1e' and record['version']==75
assert record['artifact']==dict(bytes=len(raw),sha256=digest(raw))
assert not record['paid_evaluations'] and not record['submissions']
b=root/'analysis/v75-build/out'
manifest=at(dist,b/'verified.json')
old=json.loads(manifest)
assert old['identity']==record['artifact'] and old['source']==src and old['release']=='hold'
assert len(old['evidence'])==262 and all(digest((b/k).read_bytes())==h for k,h in old['evidence'].items())
for p in (b/'gate.json',root/'dist/gate-v75.json'):
    g=json.loads(at(freeze,p))
    assert g['ok'] and g['compared']>=519 and g['artifact_sha256']==digest(raw)
recipe=(lab/'replay.md').read_bytes()
parts={name:(kind,body)for name,kind,body in re.findall(r"^### (\w+)\n\n\x60{3}(python|bash)\n(.*?)\n\x60{3}",recipe.decode(),re.S|re.M)}
assert len(parts)==55
for n,(kind,body) in parts.items():
    if kind=='python':compile(body,n,'exec')
    else:subprocess.run(['bash','-n'],input=body.encode(),check=True)
m={}
exec(parts['common'][1].replace('out.mkdir(parents=True,exist_ok=True)',''),m)
ids=get('variants')
assert len(ids)==23 and ids['V']==record['artifact']
for k,stamp in ids.items():
    data=m['trial'](k)
    assert stamp==dict(bytes=len(data),sha256=digest(data))
    compile(data,k,'exec')
selected='SIXY'
trial=m['trial'](selected)
assert ids[selected]==dict(bytes=899991,sha256='b5172a446d78e609002d37b513f277a28abc0843f5b4185bd15d003c97ead7eb')
assert len(trial)<900000 and {k for k,x in ids.items()if x['bytes']>=900000}=={'I','J'}
assert m['v'].method_changes(raw,trial)==['CartGate.message_evidence','HrCore.deferred_offer','Runtime.act']
for k in ('SIX','SIXY'):
    o,g=get('origin-'+k),get('scan-'+k)
    assert o['static_checks_pass'] and o['team']['comparisons']>=210 and not o['team']['unique_unexplained_matches']
    assert g['ok'] and g['disposable'] and g['arm']==k and g['compared']>=519
    assert g['artifact_sha256']==o['sha256']==ids[k]['sha256'] and o['bytes']==ids[k]['bytes']
arms=['V','S','SJXY','SB',selected]
def values(row,keys):return tuple(row[k]for k in keys.split())
def same(d):return len({json.dumps(x,sort_keys=True) for x in d.values()})==1
def check_payment(k,n,counts):
    r=get(k)['arms']
    for tag,target in counts.items():
        t=r[tag]
        assert values(t,'n unjustified fulfilled closed models')==(n,*target,1854),(k,tag)
        if k=='proofY':assert t['loss']==[] and t['exits']==0
check_payment('fresh',180,dict(V=(78,84,162),CI=(66,84,150),CN=(66,78,144),CP=(54,72,126)))
check_payment('proofY',180,{k:(72,84,156) if k==selected else (78,84,162)for k in arms})
assert [len(get('fresh')['arms'][k]['loss'])for k in ('CP','CN')]==[12,6]
q=get('proofY')
assert len(q['control'])==180 and len(q['arms'][selected]['changed'])==6
for k,row in q['arms'][selected]['changed'].items():
    assert q['control'][k][0]=='BQPP' and row[0]=='BQP' and row[1]is False
    assert q['control'][k][2]['unsupported']==1 and row[2]['unsupported']==0
    assert row[2]['charges']==q['control'][k][2]['charges']==1
assert len(get('protocol')['arms']['CI']['loss'])==18 and len(get('narrow')['arms']['CIL']['loss'])==36
for tag in arms:
    rec=get('narrowY')['arms'][tag]
    stats=rec['summary']
    selected_case=tag==selected
    assert values(stats,'n fulfilled contacts calls exits')==(432,117,432,4005,18)
    assert values(stats,'unsupported requests closures')==((291,813,408) if selected_case else (306,828,423))
    assert not rec['loss'] and len(rec['changed'])==(15 if selected_case else 0)
    assert all(x.split('/')[-1]in ('basic','deny','fee','short4','short5') for x in rec['changed'])
    q=get('replyY')['arms'][tag]
    assert values(q,'n fulfilled unsupported')==(36,3,6 if selected_case else 15) and not q['loss']
    t=get('visitsY')[tag]
    assert sum(x['post_calls'] for x in t.values())==477
    assert sum(len(x['repeats'])for x in t.values())==(36 if selected_case else 39)
    assert sum(x['open']for x in t.values())==(21 if selected_case else 18)
    if tag in ('V','S',selected):
        assert [sum(x[k] for x in t.values()) for k in ('n','correct','kept','calls','contacts')]==[219,132,69,1917,222]
        assert not any(x['loss'] or x['gain'] for x in t.values())
    if selected_case:
        for x in t.values():
            assert set(x['changed'])=={'confirm','confirm_edit'}
            assert x['endpoints']['confirm'][:2]==['BQP',False] and x['endpoints']['confirm_edit'][0]=='BQPBP'
    r=get('unseenY')['results'][tag]
    assert values(r['stats'],'n second contacts models closed')==(171,111 if selected_case else 129,171,1206,129 if selected_case else 147)
    assert len(r['changes'])==(18 if selected_case else 0)
assert len(get('replyY')['arms']['SIX']['loss'])==3
for k in ('forms','formsY','equivalence'):
    d=get(k)
    assert d['n']==5712 and same(d['digests'])
assert same(get('extraY')) and get('extraY')[selected]['n']==300
assert same(get('rerunY')) and get('rerunY')[selected]['n']==96
assert same({k:r['digest']for k,r in get('termsY')['arms'].items()})
assert values(get('termsY')['arms'][selected],'n ok models contacts')==(111,48,1059,138)
quotes=get('quotes')['arms']
assert [quotes[k]['right']for k in ('V','Q','CK')]==[54,75,78] and len(quotes['Q']['loss'])==6 and not quotes['CK']['loss']
for k,n in dict(recheck75=103,payProbe75=72,charge75=63,speech75=84,live75=60).items():
    panel=get('preserveY')[k]['checked']
    assert same(panel) and panel[selected]['n']==n
for k,grade in dict(hold75=(87,60,807),transfer75=(72,36,738),renew75=(96,76,252)).items():
    panel=get('choices')[k]
    assert len({x['digest']for x in panel.values()})==1
    assert values(panel[selected]['stats'],'n right calls')==grade
groups=get('finance')['groups']
assert len(groups)==16 and sum(r['n']for r in groups.values())==2232
files=set()
for k in ('finance','safety','protection'):
    t=get(k)
    assert t['groups']==groups and t['grammar']['n']==6912
    assert not files.intersection(t['reports'])
    files.update(t['reports'])
    for file,h in t['reports'].items():assert digest((z/file).read_bytes())==h
    for a in t['arms']:
        for name,prop in groups.items():
            r=get('fin-'+name+'-'+a)
            assert not r['changed'] and r['digest']==prop['common_digest'] and r['n']==prop['n'] and r['sha256']==ids[a]['sha256']
        assert t['grammar']['facts'][a]==get('finance')['grammar']['facts']['V']
assert len(files)==179 and files=={p.name for p in z.glob('fin-*.json')}
assert get('final-history')['pin']==ids[selected]['sha256']
assert get('history')['unchanged']==get('selected-history')['unchanged']==get('final-history')['unchanged']
history=get('final-history')['unchanged']['history']
assert history['n']==540 and values(history['verdicts'],'correct_order correct_decline false_decline unfinished')==(331,88,115,6)
assert get('basket')==get('ownerCheck')==get('ownersY')
assert get('dispatch')==get('finalDispatch')==get('dispatchY')
r=get('dispatchY')['summary']['typed']
assert values(r,'n ok same identical')==(76,76,76,76) and r['approval']=={'0':2,'1':21}
assert get('fieldPolicy')['stats']['missing']=={'allow-fit':73,'stop-wrong':3}
r=get('languageY')
assert same(r['proof']) and len(r['probes'])==417 and r['summary']==dict(missing=30,resolved=12,pending=6)
assert r['stats']['has_conflict']['correct_order']==11 and r['stats']['incomplete']['correct_order']==6
multi=get('multiY')
assert multi['passes']==3
for k,r in multi['arms'].items():
    assert len(r)==42 and [sum(x[q]for x in r.values()) for q in ('calls','messages','finished')]==[351,48,36 if k==selected else 39]
chain=get('chainsY')
assert len(chain['samples_ns'])==12
for k in arms:
    a=chain['arms'][k]
    assert a['pin']==ids[k] and a['n']==31 and a['digest']==chain['arms']['V']['digest']
for k in ('cpu','wall'):
    change=median((r[selected][k]-r['V'][k])/6000000 for r in chain['samples_ns'])
    assert change==chain['delta_ms'][k] and change<20
evidence={p.name:digest(p.read_bytes())for p in sorted(z.glob('*.json'))if p.name!='verified.json'}
assert len(evidence)==231,len(evidence)
result=dict(revision=freeze,source=src,build=dist,manifest=digest(manifest),recipe=digest(recipe),checker=digest((lab/'verify.md').read_bytes()),selected=selected,
    candidate=ids[selected],frozen=ids['V'],usable=899999-len(trial),variants=ids,financial={k:x['n']for k,x in groups.items()},
    evidence=evidence,release='hold',submitted=False,paid=False)
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
assert get('verified')==result
print(len(evidence),result['candidate'],result['release'])
VERIFY76
```
