"""Reapply the complete proposal to the frozen price, authority and dialogue suites."""
from pathlib import Path
import runpy,sys,json,lzma
from multiprocessing import get_context
J=Path(__file__).resolve().parent
T=runpy.run_path(str(J/'trials-Codex.py'))
A=runpy.run_path(str(J.parent/'v90-plan/ceiling-check-Codex.py'))
run,pack,sha=A['H']['run'],A['pack'],A['sha']
arm='linked94'
def execute(task):run(task)
def compare(q):
    out={}
    archive=q/'cross-Codex.json.xz'
    changes={}if q!=J else json.loads(lzma.decompress(archive.read_bytes()))
    for n in A['panels']:
        f=J.parent/'v90-plan'/f'ceiling-{n}-Codex.json.xz'
        d=json.loads(lzma.decompress(f.read_bytes()))
        report=json.loads(f.with_suffix('').read_bytes())
        assert sha(f.read_bytes())==report['archive']
        cs=A['norm'](A['H']['specs'](n))
        initial=A['reference'](n,cs)or d['base']
        assert sha(pack(initial))==report['baseline']and sha(pack(cs))==report['inputs']
        selected=initial|d['delta']['patch']
        assert sha(pack(selected))==json.loads((f.parent/'cross-Codex.json').read_bytes())['panels'][n]['sha256']
        selected.update(json.loads(lzma.decompress((J.parent/'v91-plan/cross-Codex.json.xz').read_bytes()))[n])
        prev=J.parent/'v92-plan'
        selected.update(json.loads(lzma.decompress((prev/'cross-Codex.json.xz').read_bytes()))[n])
        assert sha(pack(selected))==json.loads((prev/'cross-Codex.json').read_bytes())['panels'][n]['sha256']
        if q!=J:
            rows=json.loads((q/f'{n}-{arm}.json').read_bytes())
            assert rows.keys()==selected.keys()
            changes[n]={k:r for k,r in rows.items()if r!=selected[k]}
        rows=selected|changes[n]
        scores=A['score'](n,selected,rows,cs)
        print(n,len(changes[n]),scores['gains'],scores['losses'],flush=True)
        out[n]=dict(n=len(selected),prior=sum(not x['errors']for x in selected.values()),correct=sum(not x['errors']for x in rows.values()),sha256=sha(pack(rows)),changed=len(changes[n]),scores=scores)
    if q!=J:archive.write_bytes(lzma.compress(pack(changes),preset=2))
    dest=q/'cross-Codex.json'
    result=dict(source=T['meta'](T['build'](arm)),panels=out,archive=sha(archive.read_bytes()))
    if q==J:assert json.loads(dest.read_bytes())==result
    else:dest.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':
    q=Path(sys.argv[1]).resolve()
    if q!=J and len(sys.argv)==2:
        assert (q/f'arms/{arm}.py').read_text()==T['build'](arm)
        with get_context('fork').Pool(2,maxtasksperchild=1)as pool:pool.map(execute,[(q,n,arm)for n in A['panels']],chunksize=1)
    compare(q)
