# Check the v78 planning evidence

From the repository at this decision, run the following command using the v77 working pair. The check verifies the freeze, manifest digests, recipe, candidate construction, major positive and adverse controls, and differences at the case level. It reconstructs the disposable sources in memory. Running the [full experiment](replay.md) is a separate operation. The original manifest was created with the explicit `--record` argument after checks passed.

```bash
python3 -IB - <<'CHECK78'
from pathlib import Path
import sys,hashlib,subprocess,re,json,csv
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
p=root/'analysis/v78-plan'
data=p/'out'
def read(k):return json.loads((data/(k+'.json')).read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(path,rev):
    b=path.read_bytes()
    assert b==subprocess.check_output(['git','show',rev+':'+str(path)]),path
    return b
freeze='81442cdb616daedb5565f92026930a1c17eecdf0'
source='2e9e879effafd53deec92ab01122289c5680ffa8'
dist='7edbaae761b1013fda38b8e77a878c7e9b4104fc'
base=pin(root/'agent_v77.py',freeze)
assert base==pin(root/'agent.py',source)==pin(root/'dist/agent.py',dist)
prev=root/'analysis/v77-build'
prior=json.loads(pin(prev/'out/verified.json',dist))
for name,h in prior['evidence'].items():assert sha((prev/'out'/name).read_bytes())==h,name
assert len(prior['evidence'])==272
recipe=(p/'replay.md').read_bytes()
chunks=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",recipe.decode(),re.M|re.S))
assert len(chunks)==28
for k,b in chunks.items():compile(b,k,'exec')
env={}
exec(chunks['common'],env)
trial=env['trial']
changes=env['v'].method_changes
vs=read('variants')
assert len(vs)==36
for tag,row in vs.items():
    b=trial(tag)
    assert (len(b),sha(b),899999-len(b))==(row['bytes'],row['sha'],row['free'])
for tag in ('V','F','C','U','UFC','DFC','UFCM','UI'):
    assert changes(base,trial(tag))==vs[tag]['methods']
selected=vs['UFC']
assert selected['sha']=='9966430086529a7fd4ed426a0f907d987c15a1efc85a9a124f39e0f8d1abf01b'
assert selected['bytes']==899593 and selected['free']==406 and vs['FC']['free']<0
assert selected['methods']==['CartGate.quote_matches','HrAddCheck.hr_add_note','Loom.cart_moves']
for t in ('UPC','UFC'):
    scan=read('origin-'+t)
    assert scan['static_checks_pass'] and scan['sha256']==vs[t]['sha']
    assert scan['team']['comparisons']==213 and not scan['team']['unique_unexplained_matches']
    record=read('final-history' if t=='UPC' else 'fraction-history')
    assert record['pin']==vs[t]['sha'] and record['unchanged']==json.loads((root/'analysis/v77-state/out/final-history.json').read_bytes())['unchanged']
assert set(read('paths')['UFC']['impacts']['fields'])=={'Heron.rows','Heron.schemas'}
assert read('paths')['UFC']['inventory']['source']==selected['sha']
expected={'known':(180,144,168,36,12,36),'fresh':(168,78,138,87,27,45),'transfer':(99,54,87,45,12,27)}
for name,d in [*read('fraction').items(),('transfer',read('transfer'))]:
    baseline=d['base']
    n,before,after,bad,remain,paid=expected[name]
    arms=d['arms']
    assert len(baseline)==n
    for tag,a in arms.items():
        assert a['sha']==vs[tag]['sha'] and not a['loss'] and not a['harm']
        actual=baseline|a['delta']
        assert a['stats']==dict(n=n,**{k:sum(r[k]for r in actual.values())for k in ('ok','order','wrong','contact','calls')})
        assert sum(r['ok']and r['order']for r in actual.values())==paid
        assert set(a['delta'])==set(a['gain'])
        for k,r in a['delta'].items():
            old=baseline[k]
            assert old['wrong']and r['ok']and not r['order']and not r['contact']and not r['text']
            assert r['calls']==old['calls']+5 and old['contact']==1
    assert arms['FC']['delta']==arms['UFC']['delta']==arms['DFC']['delta']
    assert [arms[t]['stats']['ok'] for t in ('V','UFC')]==[before,after]
    assert [arms[t]['stats']['wrong'] for t in ('V','UFC')]==[bad,remain]
    if name!='transfer':
        assert baseline==read('quotes')[name]['base']==read('selected')[name]['base']
        assert read('quotes')[name]['arms']['B']['loss']
for k in ('unit','holdout','amount','contrasts','roles','priority'):
    d=read('final-'+k)['arms']
    assert not d['UFC']['delta'] and d['V']['stats']==d['UFC']['stats']
for k,g in [('quotes',3),('names',0),('reserved',12)]:
    t=read('final-reg-'+k)['arms']['UFC']
    assert len(t['gain'])==len(t['delta'])==g and not t['loss']
for k in ('ownership','cart_modes','boundaries'):
    b=read('final-reg-'+k)
    a=b.get('arms',b)
    assert a['V']==a['UFC'] if k!='cart_modes' else a['V']['rows']==a['UFC']['rows']
syntax=read('syntax')
assert syntax['UFC']==syntax['DFC'] and syntax['UFC']['n']==9072
assert not syntax['UFC']['default_changes']and syntax['B']['default_changes']==3610
for k in ('old','new'):
    a=read('final-edits')[k]
    assert a['base']==read('edits')[k]['base'] and not a['arms']['UFC']['delta']
e=read('edits')['new']['arms']['UI']
assert len(e['loss']['correct'])==14 and len(e['loss']['note_ok'])==12
assert read('final-trees')['UFC']['digest']==read('trees')['V']['digest'] and read('trees')['V']['n']==1582
assert read('final-aliases')['arms']['UFC']['digest']==read('aliases')['arms']['V']['digest']
assert len(read('final-revisions')['measures'])==27 and len(set(read('final-revisions')['unchanged_runs'].values()))==1
for k in ('attributes','wording'):
    a=read(k)
    for t in ('control','all','required'):assert a['V/'+t]['rows']==a['UFC/'+t]['rows']
assert read('attributes')['UFC/all']['summary']['lost']==18 and read('wording')['UFC/required']['summary']['wrong']==54
pay=read('final-payment')['UFC']
assert pay['sha256']==selected['sha'] and pay['digest']==read('payment')['UPC']['digest']
assert [pay['stats'][k] for k in ('n','ack','retry','exit','unsupported','closed')]==[390,90,30,30,153,318]
assert len(read('roles')['arms']['S']['harm'])==18 and len(read('roles')['arms']['T']['loss'])==36
assert len(read('final-priority')['arms']['UFCR']['harm'])==18
assert read('intents')['arms']['Q']['stats']['each']['loss']==12
assert read('verbatim')['UFC']['stats']['messages']==0 and read('verbatim')['UFCM']['stats']['wrong']==18
assert read('final-intents')['arms']['UFCM']['stats']['repair']['supported']==18
for name,count in [('coverage',120),('history',58)]:
    with (data/(name+'.csv')).open()as f:assert len(list(csv.DictReader(f)))==count
evidence={x.name:sha(x.read_bytes())for x in data.iterdir()if x.name!='verified.json'}
assert len(evidence)==52
result=dict(freeze=freeze,source=source,dist=dist,recipe=sha(recipe),baseline=sha(base),candidate=selected,trial='UFC',variants=len(vs),build_evidence=len(prior['evidence']),evidence=evidence)
if sys.argv[1:]==['--record']:
    (data/'verified.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
else:
    assert not sys.argv[1:]and read('verified')==result
print(len(evidence),'study files matched',selected)
CHECK78
```
