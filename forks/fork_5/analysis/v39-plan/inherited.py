"""Recheck the proposed bundle against v38. Compare the unmodified per-group records."""
from pathlib import Path
import sys, traceback, itertools
from concurrent.futures import ProcessPoolExecutor,as_completed
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from variants39 import *
sys.path.insert(0,str(OUT.parent/'v38'))
import exercise38 as rel
arm=sys.argv[1]
src=trial(arm)
def compare():
    comp=rel.t.c.language.base.plan.compare10
    pin=lambda:dict(sha256=rel.SHA,bytes=rel.SIZE,build=rel.read('../../agent_v38.json')['build_commit'])
    with patch.object(comp.t,'trial',lambda a:src),patch.object(comp,'FINAL',arm),patch.object(
        comp.o,'pin',pin),patch.object(comp.o,'SOURCE',BASE.encode()),patch.object(
        comp.o,'SHA',rel.SHA),patch.object(comp.o,'read',lambda _:rel.read('audit.json')):
        return comp.compare()
def check(k):
    if k=='compare':return compare()
    old=rel.expected(k)
    d=rel.normalize(rel.test(src,k))
    if k=='history':
        ident=lambda a:dict(sha256=sha(src.encode()),bytes=len(src.encode()))
        with patch.object(rel.t,'identity',ident):
            checks=rel.t.history(d,arm)
        return dict(verified=True,checks=checks,**rel.digest(k,d))
    if d!=old:
        if k not in ("history","compare") and rel.t.clean(old,"events" if k.startswith("paths") and k[5:].isdigit() else k)==rel.t.clean(d,"events" if k.startswith("paths") and k[5:].isdigit() else k):
            return dict(equal=True,normalized=True,expected=rel.digest(k,old),actual=rel.digest(k,d))
        summary=list(itertools.islice(rel.release.retained.differences(old,d),6))
        return dict(equal=False,expected=rel.digest(k,old),actual=rel.digest(k,d),examples=str(summary)[:750])
    return dict(equal=True,**rel.digest(k,d))
if __name__=='__main__':
    assert Path.cwd()==rel.ROOT and __debug__
    with ProcessPoolExecutor(5) as pool:
        jobs={pool.submit(check,k):k for k in (sys.argv[2:] or rel.order()+list(rel.EXTRA))}
        rows={}
        for job in as_completed(jobs):
            k=jobs[job]
            try:rows[k]=job.result()
            except Exception:
                rows[k]=dict(error=traceback.format_exc()[-800:])
            print(k,'ok' if rows[k].get('equal') else rows[k],flush=True)
    (OUT/('inherited-'+arm+('-partial' if len(sys.argv)>2 else '')+'.json')).write_text(json.dumps(rows,sort_keys=True,indent=1)+'\n')
