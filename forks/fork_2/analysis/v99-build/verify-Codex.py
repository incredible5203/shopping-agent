"""Reconcile the build, physical observations, chronological interventions and frozen files."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy,inspect
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
B=J.parent/'v97-build'
W=J.parent/'v98-build'
A=J.parent
P=A/'v99-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
F,read,sha,pin,git,meta=[I[k]for k in ('F','read','sha','PIN','git','META')]
V=runpy.run_path(str(B/'verify-Codex.py'))
def doc(n):return read(J/(n+'-Codex.json'))
def digest(v):return sha(json.dumps(v,sort_keys=True,separators=(',',':')).encode())
def history(ref,h):
    old=runpy.run_path(str(B/'history-Codex.py'))
    src=inspect.getsource(old['compare'])
    for a,b in [('v96-build','v98-build'),('terms96','wait98'),("replace('_fm','_full')","replace('_a(','_rxall(').replace('_r(','_rspl(').replace('_e(','_esc(').replace('_u(','_sub(')"),('steps==moved==470','steps==470 and moved==76')]:
        assert a in src
        src=src.replace(a,b)
    # A line event records the state on arrival, before that statement runs.
    # Both traces first observe the previous mandate assignment at 8006.
    # Check all observed values and both neighboring lines, including this
    # changed destination, before using the common line reconciler.
    previous,current=[read(d/'history/controls.json')['previous']['changes']['trace']for d in (ref,h)]
    before,after=[(d/f'arms/{arm}.py').read_text().splitlines()for d,arm in ((ref,'wait98'),(h,'carry99'))]
    assert before[8004]==after[8004] and 'self.mandate=' in before[8004]
    assert before[8005].strip().startswith('if not literal and ')and after[8005].strip().startswith('printed=direct and ')
    assert before[8005].replace('not literal and','not(literal or printed)and')==after[8006]
    sites=Counter()
    assert previous.keys()==current.keys()
    for k in previous:
        left,right=[table[k]['after']['raw']['changes']for table in (previous,current)]
        for x,y in zip(left,right,strict=True):
            assert x[1:]==y[1:]
            assert y[0]==x[0]+int(x[0]>8006)
            sites[x[0]]+=1
    assert sites[8006]==100 and sum(sites.values())==470
    src=src.replace('steps=moved=0','lines[8006]=8006;steps=moved=0').replace('assert texts[1][ln-1]==','assert ln==8006 or texts[1][ln-1]==')
    env=dict(old,T=I,J=J,choice='carry99')
    exec(compile(src,'v99-history','exec'),env)
    return env['compare'](ref,h)
def broad(q):
    result={}
    for name,pin0 in read(W/'observations-Codex.json').items():
        p=q/name.replace('wait98','carry99')
        raw=p.read_bytes()
        if sha(raw)!=pin0:
            assert name.split('-')[0]in ('branch','combined'),name
            data=json.loads(raw)
            prior={k.replace('carry99','wait98',1):v for k,v in data.items()}
            assert len(data)==len(prior)and sha(json.dumps(prior,sort_keys=True).encode()+b'\n')==pin0
        result[p.name]=sha(raw)
    assert len(result)==71
    assert read(q/'panels-Codex.json')==dict(read(A/'v86-plan/panels-Codex.json'),arm='carry99')
    assert read(q/'waiver-state-Codex.json')==read(A/'v91-plan/waiver-state-Codex.json')
    store=(q/'store.log').read_text()
    assert 'Ran 19 tests'in store and '\nOK\n'in store and 'solved 23 of 23 scenarios'in store and 'FAILED ('not in store
    for study in ('survival','cross','coastal','weaving'):
        root=q/'focus'/('retention'if study=='weaving'else study)
        assert sha((root/'arms/carry99.py').read_bytes())==pin
        f=study+'-Codex.json'
        if study=='survival':
            assert (root/(f+'.xz')).read_bytes()==(J/(f+'.xz')).read_bytes()
            assert read(root/f)==doc('survival')and doc('survival')['source']==pin
            continue
        assert (root/(f+'.xz')).read_bytes()==(B/(f+'.xz')).read_bytes(),study
        field='program'if study=='coastal'else 'source'
        assert read(root/f)=={**read(B/f),field:pin if study in ('survival','weaving')else meta},study
        if study=='coastal':
            for order in ('alternating','reversed','reloaded'):
                assert sha((root/('carry99-'+order+'.json')).read_bytes())==read(B/f)['records']
    old=A/'v94-plan'
    root=q/'focus/retention'
    for k in ('shops','dialogue'):
        f='retention-'+k+'.json'
        assert (root/f).read_bytes()==(old/f).read_bytes()
    assert read(root/'edits-checked.json')=={k:r for k,r in read(old/'retention-edits.json').items()if k!='interruptions'}
    return result
def timing(data):
    r=V['timing'](data)
    r['timing']={k.replace('base96','base98').replace('pair97','carry99'):v for k,v in r['timing'].items()}
    return r
def record(h):
    x=doc('physical')
    prev=read(W/'physical-Codex.json')
    target=read(P/'screen-carry-Codex.json')
    assert target['program']['sha256']==I['PLANNED'] and x['panels'].keys()==target['results'].keys()
    for n,r in x['panels'].items():
        assert r['observed']==target['results'][n]['observed']
        assert r['visits']==target['results'][n]['n']
        assert r.get('inputs')==prev['panels'][n].get('inputs')
    assert x['guards']==prev['guards']and x['primary']==read(P/'verified-Codex.json')['stores']['primary']
    assert x['primary']['correct']==33832 and x['primary']['valid']==10656 and x['primary']['charges']==656
    assert sum(v['visits']for v in x['panels'].values())==39554
    prior=read(W/'authority-Codex.json')
    auth=doc('authority')
    assert auth['program']==pin and auth['probe']==prior['probe']
    assert auth['per_schedule']==1038 and len(auth['schedules'])==3 and len(set(auth['schedules']))==1
    assert auth['groups'].keys()==prior['groups'].keys()
    totals=Counter()
    for n,r in auth['groups'].items():
        assert r['inputs']==prior['groups'][n]['inputs']and r['baseline']==prior['groups'][n]['digest']
        t=r['stats']
        assert t==read(P/'full-carry-Codex.json')['stats'][n]
        if n!='protected':totals.update(t)
    assert +totals==read(P/'full-carry-Codex.json')['stats']['chronological']
    assert (totals['correct'],totals['gains'],totals['lost'],totals['charges'],totals['forbidden_ops'])==(6672,240,0,2064,4864)
    interval=json.loads(lzma.decompress((B/'interval-Codex.json.xz').read_bytes()))
    pack=runpy.run_path(str(B/'interval-Codex.py'))['pack']
    assert doc('interval')==dict(program=pin,visits=216,observed=sha(pack(interval['rows']['pair97'])))
    raw=(J/'mix-Codex.json.xz').read_bytes()
    mix=json.loads(lzma.decompress(raw))
    assert doc('mix')==dict(archive=sha(raw),results=timing(mix))
    control=json.loads(lzma.decompress((W/'mix-Codex.json.xz').read_bytes()))['observed']
    delta=json.loads(lzma.decompress((P/'screen-carry-Codex.json.xz').read_bytes()))
    assert mix['observed'].keys()==control.keys()and len(set(mix['schedules']))==1
    for name,(b,t)in mix['observed'].items():
        n,k=name.split('/',1)
        assert b==control[name][1]and t==(sha(pack(delta[n][k][2]))if k in delta.get(n,{})else b)
    assert len(mix['measurements'])==3291 and all(r[4][-1]>=r[3][-1]>=0 for r in mix['measurements'])
    assert len(doc('observations'))==71
    assert doc('caption')==runpy.run_path(str(J/'caption-Codex.py'))['check']()
    assert doc('survival')['source']==pin
    assert doc('stress')==runpy.run_path(str(J/'stress-Codex.py'))['check']()
    assert doc('continuation')==runpy.run_path(str(J/'continuation-Codex.py'))['check']()
    assert h['trial']==meta and h['control']['sha256']==I['BASE']
    assert h['historical']==read(W/'validation-Codex.json')['historical']['historical']
    assert h['current']==49 and h['worst']=='worst 0'and h['checked_locations']==470 and len(h['reconciled'])==13
    assert h['replay']['wins']==51 and h['replay']['cases']==74 and h['replay']['requests']==1392
    gate=doc('development')
    assert gate['ok'] and gate['artifact_sha256']==pin and gate['compared']==h['compared']
    assert doc('outdoor')==read(W/'outdoor-Codex.json')
    return dict(control=I['BASE'],program=meta,plan=I['PLAN'],physical=x['primary'],chronological=totals,historical=h,
        evidence={n:digest(doc(n))for n in ('mix','physical','authority','observations','development','interval','outdoor','caption','survival','continuation','stress')})
def validate(q,ref):
    data=I['build']()
    h=q/'retained-carry99'
    for p in (q/'arms/carry99.py',h/'arms/carry99.py',F/'agent.py',F/'dist/agent.py'):assert p.read_bytes()==data
    assert doc('development')==read(q/'development.json')==dict(read(h/'build.json'),artifact=str(F/'dist/agent.py'))
    assert doc('outdoor')==read(h/'outdoor-detail.json')
    assert (J/'team-Codex.txt').read_bytes()==(h/'team.txt').read_bytes()
    for n in ('physical','authority','interval'):assert doc(n)==read(q/(n+'.json'))
    left,right=[json.loads(lzma.decompress(p.read_bytes()))for p in (J/'mix-Codex.json.xz',q/'mix.json.xz')]
    assert left['schedules']==right['schedules'] and left['observed']==right['observed']
    for a,b in zip(left['measurements'],right['measurements'],strict=True):
        assert a[:3]==b[:3]and a[3][-1]==b[3][-1]and a[4][-1]==b[4][-1]
    assert broad(q)==doc('observations')
    return record(history(ref,h))
def capture(q,ref):
    h=q/'retained-carry99'
    for n in ('physical','authority','interval','development'):(J/(n+'-Codex.json')).write_bytes((q/(n+'.json')).read_bytes())
    (J/'outdoor-Codex.json').write_bytes((h/'outdoor-detail.json').read_bytes())
    (J/'team-Codex.txt').write_bytes((h/'team.txt').read_bytes())
    raw=(q/'mix.json.xz').read_bytes()
    (J/'mix-Codex.json.xz').write_bytes(raw)
    def write(n,v):(J/(n+'-Codex.json')).write_text(json.dumps(v,indent=1,sort_keys=True)+'\n')
    for name in ('survival-Codex.json','survival-Codex.json.xz'):
        (J/name).write_bytes((q/'focus/survival'/name).read_bytes())
    write('stress',runpy.run_path(str(J/'stress-Codex.py'))['check']())
    write('caption',runpy.run_path(str(J/'caption-Codex.py'))['check']())
    write('mix',dict(archive=sha(raw),results=timing(json.loads(lzma.decompress(raw)))))
    write('observations',broad(q))
    write('validation',validate(q,ref))
def frozen():
    r=read(F/'agent_v99.json')
    raw=(F/'agent_v99.py').read_bytes()
    assert raw==I['build']()and r['artifact']==dict(bytes=len(raw),sha256=pin)
    assert r['version']==99 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    gate=read(F/'dist/gate-v99.json')
    assert gate==doc('development') and r['gates']['compared']==gate['compared']
    v=doc('validation')
    assert record(v['historical'])==v
    print('Verified frozen v99',pin)
if __name__=='__main__':
    if sys.argv[1:]==['--frozen']:frozen()
    elif sys.argv[1]=='--capture':capture(*map(Path,sys.argv[2:]))
    else:assert validate(*map(Path,sys.argv[1:]))==doc('validation')
