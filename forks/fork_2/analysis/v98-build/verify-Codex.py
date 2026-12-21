"""Reconcile the build, physical observations, chronological interventions and frozen files."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy,inspect
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
B=J.parent/'v97-build'
A=J.parent
P=A/'v98-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
F,read,sha,pin,git,meta=[I[k]for k in ('F','read','sha','PIN','git','META')]
V=runpy.run_path(str(B/'verify-Codex.py'))
def doc(n):return read(J/(n+'-Codex.json'))
def digest(v):return sha(json.dumps(v,sort_keys=True,separators=(',',':')).encode())
def history(ref,h):
    old=runpy.run_path(str(B/'history-Codex.py'))
    src=inspect.getsource(old['compare'])
    for a,b in [('v96-build','v97-build'),('terms96','pair97'),("replace('_fm','_full')","replace('_s(','_scan(')"),('steps==moved==470','steps==470 and moved==0')]:
        assert a in src
        src=src.replace(a,b)
    env=dict(old,T=I,J=J,choice='wait98')
    exec(compile(src,'v98-history','exec'),env)
    return env['compare'](ref,h)
def broad(q):
    result={}
    for name,pin0 in read(B/'observations-Codex.json').items():
        p=q/name.replace('pair97','wait98')
        raw=p.read_bytes()
        if sha(raw)!=pin0:
            assert name.split('-')[0]in ('branch','combined'),name
            data=json.loads(raw)
            prior={k.replace('wait98','pair97',1):v for k,v in data.items()}
            assert len(data)==len(prior)and sha(json.dumps(prior,sort_keys=True).encode()+b'\n')==pin0
        result[p.name]=sha(raw)
    assert len(result)==71
    assert read(q/'panels-Codex.json')==dict(read(A/'v86-plan/panels-Codex.json'),arm='wait98')
    assert read(q/'waiver-state-Codex.json')==read(A/'v91-plan/waiver-state-Codex.json')
    store=(q/'store.log').read_text()
    assert 'Ran 19 tests'in store and '\nOK\n'in store and 'solved 23 of 23 scenarios'in store and 'FAILED ('not in store
    for study in ('survival','cross','coastal','weaving'):
        root=q/'focus'/('retention'if study=='weaving'else study)
        assert sha((root/'arms/wait98.py').read_bytes())==pin
        f=study+'-Codex.json'
        assert (root/(f+'.xz')).read_bytes()==(B/(f+'.xz')).read_bytes(),study
        field='program'if study=='coastal'else 'source'
        assert read(root/f)=={**read(B/f),field:pin if study in ('survival','weaving')else meta},study
        if study=='coastal':
            for order in ('alternating','reversed','reloaded'):
                assert sha((root/('wait98-'+order+'.json')).read_bytes())==read(B/f)['records']
    old=A/'v94-plan'
    root=q/'focus/retention'
    for k in ('shops','dialogue'):
        f='retention-'+k+'.json'
        assert (root/f).read_bytes()==(old/f).read_bytes()
    assert read(root/'edits-checked.json')=={k:r for k,r in read(old/'retention-edits.json').items()if k!='interruptions'}
    return result
def timing(data):
    r=V['timing'](data)
    r['timing']={k.replace('base96','base97').replace('pair97','wait98'):v for k,v in r['timing'].items()}
    return r
def record(h):
    x=doc('physical')
    assert x==read(B/'physical-Codex.json')
    assert x['primary']['correct']==33624 and x['primary']['valid']==10528 and x['primary']['charges']==832
    assert sum(v['visits']for v in x['panels'].values())==39554
    prior=read(B/'authority-Codex.json')
    auth=doc('authority')
    assert auth['program']==pin and auth['probe']==prior['probe']
    assert auth['per_schedule']==1038 and len(auth['schedules'])==3 and len(set(auth['schedules']))==1
    assert auth['groups'].keys()==prior['groups'].keys()
    totals=Counter()
    for n,r in auth['groups'].items():
        assert r['inputs']==prior['groups'][n]['inputs']and r['baseline']==prior['groups'][n]['digest']
        t=r['stats']
        if n=='protected':
            assert t==read(P/'interactions-Codex.json')['stats']['joint'][n] and not t['changed']
        else:
            assert t==read(P/'complete-Codex.json')['results']['joint']['stats'][n]
            totals.update(t)
    assert totals==read(P/'verified-Codex.json')['comparisons']['complete']['joint']['all']
    assert (totals['correct'],totals['gains'],totals['lost'],totals['charges'],totals['forbidden_ops'])==(6432,672,0,2256,5184)
    interval=json.loads(lzma.decompress((B/'interval-Codex.json.xz').read_bytes()))
    pack=runpy.run_path(str(B/'interval-Codex.py'))['pack']
    assert doc('interval')==dict(program=pin,visits=216,observed=sha(pack(interval['rows']['pair97'])))
    raw=(J/'mix-Codex.json.xz').read_bytes()
    mix=json.loads(lzma.decompress(raw))
    assert doc('mix')==dict(archive=sha(raw),results=timing(mix))
    control=V['compressed']('mix')['observed']
    assert mix['observed']=={k:[t,t]for k,(b,t)in control.items()}and len(set(mix['schedules']))==1
    assert len(doc('observations'))==71
    assert h['trial']==meta and h['control']['sha256']==I['BASE']
    assert h['historical']==read(B/'validation-Codex.json')['historical']['historical']
    assert h['current']==49 and h['worst']=='worst 0'and h['checked_locations']==470 and len(h['reconciled'])==13
    assert h['replay']['wins']==51 and h['replay']['cases']==74 and h['replay']['requests']==1392
    gate=doc('development')
    assert gate['ok'] and gate['artifact_sha256']==pin and gate['compared']==h['compared']
    assert doc('outdoor')==read(B/'outdoor-Codex.json')
    return dict(control=I['BASE'],program=meta,plan=I['PLAN'],physical=x['primary'],chronological=totals,historical=h,
        evidence={n:digest(doc(n))for n in ('mix','physical','authority','observations','development','interval','outdoor')})
def validate(q,ref):
    data=I['build']()
    h=q/'retained-wait98'
    for p in (q/'arms/wait98.py',h/'arms/wait98.py',F/'agent.py',F/'dist/agent.py'):assert p.read_bytes()==data
    assert doc('development')==read(q/'development.json')==dict(read(h/'build.json'),artifact=str(F/'dist/agent.py'))
    assert doc('outdoor')==read(h/'outdoor-detail.json')
    assert (J/'team-Codex.txt').read_bytes()==(h/'team.txt').read_bytes()
    for n in ('physical','authority','interval'):assert doc(n)==read(q/(n+'.json'))
    left,right=[json.loads(lzma.decompress(p.read_bytes()))for p in (J/'mix-Codex.json.xz',q/'mix.json.xz')]
    assert left['schedules']==right['schedules'] and left['observed']==right['observed']
    for a,b in zip(left['measurements'],right['measurements'],strict=True):
        assert a[:3]==b[:3]and a[3][-1]==a[4][-1]==b[3][-1]==b[4][-1]
    assert broad(q)==doc('observations')
    return record(history(ref,h))
def capture(q,ref):
    h=q/'retained-wait98'
    for n in ('physical','authority','interval','development'):(J/(n+'-Codex.json')).write_bytes((q/(n+'.json')).read_bytes())
    (J/'outdoor-Codex.json').write_bytes((h/'outdoor-detail.json').read_bytes())
    (J/'team-Codex.txt').write_bytes((h/'team.txt').read_bytes())
    raw=(q/'mix.json.xz').read_bytes()
    (J/'mix-Codex.json.xz').write_bytes(raw)
    def write(n,v):(J/(n+'-Codex.json')).write_text(json.dumps(v,indent=1,sort_keys=True)+'\n')
    write('mix',dict(archive=sha(raw),results=timing(json.loads(lzma.decompress(raw)))))
    write('observations',broad(q))
    write('validation',validate(q,ref))
def frozen():
    r=read(F/'agent_v98.json')
    raw=(F/'agent_v98.py').read_bytes()
    assert raw==I['build']()and r['artifact']==dict(bytes=len(raw),sha256=pin)
    assert r['version']==98 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    gate=read(F/'dist/gate-v98.json')
    assert gate==doc('development') and r['gates']['compared']==gate['compared']
    v=doc('validation')
    assert record(v['historical'])==v
    print('Verified frozen v98',pin)
if __name__=='__main__':
    if sys.argv[1:]==['--frozen']:frozen()
    elif sys.argv[1]=='--capture':capture(*map(Path,sys.argv[2:]))
    else:assert validate(*map(Path,sys.argv[1:]))==doc('validation')
