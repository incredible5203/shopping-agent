"""Reapply the integrated source to each payment suite. Isolate catalogs between workers."""
from pathlib import Path
import runpy,sys,json,lzma
from multiprocessing import get_context
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
A=T['load']('ceiling-check')
run,pack,sha=A['H']['run'],A['pack'],A['sha']
arm='wait90'
def execute(task):run(task)
def compare(q):
    out={}
    for n in A['panels']:
        f=J/f'ceiling-{n}-Codex.json.xz'
        d=json.loads(lzma.decompress(f.read_bytes()))
        report=json.loads(f.with_suffix('').read_bytes())
        assert sha(f.read_bytes())==report['archive']
        cs=A['norm'](A['H']['specs'](n))
        initial=A['reference'](n,cs)or d['base']
        assert sha(pack(initial))==report['baseline']and sha(pack(cs))==report['inputs']
        selected=initial|d['delta']['patch']
        if q!=J:
            rows=json.loads((q/f'{n}-{arm}.json').read_bytes())
            assert selected==rows,(n,[k for k in rows if rows[k]!=selected.get(k)][:4])
        out[n]=dict(n=len(selected),correct=sum(not x['errors']for x in selected.values()),sha256=sha(pack(selected)))
    dest=q/'cross-Codex.json'
    result=dict(source=T['meta'](T['build'](arm)),panels=out)
    if q==J:assert json.loads(dest.read_bytes())==result
    else:dest.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    if q!=J and len(sys.argv)==2:
        assert (q/f'arms/{arm}.py').read_text()==T['build'](arm)
        with get_context('fork').Pool(2,maxtasksperchild=1)as pool:pool.map(execute,[(q,n,arm)for n in A['panels']],chunksize=1)
    compare(q)
