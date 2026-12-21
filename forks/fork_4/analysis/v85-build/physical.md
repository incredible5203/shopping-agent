# State, call and variable comparisons

Run in Bash from the private project root. Retain the immutable historical fixtures. The two paths are tested in separate interpreters. The repeated approval and delivery comparisons retain their original v83 control. The last block maps each reference to the original action log, including the append through the local alias.

```bash
set -eo pipefail
pair_program=$(cat <<'PAIR77'
from pathlib import Path
import hashlib,sys,subprocess,re,json,os
assert __debug__ and sys.flags.isolated and sys.flags.dont_write_bytecode
root=Path('forks/fork_4')
lab=root/'analysis/v77-state'
study=root/'analysis/v77-plan'
build=root/'analysis/v85-build'
revision='6eafe194752f39a3b0a95d72842ca233a6c0f288'
def digest77(raw):return hashlib.sha256(raw).hexdigest()
def get77(p):return json.loads(p.read_bytes())
plan78=root/'analysis/v78-plan'
def read78(f):
    b=f.read_bytes()
    assert b==subprocess.check_output(['git','show','70411b715aa1a5d1a7171adad4569ce7c6731e2f:'+str(f)])
    return b
decision78=json.loads(read78(plan78/'out/verified.json'))
assert digest77(read78(plan78/'replay.md'))==decision78['recipe']
assert decision78['trial']=='UFC' and decision78['candidate']['sha']=='9966430086529a7fd4ed426a0f907d987c15a1efc85a9a124f39e0f8d1abf01b'
plan79=root/'analysis/v79-plan'
decision79=get77(plan79/'out/verified.json')
assert (plan79/'out/verified.json').read_bytes()==subprocess.check_output(['git','show','dfce0e70a9f593357c2eed95701978cb7a40c763:'+str(plan79/'out/verified.json')])
assert decision79['trial']=='KDL' and decision79['candidate']['sha']=='87043a814db4bc9ded83f346ecdb9b57b72a794500cb7ad0fe7d9036e96df192'
plan81=root/'analysis/v82-plan'
decision81=get77(plan81/'out/verified.json')
assert (plan81/'out/verified.json').read_bytes()==subprocess.check_output(['git','show','e637cc0bcce8e5c32d5ad6f2d7a8f2d7061c61f9:'+str(plan81/'out/verified.json')])
assert decision81['trial']=='IKLY' and decision81['candidate']['sha']=='c51293bcd7ae3752fc8815c9e5069848e77e2e9a846cc99672d99f7d5a2dbfef'
def rebind78(x):
    if type(x)==list:return [rebind78(t) for t in x]
    if type(x)==dict:
        u={k:rebind78(t)for k,t in x.items()}
        if '687783b340c48bbcbabab5ea5a5e4cc0a164dd2da4c236f4b34d7e27538d6ae6' in (u.get('sha'),u.get('sha256'))and u.get('bytes')==899930:u['bytes']=899829
        if u.get('nbytes')==899930 and u.get('sha')=='687783b340c48bbcbabab5ea5a5e4cc0a164dd2da4c236f4b34d7e27538d6ae6':u['nbytes']=899829
        return u
    return '687783b340c48bbcbabab5ea5a5e4cc0a164dd2da4c236f4b34d7e27538d6ae6' if x=='cafb05246e5b9b30448a80a2163e2ba2ec635977584ef1ecb781a05a06c41bda' else x
state77=get77(lab/'out/verified.json')
old77=get77(study/'out/verified.json')
assert state77['selected']=='PRAJ+XS' and state77['candidate']['sha256']=='cafb05246e5b9b30448a80a2163e2ba2ec635977584ef1ecb781a05a06c41bda'
doc77=(lab/'replay.md').read_bytes()
assert digest77(doc77)==state77['recipe']
parts77=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",doc77.decode(),re.S|re.M))
files77={'source':root/'agent.py','distribution':root/'dist/agent.py'}
label77,key77=sys.argv[1:3]
path77=files77[label77]
scratch77='v85-build/pairs/'+label77
temp77=Path('/tmp/oro-f4-v1')/scratch77
out77=temp77/'out'
out77.mkdir(exist_ok=True,parents=True)
raw77=path77.read_bytes()
assert not path77.is_symlink() and digest77(raw77)=='687783b340c48bbcbabab5ea5a5e4cc0a164dd2da4c236f4b34d7e27538d6ae6'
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
def names80(row,ref):
    assert row['arms']['V']==ref['arms']['V']
    assert {k:v for k,v in row.items()if k!='arms'}=={k:v for k,v in ref.items()if k!='arms'}
    old=ref['arms']['UFC']
    d=row['arms']['SAFE']
    assert old['delta']=={} and not d['loss']
    assert set(row['arms'])=={'V','SAFE'}
    data=row['base']|d['delta']
    wanted={k for k,r in row['base'].items()if r['expect']=='block' and not r['pass_check'] and any(q.endswith(' sgd NOW?') for q in r['proposal'])}
    assert set(d['delta'])==set(d['gain'])==wanted and len(wanted)==5
    for k in wanted:
        a,b=row['base'][k],data[k]
        assert a['proposal']==b['proposal'] and a['flow']=='BQP' and b['flow']=='BX'
        assert a['contacts']==1 and b['contacts']==0 and b['calls']==a['calls']+5
        assert b['pass_check'] and b['closed'] and b['expect']=='block'
    assert d['digest']==__import__('hashlib').sha256(json.dumps(data,sort_keys=True,ensure_ascii=False,default=sorted).encode()).hexdigest()
    assert d['digest']=='fdef9e0e2d2b031b4961dff587179dcc082b6948d3ee521497418c89f5d4dc9f'
    assert (d['n'],d['closed'],d['right'],d['valid'],d['posts'],d['calls'],d['contacts'])==(195,195,159,91,124,1501,130)
    assert d['right']==sum(x['pass_check'] for x in data.values())==old['right']+5
    assert old['calls']+25==d['calls'] and old['contacts']-5==d['contacts'] and old['valid']==d['valid']
def reserved80(row,ref):
    assert row['arms']['V']==ref['arms']['V'] and set(row['arms'])=={'V','SAFE'}
    assert {k:v for k,v in row.items()if k!='arms'}=={k:v for k,v in ref.items()if k!='arms'}
    old,d=ref['arms']['UFC'],row['arms']['SAFE']
    assert not old['loss']and not d['loss']
    before=row['control']|old['delta']
    data=row['control']|d['delta']
    changed={k for k in data if before[k]!=data[k]}
    assert changed=={k for k in before if k.endswith('/upper_now')} and len(changed)==12
    assert set(d['gain'])==set(old['gain'])|changed
    for k in changed:
        a,b=before[k],data[k]
        assert a['expect']==b['expect']=='block' and a['flow']=='BQP' and b['flow']=='BX'
        assert a['contacts']==1 and b['contacts']==0 and b['calls']==a['calls']+5
        assert not a['ok'] and b['ok'] and b['closed'] and not b['paid'] and a['paid']
    assert d['digest']==__import__('hashlib').sha256(json.dumps(data,sort_keys=True,ensure_ascii=False,default=sorted).encode()).hexdigest()
    assert d['digest']=='87a2035532d982f384edbeb7606d70d9e7b0f7cf70304b830a0970ccdb84b060'
    assert d['stats']['all']==dict(n=240,ok=204,paid=96,contacts=144,closed=240,calls=1904,correct_order=60,unauthorized=36)
    for shop in '0123':assert d['stats'][shop]=={k:v//4 for k,v in d['stats']['all'].items()}
def choice83():
    folder=root/'analysis/v83-plan/out'
    decision=get77(folder/'verified.json')
    assert (folder/'verified.json').read_bytes()==subprocess.check_output(['git','show','4701737dbcaf84e3a0fbe4eb09f707d1d3f63c19:'+str(folder/'verified.json')])
    gold=folder/'chosen.json'
    assert digest77(gold.read_bytes())==decision['evidence']['chosen.json']
    report=get77(gold)
    expected=report['arms']['TKRDWAG']
    assert expected['sha']=='36baa0aa845d46ae12480a3dea3e8c262cc13f2b0c27ecc8b279e39ed6ae23a6' and not expected['loss'] and len(expected['gain'])==len(expected['delta'])==15
    results=report['base']|expected['delta']
    later=root/'analysis/v85-plan/out'
    last=get77(later/'chosen.json')
    assert digest77((later/'chosen.json').read_bytes())==get77(later/'verified.json')['evidence']['chosen.json']
    assert last['base']==results and last['arms']['ACDPF']['sha']==digest77(raw77) and not last['arms']['ACDPF']['delta']
    assert digest77(json.dumps(report['base'],sort_keys=True).encode())==get77(lab/'out/choices.json')['hold75']['V']['digest']
    assert all(not report['base'][k]['ok']and results[k]['ok'] for k in expected['gain'])
    numbers=dict(n=87,right=75,calls=807,contacts=108,finished=87,supported=27,wrong=12,miss=0)
    return dict(expected,result=dict(stats=numbers,pin=dict(bytes=len(raw77),sha256=digest77(raw77)),digest=digest77(json.dumps(results,sort_keys=True).encode())))
def original84check(prior,fresh,root):
    import lzma,sys,hashlib,json
    sys.path.insert(0,str((root/'analysis/v74-independent-review').resolve()))
    import review as audit84v
    ref=json.loads(lzma.decompress((audit84v.HERE/'traces.json.xz').read_bytes()))['arms']['AH']
    assert prior['V']==fresh['V'] and set(prior['SAFE'])==set(fresh['SAFE'])=={'kettle','lantern','planter'}
    for shop,r in fresh['SAFE'].items():
        old=prior['SAFE'][shop]
        assert old['gain']==['pay_unit_case'] and old['correct']==45 and not old['loss']
        assert r['gain']==['pause_answer','pause_response','pause_delivered','pay_unit_case'] and r['correct']==48
        assert r==dict(old,gain=r['gain'],correct=48,changed=r['changed'],hash=r['hash'])
        changes=r['changed']
        keys={a+'_'+k for a in ('accept','pause')for k in ('answer','response','delivered')}
        assert set(changes)==keys|set(old['changed'])
        for k,t in old['changed'].items():assert changes[k]==t
        for k in keys:
            original=ref[shop]['visits'][k]
            assert original['path']=='QBP' and original['finished'] and original['calls']==9 and original['contacts']==1
            assert changes[k][:4]==['QX' if k.startswith('pause')else 'QBP',True,1,9]
    return fresh
def visits84check(prior,fresh,root):
    import lzma,sys,hashlib,json
    sys.path.insert(0,str((root/'analysis/v74-independent-review').resolve()))
    import review as audit84v
    ref=json.loads(lzma.decompress((audit84v.HERE/'traces.json.xz').read_bytes()))['arms']['AH']
    frozen=json.loads((root/'analysis/v84-build/out/recheck-visitsY.json').read_bytes())
    assert (root/'analysis/v84-build/out/recheck-visitsY.json').read_bytes()==__import__('subprocess').check_output(['git','show','1fa410b52e04eba52be46504feb0e068ec7fa555:'+str(root/'analysis/v84-build/out/recheck-visitsY.json')])
    original84check(prior,frozen,root)
    assert frozen['V']==fresh['V'] and set(fresh['SAFE'])==set(frozen['SAFE'])
    for shop,r in fresh['SAFE'].items():
        old=frozen['SAFE'][shop]
        delta={'ack','ask_fact','ack_after_switch','modal_ack'}
        assert set(r['gain'])==set(old['gain'])|delta and len(r['gain'])==8
        assert r==dict(old,gain=r['gain'],correct=52,changed=r['changed'],hash=r['hash'])
        assert set(r['changed'])==set(old['changed'])|delta and not r['loss']
        for k,t in old['changed'].items():assert r['changed'][k]==t
        for k in delta:
            original=ref[shop]['visits'][k]
            assert original['path']=='QQBP'and original['finished']and original['contacts']==2 and original['calls']==10
            assert r['changed'][k][:4]==['QQX',True,2,10]
    return fresh

def check77(k):
    row=get77(out77/(k+'.json'))
    where=lab if k+'.json'in state77['evidence'] else study
    past=rebind78(get77(where/'out'/(k+'.json')))
    if k in ('quotes','names','reserved'):
        ref=json.loads(read78(plan78/'out'/('final-reg-'+k+'.json')))
        if k in ('names','reserved'):
            (names80 if k=='names'else reserved80)(row,ref)
            return digest77(pack(row).encode())
        assert not ref['arms']['UFC']['loss']
        assert row['arms']['SAFE']['digest']==ref['arms']['UFC']['digest']
        assert row=={**ref,'arms':{'V':ref['arms']['V'],'SAFE':ref['arms']['UFC']}}
        if k=='quotes':assert row['arms']['SAFE']['right']==81
        assert not row['arms']['SAFE']['loss']
        return digest77(pack(row).encode())
    if k in ('attributes','wording'):
        reference=json.loads((plan79/'out/lazyCuts.json').read_bytes())
        assert digest77((plan79/'out/lazyCuts.json').read_bytes())==decision79['evidence']['lazyCuts.json']
        data=reference['base']|reference['arms']['KDL']['delta']
        records={n.split('/',1)[1]:d for n,d in data.items() if n.startswith(k+'/')}
        assert row['V/control']==past['V/control']
        current=row['PRAJ+XS/control']
        assert current['rows']==records and current['bytes']==len(raw77) and current['sha']==digest77(raw77)
        assert not current['summary']['lost'] and not current['summary']['wrong']
        assert len(row)==2
        return digest77(pack(row).encode())
    if k in ('unit','amount','contrasts','holdout'):
        past['arms']={a:past['arms'][a]for a in ('V','PRAJ+XS')}
    if k=='visitsY':past=visits84check(past,row,root)
    if k=='termsY':
        file=root/'analysis/v85-plan/out/terms.json'
        assert digest77(file.read_bytes())==get77(file.parent/'verified.json')['evidence']['terms.json']
        test=get77(file)
        assert test['spec']==past['spec']
        delta={k:r for k,r in test['control'].items()if r!=past['control'][k]}
        assert set(delta)=={n+'/wrapper'for n in ('kettle','lantern','planter')}
        assert all(r==dict(past['control'][k],hash=r['hash'])for k,r in delta.items())
        assert past['control']|delta==test['control']
        assert test['arms']['V']==test['arms']['ACDPF']
        past['arms']['SAFE']=dict(test['arms']['ACDPF'],delta=delta)
    if k=='multiY':
        for i in range(3):
            key=str(i)+'/ack'
            old,new=past['arms']['SAFE'][key],row['arms']['SAFE'][key]
            assert old==dict(path='QQBP',calls=10,finished=True,messages=2,digest=old['digest'])
            assert new==dict(old,path='QQX',digest=new['digest']) and old['digest']!=new['digest']
            past['arms']['SAFE'][key]=new
    if k=='timeline':
        past={a:past[a]for a in ('V','SAFE')}
        arm=past['SAFE']
        for j in range(3):
            key=f'word/{j}/pause_answer'
            assert arm['paths'][key]=='QBP' and row['SAFE']['paths'][key]=='QX'
            arm['paths'][key]='QX'
        key='word/0/pause_answer'
        before,after=arm['samples'][key],row['SAFE']['samples'][key]
        assert before['wire'][0]==after['wire'][0] and before['calls']==after['calls']
        assert after['wire'][0]['observed']=={'answer':'Please wait until Friday.'}
        assert after['path']=='QX' and any(r[1]=='HrCore.deferred_offer'and r[4].get('result') for r in after['log'])
        arm['samples'][key]=after
        arm['digest']='437cd966804d569cf3ce6437d3f908626b69b8f8b8f00f29564b5ac95042e4e6'
    if k=='chainsY':
        assert len(row['samples_ns'])==12
        row,past=row['arms'],past['arms']
    if k in ('cart_modes','ownership','boundaries'):
        if k=='cart_modes':
            assert row['PRAJ']['digest']==digest77(raw77)
            for x in ('bytes','digest'):past['PRAJ'][x]=row['PRAJ'][x]
    if k=='boundaries':
        assert past['PRAJ']['defaults']==past['PRAH']['defaults'] and past['PRAH']['n']==6912
        past['PRAJ']=past['PRAH']
    if k=='choices':
        past['hold75']['SAFE']=choice83()['result']
    if k=='preserveY':
        actual=row['speech75']
        assert actual['checked']['V']==past['speech75']['checked']['V']
        assert actual['checked']['SAFE']==dict(get77(plan81/'out/approval.json')['arms']['IKLY']['stats'],unsupported=9,digest=actual['checked']['SAFE']['digest'])
        assert actual['output']==digest77((temp77/'speech75.raw').read_bytes().replace(digest77(raw77).encode(),state77['candidate']['sha256'].encode()).replace(b'"bytes": 899829',b'"bytes": 899930'))
        past['speech75']=actual
    assert row==past,(label77,key77,k)
    return digest77(pack(row).encode())
checks77={}
def run77():
    global base
    k=key77
    if k=='init':
        s=parts77['prepare'].replace("(tmp/('case-'+tag+'.py')).write_bytes(b)","""fcase=tmp/('case-'+tag+'.py')
    if tag=='SAFE':
        if not fcase.exists():fcase.symlink_to(path77.resolve())
        assert fcase.resolve()==path77.resolve() and fcase.read_bytes()==b
    else:fcase.write_bytes(b)""")
        do77(s)
        return ['variants']
    if k=='graph':
        base=raw77
        do77(parts77[k].replace("agent_v76.py","agent_v85.py"))
        assert get77(out77/'inventory.json')['source']==digest77(raw77)
        return []
    if k in ('cart','answers','bounds'):
        s=prior[k]
        env=dict(g,trial=lambda i:body('PRAJ+XS') if i=='PRAJ'else trial(i),work=tmp,out=out)
        env['export']=save
        exec(s,env)
        return [dict(cart='cart_modes',answers='ownership',bounds='boundaries')[k]]
    if k in ('compare','names','reserved','adaptive','visits','history','chains','mixed','check','previous','terms','contract','pay'):
        globals()['LABELS']=k
        bound=parts77['bound'].replace("'v77-state'",repr(scratch77))
        if k in ('compare','names','reserved'):
            bound=bound.replace("n['trial']=new_trial","""n['trial']=lambda k: (root/'agent_v77.py').read_bytes() if k=='V' else new_trial(k)
    n['digest']=lambda r:h(json.dumps(r,sort_keys=True,ensure_ascii=False,default=sorted).encode())""")
        if k=='check':
            # Grade speech against the complete IKLY prediction and the other four reports against v77.
            before="return k,dict(output=v.digest(raw),checked=summary)"
            after="""(Path('/tmp/oro-f4-v1')/'v85-build'/'pairs'/label77/(k+'.raw')).write_bytes(raw)
    restored=raw.replace(b'687783b340c48bbcbabab5ea5a5e4cc0a164dd2da4c236f4b34d7e27538d6ae6',b'cafb05246e5b9b30448a80a2163e2ba2ec635977584ef1ecb781a05a06c41bda')
    restored=restored.replace(b'"bytes": 899829',b'"bytes": 899930')
    return k,dict(output=v.digest(restored),checked=summary)"""
            bound=bound.replace("n['trial']=new_trial","n['trial']=new_trial\\n    n['label77']=label77\\n    n['parts']['preserveY']=n['parts']['preserveY'].replace(before,after)".replace('\\n','\n'))
            speech81="""if (k,tag)==('speech75','SAFE'):
                import hashlib
                ref=Path('forks/fork_4/analysis/v82-plan/out/approval.json').read_bytes()
                assert hashlib.sha256(ref).hexdigest()==approval_digest
                agreed=json.loads(ref)
                selected=agreed['arms']['IKLY']
                old=json.loads(Path('forks/fork_4/analysis/v81-plan/out/approval.json').read_bytes())
                previous=old['arms']['JDC']
                assert agreed['base']==old['base']|previous['delta']
                assert report['base']==old['base']
                selected=dict(selected,delta=previous['delta']|selected['delta'],gain=previous['gain']+selected['gain'])
                assert t['changed']==selected['delta'] and t['lost']==[] and set(t['prevented'])==set(selected['gain']) and len(t['prevented'])==24
                assert {i:t[i]for i in selected['stats']}==selected['stats']
                assert t['digest']==hashlib.sha256(json.dumps(report['base']|selected['delta'],sort_keys=True).encode()).hexdigest()
                assert t['cache']==table['V']['cache'] and t['unsupported']==9
            else:assert t['digest']==expected['digest'],(k,tag)"""
            bound=bound.replace("    exec(source,n)","""    n['approval_digest']=approval_digest
    n['parts']['preserveY']=n['parts']['preserveY'].replace("assert t['digest']==expected['digest'],(k,tag)",speech81)
    source=source.replace("for r in result.values())","for key,r in result.items() if key!='speech75')")
    exec(source,n)""")
            globals().update(speech81=speech81,approval_digest=decision81['evidence']['approval.json'])
            globals().update(before=before,after=after)
        if k=='mixed':
            bound=bound.replace("    exec(source,n)","""    assert source.count("assert result['V']==result['SAFE']")==1
    source=source.replace("assert result['V']==result['SAFE']", "assert {k for k,v in result['SAFE'].items() if v!=result['V'][k]}=={str(i)+'/ack' for i in range(3)}")
    exec(source,n)""")
        if k=='previous':
            # Only hold75 has a new prediction. Require exact old/new rows and the original transfer and renewal digests.
            old_assert="assert t['digest']==earlier[table]['AH']['digest'] and not t['lost'],(name,k)"
            revised="""if (name,k)==('hold75','SAFE'):
            expected=choice83()
            assert t['delta']==expected['delta'] and sorted(t['gained'])==sorted(expected['gain']) and not t['lost']
            assert {a:t[a]for a in ('stats','pin','digest')}==expected['result']
        else:assert t['digest']==earlier[table]['AH']['digest'] and not t['lost'],(name,k)"""
            globals().update(old_assert=old_assert,revised=revised)
            bound=bound.replace("    exec(source,n)","""    n['choice83']=choice83
    assert n['parts']['choices'].count(old_assert)==1
    n['parts']['choices']=n['parts']['choices'].replace(old_assert,revised)
    source=source.replace("for r in checks.values())","for key,r in checks.items() if key!='hold75')")
    exec(source,n)""")
        do77(bound)
        return [dict(compare='quotes',visits='visitsY',history='final-history',chains='chainsY',mixed='multiY',check='preserveY',previous='choices',terms='termsY',contract='narrowY',pay='proofY').get(k,k)]
    if k in ('unit','amount'):
        do77(parts77['shops']+'\n'+parts77['matrix']+"\ntest('"+k+"',['V','PRAJ+XS'])")
    elif k in ('holdout','contrasts'):
        do77(parts77['rival']+'\n'+re.sub(r"^for arm in .*:$","for arm in ('V','PRAJ+XS'):",parts77[k],flags=re.M))
    elif k in ('attributes','wording','revisions','trace'):
        s=parts77[k]
        if k in ('attributes','wording'):
            s=s.replace("('control','all','required')","('control',)")
        if k=='trace':
            s=re.sub(r"^for tag,b in .*:$","for tag,b in [('V',base),('SAFE',body('PRAJ+XS'))]:",s,flags=re.M).replace("n.startswith('V/')","n.startswith('SAFE/')")
        do77(parts77['shops']+'\n'+s)
    else:
        assert k in ('aliases','moves','payment')
        do77(parts77[k])
    return ['timeline' if k=='trace' else k]
for k77 in run77():
    checks77[k77]=check77(k77)
assert path77.read_bytes()==raw77
(temp77/(key77+'.ok')).write_text(pack(checks77))
print('verified',label77,key77,flush=True)
PAIR77
)
run_pair77(){
  local path=/tmp/oro-f4-v1/v85-build/pairs/$1
  mkdir -p "$path"
  if test -f "$path/$2.ok";then return 0;fi
  if python3 -IB - "$1" "$2" <<< "$pair_program" > "$path/$2.log" 2>&1;then echo done "$1" "$2";else echo failed "$1" "$2";tail -9 "$path/$2.log" |cut -c1-168;return 1;fi
}
export pair_program
export -f run_pair77
for part in init;do for file in source distribution;do echo "$file" "$part";done;done | xargs -P 1 -n2 bash -c 'run_pair77 "$0" "$1"'
for file in source distribution;do run_pair77 "$file" graph;done
for part in history contract check payment unit holdout amount contrasts revisions attributes wording trace aliases moves compare names reserved adaptive visits chains mixed previous terms pay cart answers bounds;do for file in source distribution;do echo "$file" "$part";done;done | xargs -P 3 -n2 bash -c 'run_pair77 "$0" "$1"'
```


