"""Verify the program, every selected observation, order invariance, regressions and version metadata."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy
H=Path(__file__).resolve().relative_to(Path.cwd()).parent
G=runpy.run_path(str(H/'implement-Codex.py'))
F,P,read,pin,git,sha=[G[n]for n in ('F','P','read','PIN','git','sha')]
V=H.parent/'v94-dependencies'
meta=dict(bytes=899480,sha256=pin,room=519)
arm='terms96'
def digest(v):return sha(json.dumps(v,sort_keys=True).encode())
def doc(n):return read(H/(n+'-Codex.json'))
def compressed(n):
    raw=(H/(n+'-Codex.json.xz')).read_bytes()
    assert sha(raw)==doc(n)['archive']
    return json.loads(lzma.decompress(raw))
def broad(q):
    source=read(H.parent/'v95-build/observations-Codex.json')
    result={}
    for k,h in source.items():
        p=q/k.replace('proof95',arm)
        raw=p.read_bytes()
        if sha(raw)!=h:
            assert k.split('-')[0]in ('branch','combined'),k
            data=json.loads(raw)
            assert any(arm in a for a in data)
            old={key.replace(arm,'proof95',1):v for key,v in data.items()}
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
            files=list((H.parent/'v94-plan').glob('retention-*.json*'))
            assert len(files)==8
            for f in files:assert f.read_bytes()==(root/f.name).read_bytes(),f
        else:
            f=V/(n+'-Codex.json')
            tag='program'if n=='coastal'else'source'
            assert read(root/f.name)=={**read(f),tag:pin if n=='survival'else meta}
            f=f.with_suffix('.json.xz')
            assert f.read_bytes()==(root/f.name).read_bytes()
    return result
def timing(m):
    from statistics import median
    rows=m['measurements']
    counts=Counter(r[1]for r in rows if r[0]==0)
    assert len(rows)==3291 and len(counts)==28 and all(0<=r[3][-1]<=r[4][-1]for r in rows)
    stats={}
    for i,k in enumerate(('cpu','wall')):
        stats[k+'_paired_median_ms']=round(median([(r[4][i]-r[3][i])/1e6 for r in rows]),4)
        for t,n in ((3,'base95'),(4,'terms96')):
            values=sorted(r[t][i]/1e6 for r in rows)
            stats[n+'_'+k+'_ms']=[round(median(values),4),round(values[len(rows)*95//100],4),round(max(values),4)]
    return dict(rows=sum(counts.values()),groups=counts,schedules=m['schedules'],paired=len(rows),timing=stats,minimum_remaining=min(r[4][-1]for r in rows))
def record(h):
    plan=read(P/'decision-Codex.json')
    v=doc('physical')
    assert v['guards']==read(P/'guards-Codex.json')
    assert set(plan['results'])==set(v['panels'])and len(v['panels'])==30
    total=Counter()
    for n,r in v['panels'].items():
        t=plan['results'][n]
        assert r['visits']==t['n']and r['observed']==t.get('target',t.get('digest'))
        if n in ('outdoor','cards'):continue
        assert r['inputs']==t['inputs']
        a=r['outcomes']
        for k in a.keys()&t['stats']['all'].keys():assert a[k]==t['stats']['all'][k]
        if n not in ('stress','extension','held','fees','limits','beacon'):total.update(a)
    assert total==v['primary'] and not total['unfinished']
    assert v['primary']['correct']==33076 and v['primary']['n']==34640
    assert v['primary']['charges']==1284 and v['primary']['valid']==10528
    assert not any(plan['primary'][k] for k in ('new','lost','harmful','extra','contacts','sent','local'))
    m=compressed('mix')
    assert timing(m)==doc('mix')['results']
    assert m['observed']==json.loads(lzma.decompress((P/'mixed-Codex.json.xz').read_bytes()))['observed']
    assert len(m['observed'])==1097 and len(set(m['schedules']))==1
    assert h['current']==49 and h['trial']==meta and h['control']['sha256']==G['BASE']
    assert h['historical']==read(H.parent/'v95-build/validation-Codex.json')['historical']['historical']
    assert h['replay']['wins']==51 and h['replay']['cases']==74 and h['replay']['requests']==1392
    assert len(h['reconciled'])==13 and h['checked_locations']==470 and h['worst']=='worst 0'
    assert len(doc('observations'))==71
    assert doc('development')['artifact_sha256']==pin and doc('development')['ok']
    assert len(doc('outdoor')['changes'])==10
    return dict(plan=G['PLAN'],control=G['BASE'],source=meta,physical=plan['primary'],historical=h,release=False,
        evidence={n:digest(doc(n))for n in ('mix','physical','edits','observations','development','outdoor')})
def validate(q,ref):
    raw=G['build']()
    run=q/('retained-'+arm)
    assert raw==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    for p in (q,run):assert (p/f'arms/{arm}.py').read_bytes()==raw
    assert doc('physical')==read(q/'physical.json')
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
    results=broad(q)
    for name,file in [('development',q/'development.json'),('physical',q/'physical.json'),('outdoor',run/'outdoor-detail.json')]:
        (H/(name+'-Codex.json')).write_bytes(file.read_bytes())
    (H/'team-Codex.txt').write_bytes((run/'team.txt').read_bytes())
    (H/'observations-Codex.json').write_text(json.dumps(results,sort_keys=True,indent=1)+'\n')
    m=(q/'mix.json.xz').read_bytes()
    (H/'mix-Codex.json.xz').write_bytes(m)
    info=timing(json.loads(lzma.decompress(m)))
    (H/'mix-Codex.json').write_text(json.dumps(dict(archive=sha(m),results=info),sort_keys=True,indent=1)+'\n')
    (H/'validation-Codex.json').write_text(json.dumps(validate(q,ref),sort_keys=True,indent=1)+'\n')
def frozen():
    r=read(F/'agent_v96.json')
    raw=(F/'agent_v96.py').read_bytes()
    assert raw==G['build']()and r['artifact']==dict(bytes=len(raw),sha256=pin)
    assert r['version']==96 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    gate=read(F/'dist/gate-v96.json')
    assert gate==doc('development')and r['gates']['compared']==gate['compared']
    v=doc('validation')
    assert record(v['historical'])==v
    print('Verified frozen v96',pin)
if __name__=='__main__':
    if sys.argv[1:]==['--frozen']:frozen()
    elif sys.argv[1]=='--capture':capture(*map(Path,sys.argv[2:]))
    else:assert validate(*map(Path,sys.argv[1:]))==doc('validation')
