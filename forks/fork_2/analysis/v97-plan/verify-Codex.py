"""Reconstruct the proposed source in temporary storage and rescore recorded paired changes."""
from pathlib import Path
from collections import Counter
import json,lzma,sys,runpy,tempfile
J=Path(__file__).resolve().parent
P=J.parent/'v96-plan'
H=J.parent/'v96-build'
A=runpy.run_path(str(J/'decision-Codex.py'))
T,W=A['T'],A['W']
Q,D,pack,sha=[W[k] for k in ('Q','D','pack','sha')]
X=Q['R']['X']
read=T['read']
doc=lambda n:read(J/(n+'-Codex.json'))
def archive(n):
    raw=(J/(n+'-Codex.json.xz')).read_bytes()
    assert sha(raw)==doc(n)['archive'],n
    return json.loads(lzma.decompress(raw))
def clean(r):
    assert not any(r[k] for k in ('lost','new','contacts','writes','extra','local')),r
def paired():
    physical=read(H/'physical-Codex.json')
    observed=doc('joint')['results']
    assert len(observed)==30 and sum(r['n'] for r in observed.values())==39554
    for study in ('screen','joint'):
        changes=archive(study)
        for n,r in doc(study)['results'].items():
            control=physical['panels'][n]
            assert control['observed']==r['baseline'] and control['visits']==r['n']
            if n not in changes:assert r['observed']==r['baseline'] and 'changes' not in r
    joint=archive('joint')
    assert set(joint)=={'lamps','studio','stress','extension'}
    assert archive('screen')=={n:joint[n]for n in ('stress','extension')}
    window=archive('window')
    for n in ('lamps','studio'):
        assert window[n]['window']==window[n]['hold']==joint[n] and not window[n]['selector']
    X['control'].__globals__.update(before=D['unpack'](P.parent/'v95-plan/decision-Codex.json.xz'),
        modified=D['unpack'](P.parent/'v95-build/changes-Codex.json.xz'))
    focused=D['unpack'](P/'limits-Codex.json.xz')
    main=D['unpack'](P/'full-Codex.json.xz')
    extra=Q['R']['B']['decks']()
    primary=Counter(physical['primary'])
    report={}
    for n,diff in joint.items():
        if n in ('lamps','studio'):
            _,cs,b=X['control'](n)
            b=b|main[n]
        else:
            _,cs=extra[n]
            b=focused[n]['base95']|focused[n]['guard96']
        assert sha(pack(cs))==physical['panels'][n]['inputs']
        assert sha(pack(b))==observed[n]['baseline'] and sha(pack(b|diff))==observed[n]['observed']
        flags=Counter()
        delta=Counter()
        for k,r in diff.items():
            previous=b[k]
            counts=Q['summarize'](cs[k],previous,r)
            assert counts['gains']==1 and not counts['unfinished']
            clean(counts)
            assert not r['result']['paid'] and not cs[k]['expected']['paid']
            flags.update(counts)
            delta.update(attempts=len(r['attempts'])-len(previous['attempts']),steps=len(r['actions'])-len(previous['actions']),
                correct=1,charges=-int(bool(previous['result']['paid'])),unfinished=-int(not previous['result']['end']))
        assert flags==observed[n]['changes']
        if n in ('lamps','studio'):primary.update(delta)
        report[n]=dict(delta)
    assert primary['correct']==33332 and primary['charges']==1028 and primary['valid']==10528
    return dict(primary=dict(primary),delta=report,program=doc('joint')['program'])
def verify():
    with tempfile.TemporaryDirectory() as temp:
        q=Path(temp)
        assert T['prepare'](q)==doc('programs')
        assert A['build'](q)==doc('window')['programs']
        target=doc('window')['programs']['window']
        assert target==doc('joint')['program']==doc('language')['programs']['window']
        assert target['sha256']=='9fc21967d96d7fe0d6b565ff7da0ddb56af241638da3f1c4c2536059e380a871'
    assert doc('screen')['program']==doc('programs')['guarded']
    assert doc('residual')==runpy.run_path(str(J/'residual-Codex.py'))['review']()
    for n in ('graph','flow','trace'):
        assert sha(lzma.decompress((J/(n+'-Codex.json.xz')).read_bytes()))==doc(n)['sha256']
    for n in ('quantity','challenge','recovery','waivers','language','cross','challenge-joint','recovery-joint'):archive(n)
    for n in ('order','order-joint'):
        data=archive(n)
        assert runpy.run_path(str(J/'order-Codex.py'))['summarize'](data)==doc(n)['results']
    probes=doc('challenge-joint')['stats']['window']
    assert probes==dict(states=304,recoveries=16,tracked=32,wrong_update=0,edit_risk=0,charge_risk=0)
    assert doc('challenge')['stats']['clear']['edit_risk']==32
    assert doc('challenge')['stats']['unverified']['wrong_update']==256
    assert archive('challenge-joint')['window']==archive('challenge')['guarded']
    for n,expected in [('recovery-joint',360),('cross',1080)]:
        runner=runpy.run_path(str(J/('cross-Codex.py' if n=='cross' else 'recovery-Codex.py')))
        cs=runner['cases']()
        assert sha(pack(cs))==doc(n)['inputs']
        score=runner['R']['score'] if n=='cross' else runner['score']
        result=score(cs,archive(n))
        for a,items in result.items():
            for g,r in items.items():assert r==doc(n)['stats'][a][g]
        t=result['window']['all']
        assert t['correct']==expected and not t['wrong_payment'] and not t['missed']
        clean(t)
    for n,expected in [('window',640),('language',896)]:
        rows=archive(n)['follow']
        assert rows['hold']==rows['window']
        t=doc(n)['results']['follow/window']['all']
        assert t['correct']==expected
        clean(t)
    return paired()
if __name__=='__main__':
    result=verify()
    if '--record' in sys.argv:(J/'selection-Codex.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    assert result==doc('selection')
    print(result)
