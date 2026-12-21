# Verify the v77 dependency decision

Run in Bash from the private ORO Git root with v76 on both working paths and CPython 3.12. This reads the archived evidence, reconstructs the trial digests and checks the scope and outcomes. Use [the panel recipes](replay.md) for regeneration. To bind a fresh set of measurements in a disposable checkout, add `--write` after the lone dash and repeat unmodified.

```bash
python3 -IB - <<'CHECK_STATE'
from pathlib import Path
import ast,sys,subprocess,re,hashlib,csv,json
from collections import Counter
assert sys.version_info[:2]==(3,12) and __debug__
lab=Path('forks/fork_4/analysis/v77-state')
z=lab/'out'
def get(k):return json.loads((z/(k+'.json')).read_bytes())
def table(k):return list(csv.DictReader((z/(k+'.csv')).open()))
def sha(b):return hashlib.sha256(b).hexdigest()
def vals(r,k):return tuple(r[v] for v in k.split())
def same(d):return len({json.dumps(x,sort_keys=True)for x in d.values()})==1
recipe=(lab/'replay.md').read_bytes()
chunks=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",recipe.decode(),re.M|re.S))
for label,part in chunks.items():compile(part,label,'exec')
for name in ('replay','index'):
    cmd=(lab/(name+'.md')).read_text().split('\x60\x60\x60bash\n',1)[1].split('\n\x60\x60\x60',1)[0]
    subprocess.run(['bash','-n'],input=cmd.encode(),check=True)
g={}
exec(chunks['common'],g)
f,base,trial,body,at,plan,study=[g[k]for k in 'root base trial body at plans study'.split()]
assert base==at(f/'agent.py',plan['source'])==at(f/'dist/agent.py',plan['build'])==at(f/'agent_v76.py',plan['revision'])
old_build=json.loads(at(f/'analysis/v76-build/out/verified.json'))
assert old_build['identity']==plan['frozen'] and old_build['jobs_per_file']==191
assert len(old_build['evidence'])==262 and len(plan['evidence'])==77
def old(k):
    b=at(study/'out'/(k+'.json'))
    assert sha(b)==plan['evidence'][k+'.json']
    return json.loads(b)
ids=get('variants')
winner='PRAJ+XS'
for tag,arm in dict(V='V',SPACE='PRA+X',SAFE=winner).items():
    b=body(arm)
    assert ids[tag]==dict(bytes=len(b),sha256=sha(b)) and len(b)<900000
    compile(b,tag,'exec')
    if tag=='V':continue
    origin,gate=get('origin-'+tag),get('scan-'+tag)
    assert gate['ok'] and gate['disposable'] and gate['compared']>=522 and gate['artifact_sha256']==ids[tag]['sha256']==origin['sha256']
    assert origin['static_checks_pass'] and origin['team']['comparisons']>=212 and origin['team']['unique_unexplained_matches']==0
assert ids['SAFE']==dict(bytes=899930,sha256='cafb05246e5b9b30448a80a2163e2ba2ec635977584ef1ecb781a05a06c41bda')
assert g['v'].method_changes(base,body(winner))==['CartGate.payment_warning','CartGate.quote_matches','CartGate.required_payment_exit','CartGate.send_allowed','HrCore.deferred_offer','Loom.swap_checkout']
stats=get('inventory')
assert stats['source']==sha(base) and stats['lines']==len(base.splitlines())
assert stats['classes']==80 and len(stats['mro'])==63
fns={r['function']:r for r in table('functions')}
states={r['variable']:r for r in table('fields')}
assert len(fns)==stats['functions']==sum(isinstance(n,ast.FunctionDef)for n in ast.walk(ast.parse(base)))==1440
assert {r['function']for r in table('dependencies')}==set(fns)
assert len(states)==stats['fields']==694 and not stats['no_static_writer']
assert sum(int(r['writers'])>1 for r in states.values())==stats['multiple']==300
assert sum(int(r['areas'])>1 for r in states.values())==stats['cross']==398
assert sum(not r['setup'] for k,r in states.items()if k.startswith('Heron.'))==111
assert len(table('bindings'))==stats['bindings']==20659 and len(table('receivers'))==stats['receivers']==6133
assert len(table('dispatch'))==stats['dispatch']==5845
assert all(r['implementation']in fns for r in table('dispatch'))
assert len(table('access'))==stats['accesses']==5373
assert {r['variable'] for r in table('access')}==set(states)
assert any(r['operation']=='alias?'and r['variable']=='Heron.named_terms' and r['function']=='CartLines.field_answer'for r in table('access'))
obs=table('observed')
covered={r['variable'] for r in obs}
reads={r['variable'] for r in obs if r['operation']in ('Load','getattr','hasattr')}
assert covered<=set(states) and len(covered)==567 and len(reads&set(stats['no_static_reader']))==41
assert len(obs)==1881 and len(table('observed_calls'))==1323
assert len(set(fns)&{r['implementation']for r in table('observed_calls')})==566
time=get('timeline')
for tag,arm in [('V','V'),('PRAJ','PRAJ'),('SAFE',winner),('TOTAL','PRA+D')]:
    r=time[tag]
    assert r['sha256']==sha(body(arm))and r['n']==len(r['paths'])==72 and len(r['samples'])==24
assert [time[k]['paths']['cart/0/switched/hkd']for k in ('V','PRAJ','SAFE')]==['BQP','BX','BQP']
assert [time[k]['paths']['cart/0/last/fee/SGD']for k in ('V','PRAJ','SAFE','TOTAL')]==['BX','BX','BX','BQP']
for key in ('unit','amount','holdout'):
    d=get(key)
    ref=d['base']
    for k,r in d['arms'].items():
        now=ref|r['delta']
        assert r['sha']==sha(body(k))
        assert set(now)==set(ref)
        for label,check in [('loss',lambda n,b:b['ok'] and not n['ok']),('gain',lambda n,b:n['ok'] and not b['ok']),('harm',lambda n,b:n['wrong']and not b['wrong'])]:
            assert sorted(r[label])==sorted(i for i,n in now.items()if check(n,ref[i]))
        t=r['stats'].get('all',r['stats'])
        assert t['n']==len(now)
        for q in 'ok good wrong calls messages closed'.split():assert t[q]==sum(n[q]for n in now.values())
        if k==winner:
            assert not r['loss']and not r['harm']
            assert all(x['path']=='BX'and x['ok']and x['calls']==ref[i]['calls']+5 for i,x in r['delta'].items())
u=get('unit')['arms']
assert [len(u[k]['loss'])for k in ('PRAJ','PRAJ+X','PRAJ+S',winner)]==[9,9,0,0]
assert u[winner]['delta']==u['PRAJ+S']['delta']and not u['PRA+X']['delta']and not u['PRA']['delta']
assert vals(u[winner]['stats'],'n ok good wrong calls messages')==(225,189,81,27,1860,108)
d=get('holdout')
assert d['passes']==3 and len(d['shops'])==4 and len(d['arms']['PRAJ']['loss'])==24
assert vals(d['arms'][winner]['stats']['all'],'n ok good wrong calls messages')==(192,150,96,42,1422,138)
a=get('amount')['arms']
assert not a[winner]['delta']and len(a['PRA+T']['harm'])==9 and a['PRA+D']['stats']['ok']==144
r=get('contrasts')['arms']
assert len(r['PRAJ+B']['stats']['display']['loss'])==27 and len(r['PRAJ+B']['stats']['display']['harm'])==9
assert len(r['PRA+D']['stats']['net']['loss'])==18 and not r[winner]['delta']
s=get('aliases')['arms']
assert len(s)==6 and len({r['digest'] for r in s.values()})==1
assert all(vals(r,'n answers cleared lost_conflict')==(90,80,60,32) and r['sha']==sha(body(k)) for k,r in s.items())
r=get('revisions')
assert same(r['unchanged_runs'])and len(r['cases'])==9 and len(r['measures'])==len(table('revisions'))==27
assert r['measures']['row_currency']['approved']and not r['measures']['row_currency']['current']
assert r['measures']['color']['change']==r['measures']['material']['change']==[]
assert not r['measures']['stock']['fit']and r['measures']['stock']['current']
for k in ('attributes','wording'):
    a=get(k)
    for policy in ('control','all','required'):
        assert a['V/'+policy]['rows']==a[winner+'/'+policy]['rows']
    assert [vals(a[winner+'/'+p]['summary'],'active wrong lost')for p in ('control','all','required')]==(
        [(36,18,0),(36,0,18),(36,0,0)] if k=='attributes'else [(54,54,0),(54,0,0),(54,54,0)])
for k in 'adaptive quotes names reserved multiY termsY narrowY proofY'.split():
    r=get(k)['arms']
    assert r['V']==old(k)['arms']['V'] and r['SAFE']==old(k)['arms']['PRAJ'],k
assert get('visitsY')['SAFE']==old('visitsY')['PRAJ']
assert get('final-history')['unchanged']==old('final-history')['unchanged']and get('final-history')['pin']==ids['SAFE']['sha256']
for k in get('choices').values():assert k['SAFE']['digest']==k['V']['digest']
for k in get('preserveY').values():assert k['checked']['SAFE']==k['checked']['V']
q=get('chainsY')['arms']
assert q['SAFE']['pin']==ids['SAFE'] and q['SAFE']['digest']==q['V']['digest'] and q['SAFE']['n']==31
for k,t in get('payment').items():
    assert not t['delta'] and t['sha256']==sha(body(k))
    assert vals(t['stats'],'n unsupported ack retry exit closed')==(390,153,90,30,30,318)
assert len(plan['financial'])==16 and sum(plan['financial'].values())==2232
grammar=get('fin-exact-grammar')
for label,identity in ids.items():
    assert grammar['n']==6912 and grammar['facts'][label]==old('fin-exact-grammar')['facts']['V']and grammar['sha256'][label]==identity['sha256']
    for name,n in plan['financial'].items():
        row=get('fin-'+name+'-'+label)
        assert row['n']==n and row['sha256']==identity['sha256'] and not row['changed'] and row['digest']==old('fin-'+name+'-V')['digest']
moves=get('moves')['arms']
for key,expected in {'V':(160,144,16,16),'drop':(160,144,16,16),'literal':(128,144,64,0),'resolved':(192,144,0,0),'after':(160,192,16,16),'both':(192,192,0,0),'SAFE':(160,144,16,16)}.items():
    assert vals(moves[key]['stats'],'ok note_ok false_stop missed')==expected
assert not moves['drop']['delta'] and not moves['SAFE']['delta'] and moves['SAFE']['sha']==ids['SAFE']['sha256']
assert len(moves['literal']['loss'])==48 and len(moves['both']['gain'])==32
files={p.name:sha(p.read_bytes())for p in sorted(z.iterdir())if p.name!='verified.json'}
assert len(files)==89,len(files)
result=dict(revision=plan['revision'],initial_review=g['pin'],source=plan['source'],build=plan['build'],control=ids['V'],selected=winner,
    candidate=ids['SAFE'],fallback=ids['SPACE'],prior=plan['candidate'],evidence=files,recipe=sha(recipe),checker=sha((lab/'verify.md').read_bytes()),
    observed_fields=len(covered),functions=len(fns),fields=len(states),submitted=False,paid=False,release='hold')
if sys.argv[1:]==['--write']:(z/'verified.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
assert get('verified')==result
print(len(files),result['candidate'],result['release'])
CHECK_STATE
```
