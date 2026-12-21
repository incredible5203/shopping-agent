"""Reapply the exact fee, repricing and contradictory snapshot studies to the selected program."""
from pathlib import Path
import runpy,sys,json
J=Path(__file__).resolve().parent
P=J.parent/'v104-plan'
X=runpy.run_path(str(P/'contrast-Codex.py'))
read,D,sha,pack=[X[k]for k in ('read','D','sha','pack')]
def run(q):
    name='inscribed'
    root=q/'sellers/phase3'
    (root/'arms').mkdir(parents=True,exist_ok=True)
    b=(q/f'arms/{name}.py').read_bytes()
    meta=read(q/'meta.json')[name]
    assert sha(b)==meta['sha256']
    (root/f'arms/{name}.py').write_bytes(b)
    (root/'meta.json').write_text(json.dumps({name:meta}))
    out={}
    for script,fn,archive in [('shipping','study','recheck'),('reprice','run','revised'),('snapshot','study','snapshot')]:
        code=(P/(script+'-Codex.py')).read_text()
        body=code[code.index('def '+fn+'('):]
        if script=='shipping':
            body=body[:body.index('    assert data[')]+"    return dict(cases=cases,rows=data)\n"
        elif script=='reprice':
            body=body.split('if __name__')[0].replace("deck['rows'][a]", "deck['rows']['renew']")
        else:body=body.split('if __name__')[0].replace("('base103','renew')","('inscribed',)")
        scope=dict(X,J=P)
        exec(compile(body,script+'-seller','exec'),scope)
        rows=scope[fn](root)
        target=D['unpack'](P/(archive+'-Codex.json.xz'))
        assert rows.keys()==target.keys()
        for key,g in rows.items():
            if key=='cases':assert g==target[key]
            else:assert set(g)=={name}and g[name]==target[key]['renew']
        out[archive]=dict(n=len(rows['cases']),digest=sha(pack(rows)))
        print(archive,len(rows['cases']),flush=True)
    return dict(program=meta,records=out)
if __name__=='__main__':
    dst=J/'sellers-Codex.json'
    result=run(Path(sys.argv[1]))
    if '--capture'in sys.argv:dst.write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
    assert result==read(dst)