```bash
pair_program=$(cat <<'PAIR77'
from pathlib import Path
import os,json,re,hashlib,sys,subprocess
root=Path('forks/fork_4')
p=root/'analysis/v76-plan'
pin='687783b340c48bbcbabab5ea5a5e4cc0a164dd2da4c236f4b34d7e27538d6ae6'
archive='b5172a446d78e609002d37b513f277a28abc0843f5b4185bd15d003c97ead7eb'
def h77(b):return hashlib.sha256(b).hexdigest()
raw=(p/'replay.md').read_bytes()
assert raw==subprocess.check_output(['git','show','0d5d62a7881b5131f78d7709b9063fa5ec7fe036:'+str(p/'replay.md')])
parts77=dict(re.findall(r"^### (\w+)\n\n\x60{3}python\n(.*?)\n\x60{3}",raw.decode(),re.M|re.S))
tag77,key77=sys.argv[1:]
here=Path('/tmp/oro-f4-v1/v85-build/extra')/tag77
here.mkdir(parents=True,exist_ok=True)
file77=root/('dist/agent.py' if tag77=='distribution' else 'agent.py')
assert h77(file77.read_bytes())==pin
env77={}
exec(parts77['common'].replace('v76-study','v85-build/extra/'+tag77),env77)
original77=env77['trial']
def read77(k):
    if k!='SIXY':return original77(k)
    x=file77.read_bytes()
    assert h77(x)==pin
    return x
env77['trial']=read77
part=parts77[key77].replace('v76-study','v85-build/extra/'+tag77)
if key77=='formsY':
    for k in ('S','V'):
        old="v.method_changes(trial('"+k+"'),trial('SIXY'))"
        assert part.count(old)==1
        part=part.replace(old,"v.method_changes(trial('"+k+"'),original77('SIXY'))")
    assert h77(original77('SIXY'))==archive
    assert env77['v'].method_changes(original77('SIXY'),read77('SIXY'))==['CartGate.grants','CartGate.message_evidence','CartGate.payment_warning','CartGate.quote_matches','CartGate.required_payment_exit','CartGate.send_allowed','CartLines.basket_ok','HrAddCheck.hr_add_note','HrCore.check_duties','HrCore.deferred_offer','Loom.cart_moves','Loom.swap_checkout','Runtime.act','SearchOpening.opening_queries','SearchStore.single_stated','SearchStore.stated_wanted']
    env77['original77']=original77
if key77=='dispatchY':
    (here/'out/basket.json').write_bytes((p/'out/basket.json').read_bytes())
if key77=='replyY':
    ids=json.loads((p/'out/variants.json').read_bytes())
    for k,item in list(ids.items()):
        blob=read77(k)
        fp=dict(sha256=h77(blob),bytes=len(blob))
        if k!='SIXY':assert item==fp
        else:ids[k]=fp
        (here/('case-'+k+'.py')).write_bytes(blob)
    (here/'out/variants.json').write_text(json.dumps(ids))
if key77=='rerunY':
    part=part.split("result={}")[0]+"""
previous_agent=v.load('v83',(root84/'agent_v83.py').read_bytes())
agent=v.load('v85',trial('SIXY'))
records={}
diff={}
for i,record in sorted(ref.items(),reverse=True):
    j,k=i.split('/')
    a,b=[v.Visit(m,int(j),cases[k]).run()for m in (previous_agent,agent)]
    assert digest(a)==record['hash']
    records[i]=[digest(a),digest(b)]
    if a==b:continue
    assert a['wire'][0]==b['wire'][0] and a['contacts']==b['contacts']==1 and a['calls']==b['calls']==9
    assert a['finished'] and b['finished']
    if k=='envelope_keep':
        assert {k for k in a if a[k]!=b[k]}=={'events'} and b['path']=='QBP'
    else:
        assert k=='envelope' and a['path']=='QBP'and b['path']=='QX'
    diff[i]=[a,b]
assert set(diff)=={f'{i}/{k}'for i in range(3)for k in ('envelope','envelope_keep')}
assert len(records)==96
export('rerunY',dict(changed=diff,hashes=records))
"""
    env77['root84']=root
exec(part,env77)
produced=here/'out'/(key77+'.json')
expected=(p/'out'/produced.name).read_bytes()
assert h77(expected)==json.loads((p/'out/verified.json').read_bytes())['evidence'][produced.name]
if key77=='replyY':
    previous=json.loads(expected)
    next81=json.loads(produced.read_bytes())
    assert previous['statements'][9]=='My previous message said, please proceed.'
    change=next81['arms']['SIXY']['changes']
    targets={str(i)+'/9'for i in range(3)}
    assert set(change)-set(previous['arms']['SIXY']['changes'])==targets
    for i in targets:
        a,b=previous['control'][i],change[i]
        assert a['path']=='BQPP' and b['path']=='BQX' and a['financial']['unsupported']==1 and not b['financial']['charges']
        previous['arms']['SIXY']['changes'][i]=b
    previous['arms']['SIXY']['unsupported']=3
    assert next81==previous and h77(produced.read_bytes())=='1f4c1080785ec386184e2fdb715df417a765a4d73a015e3bf4a3e4d5dbca0f37'
    expected=produced.read_bytes()
if key77=='rerunY':
    x=json.loads(produced.read_bytes())
    baseline={k:a for k,(a,b)in x['hashes'].items()}
    assert env77['digest'](baseline)==json.loads(expected)['SIXY']['digest']
    expected=produced.read_bytes()
assert produced.read_bytes()==expected,(tag77,key77)
(here/(key77+'.ok')).write_text(h77(expected))
print('verified',tag77,key77,flush=True)
PAIR77
)
run_pair77(){
  local path=/tmp/oro-f4-v1/v85-build/extra/$1
  mkdir -p "$path"
  if test -f "$path/$2.ok";then return 0;fi
  if python3 -IB - "$1" "$2" <<< "$pair_program" > "$path/$2.log" 2>&1;then echo done "$1" "$2";else echo failed "$1" "$2";tail -9 "$path/$2.log" |cut -c1-168;return 1;fi
}
export pair_program
export -f run_pair77
for part in formsY ownersY unseenY languageY rerunY dispatchY extraY replyY;do for file in source distribution;do echo "$file" "$part";done;done | xargs -P 2 -n2 bash -c 'run_pair77 "$0" "$1"'
```


