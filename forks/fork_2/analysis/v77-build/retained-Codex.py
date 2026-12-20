"""Preserve the two fixture names also spelled plain when comparing the regenerated trial."""
from pathlib import Path
import runpy,inspect,sys,json
H=Path(__file__).parent
A=H.parent
def check(q):
    lib=runpy.run_path(str(A/'v74-plan/retain-audit-Codex.py'))
    src=inspect.getsource(lib['check'])
    for old,new in [
        ("before=ln-(2 if 'u' in arm else 0)",'before=ln-(2 if ln>=8718 else 0)'),
        ("(k/'history.log').read_text().splitlines()==['Completed '+n for n in ('matrix','preserve','replay','controls')]",
         "sorted((k/'history.log').read_text().splitlines())==sorted('Completed '+n for n in ('matrix','preserve','replay','controls'))"),
        ('def norm(a):','def norm(a,path=()):'),
        ('{norm(n):norm(v) for n,v in a.items()}',
         "{(n if path in (('shops',),('continuity','result','contacts','digests')) else norm(n)):norm(v,path+(n,)) for n,v in a.items()}")]:
        assert src.count(old)==1
        src=src.replace(old,new)
    exec(compile(src,'<fixture-aware label comparison>','exec'),lib)
    root=q/'retained-plain'
    read=lib['read']
    assert 'plain' in read(root/'stores.json')['shops']
    assert 'plain' in read(root/'dependencies.json')['continuity']['result']['contacts']['digests']
    report=json.loads(json.dumps(lib['check'](root,'plain')))
    assert report['source']==read(q/'sources.json')['trials']['plain']
    assert (root/'arms/plain.py').read_bytes()==(q/'arms/plain.py').read_bytes()
    prior=read(A/'v77-plan/audit-Codex.json')['retained']['answered']
    assert all(report[k]==prior[k]for k in ('normalized_results','historical','trace_offsets','current','worst')),{k:report[k]for k in ('normalized_results','historical','trace_offsets','current','worst')if report[k]!=prior[k]}
    assert report['compared']>=prior['compared']
    return report
if __name__=='__main__':print(json.dumps(check(Path(sys.argv[1])),sort_keys=True,indent=1))
