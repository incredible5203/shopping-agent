# Verify the v81 decision

Use the [frozen v80 checkout](../../agent_v80.json) and the committed experiment directory. This read-only check verifies the two physical files, reconstructs the trial and checks every decision input. For a fresh measurement use [the replay](replay.md), copy all 34 outputs into an empty out directory and add `--write` after the Python standard input argument once. Raw timings and peer inventories can change between runs.

```bash
python3 -IB - <<'CHECK81'
from pathlib import Path
import ast,sys,csv,subprocess,re,hashlib,json
from statistics import median
from collections import Counter
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
lab=root/'analysis/v80-build'
p=root/'analysis/v81-plan'
z=p/'out'
def get(k):return json.loads((z/(k+'.json')).read_bytes())
def rows(k):
    with (z/(k+'.csv')).open()as f:return list(csv.DictReader(f))
def sha(b):return hashlib.sha256(b).hexdigest()
def pinned(file,rev):
    b=file.read_bytes()
    assert b==subprocess.check_output(['git','show',rev+':'+str(file)]),file
    return b
src='fb1fef643352509c1e0c9239bc88498549fcb925'
build='98b1931978abf941b7e18aa79a518bed03f83cdb'
freeze='2033d39111a1b20037f269a6985607a0cf105686'
base=pinned(root/'agent_v80.py',freeze)
assert base==pinned(root/'agent.py',src)==pinned(root/'dist/agent.py',build)
assert sha(base)=='2aff026ee8325c40fde0f75bac3cfde463b6011b4e58cd983ecfd386651e5787' and len(base)==899974
proof=json.loads(pinned(lab/'out/verified.json',build))
archive=json.loads(pinned(root/'agent_v80.json',freeze))
gate=json.loads(pinned(root/'dist/gate-v80.json',freeze))
assert gate['ok'] and gate['artifact_sha256']==sha(base) and gate['compared']==525
assert archive['artifact']==proof['identity']==dict(bytes=899974,sha256=sha(base))
assert archive['build_commit']==build and not archive['paid_evaluations']and not archive['submissions']
assert len(proof['evidence'])==286 and proof['release']=='hold'
for name,h in proof['evidence'].items():assert sha((lab/'out'/name).read_bytes())==h,name
for name,h in proof['recipes'].items():assert sha((lab/name).read_bytes())==h
doc=(p/'replay.md').read_bytes()
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.decode(),re.S|re.M))
jobs=re.search(r"^jobs='([^']+)'",doc.decode(),re.M)[1].split()
assert len(jobs)==len(set(jobs))==26 and set(cells)=={'common',*jobs}
for k in jobs:compile(cells['common']+'\n'+cells[k],k,'exec')
env={}
exec(cells['common'],env)
trial=env['trial']
assert env['base']==base and env['freeze']==freeze and trial('V')==base
variants=get('identity')['arms']|get('search')['arms']
for tag,r in variants.items():
    raw=trial(tag)
    assert r==dict(bytes=len(raw),sha=sha(raw),usable=899999-len(raw)),tag
candidate=trial('JDC')
pin=sha(candidate)
assert pin=='ed0ae5cd4b38b5672b799a20dee890e306a7f28a4c02943823f194ad3d9a65ad' and len(candidate)==899976
def methods(b):
    return {c.name+'.'+f.name:ast.dump(f) for c in ast.parse(b).body if isinstance(c,ast.ClassDef) for f in c.body if isinstance(f,ast.FunctionDef)}
m,n=methods(base),methods(candidate)
assert m.keys()==n.keys() and len(m)==1242
changed=sorted(k for k in m if m[k]!=n[k])
assert changed==get('search')['changed'] and len(changed)==5
assert variants['D']['usable']<0 and variants['DC']['usable']<0 and variants['J']['bytes']==899745
for tag in ('JDC','KPD'):
    a=get('origin-'+tag)
    assert a['sha256']==sha(trial(tag)) and a['team']['comparisons']>=214
    assert a['static_checks_pass']==(tag=='JDC') and a['team']['unique_unexplained_matches']==int(tag=='KPD')
    assert all(not a['delta'][k] for k in ('newly_unreachable','added_or_changed_without_static_path','new_self_method_collisions'))
s=get('search')['results']
assert s['JDC']==s['V']==s['J'] and [s['V'][k]for k in ('n','opened','edges','ran','limited')]==[600,1200,15,233,318]
assert all(a['n']==768 and a['errors'] for a in get('identity')['shared'])
graph=get('graph')
assert graph['source']==sha(base) and graph['counts']==dict(fields=694,functions=1441,bindings=20667,access=5379,dispatch=5852,receivers=6139,observed=1888,observed_calls=1325)
assert [graph[k]for k in ('multiple','cross','fields_with_uses','item_functions','item_sites')]==[300,398,567,75,154]
assert len(rows('bridges'))==694 and len(rows('item-sites'))==154 and len(rows('history'))==243
assert len(rows('affected'))==33 and set(changed)<={r['function'] for r in rows('affected')}
for mode,v in [('single',[540,331,88,115,6]),('group',[163,48,0,109,6])]:
    h=[r for r in rows('history')if r['axis']=='lines'and r['mode']==mode]
    assert [sum(int(r[k])for r in h)for k in ('n','correct_order','correct_decline','false_decline','open')]==v
assert len([r for r in rows('history')if r['axis']=='world'and r['mode']=='single'])==18
variants_seen=set()
totals={}
visits=rows('visits')
assert len(visits)==len({(r['panel'],r['id'])for r in visits})==1542
for panel,size,gains,valid,bad,before,after in [
    ('approval',84,21,30,12,606,627),('speech',288,81,99,45,1839,2163),
    ('binding',180,81,72,0,1101,1371),('stores',240,12,90,27,1810,1858),
    ('holdout',144,54,45,9,924,1104),('ambiguity',144,30,36,42,978,1086),
    ('grammar',462,180,None,0,0,0)]:
    result=get(panel)
    control=result['base']
    t=result['arms']['JDC']
    assert len(control)==size and t['sha']==pin and not t['loss']and not t.get('harm')
    delta=t['delta']
    assert set(delta)==set(t['gain'])and len(delta)==gains
    if panel=='grammar':assert len(t['bad'])==24
    for tag,a in result['arms'].items():
        variants_seen.add(tag)
        assert a['sha']==sha(trial(tag))
    ledger=[r for r in visits if r['panel']==panel]
    assert len(ledger)==size
    for r in ledger:
        k=r['id']
        old=control[k]
        new=delta.get(k,old)
        assert int(r['ok_after'])-int(r['ok_before'])==int(k in delta)
        assert int(r['paid_after'])<=int(r['paid_before'])
        for suffix,x in [('before',old),('after',new)]:
            if panel=='grammar':
                paid=x['v'][0]
                ok=paid==x['want']
                calls=contacts=0
            elif panel=='approval':
                paid='P'in x['path']
                ok=paid==x['want']
                assert x['finished']
                calls=x['models']
                contacts=x['path'].count('Q')
            else:
                paid=x['paid']
                ok=x['ok']
                assert x['closed']
                calls,contacts=x['calls'],x['contacts']
            assert r[suffix]==x.get('path','')
            assert [int(r[j+'_'+suffix])for j in ('ok','paid','calls','contacts')]==[ok,paid,calls,contacts]
        assert int(r['contacts_after'])==int(r['contacts_before'])
        if k not in delta:assert old==new
    assert sum(int(x['calls_before'])for x in ledger)==before and sum(int(x['calls_after'])for x in ledger)==after
    right=sum(int(x['paid_after'])*int(x['ok_after']) for x in ledger)
    wrong=sum(int(x['paid_after'])*(1-int(x['ok_after'])) for x in ledger)
    if valid is not None:assert right==valid and wrong==bad
    totals[panel]=dict(n=size,gains=gains,loss=0,correct_before=sum(int(x['ok_before'])for x in ledger),
        correct_after=sum(int(x['ok_after'])for x in ledger),supported=right,wrong=wrong,calls_before=before,calls_after=after)
assert len(rows('coverage'))==48
for s in rows('coverage'):
    cells0=[r for r in visits if all(s[k]==r[k]for k in ('panel','shop','mode'))]
    assert len(cells0)==int(s['n']) and all(int(s[k])==0 for k in ('loss','new_order'))
    for k in ('ok_before','ok_after','paid_before','paid_after','calls_before','calls_after','contacts_before','contacts_after'):
        assert sum(int(r[k])for r in cells0)==int(s[k])
    assert int(s['gain'])==int(s['ok_after'])-int(s['ok_before'])
assert len(get('binding')['arms']['JD']['loss'])==27
assert len(get('ambiguity')['arms']['JDCX']['loss'])==12
assert len(get('speakers')['arms']['KPT']['loss'])==27 and len(get('speakers')['arms']['KPF']['loss'])==18
assert len(get('authority')['arms']['A']['loss'])==24 and len(get('authority')['arms']['W']['loss'])==18 and len(get('authority')['arms']['B']['loss'])==3
assert len(get('authority')['arms']['A']['cache_changes'])==15
assert not get('approval')['arms']['JDC']['cache_changes']
assert len([k for k in get('approval')['arms']['JDC']['gain'] if k.startswith('old/')])==9
assert len(get('newshops')['arms']['U']['loss'])==6 and len(get('newshops')['arms']['U']['harm'])==9
for name in ('binding','approval'):
    d=get(name)
    assert not d['arms']['J']['delta']and d['arms']['DC']['delta']==d['arms']['JDC']['delta']
a=get('binding')
assert all(r['events']for r in a['base'].values())
assert a['arms']['JDC']['delta']['0/old-yes/plain']['events'][-1]['has_consent'] is False
assert a['base']['0/current-last/plain']['events'][-1]['has_consent'] is True
assert not any('current-last' in k for k in a['arms']['JDC']['delta'])
for item in get('cost2').values():
    assert all(len(t)==12 for t in item['ns'].values())
    assert item['delta']==median(item['ns']['JDC'])-median(item['ns']['V'])<20000000
assert get('active-history')['pin']==pin and get('active-history')['unchanged']==get('lazy-history')['unchanged']
assert get('active-history')['unchanged']['history']['verdicts']==dict(correct_order=331,correct_decline=88,false_decline=115,unfinished=6)
assert {k:v['n']for k,v in get('carry').items()}==dict(chosen=192,currencyWords=63,cuts=90,four=6,junction=135,**{'reply-four':6})
for k,old,counts in [('active-payment','lazy-payment',[390,318,90,30,153]),('activeclock','lazyclock',[96,90,12,6,72])]:
    rec=get(k)
    a=rec.get('arms',rec)['JDC']
    b=get(old)
    assert not a['loss']and not a['changed']and a['digest']==b.get('arms',b)['KPD']['digest']
    assert [a['stats'][i] for i in ('n','closed','ack','retry','unsupported')]==counts
revisions=get('reactivation')
assert revisions['arms']['V']==revisions['arms']['JDC']and len(revisions['base'])==432
assert revisions['arms']['JDC']['wrong']==176 and len(revisions['arms']['JDC']['unsafe'])==28
lock=get('locked')
assert lock['revision']==freeze and lock['source']==sha(base)
assert lock['checks']=={k:env['digest'](get(k))for k in ('approval','holdout','search')}
expected=set('active-history active-payment activeclock ambiguity approval authority binding carry clauses cost cost2 envelopes grammar graph holdout identity lazy-history lazy-payment lazyclock locked newshops origin-JDC origin-KPD reactivation search speakers speech stores'.split())
expected={k+'.json'for k in expected}|{k+'.csv'for k in 'affected bridges coverage history item-sites visits'.split()}
assert {f.name for f in z.iterdir()if f.name!='verified.json'}==expected
evidence={k:sha((z/k).read_bytes())for k in sorted(expected)}
record=dict(source=src,distribution=build,freeze=freeze,baseline=sha(base),trial='JDC',candidate=dict(**variants['JDC'],changed=changed),panels=totals,recipe=sha(doc),evidence=evidence,release='hold',paid=False,submitted=False)
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(record,sort_keys=True,indent=2)+'\n')
assert get('verified')==record
print(len(evidence),pin,totals)
CHECK81
```
