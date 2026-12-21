# Verify the fork_4 v79 decision

Run at the private repository root. This check is read-only. It reopens the v78 freeze and the verified distribution, rebuilds every in-memory trial from its recipe and checks the raw evidence, decisions, support, timing and lineage. It needs no merchant credentials. The [experiment launcher](replay.md) writes new runs under /tmp. Keep the recorded outcomes for comparison. Compare timings by distribution and guard the observed decisions.

To create the initial manifest for a separate, newly measured study, first check the new outputs and copy only the 43 named data files to its output directory. Add `--write` after the Python standard input dash for that initial run. Leave the recorded study intact.

```bash
python3 -IB - <<'VERIFY79'
from pathlib import Path
import subprocess,sys,json,hashlib,csv,re,ast,statistics
from collections import Counter
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
study=root/'analysis/v79-plan'
lab=root/'analysis/v78-build'
out=study/'out'
def sha(b):return hashlib.sha256(b).hexdigest()
def get(k):return json.loads((out/(k+'.json')).read_bytes())
def at(p,h):
    b=p.read_bytes()
    assert b==subprocess.check_output(['git','show',h+':'+str(p)])
    return b
def table(k):
    with (out/(k+'.csv')).open()as f:return list(csv.DictReader(f))
freeze='22adbd4bd4aee1d8be3612b6e66c9581e745a539'
dist='cc0b5962c0c2df0d2b66027cf8631780674d2635'
raw=at(root/'agent_v78.py',freeze)
assert raw==at(root/'agent.py',freeze)==at(root/'dist/agent.py',dist)
record=json.loads(at(root/'agent_v78.json',freeze))
build=json.loads(at(lab/'out/verified.json',dist))
assert record['build_commit']==dist and build['identity']==record['artifact']==dict(bytes=len(raw),sha256=sha(raw))
assert len(raw)==899593 and sha(raw)=='9966430086529a7fd4ed426a0f907d987c15a1efc85a9a124f39e0f8d1abf01b'
assert all(sha((lab/'out'/name).read_bytes())==h for name,h in build['evidence'].items())
for k in ('gate-v78.json',):
    report=json.loads(at(root/'dist'/k,freeze))
    assert report['ok'] and report['artifact_sha256']==sha(raw)
doc=study/'replay.md'
cells=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc.read_text(),re.S|re.M))
for k,s in cells.items():compile(s,k,'exec')
for block in re.findall(r"^\x60{3}bash\n(.*?)\n\x60{3}",doc.read_text(),re.S|re.M):
    subprocess.run(['bash','-n'],input=block.encode(),check=True)
ns={}
exec(cells['common'].split('def trial(tag):')[0].split('out.mkdir')[0],ns)
ns.update(base=raw)
exec(cells['common'][cells['common'].index('def one('):].split('cells=blocks(')[0],ns)
variants=get('variants')
assert len(variants)==28
for k,d in variants.items():
    b=ns['trial'](k)
    assert (len(b),sha(b),899999-len(b))==(d['bytes'],d['sha'],d['remaining']),k
best='KDL'
target=variants[best]
assert target['sha']=='87043a814db4bc9ded83f346ecdb9b57b72a794500cb7ad0fe7d9036e96df192' and target['bytes']==899992
assert target['added']==['_opposed']and target['changed']==['CartLines.basket_ok','HrCore.check_duties'] and not target['removed']
assert variants['KDT']['remaining']<0
for tag in ('KD','KDS','KDL'):
    r=get('origin-'+tag)
    assert r['sha256']==variants[tag]['sha'] and r['static_checks_pass'] and r['team']['comparisons']>=213 and not r['team']['unique_unexplained_matches']
groups=get('groups')
assert set(groups)=={'K','KD','KDS','KDL'} and all(x==groups['K']for x in groups.values())
assert groups['K']['tested']==5013 and groups['K']['opposed']==720
rev=get('revisions')
assert len(rev['cases'])==9 and len(rev['measures'])==27
assert list(rev['delta']['KD'])==['told'] and not rev['delta']['KD']['told']['fit']
for k in ['V','K','KDS','KDL']:assert rev['runs'][k]==rev['runs']['V'] and not rev['delta'][k]
cost=get('cost')
for k,d in cost.items():
    assert all(len(a)==12 and statistics.median(a)==d['median'][t]for t,a in d['ns'].items())
    assert d['decisions']==dict(V=True,KD=k not in ('stale','changed'),KDS=k!='changed',KDL=k!='changed')
def inspect(name):
    x=get(name)
    for k,r in x['arms'].items():
        assert r['sha']==variants[k]['sha']
        data=x['base']|r['delta']
        good=lambda t:t['ok']if 'ok'in t else not t['bad']
        assert all(t['closed']for t in data.values())
        assert len(data)==r['stats']['n']==r['stats']['closed']
        for field in ('contacts','calls'):assert r['stats'][field]==sum(t[field]for t in data.values())
        assert set(r['gain'])=={i for i,t in data.items()if good(t)and not good(x['base'][i])}
        assert set(r['loss'])=={i for i,t in data.items()if not good(t)and good(x['base'][i])}
        if 'harm'in r:assert set(r['harm'])=={i for i,t in data.items()if t['paid']and not x['base'][i]['paid']}
        if k==best:
            assert not r['loss']and not r.get('harm')
            for i,t in data.items():
                ref=x['base'][i]
                assert t['contacts']==ref['contacts']<=1
                if i not in r['gain']:assert t==ref,(name,i)
                else:
                    assert t['path']=='BQX' and ref['path']=='BQP'
                    assert t['wire'][:2]==ref['wire'][:2] and t['calls']==ref['calls']+(3 if {'classic','short'}.intersection(i.split('/'))else 6)
    return x
for n in ('focused','strict','offer','refresh','boundaries','origin','verifiedCuts','fresh','direct','finalCuts','bound-fresh','bound-direct','bound-groups','lazyCuts','lazy-fresh','lazy-direct','lazy-groups'):inspect(n)
def counts(n,t):return [len(get(n)['arms'][t][c])for c in ('gain','loss')]
for k,x in dict(A=[24,42],B=[24,30],P=[24,6],PD=[24,12],X=[18,6],Y=[18,0]).items():assert counts('offer',k)==x
assert counts('boundaries','Y')==[54,63]and counts('boundaries','Z')==[54,27]
assert counts('origin','KDT')==[18,36] and counts('origin','T')==[0,0]
assert counts('verifiedCuts','K')==[0,0]
info={}
for name,prior,other,n,gain,wrong,kept in [('lazyCuts','finalCuts','verifiedCuts',90,72,0,18),('lazy-fresh','bound-fresh','fresh',234,54,18,162),('lazy-direct','bound-direct','direct',144,18,18,108),('lazy-groups','bound-groups','boundaries',216,54,0,162)]:
    obj=get(name)
    r=obj['arms'][best]
    assert counts(name,best)==[gain,0]
    assert r['stats']['n']==n and r['stats']['wrong']==wrong and r['stats'].get('supported',r['stats'].get('kept'))==kept
    for p,t in [(prior,'KDS'),(other,'KD')]:
        assert get(p)['base']==obj['base']
        assert get(p)['arms'][t]['delta']==r['delta']
    info[name]=dict(v78=obj['arms']['V']['stats'],candidate=r['stats'],gains=gain,loss=0)
a=get('lazyCuts')['arms']
for tag in ('KDCL','KDML'):assert counts('lazyCuts',tag)==[36,0]
assert set(a['KDCL']['gain']).isdisjoint(a['KDML']['gain'])and set(a['KDCL']['gain']+a['KDML']['gain'])==set(a[best]['gain'])
both=inspect('combined')['arms']
assert counts('combined','KDCL')==[18,0] and counts('combined','KDML')==[27,0] and counts('combined','KDL')==[36,0]
assert len(set(both['KDCL']['gain'])&set(both['KDML']['gain']))==9
assert set(both['KDL']['gain'])==set(both['KDCL']['gain'])|set(both['KDML']['gain'])
assert both['KDL']['stats']==dict(n=90,ok=90,wrong=0,supported=36,calls=726,contacts=90,closed=90)
info['combined']=dict(v78=both['V']['stats'],candidate=both['KDL']['stats'],gains=36,loss=0)
paths=get('lineage')
for key,start,end in [('color','green','red'),('material','steel','wood')]:
    for when in ('B','Q'):
        for tag in ('V','KD','KDL'):
            r=paths[tag+'/'+key+'/'+when]
            verdict=next(t for t in r['trace']if t['fn']=='basket_ok'and t['before']['approved'])
            assert verdict['before']['value']==(end if when=='B'else start)
            assert verdict['returned']==(tag=='V'or when=='Q')
            assert r['result']['path']==('BQP' if verdict['returned']else 'BQX')
clock=get('clock')
assert [len(clock['arms'][k]['loss'])for k in ('J','R')]==[12,12]
payment=get('payment')['V']
for tag,history,money,visits,tick in [('KD','basket-history','payment','merchants','tick'),('KDS','bound-history','bound-payment','bound-merchants','qualifiedclock'),('KDL','lazy-history','lazy-payment','lazy-merchants','lazyclock')]:
    d=get(history)
    assert d['pin']==variants[tag]['sha'] and d['unchanged']==get('basket-history')['unchanged']
    assert d['unchanged']['history']['verdicts']==dict(correct_order=331,correct_decline=88,false_decline=115,unfinished=6)
    p=get(money)[tag]
    assert p['sha256']==variants[tag]['sha'] and p['digest']==payment['digest'] and not p['delta'] and not p['loss']
    assert get(visits)[tag]==get('merchants')['V']==get('merchants')['K']
    assert get(tick)['base']==clock['base']and not get(tick)['arms'][tag]['delta']
assert (payment['stats']['unsupported'],payment['stats']['closed'])==(153,318)
assert len(table('decisions'))==594 and len(table('shared'))==694
assert sum(int(r['n'])for r in table('history')if r['axis']=='world')==703
assert get('connections')['observed_fields']==567
evidence={p.name:sha(p.read_bytes())for p in sorted(out.iterdir())if p.name!='verified.json'}
assert len(evidence)==43
report=dict(freeze=freeze,distribution=dist,baseline=sha(raw),trial=best,candidate=target,arms=len(variants),panels=info,recipe=sha(doc.read_bytes()),evidence=evidence,release='hold',paid=False,submitted=False)
if sys.argv[1:]==['--write']:(out/'verified.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
assert report==get('verified')
print(len(evidence),target['bytes'],target['sha'])
VERIFY79
```
