"""Regressions on the measured in-memory selection, keeping the original observations."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base10 import *
import trial10 as t

def run(k):
    code=t.trial(t.FINAL)
    sha=obs.sha(code.encode())
    if k=='panel':
        report=ex.panel(code)
        assert report==read('../v9/panel.json')
        return dict(report,sha256=sha)
    if k=='restored':
        with patch.object(x,'source',lambda _:code),patch.object(x,'SHA',sha):
            result=x.panel(obs.FORK/'agent_v8.py')
        assert result==dict(read('../v9/restored.json'),sha256=sha)
        return result
    if k=='earlier':
        with patch.object(o,'pin',lambda:o.read('preserved.json')['control']):
            return ex.previous.run(code)
    a=d.load(code)
    if k=='extras':
        result=more.run(a,sha)
        ref=read('../v9/additional.json')
        assert d.e.normalized(result)==dict(ref,sha256=sha)
        return result
    if k=='stores':
        original=json.loads(packed('stores.json.xz'))[ex.ARM]
        rows={k:stores.entry(a,k) for k in stores.CASES}
        details=d.e.normalized(rows)
        changed={k:r for k,r in details.items() if r!=original[k]}
        return dict(trial=sha,matched=len(rows)-len(changed),changed=changed,
                    digests={k:prior.digest(r) for k,r in rows.items()})
    if k=='chains':
        c=next(c for c in p.panel.schedule() if len(c['lines'])==2 and not c['approval'] and c['hidden'] is None and c['mode']=='basket')
        ref=read('../v9/checks.json')
        paths={tag:seq.run(a,c,tag) for tag in seq.CASES}
        cross={first:{v:seq.run(a,c,v,first) for v in group} for first,group in ref['combined'].items()}
        assert d.e.normalized(paths)==ref['paths']['chains'] and d.e.normalized(cross)==ref['combined']
        return dict(trial=sha,paths=len(paths),combined=sum(map(len,cross.values())),digest=prior.digest([paths,cross]))
    raise ValueError(k)
if __name__=='__main__':
    assert __debug__
    for k in sys.argv[1:]:
        data=run(k)
        write(k+'.json',data)
        print(k,'ok',list(data.get('changed',{})),flush=True)
