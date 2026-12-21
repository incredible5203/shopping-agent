"""Verify the program, every selected observation, order invariance, regressions and version metadata."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy
H=Path(__file__).resolve().relative_to(Path.cwd()).parent
G=runpy.run_path(str(H/'implement-Codex.py'))
F,P,read,pin,git,sha=[G[n]for n in ('F','P','read','PIN','git','sha')]
V=H.parent/'v94-dependencies'
meta=dict(bytes=899879,sha256=pin,room=120)
arm='pair97'
def digest(v):return sha(json.dumps(v,sort_keys=True).encode())
def doc(n):return read(H/(n+'-Codex.json'))
def compressed(n):
    raw=(H/(n+'-Codex.json.xz')).read_bytes()
    assert sha(raw)==doc(n)['archive']
    return json.loads(lzma.decompress(raw))
def broad(q):
    source=read(H.parent/'v96-build/observations-Codex.json')
    result={}
    for k,h in source.items():
        p=q/k.replace('terms96',arm)
        raw=p.read_bytes()
        if sha(raw)!=h:
            assert k.split('-')[0]in ('branch','combined'),k
            data=json.loads(raw)
            assert any(arm in a for a in data)
            old={key.replace(arm,'terms96',1):v for key,v in data.items()}
            assert len(old)==len(data)and sha(json.dumps(old,sort_keys=True).encode()+b'\n')==h,k
        result[p.name]=sha(raw)
    assert len(result)==71
    assert 'Ran 19 tests' in (q/'store.log').read_text() and '\nOK\n' in (q/'store.log').read_text()
    assert 'solved 23 of 23 scenarios'in(q/'store.log').read_text()and 'FAILED ('not in(q/'store.log').read_text()
    assert read(q/'panels-Codex.json')==dict(read(H.parent/'v86-plan/panels-Codex.json'),arm=arm)
    assert read(q/'waiver-state-Codex.json')==read(H.parent/'v91-plan/waiver-state-Codex.json')
    for n in ('survival','cross','coastal','retention'):
        root=q/'focus'/n
        assert sha((root/f'arms/{arm}.py').read_bytes())==pin
        if n=='retention':
            folder=H.parent/'v94-plan'
            for name in ('shops','dialogue'):
                f=folder/f'retention-{name}.json'
                assert f.read_bytes()==(root/f.name).read_bytes()
            prior=read(folder/'retention-edits.json')
            assert read(root/'edits-checked.json')=={k:r for k,r in prior.items()if k!='interruptions'}
            for ext in ('.json','.json.xz'):
                name='weaving-Codex'+ext
                assert (root/name).read_bytes()==(H/name).read_bytes()
        elif n=='coastal':
            for ext in ('.json','.json.xz'):
                f=root/('coastal-Codex'+ext)
                assert f.read_bytes()==(H/f.name).read_bytes()
            r=doc(n)
            assert r['baseline']==read(V/'coastal-Codex.json')['records'] and r['program']==meta
            assert r['groups']['all']['correct']==2144 and r['groups']['all']['gains']==80
            for order in ('alternating','reversed','reloaded'):
                assert sha((root/f'{arm}-{order}.json').read_bytes())==r['records']
        else:
            f=V/(n+'-Codex.json')
            assert doc(n)['source']==(pin if n=='survival'else meta)
            for ext in ('.json','.json.xz'):
                name=n+'-Codex'+ext
                assert (root/name).read_bytes()==(H/name).read_bytes()
            prior=read(f)['panels']
            now=doc(n)['panels']
            assert prior.keys()==now.keys()
            assert {k for k in prior if prior[k]!=now[k]}==({'cart','closure','stress'}if n=='survival'else {'interrupted','novel','words'})
    assert doc('transfer')==read(q/'focus/transfer.json')
    return result
def timing(m):
    from statistics import median
    rows=m['measurements']
    counts=Counter(r[1]for r in rows if r[0]==0)
    assert len(rows)==3291 and len(counts)==28 and all(0<=r[3][-1]<=r[4][-1]for r in rows)
    stats={}
    for i,k in enumerate(('cpu','wall')):
        stats[k+'_paired_median_ms']=round(median([(r[4][i]-r[3][i])/1e6 for r in rows]),4)
        for t,n in ((3,'base96'),(4,'pair97')):
            values=sorted(r[t][i]/1e6 for r in rows)
            stats[n+'_'+k+'_ms']=[round(median(values),4),round(values[len(rows)*95//100],4),round(max(values),4)]
    return dict(rows=sum(counts.values()),groups=counts,schedules=m['schedules'],paired=len(rows),timing=stats,minimum_remaining=min(r[4][-1]for r in rows))
def record(h):
    ledger=doc('transfer')
    trial=ledger['rejected']
    assert trial['program']==G['EXPIRY']and sum(trial['lost'].values())==80
    assert sha((H/'expiry-Codex.json.xz').read_bytes())==trial['archive']
    for n in ('survival','cross'):
        data=compressed(n)
        assert doc(n)['source']==(pin if n=='survival'else meta)
        for k,r in data.items():
            if k in ledger:assert len(r)==ledger[k]['changes']
    assert {k:(r['changes'],r['gains'],r['removed'])for k,r in ledger.items() if k!='rejected'}==dict(
        closure=(160,160,0),stress=(4,0,0),interrupted=(32,32,0),novel=(8,0,0),words=(12,12,12))
    assert doc('recheck')['program']==G['UNPAIRED']
    assert all(r['reference']==r['repeat']!=r['observed'] for r in doc('recheck')['results'].values())
    assert doc('interval')['scores']['wide97']['illegal']==60
    assert doc('interval')['scores']['proposed97']['lost']==60
    w=doc('weaving')
    assert w['source']==pin and w['unpaired']['source']==G['UNPAIRED']
    assert sha((H/'unpaired-Codex.json.xz').read_bytes())==w['unpaired']['archive']
    assert sorted(w['unpaired']['risk'].values())==[845,845]
    diffs=compressed('weaving')
    for n,(visits,gains,correct) in dict(weaving=(776,8,608),fresh=(840,8,552),numbers=(840,8,552),interruptions=(60,4,52)).items():
        s=w['groups'][n]
        assert s['visits']==visits and s['gains']==gains==len(diffs[n]) and s['correct']==correct
        prior=read(H.parent/'v94-plan'/('retention-'+('edits' if n=='interruptions'else n)+'.json'))[n]
        assert s['baseline']==prior['sha256']and prior['correct']+gains==correct
        assert all(b['errors']and not t['errors']for b,t in diffs[n].values())
    assert doc('interval')['programs']['pair97']==pin
    assert doc('interval')['scores'][arm]==dict(n=216,correct=216,illegal=0,lost=0)
    assert doc('rejected')['program']==G['PROPOSAL']
    assert doc('rejected')['scores']==dict(gains=80,lost=40,changed=144)
    assert len(compressed('interval')['cases'])==216
    assert len(compressed('rejected'))==144
    assert doc('coastal')['records']=='26aad09dc02f24432bc0a403b0406ae5efeb37c9a6e9ed99c08876888bf2c6e6'
    assert len(compressed('coastal'))==doc('coastal')['groups']['all']['changed']
    scope=runpy.run_path(str(H/'scope-Codex.py'))
    plan,stats=scope['reference']()
    v=doc('physical')
    baseline=read(H.parent/'v96-build/physical-Codex.json')
    assert v['guards']==baseline['guards']
    assert set(plan['results'])==set(v['panels'])and len(v['panels'])==30
    total=Counter()
    for n,r in v['panels'].items():
        t=plan['results'][n]
        assert r['visits']==t['n']and r['observed']==t['observed']
        if n in ('outdoor','cards'):continue
        assert r['inputs']==baseline['panels'][n]['inputs']
        if n not in ('stress','extension','held','fees','limits','beacon'):total.update(r['outcomes'])
    assert total==v['primary'] and not total['unfinished']
    assert total['missed']==baseline['primary']['missed']==144
    assert all(value==stats['edit' if k=='forbidden' else k] for k,value in total.items() if k!='missed')
    assert total['correct']==33624 and total['n']==34640 and total['charges']==832 and total['valid']==10528
    assert not any(stats[k] for k in ('new','lost','extra','contacts','local'))
    m=compressed('mix')
    assert timing(m)==doc('mix')['results']
    old=json.loads(lzma.decompress((H.parent/'v96-build/mix-Codex.json.xz').read_bytes()))['observed']
    changes=json.loads(lzma.decompress((P/'pair-Codex.json.xz').read_bytes()))
    for n,r in scope['rows']().items():changes[n].update(r)
    assert old.keys()==m['observed'].keys()
    for k,(b,t) in m['observed'].items():
        n,key=k.split('/',1)
        assert b==old[k][1]
        delta=changes.get(n,{})
        assert t==(sha(json.dumps(delta[key],sort_keys=True,separators=(',',':')).encode()) if key in delta else b)
    assert len(m['observed'])==1097 and len(set(m['schedules']))==1
    auth=doc('authority')
    modified=compressed('authority')
    assert {k:len(v)for k,v in modified.items()if v}==dict(adverse=48,protected=96)
    assert auth['program']==pin and auth['per_schedule']==1038 and len(auth['schedules'])==3 and len(set(auth['schedules']))==1
    assert auth['probe']==read(P/'controls-Codex.json')['probes']['pair']
    correct=dict(protected=376,follow=640,language=896,recovery=360,cross=1080,adverse=576,early=1440,staged=768)
    assert {n:r['stats']['correct'] for n,r in auth['groups'].items()}==correct
    assert sum(r['stats']['n'] for r in auth['groups'].values())==11272
    for name,r in read(P/'controls-Codex.json')['histories'].items():
        assert auth['groups'][name]['digest']==r['digest']
    for name,g in read(P/'split-Codex.json')['results'].items():
        row=auth['groups'][name]['stats']
        for k,f in [('n','n'),('valid','valid'),('charges','unapproved'),('edit','edit_visits'),('forbidden_ops','forbidden_ops')]:
            assert row[k]==g['pair']['all'][f],(name,k,row,g['pair']['all'])
    assert h['current']==49 and h['trial']==meta and h['control']['sha256']==G['BASE']
    assert h['historical']==read(H.parent/'v96-build/validation-Codex.json')['historical']['historical']
    assert h['replay']['wins']==51 and h['replay']['cases']==74 and h['replay']['requests']==1392
    assert len(h['reconciled'])==13 and h['checked_locations']==470 and h['worst']=='worst 0'
    assert len(doc('observations'))==71
    assert doc('development')['artifact_sha256']==pin and doc('development')['ok']
    assert not doc('outdoor')['changes']
    return dict(plan=G['PLAN'],control=G['BASE'],source=meta,physical=stats,historical=h,release=False,
        evidence={n:digest(doc(n))for n in ('mix','physical','edits','observations','development','outdoor','authority','coastal','interval','rejected','weaving','scope','transfer','survival','cross','recheck','literal')})
def validate(q,ref):
    raw=G['build']()
    run=q/('retained-'+arm)
    assert raw==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    for p in (q,run):assert (p/f'arms/{arm}.py').read_bytes()==raw
    assert (q/'authority.json.xz').read_bytes()==(H/'authority-Codex.json.xz').read_bytes()
    assert doc('physical')==read(q/'physical.json') and doc('authority')==read(q/'authority.json')
    assert doc('development')==read(q/'development.json')==dict(read(run/'build.json'),artifact=str(F/'dist/agent.py'))
    m=compressed('mix')
    other=json.loads(lzma.decompress((q/'mix.json.xz').read_bytes()))
    assert m['observed']==other['observed'] and m['schedules']==other['schedules']
    for x,y in zip(m['measurements'],other['measurements'],strict=True):
        assert x[:3]==y[:3] and x[3][-1]==y[3][-1]<=x[4][-1]==y[4][-1]
    assert broad(q)==doc('observations')
    history=runpy.run_path(str(H/'history-Codex.py'))['compare'](ref,run)
    return record(history)
def capture(q,ref):
    run=q/('retained-'+arm)
    for ext in ('.json','.json.xz'):
        name='weaving-Codex'+ext
        (H/name).write_bytes((q/'focus/retention'/name).read_bytes())
        name='coastal-Codex'+ext
        (H/name).write_bytes((q/'focus/coastal'/name).read_bytes())
        for n in ('survival','cross'):
            name=n+'-Codex'+ext
            (H/name).write_bytes((q/'focus'/n/name).read_bytes())
    (H/'transfer-Codex.json').write_bytes((q/'focus/transfer.json').read_bytes())
    (H/'authority-Codex.json.xz').write_bytes((q/'authority.json.xz').read_bytes())
    results=broad(q)
    for name,file in [('development',q/'development.json'),('physical',q/'physical.json'),('outdoor',run/'outdoor-detail.json'),('authority',q/'authority.json')]:
        (H/(name+'-Codex.json')).write_bytes(file.read_bytes())
    (H/'team-Codex.txt').write_bytes((run/'team.txt').read_bytes())
    (H/'observations-Codex.json').write_text(json.dumps(results,sort_keys=True,indent=1)+'\n')
    m=(q/'mix.json.xz').read_bytes()
    (H/'mix-Codex.json.xz').write_bytes(m)
    info=timing(json.loads(lzma.decompress(m)))
    (H/'mix-Codex.json').write_text(json.dumps(dict(archive=sha(m),results=info),sort_keys=True,indent=1)+'\n')
    (H/'validation-Codex.json').write_text(json.dumps(validate(q,ref),sort_keys=True,indent=1)+'\n')
def frozen():
    r=read(F/'agent_v97.json')
    raw=(F/'agent_v97.py').read_bytes()
    assert raw==G['build']()and r['artifact']==dict(bytes=len(raw),sha256=pin)
    assert r['version']==97 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    gate=read(F/'dist/gate-v97.json')
    assert gate==doc('development')and r['gates']['compared']==gate['compared']
    v=doc('validation')
    assert record(v['historical'])==v
    print('Verified frozen v97',pin)
if __name__=='__main__':
    if sys.argv[1:]==['--frozen']:frozen()
    elif sys.argv[1]=='--capture':capture(*map(Path,sys.argv[2:]))
    else:assert validate(*map(Path,sys.argv[1:]))==doc('validation')
