"""Audit differing local attempts, then repeat whole panels in a separate process with pinned inputs."""
import runpy,lzma,json,sys
from pathlib import Path
from multiprocessing import get_context
from collections import Counter
J=Path(__file__).resolve().parent
P=runpy.run_path(str(J/'physical-Codex.py'))
D,X,pack,sha=[P[k]for k in ('D','X','pack','sha')]
def analyze(q,panels):
    a=J.parent
    X['control'].__globals__.update(before=D['unpack'](a/'v95-plan/decision-Codex.json.xz'),modified=D['unpack'](a/'v95-build/changes-Codex.json.xz'))
    before=D['unpack'](a/'v96-plan/full-Codex.json.xz')
    d=D['unpack'](a/'v96-review/pair-Codex.json.xz')
    report={}
    for n in panels:
        m,c,t=X['control'](n)
        t|=before[n]|d.get(n,{})
        assert sha(pack(t))==P['doc']['results'][n]['observed']
        r=D['unpack'](q/(n+'-diverged.xz'))
        assert r.keys()==t.keys()
        changes={}
        for k,b in t.items():
            trial=r[k]
            if trial==b:continue
            assert set(f for f in b if trial[f]!=b[f])=={'attempts'}
            for x in (trial,b):assert [v for v in x['attempts'] if v['dispatched']]==[v for v in b['attempts'] if v['dispatched']]
            assert len(trial['attempts'])<len(b['attempts'])
            changes[k]=dict(expected=b['attempts'],seen=trial['attempts'],answers=c[k]['answers'],result=b['result'])
        assert changes
        report[n]=dict(n=len(r),observed=sha(pack(r)),reference=sha(pack(t)),differences=changes)
    return report
def repeat(n):
    P['replay'].__globals__.update(q=q,extra={})
    return P['replay'](n)
if __name__=='__main__':
    q=Path(sys.argv[1])
    panels=sys.argv[2:]
    assert P['G']['UNPAIRED']==sha((q/'arms/pair97.py').read_bytes())
    P['G']['PIN']=P['G']['UNPAIRED']
    summary=analyze(q,panels)
    with get_context('fork').Pool(2) as pool:
        for n,r in pool.imap_unordered(repeat,panels):
            assert r and r['observed']==summary[n]['reference']
            summary[n]['repeat']=r['observed']
    (J/'recheck-Codex.json').write_text(json.dumps(dict(program=P["G"]["UNPAIRED"],results=summary),indent=1,sort_keys=True)+'\n')
