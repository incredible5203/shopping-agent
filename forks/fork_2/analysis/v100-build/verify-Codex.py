"""Reconcile the build, physical observations, chronological interventions and frozen files."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy,inspect
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
B=J.parent/'v97-build'
W=J.parent/'v99-build'
A=J.parent
P=A/'v100-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
F,read,sha,pin,git,meta=[I[k]for k in ('F','read','sha','PIN','git','META')]
V=runpy.run_path(str(B/'verify-Codex.py'))
def doc(n):return read(J/(n+'-Codex.json'))
def digest(v):return sha(json.dumps(v,sort_keys=True,separators=(',',':')).encode())
def history(ref,h):
    old=runpy.run_path(str(B/'history-Codex.py'))
    src=inspect.getsource(old['compare'])
    for a,b in [('v96-build','v99-build'),('terms96','carry99'),("replace('_fm','_full')","replace('_fm(','_f(').replace('_ia(','_b(')"),('steps==moved==470','steps==470 and moved==0')]:
        assert a in src
        src=src.replace(a,b)
    env=dict(old,T=I,J=J,choice='reply100')
    exec(compile(src,'v100-history','exec'),env)
    return env['compare'](ref,h)
def broad(q):
    result={}
    for name,pin0 in read(W/'observations-Codex.json').items():
        p=q/name.replace('carry99','reply100')
        raw=p.read_bytes()
        if sha(raw)!=pin0:
            assert name.split('-')[0]in ('branch','combined'),name
            data=json.loads(raw)
            prior={k.replace('reply100','carry99',1):v for k,v in data.items()}
            assert len(data)==len(prior)and sha(json.dumps(prior,sort_keys=True).encode()+b'\n')==pin0
        result[p.name]=sha(raw)
    assert len(result)==71
    assert read(q/'panels-Codex.json')==dict(read(A/'v86-plan/panels-Codex.json'),arm='reply100')
    assert read(q/'waiver-state-Codex.json')==read(A/'v91-plan/waiver-state-Codex.json')
    store=(q/'store.log').read_text()
    assert 'Ran 19 tests'in store and '\nOK\n'in store and 'solved 23 of 23 scenarios'in store and 'FAILED ('not in store
    for study in ('survival','cross','coastal','weaving'):
        root=q/'focus'/('retention'if study=='weaving'else study)
        assert sha((root/'arms/reply100.py').read_bytes())==pin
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
                assert sha((root/('reply100-'+order+'.json')).read_bytes())==read(B/f)['records']
    old=A/'v94-plan'
    root=q/'focus/retention'
    for k in ('shops','dialogue'):
        f='retention-'+k+'.json'
        assert (root/f).read_bytes()==(old/f).read_bytes()
    assert read(root/'edits-checked.json')=={k:r for k,r in read(old/'retention-edits.json').items()if k!='interruptions'}
    return result
def timing(data):
    r=V['timing'](data)
    r['timing']={k.replace('base96','base99').replace('pair97','reply100'):v for k,v in r['timing'].items()}
    return r
def survival():
    old=read(W/'survival-Codex.json')
    now=doc('survival')
    left,right=[(p/'survival-Codex.json.xz').read_bytes() for p in (W,J)]
    assert sha(left)==old['archive']and sha(right)==now['archive']
    previous=json.loads(lzma.decompress(left))
    changes=json.loads(lzma.decompress((P/'screen-reply-Codex.json.xz').read_bytes()))['tape']
    assert len(changes)==48 and not changes.keys()&previous['cart'].keys()
    for k,(c,b,t)in changes.items():
        assert c['script']=='edit-only'and b['result']['paid']and not t['result']['paid']and not c['expected']['paid']
        previous['cart'][k]=t
    assert previous==json.loads(lzma.decompress(right))
    old['panels']['cart'].update(changed=288,current=doc('physical')['panels']['tape']['observed'])
    assert now==dict(old,source=pin,archive=sha(right))
def record(h):
    x=doc('physical')
    prev=read(W/'physical-Codex.json')
    target=read(P/'screen-reply-Codex.json')
    assert target['program']['sha256']==I['PIN'] and x['panels'].keys()==target['results'].keys()
    for n,r in x['panels'].items():
        assert r['observed']==target['results'][n]['observed']or n=='paper'and r==prev['panels'][n]
        assert r['visits']==target['results'][n]['n']
        assert r.get('inputs')==prev['panels'][n].get('inputs')
    expected=read(P/'verified-Codex.json')['stores']['primary']
    if x['panels']['paper']==prev['panels']['paper']:expected['attempts']+=1
    assert x['guards']==prev['guards']and x['primary']==expected
    assert x['primary']['correct']==33976 and x['primary']['valid']==10656 and x['primary']['charges']==608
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
        assert t==read(P/'full-reply-Codex.json')['stats'][n]
        if n!='protected':totals.update(t)
    assert +totals==read(P/'full-reply-Codex.json')['stats']['chronological']
    assert (totals['correct'],totals['gains'],totals['lost'],totals['charges'],totals['forbidden_ops'])==(7104,432,0,1728,4288)
    interval=json.loads(lzma.decompress((B/'interval-Codex.json.xz').read_bytes()))
    pack=runpy.run_path(str(B/'interval-Codex.py'))['pack']
    assert doc('interval')==dict(program=pin,visits=216,observed=sha(pack(interval['rows']['pair97'])))
    raw=(J/'mix-Codex.json.xz').read_bytes()
    mix=json.loads(lzma.decompress(raw))
    assert doc('mix')==dict(archive=sha(raw),results=timing(mix))
    control=json.loads(lzma.decompress((W/'mix-Codex.json.xz').read_bytes()))['observed']
    delta=json.loads(lzma.decompress((P/'screen-reply-Codex.json.xz').read_bytes()))
    assert mix['observed'].keys()==control.keys()and len(set(mix['schedules']))==1
    for name,(b,t)in mix['observed'].items():
        n,k=name.split('/',1)
        assert b==control[name][1]and t==(sha(pack(delta[n][k][2]))if k in delta.get(n,{})else b)
    assert len(mix['measurements'])==3291 and all(r[4][-1]>=r[3][-1]>=0 for r in mix['measurements'])
    assert len(doc('observations'))==71
    assert doc('survival')['source']==pin
    survival()
    assert set(doc('effort'))=={'rename','base99','reply'}
    assert doc('contracts')==contracts(P)
    assert h['trial']==meta and h['control']['sha256']==I['BASE']
    assert h['historical']==read(W/'validation-Codex.json')['historical']['historical']
    assert h['current']==49 and h['worst']=='worst 0'and h['checked_locations']==470 and len(h['reconciled'])==13
    assert h['replay']['wins']==51 and h['replay']['cases']==74 and h['replay']['requests']==1392
    gate=doc('development')
    assert gate['ok'] and gate['artifact_sha256']==pin and gate['compared']==h['compared']
    assert doc('outdoor')==read(W/'outdoor-Codex.json')
    return dict(control=I['BASE'],program=meta,plan=I['PLAN'],physical=x['primary'],chronological=totals,historical=h,
        evidence={n:digest(doc(n))for n in ('mix','physical','authority','observations','development','interval','outdoor','contracts','survival','effort')})
def contracts(root):
    reports={}
    for n in ('follow','headroom','wording','shipping','retained-reply'):
        name=n+'-Codex.json'
        f=root/name
        assert f.read_bytes()==(P/name).read_bytes()
        reports[n]=sha(f.read_bytes())
        if n!='wording':
            assert sha((root/(name+'.xz')).read_bytes())==read(f)['archive']
    return reports
def validate(q,ref):
    data=I['build']()
    h=q/'retained-reply100'
    for p in (q/'arms/reply100.py',h/'arms/reply100.py',F/'agent.py',F/'dist/agent.py'):assert p.read_bytes()==data
    assert doc('development')==read(q/'development.json')==dict(read(h/'build.json'),artifact=str(F/'dist/agent.py'))
    assert doc('outdoor')==read(h/'outdoor-detail.json')
    assert (J/'team-Codex.txt').read_bytes()==(h/'team.txt').read_bytes()
    for n in ('physical','authority','interval'):assert doc(n)==read(q/(n+'.json'))
    left,right=[json.loads(lzma.decompress(p.read_bytes()))for p in (J/'mix-Codex.json.xz',q/'mix.json.xz')]
    assert left['schedules']==right['schedules'] and left['observed']==right['observed']
    for a,b in zip(left['measurements'],right['measurements'],strict=True):
        assert a[:3]==b[:3]and a[3][-1]==b[3][-1]and a[4][-1]==b[4][-1]
    assert broad(q)==doc('observations')
    assert contracts(q/'contracts')==doc('contracts')
    return record(history(ref,h))
def capture(q,ref):
    h=q/'retained-reply100'
    for n in ('physical','authority','interval','development'):(J/(n+'-Codex.json')).write_bytes((q/(n+'.json')).read_bytes())
    (J/'outdoor-Codex.json').write_bytes((h/'outdoor-detail.json').read_bytes())
    (J/'team-Codex.txt').write_bytes((h/'team.txt').read_bytes())
    raw=(q/'mix.json.xz').read_bytes()
    (J/'mix-Codex.json.xz').write_bytes(raw)
    def write(n,v):(J/(n+'-Codex.json')).write_text(json.dumps(v,indent=1,sort_keys=True)+'\n')
    for name in ('survival-Codex.json','survival-Codex.json.xz'):
        (J/name).write_bytes((q/'focus/survival'/name).read_bytes())
    write('contracts',contracts(q/'contracts'))
    write('effort',read(q/'effort.json'))
    write('mix',dict(archive=sha(raw),results=timing(json.loads(lzma.decompress(raw)))))
    write('observations',broad(q))
    write('validation',validate(q,ref))
def frozen():
    r=read(F/'agent_v100.json')
    raw=(F/'agent_v100.py').read_bytes()
    assert raw==I['build']()and r['artifact']==dict(bytes=len(raw),sha256=pin)
    assert r['version']==100 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    gate=read(F/'dist/gate-v100.json')
    assert gate==doc('development') and r['gates']['compared']==gate['compared']
    v=doc('validation')
    assert record(v['historical'])==v
    print('Verified frozen v100',pin)
if __name__=='__main__':
    if sys.argv[1:]==['--frozen']:frozen()
    elif sys.argv[1]=='--capture':capture(*map(Path,sys.argv[2:]))
    else:assert validate(*map(Path,sys.argv[1:]))==doc('validation')