```bash
python3 -IB - <<'COLLECT77'
from pathlib import Path
import hashlib,json,csv,shutil,sys
def h(b):return hashlib.sha256(b).hexdigest()
def get(f):return json.loads(f.read_bytes())
def pack(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
root=Path('forks/fork_4')
lab=root/'analysis/v85-build'
z=lab/'out'
tmp=Path('/tmp/oro-f4-v1/v85-build')
payloads=["unit","holdout","amount","contrasts","revisions","attributes","wording","trace","aliases","moves","payment","compare","names","reserved","adaptive","visits","history","chains","mixed","check","previous","terms","contract","pay","cart","answers","bounds"]+['init','graph']
older='formsY ownersY unseenY languageY rerunY dispatchY extraY replyY'.split()
inventory='inventory.json bindings.csv functions.csv fields.csv dependencies.csv access.csv dispatch.csv receivers.csv observed.csv observed_calls.csv'.split()
def csvrows(path):
    with path.open()as f:return list(csv.DictReader(f))
result={}
for label,p in [('source','agent.py'),('distribution','dist/agent.py')]:
    path=root/p
    pin=h(path.read_bytes())
    assert pin=='687783b340c48bbcbabab5ea5a5e4cc0a164dd2da4c236f4b34d7e27538d6ae6'
    folder=tmp/'pairs'/label
    checks={}
    for k in payloads:
        row=get(folder/(k+'.ok'))
        assert not row.keys()&checks.keys()
        checks.update(row)
    for k,b in checks.items():
        d=get(folder/'out'/(k+'.json'))
        if k=='chainsY':d=d['arms']
        assert b==h(pack(d).encode()),k
    for k in older:
        folder2=tmp/'extra'/label
        assert h((folder2/'out'/(k+'.json')).read_bytes())==(folder2/(k+'.ok')).read_text()
        checks[k]=(folder2/(k+'.ok')).read_text()
    assert len(checks)==36,len(checks)
    for k in ('names','quotes','reserved','attributes','wording'):
        data=(folder/'out'/(k+'.json')).read_bytes()
        dest=z/('recheck-'+k+'.json')
        if label=='source':dest.write_bytes(data)
        assert dest.read_bytes()==data
    for name,file in [('multiY',folder/'out/multiY.json'),('visitsY',folder/'out/visitsY.json'),('timeline',folder/'out/timeline.json'),('speech75',folder/'speech75.raw'),('preserveY',folder/'out/preserveY.json'),('replyY',folder2/'out/replyY.json'),('rerunY',folder2/'out/rerunY.json')]:
        dest=z/('recheck-'+name+'.json')
        if label=='source':dest.write_bytes(file.read_bytes())
        assert dest.read_bytes()==file.read_bytes()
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
    a,b=({r['variable' if item=='fields'else 'function']:r for r in csvrows(f/(item+'.csv'))}for f in (root/'analysis/v84-build/out',z))
    for one in (a,b):
        for row in one.values():row.pop('line',None);row.pop('first_line',None)
    result[item]=dict(added=sorted(b.keys()-a.keys()),removed=sorted(a.keys()-b.keys()),changed=sorted(k for k in a.keys()&b.keys()if a[k]!=b[k]))
    print(item,result[item])
(z/'paired.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
COLLECT77
```


```bash
python3 -IB - <<'ALIAS85'
from pathlib import Path
import ast,hashlib,csv,json
root=Path('forks/fork_4')
out=root/'analysis/v85-build/out'
b=(root/'agent_v84.py').read_bytes()
assert hashlib.sha256(b).hexdigest()=='3cc8613ccb4ff72199117bb085f788f7fa67f8ad36426312aa3963e88b6d513f'
def act(src):
    start=src.index('  def act(self,name:str,args:Row)')
    end=src.index('  def current_supply_reply(',start)
    return src[start:end]
def audit(path):
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='687783b340c48bbcbabab5ea5a5e4cc0a164dd2da4c236f4b34d7e27538d6ae6'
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
    assert pre==post[:1]+post[2:]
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
ALIAS85
```
