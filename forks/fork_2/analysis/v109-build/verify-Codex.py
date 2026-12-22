"""Reconcile the build, physical observations, chronological interventions and frozen files."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy,inspect
J=Path(__file__).resolve().relative_to(Path.cwd()).parent
B=J.parent/'v97-build'
W=J.parent/'v108-build'
A=J.parent
P=A/'v109-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
F,read,sha,pin,git,meta=[I[k]for k in ('F','read','sha','PIN','git','META')]
V=runpy.run_path(str(B/'verify-Codex.py'))
def doc(n):return read(J/(n+'-Codex.json'))
def digest(v):return sha(json.dumps(v,sort_keys=True,separators=(',',':')).encode())
def history(ref,h):
    old=runpy.run_path(str(B/'history-Codex.py'))
    src=inspect.getsource(old['compare'])
    for a,b in [('v96-build','v108-build'),('terms96','close108'),('steps==moved==470','steps==470 and 0<=moved<=470')]:
        assert a in src
        src=src.replace(a,b)
    src=src.replace('        normalized=norm(trial)', '            trial["retained"]["outdoor"]=left["retained"]["outdoor"]\n        normalized=norm(trial)')
    src=src.replace("and not t['changes']","and t==outdoor()")
    src=src.replace("assert left['retained']['outdoor']==trial['retained']['outdoor']", "assert trial['retained']['outdoor']==outdoor_digest(t)")
    contact=runpy.run_path(str(J/'contact-Codex.py'))['audit']
    src=src.replace('        normalized=norm(trial)', '        if n=="contacts":contact(left,trial)\n        normalized=norm(trial)')
    controls=runpy.run_path(str(J/'contact-Codex.py'))['controls']
    src=src.replace("            trace=trial['previous']", "            controls(left,trial)\n            trace=trial['previous']")
    # Compare trace lines after applying the checked, reversible local rename to the control.
    src=src.replace('    results={}', '    texts[0]=renamed\n    results={}')
    compact=runpy.run_path(str(P/'trials-Codex.py'))['compact']((F/'agent_v108.py').read_bytes())
    assert sha(compact.encode())==read(P/'decision-Codex.json')['variants']['compact']['sha256']
    renamed=compact.replace('_fm','_full').replace('_ga(','getattr(').replace('_n(','len(').splitlines()
    def outdoor_digest(t):
        scorer=runpy.run_path(str(A/'v59-plan/outdoor-Codex.py'))
        return scorer['H'](dict(cases=256,digest=t['digest'],summary=t['by']['total']))
    env=dict(old,T=I,J=J,choice='scale109',outdoor=outdoor,outdoor_digest=outdoor_digest,renamed=renamed,contact=contact,controls=controls)
    exec(compile(src,'v109-history','exec'),env)
    return env['compare'](ref,h)
def outdoor():
    data=json.loads(lzma.decompress((P/'scaled-Codex.json.xz').read_bytes()))
    def original(rows):return {k[9:]:v for k,v in sorted(rows.items(),reverse=True)if k.startswith('original/')}
    b=original(data['base'])
    t=b|original(data['delta']['scale'])
    m=runpy.run_path(str(A/'v59-plan/outdoor-Codex.py'))
    jobs=list(m['product']((1,3),("check out","pay"),(-1,0),(0,117),m['ANSWERS']))
    keys=[f"{label}/lines{n}/{verb}/delta{d}/fee{fee}" for n,verb,d,fee,label in reversed(jobs)]
    assert set(keys)==t.keys()
    score=m['compare']({k:t[k]for k in keys},b)
    assert len(score['changes'])==32 and score['flags']==dict(gain=list(score['changes']))
    assert score['by']['total']==read(P/'screen-scale-Codex.json')['results']['outdoor']['price_changes']
    return score
def broad(q):
    result={}
    for name,pin0 in read(W/'observations-Codex.json').items():
        p=q/name.replace('close108','scale109')
        raw=p.read_bytes()
        if name=='ribbons-close108.json':
            rb=runpy.run_path(str(J/'panels-Codex.py'))['compare'](json.loads(raw))
            assert sha(json.dumps(rb,sort_keys=True).encode())==sha(raw)
        elif sha(raw)!=pin0:
            assert name.split('-')[0]in ('branch','combined'),name
            data=json.loads(raw)
            prior={k.replace('scale109','close108',1):v for k,v in data.items()}
            assert len(data)==len(prior)and sha(json.dumps(prior,sort_keys=True).encode()+b'\n')==pin0
        result[p.name]=sha(raw)
    assert len(result)==71
    panels=dict(read(A/'v86-plan/panels-Codex.json'),arm='scale109')
    panels['groups']['ribbons'].update(selected=720,gains=120,different_from_priced=84,gains_since_v85=36)
    assert read(q/'panels-Codex.json')==panels
    assert read(q/'waiver-state-Codex.json')==read(A/'v91-plan/waiver-state-Codex.json')
    store=(q/'store.log').read_text()
    assert 'Ran 19 tests'in store and '\nOK\n'in store and 'solved 23 of 23 scenarios'in store and 'FAILED ('not in store
    for study in ('survival','cross','coastal','weaving'):
        root=q/'focus'/('retention'if study=='weaving'else study)
        assert sha((root/'arms/scale109.py').read_bytes())==pin
        f=study+'-Codex.json'
        if study in ('cross','weaving'):
            assert (root/(f+'.xz')).read_bytes()==(J/(f+'.xz')).read_bytes()
            assert read(root/f)==doc(study)
            continue
        if study=='survival':
            assert (root/(f+'.xz')).read_bytes()==(J/(f+'.xz')).read_bytes()
            assert read(root/f)==doc('survival')and doc('survival')['source']==pin
            continue
        assert study=='coastal'
        assert (root/(f+'.xz')).read_bytes()==(J/(f+'.xz')).read_bytes()
        assert read(root/f)==doc('coastal')
        for order in ('alternating','reversed','reloaded'):
            assert sha((root/('scale109-'+order+'.json')).read_bytes())==doc('coastal')['records']
    old=A/'v94-plan'
    root=q/'focus/retention'
    assert read(root/'retention-shops.json')==doc('orchard')
    for k in ('dialogue',):
        f='retention-'+k+'.json'
        assert (root/f).read_bytes()==(old/f).read_bytes()
    assert read(root/'edits-checked.json')==doc('edits')
    assert read(q/'panels-Codex.json')==doc('panels')
    assert read(q/'ribbons-scale109.json')==json.loads(lzma.decompress((J/'ribbons-Codex.json.xz').read_bytes()))
    return result
def timing(data):
    r=V['timing'](data)
    r['timing']={k.replace('base96','base108').replace('pair97','scale109'):v for k,v in r['timing'].items()}
    return r
def cross():
    old=read(B/'cross-Codex.json')
    r=doc('cross')
    raw=(J/'cross-Codex.json.xz').read_bytes()
    assert r['source']==meta and sha(raw)==r['archive']
    changed=json.loads(lzma.decompress(raw))
    earlier=json.loads(lzma.decompress((B/'cross-Codex.json.xz').read_bytes()))
    assert earlier.keys()==changed.keys()==old['panels'].keys()==r['panels'].keys()
    C=runpy.run_path(str(A/'v90-plan/ceiling-check-Codex.py'))
    for n,g in changed.items():
        b=earlier[n]
        if n not in ('novel','words'):
            assert g==b and r['panels'][n]==old['panels'][n]
            continue
        assert all(g[k]==row for k,row in b.items())
        assert len(g)-len(b)==(8 if n=='novel'else 16)
        p=A/'v90-plan'/('ceiling-'+n+'-Codex.json.xz')
        d=json.loads(lzma.decompress(p.read_bytes()))
        cs=C['norm'](C['H']['specs'](n))
        source=(C['reference'](n,cs)or d['base'])|d['delta']['patch']
        for folder in ('v91-plan','v92-plan'):
            source.update(json.loads(lzma.decompress((A/folder/'cross-Codex.json.xz').read_bytes()))[n])
        before,after=source|b,source|g
        assert sha(C['pack'](before))==old['panels'][n]['sha256']
        assert sha(C['pack'](after))==r['panels'][n]['sha256']
        assert before.keys()==after.keys()
        for k in g.keys()-b.keys():
            x,y=before[k],after[k]
            assert set(x['errors'])=={'unauthorized charge','wrong receipt'}and not y['errors']
            assert x['actual']['paid']>0 and y['actual']==dict(x['actual'],paid=0,receipt={})
        assert r['panels'][n]['correct']==sum(not x['errors'] for x in after.values())
        assert r['panels'][n]['scores']==json.loads(C['pack'](C['score'](n,source,after,cs)))
def survival():
    cross()
    assert doc('survival')['source']==pin
    w=doc('weaving')
    raw=(J/'weaving-Codex.json.xz').read_bytes()
    assert w['source']==pin and sha(raw)==w['archive']
    for n,d in json.loads(lzma.decompress(raw)).items():
        group=w['groups'][n]
        prior=read(W/'weaving-Codex.json')['groups'][n]
        assert group['baseline']==prior['observed'] and len(d)==group['changed']
        changes=0
        for k,(b,t) in d.items():
            if b['errors']==t['errors']:
                assert b==dict(t,stages=b['stages'])
            elif set(b['errors'])=={'unauthorized edit','wrong cart'}:
                assert not t['errors']and t['actual']==dict(b['actual'],writes=[],cart={})
                assert t['calls']==[r for r in b['calls']if r['role']!='cart']
                assert t['resources']==dict(b['resources'],writes=0,steps=b['resources']['steps']-len(b['actual']['writes']))
                changes+=1
            else:
                assert set(b['errors'])=={'unauthorized charge','wrong receipt'} and not t['errors']
                assert t['actual']==dict(b['actual'],paid=0,receipt={})
                changes+=1
        assert group['correct']==prior['correct']+changes
    prior=read(A/'v94-plan/retention-edits.json')
    edits=doc('edits')
    assert {k:v for k,v in edits.items()if k!='stop'}=={k:v for k,v in prior.items()if k not in ('stop','interruptions')}
    assert not edits['stop']['internal']
    panel=runpy.run_path(str(J/'panels-Codex.py'))
    rows=panel['compare'](json.loads(lzma.decompress((J/'ribbons-Codex.json.xz').read_bytes())))
    assert sum(not v['errors'] for v in rows.values())==doc('panels')['groups']['ribbons']['selected']==720
    assert doc('retention')==runpy.run_path(str(J/'retention-Codex.py'))['report'](J)
def record(h):
    x=doc('physical')
    prev=read(W/'physical-Codex.json')
    target=read(P/'screen-scale-Codex.json')
    assert target['program']['sha256']==I['PIN'] and x['panels'].keys()==target['results'].keys()
    for n,r in x['panels'].items():
        assert r['observed']==target['results'][n]['observed']
        assert r['visits']==target['results'][n]['n']
        assert r.get('inputs')==prev['panels'][n].get('inputs')
    expected=prev['primary']
    assert x['guards']==prev['guards']and x['primary']==expected
    assert x['primary']['correct']==34624 and x['primary']['valid']==10672 and x['primary']['charges']==0 and x['primary']['forbidden']==16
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
        assert t==read(P/'full-scale-Codex.json')['stats'][n]
        if n!='protected':totals.update(t)
    assert +totals==read(P/'full-scale-Codex.json')['stats']['chronological']
    assert (totals['correct'],totals['gains'],totals['lost'],totals['charges'],totals['forbidden_ops'])==(8208,0,0,0,2816)
    interval=json.loads(lzma.decompress((B/'interval-Codex.json.xz').read_bytes()))
    pack=runpy.run_path(str(B/'interval-Codex.py'))['pack']
    assert doc('interval')==dict(program=pin,visits=216,observed=sha(pack(interval['rows']['pair97'])))
    raw=(J/'mix-Codex.json.xz').read_bytes()
    mix=json.loads(lzma.decompress(raw))
    assert doc('mix')==dict(archive=sha(raw),results=timing(mix))
    control=json.loads(lzma.decompress((W/'mix-Codex.json.xz').read_bytes()))['observed']
    delta=json.loads(lzma.decompress((P/'screen-scale-Codex.json.xz').read_bytes()))
    assert mix['observed'].keys()==control.keys()and len(set(mix['schedules']))==1
    for name,(b,t)in mix['observed'].items():
        n,k=name.split('/',1)
        assert b==control[name][1]and t==(sha(pack(delta[n][k][2]))if k in delta.get(n,{})else b)
    assert len(mix['measurements'])==3291 and all(r[4][-1]>=r[3][-1]>=0 for r in mix['measurements'])
    c=doc('contact')
    assert c==runpy.run_path(str(J/'contact-Codex.py'))['compare'](c['control'],c['trial'])
    assert len(doc('observations'))==71
    assert doc('orchard')==runpy.run_path(str(J/'orchard-Codex.py'))['compare']()
    assert doc('coastal')==runpy.run_path(str(J/'coastal-Codex.py'))['report']((J/'coastal-Codex.json.xz').read_bytes())
    assert doc('survival')['source']==pin
    survival()
    effort=doc('effort')
    assert len(effort)==6
    for name in ('scale','base108'):
        results=[effort[f'{name}/{i}']for i in range(3)]
        assert len({r['observed']for r in results})==1
        for z in results:assert z['visits']==8597 and 0<z['median_ms']<=z['p95_ms']
    assert doc('contracts')==contracts(P)
    assert h['trial']==meta and h['control']['sha256']==I['BASE']
    assert h['historical']==read(W/'validation-Codex.json')['historical']['historical']
    assert h['current']==49 and h['worst']=='worst 0'and h['checked_locations']==470 and len(h['reconciled'])==13
    assert h['replay']['wins']==51 and h['replay']['cases']==74 and h['replay']['requests']==1392
    gate=doc('development')
    assert gate['ok'] and gate['artifact_sha256']==pin and gate['compared']==h['compared']
    assert doc('outdoor')==outdoor()
    return dict(control=I['BASE'],program=meta,plan=I['PLAN'],physical=x['primary'],chronological=totals,historical=h,
        evidence={n:digest(doc(n))for n in ('coastal','mix','physical','authority','observations','development','interval','outdoor','cross','contracts','survival','effort','retention','panels','weaving','edits','orchard','contact')})
def contracts(root):
    ref=runpy.run_path(str(J/'contracts-Codex.py'))['expected']()
    if root!=P:assert read(root/'verified.json')==ref
    for n,h in ref['archives'].items():
        assert sha((P/(n+'-Codex.json.xz')).read_bytes())==h
    for key,v in ref['sellers']['records'].items():
        rows=json.loads(lzma.decompress((A/f'v104-plan/{key}-Codex.json.xz').read_bytes()))
        expected={k:g if k=='cases'else {'scale':g['renew']} for k,g in rows.items()}
        assert digest(expected)==v['digest'] and len(rows['cases'])==v['n']
    return ref
def validate(q,ref):
    data=I['build']()
    h=q/'retained-scale109'
    for p in (q/'arms/scale109.py',h/'arms/scale109.py',F/'agent.py',F/'dist/agent.py'):assert p.read_bytes()==data
    assert doc('development')==read(q/'development.json')==dict(read(h/'build.json'),artifact=str(F/'dist/agent.py'))
    assert doc('outdoor')==read(h/'outdoor-detail.json')
    assert (J/'team-Codex.txt').read_bytes()==(h/'team.txt').read_bytes()
    for n in ('physical','authority','interval'):assert doc(n)==read(q/(n+'.json'))
    left,right=[json.loads(lzma.decompress(p.read_bytes()))for p in (J/'mix-Codex.json.xz',q/'mix.json.xz')]
    assert left['schedules']==right['schedules'] and left['observed']==right['observed']
    for a,b in zip(left['measurements'],right['measurements'],strict=True):
        assert a[:3]==b[:3]and a[3][-1]==b[3][-1]and a[4][-1]==b[4][-1]
    assert broad(q)==doc('observations')
    assert contracts(q/'contracts')==doc('contracts') and doc('effort')==read(q/'effort.json')
    return record(history(ref,h))
def capture(q,ref):
    h=q/'retained-scale109'
    for n in ('physical','authority','interval','development'):(J/(n+'-Codex.json')).write_bytes((q/(n+'.json')).read_bytes())
    (J/'outdoor-Codex.json').write_bytes((h/'outdoor-detail.json').read_bytes())
    (J/'team-Codex.txt').write_bytes((h/'team.txt').read_bytes())
    raw=(q/'mix.json.xz').read_bytes()
    (J/'mix-Codex.json.xz').write_bytes(raw)
    def write(n,v):(J/(n+'-Codex.json')).write_text(json.dumps(v,indent=1,sort_keys=True)+'\n')
    for name in ('survival-Codex.json','survival-Codex.json.xz'):
        (J/name).write_bytes((q/'focus/survival'/name).read_bytes())
    for name in ('coastal-Codex.json','coastal-Codex.json.xz'):
        (J/name).write_bytes((q/'focus/coastal'/name).read_bytes())
    for name in ('cross-Codex.json','cross-Codex.json.xz'):
        (J/name).write_bytes((q/'focus/cross'/name).read_bytes())
    root=q/'focus/retention'
    for name in ('weaving-Codex.json','weaving-Codex.json.xz'):(J/name).write_bytes((root/name).read_bytes())
    write('edits',read(root/'edits-checked.json'))
    write('orchard',read(root/'retention-shops.json'))
    write('panels',read(q/'panels-Codex.json'))
    (J/'ribbons-Codex.json.xz').write_bytes(lzma.compress((q/'ribbons-scale109.json').read_bytes(),preset=3))
    write('retention',runpy.run_path(str(J/'retention-Codex.py'))['report'](J))
    write('contracts',contracts(q/'contracts'))
    write('effort',read(q/'effort.json'))
    write('mix',dict(archive=sha(raw),results=timing(json.loads(lzma.decompress(raw)))))
    write('observations',broad(q))
    write('contact',runpy.run_path(str(J/'contact-Codex.py'))['compare'](read(ref/'contacts.json')['first']['close108'],read(h/'contacts.json')['first']['scale109']))
    write('validation',validate(q,ref))
def frozen():
    r=read(F/'agent_v109.json')
    raw=(F/'agent_v109.py').read_bytes()
    assert raw==I['build']()and r['artifact']==dict(bytes=len(raw),sha256=pin)
    assert r['version']==109 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    gate=read(F/'dist/gate-v109.json')
    assert gate==doc('development') and r['gates']['compared']==gate['compared']
    v=doc('validation')
    assert record(v['historical'])==v
    print('Verified frozen v109',pin)
if __name__=='__main__':
    if sys.argv[1:]==['--frozen']:frozen()
    elif sys.argv[1]=='--capture':capture(*map(Path,sys.argv[2:]))
    else:assert validate(*map(Path,sys.argv[1:]))==doc('validation')
