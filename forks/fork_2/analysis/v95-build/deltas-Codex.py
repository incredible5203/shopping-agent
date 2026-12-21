"""Reconstruct the physical candidate results and count the exact effect of every amended row."""
from pathlib import Path
import runpy,sys,json
from collections import Counter
J=Path(__file__).resolve().parent
P=J.parent/'v95-plan'
D=runpy.run_path(str(P/'decision-Codex.py'))
read=lambda n:json.loads((J/(n+'-Codex.json')).read_bytes())
pack,sha,unpack=D['pack'],D['sha'],D['unpack']
def summarize():
    f=J/'changes-Codex.json.xz'
    diff=unpack(f)
    phase=read('phase')
    assert {n:len(r)for n,r in diff.items()}=={'loop-ties':80,'scheduled':384,'turns':188}
    orig=unpack(P/'decision-Codex.json.xz')
    end=unpack(P/'finish-Codex.json.xz')['settled95']
    first=unpack(P/'extensions-Codex.json.xz')
    scores=json.loads((P/'decision-Codex.json').read_bytes())['results']
    for n in scores.keys()-diff.keys():assert phase[n]['changed']==0 and phase[n]['observed']==phase[n]['revised']
    out={}
    for n,delta in diff.items():
        m,cs,b=D['reference'](n)
        old=b|orig[n]['bound95']
        actual=old|delta
        assert set(cs)==set(old)==set(actual)
        assert phase[n]==dict(inputs=sha(pack(cs)),observed=sha(pack(old)),revised=sha(pack(actual)),changed=len(delta),n=len(cs))
        change=Counter()
        score=Counter()
        for k,c in cs.items():
            r,t=old[k],actual[k]
            if k in delta:
                assert r!=t
                assert dict(r,**{i:t[i]for i in ('actions','attempts','opening')if i in t})==t
                before=json.dumps(r['actions'])
                if r['actions']!=t['actions']:
                    assert before.replace('Sorry, nothing in the store meets all of your requirements, so I am not buying anything.','No order placed.')==json.dumps(t['actions'])
                    change.update(reason=1)
                if r.get('opening')!=t.get('opening'):
                    assert r['opening']['held']in ('Conditional payment not verified','Payment withheld') and dict(r['opening'],held='')==t['opening']
                    change.update(held=1)
                assert [v['name'] for v in r['attempts']if v['dispatched']]==[v['name']for v in t['attempts']if v['dispatched']]
                assert len(t['attempts'])<=len(r['attempts'])
                change.update(removed=len(r['attempts'])-len(t['attempts']))
            prev=end[n][k]if n in end else first[n]['revised'].get(k,b[k])
            z=D['G']['count'](c,b[k],t)
            score.update(z)
            score.update(previous_extra=D['G']['count'](c,b[k],prev)['extra'],changed_vs_settled=int(prev!=t),saved=len(prev['actions'])-len(t['actions']))
        expected=scores[n]['scores']['bound95']['all']
        for k,v in expected.items():
            if k not in ('changed','changed_vs_settled','attempts'):assert score[k]==v,(n,k,score[k],v)
        assert score['attempts']+change['removed']==expected['attempts']
        out[n]=dict(all=score,delta=change)
    assert sum(r['delta']['reason']for r in out.values())==200
    return dict(archive=sha(f.read_bytes()),results=out)
if __name__=='__main__':
    d=summarize()
    if '--check'not in sys.argv:(J/'deltas-Codex.json').write_text(json.dumps(d,sort_keys=True,indent=1)+'\n')
    assert d==read('deltas')
    print({k:v['delta']for k,v in d['results'].items()})
