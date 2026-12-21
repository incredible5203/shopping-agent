"""Cross independently tested candidates where multiple guards inspect the same reply."""
from pathlib import Path
import runpy,lzma,json,sys,tempfile
from multiprocessing import get_context
J=Path(__file__).resolve().parent
load=lambda k:runpy.run_path(str(J/(k+'-Codex.py')))
T,L,R,A=[load(x)for x in ('trials','locks','revision','record-list')]
pack,sha=L['pack'],L['sha']
def sources():
    joint=T['build']('joint89')
    together=L['variant'](joint,'continuous')
    return {'joint89':joint,'compact':A['patch'](T['build']('three89')),'stops':together}
def job(n):
    s=sources()[n]
    with tempfile.TemporaryDirectory()as d:
        path=Path(d)/'agent.py'
        path.write_text(s)
        result={'locks':L['execute']((path,n))}
        for name,cases in [('museum',R['R']['cases']()),('lighting',R['fresh']())]:
            result[name]=R['sample'](path,name,cases)
    return json.loads(pack(result))
def compare(q):
    locks,revision=[json.loads(lzma.decompress((J/f'{k}-Codex.json.xz').read_bytes()))['rows']for k in ('locks','revision')]
    src=sources()
    if q!=J:
        with get_context('fork').Pool(3)as workers:rows=dict(zip(src,workers.map(job,src),strict=True))
    result={}
    for n,s in src.items():
        ref=dict(locks=locks['continuous'if n=='stops'else'v88'],**revision['three89'if n=='compact'else'joint89'])
        if q!=J:
            for k,v in ref.items():
                actual=rows[n][k]
                assert actual==v,(n,k,sum(actual[x]!=y for x,y in v.items()))
        result[n]=dict(source=T['meta'](s),observations={k:dict(n=len(v),sha256=sha(pack(v)))for k,v in ref.items()})
        print(n,result[n]['source'],flush=True)
    file=q/'overlap-Codex.json'
    if q==J:assert json.loads(file.read_bytes())==result
    else:file.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':compare(Path(sys.argv[1]).resolve())
