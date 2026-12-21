"""Verify the program, every selected observation, order invariance, regressions and version metadata."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy
H=Path(__file__).resolve().relative_to(Path.cwd()).parent
G=runpy.run_path(str(H/'implement-Codex.py'))
F,P,read,pin,git,sha=[G[n]for n in ('F','P','read','PIN','git','sha')]
V=H.parent/'v94-dependencies'
meta=dict(bytes=899940,sha256=pin,room=59)
arm='proof95'
def digest(v):return sha(json.dumps(v,sort_keys=True).encode())
def doc(n):return read(H/(n+'-Codex.json'))
def compressed(n):
    raw=(H/(n+'-Codex.json.xz')).read_bytes()
    assert sha(raw)==doc(n)['archive']
    return json.loads(lzma.decompress(raw))
def broad(q):
    source=read(V/'observations-Codex.json')
    result={}
    for k,h in source.items():
        p=q/k.replace('linked94',arm)
        raw=p.read_bytes()
        if sha(raw)!=h:
            assert k.split('-')[0]in ('branch','combined'),k
            data=json.loads(raw)
            assert any(arm in a for a in data)
            old={key.replace(arm,'linked94',1):v for key,v in data.items()}
            assert len(old)==len(data)and sha(json.dumps(old,sort_keys=True).encode()+b'\n')==h,k
        result[p.name]=sha(raw)
    assert len(result)==71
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
def record(h):
    assert h['trial']==meta and h['control']['sha256']==G['BASE']
    assert h['reconciled']==doc('prior') and len(h['reconciled'])==13
    assert h['current']==49 and h['checked_locations']==470 and h['worst']=='worst 0'
    assert h['replay']['wins']==51 and h['replay']['requests']==1392 and h['replay']['cases']==74
    assert len(doc('observations'))==71
    assert read(H/'development-Codex.json')['artifact_sha256']==pin
    phase=doc('phase')
    replay=doc('repeat')
    assert set(phase)==set(replay)|{'order','probes'}
    original=read(P/'schedules-Codex.json')['bound95']
    schedules=phase['order']['schedules']
    assert dict(original,schedules=schedules)==phase['order'] and phase['order']['rows']==1286 and len(schedules)==3 and len(set(schedules))==1
    revised=doc('deltas')['results']
    assert set(json.loads(lzma.decompress((H/'changes-Codex.json.xz').read_bytes())))==set(revised)
    assert sha((H/'changes-Codex.json.xz').read_bytes())==doc('deltas')['archive']
    assert phase['probes']['examples']==sha(runpy.run_path(str(P/'decision-Codex.py'))['pack'](doc('probes')['examples']))
    assert phase['probes']['guards']==doc('probes')['guards']['counters']
    cards=compressed('cards')
    lib=runpy.run_path(str(H/'cards-Codex.py'))
    cs={'/'.join(map(str,v)):v for v in lib['examples']()}
    assert lib['summarize'](cards,cs)==doc('cards')['results']and doc('cards')['programs'][arm]==pin
    assert len(cs)==34 and doc('cards')['results'][arm]['all']['correct']==33
    assert doc('outdoor')['chosen']['summary']['correct']==216
    assert doc('outdoor')['chosen']['summary']['false_reason']==3
    assert len(doc('contacts')['1'])==12 and len(doc('lantern'))==36
    assert phase['probes']['guards']==read(P/'probes-Codex.json')['guards']['counters']
    assert sum(phase['probes']['guards'].values())-phase['probes']['guards']['opportunities']==480
    decisions=read(P/'decision-Codex.json')['results']
    totals=Counter()
    for n,t in replay.items():
        observed=phase[n]
        assert observed['inputs']==t['inputs']and observed['n']==t['n']
        assert observed['observed']==t['arms']['bound95']and t['arms']['split']==t['arms']['base94']
        if n=='residual':continue
        assert decisions[n]['inputs']==observed['inputs']
        row=revised[n]['all']if n in revised else decisions[n]['scores']['bound95']['all']
        assert row['n']==t['n']
        assert not any(row[v]for v in ('new','lost','extra','contacts','sent','harmful','local'))
        totals.update(row)
    assert len(decisions)==22 and totals['n']==34640 and totals['correct']==32724 and totals['gains']==2240
    stress=read(P/'residual-Codex.json')['results']['bound95']['all']
    assert stress['n']==576 and stress['correct']==296 and stress['unfinished']==12 and stress['charges']==256
    assert sum(len(t['arms'])for t in replay.values())==154
    light=runpy.run_path(str(H/'beacon-Codex.py'))
    cs=light['cases']()
    for label,selected in [('initial','phase95'),('beacon',arm)]:
        rows=compressed(label)
        assert set(rows)=={'base94',selected}
        assert light['sha'](light['pack'](cs))==doc(label)['cases']
        assert light['evaluate'](cs,rows)==doc(label)['results']
        if label=='initial':early=rows
    assert early['base94']==rows['base94']
    for k,t in rows[arm].items():
        assert t['result']==early['phase95'][k]['result']
        assert t['effort']['steps']<=early['phase95'][k]['effort']['steps']
    r=doc('beacon')['results']['all']
    assert (r['n'],r['control'],r['selected'],r['attempts'])==(848,648,792,144)
    assert doc('initial')['results']['all']['extra']==12
    assert not any(r[k]for k in ('extra','new','lost','local','charged','unfinished'))
    veto=compressed('veto')
    for name,n in [('bakery',12),('ceramics',4)]:
        d=veto[name]
        assert d['base94']==d['reply95']==d[arm]and d['strict95']==d['phase95']
        assert n==sum(d['base94'][k]!=v for k,v in d['phase95'].items())
    assert doc('veto')['programs'][arm]==pin
    timing=compressed('timing')
    prior=json.loads(lzma.decompress((P/'cost-Codex.json.xz').read_bytes()))
    assert len(timing)==796 and all(r[:3]==p[:3]and r[3][-1]==p[3][-1]<=p[4][-1]==r[4][-1] for r,p in zip(timing,prior,strict=True))
    return dict(plan=G['PLAN'],control=G['BASE'],proposed=G['PLANNED'],intermediate=G['PHASE'],source=meta,
                historical=h,physical=totals,stress=stress,beacon=r,comparisons=digest(doc('observations')),
                repeated=sum(t['n']*len(t['arms'])for t in replay.values()),order=phase['order'],release=False,
                evidence={n:digest(doc(n))for n in ('repeat','phase','initial','beacon','veto','timing','development','deltas','outdoor','cards','contacts','lantern','answers','probes')})
def installed():
    raw=G['build']()
    assert raw==(F/'agent.py').read_bytes()==(F/'dist/agent.py').read_bytes()
    return raw
def validate(q,ref):
    raw=installed()
    run=q/('retained-'+arm)
    for p in (q,run):assert(p/f'arms/{arm}.py').read_bytes()==raw
    assert read(q/'development.json')==doc('development')
    assert read(q/'phase.json')==doc('phase')
    assert read(q/'development.json')==dict(read(run/'build.json'),artifact=str(F/'dist/agent.py'))
    assert broad(q)==doc('observations')
    history=runpy.run_path(str(H/'history-Codex.py'))['compare'](ref,run)
    return record(history)
def archive():
    v=doc('validation')
    assert record(v['historical'])==v
def frozen():
    r=read(F/'agent_v95.json')
    raw=(F/'agent_v95.py').read_bytes()
    assert raw==G['build']()and r['artifact']==dict(bytes=len(raw),sha256=pin)
    assert r['version']==95 and r['source']['same_bytes_as_artifact']and not r['paid_evaluations']and not r['submissions']
    for name in ('agent.py','dist/agent.py'):assert git('show',r['build_commit']+':'+str(F/name))==raw
    gate=read(F/'dist/gate-v95.json')
    assert gate==doc('development')and r['gates']['compared']==gate['compared']
    archive()
    print('Verified frozen v95',pin)
if __name__=='__main__':
    if sys.argv[1:]==['--installed']:installed();archive();print('Verified installed v95',pin)
    elif sys.argv[1:]==['--frozen']:frozen()
    else:print(json.dumps(validate(*map(Path,sys.argv[1:])),sort_keys=True,indent=1))
